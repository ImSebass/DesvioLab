# Barlow (fuentes locales de la web)

- **Origen:** repositorio oficial <https://github.com/jpt/barlow>, commit `dc2940e2e04ef4ec96c07e23e0f02aefbddd343b`, carpeta `fonts/woff2/`.
- **Descarga:** 2026-12-09, con autorización del propietario (S-19, cierre de rc.3).
- **Integridad:** el hash de blob de git de cada archivo coincide con el del árbol del repositorio en ese commit. El SHA-256 de cada archivo está en `SHA256SUMS`.
- **Licencia:** SIL Open Font License 1.1 (`OFL.txt`), sin «Reserved Font Name» declarado.
  - Los archivos se redistribuyen **sin modificar**.
  - Autores en `AUTHORS.txt`. Copyright 2017 The Barlow Project Authors.
- **Variantes incluidas:** solo las que la web carga, las mismas que pedía a Google Fonts:
  - Barlow 400, 400 itálica, 500 y 600;
  - Barlow Semi Condensed 500, 600 y 700.
- **Uso:** `src/styles/fuentes.css` (`@font-face` con `font-display: swap`). Vite las empaqueta con hash y respeta la subruta de GitHub Pages (`/DesvioLab/`).
