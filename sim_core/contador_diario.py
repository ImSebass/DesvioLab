"""Contador diario persistente de llamadas al proveedor del asistente (rc.3, AI-09).

Hasta rc.2 el tope diario (`DESVIOLAB_CHAT_MAX_DIA`) vivía en memoria: se reiniciaba con cada proceso y
no se compartía entre procesos (varios trabajadores de Uvicorn o un reinicio del servidor). Este módulo lo
guarda en un archivo JSON con bloqueo entre procesos:

- **Persistencia:** `{"fecha": "AAAA-MM-DD", "usadas": n}` en `DESVIOLAB_CONTADORES_DIR`
  (por defecto `logs/contadores/`, no versionado). Escritura atómica: archivo temporal + `os.replace`.
- **Concurrencia:** un archivo de bloqueo creado con `O_CREAT | O_EXCL` serializa a todos los procesos que
  comparten el disco. Un bloqueo de más de `BLOQUEO_VENCIDO_S` se considera abandonado (proceso caído).
- **Expiración:** el contador se reinicia al cambiar la fecha UTC.
- **Fallo de almacenamiento:** la reserva **falla cerrada**. Si no se puede leer, bloquear o escribir, no
  se llama al proveedor y la Sala responde con su plantilla (`contador_no_disponible`). La protección
  económica prevalece sobre la disponibilidad del chat.

Límite de la garantía: el contador es global para los procesos que comparten ese directorio. En el plan
gratuito de Render el disco es efímero y se borra con cada despliegue o reinicio, así que allí el tope
diario sigue pudiendo reiniciarse. Por eso el chat solo se publica con un proyecto sin facturación
(costo imposible) y un proveedor de pago exige un disco persistente (`docs/gestion/HANDOFF.md`).
"""

from __future__ import annotations

import contextlib
import json
import os
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DIRECTORIO_DEFAULT = RAIZ / "logs" / "contadores"
BLOQUEO_VENCIDO_S = 30.0
ESPERA_BLOQUEO_S = 5.0


class ContadorNoDisponible(Exception):
    """No se pudo leer, bloquear o escribir el contador: no se llama al proveedor (falla cerrada)."""


def directorio_contadores() -> Path:
    valor = os.environ.get("DESVIOLAB_CONTADORES_DIR", "").strip()
    return Path(valor) if valor else DIRECTORIO_DEFAULT


def hoy_utc() -> str:
    return datetime.now(UTC).date().isoformat()


class ContadorDiario:
    """Cuenta las llamadas de un día UTC, compartido por todos los procesos que usan el mismo archivo."""

    def __init__(self, nombre: str, directorio: Path | None = None, fecha=hoy_utc) -> None:
        self._directorio = directorio
        self._nombre = nombre
        self._fecha = fecha

    @property
    def ruta(self) -> Path:
        return (self._directorio or directorio_contadores()) / f"{self._nombre}.json"

    @contextlib.contextmanager
    def _bloqueo(self):
        ruta = self.ruta
        bloqueo = ruta.with_suffix(".lock")
        limite = time.monotonic() + ESPERA_BLOQUEO_S
        try:
            ruta.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ContadorNoDisponible(f"no se pudo crear el directorio del contador: {exc}") from exc
        token = f"{os.getpid()}-{uuid.uuid4().hex}".encode()
        while True:
            try:
                fd = os.open(bloqueo, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                try:
                    os.write(fd, token)
                finally:
                    os.close(fd)
                break
            except (FileExistsError, PermissionError):
                # En Windows, crear el archivo mientras otro proceso lo borra da PermissionError (borrado
                # pendiente): es el mismo caso «ocupado». Si el permiso falta de verdad, se agota la espera
                # y la reserva falla cerrada igual.
                with contextlib.suppress(OSError):
                    if time.time() - bloqueo.stat().st_mtime > BLOQUEO_VENCIDO_S:
                        # Bloqueo abandonado por un proceso caído. El rename es atómico: si dos procesos
                        # lo ven vencido, solo uno lo retira (auditoría rc.3, RC3-05).
                        retirado = bloqueo.with_name(f"{bloqueo.name}.vencido-{uuid.uuid4().hex}")
                        os.rename(bloqueo, retirado)
                        retirado.unlink()
                        continue
                if time.monotonic() > limite:
                    raise ContadorNoDisponible("el contador está bloqueado por otro proceso") from None
                time.sleep(0.01)
            except OSError as exc:
                raise ContadorNoDisponible(f"no se pudo bloquear el contador: {exc}") from exc
        try:
            yield
        finally:
            # Solo se borra el bloqueo propio (si otro proceso lo retiró por vencido, no se toca el suyo)
            with contextlib.suppress(OSError):
                if bloqueo.read_bytes() == token:
                    bloqueo.unlink()

    def _leer(self, hoy: str) -> int:
        ruta = self.ruta
        if not ruta.exists():
            return 0
        try:
            datos = json.loads(ruta.read_text(encoding="utf-8"))
            usadas = int(datos["usadas"])
            fecha = str(datos["fecha"])
        except (OSError, ValueError, KeyError, TypeError) as exc:
            # Un archivo corrupto no se interpreta como «0 usadas»: falla cerrada
            raise ContadorNoDisponible(f"contador ilegible: {exc}") from exc
        if usadas < 0:
            raise ContadorNoDisponible("contador negativo")
        return usadas if fecha == hoy else 0

    def _escribir(self, hoy: str, usadas: int) -> None:
        ruta = self.ruta
        temporal = ruta.with_suffix(f".{os.getpid()}.tmp")
        try:
            temporal.write_bytes(json.dumps({"fecha": hoy, "usadas": usadas}).encode("utf-8"))
            os.replace(temporal, ruta)
        except OSError as exc:
            with contextlib.suppress(OSError):
                temporal.unlink()
            raise ContadorNoDisponible(f"no se pudo guardar el contador: {exc}") from exc

    def reservar(self, limite: int) -> bool:
        """Suma una llamada si quedan en el día. False si se alcanzó el límite; ContadorNoDisponible si falla."""
        hoy = self._fecha()
        with self._bloqueo():
            usadas = self._leer(hoy)
            if usadas >= limite:
                return False
            self._escribir(hoy, usadas + 1)
            return True

    def usadas(self) -> int:
        hoy = self._fecha()
        with self._bloqueo():
            return self._leer(hoy)
