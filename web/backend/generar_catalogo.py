"""Genera `web/frontend/src/catalogo.generado.ts` desde `sim_core.params` (H-22, rc.3).

Fuente única de los valores científicos que la web necesita sin la API: ruta, umbrales, precio relativo,
modo de rechazo por defecto, escenarios D0–D4 y catálogo nominal de productos y estrategias. La web no
repite esos números: las descripciones se construyen a partir de ellos (`dominio.ts`). Las etiquetas
cortas de la interfaz son presentación y siguen en `dominio.ts`.

Uso: `python -m web.backend.generar_catalogo` (escribe) o `--comprobar` (falla si el archivo está
desactualizado). `tests/test_fixtures_web.py` hace la comprobación en cada ejecución de las pruebas.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from sim_core import contracts as c
from sim_core.params import (
    ALPHA,
    ESCENARIOS,
    ESTRATEGIAS_INFO,
    L_KM,
    L_P_KM,
    MODO_RECHAZO_OPERADOR_DEFAULT,
    PRODUCTOS,
    Q_D,
    Q_MIN_D,
    Q_MIN_E,
    T_REF_C,
)

RAIZ = Path(__file__).resolve().parents[2]
DESTINO = RAIZ / "web" / "frontend" / "src" / "catalogo.generado.ts"


def _ts(valor: object) -> str:
    return json.dumps(valor, ensure_ascii=False)


def generar() -> str:
    escenarios = {
        e: {
            "nombre": p.nombre,
            "capacidad": p.c_disrupcion,
            "temperatura_c": p.temp_disrupcion_c,
            "duracion_nominal_h": p.duracion_nominal_h,
            "tiene_disrupcion": p.tiene_disrupcion,
            "es_falla_frio": p.es_falla_frio,
        }
        for e, p in ESCENARIOS.items()
    }
    productos = {p: {"nombre": v.nombre, "fuente": v.fuente} for p, v in PRODUCTOS.items()}
    estrategias = {e: {"nombre": v.nombre, "enfoque": v.enfoque} for e, v in ESTRATEGIAS_INFO.items()}
    lineas = [
        "// GENERADO por web/backend/generar_catalogo.py desde sim_core/params.py: no editar a mano.",
        "// tests/test_fixtures_web.py falla si este archivo no coincide con params.py (H-22, rc.3).",
        "import type { EscenarioId, EstrategiaId, ProductoId } from './types/contracts';",
        "",
        f"export const CONTRATO_CATALOGO = {_ts(c.CONTRACT_VERSION)};",
        f"export const L_KM = {L_KM:g};",
        f"export const L_P_KM = {L_P_KM:g};",
        f"export const Q_D = {Q_D:g};",
        f"export const Q_MIN_E = {Q_MIN_E:g};",
        f"export const Q_MIN_D = {Q_MIN_D:g};",
        f"export const ALPHA = {ALPHA:g};",
        f"export const T_REF_C = {T_REF_C:g};",
        f"export const MODO_RECHAZO: 'statu_quo' | 'contraria' = {_ts(MODO_RECHAZO_OPERADOR_DEFAULT)};",
        "",
        "export interface EscenarioCatalogo {",
        "  nombre: string; capacidad: number; temperatura_c: number; duracion_nominal_h: number;",
        "  tiene_disrupcion: boolean; es_falla_frio: boolean;",
        "}",
        f"export const ESCENARIOS_CATALOGO: Record<EscenarioId, EscenarioCatalogo> = {_ts(escenarios)};",
        f"export const PRODUCTOS_CATALOGO: Record<ProductoId, {{ nombre: string; fuente: string }}> = {_ts(productos)};",
        "export const ESTRATEGIAS_CATALOGO: Record<EstrategiaId, { nombre: string; enfoque: string }> = "
        f"{_ts(estrategias)};",
        "",
    ]
    return "\n".join(lineas)


def main(argv: list[str]) -> int:
    contenido = generar()
    if "--comprobar" in argv:
        actual = DESTINO.read_text(encoding="utf-8") if DESTINO.exists() else ""
        if actual != contenido:
            print(f"{DESTINO} está desactualizado: python -m web.backend.generar_catalogo", file=sys.stderr)
            return 1
        return 0
    DESTINO.write_bytes(contenido.encode("utf-8"))
    print(f"Escrito {DESTINO.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
