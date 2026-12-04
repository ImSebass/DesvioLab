import { describe, expect, it } from 'vitest';
import { L_KM, L_P_KM, MODO_RECHAZO, kmActual, textoRechazo } from './dominio';
import type { PuntoSerie } from './types/contracts';

const punto = (x_km: number, y_km: number, delta: 0 | 1) => ({ x_km, y_km, delta }) as PuntoSerie;

describe('kmActual', () => {
  it('sin desvío es la posición sobre la ruta principal', () => {
    expect(kmActual(punto(0, 0, 0))).toBe(0);
    expect(kmActual(punto(150, 0, 0))).toBe(150);
    expect(kmActual(punto(L_KM, 0, 0))).toBe(L_KM);
  });

  it('desvío antes de Pamplona: avanza hacia Pamplona', () => {
    expect(kmActual(punto(50, 10, 1))).toBe(60);
    expect(kmActual(punto(50, L_P_KM - 50, 1))).toBe(L_P_KM);
  });

  it('desvío después de Pamplona: regresa hacia Pamplona', () => {
    expect(kmActual(punto(130, 20, 1))).toBe(110);
    expect(kmActual(punto(130, 130 - L_P_KM, 1))).toBe(L_P_KM);
  });

  it('desvío exactamente en Pamplona: se queda en Pamplona', () => {
    expect(kmActual(punto(L_P_KM, 0, 1))).toBe(L_P_KM);
  });
});

describe('textoRechazo (T-48: rechazo «statu quo»)', () => {
  it('con el modo por defecto, rechazar nunca desvía: el camión sigue hacia Bucaramanga', () => {
    expect(MODO_RECHAZO).toBe('statu_quo');
    expect(textoRechazo('desviar')).toContain('no se desvía');
    expect(textoRechazo('desviar')).toContain('volverá a recomendar');
    expect(textoRechazo('continuar')).toContain('igual sigue su ruta hacia Bucaramanga');
  });

  it('con el modo de sensibilidad «contraria», el texto dice que hará lo contrario', () => {
    expect(textoRechazo('continuar', 'contraria')).toContain('desviar a pamplona');
  });
});

describe('vidaRemanente (T-58)', () => {
  it('es ln(Q/umbral)/k y 0 bajo el umbral', async () => {
    const { vidaRemanente, Q_MIN_E } = await import('./dominio');
    expect(vidaRemanente(0.85, 0.004)).toBeCloseTo(Math.log(0.85 / Q_MIN_E) / 0.004, 9);
    expect(vidaRemanente(0.69, 0.004)).toBe(0);
    expect(vidaRemanente(0.8, 0)).toBe(Infinity);
  });
});
