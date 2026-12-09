# Resoluciones de la auditoría interna (2026-12-08)

Este documento responde a `auditoria/final/auditoria_interna.md`, que se conserva sin cambios (CLAUDE.md §9.2 regla 1). La auditoría la hizo un subagente independiente (Opus), que verificó el código, las pruebas y los datos sin fiarse de la documentación.

También recoge los hallazgos del E2E final, que están en `web/frontend/e2e/reportes/2026-12-08_dl_final_E2E.md` y son de un subagente distinto.

## Hallazgos de la auditoría

| ID | Severidad | Resolución | Evidencia |
|---|---|---|---|
| AI-01 | medio | **Corregido.** Si el cuerpo llega sin `Content-Length` (por trozos), el middleware lo lee con un tope de 64 KiB y responde 413 en cuanto lo supera. La ruta recibe intacto lo que ya se leyó. | `sim_core/api.py` (`limites_y_version`); `test_ai01_cuerpo_por_trozos_demasiado_grande_413`, `test_ai01_cuerpo_por_trozos_pequeno_llega_intacto` |
| AI-02 | medio | **Corregido.** Un `GET /api/corridas/{id}` o `/api/telemetria/{id}` cuya corrida no está en memoria la simula, y ahora cuesta lo mismo que `POST /api/simular`: 10 fichas. Leer una corrida ya guardada sigue costando 1. | `costo_solicitud`; `test_ai02_lectura_que_simula_cuesta_como_simular` |
| AI-03 | bajo | **Se resuelve al cerrar.** La etiqueta `v1.0.0-rc.2` se crea en el último paso, después del saneamiento del historial. | `git tag -l` al final |
| AI-04 | bajo | **Corregido.** El manifiesto toma `metadatos.json` del directorio o de su `datos/`: <ul><li>figuras y web usan los de `datos/`, que salen del mismo paso;</li><li>las sensibilidades tienen ahora commit de generación;</li><li>los CSV de la frontera llevan un bloque `otra_ejecucion` con su script y su commit (`explorar_frontera.py` no escribe metadatos).</li></ul> | `sim_core/identidad.manifiesto_directorio`, `scripts/manifiesto_resultados.py`, `manifiesto_resultados.json` |
| AI-05 | medio | **Corregido.** Hay una muestra ampliada de 375 casos con huella propia (`--ampliada`). La huella base de 269 casos no cambia. La ampliada cubre: <ul><li>30 réplicas de E3 en D3 por producto y modo de rechazo;</li><li>confianza inicial 0,1;</li><li>cinética conocida, rango de Q0 y modo nominal;</li><li>decisiones humanas aceptadas, tardías (2,5 h) y rechazadas.</li></ul> Cobertura: 16 segundos rechazos, 73 rechazos del operador, 76 `sin_respuesta_2h` y 178 a menos de 10 km. **La huella es idéntica antes (`6c755d3`, extraído con `git archive`) y después de la refactorización: `366bfa29…`.** La API y la sensibilidad siguen cubiertas solo por sus pruebas. | `scripts/huella_regresion.py --ampliada` |
| AI-06 | bajo | **Riesgo residual documentado.** <ul><li>El instante de la decisión lo propone el navegador, porque el reloj de la Sala (1 s real = 1 min simulado) vive en el cliente. El servidor fija el actor y el escalamiento a partir de ese instante, pero no puede verificarlo sin un reloj propio por sesión.</li><li>La cercanía a Pamplona se evalúa donde se abrió el ciclo, como dice CLAUDE.md §6.</li></ul> Un servidor con reloj por sesión queda como trabajo futuro. | `docs/gestion/BLOCKERS.md` (riesgos residuales) |
| AI-07 | bajo | **Corregido.** `DESVIOLAB_REGISTROS_RETENCION_DIAS` purga también `logs/agente/interacciones.jsonl`, la primera vez que se escribe en él en cada proceso. | `sim_core/agent_llm._registrar_log_jsonl`; `test_ai07_retencion_purga_el_registro_del_agente` |
| AI-08 | bajo | **Corregido.** La huella del registro mínimo pasa a ser un HMAC-SHA256 con la sal de los seudónimos, en lugar de un SHA-256 sin sal. Con la sal, una pregunta corta ya no se recupera con un diccionario. Los nombres de los campos (`pregunta_sha256`, `respuesta_sha256`) se conservan. | `sim_core/privacidad.huella`; `test_ai08_huella_con_sal_no_es_sha256_plano` |
| AI-09 | bajo | **Riesgo residual documentado.** El tope diario vive en memoria, así que en Render gratuito, que se duerme y reinicia, es un tope por proceso. No hay costo posible: proyecto sin facturación, nivel gratuito. | `BLOCKERS.md` |
| AI-10 | bajo | **Aceptado como diseño.** `.env` no puede conceder permisos, que es la protección del bloque C. Puede ajustar topes y URL, pero solo con un permiso del entorno real tiene efecto alguno. | `sim_core/entorno.py` |
| AI-11 | informativo | Aceptado. El marcador `slow` queda registrado para uso futuro. | `pyproject.toml` |
| AI-12 | informativo | Pendiente de la publicación. La CI no se ha ejecutado en GitHub. Fijar las acciones por SHA queda como mejora. | `verificacion_ci_local.md` |
| AI-13 | informativo | **Abierto** (también lo encontró el E2E, en el flujo S-19). Ver más abajo. | — |
| AI-14 | informativo | Aceptado. Los identificadores públicos (usuario de GitHub, autores del artículo) son intencionales. El correo personal solo está en los metadatos de autor de git, que ya están en `main` publicado. Ver `saneamiento_historial.md`. | — |
| AI-15 | informativo | Aceptado. Además de la medida automática, las capturas se revisaron a ojo. | `web/frontend/e2e/reportes/capturas_rediseno/despues/` |
| AI-16 | informativo | Aceptado como desviación del programa de consolidación. Las sub-ramas se fusionaron con `--no-ff` (por ejemplo `832ac13`). La integración en `main` espera autorización. | — |
| AS-01 | medio (sospecha) | **Sin verificar.** Hay que confirmar con las cabeceras reales de Render que la última IP de `X-Forwarded-For` es la del cliente antes de desplegar con `DESVIOLAB_CONFIAR_PROXY=1`. Queda en `HANDOFF.md`. | — |
| AS-02 | bajo (sospecha) | Aceptado. Expulsar entradas por LRU solo es posible con más de 10 000 clientes distintos. | — |
| AS-03 | bajo (sospecha) | Aceptado, con un margen amplio. La calibración pagada sigue bloqueada (B-03). | — |

## Hallazgos del E2E final

| Hallazgo | Resolución |
|---|---|
| **S-19: Google Fonts** (`fonts.googleapis.com`, 32 solicitudes) | **Abierto.** Es la deuda T-24 (CLAUDE.md §9.3). Corregirlo exige descargar y servir las fuentes desde el propio sitio, y descargar archivos requiere la autorización expresa del propietario. Mientras tanto, cada visitante contacta a Google. Ninguna llamada de la API ni del proveedor sale de 127.0.0.1. |
| La primera pregunta de la Sala enviaba `t_h = tf_h` | **Corregido** en `web/frontend/src/views/Sala.tsx`: antes de la primera respuesta se usa el ciclo pendiente. El servidor ya limitaba el instante, así que no había fuga. |
| Un doble clic en Aceptar enviaba dos decisiones | **Corregido:** una marca síncrona (`useRef`) descarta el segundo clic. La idempotencia del servidor ya absorbía el duplicado. |
| 404 de `/img/diagrama_bloques_simulink.png` en Modelo | Esperado: MATLAB no se ha ejecutado (T-59) y la web muestra la figura de respaldo. |
| «Nueva sesión» de la barra lateral no renueva el cupo de preguntas | Intencional: es una conversación local; el cupo es de la sesión del servidor. Se anota para el equipo. |

## Actualización de rc.3 (2026-12-09)

Las filas anteriores se conservan como estaban en rc.2. En rc.3 cambian estas:

| Hallazgo | Estado en rc.3 | Evidencia |
|---|---|---|
| AI-06 | **Mitigado.** El servidor anota cuándo entrega cada ciclo a cada sesión: 422 si el ciclo no se entregó; si el retardo declarado no cuadra con el medido, registra el medido; con el plazo de 2 h vencido, el supervisor actúa a las 2 h. Residual: RC3-02 (ver `resoluciones_auditoria_interna_rc3.md`). | `c43e2b7` y correcciones de rc.3; `tests/test_reloj_decisiones.py`; E2E S-22 |
| AI-09 | **Mitigado.** Tope diario en disco, con bloqueo entre procesos, expiración por día UTC y falla cerrada. Corrección posterior para Windows (`PermissionError` durante el borrado del bloqueo). Residual: disco efímero en Render gratuito. | `c43e2b7`, `ad3a856`; `tests/test_contador_diario.py` (9, con 4 procesos) |
| AI-13 y S-19 | **Resuelto.** Fuentes Barlow descargadas del repositorio oficial `jpt/barlow` (OFL 1.1, sin modificar, sumas SHA-256 versionadas) y servidas desde el sitio; sin Google Fonts. | `30e7729`, `7587263`; E2E S-19 y S-21 |
| AS-01 | **Mitigado, verificado solo en local.** El par debe ser privado o local para leer cabeceras; nunca se usa la entrada izquierda de `X-Forwarded-For`; número de saltos y cabecera del borde configurables; IP validada. Falta la comprobación en Render desplegado. | `c43e2b7`; `tests/test_ip_cliente.py` (15) |
