"""rc.3 (AS-01): identidad del cliente para los límites de uso detrás de un proxy (X-Forwarded-For).

Verificación local con cabeceras simuladas. No comprueba la infraestructura de Render, que solo se puede
verificar desplegando (docs/gestion/HANDOFF.md).
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")

from starlette.requests import Request

from sim_core.api import cliente_de_solicitud


def _solicitud(par: str | None, **cabeceras: str) -> Request:
    alcance = {
        "type": "http",
        "method": "GET",
        "path": "/api/salud",
        "headers": [(k.replace("_", "-").lower().encode(), v.encode()) for k, v in cabeceras.items()],
        "client": (par, 40000) if par else None,
    }
    return Request(alcance)


def test_por_defecto_se_ignoran_las_cabeceras() -> None:
    r = _solicitud("8.8.8.8", x_forwarded_for="1.1.1.1")
    assert cliente_de_solicitud(r, confiar_proxy=False) == "8.8.8.8"


def test_conexion_directa_desde_internet_no_puede_suplantar() -> None:
    """Con el proxy de confianza activo, un par público con XFF falso cuenta por su propia dirección."""
    r = _solicitud("8.8.8.8", x_forwarded_for="10.9.9.9", cf_connecting_ip="1.2.3.4")
    assert cliente_de_solicitud(r, confiar_proxy=True) == "8.8.8.8"


def test_tras_el_proxy_se_usa_la_entrada_que_anade_el_proxy() -> None:
    """El cliente envía su propio XFF («1.1.1.1»); el proxy añade la dirección real a la derecha."""
    r = _solicitud("10.0.0.2", x_forwarded_for="1.1.1.1, 198.51.100.20")
    assert cliente_de_solicitud(r, confiar_proxy=True) == "198.51.100.20"


def test_dos_proxies_de_confianza(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cadena cliente → borde → balanceador: con 2 saltos declarados, la penúltima entrada."""
    monkeypatch.setenv("DESVIOLAB_PROXIES_DE_CONFIANZA", "2")
    r = _solicitud("10.0.0.2", x_forwarded_for="6.6.6.6, 198.51.100.20, 172.16.5.5")
    assert cliente_de_solicitud(r, confiar_proxy=True) == "198.51.100.20"
    corta = _solicitud("10.0.0.2", x_forwarded_for="198.51.100.20")
    assert cliente_de_solicitud(corta, confiar_proxy=True) == "10.0.0.2"  # cadena incompleta: el par


def test_cabecera_del_borde_tiene_prioridad(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DESVIOLAB_CABECERA_IP_CLIENTE", "cf-connecting-ip")
    r = _solicitud("10.0.0.2", x_forwarded_for="1.1.1.1, 172.70.1.1", cf_connecting_ip="198.51.100.20")
    assert cliente_de_solicitud(r, confiar_proxy=True) == "198.51.100.20"
    sin = _solicitud("10.0.0.2", x_forwarded_for="1.1.1.1, 198.51.100.21")
    assert cliente_de_solicitud(sin, confiar_proxy=True) == "198.51.100.21"  # respaldo: XFF


@pytest.mark.parametrize(
    "valor",
    ["", "   ", "no-es-ip", "1.1.1.1, ", "1.1.1.1, <script>", "999.1.1.1", "x" * 500, "1.1.1.1,,,"],
)
def test_cabeceras_manipuladas_no_crean_identidades_arbitrarias(valor: str) -> None:
    """Basura o entradas vacías: cuenta el par (el proxy), nunca una clave inventada por el cliente."""
    r = _solicitud("10.0.0.2", x_forwarded_for=valor)
    resultado = cliente_de_solicitud(r, confiar_proxy=True)
    assert resultado == "10.0.0.2"
    assert len(resultado) <= 64


def test_ipv6_y_puertos_se_normalizan() -> None:
    # CL-05: una IPv6 cuenta por su prefijo /64
    assert (
        cliente_de_solicitud(_solicitud("::1", x_forwarded_for="[2001:db8::1]:443"), True) == "2001:db8::/64"
    )


def test_cl05_ipv6_del_mismo_64_comparten_identidad() -> None:
    a = cliente_de_solicitud(_solicitud("::1", x_forwarded_for="2001:db8:1:2::a"), True)
    b = cliente_de_solicitud(_solicitud("::1", x_forwarded_for="2001:db8:1:2:ffff::b"), True)
    otro = cliente_de_solicitud(_solicitud("::1", x_forwarded_for="2001:db8:1:3::a"), True)
    assert a == b == "2001:db8:1:2::/64"
    assert otro != a


def test_cl05_ipv4_mapeada_cuenta_como_ipv4() -> None:
    assert cliente_de_solicitud(_solicitud("::ffff:203.0.113.7"), False) == "203.0.113.7"
    assert (
        cliente_de_solicitud(_solicitud("127.0.0.1", x_forwarded_for="198.51.100.9:5000"), True)
        == "198.51.100.9"
    )


def test_rotar_el_xff_no_evade_el_limite_si_el_proxy_anade_la_ip_real() -> None:
    """Un atacante que cambia su XFF en cada solicitud obtiene siempre la misma identidad."""
    identidades = {
        cliente_de_solicitud(_solicitud("10.0.0.2", x_forwarded_for=f"7.7.7.{i}, 198.51.100.20"), True)
        for i in range(50)
    }
    assert identidades == {"198.51.100.20"}


def test_proxy_en_el_espacio_compartido_rfc6598() -> None:
    """Sospecha de la auditoría rc.3: un proxy interno en 100.64.0.0/10 también es de confianza."""
    r = _solicitud("100.70.1.2", x_forwarded_for="1.1.1.1, 198.51.100.20")
    assert cliente_de_solicitud(r, confiar_proxy=True) == "198.51.100.20"


def test_diagnostico_solo_registra_huellas(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """AS-01R: el diagnóstico de cabeceras nunca escribe una IP en claro y está apagado por defecto."""
    r = _solicitud("10.0.0.2", x_forwarded_for="203.0.113.7, 198.51.100.20", cf_connecting_ip="198.51.100.20")
    with caplog.at_level("WARNING", logger="desviolab.diagnostico_ip"):
        cliente_de_solicitud(r, confiar_proxy=True)
    assert not caplog.records
    monkeypatch.setenv("DESVIOLAB_DIAGNOSTICO_XFF", "1")
    with caplog.at_level("WARNING", logger="desviolab.diagnostico_ip"):
        cliente_de_solicitud(r, confiar_proxy=True)
    texto = caplog.text
    assert "par_interno=True" in texto and "cf-connecting-ip" in texto
    for ip in ("10.0.0.2", "203.0.113.7", "198.51.100.20"):
        assert ip not in texto
