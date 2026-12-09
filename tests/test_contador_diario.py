"""rc.3 (AI-09): tope diario del asistente persistente, compartido entre procesos y con falla cerrada."""

from __future__ import annotations

import multiprocessing
import os
import time
from pathlib import Path

import pytest

from sim_core.asistente import AsistenteSala, RespuestaProveedor
from sim_core.contador_diario import ContadorDiario, ContadorNoDisponible
from sim_core.contracts import ConfigCorrida, PreguntaSala
from sim_core.simulate import simular


def _reservar_en_proceso(directorio: str, limite: int, intentos: int, cola: multiprocessing.Queue) -> None:
    contador = ContadorDiario("chat_sala", Path(directorio))
    cola.put(sum(contador.reservar(limite) for _ in range(intentos)))


def test_persiste_entre_instancias_como_tras_un_reinicio(tmp_path: Path) -> None:
    primero = ContadorDiario("chat_sala", tmp_path)
    assert primero.reservar(3) and primero.reservar(3)
    reiniciado = ContadorDiario("chat_sala", tmp_path)  # proceso nuevo, mismo disco
    assert reiniciado.usadas() == 2
    assert reiniciado.reservar(3) and not reiniciado.reservar(3)


def test_expira_al_cambiar_el_dia_utc(tmp_path: Path) -> None:
    fecha = ["2026-12-09"]
    contador = ContadorDiario("chat_sala", tmp_path, fecha=lambda: fecha[0])
    assert contador.reservar(1) and not contador.reservar(1)
    fecha[0] = "2026-12-10"
    assert contador.reservar(1)


def test_procesos_concurrentes_no_superan_el_limite(tmp_path: Path) -> None:
    """4 procesos reales piden 10 llamadas cada uno con un límite global de 25: se conceden exactamente 25."""
    contexto = multiprocessing.get_context("spawn")
    cola = contexto.Queue()
    procesos = [
        contexto.Process(target=_reservar_en_proceso, args=(str(tmp_path), 25, 10, cola)) for _ in range(4)
    ]
    for p in procesos:
        p.start()
    concedidas = sum(cola.get(timeout=60) for _ in procesos)
    for p in procesos:
        p.join(timeout=60)
    assert concedidas == 25
    assert ContadorDiario("chat_sala", tmp_path).usadas() == 25


def test_archivo_corrupto_falla_cerrado(tmp_path: Path) -> None:
    (tmp_path / "chat_sala.json").write_text("{no es json", encoding="utf-8")
    with pytest.raises(ContadorNoDisponible):
        ContadorDiario("chat_sala", tmp_path).reservar(100)


def test_directorio_inutilizable_falla_cerrado(tmp_path: Path) -> None:
    archivo = tmp_path / "no_es_directorio"
    archivo.write_text("x", encoding="utf-8")
    with pytest.raises(ContadorNoDisponible):
        ContadorDiario("chat_sala", archivo).reservar(100)


def test_bloqueo_abandonado_se_recupera(tmp_path: Path) -> None:
    bloqueo = tmp_path / "chat_sala.lock"
    bloqueo.write_text("", encoding="utf-8")
    viejo = time.time() - 120
    os.utime(bloqueo, (viejo, viejo))
    assert ContadorDiario("chat_sala", tmp_path).reservar(1)
    assert not bloqueo.exists()


def test_bloqueo_vigente_de_otro_proceso_falla_cerrado(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from sim_core import contador_diario

    monkeypatch.setattr(contador_diario, "ESPERA_BLOQUEO_S", 0.2)
    (tmp_path / "chat_sala.lock").write_text("", encoding="utf-8")
    with pytest.raises(ContadorNoDisponible):
        ContadorDiario("chat_sala", tmp_path).reservar(1)


def test_no_borra_un_bloqueo_ajeno(tmp_path: Path) -> None:
    """RC3-05: si otro proceso retiró el bloqueo por vencido y creó el suyo, al salir no se borra el ajeno."""
    contador = ContadorDiario("chat_sala", tmp_path)
    bloqueo = tmp_path / "chat_sala.lock"
    with contador._bloqueo():
        bloqueo.write_bytes(b"otro-proceso")  # simula la sustitución del bloqueo
    assert bloqueo.read_bytes() == b"otro-proceso"


class _Proveedor:
    def __init__(self) -> None:
        self.llamadas = 0

    def __call__(self, *_a: object) -> RespuestaProveedor:
        self.llamadas += 1
        return RespuestaProveedor("Respuesta con el contexto.", 10, 5)


@pytest.fixture(scope="module")
def corrida():
    return simular(ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=42, replica=0))


def test_dos_servidores_comparten_el_tope_diario(
    corrida, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Dos asistentes (dos procesos o un reinicio) sobre el mismo directorio no duplican el tope."""
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA", "3")
    monkeypatch.setenv("DESVIOLAB_CONTADORES_DIR", str(tmp_path / "contadores"))
    proveedor = _Proveedor()
    a = AsistenteSala(proveedor, directorio_logs=tmp_path, permitir=True)
    b = AsistenteSala(proveedor, directorio_logs=tmp_path, permitir=True)
    fuentes = [
        (a if i % 2 else b).responder(
            corrida, PreguntaSala(corrida.run_id, 1.0, f"s{i}", f"pregunta {i}"), t_contexto=1.0, ciclo=None
        )
        for i in range(5)
    ]
    assert [r.fuente for r in fuentes] == ["llm", "llm", "llm", "plantilla", "plantilla"]
    assert fuentes[-1].motivo_plantilla == "limite_global" and proveedor.llamadas == 3


def test_contador_no_disponible_no_llama_al_proveedor(
    corrida, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    archivo = tmp_path / "ocupado"
    archivo.write_text("x", encoding="utf-8")
    monkeypatch.setenv("DESVIOLAB_CONTADORES_DIR", str(archivo))
    proveedor = _Proveedor()
    r = AsistenteSala(proveedor, directorio_logs=tmp_path, permitir=True).responder(
        corrida, PreguntaSala(corrida.run_id, 1.0, "s", "hola"), t_contexto=1.0, ciclo=None
    )
    assert (r.fuente, r.motivo_plantilla, proveedor.llamadas) == ("plantilla", "contador_no_disponible", 0)
