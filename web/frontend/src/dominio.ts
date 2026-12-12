import type { ConfigCorrida, EscenarioId, EstadoLote, EstrategiaId, Evento, ProductoId, PuntoSerie, ResultadoCorrida } from './types/contracts';

// Valores científicos (ruta, umbrales, α, modo de rechazo y escenarios): catalogo.generado.ts, generado
// desde sim_core/params.py por web/backend/generar_catalogo.py (H-22, rc.3). Aquí no se repiten números.
import { ALPHA, ESCENARIOS_CATALOGO, L_KM, L_P_KM, MODO_RECHAZO, Q_D, Q_MIN_D, Q_MIN_E, T_REF_C } from './catalogo.generado';
export { ALPHA, L_KM, L_P_KM, MODO_RECHAZO, Q_D, Q_MIN_D, Q_MIN_E };
export const nombresProducto: Record<ProductoId, string> = { fresa: 'Fresa', lechuga: 'Lechuga', res: 'Res', pollo: 'Pollo' };
export const nombresEscenario: Record<EscenarioId, string> = {
  D0: 'Operación normal', D1: 'Retraso moderado', D2: 'Retraso severo',
  D3: 'Bloqueo vial total', D4: 'Falla de la cadena de frío',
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
// Instante en que el camión llega a su destino (Pamplona o Bucaramanga); sin llegada, el horizonte tf_h.
// La reproducción del seguimiento termina aquí: después el lote ya no se mueve (CL-AUD-04).
export function finRecorrido(c: ResultadoCorrida): number {
  const llegada = c.eventos.find(e => e.tipo === 'llegada_pamplona' || e.tipo === 'llegada_bucaramanga');
  return llegada ? Math.min(llegada.t_h, c.config.tf_h) : c.config.tf_h;
}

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

// Después de `formatear` y `horas` (las constantes del módulo se inicializan en orden)
/** Descripción de cada escenario construida con sus parámetros del catálogo (no hay copias en texto). */
export function describirEscenario(id: EscenarioId): string {
  const e = ESCENARIOS_CATALOGO[id];
  const durante = `durante ${horas(e.duracion_nominal_h)}`;
  if (!e.tiene_disrupcion) return `Capacidad completa y refrigeración a ${formatear(T_REF_C, 0)} °C.`;
  if (e.es_falla_frio) return `La temperatura sube de ${formatear(T_REF_C, 0)} a ${formatear(e.temperatura_c, 0)} °C ${durante}.`;
  if (e.capacidad === 0) return `Capacidad cero ${durante} en el tramo Pamplona–Bucaramanga.`;
  return `Capacidad del ${formatear(100 * e.capacidad, 0)} % ${durante} en el tramo posterior a Pamplona.`;
}
export const detalleEscenario = Object.fromEntries(
  (Object.keys(ESCENARIOS_CATALOGO) as EscenarioId[]).map(id => [id, describirEscenario(id)]),
) as Record<EscenarioId, string>;

/**
 * CL-AUD-07: los textos que llegan del motor (detalle de eventos, justificación del agente)
 * usan punto decimal («28.99 h», «α=0.70»). La interfaz usa coma decimal (es-CO), así que se
 * convierte solo al mostrar; el dato exportado y la huella de regresión no cambian.
 */
export function decimalesEs(texto: string): string {
  return texto.replace(/(?<![\d.])(\d+)\.(\d+)(?![.\d])/g, '$1,$2');
}

/**
 * CL-AUD-09: al pulsar reproducir, vuelve a 0 si la reproducción se detuvo en la llegada o ya llegó al horizonte.
 * Si el usuario arrastró el cursor más allá de la llegada, sigue desde ahí hasta el horizonte.
 */
export function reiniciaReproduccion(t: number, fin: number, horizonte: number): boolean {
  return t >= horizonte || Math.abs(t - fin) < 1e-6;
}
