"""Exploración adicional (fuera del diseño 3x5 de la propuesta): ¿cuándo el desvío empieza a recuperar valor?

Barrido de calidad inicial Q0 x duración del bloqueo total (D3) para los 4 productos, con E1/E2/E3,
30 réplicas y números aleatorios comunes. Horizonte ampliado a 200 h para que los bloqueos largos terminen.
La duración se fija (no se muestrea ±25 %); el resto de la incertidumbre se muestrea como en el diseño base.

Dueño: Claude Code. Uso: .venv/Scripts/python.exe scripts/explorar_frontera.py
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from sim_core.contracts import PRODUCTOS, ConfigCorrida  # noqa: E402
from sim_core.simulate import simular  # noqa: E402

sys.path.insert(0, str(RAIZ / "scripts"))
from correr_experimentos import COLOR, LINEA, NOMBRE_EST, NOMBRE_PROD, TINTA, _estilo  # noqa: E402

Q0S = (1.00, 0.90, 0.80, 0.75)
VARIANTES = (("E1", "-"), ("E2", "-"), ("E3", "contraria"), ("E3", "statu_quo"))
ESTILO_VAR = {
    ("E1", "-"): (COLOR["E1"], LINEA["E1"], "o", NOMBRE_EST["E1"]),
    ("E2", "-"): (COLOR["E2"], LINEA["E2"], "o", NOMBRE_EST["E2"]),
    ("E3", "contraria"): (COLOR["E3"], "solid", "o", NOMBRE_EST["E3"] + " · rechazo contraria"),
    ("E3", "statu_quo"): (COLOR["E3"], (0, (1, 1.5)), "s", NOMBRE_EST["E3"] + " · rechazo statu quo"),
}
DURACIONES = (36.0, 72.0, 120.0)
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
    filas = []
    for prod in PRODUCTOS:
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
                            rechazo=modo if modo != "-" else "contraria",
                        )
                        for r in range(REPLICAS)
                    ]
                    filas.append(
                        {
                            "producto": prod,
                            "q0": q0,
                            "duracion_h": dur,
                            "estrategia": est,
                            "rechazo": modo,
                            "valor_rec_media": float(
                                np.mean([x.indicadores.valor_recuperado_pct for x in rs])
                            ),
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
                        }
                    )
        print("listo", prod, flush=True)
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    _figura(filas)


def _figura(filas: list[dict]) -> None:
    fig, ejes = plt.subplots(len(DURACIONES), len(PRODUCTOS), figsize=(11, 7), sharex=True, sharey=True)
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
                    linewidth=2,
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
    fig.legend(manejadores, etiquetas, loc="upper left", ncol=4, fontsize=8, bbox_to_anchor=(0.005, 0.965))
    fig.suptitle(
        "Exploración adicional: valor recuperado según calidad inicial y duración del bloqueo (D3, 30 réplicas)",
        x=0.01,
        ha="left",
        color=TINTA,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(SALIDA / "figuras" / "fig7_frontera_desvio.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
