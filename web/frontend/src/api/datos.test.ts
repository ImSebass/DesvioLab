import { afterEach, describe, expect, it, vi } from 'vitest';
import { baseConfig } from '../dominio';
import { CONTRACT_VERSION } from '../types/contracts';
import { ESPERA_OPERACION_MS, ErrorHttp, TiempoAgotado, ausente, obtenerParametros, olvidarSesion, preguntarSala, registrarDecision, simular } from './datos';
import { DatosInvalidos, validarCorrida, validarLista, validarRespuestaSala, validarSesion } from './validar';

const exportado = [{ producto: 'fresa', origen: 'exportado' }];
const delApi = [{ producto: 'fresa', origen: 'api' }];

function respuesta(cuerpo: unknown, estado = 200, cabeceras: Record<string, string> = {}) {
  return new Response(JSON.stringify(cuerpo), {
    status: estado, headers: { 'content-type': 'application/json', ...cabeceras },
  });
}
// fetch simulado: la API responde con `api` y los archivos exportados con `exportado`
function simularFetch(api: () => Response | Promise<Response>) {
  const espia = vi.fn(async (ruta: string) => ruta.startsWith('/api/') ? api() : respuesta(exportado));
  vi.stubGlobal('fetch', espia);
  return espia;
}

afterEach(() => { vi.unstubAllGlobals(); });

describe('respaldo api → exportado', () => {
  it('usa la API cuando responde', async () => {
    simularFetch(() => respuesta(delApi, 200, { 'X-Contract-Version': CONTRACT_VERSION }));
    expect(await obtenerParametros()).toEqual({ origen: 'api', datos: delApi });
  });

  it('cae a los datos exportados si la API no responde', async () => {
    simularFetch(() => { throw new TypeError('Failed to fetch'); });
    expect(await obtenerParametros()).toEqual({ origen: 'exportado', datos: exportado });
  });

  it('cae a los datos exportados con 404 o con un 5xx sin cabecera de contrato (proxy sin backend)', async () => {
    simularFetch(() => respuesta({ error: 'no' }, 404));
    expect((await obtenerParametros()).origen).toBe('exportado');
    simularFetch(() => new Response('Bad Gateway', { status: 502 }));
    expect((await obtenerParametros()).origen).toBe('exportado');
  });

  it('un 5xx del simulador NO carga los exportados en silencio (CAL-03)', async () => {
    const espia = simularFetch(() => respuesta({ error: 'Error interno del simulador' }, 500,
      { 'X-Contract-Version': CONTRACT_VERSION }));
    await expect(obtenerParametros()).rejects.toThrow('Error interno del simulador');
    expect(espia).toHaveBeenCalledTimes(1);
  });

  it('una versión mayor incompatible es un error, no un respaldo', async () => {
    const mayor = `${Number(CONTRACT_VERSION.split('.')[0]) + 1}.0.0`;
    const espia = simularFetch(() => respuesta(delApi, 200, { 'X-Contract-Version': mayor }));
    await expect(obtenerParametros()).rejects.toThrow(/incompatible/);
    expect(espia).toHaveBeenCalledTimes(1);
  });

  it('una versión menor distinta es compatible', async () => {
    const [mayor] = CONTRACT_VERSION.split('.');
    simularFetch(() => respuesta(delApi, 200, { 'X-Contract-Version': `${mayor}.99.0` }));
    expect((await obtenerParametros()).origen).toBe('api');
  });
});

describe('ausente', () => {
  it('clasifica los errores HTTP', () => {
    expect(ausente(new ErrorHttp(404, ''))).toBe(true);
    expect(ausente(new ErrorHttp(503, ''))).toBe(true);
    expect(ausente(new ErrorHttp(503, '', true))).toBe(false);
    expect(ausente(new ErrorHttp(422, ''))).toBe(false);
    expect(ausente(new TypeError('red'))).toBe(true);
  });
});

describe('errores del simulador (FIX08)', () => {
  it('un 500 del simulador con JSON truncado no cae a los exportados', async () => {
    const espia = simularFetch(() => new Response('{', {
      status: 500, headers: { 'content-type': 'application/json', 'X-Contract-Version': CONTRACT_VERSION },
    }));
    await expect(obtenerParametros()).rejects.toThrow(/HTTP 500/);
    expect(espia).toHaveBeenCalledTimes(1);
  });

  it('un 404 del simulador («no existe el recurso») se muestra con su mensaje', async () => {
    const espia = simularFetch(() => respuesta({ error: 'No existe el recurso no-existe' }, 404,
      { 'X-Contract-Version': CONTRACT_VERSION }));
    await expect(obtenerParametros()).rejects.toThrow('No existe el recurso no-existe');
    expect(espia).toHaveBeenCalledTimes(1);
  });

  it('un 404 de ruta inexistente (API antigua) sí cae a los exportados', async () => {
    simularFetch(() => respuesta({ detail: 'Not Found' }, 404, { 'X-Contract-Version': CONTRACT_VERSION }));
    expect((await obtenerParametros()).origen).toBe('exportado');
  });
});

describe('asistente de la Sala IA (T-47) con sesión del servidor (DL-04)', () => {
  const pregunta = { run_id: 'fresa-D3-E3-r007', t_h: 72, pregunta: '¿Por qué continuar?' };
  const sesion = { sesion_id: 'S'.repeat(43), expira_en_s: 7200, preguntas_por_sesion: 20, version: CONTRACT_VERSION };
  const cabeceras = { 'X-Contract-Version': CONTRACT_VERSION };
  afterEach(() => olvidarSesion());

  function porRuta(rutas: Record<string, () => Response>) {
    const espia = vi.fn(async (ruta: string, opciones?: RequestInit) => {
      void opciones;
      return (rutas[ruta] ?? (() => { throw new TypeError('Failed to fetch'); }))();
    });
    vi.stubGlobal('fetch', espia);
    return espia;
  }

  it('pide la sesión al servidor y la envía con la pregunta', async () => {
    const cuerpo = { run_id: pregunta.run_id, t_h: 1.65, ciclo: 0, respuesta: 'Modo sin IA…', fuente: 'plantilla',
      modelo: null, desde_cache: false, preguntas_restantes: 20, motivo_plantilla: 'chat_deshabilitado', version: CONTRACT_VERSION };
    const espia = porRuta({ '/api/sesiones': () => respuesta(sesion, 200, cabeceras), '/api/sala/preguntar': () => respuesta(cuerpo, 200, cabeceras) });
    expect(await preguntarSala(pregunta)).toEqual(cuerpo);
    const envio = espia.mock.calls.find(([ruta]) => ruta === '/api/sala/preguntar')!;
    expect(JSON.parse((envio[1] as RequestInit).body as string).sesion_id).toBe(sesion.sesion_id);
  });

  it('con una sesión expirada (401) pide otra y reintenta una vez', async () => {
    let intentos = 0;
    const cuerpo = { run_id: pregunta.run_id, t_h: 1, ciclo: null, respuesta: 'ok', fuente: 'llm', modelo: 'm',
      desde_cache: false, preguntas_restantes: 19, version: CONTRACT_VERSION };
    const espia = porRuta({ '/api/sesiones': () => respuesta(sesion, 200, cabeceras),
      '/api/sala/preguntar': () => ++intentos === 1 ? respuesta({ error: 'La sesión expiró' }, 401, cabeceras) : respuesta(cuerpo, 200, cabeceras) });
    expect((await preguntarSala(pregunta))?.respuesta).toBe('ok');
    expect(espia.mock.calls.filter(([r]) => r === '/api/sesiones')).toHaveLength(2);
  });

  it('sin simulador devuelve null (la Sala usa sus respuestas predefinidas)', async () => {
    simularFetch(() => { throw new TypeError('Failed to fetch'); });
    expect(await preguntarSala(pregunta)).toBeNull();
  });

  it('un 422 del simulador se muestra como error', async () => {
    porRuta({ '/api/sesiones': () => respuesta(sesion, 200, cabeceras),
      '/api/sala/preguntar': () => respuesta({ error: 'pregunta: debe tener entre 1 y 500 caracteres' }, 422, cabeceras) });
    await expect(preguntarSala({ ...pregunta, pregunta: '' })).rejects.toThrow('500 caracteres');
  });

  it('una respuesta con forma inválida es un error, no una burbuja vacía (H-16)', async () => {
    porRuta({ '/api/sesiones': () => respuesta(sesion, 200, cabeceras), '/api/sala/preguntar': () => respuesta({ fuente: 'otra' }, 200, cabeceras) });
    await expect(preguntarSala(pregunta)).rejects.toThrow(DatosInvalidos);
  });

  it('la decisión viaja con la cabecera de sesión', async () => {
    const espia = porRuta({ '/api/sesiones': () => respuesta(sesion, 200, cabeceras), '/api/decision': () => respuesta({ error: 'x' }, 422, cabeceras) });
    await expect(registrarDecision({ lote_id: 'a', t_alerta_h: 1, t_decision_h: 1.5, accion_recomendada: 'continuar',
      accion_tomada: 'continuar', actor: 'operador', retardo_h: 0.5, escalado: false, confianza_operador: null, motivo_escalamiento: null })).rejects.toThrow('x');
    const envio = espia.mock.calls.find(([ruta]) => ruta === '/api/decision')!;
    expect(((envio[1] as RequestInit).headers as Record<string, string>)['X-Sesion-DesvioLab']).toBe(sesion.sesion_id);
  });
});

describe('validación de corridas en tiempo de ejecución (H-16)', () => {
  it('rechaza números no finitos y listas ausentes', () => {
    const punto = { t_h: 0, x_km: 0, q: 0.85, q_est: 0.8, c: 1, temp_c: 4 };
    const buena = { run_id: 'r', config: { producto: 'fresa', escenario: 'D0', estrategia: 'E1', tf_h: 72 }, serie: [punto],
      eventos: [], decisiones: [], recomendaciones: [],
      indicadores: { valor_recuperado_pct: 90, desperdicio_pct: 0, inventario_aprovechado_pct: 100, indice_resiliencia: 0.9 } };
    expect(validarCorrida(buena)).toBe(buena);
    expect(() => validarCorrida({ ...buena, serie: [{ ...punto, q: null }] })).toThrow(DatosInvalidos);
    expect(() => validarCorrida({ ...buena, decisiones: undefined })).toThrow(DatosInvalidos);
    expect(() => validarCorrida({ ...buena, indicadores: { ...buena.indicadores, indice_resiliencia: Infinity } })).toThrow(DatosInvalidos);
  });

  it('valida respuestas de sala, sesiones y listas', () => {
    const resp = {
      run_id: 'fresa-D3-E3-r007', t_h: 1, ciclo: 0, respuesta: 'ok', fuente: 'plantilla',
      modelo: null, desde_cache: false, preguntas_restantes: 20, version: CONTRACT_VERSION,
    };
    expect(validarRespuestaSala(resp)).toEqual(resp);
    expect(() => validarRespuestaSala({ ...resp, fuente: 'otro' })).toThrow(DatosInvalidos);
    expect(() => validarSesion({ sesion_id: '', expira_en_s: 10 })).toThrow(DatosInvalidos);
    expect(() => validarSesion({ sesion_id: 'abc', expira_en_s: Number.NaN })).toThrow(DatosInvalidos);
    expect(() => validarLista({ no: 'lista' }, 'corridas')).toThrow(DatosInvalidos);
  });
});

describe('resiliencia 401 en simular() (AG-H005)', () => {
  const cabeceras = { 'X-Contract-Version': CONTRACT_VERSION };
  const sesion = { sesion_id: 'S'.repeat(43), expira_en_s: 7200, preguntas_por_sesion: 20, version: CONTRACT_VERSION };
  const cfg = { ...baseConfig, producto: 'fresa' as const, escenario: 'D3' as const, estrategia: 'E3' as const, semilla: 49, replica: 7 };
  const punto = {
    t_h: 0, x_km: 0, y_km: 0, inventario_kg: 1000, entregado_kg: 0, rescatado_kg: 0, perdido_kg: 0,
    s_e: 0, s_r: 0, q: 0.85, q_est: 0.8, c: 1, temp_c: 4, k_h: 0.004, delta: 0, phi: 0, alerta: false, valor_rel: 1,
  };
  const corrida = {
    run_id: 'fresa-D3-E3-r007', config: cfg,
    parametros: { producto: 'fresa', nombre: 'Fresa', ea_kj_mol: 35.1, k_ref_h: 0.0041, vida_util_4c_d: 7.2, fuente: 'ref' },
    q0: 0.85, inicio_disrupcion_h: 2, duracion_disrupcion_h: 36,
    serie: [punto], eventos: [], recomendaciones: [], decisiones: [],
    indicadores: { valor_recuperado_pct: 90, desperdicio_pct: 0, inventario_aprovechado_pct: 100, perdida_calidad_pp: 10, indice_resiliencia: 0.9, calidad_media: 0.75, hubo_desvio: false, desvio_innecesario: null, acierto_recomendacion: null, acierto_recomendacion_ex_post: null },
    estado: 'entregado', version: CONTRACT_VERSION,
  };

  afterEach(() => olvidarSesion());

  it('renueva la sesión y reintenta POST /api/simular una vez cuando recibe HTTP 401', async () => {
    let intentosSim = 0;
    const espia = vi.fn(async (ruta: string) => {
      if (ruta === '/api/sesiones') return respuesta(sesion, 200, cabeceras);
      if (ruta === '/api/simular') {
        return ++intentosSim === 1
          ? respuesta({ error: 'La sesión expiró' }, 401, cabeceras)
          : respuesta(corrida, 200, cabeceras);
      }
      throw new TypeError('Failed to fetch');
    });
    vi.stubGlobal('fetch', espia);
    const res = await simular(cfg);
    expect(res.origen).toBe('api');
    expect(res.datos.run_id).toBe('fresa-D3-E3-r007');
    expect(espia.mock.calls.filter(([r]) => r === '/api/sesiones')).toHaveLength(2);
    expect(espia.mock.calls.filter(([r]) => r === '/api/simular')).toHaveLength(2);
  });
});

describe('auditoría externa Claude (CL-09, CL-10)', () => {
  const sesionOk = () => respuesta({ sesion_id: 'a'.repeat(43), expira_en_s: 3600, preguntas_por_sesion: 10, version: CONTRACT_VERSION },
    200, { 'X-Contract-Version': CONTRACT_VERSION });

  it('CL-09: la Sala espera al asistente lo que tarda el servidor, no 7 s', async () => {
    olvidarSesion();
    const esperas: number[] = [];
    const original = AbortSignal.timeout.bind(AbortSignal);
    vi.spyOn(AbortSignal, 'timeout').mockImplementation(ms => { esperas.push(ms); return original(ms); });
    vi.stubGlobal('fetch', vi.fn(async (ruta: string) => ruta === '/api/sesiones' ? sesionOk()
      : respuesta({ error: 'x' }, 422, { 'X-Contract-Version': CONTRACT_VERSION })));
    await expect(preguntarSala({ run_id: 'fresa-D3-E3-r007', t_h: 1, pregunta: 'hola' })).rejects.toThrow('x');
    expect(esperas.at(-1)).toBe(ESPERA_OPERACION_MS);
    expect(ESPERA_OPERACION_MS).toBeGreaterThanOrEqual(30_000);
    vi.restoreAllMocks();
  });

  it('CL-09: un tiempo agotado del asistente es un error visible, no «Modo sin IA»', async () => {
    olvidarSesion();
    vi.stubGlobal('fetch', vi.fn(async (ruta: string) => {
      if (ruta === '/api/sesiones') return sesionOk();
      throw new DOMException('signal timed out', 'TimeoutError');
    }));
    const promesa = preguntarSala({ run_id: 'fresa-D3-E3-r007', t_h: 1, pregunta: 'hola' });
    await expect(promesa).rejects.toBeInstanceOf(TiempoAgotado);
    expect(ausente(new TiempoAgotado('x'))).toBe(false);
  });

  it('CL-10: un 429 al crear la sesión se muestra y no se simula sin sesión', async () => {
    olvidarSesion();
    const espia = vi.fn(async (ruta: string) => ruta === '/api/sesiones'
      ? respuesta({ error: 'Demasiadas solicitudes; espera un momento' }, 429, { 'X-Contract-Version': CONTRACT_VERSION })
      : respuesta(exportado));
    vi.stubGlobal('fetch', espia);
    await expect(simular({ ...baseConfig, escenario: 'D3' })).rejects.toThrow('Demasiadas solicitudes');
    expect(espia.mock.calls.map(c => c[0])).not.toContain('/api/simular');
  });
});
