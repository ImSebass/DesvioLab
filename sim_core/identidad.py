"""Identidad científica de las corridas y manifiestos de resultados (DL-15; hallazgos H-08 y H-21).

`run_id` (CLAUDE.md §5) identifica una corrida **dentro del contrato**: no ve las opciones que viven fuera de
`ConfigCorrida` (`rechazo`, `conocer_cinetica`, `rango_q0`, `extensiones`, `nominal`, umbrales), así que dos
corridas con el mismo `run_id` pueden ser científicamente distintas (p. ej. la sensibilidad «lote recién
cosechado»). `experiment_id` cierra ese hueco: es la huella SHA-256 de la configuración **efectiva**
completa más la versión del contrato y la del núcleo numérico. No sustituye a `run_id` ni cambia el
contrato; se registra en los manifiestos y en `metadatos.json`.

`huella_nucleo()` resume el código que determina los números (ecuaciones, integrador, estrategias,
métricas, estadística). Un cambio en `api.py` o en el asistente no la altera; uno en `model.py` sí.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from sim_core.contracts import CONTRACT_VERSION, ConfigCorrida

RAIZ = Path(__file__).resolve().parents[1]

# Módulos que determinan los resultados numéricos (los demás son transporte, interfaz o agentes LLM)
MODULOS_NUCLEO = (
    "acierto.py",
    "disruptions.py",
    "experiments.py",
    "extensiones.py",
    "integrator.py",
    "metrics.py",
    "model.py",
    "params.py",
    "simulate.py",
    "stats.py",
    "strategies.py",
    "agent_surrogate.py",
    "trust.py",
)


def _canonico(valor: Any) -> Any:
    if dataclasses.is_dataclass(valor) and not isinstance(valor, type):
        return {k: _canonico(v) for k, v in dataclasses.asdict(valor).items()}
    if isinstance(valor, dict):
        return {str(k): _canonico(v) for k, v in sorted(valor.items())}
    if isinstance(valor, (list, tuple)):
        return [_canonico(v) for v in valor]
    if isinstance(valor, bool) or valor is None or isinstance(valor, str):
        return valor
    if isinstance(valor, (int, float)):
        return float(valor)
    return str(valor)


def huella_nucleo(raiz: Path = RAIZ) -> str:
    """SHA-256 (16 hex) de los módulos del núcleo, con finales de línea normalizados a LF."""
    h = hashlib.sha256()
    for nombre in MODULOS_NUCLEO:
        ruta = raiz / "sim_core" / nombre
        h.update(nombre.encode("utf-8") + b"\0")
        h.update(ruta.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def experiment_id(config: ConfigCorrida, *, nucleo: str | None = None, **opciones: Any) -> str:
    """Identidad de la configuración efectiva: `ConfigCorrida` + opciones de `simular` + versiones.

    `opciones` son los argumentos con nombre de `simular` que cambian el resultado (`rechazo`,
    `conocer_cinetica`, `rango_q0`, `extensiones`, `nominal`, umbrales). Las decisiones humanas no entran:
    pertenecen a una sesión (`sesion_id`), no al experimento.
    """
    datos = {
        "contrato": CONTRACT_VERSION,
        "nucleo": nucleo or huella_nucleo(),
        "config": _canonico(config),
        "opciones": _canonico(dict(opciones)),
    }
    texto = json.dumps(datos, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "exp-" + hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def sha256_archivo(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _git(*args: str, raiz: Path = RAIZ) -> str | None:
    try:
        salida = subprocess.run(
            ["git", *args], cwd=raiz, capture_output=True, text=True, check=True, timeout=30
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return salida.stdout.strip()


def cambios_nucleo_desde(commit: str, raiz: Path = RAIZ) -> list[str] | None:
    """Módulos del núcleo que cambiaron entre `commit` y el árbol de trabajo (None si git no responde)."""
    salida = _git("diff", "--name-only", commit, "--", *(f"sim_core/{m}" for m in MODULOS_NUCLEO), raiz=raiz)
    if salida is None:
        return None
    return sorted(linea for linea in salida.splitlines() if linea.strip())


def traducir_commit(
    commit: str | None, raiz: Path = RAIZ, mapa_saneamiento: Path | None = None
) -> str | None:
    """Hash vigente de un commit citado en un metadatos.json anterior al saneamiento del historial.

    El saneamiento de 2026-12-08 reescribió la rama de consolidación; los metadatos.json conservan el hash
    con el que se generaron (solo export.py los escribe). `auditoria/final/mapa_hashes_saneamiento.txt`
    (u otra ruta en `mapa_saneamiento`) traduce los hashes cortos antiguos a los nuevos.
    """
    if not commit:
        return commit
    mapa = mapa_saneamiento or (raiz / "auditoria" / "final" / "mapa_hashes_saneamiento.txt")
    if mapa.exists():
        for linea in mapa.read_text(encoding="utf-8").splitlines():
            partes = linea.split()
            if len(partes) == 2 and commit.startswith(partes[0]) and partes[1] != "0000000":
                return partes[1]
    return commit


def manifiesto_directorio(
    directorio: Path, raiz: Path = RAIZ, metadatos: Path | None = None
) -> dict[str, Any]:
    """Huella de cada archivo de un directorio de resultados, con el commit que lo generó (metadatos.json).

    `metadatos` es el `metadatos.json` de la ejecución que escribió el directorio; por defecto se busca en el
    propio directorio y en su subcarpeta `datos/` (AI-04).
    """
    archivos = sorted(p for p in directorio.rglob("*") if p.is_file())
    if metadatos is None:
        candidatos = (directorio / "metadatos.json", directorio / "datos" / "metadatos.json")
        metadatos = next((m for m in candidatos if m.exists()), candidatos[0])
    meta_ruta = metadatos
    meta = json.loads(meta_ruta.read_text(encoding="utf-8")) if meta_ruta.exists() else {}
    commit_registrado = meta.get("git_commit")
    commit = traducir_commit(commit_registrado, raiz)
    return {
        "directorio": directorio.relative_to(raiz).as_posix(),
        "metadatos": meta_ruta.relative_to(raiz).as_posix() if meta_ruta.exists() else None,
        "generado_en_commit": commit,
        "commit_en_metadatos": commit_registrado,
        "arbol_limpio_al_generar": meta.get("git_arbol_limpio"),
        "contrato_al_generar": meta.get("contract_version"),
        "cambios_nucleo_desde_generacion": cambios_nucleo_desde(commit, raiz) if commit else None,
        "archivos": {p.relative_to(directorio).as_posix(): sha256_archivo(p) for p in archivos},
    }
