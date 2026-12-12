# Auditoría del frontend

## 1. Código

| ID | Archivo | Problema | Estado |
|---|---|---|---|
| CL-09 | `src/api/datos.ts` | Corte a los 7 s: la Sala con LLM pasaba a «Modo sin IA» | Corregido: 35 s y `TiempoAgotado` |
| CL-10 | `src/api/datos.ts` | Errores al crear la sesión se tragaban | Corregido |
| CL-11 | `src/components/Shell.tsx` | El diálogo perdía el foco | Corregido |
| CL-12 | `src/views/Sala.tsx` | Carrera de sesión al simular | Corregido |
| CL-13 | `src/views/Sala.tsx` | Sin límite visible, IME, saltos de línea | Corregido |
| CL-14 | `src/views/Sala.tsx` | Cuenta regresiva anunciada cada segundo | Corregido |
| CL-AUD-04 | `src/views/Seguimiento.tsx`, `src/dominio.ts` | La reproducción seguía hasta 72 h tras la llegada | Corregido (`finRecorrido`, `reiniciaReproduccion`) |
| CL-AUD-06 | `src/views/Sala.tsx` | Citas `[campo]` del LLM en el texto | Corregido: desplegable «Datos citados» |
| CL-AUD-07 | `src/dominio.ts` | Punto decimal en textos del motor | Corregido al mostrar (`decimalesEs`) |
| CL-AUD-08 | `Graficas.tsx`, `Seguimiento.tsx`, `TablaCorridas.tsx` | `aria-label` sin rol | Corregido |
| CL-AUD-09 | `src/views/Sala.tsx` | Respuesta de IA no verificada se mostraba como «Modo sin IA» | Corregido: chip «Respuesta verificada sin IA» |

## 2. Recorrido en producción (2026-12-12, navegador en la nube, solo lectura)

Comprobado sobre `https://imsebass.github.io/DesvioLab/` antes del despliegue de esta rama:

- **Panel:** carga con «Datos exportados» de `fresa-D3-E3-r007`. Muestra a la vez indicadores finales (valor recuperado 87,5 %, IR 0,90) y el estado en tránsito a 1,7 h; puede confundir (recomendación, no corregido).
- **Seguimiento:** el control de tiempo iba de 0 a 72 h con ETA de 34,6 h (motivo de CL-AUD-04); el rótulo de la disrupción decía «duración 28.99 h» con punto (CL-AUD-07). Móvil (500 px) y tema oscuro se ven correctos.
- **Experimentos:** KPI, barras por escenario, destino del inventario, matriz, estadística y campaña de confianza cargan. La tarjeta «Estadística» muestra D0 por defecto, donde las estrategias empatan (χ² 0,0, p 1,000); está rotulada, pero no es la más informativa (recomendación).
- **Sala IA:** con `IA · gemini-3.1-flash-lite`, la respuesta a «¿Por qué desviar?» fue coherente con el agente («El agente no recomienda desviar…») pero mostraba citas en bruto (CL-AUD-06). La justificación del agente usa punto decimal (CL-AUD-07).
- **Modelo:** diagramas causal, de Forrester y de bloques cargan en escritorio y móvil.
- «Cargando corrida…» tarda varios segundos al navegar entre vistas.
- La consola mostró errores o avisos, pero la herramienta usada no deja leer su contenido: **no verificado**.

**Sin navegador local:** el entorno no tiene Chromium y la suite E2E del repositorio (`web/frontend/e2e/s01_s07_sala.mjs`) usa rutas de Windows; no se ejecutó.

**Residual:** el distintivo del mapa toca el botón «+» cerca de 390 px; los botones de información de los KPI solo tienen `title` (sin efecto al tocar en móvil).
