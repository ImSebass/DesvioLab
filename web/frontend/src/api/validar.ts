// H-16 (DL-16): validación en tiempo de ejecución de los JSON que llegan de la API o de los datos
// exportados. No reemplaza a los contratos (sim_core/contracts.py ↔ types/contracts.ts): comprueba la
// forma mínima que la interfaz necesita y que los números sean finitos, para que un archivo truncado o
// de otra versión se muestre como error y no como una gráfica vacía o con NaN.

export class DatosInvalidos extends Error {}

type Objeto = Record<string, unknown>;

function objeto(valor: unknown, donde: string): Objeto {
  if (!valor || typeof valor !== 'object' || Array.isArray(valor)) throw new DatosInvalidos(`${donde}: se esperaba un objeto`);
  return valor as Objeto;
}
function lista(valor: unknown, donde: string): unknown[] {
  if (!Array.isArray(valor)) throw new DatosInvalidos(`${donde}: se esperaba una lista`);
  return valor;
}
function texto(o: Objeto, campo: string, donde: string) {
  if (typeof o[campo] !== 'string' || !o[campo]) throw new DatosInvalidos(`${donde}.${campo}: se esperaba texto`);
}
function numero(o: Objeto, campo: string, donde: string, nulable = false) {
  const v = o[campo];
  if (nulable && v === null) return;
  if (typeof v !== 'number' || !Number.isFinite(v)) throw new DatosInvalidos(`${donde}.${campo}: número no finito o ausente`);
}

const CAMPOS_PUNTO = ['t_h', 'x_km', 'q', 'q_est', 'c', 'temp_c'] as const;
const CAMPOS_INDICADORES = ['valor_recuperado_pct', 'desperdicio_pct', 'inventario_aprovechado_pct', 'indice_resiliencia'] as const;

export function validarCorrida<T>(datos: T): T {
  const o = objeto(datos, 'corrida');
  texto(o, 'run_id', 'corrida');
  const config = objeto(o.config, 'corrida.config');
  for (const campo of ['producto', 'escenario', 'estrategia']) texto(config, campo, 'corrida.config');
  numero(config, 'tf_h', 'corrida.config');
  const serie = lista(o.serie, 'corrida.serie');
  if (!serie.length) throw new DatosInvalidos('corrida.serie: vacía');
  serie.forEach((p, i) => { const punto = objeto(p, `corrida.serie[${i}]`); for (const c of CAMPOS_PUNTO) numero(punto, c, `corrida.serie[${i}]`); });
  lista(o.eventos, 'corrida.eventos');
  lista(o.decisiones, 'corrida.decisiones');
  lista(o.recomendaciones, 'corrida.recomendaciones');
  const ind = objeto(o.indicadores, 'corrida.indicadores');
  for (const c of CAMPOS_INDICADORES) numero(ind, c, 'corrida.indicadores');
  return datos;
}

export function validarLista<T>(datos: T, donde: string): T {
  lista(datos, donde);
  return datos;
}

export function validarRespuestaSala<T>(datos: T): T {
  const o = objeto(datos, 'respuesta');
  texto(o, 'respuesta', 'respuesta');
  if (o.fuente !== 'llm' && o.fuente !== 'plantilla') throw new DatosInvalidos('respuesta.fuente: valor desconocido');
  numero(o, 't_h', 'respuesta');
  numero(o, 'preguntas_restantes', 'respuesta');
  return datos;
}

export function validarSesion<T>(datos: T): T {
  const o = objeto(datos, 'sesion');
  texto(o, 'sesion_id', 'sesion');
  numero(o, 'expira_en_s', 'sesion');
  return datos;
}
