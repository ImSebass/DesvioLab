// Contraste WCAG 2.1 de los tokens en los dos temas (paleta original, restaurada en rc.4; antes, DL-16).
// Texto: 4,5:1 (AA, texto normal). Marcas gráficas (estrategias, rutas, umbrales): 3:1 frente a la superficie (WCAG 1.4.11).
// La paleta original usa un fondo en degradado y superficies translúcidas: se comprueba el peor caso sobre cada
// parada del degradado, con la superficie compuesta sobre ella.
import { describe, expect, it } from 'vitest';
import css from './tokens.css?raw';

type RGB = [number, number, number];
function bloque(selector: string): Record<string, string> {
  const ini = css.indexOf(selector + ' {');
  const cuerpo = css.slice(ini, css.indexOf('}', ini));
  return Object.fromEntries([...cuerpo.matchAll(/--([\w-]+):\s*([^;]+);/g)].map(m => [m[1], m[2].trim()]));
}
const claro = bloque(':root');
const oscuro = { ...claro, ...bloque('[data-theme="dark"]') };

function rgb(hex: string): RGB {
  const h = hex.length === 4 ? '#' + [...hex.slice(1)].map(c => c + c).join('') : hex;
  return [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)) as RGB;
}
/** Colores efectivos de un token: un hex, las paradas de un degradado o un rgba compuesto sobre cada fondo. */
function colores(valor: string | undefined, fondos: RGB[]): RGB[] {
  expect(valor).toBeDefined();
  const v = valor!;
  if (v.startsWith('#')) return [rgb(v)];
  if (v.includes('gradient')) return [...v.matchAll(/#[0-9a-fA-F]{6}/g)].map(m => rgb(m[0]));
  const m = v.match(/rgba\((\d+),\s*(\d+),\s*(\d+),\s*([\d.]+)\)/);
  expect(m, v).not.toBeNull();
  const [r, g, b, a] = m!.slice(1).map(Number);
  return fondos.map(f => [r, g, b].map((c, i) => Math.round(a * c + (1 - a) * f[i])) as RGB);
}
function luminancia(c: RGB) {
  const l = c.map(v => v / 255).map(v => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * l[0] + 0.7152 * l[1] + 0.0722 * l[2];
}
function contraste(a: RGB, b: RGB) {
  const [x, y] = [luminancia(a), luminancia(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}
function peor(t: Record<string, string>, a: string, b: string) {
  const bg = colores(t.bg, []);
  const fondo = b === 'bg' ? bg : colores(t[b], bg);
  return Math.min(...colores(t[a], bg).flatMap(x => fondo.map(y => contraste(x, y))));
}

const TEXTO: [string, string][] = [
  ['text', 'bg'], ['text', 'surface'], ['text', 'surface-2'], ['text-muted', 'bg'], ['text-muted', 'surface'], ['text-muted', 'surface-2'],
  ['ok-text', 'surface'], ['bad-text', 'surface'], ['text-on-band', 'header-band'], ['text-on-band', 'report'],
  ['text-on-band', 'report-tile'], ['on-brand', 'brand'],
];
const GRAFICO: [string, string][] = [
  ['e1', 'surface'], ['e2', 'surface'], ['e2r', 'surface'], ['e3', 'surface'], ['route-normal', 'surface'], ['route-divert', 'surface'],
  ['bad', 'surface'], ['threshold', 'surface'],
];

describe.each([['claro', claro], ['oscuro', oscuro]] as const)('tema %s', (_, t) => {
  it.each(TEXTO)('texto --%s sobre --%s cumple 4,5:1', (a, b) => {
    expect(peor(t, a, b)).toBeGreaterThanOrEqual(4.5);
  });
  it.each(GRAFICO)('marca --%s sobre --%s cumple 3:1', (a, b) => {
    expect(peor(t, a, b)).toBeGreaterThanOrEqual(3);
  });
});
