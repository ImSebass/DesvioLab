# Matriz de vacíos

> **Versión preliminar** construida solo con los antecedentes que ya cita la propuesta (P01–P07 de `matriz_extraccion.csv`). Las celdas se basan en lo que la propuesta afirma de cada estudio y deben confirmarse con el texto completo durante la Fase 1. La versión definitiva incorpora los estudios incluidos por el cribado PRISMA.

Leyenda: ● cubre · ◐ cubre parcialmente o de forma indirecta · ○ no cubre · ? por verificar.

| Estudio | DS / simulación continua | Calidad en tránsito (cinética) | Disrupción vial | Falla de frío | Desvío a mercado secundario con costo | Humano en el lazo | Confianza dinámica | IA generativa / LLM | Contexto Colombia/LatAm |
|---|---|---|---|---|---|---|---|---|---|
| P01 Chichi y Mamad (2025) | ◐ (CLD, sin simulación) | ○ | ? | ? | ○ | ● (I5.0) | ○ | ○ | ○ |
| P02 Mao et al. (2026) | ? | ● (percepción de calidad) | ? | ? | ○ | ◐ | ○ | ? | ○ |
| P03 Paredes Rodríguez y Salazar Ramos (2017) | ● | ◐ (factor de deterioro) | ○ | ○ | ○ | ○ | ○ | ○ | ● |
| P04 Esteso et al. (2023) | ● | ? | ◐ (disrupciones) | ? | ○ | ○ | ○ | ○ | ○ |
| P05 Jedermann et al. (2014) | ○ | ● (vida útil remanente) | ○ | ● | ◐ (FEFO a destinos cercanos) | ○ | ○ | ○ | ○ |
| P06 Zomer y Bhoraskar (2021) | ○ | ? | ? | ? | ● (valor neto del redireccionamiento) | ○ | ○ | ○ | ○ |
| P07 Quan y Liu (2025) | ○ | ○ | ○ | ○ | ○ | ◐ | ○ | ● | ○ |
| Teoría: Lee y See (2004); Parasuraman y Riley (1997) | ○ | ○ | ○ | ○ | ○ | ● | ● | ○ | ○ |
| **Este proyecto** | ● | ● (orden 1 + Arrhenius) | ● (c(t) en el tramo Pamplona–Bucaramanga) | ● (D4) | ● (α = 0,70) | ● (E3, τ_H, escalamiento) | ● (ec. 12) | ◐ (sustituto en Monte Carlo; LLM pendiente de calibrar) | ● (corredor Cúcuta–Pamplona–Bucaramanga) |

## Vacío identificado (versión preliminar)

Entre los antecedentes de la propuesta ninguno combina en un mismo modelo:

1. calidad en tránsito con cinética dependiente de la temperatura;
2. disrupción vial con capacidad variable;
3. decisión de desvío a un mercado secundario con su costo;
4. colaboración humano-IA con confianza que evoluciona entre viajes.

Por separado, P03 y P04 cubren la dinámica de sistemas, P05 y P06 la lógica del desvío, y la teoría de confianza la dimensión humana. Ese vacío es el que el proyecto aborda. Debe confirmarse con la búsqueda sistemática, porque un estudio de 2019–2026 no citado podría cubrir varias de estas dimensiones.
