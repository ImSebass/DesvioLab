"""Regenera los ejemplos exactos y los datos demostrativos del sitio estático."""
import json
import math
import re
from pathlib import Path
from random import Random

from sim_core import contracts as c

from .mock import DATOS, crear_corrida, ejemplo, resumir, telemetria

RAIZ = Path(__file__).resolve().parents[2]
PARAMETROS = [
    c.ParametrosProducto("fresa", "Fresa", 36.7, .0040, 7.2, "Yan et al. (2015)"),
    c.ParametrosProducto("lechuga", "Lechuga Iceberg", 59.5, .00139, 20.8, "Torres-Sánchez et al. (2020)"),
    c.ParametrosProducto("res", "Carne de res molida", 87.9, .00325, 8.9, "Limbo et al. (2010)"),
    c.ParametrosProducto("pollo", "Pechuga de pollo", 81.7, .00499, 5.8, "Yimenu et al. (2019)"),
]


def guardar(ruta, datos, sangria=None):
    archivo = DATOS / f"{ruta}.json"
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(json.dumps(datos, ensure_ascii=False, allow_nan=False, indent=sangria,
                                  separators=(",", ":") if sangria is None else None) + "\n", encoding="utf-8")


def estadistico(media, de, maximo=100):
    margen = 1.96 * de / (30**.5)
    return c.Estadistico(media, de, round(max(0, media-margen), 4),
                         round(min(maximo, media+margen), 4), media)


def celda(corrida):
    ind, cfg = corrida.indicadores, corrida.config
    final = corrida.serie[-1]
    return c.CeldaExperimento(
        cfg.producto, cfg.escenario, cfg.estrategia, 30,
        estadistico(ind.valor_recuperado_pct, .65), estadistico(ind.desperdicio_pct, 0),
        estadistico(ind.perdida_calidad_pp, .9), estadistico(ind.indice_resiliencia, .012, 1),
        final.entregado_kg/1000, final.rescatado_kg/1000, final.perdido_kg/1000,
        100.0 if ind.hubo_desvio else 0.0, 100.0 if ind.desvio_innecesario else 0.0,
    )


def confianza(producto):
    azar = Random(42)
    viajes = []
    valor = .5
    lambda_c = 1 - math.exp(-1/5)
    for n in range(1, 41):
        acierto = azar.random() < .79
        aceptada = azar.random() < valor
        viaje = c.ViajeConfianza(n, c.ESCENARIOS[(n-1) % 5], round(valor, 3),
                                 "desviar" if n % 4 == 0 else "continuar", aceptada, acierto)
        if producto == "fresa" and n == 12:
            viaje = ejemplo(c.ViajeConfianza)
        viajes.append(viaje)
        valor = viaje.confianza + lambda_c * (int(viaje.acierto) - viaje.confianza)
    return c.CampanaConfianza(producto, 5.0, .5, viajes, round(valor, 3),
                             sum(int(v.acierto) for v in viajes) / len(viajes))


def main():
    tablero = (RAIZ / "docs/TABLERO.md").read_text(encoding="utf-8").split("### 3.3", 1)[1].split("### 3.4", 1)[0]
    bloques = re.findall(r"```json\s*(.*?)\s*```", tablero, re.DOTALL)
    tipos = ("ConfigCorrida", "EstadoAgente", "RecomendacionAgente", "DecisionOperador", "PuntoSerie",
             "Indicadores", "ResumenCorrida", "CeldaExperimento", "PruebaEscenario",
             "ViajeConfianza", "MensajeTelemetria")
    for nombre, bloque in zip(tipos, bloques, strict=True):
        datos = json.loads(bloque)
        c.desde_dict(getattr(c, nombre), datos)
        guardar(f"ejemplos/{nombre}", datos, 2)
    guardar("parametros", [c.a_dict(p) for p in PARAMETROS], 2)
    resumenes = []
    for p in PARAMETROS:
        corridas = {}
        celdas = []
        for escenario in c.ESCENARIOS:
            for estrategia in c.ESTRATEGIAS:
                base = (p.producto, escenario, estrategia) == ("fresa", "D3", "E3")
                config = ejemplo(c.ConfigCorrida) if base else c.ConfigCorrida(p.producto, escenario, estrategia)
                corrida = crear_corrida(config, p, paso=None if base else 2)
                corridas[corrida.run_id] = c.a_dict(corrida)
                resumenes.append(c.a_dict(resumir(corrida)))
                celdas.append(ejemplo(c.CeldaExperimento) if (p.producto, escenario, estrategia)
                              == ("fresa", "D3", "E2") else celda(corrida))
                if base:
                    guardar(f"telemetria/{corrida.run_id}", [c.a_dict(m) for m in telemetria(corrida)])
                    comparacion = c.ConfigCorrida("fresa", "D3", "E1", replica=7, q0=1.0,
                                                  inicio_disrupcion_h=2.0, duracion_disrupcion_h=36.0)
                    pareja = crear_corrida(comparacion, p, paso=2)
                    corridas[pareja.run_id] = c.a_dict(pareja)
                    resumenes.append(c.a_dict(resumir(pareja)))
        pruebas = [ejemplo(c.PruebaEscenario)] if p.producto == "fresa" else []
        guardar(f"corridas/{p.producto}", corridas)
        guardar(f"experimentos/{p.producto}", c.a_dict(c.ResultadoExperimento(p.producto, 30, 42, celdas, pruebas)), 2)
        guardar(f"confianza/{p.producto}", c.a_dict(confianza(p.producto)), 2)
    guardar("indice", {"version": c.CONTRACT_VERSION, "productos": list(c.PRODUCTOS), "corridas": resumenes}, 2)


if __name__ == "__main__":
    main()
