# Hoja de ruta de DesvioLab (actualizada el 2026-12-21)

## Completado

**Programa Antigravity (`v1.0.0-ag1`, 2026-12-10):**

1. `AG-DEV-01` (seguridad, presupuesto LLM, privacidad, disponibilidad y estabilidad API: `AG-H001..H003`, `AG-H007..H011`, `AG-H019`, `AG-H021`).
2. `AG-DEV-02` (Sala IA, HITL, resiliencia 401, aislamiento futuro y mapa sin solapamiento manteniendo el diseño congelado `DL-16R`: `AG-H004..H006`, `AG-H012`, `AG-H018`).
3. `AG-DEV-03` (inercia térmica RK4/bisección, frontera `Q < Q_min,D`, estadística/experimentos y endurecimiento de pruebas: `AG-H010`, `AG-H013`, `AG-H014`, `AG-H017`, `AG-H020`).
4. `AG-DEV-04` (CI/CD con gating en Pages, Vitest 5 sin vulnerabilidades npm, empaquetado 1.0.0, gobernanza y documentación: `AG-H015`, `AG-H016`, `AG-H019`, `AG-H022`).

**Después del cierre:**

1. Auditoría técnica externa e integración en `main` (PR 1, 2026-12-12): `auditoria/claude/` y `auditoria/integral_duet/`.
2. Organización del repositorio y soporte para Linux (`ORG-01` a `ORG-03`, 2026-12-21).

## Siguiente (decisiones del propietario)

1. Auditoría científica y metodológica complementaria por Gemini (B-07).
2. Mejoras propuestas R-01 a R-06 de la auditoría integral (`auditoria/integral_duet/INFORME_FINAL.md`).
3. Comprobaciones en vivo de Render y Cloudflare (B-08).

## Mediano / largo plazo (dependencias externas)
- Contraste empírico-herramental con Vensim y Simulink (B-01).
- Revisión sistemática PRISMA completa en bases institucionales con doble cribado humano (B-02).
- Segunda calibración del agente LLM con presupuesto autorizado (T-52 / B-03).
- Estudio empírico HITL con participantes tras aval ético y facturación activa (B-04).
- Decisión formal de licencia de código y datos (B-05 / ADR-05).
