import { afterEach, describe, expect, it, vi } from 'vitest';
import { CONTRACT_VERSION } from '../types/contracts';
import { ErrorHttp, ausente, obtenerParametros } from './datos';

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
