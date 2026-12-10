"""Calibración del agente de decisión con un LLM real frente al sustituto (CLAUDE.md §6, T-47 y T-49).

La primera calibración publicada (15/15) usó el cliente `determinista_local`, **sin LLM real**. Este script
hace la calibración real con los mismos 15 estados estratificados (`docs/03_arquitectura_hitl/calibracion_agente.md` §2 y §4) y
las mismas semillas (42 + i).

Por defecto **solo estima el costo** y no llama a ningún proveedor. Para ejecutarla hacen falta, a la vez:
  - la opción `--ejecutar`;
  - `DESVIOLAB_PERMITIR_LLM=1` y una clave en `DESVIOLAB_LLM_API_KEY` (u `OPENAI_API_KEY`);
  - que la estimación con reintentos no supere `--tope-usd` (por defecto 0,50).

Criterio de aceptación, fijado antes de correr: acuerdo de acción ≥ 80 % (propuesta, CLAUDE.md §6).
Si el proveedor rechaza la clave, la facturación o la cuota (HTTP 401, 402, 403 o 429), se detiene.

Uso:
  python scripts/calibrar_agente_llm.py                       # estimación de costo (sin red)
  python scripts/calibrar_agente_llm.py --precio-entrada 0.25 --precio-salida 1.50
  python scripts/calibrar_agente_llm.py --ejecutar            # llamada real (requiere autorización)

Los precios son USD por millón de tokens (por defecto gpt-4o-mini: 0,15 / 0,60). Escribe
`docs/04_resultados_articulo/datos/calibracion_llm_real.json`; el log del agente queda en
`logs/agente/interacciones.jsonl` (no versionado).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from sim_core import agent_llm  # noqa: E402
from sim_core.agent_llm import MODELO_LLM_DEFAULT, PROMPT_SISTEMA_AGENTE, recomendar_llm, sanear_url  # noqa: E402
from sim_core.agent_surrogate import recomendar_sustituto  # noqa: E402
from sim_core.contracts import a_json  # noqa: E402
from sim_core.experiments import construir_estados_calibracion_estratificados  # noqa: E402
from sim_core.export import escribir_texto  # noqa: E402
from sim_core.params import SEMILLA_BASE_DEFAULT  # noqa: E402
from sim_core.presupuesto import (  # noqa: E402
    PresupuestoLLM,
    cota_salida_verificada,
    numero_finito_no_negativo,
)
from sim_core.privacidad import redactar  # noqa: E402

SALIDA = RAIZ / "docs" / "04_resultados_articulo" / "datos" / "calibracion_llm_real.json"
CRITERIO_ACUERDO = 0.80
# SUPUESTO para la estimación: ≈ 4 caracteres por token y ≈ 250 tokens de salida por respuesta
# (JSON de 5 campos con una justificación ≤ 600 caracteres); en el peor caso, un reintento por estado.
CARACTERES_POR_TOKEN = 4.0
TOKENS_SALIDA = 250
ESTRATOS = ("continuar_claro",) * 5 + ("desviar_claro",) * 5 + ("limite",) * 5
ERRORES_DE_CUENTA = re.compile(r"HTTP Error (401|402|403|429)")


def estimar(
    estados: list, precio_entrada: float, precio_salida: float, tokens_salida: int = TOKENS_SALIDA
) -> dict[str, float]:
    tokens_entrada = sum(
        math.ceil((len(PROMPT_SISTEMA_AGENTE) + len(a_json(e))) / CARACTERES_POR_TOKEN) for e in estados
    )
    tokens_salida = tokens_salida * len(estados)
    costo = (tokens_entrada * precio_entrada + tokens_salida * precio_salida) / 1e6
    return {
        "estados": len(estados),
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "costo_usd": round(costo, 5),
        "costo_usd_con_reintentos": round(2 * costo, 5),
    }


def kappa_cohen(pares: list[tuple[str, str]]) -> float | None:
    """κ de Cohen para dos clasificadores sobre las mismas categorías (None si la concordancia esperada es 1)."""
    n = len(pares)
    if n == 0:
        return None
    categorias = sorted({c for par in pares for c in par})
    p_o = sum(a == b for a, b in pares) / n
    p_e = sum((sum(a == c for a, _ in pares) / n) * (sum(b == c for _, b in pares) / n) for c in categorias)
    return None if math.isclose(p_e, 1.0) else (p_o - p_e) / (1 - p_e)


def _numero(nombre: str):
    """Tipo de argparse: número finito y no negativo (B2: precios y topes no finitos se rechazan)."""

    def convertir(texto: str) -> float:
        try:
            return numero_finito_no_negativo(float(texto), nombre)
        except ValueError as exc:
            raise argparse.ArgumentTypeError(str(exc)) from exc

    return convertir


def _reservar_destino(destino: Path) -> Path | None:
    """I6: reserva exclusiva del resumen ANTES de gastar (archivo de bloqueo creado con O_EXCL)."""
    if destino.exists():
        return None
    bloqueo = destino.with_name(destino.name + ".lock")
    bloqueo.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(bloqueo, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return None
    os.write(fd, f"{os.getpid()} {datetime.now(UTC).isoformat()}\n".encode())
    os.close(fd)
    return bloqueo


def _publicar_sin_sustituir(destino: Path, texto: str) -> bool:
    """Escribe en un temporal y lo enlaza al destino; falla si el destino ya existe (sin sobrescritura)."""
    temporal = destino.with_name(destino.name + f".{os.getpid()}.tmp")
    escribir_texto(temporal, texto)
    try:
        os.link(temporal, destino)
    except FileExistsError:
        return False
    finally:
        temporal.unlink(missing_ok=True)
    return True


def main(argv: list[str] | None = None) -> int:
    agent_llm.cargar_env()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ejecutar", action="store_true", help="llama al proveedor real (requiere autorización)")
    p.add_argument(
        "--precio-entrada", type=_numero("precio_entrada"), default=0.15, help="USD por millón (entrada)"
    )
    p.add_argument(
        "--precio-salida", type=_numero("precio_salida"), default=0.60, help="USD por millón (salida)"
    )
    p.add_argument(
        "--tope-usd", type=_numero("tope_usd"), default=0.50, help="no ejecuta si el peor caso lo supera"
    )
    p.add_argument(
        "--tokens-salida",
        type=int,
        default=TOKENS_SALIDA,
        help="tokens de salida supuestos por respuesta para la estimación (incluye razonamiento)",
    )
    p.add_argument("--salida", type=Path, default=SALIDA, help="JSON de resumen (no se sobrescribe)")
    p.add_argument("--cop-por-usd", type=_numero("cop_por_usd"), default=None, help="tasa para mostrar COP")
    args = p.parse_args(argv)
    if args.tokens_salida <= 0:
        p.error("--tokens-salida debe ser positivo")

    estados = construir_estados_calibracion_estratificados(
        producto="fresa", semilla_base=SEMILLA_BASE_DEFAULT
    )
    est = estimar(estados, args.precio_entrada, args.precio_salida, args.tokens_salida)
    salida_json = args.salida if args.salida.is_absolute() else RAIZ / args.salida
    modelo = os.environ.get("DESVIOLAB_LLM_MODEL") or MODELO_LLM_DEFAULT
    url = os.environ.get("DESVIOLAB_LLM_API_URL") or "https://api.openai.com/v1/chat/completions"
    # B2: el peor caso de cada llamada usa el límite de salida que se ENVÍA en la petición
    max_salida = agent_llm.max_tokens_salida_llm()
    max_entrada = max(
        math.ceil(len((PROMPT_SISTEMA_AGENTE + a_json(e)).encode("utf-8")) * 1.1) + 300 for e in estados
    )
    peor_caso_total = (
        2 * len(estados) * (max_entrada * args.precio_entrada + max_salida * args.precio_salida) / 1e6
    )
    print(f"Modelo: {modelo} · endpoint: {sanear_url(url)}")
    print(
        f"Estimación: {est['estados']} estados, ≈ {est['tokens_entrada']} tokens de entrada y "
        f"{est['tokens_salida']} de salida → USD {est['costo_usd']:.4f} "
        f"(USD {est['costo_usd_con_reintentos']:.4f} si todos reintentan); tope USD {args.tope_usd:.2f}"
    )
    print(
        f"Peor caso autorizado: {2 * len(estados)} llamadas × ({max_entrada} entrada + {max_salida} salida) "
        f"→ USD {peor_caso_total:.4f}"
    )
    if args.cop_por_usd:
        print(f"           ≈ COP {peor_caso_total * args.cop_por_usd:,.0f} en el peor caso")

    if not args.ejecutar:
        print("Sin --ejecutar: no se llamó a ningún proveedor.")
        return 0
    if not cota_salida_verificada(url):
        print(
            "Bloqueado: el proveedor no documenta que el límite de salida incluya el razonamiento, así que el "
            "costo de una llamada no tiene cota efectiva (CLAUDE.md §6, DL-05).",
            file=sys.stderr,
        )
        return 6
    if os.environ.get("DESVIOLAB_PERMITIR_LLM", "").strip() != "1":
        print("Bloqueado: hace falta DESVIOLAB_PERMITIR_LLM=1.", file=sys.stderr)
        return 2
    if not (os.environ.get("DESVIOLAB_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        print("Falta la clave DESVIOLAB_LLM_API_KEY (u OPENAI_API_KEY).", file=sys.stderr)
        return 2

    bloqueo = _reservar_destino(salida_json)
    if bloqueo is None:
        print(f"Detenido: {salida_json.name} ya existe o está reservado; no se sobrescribe.", file=sys.stderr)
        return 3
    try:
        return _ejecutar(args, estados, est, salida_json, modelo, url, max_entrada, max_salida)
    finally:
        bloqueo.unlink(missing_ok=True)


def _ejecutar(args, estados, est, salida_json, modelo, url, max_entrada, max_salida) -> int:
    presupuesto = PresupuestoLLM(
        tope_usd=args.tope_usd,
        precio_entrada_usd_millon=args.precio_entrada,
        precio_salida_usd_millon=args.precio_salida,
        max_tokens_entrada=max_entrada,
        max_tokens_salida=max_salida,
    )
    agent_llm.limpiar_cache_llm()
    inicio = datetime.now(UTC)
    filas = []
    for i, estado in enumerate(estados):
        sust = recomendar_sustituto(estado)
        detalle: dict = {}
        # Cada intento reserva su peor caso antes de enviarse (sim_core/presupuesto.py)
        real = recomendar_llm(
            estado,
            semilla=SEMILLA_BASE_DEFAULT + i,
            usar_cache=False,
            presupuesto=presupuesto,
            detalle=detalle,
        )
        errores_caso = detalle.get("errores") or []
        texto_errores = " | ".join(errores_caso)
        if real.fuente != "llm" and any(e.startswith("PresupuestoAgotado") for e in errores_caso):
            print(f"Detenido en el caso {i}: {texto_errores}", file=sys.stderr)
            return 5
        if real.fuente != "llm" and ERRORES_DE_CUENTA.search(texto_errores):
            print(
                f"Detenido en el caso {i}: el proveedor rechazó la petición ({texto_errores}).",
                file=sys.stderr,
            )
            return 4
        filas.append(
            {
                "caso": i,
                "estrato": ESTRATOS[i] if i < len(ESTRATOS) else None,
                "lote_id": estado.lote_id,
                "q_est_reporte": estado.q_est_reporte,
                "q_en_pamplona": estado.q_en_pamplona,
                "alpha": estado.alpha,
                "accion_sustituto": sust.accion,
                "ve_continuar_sustituto": sust.valor_esperado_continuar,
                "ve_desviar_sustituto": sust.valor_esperado_desviar,
                "accion_llm": real.accion,
                "ve_continuar_llm": real.valor_esperado_continuar,
                "ve_desviar_llm": real.valor_esperado_desviar,
                "justificacion_llm": redactar(real.justificacion),
                "fuente_llm": real.fuente,  # "sustituto" = el LLM falló dos veces y se usó el respaldo
                "intentos": detalle.get("intentos"),
                "errores": errores_caso,
                "llamadas": detalle.get("llamadas") or [],
                "tokens_entrada": detalle.get("tokens_entrada"),
                "tokens_salida": detalle.get("tokens_salida"),
                "acuerdo": sust.accion == real.accion and real.fuente == "llm",
                "error_ve_continuar": round(
                    abs(sust.valor_esperado_continuar - real.valor_esperado_continuar), 6
                ),
                "error_ve_desviar": round(abs(sust.valor_esperado_desviar - real.valor_esperado_desviar), 6),
            }
        )
        marca = "=" if filas[-1]["acuerdo"] else "≠"
        print(
            f"  caso {i:2d} {filas[-1]['estrato']:<16} sustituto {sust.accion:<9} {marca} LLM {real.accion} ({real.fuente})"
        )

    llamadas = [x for f in filas for x in f["llamadas"]]
    tokens_entrada = sum(x["tokens_entrada"] or 0 for x in llamadas)
    tokens_salida = sum(x["tokens_salida"] or 0 for x in llamadas)
    validas = [f for f in filas if f["fuente_llm"] == "llm"]
    acuerdos = sum(f["acuerdo"] for f in filas)
    kappa = kappa_cohen([(f["accion_sustituto"], f["accion_llm"]) for f in validas])
    resumen = {
        "fecha": inicio.isoformat(timespec="seconds"),
        "modelo": modelo,
        "endpoint": sanear_url(url),
        "cliente": "openai",
        "temperatura": 0.0,
        "timeout_s": agent_llm._timeout_llm_s(),
        "max_tokens_salida_por_llamada": max_salida,
        "casos": len(filas),
        "respuestas_validas_llm": len(validas),
        "respaldos_al_sustituto": len(filas) - len(validas),
        "acuerdos": acuerdos,
        "tasa_acuerdo": round(acuerdos / len(filas), 4),
        "kappa_cohen": None if kappa is None else round(kappa, 4),
        "criterio_acuerdo": CRITERIO_ACUERDO,
        "criterio_cumplido": acuerdos / len(filas) >= CRITERIO_ACUERDO,
        "llamadas_http": len(llamadas),
        "llamadas_sin_uso_informado": sum(x["tokens_entrada"] is None for x in llamadas),
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "precio_usd_por_millon": {"entrada": args.precio_entrada, "salida": args.precio_salida},
        "costo_usd_cargado_conservador": round(presupuesto.gastado_usd, 6),
        "excesos_sobre_reserva": presupuesto.excesos,
        "estimacion_previa": est,
        "comparaciones": filas,
    }
    if not _publicar_sin_sustituir(salida_json, json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"):
        print(
            f"Detenido: {salida_json.name} apareció durante la ejecución; no se sobrescribió.",
            file=sys.stderr,
        )
        return 3
    print(
        f"Acuerdo {acuerdos}/{len(filas)} ({100 * acuerdos / len(filas):.0f} %); κ = {resumen['kappa_cohen']}; "
        f"respaldos: {resumen['respaldos_al_sustituto']}; {len(llamadas)} llamadas, {tokens_entrada} + "
        f"{tokens_salida} tokens → USD {presupuesto.gastado_usd:.5f} (cargo conservador)"
    )
    print(f"Resumen: {salida_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
