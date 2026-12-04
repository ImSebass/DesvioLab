/// <reference types="vite/client" />

// T-60: variables de compilación del sitio publicado (rutas.ts)
interface ImportMetaEnv {
  /** URL del servidor de la API cuando vive en otro dominio (p. ej. https://desviolab-api.onrender.com). */
  readonly VITE_API_URL?: string;
}
