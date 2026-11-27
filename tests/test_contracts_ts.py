"""T-13: paridad automática de contratos Python (sim_core/contracts.py) ↔ TypeScript (contracts.ts).

Falla si un lado cambia un campo, su tipo, su nulabilidad u opcionalidad, un literal, una lista de
identificadores o `CONTRACT_VERSION` y el otro no (CLAUDE.md §9.2 regla 2).

Reglas de equivalencia:
- `float`/`int` ↔ `number`, `str` ↔ `string`, `bool` ↔ `boolean`, `list[X]` ↔ `X[]`;
- `X | None` ↔ `X | null`; un `Literal[...]` ↔ la unión de cadenas (directa o por un alias `export type`);
- un dataclass ↔ la `interface` del mismo nombre;
- un campo opcional en TS (`campo?:`) exige un valor por defecto en Python (los JSON antiguos pueden
  no traerlo); los campos con valor por defecto en Python pueden ser obligatorios en TS (la API siempre
  los emite).
"""

from __future__ import annotations

import dataclasses
import re
import types
import typing
from pathlib import Path

import pytest

from sim_core import contracts

RUTA_TS = Path(__file__).resolve().parents[1] / "web" / "frontend" / "src" / "types" / "contracts.ts"

Tipo = typing.Any  # forma canónica: str | tuple


# --- Python -------------------------------------------------------------------------------------------


def _canon_py(tp: typing.Any) -> tuple[Tipo, bool]:
    """(forma canónica, admite null)."""
    origen = typing.get_origin(tp)
    if origen in (typing.Union, types.UnionType):
        args = typing.get_args(tp)
        nulo = type(None) in args
        resto = [a for a in args if a is not type(None)]
        if len(resto) != 1:
            raise TypeError(f"unión no soportada: {tp}")
        forma, _ = _canon_py(resto[0])
        return forma, nulo
    if origen is typing.Literal:
        return ("literal", frozenset(typing.get_args(tp))), False
    if origen is list:
        (elem,) = typing.get_args(tp)
        forma, nulo = _canon_py(elem)
        if nulo:
            raise TypeError(f"lista de nulos no soportada: {tp}")
        return ("lista", forma), False
    if tp in (int, float):
        return "number", False
    if tp is str:
        return "string", False
    if tp is bool:
        return "boolean", False
    if dataclasses.is_dataclass(tp):
        return ("objeto", tp.__name__), False
    raise TypeError(f"tipo no soportado: {tp}")


def contratos_python() -> dict[str, dict[str, tuple[Tipo, bool, bool]]]:
    """{interfaz: {campo: (forma, nulo, tiene_defecto)}}."""
    salida: dict[str, dict[str, tuple[Tipo, bool, bool]]] = {}
    for nombre, obj in vars(contracts).items():
        if isinstance(obj, type) and dataclasses.is_dataclass(obj) and obj.__module__ == contracts.__name__:
            pistas = typing.get_type_hints(obj)
            campos = {}
            for f in dataclasses.fields(obj):
                forma, nulo = _canon_py(pistas[f.name])
                con_defecto = (
                    f.default is not dataclasses.MISSING or f.default_factory is not dataclasses.MISSING
                )
                campos[f.name] = (forma, nulo, con_defecto)
            salida[nombre] = campos
    return salida


# --- TypeScript --------------------------------------------------------------------------------------


def _sin_comentarios(texto: str) -> str:
    texto = re.sub(r"/\*.*?\*/", "", texto, flags=re.S)
    return re.sub(r"//[^\n]*", "", texto)


def _partir_union(texto: str) -> list[str]:
    return [p.strip() for p in texto.split("|") if p.strip()]


def _canon_ts(texto: str, alias: dict[str, frozenset[str]]) -> tuple[Tipo, bool]:
    partes = _partir_union(texto)
    nulo = "null" in partes
    partes = [p for p in partes if p != "null"]
    if partes and all(re.fullmatch(r"'[^']*'", p) for p in partes):
        return ("literal", frozenset(p.strip("'") for p in partes)), nulo
    if len(partes) != 1:
        raise ValueError(f"tipo TS no soportado: {texto}")
    (t,) = partes
    if t.endswith("[]"):
        forma, nulo_elem = _canon_ts(t[:-2], alias)
        if nulo_elem:
            raise ValueError(f"lista de nulos no soportada: {texto}")
        return ("lista", forma), nulo
    if t in ("number", "string", "boolean"):
        return t, nulo
    if t in alias:
        return ("literal", alias[t]), nulo
    return ("objeto", t), nulo


def analizar_ts(texto: str) -> tuple[str, dict[str, frozenset[str]], dict[str, list[str]], dict]:
    """(versión, alias literales, constantes de arrays, {interfaz: {campo: (forma, nulo, opcional)}})."""
    texto = _sin_comentarios(texto)
    version = re.search(r"export const CONTRACT_VERSION\s*=\s*'([^']+)'", texto)
    alias: dict[str, frozenset[str]] = {}
    for m in re.finditer(r"export type (\w+)\s*=\s*([^;]+);", texto):
        partes = _partir_union(m.group(2))
        if not all(re.fullmatch(r"'[^']*'", p) for p in partes):
            raise ValueError(f"alias TS no literal: {m.group(1)}")
        alias[m.group(1)] = frozenset(p.strip("'") for p in partes)
    arrays = {
        m.group(1): re.findall(r"'([^']*)'", m.group(2))
        for m in re.finditer(r"export const (\w+)\s*=\s*\[([^\]]*)\]\s*as const", texto)
    }
    interfaces: dict[str, dict[str, tuple[Tipo, bool, bool]]] = {}
    for m in re.finditer(r"export interface (\w+)\s*\{([^}]*)\}", texto):
        campos = {}
        for decl in re.split(r"[;\n]", m.group(2)):
            decl = decl.strip()
            if not decl:
                continue
            dm = re.fullmatch(r"(\w+)(\??)\s*:\s*(.+)", decl)
            if dm is None:
                raise ValueError(f"declaración TS no reconocida en {m.group(1)}: {decl!r}")
            forma, nulo = _canon_ts(dm.group(3), alias)
            campos[dm.group(1)] = (forma, nulo, dm.group(2) == "?")
        interfaces[m.group(1)] = campos
    return (version.group(1) if version else ""), alias, arrays, interfaces


# --- Comparación -------------------------------------------------------------------------------------


def diferencias(texto_ts: str) -> list[str]:
    """Lista de discrepancias entre contracts.py y el texto de contracts.ts (vacía si son paritarios)."""
    version, alias, arrays, ts = analizar_ts(texto_ts)
    difs: list[str] = []
    if version != contracts.CONTRACT_VERSION:
        difs.append(f"CONTRACT_VERSION: Python {contracts.CONTRACT_VERSION} ≠ TS {version or '(ausente)'}")
    for nombre in (
        "ProductoId",
        "EscenarioId",
        "EstrategiaId",
        "Accion",
        "Actor",
        "FuenteAgente",
        "FuenteRespuestaSala",
        "EstadoLote",
        "Destino",
        "TipoEvento",
    ):
        esperado = frozenset(typing.get_args(getattr(contracts, nombre)))
        if alias.get(nombre) != esperado:
            difs.append(f"alias {nombre}: Python {sorted(esperado)} ≠ TS {sorted(alias.get(nombre, []))}")
    for nombre in ("PRODUCTOS", "ESCENARIOS", "ESTRATEGIAS"):
        if arrays.get(nombre) != list(getattr(contracts, nombre)):
            difs.append(f"{nombre}: Python {list(getattr(contracts, nombre))} ≠ TS {arrays.get(nombre)}")
    py = contratos_python()
    for nombre in sorted(set(py) | set(ts)):
        if nombre not in ts:
            difs.append(f"{nombre}: existe en Python y no en TS")
            continue
        if nombre not in py:
            difs.append(f"{nombre}: existe en TS y no en Python")
            continue
        for campo in sorted(set(py[nombre]) | set(ts[nombre])):
            if campo not in ts[nombre]:
                difs.append(f"{nombre}.{campo}: falta en TS")
            elif campo not in py[nombre]:
                difs.append(f"{nombre}.{campo}: sobra en TS")
            else:
                f_py, n_py, defecto = py[nombre][campo]
                f_ts, n_ts, opcional = ts[nombre][campo]
                if f_py != f_ts:
                    difs.append(f"{nombre}.{campo}: tipo Python {f_py} ≠ TS {f_ts}")
                if n_py != n_ts:
                    difs.append(f"{nombre}.{campo}: nulabilidad Python {n_py} ≠ TS {n_ts}")
                if opcional and not defecto:
                    difs.append(f"{nombre}.{campo}: opcional en TS pero obligatorio en Python")
    return difs


# --- Pruebas -----------------------------------------------------------------------------------------


def test_contratos_python_y_typescript_son_paritarios() -> None:
    difs = diferencias(RUTA_TS.read_text(encoding="utf-8"))
    assert difs == [], "\n".join(difs)


def test_cubre_todos_los_contratos() -> None:
    _, _, _, ts = analizar_ts(RUTA_TS.read_text(encoding="utf-8"))
    assert len(ts) == len(contratos_python()) >= 19


@pytest.mark.parametrize(
    ("antes", "despues", "esperado"),
    [
        (
            "export const CONTRACT_VERSION = '1.6.0';",
            "export const CONTRACT_VERSION = '1.7.0';",
            "CONTRACT_VERSION",
        ),
        (
            "valor_recuperado_pct: number; desperdicio_pct: number; inventario_aprovechado_pct",
            "valor_recuperado_pct: number; inventario_aprovechado_pct",
            "Indicadores.desperdicio_pct: falta en TS",
        ),
        (
            "lote_id: string; t_h: number; x_km: number; lat: number;",
            "lote_id: string; t_h: number; x_km: number; lat: number; extra: number;",
            "MensajeTelemetria.extra: sobra",
        ),
        (
            "q0: number | null; inicio_disrupcion_h",
            "q0: number; inicio_disrupcion_h",
            "ConfigCorrida.q0: nulabilidad",
        ),
        (
            "lote_id: string; t_alerta_h: number;",
            "lote_id?: string; t_alerta_h: number;",
            "DecisionOperador.lote_id: opcional",
        ),
        (
            "'sin_respuesta_2h' | 'a_menos_de_10km_pamplona' | 'segundo_rechazo' | null",
            "'sin_respuesta_2h' | 'a_menos_de_10km_pamplona' | null",
            "DecisionOperador.motivo_escalamiento: tipo",
        ),
        (
            "export type Accion = 'continuar' | 'desviar';",
            "export type Accion = 'continuar' | 'desviar' | 'esperar';",
            "alias Accion",
        ),
        (
            "export const ESCENARIOS = ['D0', 'D1', 'D2', 'D3', 'D4'] as const;",
            "export const ESCENARIOS = ['D0', 'D1', 'D2', 'D3'] as const;",
            "ESCENARIOS",
        ),
        ("serie: PuntoSerie[];", "serie: PuntoSerie;", "ResultadoCorrida.serie: tipo"),
        ("hubo_desvio: boolean;", "hubo_desvio: number;", "Indicadores.hubo_desvio: tipo"),
    ],
)
def test_detecta_cambios_en_un_solo_lado(tmp_path: Path, antes: str, despues: str, esperado: str) -> None:
    """Prueba negativa: un contracts.ts alterado en tmp_path deja de ser paritario."""
    original = RUTA_TS.read_text(encoding="utf-8")
    assert original.count(antes) == 1, antes
    alterado = tmp_path / "contracts.ts"
    alterado.write_text(original.replace(antes, despues), encoding="utf-8")
    difs = diferencias(alterado.read_text(encoding="utf-8"))
    assert any(esperado in d for d in difs), difs
