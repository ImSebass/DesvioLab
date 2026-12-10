# Evaluación Final del Frontend y Consistencia Visual (`DL-16R`) — DesvíoLab

**Fecha:** 2026-12-10  
**Línea base visual congelada:** `baseline/visual-dl16r-da06e4a` (`da06e4a526271f4cf0b0ff69b746b9fc35b5b4f4`, ADR-07)  
**Rama / versión candidata:** `desviolab_audit_fix_program` (`v1.0.0-ag1`)

---

## 1. Respeto estricto a la congelación visual (`DL-16R`, ADR-07)

Por directiva expresa del propietario, el diseño visual `DL-16R` quedó **aprobado y congelado** de forma definitiva. Ninguna fase realizó rediseños, cambios estéticos ni modificaciones en hojas de estilo, tipografía, paleta, degradados o distribución visual.

- **Verificación criptográfica (`manifiestos/comparacion_visual_dl16r.json`):**
  - `32 / 35` archivos visuales/componentes/documentos tipográficos idénticos byte a byte (blob Git normalizado LF) respecto a `da06e4a`.
  - `sin_cambios_en_styles_o_fuentes: true`: las `9` hojas de estilo (`src/styles/*.css`), `web/frontend/index.html` y los `14` archivos de la carpeta tipográfica (`InterVariable`, `Urbanist-Variable`, `JetBrainsMono`, `OFL.txt`/`LICENSE.txt`/`SHA256SUMS`/`LEEME.md`) permanecen **100 % inalterados**.
  - Los únicos `3` componentes tocados obedecieron exclusivamente a correcciones funcionales o de superposición objetiva:
    1. `web/frontend/src/views/Panel.tsx` (`encodeURIComponent(corrida.run_id)`, `AG-H018`).
    2. `web/frontend/src/components/MapaCorredor.tsx` (desplazamiento de la insignia `.mapa-incidente` del `km 91` al `km 118` para eliminar el solapamiento sobre la etiqueta «Pamplona», `AG-H018`).
    3. `web/frontend/src/views/Sala.tsx` (retiro del botón «Rechazar» bajo escalamiento `< 10 km` `AG-H004`, sincronización de ciclo `k` tras `401` `AG-H012`, y ocultamiento persistente de KPIs/«Ver seguimiento» en `Reporte` mientras exista ciclo pendiente incluso tras expirar la sesión `AG-H006`).
- *(Además se ajustaron `App.tsx` para el filtrado temporal de la campana global en `AG-H006`, `api/datos.ts` para renovación ante `401` en `simular()` `AG-H005`, `api/datos.test.ts`, `package.json`/`package-lock.json` para `vitest ^5.1.2`, y la suite E2E `e2e/s01_s07_sala.mjs`.)*

---

## 2. Correcciones funcionales y de flujo HITL resueltas

| Hallazgo | Corrección aplicada | Evidencia de verificación |
|---|---|---|
| **`AG-H004`** (`HIGH`) | `Sala.tsx` oculta «Rechazar» y el texto de rechazo cuando `cercaPamplona` es verdadero (`xActual < L_P_KM && L_P_KM - xActual <= 10`), alineado con la normalización `aceptada=True` en `sim_core/api.py`. | Flujo `S-12` y captura `capturas/e2e_final/S-12a_sala_escalado_por_cercania.png` (`25/25` PASA). |
| **`AG-H005`** (`HIGH`) | `web/frontend/src/api/datos.ts:simular()` captura `HTTP 401`, invoca `olvidarSesion()` y reintenta una vez con sesión renovada. | Pruebas unitarias en `src/api/datos.test.ts` (`71/71` Vitest). |
| **`AG-H006`** (`HIGH`) | `App.tsx` filtra eventos futuros y `escalamiento` co-instantáneo de la campana y desactiva el enlace de seguimiento desde allí cuando `cicloPendienteSala` está abierto. En la auditoría interna del Paso 5 se detectó además que en `Sala.tsx`, al expirar la sesión (`401`), `puedeDecidir` pasaba a `false` y `<Reporte>` mostraba KPIs y `Ver seguimiento`; se corrigió sustituyendo `oculto={puedeDecidir}` por `oculto={cicloPendiente}` (independiente de `sesion.iniciada`). | Flujos `S-23` y `S-11`, más inspección visual directa de `capturas/e2e_final/S-11b_decision_sesion_expirada.png` tras la corrección (muestra mensaje de cierre pendiente y botón `Ver seguimiento` deshabilitado). |
| **`AG-H012`** (`MEDIUM`) | `Sala.tsx` detecta `r.sesionRenovada && k > 0`, re-simula el lote base (`App.tsx` reinicia `decisionesInteractivas` a `k=0`), restablece `iniciada` y avisa al operador. | Flujo `S-24` en `e2e_final/resultados_dl_final.json` (`decideTrasRenovacionSin422: true`). |
| **`AG-H016`** (`MEDIUM`) | Actualización de `vitest` a `^5.1.2` + `npm audit fix` (sin `--force`). | `evidencias/npm_audit.json` y `npm_audit_prod.json`: **`0` vulnerabilidades totales** (`critical=0, high=0, moderate=0, low=0`). |
| **`AG-H018`** (`LOW`) | Ancla de `.mapa-incidente` en `MapaCorredor.tsx:127` reubicada en `km 118`; `encodeURIComponent(corrida.run_id)` en `Panel.tsx:26`. | Medición geométrica CDP en `evidencias/mapa_bbox_ag_h018.json`: **`0 px²`** de intersección con Pamplona, Bucaramanga y Cúcuta en `390, 768, 1024, 1440, 1920 px`; verificado visualmente en `capturas/post_correcciones/panel_1440_claro.png`. |

---

## 3. Verificaciones ejecutadas en el frontend candidato

- **TypeScript (`tsc --noEmit`), ESLint (`--max-warnings 0`), Vitest y compilaciones (`evidencias/frontend_validacion.txt`):**
  - `typecheck`: salida `0`.
  - `lint`: salida `0` (`0` errores, `0` warnings).
  - `Vitest v5.1.2`: **`4` archivos, `71` pruebas aprobadas** (`src/rutas.test.ts`: 3, `src/styles/tokens.test.ts`: 40, `src/dominio.test.ts`: 9, `src/api/datos.test.ts`: 19).
  - `vite build --base=/DesvioLab/`: compilado en `51` módulos (`exit 0`).
  - `vite build` (raíz): compilado en `51` módulos (`exit 0`).
- **Suite E2E completa (`web/frontend/e2e/s01_s07_sala.mjs`, `evidencias/e2e_final_log.txt`):**
  - **`25 / 25` flujos aprobados (`S-01`..`S-24` + `S-16b`)**, **`0` fallos**, **`0` peticiones externas** (`S-19`), fuentes locales `Inter`, `Urbanist` y `JetBrains Mono` verificadas (`S-21`) y ausencia de desbordamiento horizontal a `390 px` en las 5 vistas (`S-14`).
- **Regresión visual multi-ancho (70 combinaciones: 5 vistas × 7 anchos `320..1920 px` × temas claro y oscuro):**
  - Línea base `capturas/linea_base_dl16r/` y captura `capturas/post_correcciones/` (`evidencias/desbordamiento_dl16r.json`, `evidencias/desbordamiento_post.json`): **`70 / 70` combinaciones con `ok: true` (`scrollW <= W`, 0 errores de consola o página)**. *(Nota: tras `capturas/post_correcciones/` se aplicó únicamente la corrección de lógica de visibilidad en `Sala.tsx`, sin alterar CSS, layout ni componentes gráficos, revalidada con E2E `25/25` y captura `S-11b_decision_sesion_expirada.png`.)*

---

## 4. Riesgos residuales conocidos

1. **Solapamiento menor en ancho móvil `390 px` frente a control de zoom (`AG-H018` residual):** En `capturas/post_correcciones/seguimiento_390_claro.png` (`evidencias/mapa_bbox_ag_h018.json`, `ancho=390`), la esquina derecha del distintivo `Bloqueo vial · c = 0` (`right: 340.70`) queda próxima o parcialmente bajo el botón `+` de `.mapa-zoom`. La intersección con las tres etiquetas geográficas (Pamplona, Bucaramanga, Cúcuta) es `0 px²` en todos los anchos.
2. **Renovación fallida en `simular()` ante `429` (`datos.ts:156`):** Si `POST /api/sesiones` rechaza por límite (`429`), `.catch(() => null)` permite intentar `POST /api/simular` sin cabecera de sesión en esa única invocación puntual.
3. **Accesibilidad asistida manual:** Se mantienen verificados contraste por tokens (`40/40`), landmarks DOM (`h1`, `nav`, `main`) y ausencia de desbordamiento; no se ejecutó lectura presencial con lector de pantalla real (NVDA/JAWS) ni auditoría de contraste sobre texto secundario literal inline fuera de `tokens.css`.
