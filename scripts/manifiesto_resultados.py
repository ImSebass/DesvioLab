"""Manifiesto de los resultados publicados (DL-15, H-21): huella SHA-256 de cada archivo de datos, commit
que lo generó y módulos del núcleo numérico que cambiaron desde entonces.

No regenera nada ni llama a la red. Escribe `auditoria/final/manifiesto_resultados.json`.

    python scripts/manifiesto_resultados.py
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from sim_core.contracts import CONTRACT_VERSION  # noqa: E402
from sim_core.identidad import huella_nucleo, manifiesto_directorio  # noqa: E402

DIRECTORIOS = ("docs/04_resultados_articulo/datos", "web/public/data")


def main() -> int:
    salida = {
        "generado": datetime.now(UTC).isoformat(timespec="seconds"),
        "contrato_actual": CONTRACT_VERSION,
        "huella_nucleo_actual": huella_nucleo(),
        "directorios": [manifiesto_directorio(RAIZ / d) for d in DIRECTORIOS if (RAIZ / d).exists()],
    }
    destino = RAIZ / "auditoria" / "final" / "manifiesto_resultados.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(salida, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    for d in salida["directorios"]:
        print(
            f"{d['directorio']}: {len(d['archivos'])} archivos, commit {d['generado_en_commit']}, "
            f"núcleo cambiado desde entonces: {d['cambios_nucleo_desde_generacion']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
