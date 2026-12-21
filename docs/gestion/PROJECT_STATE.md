# Estado del proyecto — 2026-12-21

## Referencias

- **Rama principal:** `main`, con `v1.0.0-ag1`, la auditoría externa (PR 1) y el resumen en inglés (PR 2). Repositorio público en GitHub.
- **Contrato:** `1.8.0`.
- **Diseño visual:** `DL-16R`, congelado (`ADR-07`).
- **Roles:** `CLAUDE.md` §9.1 (`ADR-08`).
- **Último cambio:** organización del repositorio y soporte para Linux (`ORG-01` a `ORG-04`), sin cambios en el simulador ni en los resultados.

## Auditoría externa (2026-12-12)

Corrigió 31 hallazgos (`CL-AUD-01` a `CL-AUD-10`, `CL-IA-01` a `CL-IA-05`). Verificación de esa rama: 770 pruebas aprobadas y 9 omitidas, 86/86 de Vitest, 0 vulnerabilidades de npm y las dos huellas de regresión idénticas a las de `v1.0.0-ag1`. Informes: `auditoria/claude/` y `auditoria/integral_duet/`.

## Programa AG-DEV-01 a AG-DEV-04

| Macrofase | Alcance | Hallazgos cubiertos |
|---|---|---|
| `AG-DEV-01` | Seguridad LLM, presupuesto, privacidad, estabilidad y concurrencia API | `AG-H001`, `AG-H002`, `AG-H003`, `AG-H007`, `AG-H008` (mitigado local / B-08 remoto), `AG-H009`, `AG-H010` (agente), `AG-H011`, `AG-H019` (API), `AG-H021` (backend) |
| `AG-DEV-02` | Sala IA, HITL, sesiones, resiliencia 401, aislamiento futuro y mapa | `AG-H004`, `AG-H005`, `AG-H006`, `AG-H012`, `AG-H018`, `AG-H021` (`punto.t_h`) |
| `AG-DEV-03` | Integrador térmico, frontera `Q_min,D`, estadística y endurecimiento de pruebas | `AG-H010` (recortes), `AG-H013`, `AG-H014`, `AG-H017`, `AG-H020` |
| `AG-DEV-04` | CI/CD (`ci.yml` + `pages.yml`), Vitest 5 (0 vulns npm), empaquetado 1.0.0, gobernanza y paquete de cierre | `AG-H015`, `AG-H016`, `AG-H019`, `AG-H022`, `AG-H023` (dependencias externas), `AG-H024` |

## Calidad verificada en `v1.0.0-ag1` (2026-12-10)

Los conteos exactos y registros crudos de la ejecución integral se archivan en `auditoria/cierre_antigravity/RESULTADOS_PRUEBAS_FINALES.md` y `auditoria/cierre_antigravity/evidencias/`. En síntesis:

- `pytest` completo: **686 aprobadas, 9 omitidas** (solo los 8 casos pesados cuando no se activa `DESVIOLAB_CONVERGENCIA_COMPLETA=1` y el contraste externo con Vensim en `test_vensim.py`, B-01); malla ampliada (`DESVIOLAB_CONVERGENCIA_COMPLETA=1`): **51/51** aprobadas; pruebas independientes adaptadas: **14/14** aprobadas.
- `huella_regresion.py --ampliada` (375 casos sin inercia térmica): `366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26` — **idéntica bit a bit** a la línea base `da06e4a`.
- `huella_regresion.py` (269 casos): 261/269 idénticos bit a bit; solo cambian los 8 casos `*-D4-*-ext` con inercia térmica `tau_termico_h=3.0` (`AG-H013`).
- `ruff check .` y `ruff format --check .`: limpios en todos los archivos Python.
- Frontend (`typecheck`, `lint`, `Vitest 5`, `build` y `build --base=/DesvioLab/`): en verde (`71/71`); `npm audit` y `npm audit --omit=dev`: `0` vulnerabilidades.
- E2E (`web/frontend/e2e/s01_s07_sala.mjs`): **25/25** flujos aprobados; regresión visual CDP (`DL-16R`): **70/70** combinaciones sin desbordamientos y **0 px²** de solapamiento en el mapa (`AG-H018`).

*(Historial previo `v1.0.0-rc.1` a `v1.0.0-rc.4` y `DL-19` conservado íntegro en `CHANGELOG.md` y `REGISTRO_CAMBIOS_ESPEC.md`.)*

## Madurez científica

La verificación computacional y de software es amplia, pero la validación científica empírica permanece acotada (`VALIDATION_MATRIX.md`, `DEPENDENCIAS_EXTERNAS.md`): **el proyecto no debe presentarse como empíricamente validado**. Siguen bloqueados externamente Vensim/MATLAB (`B-01`), PRISMA institucional (`B-02`), calibración LLM de pago `T-52` (`B-03`), estudio con participantes (`B-04`), licencia (`B-05`) y comprobaciones remotas en GitHub/Render (`B-08`).
