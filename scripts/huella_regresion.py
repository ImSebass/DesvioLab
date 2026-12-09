"""Oráculo de regresión para refactorizaciones (DL-15): huella SHA-256 y tiempo de una muestra fija.

Corre 4 productos × 5 escenarios × 4 estrategias × 3 réplicas (240 corridas), E3 en D2/D3 con rechazo
«contraria», una decisión humana de la Sala, una campaña de confianza por producto y las extensiones
de §5.1 encendidas en D3/D4. Imprime la huella de todo el JSON y el tiempo de pared.
Una refactorización es aceptable solo si la huella no cambia.

    python scripts/huella_regresion.py [--ampliada] [--salida archivo.json]
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from sim_core.contracts import ConfigCorrida, ContratoInvalido, a_json  # noqa: E402
from sim_core.extensiones import Extensiones  # noqa: E402
from sim_core.simulate import simular  # noqa: E402
from sim_core.trust import simular_campana_confianza  # noqa: E402

PRODUCTOS = ("fresa", "lechuga", "res", "pollo")
ESCENARIOS = ("D0", "D1", "D2", "D3", "D4")
ESTRATEGIAS = ("E1", "E2", "E2R", "E3")
EXT = Extensiones(
    tau_termico_h=3.0,
    costo_desvio_fijo=0.05,
    costo_desvio_km=0.001,
    capacidad_pamplona_kg=600.0,
    beta_aceptacion=10.0,
    rho_cinetica=0.8,
)


def _cfg(p: str, e: str, s: str, r: int) -> ConfigCorrida:
    return ConfigCorrida(producto=p, escenario=e, estrategia=s, semilla=42 + r, replica=r)


def muestra() -> list[tuple[str, str]]:
    salidas: list[tuple[str, str]] = []
    for p in PRODUCTOS:
        for e in ESCENARIOS:
            for s in ESTRATEGIAS:
                for r in range(3):
                    salidas.append((f"{p}-{e}-{s}-{r}", a_json(simular(_cfg(p, e, s, r)))))
        for e in ("D2", "D3"):
            salidas.append(
                (f"{p}-{e}-E3-contraria", a_json(simular(_cfg(p, e, "E3", 1), rechazo="contraria")))
            )
        for e in ("D3", "D4"):
            for s in ("E1", "E3"):
                salidas.append((f"{p}-{e}-{s}-ext", a_json(simular(_cfg(p, e, s, 2), extensiones=EXT))))
        salidas.append((f"{p}-campana", a_json(simular_campana_confianza(p, n_viajes=15))))
    base = simular(_cfg("fresa", "D3", "E3", 7))
    if base.decisiones:
        ciclo = base.decisiones[0]
        humana = dataclasses.replace(
            ciclo,
            t_decision_h=ciclo.t_alerta_h + 0.25,
            retardo_h=0.25,
            actor="operador",
            aceptada=False,
            accion_tomada="continuar",
            escalado=False,
            motivo_escalamiento=None,
        )
        salidas.append(
            ("sala-r007", a_json(simular(_cfg("fresa", "D3", "E3", 7), decisiones_operador=[humana])))
        )
    return salidas


def _humana(ciclo, retardo_h: float, aceptada: bool):
    return dataclasses.replace(
        ciclo,
        t_decision_h=ciclo.t_alerta_h + retardo_h,
        retardo_h=retardo_h,
        actor="operador",
        aceptada=aceptada,
        accion_tomada=ciclo.accion_recomendada if aceptada else "continuar",
        escalado=False,
        motivo_escalamiento=None,
    )


def muestra_ampliada() -> list[tuple[str, str]]:
    """Rutas que la muestra base no ejercita (AI-05): rechazos del operador simulado, segundo rechazo,
    re-consulta, decisiones humanas aceptadas o tardías, cinética conocida, rango de Q0 y modo nominal.

    Lleva su propia huella para que la de la muestra base (269 casos) siga siendo comparable.
    """
    salidas: list[tuple[str, str]] = []
    for p in PRODUCTOS:
        for modo in ("statu_quo", "contraria"):
            for r in range(30):
                salidas.append(
                    (f"{p}-D3-E3-{modo}-{r}", a_json(simular(_cfg(p, "D3", "E3", r), rechazo=modo)))
                )
        for r in range(10):
            cfg = dataclasses.replace(_cfg(p, "D3", "E3", r), confianza_inicial=0.1)
            salidas.append((f"{p}-D3-E3-c0.1-{r}", a_json(simular(cfg))))
        for e in ("D3", "D4"):
            for s in ("E2", "E2R", "E3"):
                salidas.append(
                    (f"{p}-{e}-{s}-cinetica", a_json(simular(_cfg(p, e, s, 4), conocer_cinetica=True)))
                )
        for s in ESTRATEGIAS:
            salidas.append((f"{p}-D3-{s}-q0", a_json(simular(_cfg(p, "D3", s, 5), rango_q0=(0.95, 1.0)))))
        for e in ESCENARIOS:
            for s in ("E1", "E2"):
                salidas.append((f"{p}-{e}-{s}-nominal", a_json(simular(_cfg(p, e, s, 0), nominal=True))))
    for r in range(5):
        cfg = _cfg("pollo", "D3", "E3", r)
        base = simular(cfg)
        if base.decisiones:
            ciclo = base.decisiones[0]
            for nombre, retardo, acepta in (
                ("acepta", 0.5, True),
                ("tarde", 2.5, True),
                ("rechaza", 0.5, False),
            ):
                try:
                    texto = a_json(simular(cfg, decisiones_operador=[_humana(ciclo, retardo, acepta)]))
                except ContratoInvalido as exc:  # una decisión incoherente también es una salida comparable
                    texto = f"{type(exc).__name__}: {exc}"
                salidas.append((f"sala-pollo-{r}-{nombre}", texto))
    return salidas


def _cobertura(salidas: list[tuple[str, str]]) -> dict[str, int]:
    """Cuántas salidas contienen cada ruta de decisión (para saber qué ejercita la muestra)."""
    marcas = {
        "segundo_rechazo": '"segundo_rechazo"',
        "sin_respuesta_2h": '"sin_respuesta_2h"',
        "a_menos_de_10km_pamplona": '"a_menos_de_10km_pamplona"',
        "rechazo_operador": '"aceptada": false',
        "supervisor": '"actor": "supervisor"',
        "regla": '"actor": "regla"',
    }
    return {k: sum(m in t for _, t in salidas) for k, m in marcas.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path)
    parser.add_argument("--ampliada", action="store_true", help="muestra ampliada de AI-05 (huella propia)")
    args = parser.parse_args(argv)
    t0 = time.perf_counter()
    salidas = muestra_ampliada() if args.ampliada else muestra()
    segundos = time.perf_counter() - t0
    total = hashlib.sha256()
    por_caso = {}
    for nombre, texto in salidas:
        h = hashlib.sha256(texto.encode("utf-8")).hexdigest()
        por_caso[nombre] = h
        total.update(h.encode())
    resumen = {
        "muestra": "ampliada" if args.ampliada else "base",
        "huella": total.hexdigest(),
        "casos": len(salidas),
        "segundos": round(segundos, 2),
        "cobertura": _cobertura(salidas),
    }
    print(json.dumps(resumen))
    if args.salida:
        args.salida.write_text(json.dumps({**resumen, "por_caso": por_caso}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
