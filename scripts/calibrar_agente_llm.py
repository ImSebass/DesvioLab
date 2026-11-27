"""Calibración del agente de decisión con un LLM real frente al sustituto (CLAUDE.md §6, T-47).

La calibración publicada (15/15) usó el cliente `determinista_local`, **sin LLM real**. Este script hace la
calibración real con los mismos 15 estados estratificados (`docs/calibracion_agente.md` §4).

Por defecto **solo estima el costo** y no llama a ningún proveedor. Para ejecutarla hacen falta, a la vez:
  - la opción `--ejecutar`;
  - `DESVIOLAB_PERMITIR_LLM=1` y una clave en `DESVIOLAB_LLM_API_KEY` (u `OPENAI_API_KEY`).

Uso:
  python scripts/calibrar_agente_llm.py                      # estimación de costo (sin red)
  python scripts/calibrar_agente_llm.py --precio-entrada 0.25 --precio-salida 1.50   # otro modelo
  python scripts/calibrar_agente_llm.py --ejecutar           # llamada real (requiere autorización)

Los precios son USD por millón de tokens; por defecto, gpt-4o-mini (0,15 / 0,60, página oficial de precios
de OpenAI consultada el 2026-11-26). Escribe `docs/04_resultados_articulo/calibracion_llm_real/` y el log
del agente en `logs/agente/interacciones.jsonl`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from sim_core.agent_llm import (  # noqa: E402
    MODELO_LLM_DEFAULT,
    PROMPT_SISTEMA_AGENTE,
    recomendar_llm,
    sanear_url,
)
from sim_core.agent_surrogate import recomendar_sustituto  # noqa: E402
from sim_core.contracts import a_dict, a_json  # noqa: E402
from sim_core.experiments import construir_estados_calibracion_estratificados  # noqa: E402
from sim_core.export import escribir_texto  # noqa: E402
from sim_core.params import SEMILLA_BASE_DEFAULT  # noqa: E402

SALIDA = RAIZ / "docs" / "04_resultados_articulo" / "calibracion_llm_real"
# SUPUESTO para la estimación: ≈ 4 caracteres por token en español, ≈ 250 tokens de salida por respuesta
# (JSON de 5 campos con una justificación ≤ 600 caracteres) y, en el peor caso, un reintento por estado.
CARACTERES_POR_TOKEN = 4.0
TOKENS_SALIDA = 250


def estimar(estados: list, precio_entrada: float, precio_salida: float) -> dict[str, float]:
    tokens_entrada = sum(
        math.ceil((len(PROMPT_SISTEMA_AGENTE) + len(a_json(e))) / CARACTERES_POR_TOKEN) for e in estados
    )
    tokens_salida = TOKENS_SALIDA * len(estados)
    costo = (tokens_entrada * precio_entrada + tokens_salida * precio_salida) / 1e6
    return {
        "estados": len(estados),
        "tokens_entrada": tokens_entrada,
        "tokens_salida": tokens_salida,
        "costo_usd": round(costo, 5),
        "costo_usd_con_reintentos": round(2 * costo, 5),
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ejecutar", action="store_true", help="llama al proveedor real (requiere autorización)")
    p.add_argument("--precio-entrada", type=float, default=0.15, help="USD por millón de tokens de entrada")
    p.add_argument("--precio-salida", type=float, default=0.60, help="USD por millón de tokens de salida")
    p.add_argument(
        "--cop-por-usd", type=float, default=None, help="tasa de cambio para mostrar el costo en COP"
    )
    args = p.parse_args(argv)

    estados = construir_estados_calibracion_estratificados(
        producto="fresa", semilla_base=SEMILLA_BASE_DEFAULT
    )
    est = estimar(estados, args.precio_entrada, args.precio_salida)
    modelo = os.environ.get("DESVIOLAB_LLM_MODEL") or MODELO_LLM_DEFAULT
    url = os.environ.get("DESVIOLAB_LLM_API_URL") or "https://api.openai.com/v1/chat/completions"
    print(f"Modelo: {modelo} · endpoint: {sanear_url(url)}")
    print(
        f"Estimación: {est['estados']} estados, ≈ {est['tokens_entrada']} tokens de entrada y "
        f"{est['tokens_salida']} de salida → USD {est['costo_usd']:.4f} "
        f"(USD {est['costo_usd_con_reintentos']:.4f} si todos reintentan)"
    )
    if args.cop_por_usd:
        print(f"           ≈ COP {est['costo_usd_con_reintentos'] * args.cop_por_usd:,.0f} en el peor caso")

    if not args.ejecutar:
        print("Sin --ejecutar: no se llamó a ningún proveedor.")
        return 0
    if os.environ.get("DESVIOLAB_PERMITIR_LLM", "").strip() != "1":
        print("Bloqueado: hace falta DESVIOLAB_PERMITIR_LLM=1.", file=sys.stderr)
        return 2
    if not (os.environ.get("DESVIOLAB_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        print("Falta la clave DESVIOLAB_LLM_API_KEY (u OPENAI_API_KEY).", file=sys.stderr)
        return 2

    filas = []
    for i, estado in enumerate(estados):
        sust = recomendar_sustituto(estado)
        real = recomendar_llm(estado, semilla=SEMILLA_BASE_DEFAULT + i, usar_cache=False)
        filas.append(
            {
                "caso": i,
                "accion_sustituto": sust.accion,
                "accion_llm": real.accion,
                "fuente_llm": real.fuente,  # "sustituto" = el LLM falló dos veces y se usó el respaldo
                "acuerdo": sust.accion == real.accion and real.fuente == "llm",
                "error_ve_continuar": abs(sust.valor_esperado_continuar - real.valor_esperado_continuar),
                "error_ve_desviar": abs(sust.valor_esperado_desviar - real.valor_esperado_desviar),
                "recomendacion_llm": a_dict(real),
            }
        )
    acuerdos = sum(f["acuerdo"] for f in filas)
    respaldos = sum(f["fuente_llm"] != "llm" for f in filas)
    resumen = {
        "modelo": modelo,
        "endpoint": sanear_url(url),
        "cliente": "openai",
        "casos": len(filas),
        "acuerdos": acuerdos,
        "tasa_acuerdo": acuerdos / len(filas),
        "criterio_cumplido": acuerdos / len(filas) >= 0.80,
        "respaldos_al_sustituto": respaldos,
        "estimacion_previa": est,
        "comparaciones": filas,
    }
    SALIDA.mkdir(parents=True, exist_ok=True)
    escribir_texto(
        SALIDA / "calibracion_llm_real.json", json.dumps(resumen, ensure_ascii=False, indent=2) + "\n"
    )
    print(f"Acuerdo {acuerdos}/{len(filas)} ({100 * acuerdos / len(filas):.0f} %); respaldos: {respaldos}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
