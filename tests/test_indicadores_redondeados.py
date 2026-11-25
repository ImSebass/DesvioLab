"""CLAUDE.md §7 (FIX03, opción A): las pruebas estadísticas operan SIEMPRE sobre los indicadores
redondeados de metrics.py (4 decimales en %, 6 en IR), que son la resolución efectiva de los empates."""

from __future__ import annotations

from collections.abc import Sequence

import pytest

from sim_core import experiments
from sim_core.contracts import ConfigCorrida
from sim_core.simulate import simular

DECIMALES = {"valor_recuperado_pct": 4, "desperdicio_pct": 4, "indice_resiliencia": 6}


def _redondeado(valor: float, decimales: int) -> bool:
    return valor == round(valor, decimales)


def test_metrics_publica_indicadores_redondeados() -> None:
    for escenario in ("D0", "D3", "D4"):
        for estrategia in ("E1", "E2", "E3"):
            ind = simular(
                ConfigCorrida(
                    producto="pollo",
                    escenario=escenario,
                    estrategia=estrategia,  # type: ignore[arg-type]
                    semilla=45,
                    replica=3,
                )
            ).indicadores
            for nombre, dec in DECIMALES.items():
                assert _redondeado(getattr(ind, nombre), dec), (escenario, estrategia, nombre)


def test_stats_recibe_indicadores_redondeados(monkeypatch: pytest.MonkeyPatch) -> None:
    """Falla si el experimento pasa a stats indicadores sin redondear."""
    recibidas: list[tuple[str, dict[str, Sequence[float]]]] = []
    original = experiments.evaluar_escenario

    def espia(*args: object, **kwargs: object):  # type: ignore[no-untyped-def]
        recibidas.append((str(kwargs["indicador"]), kwargs["series_por_estrategia"]))  # type: ignore[arg-type]
        return original(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(experiments, "evaluar_escenario", espia)
    experiments.ejecutar_experimento_producto(producto="fresa", replicas=3, escenarios=("D2", "D3"))
    assert recibidas
    for indicador, series in recibidas:
        for valores in series.values():
            assert all(_redondeado(v, DECIMALES[indicador]) for v in valores), indicador
