"""Manifiesto de los resultados publicados (DL-15, H-21): huella SHA-256 de cada archivo de datos, commit
que lo generó y módulos del núcleo numérico que cambiaron desde entonces.

No regenera nada ni llama a la red. Escribe `auditoria/final/manifiesto_resultados.json`.

    python scripts/manifiesto_resultados.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from sim_core.contracts import CONTRACT_VERSION  # noqa: E402
from sim_core.identidad import huella_nucleo, manifiesto_directorio  # noqa: E402

DIRECTORIOS = (
    "docs/04_resultados_articulo/datos",
    "docs/04_resultados_articulo/figuras",
    "docs/04_resultados_articulo/sensibilidad/q0_095_100",
    "docs/04_resultados_articulo/sensibilidad/q0_095_100_rechazo_contraria",
    "web/public/data",
)
# Las figuras y la exportación web las escribe el mismo paso que datos/ (correr_experimentos.py); sus
# metadatos de ejecución son los de datos/ (AI-04)
METADATOS_DE = {
    "docs/04_resultados_articulo/figuras": "docs/04_resultados_articulo/datos/metadatos.json",
    "web/public/data": "docs/04_resultados_articulo/datos/metadatos.json",
}
# Archivos de datos/ que escribe otro script, después del paso que registra metadatos.json
OTRA_EJECUCION = {
    "docs/04_resultados_articulo/datos": {
        "script": "scripts/explorar_frontera.py",
        "archivos": ["frontera_q0_duracion.csv", "frontera_resumen.csv"],
        "nota": "No escribe metadatos.json: su commit de generación es el de confirmación de esos archivos.",
    }
}


def ultimo_commit(directorio: str) -> str | None:
    """Commit que confirmó por última vez el directorio (para los que no llevan metadatos.json)."""
    r = subprocess.run(
        ["git", "log", "-1", "--format=%h", "--", directorio],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    )
    return r.stdout.strip() or None


def main() -> int:
    salida = {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "contrato_actual": CONTRACT_VERSION,
        "huella_nucleo_actual": huella_nucleo(),
        "directorios": [
            {
                **manifiesto_directorio(
                    RAIZ / d, metadatos=RAIZ / METADATOS_DE[d] if d in METADATOS_DE else None
                ),
                "confirmado_en_commit": ultimo_commit(d),
                **(
                    {
                        "otra_ejecucion": {
                            **OTRA_EJECUCION[d],
                            "confirmado_en_commit": ultimo_commit(f"{d}/{OTRA_EJECUCION[d]['archivos'][0]}"),
                        }
                    }
                    if d in OTRA_EJECUCION
                    else {}
                ),
            }
            for d in DIRECTORIOS
            if (RAIZ / d).exists()
        ],
    }
    destino = RAIZ / "auditoria" / "final" / "manifiesto_resultados.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    for d in salida["directorios"]:
        print(
            f"{d['directorio']}: {len(d['archivos'])} archivos, generado en {d['generado_en_commit']}, "
            f"confirmado en {d['confirmado_en_commit']}, "
            f"núcleo cambiado desde entonces: {d['cambios_nucleo_desde_generacion']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
