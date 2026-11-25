"""Emulador de telemetría vehicular IoT / MQTT para el corredor Cúcuta–Pamplona–Bucaramanga (TABLERO.md A13).

Convierte la serie temporal de una `ResultadoCorrida` en mensajes `MensajeTelemetria`
con coordenadas geográficas (lat, lon) interpoladas sobre el mismo archivo GeoJSON
que utiliza el mapa del sitio web (`web/frontend/src/data/corredor.geojson`).
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path

from sim_core.contracts import MensajeTelemetria, PuntoSerie, ResultadoCorrida
from sim_core.params import L_KM, L_P_KM

RUTA_GEOJSON = (
    Path(__file__).resolve().parents[1] / "web" / "frontend" / "src" / "data" / "corredor.geojson"
)

# Respaldo embebido idéntico a corredor.geojson por si se ejecuta sin la carpeta web/
_COORDENADAS_TRAMO_1: list[tuple[float, float]] = [
    (-72.5078, 7.8939), (-72.513, 7.884), (-72.523, 7.874), (-72.529, 7.856), (-72.540, 7.847),
    (-72.543, 7.834), (-72.554, 7.820), (-72.557, 7.806), (-72.551, 7.790), (-72.555, 7.778),
    (-72.566, 7.767), (-72.574, 7.745), (-72.572, 7.730), (-72.590, 7.718), (-72.587, 7.705),
    (-72.601, 7.692), (-72.605, 7.674), (-72.593, 7.654), (-72.601, 7.645), (-72.595, 7.628),
    (-72.606, 7.606), (-72.608, 7.583), (-72.621, 7.565), (-72.627, 7.548), (-72.622, 7.530),
    (-72.631, 7.511), (-72.629, 7.489), (-72.644, 7.466), (-72.647, 7.446), (-72.638, 7.434),
    (-72.641, 7.414), (-72.653, 7.407), (-72.650, 7.392), (-72.6479, 7.3754),
]

_COORDENADAS_TRAMO_2: list[tuple[float, float]] = [
    (-72.6479, 7.3754), (-72.659, 7.369), (-72.667, 7.354), (-72.690, 7.352), (-72.693, 7.338),
    (-72.711, 7.324), (-72.716, 7.303), (-72.735, 7.291), (-72.744, 7.276), (-72.735, 7.255),
    (-72.752, 7.234), (-72.760, 7.220), (-72.784, 7.223), (-72.801, 7.211), (-72.824, 7.216),
    (-72.836, 7.200), (-72.855, 7.203), (-72.864, 7.178), (-72.884, 7.159), (-72.904, 7.147),
    (-72.925, 7.153), (-72.941, 7.140), (-72.956, 7.148), (-72.966, 7.140), (-72.978, 7.148),
    (-72.981, 7.158), (-73.004, 7.163), (-73.019, 7.156), (-73.038, 7.163), (-73.051, 7.150),
    (-73.069, 7.146), (-73.078, 7.135), (-73.091, 7.142), (-73.105, 7.132), (-73.1227, 7.1193),
]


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


def _cargar_rutas() -> list[tuple[list[tuple[float, float]], list[float]]]:
    if RUTA_GEOJSON.exists():
        try:
            datos = json.loads(RUTA_GEOJSON.read_text(encoding="utf-8"))
            features = datos.get("features", [])
            if len(features) >= 2:
                return [
                    _preparar_tramo(features[0]["geometry"]["coordinates"]),
                    _preparar_tramo(features[1]["geometry"]["coordinates"]),
                ]
        except Exception:
            pass
    return [_preparar_tramo(_COORDENADAS_TRAMO_1), _preparar_tramo(_COORDENADAS_TRAMO_2)]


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
