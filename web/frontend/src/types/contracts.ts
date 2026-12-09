// 1.7.0: estrategia 'E2R' (E2+), A_n ex ante y campos *_ex_post; EstadoAgente con costo_desvio y
// fraccion_aceptada_pamplona (extensiones, CLAUDE.md §3.6, §5.1 y §6, T-56);
// 1.6.0: DecisionOperador.aceptada (rechazo «statu quo» en la Sala, CLAUDE.md §6, T-48);
// 1.5.0: PreguntaSala y RespuestaSala (asistente de la Sala IA, POST /api/sala/preguntar, CLAUDE.md §6);
// 1.4.0: motivo_escalamiento admite 'segundo_rechazo' (re-consulta de E3, CLAUDE.md §6);
// 1.3.0: p_ajustado_holm admite null y ComparacionPar/PruebaEscenario llevan motivo_sin_p (CLAUDE.md §7);
// 1.2.0: run_id/lote_id con sufijos -s{semilla} y -x{hash8} en corridas no canónicas (CLAUDE.md §5);
// 1.1.0: ResultadoCorrida.parametros lleva la cinética usada en la corrida. Sin cambios de forma.
export const CONTRACT_VERSION = '1.8.0';
export type ProductoId = 'fresa' | 'lechuga' | 'res' | 'pollo';
export type EscenarioId = 'D0' | 'D1' | 'D2' | 'D3' | 'D4';
export type EstrategiaId = 'E1' | 'E2' | 'E2R' | 'E3';
export type Accion = 'continuar' | 'desviar';
export type Actor = 'ninguno' | 'regla' | 'operador' | 'supervisor';
export type FuenteAgente = 'llm' | 'sustituto';
export type FuenteRespuestaSala = 'llm' | 'plantilla';
export type EstadoLote = 'en_transito' | 'detenido' | 'desviado' | 'entregado' | 'rescatado' | 'perdido';
export type Destino = 'bucaramanga' | 'pamplona' | 'perdido' | 'en_transito';
export type TipoEvento = 'despacho' | 'inicio_disrupcion' | 'fin_disrupcion' | 'inicio_falla_frio'
  | 'fin_falla_frio' | 'alerta' | 'recomendacion' | 'decision' | 'escalamiento'
  | 'llegada_pamplona' | 'llegada_bucaramanga' | 'rechazo' | 'fin_simulacion';
export const PRODUCTOS = ['fresa', 'lechuga', 'res', 'pollo'] as const;
export const ESCENARIOS = ['D0', 'D1', 'D2', 'D3', 'D4'] as const;
export const ESTRATEGIAS = ['E1', 'E2', 'E2R', 'E3'] as const;

export interface ConfigCorrida {
  producto: ProductoId; escenario: EscenarioId; estrategia: EstrategiaId; semilla: number; replica: number;
  dt_h: number; tf_h: number; usar_llm: boolean; q0: number | null; inicio_disrupcion_h: number | null;
  duracion_disrupcion_h: number | null; tau_h_h: number | null; confianza_inicial: number | null;
  error_reporte: number | null;
}
export interface ParametrosProducto {
  producto: ProductoId; nombre: string; ea_kj_mol: number; k_ref_h: number; vida_util_4c_d: number; fuente: string;
}
export interface PuntoSerie {
  t_h: number; x_km: number; y_km: number; inventario_kg: number; entregado_kg: number;
  rescatado_kg: number; perdido_kg: number; s_e: number; s_r: number; q: number; q_est: number;
  c: number; temp_c: number; k_h: number; delta: number; phi: number; alerta: boolean; valor_rel: number;
}
export interface Evento { t_h: number; tipo: TipoEvento; detalle: string }
export interface ReporteVia {
  cierre_reportado: boolean; t_inicio_h: number | null; duracion_estimada_h: number | null;
  capacidad_reportada: number | null;
}
export interface EstadoAgente {
  lote_id: string; t_h: number; producto: ProductoId; q: number; q_est: number; q_est_reporte: number | null;
  q_en_pamplona: number; x_km: number; distancia_a_pamplona_km: number; distancia_a_bucaramanga_km: number;
  c_actual: number; temp_c: number; k_h: number; reporte_via: ReporteVia; q_d: number; q_min_e: number;
  q_min_d: number; alpha: number; v0_kmh: number; costo_desvio?: number; fraccion_aceptada_pamplona?: number;
}
export interface RecomendacionAgente {
  accion: Accion; valor_esperado_continuar: number; valor_esperado_desviar: number; justificacion: string;
  confianza_agente: number; fuente: FuenteAgente; modelo: string | null; cache_hit: boolean; t_h: number | null;
}
export interface DecisionOperador {
  lote_id: string; t_alerta_h: number; t_decision_h: number; accion_recomendada: Accion | null;
  accion_tomada: Accion; actor: Actor; retardo_h: number; escalado: boolean; confianza_operador: number | null;
  motivo_escalamiento: 'sin_respuesta_2h' | 'a_menos_de_10km_pamplona' | 'segundo_rechazo' | null;
  aceptada?: boolean | null;
}
export interface Indicadores {
  valor_recuperado_pct: number; desperdicio_pct: number; inventario_aprovechado_pct: number; perdida_calidad_pp: number;
  calidad_media: number | null; indice_resiliencia: number; destino_final: Destino; hubo_desvio: boolean;
  t_decision_h: number | null; desvio_innecesario: boolean | null; acierto_recomendacion: boolean | null;
  acierto_recomendacion_ex_post?: boolean | null;
}
export interface ResultadoCorrida {
  run_id: string; config: ConfigCorrida; parametros: ParametrosProducto; q0: number;
  inicio_disrupcion_h: number | null; duracion_disrupcion_h: number | null; serie: PuntoSerie[]; eventos: Evento[];
  recomendaciones: RecomendacionAgente[]; decisiones: DecisionOperador[]; indicadores: Indicadores;
  estado: EstadoLote; version: string;
}
export interface ResumenCorrida {
  run_id: string; producto: ProductoId; escenario: EscenarioId; estrategia: EstrategiaId; replica: number;
  estado: EstadoLote; valor_recuperado_pct: number; desperdicio_pct: number; indice_resiliencia: number;
}
export interface Estadistico { media: number; de: number; ic95_inf: number; ic95_sup: number; mediana: number }
export interface CeldaExperimento {
  producto: ProductoId; escenario: EscenarioId; estrategia: EstrategiaId; n: number;
  valor_recuperado_pct: Estadistico; desperdicio_pct: Estadistico; perdida_calidad_pp: Estadistico;
  indice_resiliencia: Estadistico; frac_entregado: number; frac_rescatado: number; frac_perdido: number;
  pct_desvios: number; pct_desvios_innecesarios: number;
}
export interface ComparacionPar {
  a: EstrategiaId; b: EstrategiaId; estadistico_w: number; p_ajustado_holm: number | null;
  tamano_efecto_r: number; pct_gana_a: number; motivo_sin_p?: string | null;
}
export interface PruebaEscenario {
  producto: ProductoId; escenario: EscenarioId; indicador: string; friedman_chi2: number | null;
  friedman_p: number | null; kendall_w: number | null; pares: ComparacionPar[]; motivo_sin_p?: string | null;
}
export interface ResultadoExperimento {
  producto: ProductoId; replicas: number; semilla_base: number; celdas: CeldaExperimento[];
  pruebas: PruebaEscenario[]; version: string;
}
export interface ViajeConfianza {
  n: number; escenario: EscenarioId; confianza: number; accion_recomendada: Accion | null;
  aceptada: boolean | null; acierto: boolean | null; acierto_ex_post?: boolean | null;
}
export interface CampanaConfianza {
  producto: ProductoId; tau_c_viajes: number; confianza_inicial: number; viajes: ViajeConfianza[];
  confianza_final: number; tasa_acierto_agente: number; version: string;
}
export interface MensajeTelemetria {
  lote_id: string; t_h: number; x_km: number; lat: number; lon: number; temp_c: number;
  q: number; q_est: number; alerta: boolean; humedad_pct: number | null; topico: string;
}
export interface PreguntaSala { run_id: string; t_h: number; sesion_id: string; pregunta: string }
export interface SesionSala {
  sesion_id: string; expira_en_s: number; preguntas_por_sesion: number; version: string;
}
export interface RespuestaSala {
  run_id: string; t_h: number; ciclo: number | null; respuesta: string; fuente: FuenteRespuestaSala;
  modelo: string | null; desde_cache: boolean; preguntas_restantes: number; motivo_plantilla?: string | null;
  version: string;
}
