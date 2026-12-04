"""Frontera de desvío (resultado principal desde T-58): ¿cuándo desviar empieza a recuperar valor?

Barrido de calidad inicial Q0 x duración del bloqueo total (D3) para los 4 productos, con E1, E2, E2R y E3
(E3 con las dos semánticas de rechazo), 30 réplicas y números aleatorios comunes. Horizonte ampliado a 200 h
para que los bloqueos largos terminen. La duración se fija (no se muestrea ±25 %); el resto de la
incertidumbre se muestrea como en el diseño base. Cada producto corre en su propio proceso.

Salidas: datos/frontera_q0_duracion.csv (una fila por celda y variante), datos/frontera_resumen.csv (mejor
variante por celda y descomposición E2R − E2 / E3 − E2R) y figuras/fig7_frontera_desvio.png.

Dueño: Claude Code. Uso: .venv/Scripts/python.exe scripts/explorar_frontera.py
"""

from __future__ import annotations

import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from sim_core.contracts import PRODUCTOS, ConfigCorrida  # noqa: E402
from sim_core.export import escribir_csv  # noqa: E402
from sim_core.simulate import simular  # noqa: E402

sys.path.insert(0, str(RAIZ / "scripts"))
from correr_experimentos import COLOR, LINEA, NOMBRE_EST, NOMBRE_PROD, TINTA, _estilo  # noqa: E402

Q0S = (1.00, 0.90, 0.85, 0.80, 0.75)
VARIANTES = (("E1", "-"), ("E2", "-"), ("E2R", "-"), ("E3", "statu_quo"), ("E3", "contraria"))
ESTILO_VAR = {
    ("E1", "-"): (COLOR["E1"], LINEA["E1"], "o", NOMBRE_EST["E1"]),
    ("E2", "-"): (COLOR["E2"], LINEA["E2"], "o", NOMBRE_EST["E2"]),
    ("E2R", "-"): (COLOR["E2R"], LINEA["E2R"], "^", NOMBRE_EST["E2R"]),
    ("E3", "statu_quo"): (COLOR["E3"], "solid", "o", NOMBRE_EST["E3"] + " · rechazo statu quo (base)"),
    ("E3", "contraria"): (COLOR["E3"], (0, (1, 1.5)), "s", NOMBRE_EST["E3"] + " · rechazo contraria"),
}
DURACIONES = (24.0, 36.0, 72.0, 120.0)
REPLICAS, SEMILLA, TF = 30, 42, 200.0
SALIDA = RAIZ / "docs" / "04_resultados_articulo"


def main() -> None:
    _estilo()
    ruta = SALIDA / "datos" / "frontera_q0_duracion.csv"
    if "--solo-figura" in sys.argv:
        filas = [
            {k: (v if k in ("producto", "estrategia", "rechazo") else float(v)) for k, v in f.items()}
            for f in csv.DictReader(ruta.open(encoding="utf-8"))
        ]
        _figura(filas)
        return
    with ProcessPoolExecutor(max_workers=len(PRODUCTOS)) as pool:
        filas = [f for parte in pool.map(_filas_producto, PRODUCTOS) for f in parte]
    escribir_csv(ruta, filas)
    escribir_csv(SALIDA / "datos" / "frontera_resumen.csv", _resumen(filas))
    _figura(filas)


def _filas_producto(prod: str) -> list[dict]:
    filas = []
    for q0 in Q0S:
        for dur in DURACIONES:
            for est, modo in VARIANTES:
                rs = [
                    simular(
                        ConfigCorrida(
                            producto=prod,
                            escenario="D3",
                            estrategia=est,
                            semilla=SEMILLA + r,
                            replica=r,
                            tf_h=TF,
                            q0=q0,
                            duracion_disrupcion_h=dur,
                        ),
                        **({"rechazo": modo} if modo != "-" else {}),
                    )
                    for r in range(REPLICAS)
                ]
                juzgadas = [x for x in rs if x.indicadores.acierto_recomendacion is not None]
                filas.append(
                    {
                        "producto": prod,
                        "q0": q0,
                        "duracion_h": dur,
                        "estrategia": est,
                        "rechazo": modo,
                        "valor_rec_media": float(np.mean([x.indicadores.valor_recuperado_pct for x in rs])),
                        "desperdicio_media": float(np.mean([x.indicadores.desperdicio_pct for x in rs])),
                        "ir_media": float(np.mean([x.indicadores.indice_resiliencia for x in rs])),
                        "pct_desvios": 100.0 * float(np.mean([x.indicadores.hubo_desvio for x in rs])),
                        "pct_desvios_innecesarios": 100.0
                        * float(
                            np.mean(
                                [
                                    bool(x.indicadores.desvio_innecesario)
                                    for x in rs
                                    if x.indicadores.hubo_desvio
                                ]
                                or [0]
                            )
                        ),
                        "n_con_recomendacion": len(juzgadas),
                        "errores_ex_ante": sum(
                            x.indicadores.acierto_recomendacion is False for x in juzgadas
                        ),
                        "errores_ex_post": sum(
                            x.indicadores.acierto_recomendacion_ex_post is False for x in juzgadas
                        ),
                    }
                )
    print("listo", prod, flush=True)
    return filas


def _resumen(filas: list[dict]) -> list[dict]:
    """Por celda (producto, Q0, duración): mejor variante y descomposición información / humano."""
    salida = []
    for prod in PRODUCTOS:
        for q0 in Q0S:
            for dur in DURACIONES:
                v = {
                    (f["estrategia"], f["rechazo"]): f["valor_rec_media"]
                    for f in filas
                    if f["producto"] == prod and f["q0"] == q0 and f["duracion_h"] == dur
                }
                base = {k: v[k] for k in (("E1", "-"), ("E2", "-"), ("E2R", "-"), ("E3", "statu_quo"))}
                mejor = max(base.values())
                salida.append(
                    {
                        "producto": prod,
                        "q0": q0,
                        "duracion_h": dur,
                        "E1": round(v[("E1", "-")], 4),
                        "E2": round(v[("E2", "-")], 4),
                        "E2R": round(v[("E2R", "-")], 4),
                        "E3": round(v[("E3", "statu_quo")], 4),
                        "mejores": "+".join(k[0] for k, x in base.items() if x >= mejor - 1e-6),
                        "informacion_E2R_menos_E2": round(v[("E2R", "-")] - v[("E2", "-")], 4),
                        "humano_E3_menos_E2R": round(v[("E3", "statu_quo")] - v[("E2R", "-")], 4),
                        "desviar_conviene_E2_menos_E1": round(v[("E2", "-")] - v[("E1", "-")], 4),
                    }
                )
    return salida


def _figura(filas: list[dict]) -> None:
    fig, ejes = plt.subplots(len(DURACIONES), len(PRODUCTOS), figsize=(11, 8.5), sharex=True, sharey=True)
    for i, dur in enumerate(DURACIONES):
        for j, prod in enumerate(PRODUCTOS):
            ax = ejes[i, j]
            for est, modo in VARIANTES:
                col, ls, mk, lab = ESTILO_VAR[(est, modo)]
                ys = [
                    next(
                        f["valor_rec_media"]
                        for f in filas
                        if f["producto"] == prod
                        and f["q0"] == q
                        and f["duracion_h"] == dur
                        and f["estrategia"] == est
                        and f["rechazo"] == modo
                    )
                    for q in Q0S
                ]
                ax.plot(
                    Q0S,
                    ys,
                    color=col,
                    linestyle=ls,
                    # E2R suele coincidir con E3: se dibuja más ancha y debajo para que se vea
                    linewidth=4.5 if est == "E2R" else 2,
                    alpha=0.55 if est == "E2R" else 1.0,
                    zorder=2 if est == "E2R" else 3,
                    marker=mk,
                    markersize=4,
                    markerfacecolor="white" if modo == "statu_quo" else col,
                    label=lab,
                )
            if i == 0:
                ax.set_title(NOMBRE_PROD[prod], loc="left")
            if j == 0:
                ax.set_ylabel(f"Bloqueo {dur:.0f} h\nValor rec. (%)")
            if i == len(DURACIONES) - 1:
                ax.set_xlabel("Calidad inicial Q0")
            ax.set_ylim(0, 100)
            ax.set_xticks(Q0S)
    manejadores, etiquetas = ejes[0, 0].get_legend_handles_labels()
    fig.legend(manejadores, etiquetas, loc="upper left", ncol=3, fontsize=8, bbox_to_anchor=(0.005, 0.965))
    fig.suptitle(
        "Frontera de desvío: valor recuperado según calidad inicial y duración del bloqueo (D3, 30 réplicas)",
        x=0.01,
        ha="left",
        color=TINTA,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.91))
    fig.savefig(SALIDA / "figuras" / "fig7_frontera_desvio.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
