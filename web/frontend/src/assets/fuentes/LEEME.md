# Fuentes locales de la web (tipografía original de DesvioLab)

Restauración visual del 2026-12-09 (rc.4): la web vuelve a la tipografía anterior al rediseño DL-16, la que pedía a Google Fonts (Inter 400–700, JetBrains Mono 400–600 y Urbanist 400–800). Se sirve desde el propio sitio, sin Google Fonts (S-19 se conserva). Descarga autorizada por el propietario.

| Familia | Origen (repositorio oficial) | Archivos | Licencia |
|---|---|---|---|
| Inter | <https://github.com/rsms/inter>, etiqueta `v4.1` (commit `e3a3d4c57d5ecc01453a575621882a384c1995a3`), `docs/font-files/` | `InterVariable.woff2` (variable, pesos 100–900) | OFL 1.1, `inter/LICENSE.txt` |
| JetBrains Mono | <https://github.com/JetBrains/JetBrainsMono>, etiqueta `v2.304` (commit `cd5227bd1f61dff3bbd6c814ceaf7ffd95e947d9`), `fonts/webfonts/` | `JetBrainsMono-Regular`, `-Medium` y `-SemiBold.woff2` (400, 500, 600) | OFL 1.1, `jetbrains-mono/OFL.txt`, `AUTHORS.txt` |
| Urbanist | <https://github.com/coreyhu/Urbanist>, etiqueta `1.330` (commit `cdcd01ab1efda2cdc7ae5453209de0f06ab1a7b4`), `fonts/webfonts/` | `Urbanist[ital,wght].woff2`, guardado como `Urbanist-Variable.woff2` (variable, 100–900) | OFL 1.1, `urbanist/OFL.txt`, `AUTHORS.txt` |

- **Integridad:** el hash de blob de git de cada archivo coincide con el del árbol del repositorio en esa etiqueta. El SHA-256 de cada archivo está en el `SHA256SUMS` de su carpeta.
- **Sin modificar:** los archivos se redistribuyen tal cual. El único cambio es el nombre del archivo de Urbanist (sin corchetes, para las URL); ninguna licencia declara «Reserved Font Name».
- **Uso:** `src/styles/fuentes.css` (`@font-face` con `font-display: swap`). Vite las empaqueta con hash y respeta la subruta de GitHub Pages (`/DesvioLab/`).
- **Historia:** entre rc.2 y rc.3 la web usó Barlow (rediseño DL-16, retirado en rc.4); esos archivos siguen en el historial de git (etiqueta `v1.0.0-rc.3`).
