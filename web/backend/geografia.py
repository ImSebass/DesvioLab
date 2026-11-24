"""Interpolación de distancia del modelo sobre el corredor aproximado."""
import json
import math
from itertools import pairwise
from pathlib import Path

ARCHIVO_RUTA = Path(__file__).resolve().parents[1] / "frontend/src/data/corredor.geojson"
TRAMOS = json.loads(ARCHIVO_RUTA.read_text(encoding="utf-8"))["features"]


def _longitud(a, b):
    lat_a, lat_b = map(math.radians, (a[1], b[1]))
    d_lat = lat_b - lat_a
    d_lon = math.radians(b[0] - a[0])
    return 2 * math.asin(math.sqrt(math.sin(d_lat / 2)**2 + math.cos(lat_a)
                                   * math.cos(lat_b) * math.sin(d_lon / 2)**2))


def _preparar(tramo):
    puntos = tramo["geometry"]["coordinates"]
    distancias = [0.0]
    for anterior, actual in pairwise(puntos):
        distancias.append(distancias[-1] + _longitud(anterior, actual))
    return puntos, distancias


RUTAS = [_preparar(tramo) for tramo in TRAMOS]


def coordenada(x_km):
    """Devuelve latitud y longitud, con anclajes exactos en los km 0, 80 y 200."""
    if x_km <= 80:
        puntos, distancias = RUTAS[0]
        fraccion = max(0, x_km) / 80
    else:
        puntos, distancias = RUTAS[1]
        fraccion = min(120, x_km - 80) / 120
    distancia = fraccion * distancias[-1]
    if fraccion == 1:
        lon, lat = puntos[-1]
        return lat, lon
    for i, fin in enumerate(distancias[1:], start=1):
        if distancia <= fin:
            peso = (distancia - distancias[i - 1]) / (fin - distancias[i - 1])
            a, b = puntos[i - 1], puntos[i]
            return a[1] + peso * (b[1] - a[1]), a[0] + peso * (b[0] - a[0])
    raise ValueError("La distancia queda fuera del corredor")
