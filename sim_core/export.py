"""Exportador de resultados de simulación a archivos JSON estáticos para `web/public/data/` (TABLERO.md A14 y §4).

Estructura que genera:
  web/public/data/
  ├── indice.json
  ├── parametros.json
  ├── corredor.geojson              (copia de sim_core/datos/corredor.geojson para el mapa)
  ├── corridas/{run_id}.json        (réplica 0 de cada producto×escenario×estrategia = 60 archivos + fresa-D3-E3-r007)
  ├── experimentos/{producto}.json
  ├── confianza/{producto}.json
  └── telemetria/{run_id}.json

Nota: No modifica `web/public/data/mock/` (lo genera `web/backend/generar_fixtures.py`).
"""

from __future__ import annotations

import csv
import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sim_core.contracts import (
    CONTRACT_VERSION,
    ESCENARIOS,
    ESTRATEGIAS,
    PRODUCTOS,
    ConfigCorrida,
    ProductoId,
    ResumenCorrida,
    a_dict,
    a_json,
)
from sim_core.experiments import ejecutar_experimento_producto
from sim_core.params import (
    DT_H,
    N_REPLICAS_EXPERIMENTO,
    N_VIAJES_CAMPANA,
    SEMILLA_BASE_DEFAULT,
    TF_H,
)
from sim_core.params import (
    PRODUCTOS as CATALOGO_PRODUCTOS,
)
from sim_core.simulate import resumir_corrida, simular
from sim_core.telemetry import RUTA_GEOJSON, generar_telemetria
from sim_core.trust import simular_campana_confianza

RUTA_DATA_WEB_DEFAULT = Path(__file__).resolve().parents[1] / "web" / "public" / "data"


RUN_ID_REFERENCIA = "fresa-D3-E3-r007"


def config_corrida_referencia(
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    dt_h: float = DT_H,
    tf_h: float = TF_H,
) -> ConfigCorrida:
    """Corrida ilustrativa fresa-D3-E3-r007 con la semilla canónica base + 7 (CLAUDE.md §5)."""
    replica = 7
    return ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E3",
        semilla=int(semilla_base) + replica,
        replica=replica,
        dt_h=dt_h,
        tf_h=tf_h,
        usar_llm=False,
    )


def exportar_corrida_referencia(destino: Path | str = RUTA_DATA_WEB_DEFAULT) -> str:
    """Regenera solo la corrida ilustrativa r007 (JSON, telemetría y su fila de indice.json).

    La usa T-02 para corregir la semilla de r007 sin regenerar el resto de los datos.
    Devuelve el run_id escrito.
    """
    destino = Path(destino)
    corrida = simular(config_corrida_referencia())
    _escribir_json_seguro(destino / "corridas" / f"{corrida.run_id}.json", a_json(corrida, indent=2))
    _escribir_json_seguro(
        destino / "telemetria" / f"{corrida.run_id}.json",
        _serializar_lista_contratos(generar_telemetria(corrida)),
    )
    ruta_indice = destino / "indice.json"
    if ruta_indice.exists():
        indice = json.loads(ruta_indice.read_text(encoding="utf-8"))
        resumen = a_dict(resumir_corrida(corrida))
        filas = [f for f in indice.get("corridas", []) if f.get("run_id") != corrida.run_id]
        filas.append(resumen)
        indice["corridas"] = filas
        _escribir_json_seguro(ruta_indice, json.dumps(indice, ensure_ascii=False, allow_nan=False, indent=2))
    return corrida.run_id


def exportar_corredor(destino: Path | str = RUTA_DATA_WEB_DEFAULT) -> Path:
    """Publica la copia del trazado del corredor que lee el mapa de la web (T-10)."""
    ruta = Path(destino) / "corredor.geojson"
    _escribir_json_seguro(ruta, RUTA_GEOJSON.read_text(encoding="utf-8"))
    return ruta


def escribir_texto(ruta: Path | str, texto: str) -> Path:
    """Escribe un archivo de datos en UTF-8 con finales de línea LF en cualquier sistema (FIX14).

    `Path.write_text` y `open(..., "w")` traducen "\n" a "\r\n" en Windows; con `newline="\n"` no se
    traduce, así que el archivo es idéntico byte a byte en Windows y en Linux (CLAUDE.md §9.2 regla 7).
    """
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    return ruta


def escribir_csv(ruta: Path | str, filas: Sequence[dict[str, Any]]) -> Path:
    """CSV en UTF-8 con LF (FIX14). `csv` usa "\r\n" por defecto en todos los sistemas; se fija "\n"."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    return ruta


def _escribir_json_seguro(ruta: Path, payload_json: str) -> None:
    escribir_texto(ruta, payload_json)


def _serializar_lista_contratos(items: Sequence[Any]) -> str:
    lista_dicts = [a_dict(item) for item in items]
    return json.dumps(lista_dicts, ensure_ascii=False, allow_nan=False, indent=2)


def exportar_datos_web(
    directorio_destino: Path | None = None,
    *,
    productos: Sequence[ProductoId] | None = None,
    replicas: int = N_REPLICAS_EXPERIMENTO,
    n_viajes_confianza: int = N_VIAJES_CAMPANA,
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    dt_h: float = DT_H,
    tf_h: float = TF_H,
) -> dict[str, Any]:
    """Genera y escribe todos los archivos JSON de `web/public/data/` validados por contrato."""
    destino = Path(directorio_destino) if directorio_destino is not None else RUTA_DATA_WEB_DEFAULT
    lista_productos: tuple[ProductoId, ...] = (
        tuple(productos) if productos is not None else PRODUCTOS  # type: ignore[assignment]
    )

    dir_corridas = destino / "corridas"
    dir_experimentos = destino / "experimentos"
    dir_confianza = destino / "confianza"
    dir_telemetria = destino / "telemetria"

    # 1. parametros.json y trazado del corredor
    exportar_corredor(destino)
    lista_parametros = [CATALOGO_PRODUCTOS[p] for p in PRODUCTOS]  # type: ignore[index]
    _escribir_json_seguro(
        destino / "parametros.json",
        _serializar_lista_contratos(lista_parametros),
    )

    resumenes_exportados: list[ResumenCorrida] = []
    n_corridas_escritas = 0

    # 2. Por cada producto: experimento 3x5xN, corridas réplica 0, telemetría y campaña de confianza
    for prod in lista_productos:
        exp, todas_corridas = ejecutar_experimento_producto(
            producto=prod,
            replicas=replicas,
            semilla_base=semilla_base,
            dt_h=dt_h,
            tf_h=tf_h,
        )
        _escribir_json_seguro(dir_experimentos / f"{prod}.json", a_json(exp, indent=2))

        camp = simular_campana_confianza(
            producto=prod,
            n_viajes=n_viajes_confianza,
            semilla=semilla_base,
            dt_h=dt_h,
            tf_h=tf_h,
        )
        _escribir_json_seguro(dir_confianza / f"{prod}.json", a_json(camp, indent=2))

        # Guardar réplica 0 de cada combinación producto × escenario × estrategia
        for corrida in todas_corridas:
            if corrida.config.replica == 0:
                _escribir_json_seguro(
                    dir_corridas / f"{corrida.run_id}.json",
                    a_json(corrida, indent=2),
                )
                msgs = generar_telemetria(corrida)
                _escribir_json_seguro(
                    dir_telemetria / f"{corrida.run_id}.json",
                    _serializar_lista_contratos(msgs),
                )
                resumenes_exportados.append(resumir_corrida(corrida))
                n_corridas_escritas += 1

    # Asegurar que la corrida ilustrativa fresa-D3-E3-r007 también esté disponible si fresa fue exportada
    if "fresa" in lista_productos:
        corrida_r007 = simular(config_corrida_referencia(semilla_base=semilla_base, dt_h=dt_h, tf_h=tf_h))
        _escribir_json_seguro(
            dir_corridas / f"{corrida_r007.run_id}.json",
            a_json(corrida_r007, indent=2),
        )
        _escribir_json_seguro(
            dir_telemetria / f"{corrida_r007.run_id}.json",
            _serializar_lista_contratos(generar_telemetria(corrida_r007)),
        )
        if not any(r.run_id == corrida_r007.run_id for r in resumenes_exportados):
            resumenes_exportados.append(resumir_corrida(corrida_r007))
            n_corridas_escritas += 1

    # 3. indice.json
    indice = {
        "version": CONTRACT_VERSION,
        "generado": datetime.now(UTC).isoformat(),
        "productos": list(lista_productos),
        "escenarios": list(ESCENARIOS),
        "estrategias": list(ESTRATEGIAS),
        "corridas": [a_dict(r) for r in resumenes_exportados],
    }
    _escribir_json_seguro(
        destino / "indice.json",
        json.dumps(indice, ensure_ascii=False, allow_nan=False, indent=2),
    )

    return {
        "directorio": str(destino),
        "productos": list(lista_productos),
        "corridas_exportadas": n_corridas_escritas,
        "version": CONTRACT_VERSION,
    }


if __name__ == "__main__":
    resumen = exportar_datos_web()
    print(f"Exportación completada: {resumen}")


# Librerías cuya versión puede cambiar los resultados numéricos (T-15)
LIBRERIAS_REGISTRADAS = ("numpy", "scipy", "pandas", "statsmodels", "matplotlib")


def versiones_entorno() -> dict[str, str]:
    """Versiones de Python y de las librerías numéricas, para `metadatos.json` (T-15)."""
    import platform
    from importlib.metadata import PackageNotFoundError, version

    salida = {"python": platform.python_version(), "plataforma": platform.platform()}
    for nombre in LIBRERIAS_REGISTRADAS:
        try:
            salida[nombre] = version(nombre)
        except PackageNotFoundError:
            salida[nombre] = "no instalada"
    return salida
