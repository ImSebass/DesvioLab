"""Emulador de telemetría vehicular IoT / MQTT para el corredor Cúcuta–Pamplona–Bucaramanga (TABLERO.md A13).

Convierte la serie temporal de una `ResultadoCorrida` en mensajes `MensajeTelemetria`
con coordenadas geográficas (lat, lon) interpoladas sobre el mismo archivo GeoJSON
de `sim_core/datos/corredor.geojson`, el mismo trazado que el mapa del sitio web lee de la copia
exportada `web/public/data/corredor.geojson` (T-10).
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

from sim_core.contracts import MensajeTelemetria, PuntoSerie, ResultadoCorrida
from sim_core.params import L_KM, L_P_KM

# Fuente única del trazado (T-10): el paquete lo incluye y export.py publica una copia para la web.
RUTA_GEOJSON = Path(__file__).resolve().parent / "datos" / "corredor.geojson"


def _distancia_angular(a: Sequence[float], b: Sequence[float]) -> float:
    lat_a, lat_b = math.radians(a[1]), math.radians(b[1])
    d_lat = lat_b - lat_a
    d_lon = math.radians(b[0] - a[0])
    h = (
        math.sin(d_lat / 2.0) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin(d_lon / 2.0) ** 2
    )
    return 2.0 * math.asin(math.sqrt(max(0.0, min(1.0, h))))


def _preparar_tramo(
    puntos: Sequence[Sequence[float]],
) -> tuple[list[tuple[float, float]], list[float]]:
    pts = [(float(p[0]), float(p[1])) for p in puntos]
    distancias = [0.0]
    for ant, act in pairwise(pts):
        distancias.append(distancias[-1] + _distancia_angular(ant, act))
    return pts, distancias


def _cargar_rutas(ruta: Path = RUTA_GEOJSON) -> list[tuple[list[tuple[float, float]], list[float]]]:
    """Lee los dos tramos del corredor (Cúcuta–Pamplona y Pamplona–Bucaramanga) del GeoJSON del núcleo.

    Falla con un mensaje claro si el archivo falta o no tiene la forma esperada (sin respaldo embebido).
    """
    if not ruta.exists():
        raise FileNotFoundError(
            f"Falta el trazado del corredor en {ruta}; reinstala el paquete (pip install -e .) "
            "o restaura sim_core/datos/corredor.geojson"
        )
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    features = datos.get("features", []) if isinstance(datos, dict) else []
    if len(features) < 2:
        raise ValueError(f"{ruta} debe tener dos tramos (features) y tiene {len(features)}")
    return [
        _preparar_tramo(features[0]["geometry"]["coordinates"]),
        _preparar_tramo(features[1]["geometry"]["coordinates"]),
    ]


_RUTAS_CORREDOR = _cargar_rutas()


def interpolar_coordenada(km_corredor: float) -> tuple[float, float]:
    """Devuelve (lat, lon) para una posición en km [0, 200] sobre el corredor Cúcuta–Pamplona–Bucaramanga."""
    km_clamped = max(0.0, min(L_KM, float(km_corredor)))
    if km_clamped <= L_P_KM:
        puntos, distancias = _RUTAS_CORREDOR[0]
        fraccion = km_clamped / L_P_KM
    else:
        puntos, distancias = _RUTAS_CORREDOR[1]
        fraccion = (km_clamped - L_P_KM) / (L_KM - L_P_KM)

    if fraccion >= 1.0:
        lon, lat = puntos[-1]
        return lat, lon
    if fraccion <= 0.0:
        lon, lat = puntos[0]
        return lat, lon

    objetivo = fraccion * distancias[-1]
    for i in range(1, len(distancias)):
        fin = distancias[i]
        ini = distancias[i - 1]
        if objetivo <= fin:
            tramo = fin - ini
            peso = (objetivo - ini) / tramo if tramo > 0.0 else 0.0
            a, b = puntos[i - 1], puntos[i]
            lat = a[1] + peso * (b[1] - a[1])
            lon = a[0] + peso * (b[0] - a[0])
            return lat, lon

    lon, lat = puntos[-1]
    return lat, lon


def posicion_efectiva_corredor_km(punto: PuntoSerie) -> float:
    """Calcula la coordenada efectiva sobre el corredor (0..200 km) considerando un eventual desvío Y(t)."""
    if not punto.delta:
        return max(0.0, min(L_KM, punto.x_km))
    if punto.x_km < L_P_KM:
        return min(L_P_KM, punto.x_km + punto.y_km)
    return max(L_P_KM, punto.x_km - punto.y_km)


def generar_telemetria(
    corrida: ResultadoCorrida,
    *,
    humedad_base_pct: float = 91.0,
    topico: str = "desviolab/lote/telemetria",
) -> list[MensajeTelemetria]:
    """Genera la secuencia de mensajes MQTT emulados `MensajeTelemetria` a partir de `ResultadoCorrida`."""
    mensajes: list[MensajeTelemetria] = []
    for p in corrida.serie:
        km_ef = posicion_efectiva_corredor_km(p)
        lat, lon = interpolar_coordenada(km_ef)
        mensajes.append(
            MensajeTelemetria(
                lote_id=corrida.run_id,
                t_h=p.t_h,
                x_km=p.x_km,
                lat=round(lat, 6),
                lon=round(lon, 6),
                temp_c=p.temp_c,
                q=p.q,
                q_est=p.q_est,
                alerta=p.alerta,
                humedad_pct=round(humedad_base_pct, 1),
                topico=topico,
            )
        )
    return mensajes
