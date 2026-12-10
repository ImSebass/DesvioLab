# Hoja de ruta de DesvioLab (actualizada en `AG-DEV-04`, 2026-12-10)

## Completado localmente en el programa Antigravity (`desviolab_audit_fix_program`, `v1.0.0-ag1`)
1. `AG-DEV-01` (seguridad, presupuesto LLM, privacidad, disponibilidad y estabilidad API: `AG-H001..H003`, `AG-H007..H011`, `AG-H019`, `AG-H021`).
2. `AG-DEV-02` (Sala IA, HITL, resiliencia 401, aislamiento futuro y mapa sin solapamiento manteniendo el diseño congelado `DL-16R`: `AG-H004..H006`, `AG-H012`, `AG-H018`).
3. `AG-DEV-03` (inercia térmica RK4/bisección, frontera `Q < Q_min,D`, estadística/experimentos y endurecimiento de pruebas: `AG-H010`, `AG-H013`, `AG-H014`, `AG-H017`, `AG-H020`).
4. `AG-DEV-04` (CI/CD con gating en Pages, Vitest 5 sin vulnerabilidades npm, empaquetado 1.0.0, gobernanza y documentación: `AG-H015`, `AG-H016`, `AG-H019`, `AG-H022`).

## Pendiente previo a la integración en `main` (decisiones del propietario)
1. **Auditoría técnica externa independiente por Claude Code** usando `AUDITORIA_EXTERNA_CLAUDE.md` y `AUDITORIA_CIERRE_ANTIGRAVITY/`.
2. **Auditoría científica y metodológica complementaria por Gemini**.
3. Implementar con Antigravity cualquier hallazgo válido derivado de ambas auditorías.
4. Decidir autorización de `merge --no-ff` en `main`, `push` y redespliegue conjunto de Pages + Render (`render.yaml` actualizado) + verificación en vivo de Categoría D (`BLOCKERS.md` B-08).

## Mediano / largo plazo (dependencias externas)
- Contraste empírico-herramental con Vensim y Simulink (B-01).
- Revisión sistemática PRISMA completa en bases institucionales con doble cribado humano (B-02).
- Segunda calibración del agente LLM con presupuesto autorizado (T-52 / B-03).
- Estudio empírico HITL con participantes tras aval ético y facturación activa (B-04).
- Decisión formal de licencia de código y datos (B-05 / ADR-05).
