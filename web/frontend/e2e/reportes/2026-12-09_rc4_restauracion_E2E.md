# E2E de la restauración visual, rc.4 (2026-12-09)

**Suite:** `web/frontend/e2e/s01_s07_sala.mjs` (S-01 a S-22, con S-16b). **Resultados:** `resultados_dl_final.json`, sobrescrito en esta ejecución. **Capturas:** `capturas_dl_final/`.
**Resultado global: 23 de 23 flujos pasan.** El navegador hizo 642 solicitudes, todas a un único host local; ninguna externa.
Los reportes anteriores (`2026-12-08_dl_final_E2E.md` y `2026-12-09_rc3_E2E.md`) se conservan sin cambios.

## Qué se adaptó en la suite y por qué

La web volvió al diseño anterior a DL-16 por decisión del propietario. Solo se cambiaron expectativas de **presentación**: ninguna comprobación funcional ni de seguridad se quitó o se relajó.

- **S-21.** Ahora comprueba la tipografía original en lugar de Barlow:
  - las 5 caras locales en estado `loaded` (Inter y Urbanist variables, JetBrains Mono en 400, 500 y 600);
  - el título usa Urbanist y el cuerpo, Inter;
  - las fuentes se descargan solo de `/assets/` del propio sitio;
  - no falta ningún glifo del español en las tres familias;
  - la consola queda limpia.
- **S-03, S-04, S-05, S-06, S-07, S-12 y S-17.** Esperan los textos con el separador original «·»:
  - «IA · modelo», «IA · modelo · caché»;
  - «Decisión registrada · Continuar a Bucaramanga · operador»;
  - «Escalado al supervisor · A 9,2 km de Pamplona».

  En la primera ejecución tras la restauración, estos flujos fallaron **solo** por esos textos. Sus comprobaciones funcionales pasaron también entonces: fuente `llm` o `plantilla`, cupo, caché, motivos, contexto temporal, actor y escalamiento.

## Responsividad

`scripts/web/capturas_cdp.mjs` cubre las 5 vistas en 320, 360, 390, 768, 1024, 1440 y 1920 px y en los dos temas: 70 combinaciones, ninguna con desbordamiento horizontal ni errores. Los resultados están en `capturas_restauracion/despues/` y su `desbordamiento.json`. Las comparaciones con las capturas anteriores al rediseño están en `capturas_restauracion/comparaciones/`.

**Limitación del script:** en la segunda pasada (tema oscuro), el mapa de Panel y Seguimiento sale mal proyectado en la captura. El fallo ya ocurría con el rediseño (`capturas_rediseno/despues/panel_1440_oscuro.png`). En un navegador real, en tema oscuro y tras navegar entre vistas, el mapa se dibuja bien (comprobado en el panel del navegador).

## Limitaciones

La ejecución es local. No sustituye a la CI de GitHub (no hubo push) ni a una prueba en Render.
