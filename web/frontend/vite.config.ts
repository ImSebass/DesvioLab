const proxy = { '/api': 'http://127.0.0.1:8000' };

export default {
  publicDir: '../public',
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    fs: { allow: ['.', '../public'] },
    proxy,
  },
  preview: { proxy },
  esbuild: { jsx: 'automatic' },
  // Vitest: la prueba de contraste lee tokens.css con ?raw; sin procesar CSS, Vitest lo sustituye por una cadena vacía.
  test: { css: { include: [/tokens\.css/] } },
};
