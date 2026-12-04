// T-60: rutas del sitio publicado. En desarrollo la web vive en la raíz y la API en el mismo origen
// (proxy de Vite). Publicada, la web puede vivir en una subruta (GitHub Pages: /DesvioLab/, que Vite
// expone como import.meta.env.BASE_URL al compilar con --base) y la API en otro dominio (VITE_API_URL).
// Dentro de la aplicación las rutas siguen siendo «lógicas» (/, /seguimiento/…); solo se traducen aquí.

const BASE = import.meta.env.BASE_URL.replace(/\/+$/, '');
const API = String(import.meta.env.VITE_API_URL ?? '').trim().replace(/\/+$/, '');

/** true si la API está en otro dominio (sitio publicado con un servidor aparte). */
export const API_REMOTA = API !== '';

/** Ruta lógica de la aplicación → ruta real del navegador (con la subruta del sitio). */
export function conBase(ruta: string) {
  return BASE + (ruta.startsWith('/') ? ruta : `/${ruta}`);
}

/** Ruta real del navegador → ruta lógica de la aplicación (sin la subruta del sitio). */
export function sinBase(ruta: string) {
  if (!BASE || !(ruta === BASE || ruta.startsWith(`${BASE}/`) || ruta.startsWith(`${BASE}?`))) return ruta;
  const resto = ruta.slice(BASE.length);
  return resto.startsWith('/') ? resto : `/${resto}`;
}

/** URL de una petición: /api/… va al servidor de la API; /data/… e /img/… son archivos del sitio. */
export function resolver(ruta: string) {
  if (ruta.startsWith('/api/')) return API + ruta;
  if (ruta.startsWith('/data/') || ruta.startsWith('/img/')) return conBase(ruta);
  return ruta;
}
