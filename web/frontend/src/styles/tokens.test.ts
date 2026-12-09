// Contraste WCAG 2.1 de los tokens del sistema «Kilómetro» en los dos temas (DL-16).
// Texto: 4,5:1 (AA, texto normal). Marcas gráficas (estrategias, rutas, umbrales): 3:1 frente a la superficie (WCAG 1.4.11).
import { describe, expect, it } from 'vitest';
import css from './tokens.css?raw';

function bloque(selector: string): Record<string, string> {
  const ini = css.indexOf(selector + ' {');
  const cuerpo = css.slice(ini, css.indexOf('}', ini));
  return Object.fromEntries([...cuerpo.matchAll(/--([\w-]+):\s*(#[0-9a-fA-F]{6})/g)].map(m => [m[1], m[2]]));
}
const claro = bloque(':root');
const oscuro = { ...claro, ...bloque('[data-theme="dark"]') };

function luminancia(hex: string) {
  const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map(v => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
function contraste(a: string, b: string) {
  const [x, y] = [luminancia(a), luminancia(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}

const TEXTO: [string, string][] = [
  ['text', 'bg'], ['text', 'surface'], ['text', 'surface-2'], ['text-muted', 'bg'], ['text-muted', 'surface'], ['text-muted', 'surface-2'],
  ['ok-text', 'surface'], ['bad-text', 'surface'], ['senal-tinta', 'senal'], ['text-on-band', 'header-band'], ['text-on-band', 'report'],
  ['text-on-band', 'report-tile'], ['on-brand', 'brand'],
];
const GRAFICO: [string, string][] = [
  ['e1', 'surface'], ['e2', 'surface'], ['e2r', 'surface'], ['e3', 'surface'], ['route-normal', 'surface'], ['route-divert', 'surface'],
  ['bad', 'surface'], ['threshold', 'surface'], ['senal', 'header-band'],
];

describe.each([['claro', claro], ['oscuro', oscuro]] as const)('tema %s', (_, t) => {
  it.each(TEXTO)('texto --%s sobre --%s cumple 4,5:1', (a, b) => {
    expect(t[a], a).toBeDefined(); expect(t[b], b).toBeDefined();
    expect(contraste(t[a], t[b])).toBeGreaterThanOrEqual(4.5);
  });
  it.each(GRAFICO)('marca --%s sobre --%s cumple 3:1', (a, b) => {
    expect(contraste(t[a], t[b])).toBeGreaterThanOrEqual(3);
  });
});
