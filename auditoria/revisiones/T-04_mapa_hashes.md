# T-04 · Mapa de hashes tras retirar `Propuesta Final.docx` del historial

- **Fecha:** 2026-11-24 · **Herramienta:** `git filter-repo` 2.47.0 (`--paths-from-file` con `Propuesta Final.docx`, `--invert-paths --force`).
- **Respaldo previo:** `..\DesvioLab-respaldo.git` (espejo con el historial original, 32 commits) y `..\DesvioLab-privado\Propuesta Final.docx`.
- Los 32 commits se reescribieron: **los hashes anteriores ya no son válidos**. Los hashes citados en documentos fechados antes de T-04 (`CLAUDE.md` §11, `docs/TABLERO.md`, `auditoria/`) se refieren al historial original y se traducen con esta tabla.

| Hash anterior | Hash nuevo | Commit (orden cronológico) |
|---|---|---|
| `8a771db` | `c3315b3` | Andamiaje inicial de DesvioLab (Fase 0) |
| `745da90` | `84c081b` | Respaldo: núcleo de simulación y pruebas (Fases A y T) |
| `7de3600` | `67602db` | Núcleo actualizado y Fase I cerrada: solicitudes 2–6, resultados regenerados |
| `4ba80f3` | `099aa94` | docs: roles definitivos, propiedad de archivos y flujo de trabajo |
| `b2acd8d` | `9059b57` | docs: TABLERO compartido, división tNNa/tNNb y definición de terminado |
| `7ef8669` | `bd668dd` | Amplía las exclusiones de artefactos y archivos locales para T-01 |
| `ef48df2` | `ad7487e` | Versiona el backend web y su entrada compatible con el simulador |
| `19b7b3d` | `fcc7663` | Versiona el frontend, su lockfile y las instrucciones de la web |
| `1818065` | `68d55df` | Registra W4–W13, las solicitudes 7–9 y la verificación de T-01 |
| `5241288` | `f8dd677` | style: corregir hallazgos de ruff en web/backend |
| `3876c4a` | `6c18d97` | Merge t01-versionar-web: versionar el sitio web (T-01) |
| `95a0b09` | `c104191` | docs: cerrar T-01 en el tablero y registrar la integración en CLAUDE.md §11 |
| `9ef4c18` | `1f403cc` | docs: añadir T-32 (finales de línea, antes de T-02) y T-33 al backlog |
| `187857e` | `030224b` | docs(T-33): pasar la verificación de T-01 del tablero a un reporte de revisión |
| `49ddb33` | `2ee3a26` | docs(T-29): alinear la definición de terminado del backlog y de CONVENCIONES con CLAUDE.md §9.2 regla 9 |
| `e266f84` | `9bc8747` | docs(T-30): actualizar la sección "Trabajo multiagente" del README con los roles definitivos |
| `2b94f9f` | `fd83efa` | docs(T-31): paso 2 del flujo y carriles de la Ola 1 con el esquema tNNa/tNNb |
| `4272b6e` | `692bc50` | docs(T-28): dividir T-19 y T-26 en a/b según el principio de propiedad |
| `a609cbc` | `44d6980` | docs(T-18): alinear la documentación con el código (DOC-01, DOC-02, DOC-05, DOC-06) |
| `3a97678` | `258bb34` | Merge t18a-documentacion: T-33, T-29, T-30, T-31, T-28 y T-18 (parcial) |
| `471c68f` | `c67330b` | docs: registrar la integración de t18a-documentacion en CLAUDE.md §11 y en la bitácora |
| `0653e36` | `84116d0` | t34a: regla exacta de la incertidumbre cinética y contrato 1.1.0 |
| `7d31acb` | `05bc8bd` | Merge t34a-incertidumbre-spec: regla de la incertidumbre cinética (T-34) |
| `814fe01` | `c6195c8` | t34a2: E2 y E3 deciden con la cinética nominal; conocer_cinetica como sensibilidad |
| `9e57dcf` | `9433170` | Merge t34a2-ajustes: cinética nominal en las decisiones de E2/E3 (T-34) |
| `e8a522d` | `3eb414a` | T-32: define los finales de línea y los archivos binarios |
| `5411243` | `a308782` | chore: normalizar finales de línea |
| `23cc0d3` | `a923b0f` | T-32: registra la verificación en el tablero |
| `c582eb4` | `aa17cba` | Merge t32-finales-de-linea: finales de línea normalizados con .gitattributes (T-32) |
| `6bb18e1` | `1f4460c` | docs: cerrar T-32 en el tablero y registrar la integración en CLAUDE.md §11 |
| `b97bca2` | `6d5476d` | T-37: reparto con Claude Code como único desarrollador y puntos de control |
| `0e4420b` | `b1521d5` | Merge t37-roles-claude-unico (T-37) |
