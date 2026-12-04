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

SALIDA = RAIZ / "docs" / "04_resultados_articulo" / "datos" / "calibracion_llm_real.json"
# T-51: cota por llamada para el freno de costo en ejecución (modelos con razonamiento).
TOKENS_ENTRADA_MAX_LLAMADA = 1_500
TOKENS_SALIDA_MAX_LLAMADA = 8_000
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


def _ultima_linea_log() -> dict:
    ruta = agent_llm.RUTA_LOGS_DEFAULT / "interacciones.jsonl"
    try:
        return json.loads(ruta.read_text(encoding="utf-8").splitlines()[-1])
    except (OSError, IndexError, json.JSONDecodeError):
        return {}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ejecutar", action="store_true", help="llama al proveedor real (requiere autorización)")
    p.add_argument("--precio-entrada", type=float, default=0.15, help="USD por millón de tokens de entrada")
    p.add_argument("--precio-salida", type=float, default=0.60, help="USD por millón de tokens de salida")
    p.add_argument("--tope-usd", type=float, default=0.50, help="no ejecuta si la estimación lo supera")
    p.add_argument(
        "--tokens-salida",
        type=int,
        default=TOKENS_SALIDA,
        help="tokens de salida supuestos por respuesta para la estimación (incluye razonamiento)",
    )
    p.add_argument("--salida", type=Path, default=SALIDA, help="JSON de resumen (no se sobrescribe)")
    p.add_argument(
        "--cop-por-usd", type=float, default=None, help="tasa de cambio para mostrar el costo en COP"
    )
    args = p.parse_args(argv)

    estados = construir_estados_calibracion_estratificados(
        producto="fresa", semilla_base=SEMILLA_BASE_DEFAULT
    )
    est = estimar(estados, args.precio_entrada, args.precio_salida, args.tokens_salida)
    salida_json = args.salida if args.salida.is_absolute() else RAIZ / args.salida
    modelo = os.environ.get("DESVIOLAB_LLM_MODEL") or MODELO_LLM_DEFAULT
    url = os.environ.get("DESVIOLAB_LLM_API_URL") or "https://api.openai.com/v1/chat/completions"
    print(f"Modelo: {modelo} · endpoint: {sanear_url(url)}")
    print(
        f"Estimación: {est['estados']} estados, ≈ {est['tokens_entrada']} tokens de entrada y "
        f"{est['tokens_salida']} de salida → USD {est['costo_usd']:.4f} "
        f"(USD {est['costo_usd_con_reintentos']:.4f} si todos reintentan); tope USD {args.tope_usd:.2f}"
    )
    if args.cop_por_usd:
        print(f"           ≈ COP {est['costo_usd_con_reintentos'] * args.cop_por_usd:,.0f} en el peor caso")

    if not args.ejecutar:
        print("Sin --ejecutar: no se llamó a ningún proveedor.")
        return 0
    if est["costo_usd_con_reintentos"] > args.tope_usd:
        print("Detenido: la estimación supera el tope de costo.", file=sys.stderr)
        return 3
    if os.environ.get("DESVIOLAB_PERMITIR_LLM", "").strip() != "1":
        print("Bloqueado: hace falta DESVIOLAB_PERMITIR_LLM=1.", file=sys.stderr)
        return 2
    if not (os.environ.get("DESVIOLAB_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        print("Falta la clave DESVIOLAB_LLM_API_KEY (u OPENAI_API_KEY).", file=sys.stderr)
        return 2

    if salida_json.exists():
        print(f"Detenido: {salida_json.name} ya existe y no se sobrescribe.", file=sys.stderr)
        return 3
    agent_llm.limpiar_cache_llm()
    inicio = datetime.now(UTC)
    uso0 = dict(agent_llm.USO_TOKENS)
    filas = []
    cota_llamada = (
        TOKENS_ENTRADA_MAX_LLAMADA * args.precio_entrada + TOKENS_SALIDA_MAX_LLAMADA * args.precio_salida
    ) / 1e6

    def gastado() -> float:
        return (
            (agent_llm.USO_TOKENS["entrada"] - uso0["entrada"]) * args.precio_entrada
            + (agent_llm.USO_TOKENS["salida"] - uso0["salida"]) * args.precio_salida
        ) / 1e6

    for i, estado in enumerate(estados):
        # Freno en ejecución: cada caso puede hacer hasta 2 llamadas; no se empieza si podría pasar el tope.
        if gastado() + 2 * cota_llamada > args.tope_usd:
            print(f"Detenido antes del caso {i}: gastado USD {gastado():.4f}; el tope es USD {args.tope_usd:.2f}.",
                  file=sys.stderr)  # fmt: skip
            return 5
        sust = recomendar_sustituto(estado)
        real = recomendar_llm(estado, semilla=SEMILLA_BASE_DEFAULT + i, usar_cache=False)
        log = _ultima_linea_log()
        errores = " | ".join(log.get("errores") or [])
        if real.fuente != "llm" and ERRORES_DE_CUENTA.search(errores):
            print(f"Detenido en el caso {i}: el proveedor rechazó la petición ({errores}).", file=sys.stderr)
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
                "justificacion_llm": real.justificacion,
                "fuente_llm": real.fuente,  # "sustituto" = el LLM falló dos veces y se usó el respaldo
                "intentos": log.get("intentos"),
                "errores": log.get("errores") or [],
                "tokens_entrada": log.get("tokens_entrada"),
                "tokens_salida": log.get("tokens_salida"),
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

    tokens_entrada = agent_llm.USO_TOKENS["entrada"] - uso0["entrada"]
    tokens_salida = agent_llm.USO_TOKENS["salida"] - uso0["salida"]
    llamadas = agent_llm.USO_TOKENS["llamadas"] - uso0["llamadas"]
    costo = (tokens_entrada * args.precio_entrada + tokens_salida * args.precio_salida) / 1e6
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
        "casos": len(filas),
        "respuestas_validas_llm": len(validas),
        "respaldos_al_sustituto": len(filas) - len(validas),
        "acuerdos": acuerdos,
        "tasa_acuerdo": round(acuerdos / len(filas), 4),
        "kappa_cohen": None if kappa is None else round(kappa, 4),
        "criterio_acuerdo": CRITERIO_ACUERDO,
        "criterio_cumplido": acuerdos / len(filas) >= CRITERIO_ACUERDO,
        "llamadas_http": llamadas,
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "precio_usd_por_millon": {"entrada": args.precio_entrada, "salida": args.precio_salida},
        "costo_usd_segun_precios": round(costo, 6),
        "estimacion_previa": est,
        "comparaciones": filas,
    }
    escribir_texto(salida_json, json.dumps(resumen, ensure_ascii=False, indent=2) + "\n")
    print(
        f"Acuerdo {acuerdos}/{len(filas)} ({100 * acuerdos / len(filas):.0f} %); κ = {resumen['kappa_cohen']}; "
        f"respaldos: {resumen['respaldos_al_sustituto']}; {llamadas} llamadas, {tokens_entrada} + {tokens_salida} "
        f"tokens → USD {costo:.5f}"
    )
    print(f"Resumen: {salida_json.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
