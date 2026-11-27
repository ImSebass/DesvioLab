"""Funciones para regenerar los fixtures históricos del tablero."""

import json
import math
from dataclasses import replace
from itertools import pairwise
from pathlib import Path
from random import Random

from sim_core import contracts as c
from sim_core.params import (
    ALPHA,
    C_0_INICIAL,
    CELSIUS_A_KELVIN,
    FACTOR_DURACION_MAX,
    FACTOR_DURACION_MIN,
    I0_KG,
    INICIO_DISRUPCION_MAX_H,
    INICIO_DISRUPCION_MIN_H,
    L_KM,
    L_P_KM,
    Q0_MAX,
    Q0_MIN,
    Q_D,
    Q_MIN_D,
    Q_MIN_E,
    R_G_J_MOL_K,
    T_REF_C,
    T_REF_K,
    TAU_U_H,
    V0_KMH,
    obtener_escenario,
)

from .geografia import coordenada

DATOS = Path(__file__).resolve().parents[1] / "public/data/mock"
VIAJE_BASE = "fresa-D3-E3-r007"
# Capacidad y duración nominal de sim_core.params (fuente única, T-11); nombres cortos del tablero
_NOMBRES_ESCENARIO = {
    "D0": "Operación normal",
    "D1": "Retraso moderado",
    "D2": "Retraso severo",
    "D3": "Bloqueo vial total",
    "D4": "Falla de la cadena de frío",
}
ESCENARIOS = {
    esc: (obtener_escenario(esc).c_disrupcion, obtener_escenario(esc).duracion_nominal_h, nombre)
    for esc, nombre in _NOMBRES_ESCENARIO.items()
}
_T_FALLA_C = obtener_escenario("D4").temp_disrupcion_c


def leer(ruta):
    return json.loads((DATOS / f"{ruta}.json").read_text(encoding="utf-8"))


def ejemplo(tipo):
    return c.desde_dict(tipo, leer(f"ejemplos/{tipo.__name__}"))


def id_corrida(config):
    return f"{config.producto}-{config.escenario}-{config.estrategia}-r{config.replica:03d}"


def resumir(corrida):
    cfg, ind = corrida.config, corrida.indicadores
    return c.ResumenCorrida(
        corrida.run_id,
        cfg.producto,
        cfg.escenario,
        cfg.estrategia,
        cfg.replica,
        corrida.estado,
        ind.valor_recuperado_pct,
        ind.desperdicio_pct,
        ind.indice_resiliencia,
    )


def recomendacion(estado):
    if estado == ejemplo(c.EstadoAgente):
        return ejemplo(c.RecomendacionAgente)
    calidad = estado.q_est_reporte if estado.q_est_reporte is not None else estado.q_est
    continuar = min(1, calidad) if calidad >= estado.q_min_e else 0.0
    desviar = min(1, estado.alpha * estado.q_en_pamplona) if estado.q_en_pamplona >= estado.q_min_d else 0.0
    accion = "continuar" if continuar >= desviar else "desviar"
    porcentajes = [f"{valor:.1%}".replace(".", ",") for valor in (continuar, desviar)]
    justificacion = (
        f"Valor esperado al continuar a Bucaramanga: {porcentajes[0]}. "
        f"Valor esperado al desviar a Pamplona: {porcentajes[1]}. "
        f"Según los umbrales de aceptación y el reporte disponible, recomiendo {accion}."
    )
    return c.RecomendacionAgente(accion, continuar, desviar, justificacion, 0.78, t_h=estado.t_h)


def crear_corrida(config, parametros, decision=None, *, paso=None):
    if not 0 < config.dt_h <= config.tf_h or config.tf_h / config.dt_h > 2000 or config.tf_h > 720:
        raise c.ContratoInvalido("Se requiere 0 < dt_h ≤ tf_h ≤ 720 y un máximo de 2000 pasos")
    for valor, nombre in ((config.q0, "q0"), (config.confianza_inicial, "confianza_inicial")):
        if valor is not None and not 0 <= valor <= 1:
            raise c.ContratoInvalido(f"{nombre} debe estar entre 0 y 1")
    for valor, nombre in (
        (config.inicio_disrupcion_h, "inicio_disrupcion_h"),
        (config.duracion_disrupcion_h, "duracion_disrupcion_h"),
        (config.tau_h_h, "tau_h_h"),
    ):
        if valor is not None and valor < 0:
            raise c.ContratoInvalido(f"{nombre} no puede ser negativo")
    base = config == ejemplo(c.ConfigCorrida)
    capacidad, nominal, nombre = ESCENARIOS[config.escenario]
    hay_incidente = config.escenario != "D0"
    frio = config.escenario == "D4"
    aleatorio = Random(config.semilla)
    inicio = (
        (
            config.inicio_disrupcion_h
            if config.inicio_disrupcion_h is not None
            else (
                2.0 if base else round(aleatorio.uniform(INICIO_DISRUPCION_MIN_H, INICIO_DISRUPCION_MAX_H), 2)
            )
        )
        if hay_incidente
        else None
    )
    duracion = (
        (
            config.duracion_disrupcion_h
            if config.duracion_disrupcion_h is not None
            else (
                36.0
                if base
                else round(nominal * aleatorio.uniform(FACTOR_DURACION_MIN, FACTOR_DURACION_MAX), 2)
            )
        )
        if hay_incidente
        else None
    )
    fin = inicio + duracion if inicio is not None else 0.0
    q0 = (
        config.q0 if config.q0 is not None else (1.0 if base else round(aleatorio.uniform(Q0_MIN, Q0_MAX), 4))
    )
    k_ref = parametros.k_ref_h
    k_caliente = k_ref * math.exp(
        parametros.ea_kj_mol * 1000 / R_G_J_MOL_K * (1 / T_REF_K - 1 / (_T_FALLA_C + CELSIUS_A_KELVIN))
    )
    run_id = id_corrida(config)
    inicio_lento = max(L_P_KM / V0_KMH, inicio or 0)
    restante_lento = max(0, L_KM - V0_KMH * inicio_lento)
    recorrido_lento = V0_KMH * capacidad * max(0, fin - inicio_lento)
    llegada_principal = L_KM / V0_KMH
    if capacidad < 1 and restante_lento and fin > inicio_lento:
        if capacidad and recorrido_lento >= restante_lento:
            llegada_principal = inicio_lento + restante_lento / (V0_KMH * capacidad)
        else:
            llegada_principal = fin + (restante_lento - recorrido_lento) / V0_KMH

    def posicion(t):
        normal = min(t, L_P_KM / V0_KMH)
        afectado = max(0, min(t, fin) - max(L_P_KM / V0_KMH, inicio or 0))
        return min(L_KM, V0_KMH * (normal + max(0, t - normal) - (1 - capacidad) * afectado))

    def calidad(t):
        caliente = max(0, min(t, fin) - (inicio or 0)) if frio else 0.0
        return q0 * math.exp(-k_ref * (t - caliente) - k_caliente * caliente)

    pasos = math.ceil(config.tf_h / (paso or config.dt_h))
    reloj = {round(min(config.tf_h, i * (paso or config.dt_h)), 8) for i in range(pasos + 1)}
    reloj.update(
        t for t in (inicio, fin, L_P_KM / V0_KMH, config.tf_h) if t is not None and 0 <= t <= config.tf_h
    )

    def condiciones(t):
        activa = inicio is not None and inicio <= t < fin
        x = posicion(t)
        k = k_caliente if activa and frio else k_ref
        c_actual = capacidad if activa else 1.0
        if x >= L_KM:
            restante = 0.0
        elif c_actual:
            restante = (max(L_P_KM - x, 0) + max(L_KM - max(L_P_KM, x), 0) / c_actual) / V0_KMH
        else:
            restante = math.inf
        return activa, x, k, c_actual, calidad(t) * math.exp(-k * restante)

    candidatos = [t for t in sorted(reloj) if t < llegada_principal and condiciones(t)[-1] < Q_D]
    alerta = 2.5 if base else (candidatos[0] if candidatos else None)
    if alerta is not None:
        reloj.add(alerta)
    recomendaciones = []
    decisiones = []
    if decision is not None and (
        config.estrategia != "E3" or alerta is None or not alerta <= decision.t_decision_h <= config.tf_h
    ):
        raise c.ContratoInvalido("La decisión requiere una alerta E3 y un instante dentro de la corrida")
    if config.estrategia == "E3" and alerta is not None:
        if base:
            rec = ejemplo(c.RecomendacionAgente)
        else:
            activa, x, k, cap, estimada = condiciones(alerta)
            reporte = calidad(alerta) * math.exp(-k * (max(0, fin - alerta) + (L_KM - x) / V0_KMH))
            rec = recomendacion(
                c.EstadoAgente(
                    run_id,
                    alerta,
                    config.producto,
                    calidad(alerta),
                    estimada,
                    reporte,
                    calidad(alerta + abs(L_P_KM - x) / V0_KMH),
                    x,
                    abs(L_P_KM - x),
                    L_KM - x,
                    cap,
                    _T_FALLA_C if activa and frio else T_REF_C,
                    k,
                    c.ReporteVia(cap == 0, inicio, duracion, cap),
                )
            )
        recomendaciones.append(rec)
        t_decision = min(config.tf_h, alerta + (config.tau_h_h if config.tau_h_h is not None else 1.1))
        decisiones.append(
            decision
            or (
                ejemplo(c.DecisionOperador)
                if base
                else c.DecisionOperador(
                    run_id,
                    alerta,
                    t_decision,
                    rec.accion,
                    rec.accion,
                    "operador",
                    t_decision - alerta,
                    confianza_operador=config.confianza_inicial
                    if config.confianza_inicial is not None
                    else C_0_INICIAL,
                    aceptada=True,  # T-48: el operador del fixture acepta la recomendación
                )
            )
        )
    if config.estrategia == "E2" and alerta is not None:
        decisiones.append(c.DecisionOperador(run_id, alerta, alerta, None, "desviar", "regla", 0.0))
    tomada = decisiones[-1] if decisiones else None
    desvio = bool(tomada and tomada.accion_tomada == "desviar")
    x_decision = posicion(tomada.t_decision_h) if tomada else 0.0
    if tomada:
        reloj.add(tomada.t_decision_h)

    # El tiempo de llegada solo compone la trayectoria ilustrativa de los fixtures.
    llegada = tomada.t_decision_h + abs(x_decision - L_P_KM) / V0_KMH if desvio else llegada_principal
    if llegada <= config.tf_h:
        reloj.add(llegada)
    eventos = [c.Evento(0.0, "despacho", "Despacho desde Cúcuta")]
    if inicio is not None:
        eventos.extend(
            [
                c.Evento(inicio, "inicio_falla_frio" if frio else "inicio_disrupcion", nombre),
                c.Evento(
                    fin, "fin_falla_frio" if frio else "fin_disrupcion", "Operación normal restablecida"
                ),
            ]
        )
    if alerta is not None:
        eventos.append(c.Evento(alerta, "alerta", "Calidad estimada bajo el umbral de decisión"))
    if recomendaciones:
        eventos.append(c.Evento(alerta, "recomendacion", recomendaciones[-1].justificacion))
    if tomada:
        if tomada.escalado:
            eventos.append(c.Evento(tomada.t_decision_h, "escalamiento", "La decisión pasó al supervisor"))
        eventos.append(c.Evento(tomada.t_decision_h, "decision", tomada.accion_tomada.capitalize()))
    q_llegada = calidad(llegada)
    perdida = q_llegada < (Q_MIN_D if desvio else Q_MIN_E)
    if llegada <= config.tf_h:
        eventos.append(
            c.Evento(
                llegada,
                "llegada_pamplona" if desvio else "llegada_bucaramanga",
                "Llegada a Pamplona" if desvio else "Llegada a Bucaramanga",
            )
        )
        if perdida:
            eventos.append(c.Evento(llegada, "rechazo", "Lote bajo el mínimo de aceptación"))
    eventos.append(c.Evento(config.tf_h, "fin_simulacion", "Fin de la corrida"))
    serie = []
    for t in sorted(reloj):
        activa, x, k, cap, estimada = condiciones(t)
        desviando = desvio and t >= tomada.t_decision_h
        y = min(abs(x_decision - L_P_KM), V0_KMH * (t - tomada.t_decision_h)) if desviando else 0.0
        if desviando:
            x = x_decision
        descargado = min(max(0, t - llegada) / TAU_U_H, 1) * I0_KG
        inventario = I0_KG - descargado
        e = descargado if not perdida and not desvio else 0.0
        r = descargado if not perdida and desvio else 0.0
        w = descargado if perdida else 0.0
        q = calidad(t)
        s_e, s_r = e * q_llegada, r * q_llegada
        valor = (
            ((ALPHA if desviando else 1) * inventario * q + s_e + ALPHA * s_r) / (I0_KG * q0) if q0 else 0.0
        )
        valores = [
            t,
            x,
            y,
            inventario,
            e,
            r,
            w,
            s_e,
            s_r,
            q,
            estimada,
            cap,
            int(_T_FALLA_C) if activa and frio else int(T_REF_C),
            k,
        ]
        serie.append(
            c.PuntoSerie(
                *[round(v, 6) for v in valores],
                int(desviando),
                int(perdida and t >= llegada),
                estimada < Q_D and t < llegada and not desviando,
                round(valor, 6),
            )
        )
    if base and decision is None:
        serie = [ejemplo(c.PuntoSerie) if p.t_h == 10 else p for p in serie]
    ultimo = serie[-1]
    aprovechado = ultimo.entregado_kg + ultimo.rescatado_kg
    q_media = (ultimo.s_e + ultimo.s_r) / aprovechado if aprovechado else None
    ir = sum((a.valor_rel + b.valor_rel) * (b.t_h - a.t_h) / 2 for a, b in pairwise(serie)) / config.tf_h
    estado = (
        ("perdido" if perdida else "rescatado" if desvio else "entregado")
        if llegada <= config.tf_h
        else (
            "desviado" if desvio else "detenido" if ultimo.c == 0 and ultimo.x_km >= L_P_KM else "en_transito"
        )
    )
    destino = {"perdido": "perdido", "rescatado": "pamplona", "entregado": "bucaramanga"}.get(
        estado, "en_transito"
    )
    ind = c.Indicadores(
        round(100 * (ultimo.s_e + ALPHA * ultimo.s_r) / (I0_KG * q0), 3) if q0 else 0.0,
        ultimo.perdido_kg / 10,
        aprovechado / 10,
        round(100 * (q0 - (q_media or 0)), 3),
        q_media,
        round(ir, 4),
        destino,
        desvio,
        tomada.t_decision_h if tomada else None,
        (calidad(llegada_principal) >= Q_MIN_E) if desvio else None,
        (tomada.accion_tomada == recomendaciones[-1].accion) if recomendaciones else None,
    )
    if base and (decision is None or decision.accion_tomada == "continuar"):
        ind = replace(ejemplo(c.Indicadores), t_decision_h=tomada.t_decision_h)
    return c.ResultadoCorrida(
        run_id,
        config,
        parametros,
        q0,
        inicio,
        duracion,
        serie,
        sorted((e for e in eventos if e.t_h <= config.tf_h), key=lambda e: e.t_h),
        recomendaciones,
        decisiones,
        ind,
        estado,
    )


def telemetria(corrida):
    mensajes = []
    for p in corrida.serie:
        km = p.x_km if not p.delta else p.x_km + (p.y_km if p.x_km < L_P_KM else -p.y_km)
        lat, lon = coordenada(km)
        if corrida.run_id == VIAJE_BASE and p.t_h == 2.5 and not p.delta:
            mensajes.append(ejemplo(c.MensajeTelemetria))
        else:
            mensajes.append(
                c.MensajeTelemetria(
                    corrida.run_id,
                    p.t_h,
                    p.x_km,
                    round(lat, 6),
                    round(lon, 6),
                    p.temp_c,
                    p.q,
                    p.q_est,
                    p.alerta,
                    91.0,
                )
            )
    return mensajes
