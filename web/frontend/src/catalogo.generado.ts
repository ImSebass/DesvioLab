// GENERADO por web/backend/generar_catalogo.py desde sim_core/params.py: no editar a mano.
// tests/test_fixtures_web.py falla si este archivo no coincide con params.py (H-22, rc.3).
import type { EscenarioId, EstrategiaId, ProductoId } from './types/contracts';

export const CONTRATO_CATALOGO = "1.8.0";
export const L_KM = 200;
export const L_P_KM = 80;
export const Q_D = 0.75;
export const Q_MIN_E = 0.7;
export const Q_MIN_D = 0.5;
export const ALPHA = 0.7;
export const T_REF_C = 4;
export const MODO_RECHAZO: 'statu_quo' | 'contraria' = "statu_quo";

export interface EscenarioCatalogo {
  nombre: string; capacidad: number; temperatura_c: number; duracion_nominal_h: number;
  tiene_disrupcion: boolean; es_falla_frio: boolean;
}
export const ESCENARIOS_CATALOGO: Record<EscenarioId, EscenarioCatalogo> = {"D0": {"nombre": "Operación normal", "capacidad": 1.0, "temperatura_c": 4.0, "duracion_nominal_h": 0.0, "tiene_disrupcion": false, "es_falla_frio": false}, "D1": {"nombre": "Retraso moderado", "capacidad": 0.6, "temperatura_c": 4.0, "duracion_nominal_h": 12.0, "tiene_disrupcion": true, "es_falla_frio": false}, "D2": {"nombre": "Retraso severo", "capacidad": 0.3, "temperatura_c": 4.0, "duracion_nominal_h": 24.0, "tiene_disrupcion": true, "es_falla_frio": false}, "D3": {"nombre": "Bloqueo vial total (derrumbe)", "capacidad": 0.0, "temperatura_c": 4.0, "duracion_nominal_h": 36.0, "tiene_disrupcion": true, "es_falla_frio": false}, "D4": {"nombre": "Falla de la cadena de frío", "capacidad": 1.0, "temperatura_c": 15.0, "duracion_nominal_h": 8.0, "tiene_disrupcion": true, "es_falla_frio": true}};
export const PRODUCTOS_CATALOGO: Record<ProductoId, { nombre: string; fuente: string }> = {"fresa": {"nombre": "Fresa (Fragaria × ananassa)", "fuente": "Yan et al. (2015); Benavides et al. (2018)"}, "lechuga": {"nombre": "Lechuga Iceberg", "fuente": "Torres-Sánchez et al. (2020)"}, "res": {"nombre": "Carne de res molida en atmósfera modificada", "fuente": "Limbo et al. (2010)"}, "pollo": {"nombre": "Pechuga de pollo empacada", "fuente": "Yimenu et al. (2019)"}};
export const ESTRATEGIAS_CATALOGO: Record<EstrategiaId, { nombre: string; enfoque: string }> = {"E1": {"nombre": "Tradicional rígida", "enfoque": "Línea base sin desvío"}, "E2": {"nombre": "Desvío automático por reglas", "enfoque": "Industria 4.0"}, "E2R": {"nombre": "Regla automática con reporte de vía", "enfoque": "Industria 4.0 con información (E2+, T-56)"}, "E3": {"nombre": "Colaborativo humano–IA", "enfoque": "Industria 5.0"}};
