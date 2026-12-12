# Auditoría de seguridad y privacidad

**Secretos.** Búsqueda en los archivos versionados de patrones de claves (`AIza…`, `sk-…`, `ghp_…`, `github_pat_…`): solo aparecen claves ficticias de prueba (`AIzaSyFICTICIA_…`, `sk-fake-audit-key-…`, `AIzaSyDummyTestKey…`) en `tests/` y en carpetas de auditorías anteriores. `.env` está en `.gitignore`; solo se versiona `.env.example`. La clave del asistente vive en el panel de Render (`sync: false` en `render.yaml`).

**Correcciones.**
- CL-01/CL-04: límites de entrada contra agotamiento de memoria y pasos inestables.
- CL-02/CL-AUD-05/CL-AUD-09: cupo diario por cliente atómico, que cuenta todo intento al proveedor y se devuelve al día de la reserva.
- CL-05: IPv6 agrupada por /64. Consecuencia a declarar: un aula en la misma red IPv6 comparte cubeta y cupo diario.
- CL-06: 500 con cabeceras CORS, sin traza al cliente.
- CL-07 y CL-AUD-09: redacción de tokens de GitHub, `Basic`, cabeceras de autorización, claves en JSON, contraseñas, cédulas, celulares colombianos y tarjetas (Luhn); «clave» solo con `=` para no redactar castellano corriente. Un número de 10 dígitos que empieza por 3 se redacta aunque sea una semilla (se prefiere privacidad).
- CL-08: `pages.yml` con permisos mínimos y sin construir tras un CI lanzado desde un fork.
- CL-IA-04/CL-AUD-09: la pregunta del usuario no puede abrir ni cerrar su delimitador en el prompt.
- CL-IA-05: las respuestas del LLM se validan antes de mostrarse.

**Controles existentes que se conservaron:** `--no-proxy-headers` en Uvicorn e IP del cliente desde `cf-connecting-ip` (AS-01R); sesiones emitidas por el servidor; registro mínimo de la Sala con retención de 30 días; agente LLM de decisión bloqueado en producción.

**Residual:** acciones de GitHub fijadas por etiqueta (`@v4`), no por SHA; los 422 muestran nombres internos; el validador del LLM es heurístico. No se hicieron pruebas invasivas ni de carga sobre producción.

Dependencias: `npm audit` 0 vulnerabilidades en la rama. `pip-audit` dio 0 en la línea base; no se repitió tras los cambios porque no se tocaron dependencias de Python.
