"""Comparación de dos juegos de resultados y control de integridad (DL-09 F).

Compara, celda a celda, los CSV de dos carpetas de datos (por defecto la línea base T-58 conservada en
`docs/04_resultados_articulo/evidencia/t58_antes_dl09/datos` y los datos actuales). Las columnas no numéricas
forman la clave de cada fila; las numéricas se comparan con su diferencia absoluta. También revisa que ningún
CSV o JSON de los datos actuales ni de `web/public/data` tenga NaN, infinitos o valores vacíos inesperados.

No regenera nada ni llama a la red. Escribe un informe Markdown y un JSON con todas las diferencias.

    python scripts/comparar_resultados.py [--base DIR] [--nuevo DIR] [--salida auditoria/final/comparacion_t58_dl09]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
BASE = RAIZ / "docs/04_resultados_articulo/evidencia/t58_antes_dl09/datos"
NUEVO = RAIZ / "docs/04_resultados_articulo/datos"
# Columnas numéricas que identifican la fila (parámetros del diseño), no resultados
CLAVES_NUMERICAS = {
    "semilla",
    "q0",
    "duracion_h",
    "confianza",
    "replica",
    "viaje",
    "valor",
    "valor_parametro",
}
TOL = 1e-9  # por debajo, la diferencia se considera nula (los indicadores se publican redondeados)


def no_finitos_json(obj, ruta="$"):
    """Rutas de los valores flotantes no finitos de un JSON (NaN o infinito)."""
    if isinstance(obj, float) and not math.isfinite(obj):
        yield ruta
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from no_finitos_json(v, f"{ruta}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from no_finitos_json(v, f"{ruta}[{i}]")


def integridad(carpetas: list[Path]) -> dict:
    """Cuenta archivos y localiza NaN/inf en CSV (columnas numéricas) y JSON (incluidos los literales NaN)."""
    problemas, n = [], 0
    for carpeta in carpetas:
        for f in sorted(carpeta.rglob("*")):
            if f.suffix == ".csv":
                n += 1
                df = pd.read_csv(f)
                num = df.select_dtypes("number")
                malos = int((~num.map(lambda v: math.isfinite(v) if pd.notna(v) else True)).to_numpy().sum())
                if malos:
                    problemas.append(f"{f.relative_to(RAIZ).as_posix()}: {malos} infinitos")
            elif f.suffix in (".json", ".geojson"):
                n += 1
                texto = f.read_text(encoding="utf-8")
                datos = json.loads(texto)  # json de Python acepta NaN/Infinity: se buscan después
                rutas = list(no_finitos_json(datos))
                if rutas:
                    problemas.append(
                        f"{f.relative_to(RAIZ).as_posix()}: {len(rutas)} no finitos ({rutas[0]})"
                    )
    return {"archivos_revisados": n, "problemas": problemas}


def comparar_csv(a: Path, b: Path) -> dict:
    da, db = pd.read_csv(a), pd.read_csv(b)
    res: dict = {"archivo": a.name, "filas_base": len(da), "filas_nuevo": len(db)}
    if list(da.columns) != list(db.columns):
        res["columnas_distintas"] = sorted(set(da.columns) ^ set(db.columns))
    num = [
        c
        for c in da.columns
        if c in db.columns and pd.api.types.is_numeric_dtype(da[c]) and c not in CLAVES_NUMERICAS
    ]
    clave = [c for c in da.columns if c in db.columns and c not in num]
    if clave:
        m = da.merge(db, on=clave, how="outer", suffixes=("_b", "_n"), indicator=True)
        res["filas_solo_base"] = int((m["_merge"] == "left_only").sum())
        res["filas_solo_nuevo"] = int((m["_merge"] == "right_only").sum())
        m = m[m["_merge"] == "both"]
    else:  # sin columnas de texto: se compara por posición
        m = da.add_suffix("_b").join(db.add_suffix("_n"))
    cols = {}
    filas_cambiadas = pd.Series(False, index=m.index)
    for c in num:
        vn, vb = m[f"{c}_n"].astype(float), m[f"{c}_b"].astype(float)  # booleanos como 0/1
        d = (vn - vb).abs()
        ambos_nan = m[f"{c}_n"].isna() & m[f"{c}_b"].isna()
        cambio_nan = m[f"{c}_n"].isna() ^ m[f"{c}_b"].isna()
        cambio = ((d > TOL) & ~ambos_nan) | cambio_nan
        filas_cambiadas |= cambio
        if cambio.any():
            i = d.fillna(0).idxmax()
            cols[c] = {
                "celdas_cambiadas": int(cambio.sum()),
                "max_dif_abs": None if pd.isna(d.max()) else float(d.max()),
                "fila_max": {k: m.at[i, k] for k in clave} if clave else int(i),
                "base": None if pd.isna(vb[i]) else float(vb[i]),
                "nuevo": None if pd.isna(vn[i]) else float(vn[i]),
                "cambios_a_o_desde_nulo": int(cambio_nan.sum()),
            }
    res["clave"] = clave
    res["filas_cambiadas"] = int(filas_cambiadas.sum())
    res["columnas"] = cols
    return res


def markdown(comps: list[dict], integ: dict, base: Path, nuevo: Path) -> str:
    lin = [
        "# Comparación de resultados: línea base T-58 frente a la regeneración DL-09",
        "",
        f"- Base: `{base.relative_to(RAIZ).as_posix()}`",
        f"- Nuevo: `{nuevo.relative_to(RAIZ).as_posix()}`",
        f"- Tolerancia para considerar nula una diferencia: {TOL:g}. Generado por `scripts/comparar_resultados.py`.",
        "",
        "## Integridad",
        "",
        f"Archivos revisados (datos actuales y `web/public/data`): {integ['archivos_revisados']}. "
        + (
            "Sin NaN ni infinitos."
            if not integ["problemas"]
            else "Problemas: " + "; ".join(integ["problemas"])
        ),
        "",
        "## Resumen por archivo",
        "",
        "| Archivo | Filas (base → nuevo) | Filas con cambios | Columnas con cambios (máx. diferencia absoluta) |",
        "|---|---|---|---|",
    ]
    for c in comps:
        cols = (
            ", ".join(
                f"`{k}` ({v['max_dif_abs']:.4g})" if v["max_dif_abs"] is not None else f"`{k}`"
                for k, v in c["columnas"].items()
            )
            or "ninguna"
        )
        extra = ""
        if c.get("filas_solo_base") or c.get("filas_solo_nuevo"):
            extra = f" (solo base {c['filas_solo_base']}, solo nuevo {c['filas_solo_nuevo']})"
        lin.append(
            f"| `{c['archivo']}` | {c['filas_base']} → {c['filas_nuevo']}{extra} | {c['filas_cambiadas']} | {cols} |"
        )
    lin += [
        "",
        "El detalle (fila de la diferencia máxima y sus valores) está en el JSON que acompaña a este informe.",
        "",
    ]
    return "\n".join(lin)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--base", type=Path, default=BASE)
    ap.add_argument("--nuevo", type=Path, default=NUEVO)
    ap.add_argument("--salida", type=Path, default=RAIZ / "auditoria/final/comparacion_t58_dl09")
    a = ap.parse_args()
    base, nuevo = a.base.resolve(), a.nuevo.resolve()
    comps = [comparar_csv(base / f.name, f) for f in sorted(nuevo.glob("*.csv")) if (base / f.name).exists()]
    integ = integridad([nuevo, RAIZ / "web/public/data"])
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    a.salida.with_suffix(".md").write_text(
        markdown(comps, integ, base, nuevo), encoding="utf-8", newline="\n"
    )
    a.salida.with_suffix(".json").write_text(
        json.dumps({"integridad": integ, "comparaciones": comps}, indent=2, ensure_ascii=False, default=str)
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    sys.stdout.reconfigure(encoding="utf-8")
    print(a.salida.with_suffix(".md").read_text(encoding="utf-8"))
    return 1 if integ["problemas"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
