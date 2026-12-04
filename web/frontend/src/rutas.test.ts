import { afterEach, describe, expect, it, vi } from 'vitest';

// T-60: rutas del sitio publicado en una subruta (GitHub Pages) con la API en otro dominio
async function cargar(base: string, api: string) {
  vi.resetModules();
  vi.stubEnv('BASE_URL', base);
  vi.stubEnv('VITE_API_URL', api);
  return import('./rutas');
}

afterEach(() => { vi.unstubAllEnvs(); vi.resetModules(); });

describe('rutas en la raíz y con la API en el mismo origen (desarrollo)', () => {
  it('no cambia ninguna ruta', async () => {
    const r = await cargar('/', '');
    expect(r.API_REMOTA).toBe(false);
    expect(r.conBase('/sala?lote=x')).toBe('/sala?lote=x');
    expect(r.sinBase('/seguimiento/a')).toBe('/seguimiento/a');
    expect(r.resolver('/api/salud')).toBe('/api/salud');
    expect(r.resolver('/data/indice.json')).toBe('/data/indice.json');
  });
});

describe('rutas publicadas en /DesvioLab/ con la API remota', () => {
  it('traduce entre la ruta lógica y la del navegador', async () => {
    const r = await cargar('/DesvioLab/', 'https://api.ejemplo.test/');
    expect(r.conBase('/')).toBe('/DesvioLab/');
    expect(r.conBase('/sala?lote=x')).toBe('/DesvioLab/sala?lote=x');
    expect(r.sinBase('/DesvioLab/')).toBe('/');
    expect(r.sinBase('/DesvioLab')).toBe('/');
    expect(r.sinBase('/DesvioLab/seguimiento/fresa-D3-E3-r007')).toBe('/seguimiento/fresa-D3-E3-r007');
    expect(r.sinBase('/DesvioLabOtro/x')).toBe('/DesvioLabOtro/x');
  });

  it('envía /api/ al servidor y /data/ e /img/ al sitio', async () => {
    const r = await cargar('/DesvioLab/', 'https://api.ejemplo.test/');
    expect(r.API_REMOTA).toBe(true);
    expect(r.resolver('/api/corridas/x')).toBe('https://api.ejemplo.test/api/corridas/x');
    expect(r.resolver('/data/corridas/x.json')).toBe('/DesvioLab/data/corridas/x.json');
    expect(r.resolver('/img/forrester.png')).toBe('/DesvioLab/img/forrester.png');
  });
});
