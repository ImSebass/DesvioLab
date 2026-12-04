"""Esquema de bloques del modelo con la misma estructura que el diagrama de Simulink (T-59).

Lo dibuja Matplotlib, sin MATLAB, para que la web y los documentos tengan la figura mientras nadie corra
`construir_diagrama_desviolab.m`. Cuando exista `web/public/img/diagrama_bloques_simulink.png`, la web
muestra esa imagen y este esquema queda como respaldo.

Uso: .venv/Scripts/python.exe scripts/simulink/esquema_bloques.py
Salida: web/public/img/diagrama_bloques_esquema.png y docs/02_modelo_matematico/figuras/ (misma imagen).
"""

from __future__ import annotations

import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

RAIZ = Path(__file__).resolve().parents[2]
TINTA, TINTA_2, BORDE = "#1E2230", "#6B7186", "#3B4256"
RELLENO = {"fisica": "#EEF4FB", "decision": "#FFF4E5", "entrada": "#F1F1F4", "salida": "#EEF7EF"}

# nombre: (x, y, ancho, alto, título, ecuación, tipo)
BLOQUES = {
    "reloj": (0.3, 3.65, 1.2, 0.7, "Reloj", "t", "entrada"),
    "pert": (2.0, 3.0, 2.2, 2.0, "Perturbaciones", "c(t), T(t)\nD0–D4 (§5)", "entrada"),
    "arr": (5.0, 4.8, 2.1, 1.2, "Arrhenius (2)", "k(T), T en K", "fisica"),
    "cal": (8.2, 4.8, 2.1, 1.2, "Calidad (1)", "dQ/dt = −k(T)·Q", "fisica"),
    "mov": (5.0, 0.8, 2.4, 1.8, "Movimiento (9)–(10)", "X por la ruta principal\nY hacia Pamplona", "fisica"),
    "dec": (11.2, 3.0, 2.4, 2.0, "Decisión δ", "Q_est (7') < Q_d ⇒ δ = 1\nenclavada (E1, E2)", "decision"),
    "inv": (11.2, 0.2, 2.2, 2.1, "Inventario (3)–(6)", "I, E, R, W\nF_E, F_D, F_W, φ", "fisica"),
    "cof": (14.6, 0.2, 2.1, 1.3, "Co-flujos (11)", "S_E, S_R", "fisica"),
    "ind": (17.5, 2.0, 2.3, 3.0, "Indicadores", "valor recuperado\ndesperdicio\nIR (8)", "salida"),
}

# Cables ortogonales: (puntos, etiqueta, índice del tramo donde va la etiqueta)
CABLES = [
    ([(1.5, 4.0), (2.0, 4.0)], "t", 0),
    ([(4.2, 4.5), (4.6, 4.5), (4.6, 5.4), (5.0, 5.4)], "T(t)", -1),
    ([(7.1, 5.4), (8.2, 5.4)], "k", 0),
    ([(7.6, 5.4), (7.6, 4.4), (11.2, 4.4)], "k", 1),
    ([(4.2, 3.25), (11.2, 3.25)], "c(t)", 0),
    ([(4.6, 3.25), (4.6, 2.2), (5.0, 2.2)], "", 0),
    ([(7.4, 2.3), (10.4, 2.3), (10.4, 3.6), (11.2, 3.6)], "X", 0),
    ([(7.4, 1.3), (11.2, 1.3)], "a_E, a_D", 0),
    ([(13.4, 0.9), (14.6, 0.9)], "F_E, F_D", 0),
    ([(13.4, 1.9), (16.9, 1.9), (16.9, 3.0), (17.5, 3.0)], "I, W", 0),
    ([(16.7, 0.85), (17.2, 0.85), (17.2, 2.4), (17.5, 2.4)], "S_E, S_R", -1),
]
UNIONES = [(7.6, 5.4), (4.6, 3.25)]
# Etiquetas Goto (salida) y From (entrada), como en Simulink: (x, y, texto, es_goto)
ETIQUETAS = [
    (10.3, 5.4, "Q", True),
    (13.6, 4.0, "δ", True),
    (11.2, 4.75, "Q", False),
    (11.2, 1.9, "Q", False),
    (11.2, 0.6, "δ", False),
    (14.6, 0.45, "Q", False),
    (5.0, 1.2, "δ", False),
    (17.5, 4.5, "Q", False),
    (17.5, 3.9, "δ", False),
]
COLOR_TAG = {"Q": "#1F95A8", "δ": "#D97706"}


def _caja(ax, nombre: str) -> None:
    x, y, w, h, titulo, ecuacion, tipo = BLOQUES[nombre]
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=RELLENO[tipo], ec=BORDE, lw=1.3
        )
    )
    ax.text(x + w / 2, y + h - 0.27, titulo, ha="center", va="center", fontsize=9, weight="bold", color=TINTA)
    ax.text(x + w / 2, y + (h - 0.5) / 2, ecuacion, ha="center", va="center", fontsize=7.8, color=TINTA_2)


def _cable(ax, puntos, etiqueta: str, tramo: int) -> None:
    xs, ys = zip(*puntos)
    ax.plot((*xs[:-1], xs[-1] - 0.06 * (xs[-1] > xs[-2])), ys, color=TINTA, lw=1.1, solid_capstyle="butt")
    ax.annotate(
        "",
        xy=puntos[-1],
        xytext=puntos[-2],
        arrowprops={"arrowstyle": "-|>", "color": TINTA, "lw": 1.1, "shrinkA": 0, "shrinkB": 0},
    )
    if etiqueta and tramo < 0:
        # Etiqueta a la izquierda del tramo vertical 1
        (x0, y0), (x1, y1) = puntos[1], puntos[2]
        ax.text(x0 - 0.07, (y0 + y1) / 2, etiqueta, ha="right", va="center", fontsize=8, style="italic")
    elif etiqueta:
        (x0, y0), (x1, y1) = puntos[tramo], puntos[tramo + 1]
        if y0 == y1:
            ax.text((x0 + x1) / 2, y0 + 0.07, etiqueta, ha="center", va="bottom", fontsize=8, style="italic")
        else:
            ax.text(x0 + 0.07, (y0 + y1) / 2, etiqueta, ha="left", va="center", fontsize=8, style="italic")


def _etiqueta(ax, x: float, y: float, texto: str, es_goto: bool) -> None:
    color = COLOR_TAG[texto]
    ancho = 0.55
    if es_goto:
        ax.plot([x, x + 0.25], [y, y], color=TINTA, lw=1.1)
        caja_x = x + 0.25
    else:
        caja_x = x - 0.3 - ancho
        ax.annotate(
            "",
            xy=(x, y),
            xytext=(x - 0.3, y),
            arrowprops={"arrowstyle": "-|>", "color": TINTA, "lw": 1.1, "shrinkA": 0, "shrinkB": 0},
        )
    ax.add_patch(
        FancyBboxPatch(
            (caja_x, y - 0.16),
            ancho,
            0.32,
            boxstyle="round,pad=0.01,rounding_size=0.06",
            fc="white",
            ec=color,
            lw=1.2,
        )
    )
    ax.text(
        caja_x + ancho / 2, y, f"[{texto}]", ha="center", va="center", fontsize=8, color=color, weight="bold"
    )


def dibujar(salida: Path) -> None:
    fig, ax = plt.subplots(figsize=(15.5, 5.4))
    ax.set_xlim(0, 20.0)
    ax.set_ylim(-0.4, 6.6)
    ax.axis("off")
    for nombre in BLOQUES:
        _caja(ax, nombre)
    for puntos, etiqueta, tramo in CABLES:
        _cable(ax, puntos, etiqueta, tramo)
    for x, y in UNIONES:
        ax.plot([x], [y], "o", color=TINTA, ms=3.5)
    for x, y, texto, es_goto in ETIQUETAS:
        _etiqueta(ax, x, y, texto, es_goto)
    ax.text(
        0.3,
        6.35,
        "DesvioLab — esquema de bloques del modelo (misma estructura que el diagrama de Simulink, CLAUDE.md §3)",
        fontsize=11,
        color=TINTA,
        weight="bold",
    )
    ax.text(
        0.3,
        -0.3,
        "Azul: dinámica física. Ámbar: decisión de desvío. Gris: entradas. Verde: indicadores. [Q] y [δ]: etiquetas "
        "Goto/From. E2R y E3 (agente y operador) están en sim_core; RK4, dt = 0,25 h, eventos por bisección.",
        fontsize=7.5,
        color=TINTA_2,
    )
    fig.savefig(salida, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    web = RAIZ / "web" / "public" / "img" / "diagrama_bloques_esquema.png"
    dibujar(web)
    doc = RAIZ / "docs" / "02_modelo_matematico" / "figuras"
    doc.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(web, doc / "diagrama_bloques_esquema.png")
    print(web)
