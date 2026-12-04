"""Ejecución reproducible de los experimentos principales de DesvioLab (Fase I4 del tablero).

Dueño: Claude Code (integración). Solo llama a la API pública de sim_core; no modifica el modelo.

Qué hace:
  1. sim_core.export.exportar_datos_web()  -> web/public/data/ (contratos validados)
  2. Factorial 4 estrategias (E1, E2, E2R, E3) x 5 escenarios x 30 réplicas con CRN para los 4 productos,
     Friedman + Wilcoxon-Holm (valor recuperado, desperdicio, IR) y modelo lineal mixto; valor esperado
     ponderado por escenario (pesos uniformes e ilustrativos, CLAUDE.md §5.1).
  3. Campaña de confianza de 40 viajes por producto (H3), con A_n ex ante y ex post.
  4. Sensibilidad OAT (sim_core.experiments.analisis_sensibilidad, 30 réplicas) y de las extensiones
     activables de §5.1 (sim_core.experiments.sensibilidad_extensiones, 30 réplicas).
  5. Verificación de canal del agente LLM vs sustituto (15 corridas).
  6. Análisis secundario: E3 con confianza fija C en {0.5, 0.75, 0.9, 1.0}.
  7. Tablas CSV/JSON y figuras PNG en docs/04_resultados_articulo/.

Uso:  .venv/Scripts/python.exe scripts/correr_experimentos.py
      .venv/Scripts/python.exe scripts/correr_experimentos.py --q0-recien-cosechado [--rechazo contraria]
      .venv/Scripts/python.exe scripts/correr_experimentos.py --solo-figuras [--q0-recien-cosechado ...]

Caso principal (CLAUDE.md §5 y §6, T-46): Q0 ~ U(0,80; 0,90) y rechazo "statu_quo". Escribe datos/ y figuras/
y exporta la web.

--q0-recien-cosechado: sensibilidad «lote recién cosechado», Q0 ~ U(0,95; 1,00). Escribe en
sensibilidad/q0_095_100[_rechazo_<modo>]/{datos,figuras}/ los pasos 2, 3, 6 y 7. No exporta la web ni repite
la sensibilidad OAT ni la calibración, que no dependen del rango de Q0 del factorial.

--rechazo: semántica base del rechazo del operador en E3 (solo con --q0-recien-cosechado; por defecto, la de
params.py). El paso 6 calcula siempre las dos semánticas, cada una con sus pruebas frente a E1, E2 y E2R.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from sim_core.contracts import CONTRACT_VERSION, ESCENARIOS, ESTRATEGIAS, PRODUCTOS, ConfigCorrida, a_dict  # noqa: E402
from sim_core.experiments import (  # noqa: E402
    analisis_sensibilidad,
    calibrar_llm_vs_sustituto,
    ejecutar_experimento_producto,
    sensibilidad_extensiones,
    valor_esperado_ponderado,
)
from sim_core.export import escribir_csv, escribir_texto, exportar_datos_web, versiones_entorno  # noqa: E402
from sim_core.params import (  # noqa: E402
    MODO_RECHAZO_OPERADOR_DEFAULT,
    MODOS_RECHAZO_OPERADOR,
    N_REPLICAS_EXPERIMENTO,
    N_VIAJES_CAMPANA,
    PESOS_ESCENARIOS,
    Q0_MAX,
    Q0_MIN,
    Q0_RECIEN_COSECHADO_MAX,
    Q0_RECIEN_COSECHADO_MIN,
    SEMILLA_BASE_DEFAULT,
    ModoRechazoOperador,
)
from sim_core.simulate import simular  # noqa: E402
from sim_core.stats import ajustar_lmm_escenario, calcular_estadistico, evaluar_escenario  # noqa: E402
from sim_core.trust import simular_campana_confianza  # noqa: E402

SALIDA = RAIZ / "docs" / "04_resultados_articulo"
DATOS = SALIDA / "datos"
FIGS = SALIDA / "figuras"
REPLICAS = N_REPLICAS_EXPERIMENTO
SEMILLA = SEMILLA_BASE_DEFAULT
NIVELES_C = (0.5, 0.75, 0.9, 1.0)
# T-46: escenario de la corrida; los fija _configurar() según los argumentos
RANGO_Q0: tuple[float, float] | None = None  # None = caso principal (Q0_MIN, Q0_MAX)
RECHAZO_BASE: ModoRechazoOperador = MODO_RECHAZO_OPERADOR_DEFAULT

# Paleta de la web (tokens.css: E1 gris de línea base, E2 violeta, E2R ámbar, E3 turquesa) + tramado y tipo
# de línea como 2.ª codificación (T-58)
COLOR = {"E1": "#8A90A6", "E2": "#7B6CF0", "E2R": "#D97706", "E3": "#1F95A8"}
TRAMA = {"E1": "", "E2": "///", "E2R": "xx", "E3": "..."}
LINEA = {"E1": (0, (4, 3)), "E2": (0, (8, 3)), "E2R": (0, (2, 2)), "E3": "solid"}
NOMBRE_EST = {
    "E1": "E1 Rígida",
    "E2": "E2 Reglas (I4.0)",
    "E2R": "E2R Reglas + reporte",
    "E3": "E3 Humano–IA (I5.0)",
}
NOMBRE_PROD = {"fresa": "Fresa", "lechuga": "Lechuga", "res": "Carne de res", "pollo": "Pollo"}
TINTA, TINTA_2, GRILLA = "#1E2230", "#6B7186", "#E4E7EF"


def _estilo() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.edgecolor": GRILLA,
            "axes.labelcolor": TINTA_2,
            "axes.titlesize": 10,
            "axes.titlecolor": TINTA,
            "xtick.color": TINTA_2,
            "ytick.color": TINTA_2,
            "axes.grid": True,
            "grid.color": GRILLA,
            "grid.linestyle": ":",
            "axes.axisbelow": True,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "legend.frameon": False,
            "savefig.dpi": 200,
            "savefig.bbox": "tight",
        }
    )


def _csv(ruta: Path, filas: list[dict]) -> None:
    escribir_csv(ruta, filas)


def _json(ruta: Path, obj) -> None:
    escribir_texto(ruta, json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False))


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, text=True).strip()
    except (OSError, subprocess.CalledProcessError):  # sin git o fuera de un repositorio
        return "desconocido"


def _git_arbol_limpio() -> bool | None:
    """True si los datos se generan sin cambios locales sin confirmar (T-15)."""
    try:
        salida = subprocess.check_output(["git", "status", "--porcelain"], cwd=RAIZ, text=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return salida.strip() == ""


def _opuesto(modo: ModoRechazoOperador) -> ModoRechazoOperador:
    return "contraria" if modo == "statu_quo" else "statu_quo"


def _configurar(argv: list[str]) -> bool:
    """Fija RANGO_Q0, RECHAZO_BASE, DATOS y FIGS según los argumentos; True si es el caso principal."""
    global RANGO_Q0, RECHAZO_BASE, DATOS, FIGS
    if "--rechazo" in argv:
        i = argv.index("--rechazo")
        modo = argv[i + 1] if i + 1 < len(argv) else ""
        if modo not in MODOS_RECHAZO_OPERADOR:
            raise SystemExit(f"--rechazo debe ser uno de {MODOS_RECHAZO_OPERADOR}")
        RECHAZO_BASE = modo  # type: ignore[assignment]
    if "--q0-recien-cosechado" not in argv:
        if RECHAZO_BASE != MODO_RECHAZO_OPERADOR_DEFAULT:
            raise SystemExit("--rechazo distinto del de base solo se admite con --q0-recien-cosechado")
        RANGO_Q0 = None
        DATOS, FIGS = SALIDA / "datos", SALIDA / "figuras"
        return True
    RANGO_Q0 = (Q0_RECIEN_COSECHADO_MIN, Q0_RECIEN_COSECHADO_MAX)
    sufijo = "" if RECHAZO_BASE == MODO_RECHAZO_OPERADOR_DEFAULT else f"_rechazo_{RECHAZO_BASE}"
    carpeta = SALIDA / "sensibilidad" / f"q0_095_100{sufijo}"
    DATOS, FIGS = carpeta / "datos", carpeta / "figuras"
    return False


def _campana(producto: str, semilla: int):
    return simular_campana_confianza(
        producto=producto, n_viajes=N_VIAJES_CAMPANA, semilla=semilla, rango_q0=RANGO_Q0, rechazo=RECHAZO_BASE
    )


def main(argv: list[str]) -> None:
    principal = _configurar(argv)
    _estilo()
    t0 = time.time()
    # T-15: commit y estado del árbol ANTES de escribir nada (después, los propios datos regenerados
    # ensucian el árbol y un commit hecho durante la corrida cambiaría HEAD)
    commit_inicial, arbol_limpio_inicial = _git_commit(), _git_arbol_limpio()
    DATOS.mkdir(parents=True, exist_ok=True)
    FIGS.mkdir(parents=True, exist_ok=True)
    rango = RANGO_Q0 or (Q0_MIN, Q0_MAX)
    print(
        f"Q0 ~ U({rango[0]}; {rango[1]}), rechazo base = {RECHAZO_BASE}, salida = {DATOS.parent}", flush=True
    )

    # 1. Exportación para la web (solo el caso principal) -------------------------------
    resumen_export = None
    if principal:
        print("[1/7] Exportando web/public/data/ ...", flush=True)
        resumen_export = exportar_datos_web()

    # 2. Factorial + estadística --------------------------------------------------------
    print("[2/7] Factorial 4x5x30 x 4 productos + estadística ...", flush=True)
    filas_celdas, filas_pruebas, filas_lmm = [], [], []
    todas_celdas = []
    corridas_por_prod: dict[str, list] = {}
    for prod in PRODUCTOS:
        exp, corridas = ejecutar_experimento_producto(
            producto=prod, replicas=REPLICAS, semilla_base=SEMILLA, rango_q0=RANGO_Q0, rechazo=RECHAZO_BASE
        )
        corridas_por_prod[prod] = corridas
        todas_celdas.extend(exp.celdas)
        if principal:
            # Comprobación: lo analizado aquí es idéntico a lo exportado para la web
            exportado = json.loads(
                (RAIZ / "web/public/data/experimentos" / f"{prod}.json").read_text(encoding="utf-8")
            )
            assert exportado["celdas"] == a_dict(exp)["celdas"], f"{prod}: experimento exportado difiere"

        for c in exp.celdas:
            filas_celdas.append(
                {
                    "producto": c.producto,
                    "escenario": c.escenario,
                    "estrategia": c.estrategia,
                    "n": c.n,
                    "valor_rec_media": c.valor_recuperado_pct.media,
                    "valor_rec_de": c.valor_recuperado_pct.de,
                    "valor_rec_ic_inf": c.valor_recuperado_pct.ic95_inf,
                    "valor_rec_ic_sup": c.valor_recuperado_pct.ic95_sup,
                    "desperdicio_media": c.desperdicio_pct.media,
                    "perdida_cal_media_pp": c.perdida_calidad_pp.media,
                    "ir_media": c.indice_resiliencia.media,
                    "frac_entregado": c.frac_entregado,
                    "frac_rescatado": c.frac_rescatado,
                    "frac_perdido": c.frac_perdido,
                    "pct_desvios": c.pct_desvios,
                    "pct_desvios_innecesarios": c.pct_desvios_innecesarios,
                }
            )
        for esc in ESCENARIOS:
            sel = {
                est: [
                    x
                    for x in sorted(corridas, key=lambda x: x.config.replica)
                    if x.config.escenario == esc and x.config.estrategia == est
                ]
                for est in ESTRATEGIAS
            }
            for indicador, f in (
                ("valor_recuperado_pct", lambda x: x.indicadores.valor_recuperado_pct),
                ("desperdicio_pct", lambda x: x.indicadores.desperdicio_pct),
                ("indice_resiliencia", lambda x: x.indicadores.indice_resiliencia),
            ):
                series = {est: [f(x) for x in sel[est]] for est in ESTRATEGIAS}
                pr = evaluar_escenario(
                    producto=prod, escenario=esc, series_por_estrategia=series, indicador=indicador
                )
                base = {
                    "producto": prod,
                    "escenario": esc,
                    "indicador": indicador,
                    "friedman_chi2": pr.friedman_chi2,
                    "friedman_p": pr.friedman_p,
                    "kendall_w": pr.kendall_w,
                }
                for par in pr.pares:
                    filas_pruebas.append(
                        base
                        | {
                            "par": f"{par.a}-{par.b}",
                            "w": par.estadistico_w,
                            "p_holm": par.p_ajustado_holm,
                            "r_efecto": par.tamano_efecto_r,
                            "pct_gana_a": par.pct_gana_a,
                        }
                    )
                if indicador == "valor_recuperado_pct":
                    filas_lmm.append(
                        {"producto": prod} | asdict(ajustar_lmm_escenario(esc, series, indicador))
                    )
    _csv(DATOS / "factorial_celdas.csv", filas_celdas)
    _csv(DATOS / "pruebas_friedman_wilcoxon.csv", filas_pruebas)
    _csv(DATOS / "lmm_valor_recuperado.csv", filas_lmm)
    # Valor esperado ponderado por escenario (CLAUDE.md §5.1, T-57): resumen, no sustituye a los escenarios
    _csv(
        DATOS / "valor_ponderado_escenarios.csv",
        [
            {"pesos": nombre} | fila
            for nombre, pesos in PESOS_ESCENARIOS.items()
            for fila in valor_esperado_ponderado(todas_celdas, pesos)
        ],
    )

    # 3. Campañas de confianza (H3) -----------------------------------------------------
    print("[3/7] Campañas de confianza de 40 viajes ...", flush=True)
    campanas = {p: _campana(p, SEMILLA) for p in PRODUCTOS}
    filas_conf = [
        {
            "producto": p,
            "c0": c.confianza_inicial,
            "tau_c": c.tau_c_viajes,
            "c_final": c.confianza_final,
            "tasa_acierto": c.tasa_acierto_agente,
            "tasa_acierto_ex_post": _tasa_ex_post(c),
            "viajes": len(c.viajes),
            "viajes_con_recomendacion": sum(v.acierto is not None for v in c.viajes),
        }
        for p, c in campanas.items()
    ]
    _csv(DATOS / "campanas_confianza.csv", filas_conf)
    # Robustez de H3: 10 semillas por producto
    filas_conf_mc = []
    for p in PRODUCTOS:
        for s in range(10):
            c = _campana(p, SEMILLA + 1000 * s)
            filas_conf_mc.append(
                {
                    "producto": p,
                    "semilla": SEMILLA + 1000 * s,
                    "c_final": c.confianza_final,
                    "tasa_acierto": c.tasa_acierto_agente,
                    "tasa_acierto_ex_post": _tasa_ex_post(c),
                    "viajes_con_recomendacion": sum(v.acierto is not None for v in c.viajes),
                }
            )
    _csv(DATOS / "campanas_confianza_10semillas.csv", filas_conf_mc)

    if principal:
        # 4. Sensibilidad OAT -----------------------------------------------------------
        print("[4/7] Sensibilidad OAT (30 réplicas) ...", flush=True)
        sens = {
            p: analisis_sensibilidad(producto=p, semilla_base=SEMILLA, replicas=REPLICAS) for p in PRODUCTOS
        }
        _json(DATOS / "sensibilidad_oat.json", sens)
        print("[4b/7] Sensibilidad de las extensiones activables de §5.1 (30 réplicas) ...", flush=True)
        _csv(
            DATOS / "sensibilidad_extensiones.csv",
            [
                fila
                for p in PRODUCTOS
                for fila in sensibilidad_extensiones(producto=p, replicas=REPLICAS, semilla_base=SEMILLA)
            ],
        )

        # 5. Calibración estratificada (5 continuar, 5 desviar, 5 límite) -----------------
        #    Sin clave de API: el cliente es el determinista local (verificación de canal, no LLM real).
        print("[5/7] Calibración estratificada LLM vs sustituto (15 casos) ...", flush=True)
        calib = calibrar_llm_vs_sustituto(n_corridas=15, producto="fresa", semilla_base=SEMILLA)
        calib["cliente"] = "determinista_local (sim_core.experiments._cliente_llm_determinista_prompt)"
        calib["es_llm_real"] = False
        _json(DATOS / "calibracion_estratificada.json", calib)
    else:
        print("[4-5/7] Sensibilidad OAT y calibración: solo en el caso principal", flush=True)

    # 6. Semántica del rechazo: E3 con las dos semánticas, cada una frente a E1, E2 y E2R ----
    alterno = _opuesto(RECHAZO_BASE)
    print(f"[6/7] E3 rechazo={alterno} (factorial) y E3 con confianza fija C (ambos modos) ...", flush=True)
    filas_rech = []
    for p in PRODUCTOS:
        por = {(x.config.escenario, x.config.estrategia, x.config.replica): x for x in corridas_por_prod[p]}
        for esc in ESCENARIOS:
            corr_modo = {
                RECHAZO_BASE: [por[(esc, "E3", r)] for r in range(REPLICAS)],
                alterno: [
                    simular(
                        ConfigCorrida(
                            producto=p, escenario=esc, estrategia="E3", semilla=SEMILLA + r, replica=r
                        ),
                        rechazo=alterno,
                        rango_q0=RANGO_Q0,
                    )
                    for r in range(REPLICAS)
                ],
            }
            e1 = [por[(esc, "E1", r)].indicadores.valor_recuperado_pct for r in range(REPLICAS)]
            e2 = [por[(esc, "E2", r)].indicadores.valor_recuperado_pct for r in range(REPLICAS)]
            e2r = [por[(esc, "E2R", r)].indicadores.valor_recuperado_pct for r in range(REPLICAS)]
            for modo in MODOS_RECHAZO_OPERADOR:
                corr = corr_modo[modo]
                vals = [x.indicadores.valor_recuperado_pct for x in corr]
                pr = evaluar_escenario(
                    producto=p,
                    escenario=esc,
                    series_por_estrategia={"E1": e1, "E2": e2, "E2R": e2r, "E3": vals},
                    indicador="valor_recuperado_pct",
                )
                pares = {f"{q.a}-{q.b}": q for q in pr.pares}
                est = calcular_estadistico(vals)
                filas_rech.append(
                    {
                        "producto": p,
                        "escenario": esc,
                        "rechazo": modo,
                        "es_base": modo == RECHAZO_BASE,
                        "valor_rec_media": est.media,
                        "ic_inf": est.ic95_inf,
                        "ic_sup": est.ic95_sup,
                        "desperdicio_media": float(np.mean([x.indicadores.desperdicio_pct for x in corr])),
                        "ir_media": float(np.mean([x.indicadores.indice_resiliencia for x in corr])),
                        "pct_desvios": 100.0 * float(np.mean([x.indicadores.hubo_desvio for x in corr])),
                        "pct_escalados": 100.0
                        * float(np.mean([any(d.escalado for d in x.decisiones) for x in corr])),
                        "p_holm_vs_E1": pares["E3-E1"].p_ajustado_holm,
                        "pct_gana_vs_E1": pares["E3-E1"].pct_gana_a,
                        "p_holm_vs_E2": pares["E3-E2"].p_ajustado_holm,
                        "pct_gana_vs_E2": pares["E3-E2"].pct_gana_a,
                        "p_holm_vs_E2R": pares["E3-E2R"].p_ajustado_holm,
                        "pct_gana_vs_E2R": pares["E3-E2R"].pct_gana_a,
                    }
                )
    _csv(DATOS / "e3_rechazo_contraria_vs_statu_quo.csv", filas_rech)

    filas_e3c = []
    for p in PRODUCTOS:
        for esc in ESCENARIOS:
            for c_val, modo in [(c, m) for m in ("contraria", "statu_quo") for c in NIVELES_C]:
                vals = [
                    simular(
                        ConfigCorrida(
                            producto=p,
                            escenario=esc,
                            estrategia="E3",
                            semilla=SEMILLA + r,
                            replica=r,
                            confianza_inicial=c_val,
                        ),
                        rechazo=modo,
                        rango_q0=RANGO_Q0,
                    )
                    for r in range(REPLICAS)
                ]
                est = calcular_estadistico([v.indicadores.valor_recuperado_pct for v in vals])
                filas_e3c.append(
                    {
                        "producto": p,
                        "escenario": esc,
                        "rechazo": modo,
                        "confianza": c_val,
                        "valor_rec_media": est.media,
                        "ic_inf": est.ic95_inf,
                        "ic_sup": est.ic95_sup,
                        "desperdicio_media": float(np.mean([v.indicadores.desperdicio_pct for v in vals])),
                        "pct_desvios": 100.0 * float(np.mean([v.indicadores.hubo_desvio for v in vals])),
                    }
                )
    _csv(DATOS / "e3_confianza_fija.csv", filas_e3c)

    # 7. Figuras ------------------------------------------------------------------------
    print("[7/7] Figuras ...", flush=True)
    _fig_valor(filas_celdas)
    _fig_calidad(corridas_por_prod)
    _fig_confianza(campanas)
    _fig_e3c(filas_e3c, filas_celdas)

    _json(
        DATOS / "metadatos.json",
        {
            "generado": datetime.now(UTC).isoformat(),
            "git_commit": commit_inicial,
            "contract_version": CONTRACT_VERSION,
            "git_arbol_limpio": arbol_limpio_inicial,
            **versiones_entorno(),
            "semilla_base": SEMILLA,
            "replicas": REPLICAS,
            "productos": list(PRODUCTOS),
            "escenario_q0": "caso_principal" if principal else "q0_recien_cosechado",
            "q0_rango": list(rango),
            "rechazo_base": RECHAZO_BASE,
            "export": {**resumen_export, "directorio": "web/public/data"} if resumen_export else None,
            "segundos": round(time.time() - t0, 1),
        },
    )
    print(f"Listo en {time.time() - t0:.1f} s")


def _tasa_ex_post(campana) -> float | None:
    """Tasa de acierto del agente con la definición ex post (duración real), solo para comparar (T-56)."""
    juzgados = [v.acierto_ex_post for v in campana.viajes if v.acierto_ex_post is not None]
    return round(sum(juzgados) / len(juzgados), 4) if juzgados else None


def _fig_valor(filas: list[dict]) -> None:
    fig, ejes = plt.subplots(2, 2, figsize=(10, 6), sharey=True)
    x = np.arange(len(ESCENARIOS))
    ancho = 0.8 / len(ESTRATEGIAS)
    for ax, prod in zip(ejes.flat, PRODUCTOS):
        for i, est in enumerate(ESTRATEGIAS):
            sel = [
                next(
                    f
                    for f in filas
                    if f["producto"] == prod and f["escenario"] == e and f["estrategia"] == est
                )
                for e in ESCENARIOS
            ]
            med = np.array([s["valor_rec_media"] for s in sel])
            err = np.array(
                [
                    [m - s["valor_rec_ic_inf"] for m, s in zip(med, sel)],
                    [s["valor_rec_ic_sup"] - m for m, s in zip(med, sel)],
                ]
            )
            ax.bar(
                x + (i - (len(ESTRATEGIAS) - 1) / 2) * ancho,
                med,
                ancho - 0.03,
                color=COLOR[est],
                hatch=TRAMA[est],
                edgecolor="white",
                linewidth=0.6,
                label=NOMBRE_EST[est],
                yerr=err,
                error_kw={"elinewidth": 0.8, "ecolor": TINTA},
            )
        ax.set_title(NOMBRE_PROD[prod], loc="left")
        ax.set_xticks(x, ESCENARIOS)
        ax.set_ylim(0, 105)
        ax.grid(axis="x", visible=False)
    for ax in ejes[:, 0]:
        ax.set_ylabel("Valor recuperado (%)")
    manejadores, etiquetas = ejes[0, 0].get_legend_handles_labels()
    fig.legend(manejadores, etiquetas, loc="upper left", ncol=4, fontsize=8, bbox_to_anchor=(0.005, 0.965))
    fig.suptitle(
        "Valor recuperado medio por escenario y estrategia (30 réplicas, IC 95 %)",
        x=0.01,
        ha="left",
        color=TINTA,
        fontsize=11,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(FIGS / "fig3_valor_recuperado.png")
    plt.close(fig)


def _fig_calidad(corridas_por_prod: dict) -> None:
    fig, ax = plt.subplots(figsize=(8, 4))
    sel = [c for c in corridas_por_prod["fresa"] if c.config.escenario == "D3" and c.config.replica == 0]
    for c in sorted(sel, key=lambda c: c.config.estrategia):
        est = c.config.estrategia
        t = [p.t_h for p in c.serie]
        ax.plot(
            t,
            [100 * p.valor_rel for p in c.serie],
            color=COLOR[est],
            linestyle=LINEA[est],
            linewidth=5 if est == "E1" else 2,
            # E2R coincide a menudo con E3: se dibuja encima, punteada, para que se vean las dos
            zorder={"E1": 2, "E2R": 4}.get(est, 3),
            label=NOMBRE_EST[est],
        )
    c0 = sel[0]
    if c0.inicio_disrupcion_h is not None:
        ax.axvspan(
            c0.inicio_disrupcion_h,
            c0.inicio_disrupcion_h + c0.duracion_disrupcion_h,
            color="#D7262E",
            alpha=0.08,
            lw=0,
        )
        ax.text(c0.inicio_disrupcion_h + 0.5, 4, "Bloqueo total (c = 0)", color=TINTA_2, fontsize=8)
    ax.set_xlim(0, 72)
    ax.set_ylim(0, 105)
    ax.set_xlabel("Tiempo (h)")
    ax.set_ylabel("Valor conservado (%)")
    ax.legend(loc="lower right", fontsize=8)
    ax.text(71, 45, _nota_e3(sel), ha="right", fontsize=8, color=TINTA_2)
    ax.set_title("Fresa, D3 (réplica 0): valor comercial conservado P(t)/P0 — integrando del IR", loc="left")
    fig.savefig(FIGS / "fig4_valor_conservado_fresa_d3.png")
    plt.close(fig)


def _nota_e3(sel: list) -> str:
    """Texto de la fig. 4 a partir de la corrida (antes estaba fijo y podía contradecir los datos)."""
    por = {c.config.estrategia: c for c in sel}
    e3 = por["E3"]
    if not e3.decisiones:
        return "E3 sin decisión (sin alerta)"
    d = e3.decisiones[-1]
    destino = "desvía a Pamplona" if e3.indicadores.hubo_desvio else "continúa a Bucaramanga"
    actor = {"operador": "el operador", "supervisor": "el supervisor"}.get(d.actor, d.actor)
    coinciden = [p.valor_rel for p in e3.serie] == [p.valor_rel for p in por["E1"].serie]
    extra = "; E1 y E3 coinciden" if coinciden else ""
    return f"E3 {destino}: {actor} decidió «{d.accion_tomada}» (t = {d.t_decision_h:.1f} h){extra}"


def _fig_confianza(campanas: dict) -> None:
    """Campaña reportada de la fresa y 10 semillas; marca los viajes con alerta, con acierto o error del agente."""
    fig, ax = plt.subplots(figsize=(7, 3.2))
    for k in range(10):
        c = _campana("fresa", SEMILLA + 1000 * k)
        ax.plot(
            [v.n for v in c.viajes], [v.confianza for v in c.viajes], color=TINTA_2, alpha=0.35, linewidth=1
        )
    camp = campanas["fresa"]
    ax.plot(
        [v.n for v in camp.viajes],
        [v.confianza for v in camp.viajes],
        color=COLOR["E3"],
        linewidth=2.2,
        label=f"Semilla {SEMILLA} (campaña reportada)",
    )
    ac = [v for v in camp.viajes if v.acierto is True]
    ax.scatter(
        [v.n for v in ac],
        [v.confianza for v in ac],
        s=16,
        color=COLOR["E3"],
        zorder=3,
        label="Viaje con alerta y acierto del agente",
    )
    errores = [v for v in camp.viajes if v.acierto is False]
    if errores:
        ax.scatter(
            [v.n for v in errores],
            [v.confianza for v in errores],
            s=22,
            marker="x",
            color="#D7262E",
            zorder=4,
            label="Viaje con alerta y error del agente",
        )
    ax.plot([], [], color=TINTA_2, alpha=0.5, label="10 semillas (42 + 1000·k, k = 0…9)")
    tasa = camp.tasa_acierto_agente
    if tasa is not None:
        ax.axhline(tasa, color=TINTA_2, linestyle="--", linewidth=0.8)
        texto = f"Tasa de acierto del agente = {tasa:.2f}".replace(".", ",")
        ax.text(1, tasa - 0.06, texto, fontsize=8, color=TINTA_2)
    ax.set_xlabel("Viaje n")
    ax.set_ylabel("Confianza C_n")
    ax.set_ylim(0, 1.05)
    ax.legend(loc="lower right", fontsize=7)
    ax.set_title("Campaña de 40 viajes, fresa", loc="left")
    fig.savefig(FIGS / "fig5_confianza.png")
    plt.close(fig)


def _fig_e3c(filas_e3c: list[dict], filas_celdas: list[dict]) -> None:
    fig, ejes = plt.subplots(1, 4, figsize=(11, 2.9), sharey=True)
    for ax, prod in zip(ejes, PRODUCTOS):
        for esc, marca in zip(ESCENARIOS, ("o", "s", "^", "D", "v")):
            if esc == "D3":
                ys_sq = [
                    next(
                        f["valor_rec_media"]
                        for f in filas_e3c
                        if f["producto"] == prod
                        and f["escenario"] == esc
                        and f["confianza"] == c
                        and f["rechazo"] == _opuesto(RECHAZO_BASE)
                    )
                    for c in NIVELES_C
                ]
                ax.plot(
                    NIVELES_C,
                    ys_sq,
                    marker=marca,
                    markersize=5,
                    linewidth=1.4,
                    color=COLOR["E3"],
                    linestyle=(0, (3, 2)),
                    markerfacecolor="white",
                )
                ax.annotate(
                    f"D3 · rechazo {_opuesto(RECHAZO_BASE).replace('_', ' ')}",
                    (NIVELES_C[0], ys_sq[0]),
                    xytext=(-2, 5),
                    textcoords="offset points",
                    fontsize=7,
                    color=TINTA_2,
                )
            ys = [
                next(
                    f["valor_rec_media"]
                    for f in filas_e3c
                    if f["producto"] == prod
                    and f["escenario"] == esc
                    and f["confianza"] == c
                    and f["rechazo"] == RECHAZO_BASE
                )
                for c in NIVELES_C
            ]
            ax.plot(
                NIVELES_C,
                ys,
                marker=marca,
                markersize=5,
                linewidth=1.4,
                color=TINTA_2 if esc != "D3" else COLOR["E3"],
                label=esc,
            )
            ax.annotate(
                esc,
                (NIVELES_C[-1], ys[-1]),
                xytext=(4, 0),
                textcoords="offset points",
                fontsize=7,
                color=TINTA_2,
                va="center",
            )
        ax.set_title(NOMBRE_PROD[prod], loc="left", fontsize=9)
        ax.set_xlabel("Confianza fija C")
        ax.set_xticks(NIVELES_C)
    ejes[0].set_ylabel("Valor recuperado E3 (%)")
    fig.savefig(FIGS / "fig6_e3_vs_confianza.png")
    plt.close(fig)


def solo_figuras(argv: list[str]) -> None:
    """Regenera las figuras a partir de los CSV guardados (y re-simula lo mínimo, de forma determinista)."""
    _configurar(argv)
    _estilo()

    def leer(n: str) -> list[dict[str, Any]]:
        return [
            {
                k: (float(v) if k not in ("producto", "escenario", "estrategia", "rechazo", "es_base") else v)
                for k, v in f.items()
            }
            for f in csv.DictReader((DATOS / n).open(encoding="utf-8"))
        ]

    celdas, e3c = leer("factorial_celdas.csv"), leer("e3_confianza_fija.csv")
    _fig_valor(celdas)
    corr = [
        simular(
            ConfigCorrida(producto="fresa", escenario="D3", estrategia=e, semilla=SEMILLA, replica=0),
            rango_q0=RANGO_Q0,
            rechazo=RECHAZO_BASE,
        )
        for e in ESTRATEGIAS
    ]
    _fig_calidad({"fresa": corr})
    _fig_confianza({"fresa": _campana("fresa", SEMILLA)})
    _fig_e3c(e3c, celdas)


if __name__ == "__main__":
    solo_figuras(sys.argv[1:]) if "--solo-figuras" in sys.argv else main(sys.argv[1:])
