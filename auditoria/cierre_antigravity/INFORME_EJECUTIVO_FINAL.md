# Informe Ejecutivo Final — DesvíoLab (`v1.0.0-ag1`)

**Fecha:** 2026-12-10  
**Responsable de desarrollo (`ADR-08`):** Antigravity  
**Versión base auditada:** `da06e4a` (`v1.0.0-rc.4`)  
**Versión candidata local:** `v1.0.0-ag1` en rama `desviolab_audit_fix_program` *(sin `push` ni `merge` en `main`)*

---

## 1. Situación General

Se completó íntegramente el programa de desarrollo y corrección (`AG-DEV-01` a `AG-DEV-04` + correcciones de auditoría interna `AG-AUD-INT`) resolviendo los **22 hallazgos técnicos accionables (`AG-H001` a `AG-H022`)** identificados en la auditoría de entrada sobre `da06e4a`, documentando con transparencia el bloqueo externo de validación científica (`AG-H023` / `B-01..B-08`) y preservando los comportamientos especificados conformes (`AG-H024`).

**El diseño visual original restaurado (`DL-16R`, `baseline/visual-dl16r-da06e4a`, `ADR-07`) se conservó intacto**, sin rediseños ni alteraciones en estilos, tipografías, paleta ni layouts.

---

## 2. Logros Verificados en esta Entrega

1. **Cierre de los 6 hallazgos críticos/altos (`AG-H001`..`AG-H006`):**
   - **Seguridad y presupuesto LLM:** `agent_llm.py` ya no carga `.env` al importarse, exige `DESVIOLAB_PERMITIR_LLM=1` en Python directo (`0` intentos HTTP bloqueados) y rechaza tokens negativos (`AG-H001`, `AG-H002`).
   - **Disponibilidad API:** las rutas batch (`/api/experimentos/{p}`, `/api/confianza/{p}`) se ejecutan fuera del candado global `RLock`, bajando la latencia concurrente de `72.9 s` a `< 50 ms` (`AG-H003`).
   - **Protocolo HITL en Sala IA y frontend:** escalamiento a `< 10 km` de Pamplona normaliza `aceptada=True` y oculta «Rechazar» (`AG-H004`); `simular()` renueva sesión automáticamente ante `401` (`AG-H005`); campana global, contexto backend y panel `Reporte` (incluso tras expiración `401`) eliminan fugas de eventos/KPIs futuros (`AG-H006`).
2. **Estabilidad de sesiones, privacidad e infraestructura (`AG-H007`..`AG-H012`, `AG-H015`, `AG-H016`, `AG-H018`, `AG-H019`, `AG-H021`, `AG-H022`):**
   - Idempotencia exacta en `/api/decision`, privacidad/redacción ampliada de PII y URLs con credenciales, purga JSONL segura, resincronización del ciclo `k` tras `401` (`S-24`), insignia del mapa reubicada con `0 px²` de colisión contra etiquetas de ciudades, actualización a `vitest ^5.1.2` (`0` vulnerabilidades `npm audit`), CI/Pages encadenados y documentación/gobernanza sincronizada (`ADR-07`, `ADR-08`).
3. **Modelo matemático, simulación y pruebas (`AG-H010`, `AG-H013`, `AG-H014`, `AG-H017`, `AG-H020`):**
   - El modelo base sin inercia térmica mantiene **exactitud bit a bit** respecto a `da06e4a` (`366bfa29...` en 375 casos). La extensión de inercia térmica (`tau_termico_h > 0`) converge a `< 1e-4 h` en `AG-H013`.
   - Suites verificadas en su estado final (`decbfeb`): **`686 passed, 9 skipped`** en `pytest` (`94 %` cobertura), **`51/51`** malla ampliada, **`14/14`** pruebas independientes, **`71/71`** Vitest, **`25/25`** E2E en Chromium headless y **`70/70`** combinaciones visuales sin desbordamiento.

---

## 3. Riesgos Residuales y Bloqueos Externos Declarados

- **Validación científica y empírica NO completada (`AG-H023`):** permanecen bloqueados externamente Vensim PLE y MATLAB/Simulink (`B-01`), PRISMA institucional con doble revisor humano (`B-02`), calibración LLM pagada `T-52` tras no superar `T-49` (`B-03`), estudios piloto con participantes y aval ético (`B-04`) y licencia (`B-05`).
- **Infraestructura remota (`B-06`/`B-08`):** GitHub Actions, Render Free (`cf-connecting-ip`, disco efímero y RSS Linux real — en Windows bajo estrés artificial el residente `WorkingSet` se mantuvo en `247.92 MB`, aunque `PrivateBytes` alcanzó `919.95 MB`) y el borde Cloudflare no han sido comprobados en vivo porque no existe autorización de `push` ni despliegue.
- **Datos históricos `docs/04_resultados_articulo/datos/sensibilidad_extensiones.csv`:** conservados en su instantánea histórica (`delta_inercia_termica.txt`: `0.000500 pp` máx. en `inercia_termica`, `0` cambios en tablas a 1 decimal o `web/public/data/`).

---

## 4. Próximos Pasos Recomendados al Propietario

1. Entregar esta rama (`desviolab_audit_fix_program`, etiqueta local `v1.0.0-ag1`) a **Claude Code** para su **auditoría técnica externa independiente** utilizando [`../AUDITORIA_EXTERNA_CLAUDE.md`](../AUDITORIA_EXTERNA_CLAUDE.md).
2. Una vez superada la auditoría técnica externa (y atendida cualquier observación), autorizar `merge`/`push`/despliegue (`B-06`, `B-08`) y abordar con **Gemini** y el equipo investigador los bloqueos científicos (`B-01`..`B-05`).
