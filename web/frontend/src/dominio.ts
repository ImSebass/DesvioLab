import type { ConfigCorrida, EscenarioId, EstadoLote, EstrategiaId, Evento, ProductoId, PuntoSerie, ResultadoCorrida } from './types/contracts';

// Constantes de la ruta: espejo de sim_core/params.py (L_P_KM, L_KM); tests/test_fixtures_web.py las verifica (T-11)
export const L_P_KM = 80;
export const L_KM = 200;
// Umbrales y precio relativo: espejo de sim_core/params.py (Q_D, Q_MIN_E, Q_MIN_D, ALPHA), verificados igual (FIX07)
export const Q_D = 0.75;
export const Q_MIN_E = 0.70;
export const Q_MIN_D = 0.50;
export const ALPHA = 0.70;
// Copia de params.MODO_RECHAZO_OPERADOR_DEFAULT, solo para los textos de la Sala (CLAUDE.md §6, T-48).
// La acción tras un rechazo la fija el servidor; tests/test_fixtures_web.py verifica esta copia.
export const MODO_RECHAZO: 'statu_quo' | 'contraria' = 'statu_quo';
export const nombresProducto: Record<ProductoId, string> = { fresa: 'Fresa', lechuga: 'Lechuga', res: 'Res', pollo: 'Pollo' };
export const nombresEscenario: Record<EscenarioId, string> = {
  D0: 'Operación normal', D1: 'Retraso moderado', D2: 'Retraso severo',
  D3: 'Bloqueo vial total', D4: 'Falla de la cadena de frío',
};
export const detalleEscenario: Record<EscenarioId, string> = {
  D0: 'Capacidad completa y refrigeración a 4 °C.',
  D1: 'Capacidad del 60 % durante 12 h en el tramo posterior a Pamplona.',
  D2: 'Capacidad del 30 % durante 24 h en el tramo posterior a Pamplona.',
  D3: 'Capacidad cero durante 36 h en el tramo Pamplona–Bucaramanga.',
  D4: 'La temperatura sube de 4 a 15 °C durante 8 h.',
};
export const nombresEstrategia: Record<EstrategiaId, string> = { E1: 'Rígida', E2: 'Reglas', E2R: 'Reglas + reporte', E3: 'Humano–IA' };
export const nombresEstado: Record<EstadoLote, string> = {
  en_transito: 'En tránsito', detenido: 'Detenido', desviado: 'Desviado',
  entregado: 'Entregado', rescatado: 'Rescatado', perdido: 'Perdido',
};

export const formatear = (n: number, decimales = 1) => n.toLocaleString('es-CO', {
  minimumFractionDigits: decimales, maximumFractionDigits: decimales,
});
export const pct = (n: number) => `${formatear(n)}\u202f%`;
export const fraccion = (n: number) => pct(100 * n);
export const pctEntero = (f: number) => `${formatear(100 * f, 0)}\u202f%`;
export const horas = (n: number) => `${formatear(n, Number.isInteger(n) ? 0 : 1)} h`;
export const signo = (n: number) => `${n > 0 ? '+' : n < 0 ? '−' : ''}${formatear(Math.abs(n))}`;
export const destinoAccion = (accion: 'continuar' | 'desviar') => accion === 'desviar' ? 'Desviar a Pamplona' : 'Continuar a Bucaramanga';
export const colorEstrategia = (e: EstrategiaId) => `var(--${e.toLowerCase()})`;
export const coloresEscenario = (e: EscenarioId) => `var(--${e.toLowerCase()})`;
export const patronEstrategia = { E1: '4 4', E2: '8 3', E2R: '2 3', E3: undefined };
export const baseConfig: ConfigCorrida = {
  producto: 'fresa', escenario: 'D3', estrategia: 'E3', semilla: 49, replica: 7, dt_h: .25, tf_h: 72,
  usar_llm: false, q0: null, inicio_disrupcion_h: null, duracion_disrupcion_h: null,
  tau_h_h: null, confianza_inicial: null, error_reporte: null,
};

export function puntoEn(serie: PuntoSerie[], t: number) {
  const siguiente = serie.findIndex(p => p.t_h >= t);
  if (siguiente === -1) return serie.at(-1)!;
  const b = serie[siguiente], a = serie[siguiente - 1];
  if (!a || b.t_h === t) return b;
  const f = (t - a.t_h) / (b.t_h - a.t_h);
  const interpolar = (x: number, y: number) => x + f * (y - x);
  return { ...a, t_h: t, x_km: interpolar(a.x_km, b.x_km), y_km: interpolar(a.y_km, b.y_km),
    q: interpolar(a.q, b.q), q_est: a.c === b.c ? interpolar(a.q_est, b.q_est) : a.q_est,
    valor_rel: interpolar(a.valor_rel, b.valor_rel), inventario_kg: interpolar(a.inventario_kg, b.inventario_kg),
    entregado_kg: interpolar(a.entregado_kg, b.entregado_kg), rescatado_kg: interpolar(a.rescatado_kg, b.rescatado_kg),
    perdido_kg: interpolar(a.perdido_kg, b.perdido_kg) };
}
/** Vida útil remanente (h) hasta `umbral` con la cinética del instante: ln(Q/umbral)/k (0 si ya está por debajo).
 *  Supone que T no cambia (persistencia, CLAUDE.md §3.5), como la Q_est de las estrategias. */
export function vidaRemanente(q: number, k_h: number, umbral = Q_MIN_E) {
  if (q <= umbral) return 0;
  return k_h > 0 ? Math.log(q / umbral) / k_h : Infinity;
}
export const textoVida = (h: number) => Number.isFinite(h) ? h >= 48 ? `${formatear(h / 24, 1)} d` : horas(Math.round(h * 10) / 10) : 'sin límite';
export const kmActual = (p: PuntoSerie) => p.delta ? p.x_km + (p.x_km < L_P_KM ? p.y_km : -p.y_km) : p.x_km;
export function estadoEn(c: ResultadoCorrida, p: PuntoSerie): EstadoLote {
  const llegada = c.eventos.find(e => e.tipo === 'llegada_pamplona' || e.tipo === 'llegada_bucaramanga');
  if (llegada && p.t_h >= llegada.t_h) return c.estado;
  return p.delta ? 'desviado' : p.c === 0 && p.x_km >= L_P_KM ? 'detenido' : 'en_transito';
}

export const nombresEvento: Record<Evento['tipo'], string> = {
  despacho: 'Despacho', inicio_disrupcion: 'Inicio de disrupción', fin_disrupcion: 'Fin de disrupción',
  inicio_falla_frio: 'Inicio de falla de frío', fin_falla_frio: 'Fin de falla de frío',
  alerta: 'Alerta', recomendacion: 'Recomendación', decision: 'Decisión', escalamiento: 'Escalamiento',
  llegada_pamplona: 'Llegada a Pamplona', llegada_bucaramanga: 'Llegada a Bucaramanga',
  rechazo: 'Rechazo del lote', fin_simulacion: 'Fin de simulación',
};
// Qué pasa si el operador rechaza la recomendación, en palabras sencillas (T-48)
export function textoRechazo(recomendada: 'continuar' | 'desviar', modo: typeof MODO_RECHAZO = MODO_RECHAZO) {
  if (modo === 'contraria') {
    return `Si rechaza, el camión hará lo contrario: ${destinoAccion(recomendada === 'desviar' ? 'continuar' : 'desviar').toLowerCase()}.`;
  }
  return recomendada === 'desviar'
    ? 'Si rechaza, el camión no se desvía: sigue su ruta hacia Bucaramanga. Si el riesgo continúa, el agente le volverá a recomendar desviar en la próxima consulta.'
    : 'Si rechaza, el camión igual sigue su ruta hacia Bucaramanga: rechazar solo deja constancia de que no está de acuerdo. Si más adelante conviene desviar, el agente se lo propondrá.';
}

