import {
  CONTRACT_VERSION, type CampanaConfianza, type ConfigCorrida, type DecisionOperador,
  type EscenarioId, type EstrategiaId, type MensajeTelemetria, type ParametrosProducto,
  type PreguntaSala, type ProductoId, type RespuestaSala, type ResultadoCorrida, type ResultadoExperimento,
  type ResumenCorrida, type SesionSala,
} from '../types/contracts';
import { API_REMOTA, resolver } from '../rutas';
import { DatosInvalidos, validarCorrida, validarLista, validarRespuestaSala, validarSesion } from './validar';

const SEMILLA_BASE = 42; // CLAUDE.md §5 (params.SEMILLA_BASE_DEFAULT)

type Indice = { version: string; productos: ProductoId[]; corridas: ResumenCorrida[] };
export interface Fuente<T> { datos: T; origen: 'api' | 'exportado' }
export interface Filtros { producto?: ProductoId; escenario?: EscenarioId; estrategia?: EstrategiaId }
export const etiquetaFuente: Record<Fuente<unknown>['origen'], string> = {
  api: 'Simulador en vivo', exportado: 'Datos exportados',
};

class VersionIncompatible extends Error {}
class SinApi extends Error {}
export class ErrorHttp extends Error {
  // desdeApi: la respuesta la emitió el simulador (lleva X-Contract-Version), no un proxy sin backend.
  // conMensaje: el cuerpo trae el {"error": …} del simulador (no un 404 de ruta inexistente).
  constructor(readonly codigo: number, mensaje: string, readonly desdeApi = false, readonly conMensaje = false) {
    super(mensaje);
  }
}

function verificar(datos: unknown, versionCabecera?: string | null) {
  const versionCuerpo = datos && typeof datos === 'object' && 'version' in datos ? datos.version : null;
  for (const version of [versionCuerpo, versionCabecera]) {
    if (typeof version === 'string' && version.split('.')[0] !== CONTRACT_VERSION.split('.')[0]) {
      throw new VersionIncompatible(`Contrato ${version} incompatible con esta versión (${CONTRACT_VERSION}).`);
    }
  }
}

/** CL-09: el simulador sigue trabajando, pero tarda más que el tiempo de espera del navegador. */
export class TiempoAgotado extends Error {}
// CL-09: las lecturas esperan 7 s (una API dormida cae pronto a los datos exportados); las operaciones de la
// Sala esperan lo que el servidor puede tardar: hasta 20 s el asistente y hasta 30 s por un hueco del simulador.
const ESPERA_LECTURA_MS = 7000;
export const ESPERA_OPERACION_MS = 35_000;

async function json<T>(ruta: string, opciones?: RequestInit, esperaMs = ESPERA_LECTURA_MS, agotadoVisible = false): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(resolver(ruta), { signal: AbortSignal.timeout(esperaMs), ...opciones });
  } catch (error) {
    if (agotadoVisible && error instanceof DOMException && error.name === 'TimeoutError') {
      throw new TiempoAgotado('El simulador está tardando más de lo normal en responder. Inténtalo de nuevo en unos segundos.');
    }
    throw error;
  }
  const esJson = respuesta.headers.get('content-type')?.includes('application/json');
  if (!respuesta.ok) {
    // FIX08: la cabecera se lee antes de decodificar; un cuerpo truncado no oculta que respondió el simulador
    const desdeApi = respuesta.headers.has('X-Contract-Version');
    let cuerpo: { error?: unknown } | null = null;
    if (esJson) { try { cuerpo = await respuesta.json(); } catch { cuerpo = null; } }
    const mensaje = typeof cuerpo?.error === 'string' && cuerpo.error ? cuerpo.error : null;
    throw new ErrorHttp(respuesta.status, mensaje ?? `Solicitud fallida (HTTP ${respuesta.status}).`, desdeApi, mensaje !== null);
  }
  if (!esJson) throw new SinApi('Respuesta sin datos JSON.');
  const datos = await respuesta.json();
  verificar(datos, respuesta.headers.get('X-Contract-Version'));
  return datos as T;
}

function lectura<T>(ruta: string) { return json<T>(ruta); }
function envio<T>(ruta: string, cuerpo: object, cabeceras: Record<string, string> = {}, esperaMs = ESPERA_LECTURA_MS, agotadoVisible = false) {
  return json<T>(ruta, { method: 'POST', headers: { 'Content-Type': 'application/json', ...cabeceras }, body: JSON.stringify(cuerpo) }, esperaMs, agotadoVisible);
}

// DL-04 (H-01): la sesión interactiva la emite el servidor; las decisiones y preguntas de esta pestaña van
// ligadas a ella, así que otra persona que abra el mismo lote no ve ni cambia lo que se decide aquí.
export const CABECERA_SESION = 'X-Sesion-DesvioLab';
let sesionActual: Promise<string> | null = null;
let sesionConocida: string | null = null;
export function sesionSala(renovar = false): Promise<string> {
  if (renovar) { sesionActual = null; sesionConocida = null; }
  sesionActual ??= envio<SesionSala>('/api/sesiones', {})
    .then(s => { validarSesion(s); sesionConocida = s.sesion_id; return s.sesion_id; })
    .catch(error => { sesionActual = null; throw error; });
  return sesionActual;
}
/** Sesión vigente de la pestaña (null si aún no hay). La Sala reinicia su reloj si cambia (rc.3). */
export const sesionVigente = () => sesionConocida;
/** Solo para pruebas: olvida la sesión de esta pestaña. */
export function olvidarSesion() { sesionActual = null; sesionConocida = null; }
// La API se considera ausente (y se usan los datos exportados) si no responde, si responde sin JSON,
// con un 5xx que no viene del simulador (proxy de Vite sin backend) o con un 404/405 que no es un
// mensaje del simulador (ruta inexistente en una API antigua). Un 5xx del simulador, aunque su cuerpo
// esté truncado, y su 404 «No existe el recurso …» son errores reales y se muestran (T-17, FIX08).
export function ausente(error: unknown) {
  if (error instanceof VersionIncompatible) return false;
  // H-16: datos con forma inválida son un error visible, no una API ausente
  if (error instanceof DatosInvalidos) return false;
  // CL-09: el simulador respondió antes y sigue trabajando; no es una API ausente
  if (error instanceof TiempoAgotado) return false;
  if (!(error instanceof ErrorHttp)) return true;
  if (error.codigo >= 500) return !error.desdeApi;
  if ([404, 405].includes(error.codigo)) return !(error.desdeApi && error.conMensaje);
  return false;
}
// T-60: con la API en otro dominio (plan gratuito que se duerme), tras una falta de respuesta no se
// espera de nuevo en cada petición: se usan los datos exportados durante un minuto, mientras
// despertarApi() espera a que el servidor arranque.
const PAUSA_API_MS = 60_000;
let apiAusenteHasta = 0;
async function disponibles<T>(api: () => Promise<T>, exportado: () => Promise<T>): Promise<Fuente<T>> {
  if (!(API_REMOTA && Date.now() < apiAusenteHasta)) {
    try {
      return { origen: 'api', datos: await api() };
    } catch (error) {
      if (!ausente(error)) throw error;
      if (API_REMOTA) { apiAusenteHasta = Date.now() + PAUSA_API_MS; void despertarApi(); }
    }
  }
  return { origen: 'exportado', datos: await exportado() };
}

let despertando: Promise<void> | null = null;
/** Despierta la API remota (el plan gratuito tarda hasta un minuto en arrancar); sin API remota no hace nada. */
export function despertarApi() {
  if (!API_REMOTA) return Promise.resolve();
  despertando ??= fetch(resolver('/api/salud'), { signal: AbortSignal.timeout(120_000) })
    .then(r => { if (r.ok) apiAusenteHasta = 0; })
    .catch(() => undefined)
    .finally(() => { despertando = null; });
  return despertando;
}
function recurso<T>(ruta: string, archivo: string) {
  return disponibles<T>(() => lectura(ruta), () => lectura(`/data/${archivo}.json`));
}

export const ID_INICIAL = 'fresa-D3-E3-r007';

export async function obtenerCorrida(id: string) {
  const ruta = encodeURIComponent(id);
  const fuente = await recurso<ResultadoCorrida>(`/api/corridas/${ruta}`, `corridas/${ruta}`);
  validarCorrida(fuente.datos);
  return fuente;
}

export function obtenerCorridas(filtros: Filtros = {}) {
  const consulta = new URLSearchParams();
  for (const [clave, valor] of Object.entries(filtros)) if (valor) consulta.set(clave, valor);
  const cumple = (r: ResumenCorrida) => Object.entries(filtros).every(([clave, valor]) => !valor || r[clave as keyof Filtros] === valor);
  return disponibles<ResumenCorrida[]>(
    async () => validarLista(await lectura<ResumenCorrida[]>(`/api/corridas?${consulta}`), 'corridas'),
    async () => validarLista((await lectura<Indice>('/data/indice.json')).corridas, 'indice.corridas').filter(cumple),
  );
}

export const obtenerParametros = () => recurso<ParametrosProducto[]>('/api/parametros', 'parametros');
export const obtenerExperimento = (p: ProductoId) => recurso<ResultadoExperimento>(`/api/experimentos/${p}`, `experimentos/${p}`);
export const obtenerConfianza = (p: ProductoId) => recurso<CampanaConfianza>(`/api/confianza/${p}`, `confianza/${p}`);

export async function obtenerTelemetria(id: string, origen: Fuente<unknown>['origen']): Promise<Fuente<MensajeTelemetria[]>> {
  const ruta = encodeURIComponent(id);
  const archivo = origen === 'api' ? `/api/telemetria/${ruta}` : `/data/telemetria/${ruta}.json`;
  return { origen, datos: await lectura(archivo) };
}

export async function simular(config: ConfigCorrida) {
  // Con una sesión, volver a simular el lote reinicia solo las decisiones de esta sesión, y el servidor
  // anota desde cuándo corre el primer ciclo (rc.3: mide el retardo de la decisión con su propio reloj).
  // AG-H005: si la sesión en memoria expiró (401), olvida la sesión y reintenta una vez con una nueva.
  // Sin API la sesión no se obtiene y se usan los datos exportados.
  const fuente = await disponibles<ResultadoCorrida>(async () => {
    for (const renovar of [false, true]) {
      // CL-10: solo se simula sin sesión si la API no está; un 429 u otro error del simulador se muestra
      // (antes se ignoraba, la Sala habilitaba Aceptar/Rechazar y la decisión fallaba con 422).
      const sesion = sesionConocida ?? await sesionSala(renovar).catch(error => {
        if (ausente(error)) return null;
        throw error;
      });
      const cabeceras: Record<string, string> = sesion ? { [CABECERA_SESION]: sesion } : {};
      try {
        // Un tiempo agotado aquí sigue contando como API ausente (despertar Render en frío usa los exportados)
        return await envio<ResultadoCorrida>('/api/simular', config, cabeceras, ESPERA_OPERACION_MS);
      } catch (error) {
        if (error instanceof ErrorHttp && error.codigo === 401 && !renovar) {
          olvidarSesion();
          continue;
        }
        throw error;
      }
    }
    throw new ErrorHttp(401, 'No se pudo renovar la sesión del servidor.');
  }, async () => {
    // Solo se exportan corridas canónicas (semilla 42 + réplica, sin sobrescrituras; CLAUDE.md §5).
    // El sufijo -s{semilla} reproduce el run_id del núcleo; si hay sobrescrituras (-x{hash8}),
    // la comparación de config de abajo rechaza la corrida y se pide conectar el simulador.
    const base = `${config.producto}-${config.escenario}-${config.estrategia}-r${String(config.replica).padStart(3, '0')}`;
    const id = config.semilla === SEMILLA_BASE + config.replica ? base : `${base}-s${config.semilla}`;
    const mensaje = 'Conecta el simulador para ejecutar esta configuración. Puedes abrir las corridas exportadas desde el Panel.';
    const corrida = await lectura<ResultadoCorrida>(`/data/corridas/${encodeURIComponent(id)}.json`).catch(error => {
      if (!ausente(error)) throw error;
      throw new Error(mensaje);
    });
    if ((Object.keys(config) as (keyof ConfigCorrida)[]).some(clave => config[clave] !== corrida.config[clave])) {
      throw new Error(mensaje);
    }
    return corrida;
  });
  validarCorrida(fuente.datos);
  return fuente;
}

/** La sesión de la Sala ya no existe en el servidor (expiró o el servidor se reinició). */
export class SesionExpirada extends Error {}

export async function registrarDecision(decision: DecisionOperador) {
  try {
    const sesion = await sesionSala();
    return validarCorrida(await envio<ResultadoCorrida>('/api/decision', decision, { [CABECERA_SESION]: sesion }, ESPERA_OPERACION_MS, true));
  } catch (error) {
    if (error instanceof ErrorHttp && error.codigo === 401) {
      // La sesión expiró (o el servidor se reinició): sus decisiones anteriores ya no existen en el servidor
      olvidarSesion();
      throw new SesionExpirada('La sesión de la Sala expiró. Vuelve a cargar el lote para empezar de nuevo.');
    }
    if (!ausente(error) || error instanceof ErrorHttp && error.codigo === 404) throw error;
    throw new Error('Conecta el backend de DesvioLab para registrar la decisión y reanudar la corrida.');
  }
}

// T-47: asistente conversacional de la Sala IA. null = sin simulador (la Sala usa sus respuestas
// predefinidas, marcadas «Modo sin IA»); un error del simulador se muestra.
export async function preguntarSala(pregunta: Omit<PreguntaSala, 'sesion_id'>): Promise<RespuestaSala | null> {
  for (const renovar of [false, true]) {
    try {
      const sesion_id = await sesionSala(renovar);
      return validarRespuestaSala(await envio<RespuestaSala>('/api/sala/preguntar', { ...pregunta, sesion_id }, {}, ESPERA_OPERACION_MS, true));
    } catch (error) {
      if (error instanceof ErrorHttp && error.codigo === 401 && !renovar) continue;
      if (ausente(error)) return null;
      throw error;
    }
  }
  return null;
}
