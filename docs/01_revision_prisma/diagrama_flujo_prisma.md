# Diagrama de flujo PRISMA 2020

> **Nota 2026-12-08:** los únicos números reales hasta hoy (búsqueda piloto en OpenAlex y cribado preliminar de un solo revisor automatizado, no válido como cribado PRISMA) están en `cribado_preliminar.md` §4; esta plantilla se mantiene sin números hasta que los revisores humanos ejecuten el procedimiento (`procedimiento_revisores_humanos.md`).
>
> **Plantilla.** Los conteos se llenan desde `registro_busquedas.csv` y `registro_texto_completo.csv` al ejecutar el protocolo. Hasta entonces, **n = ‹pendiente›** en todas las cajas: no se reporta ningún número inventado.

```mermaid
flowchart TD
  subgraph ID["Identificación"]
    A["Registros de bases de datos (n = ‹pendiente›)<br/>Scopus ‹n› · ScienceDirect ‹n› · IEEE Xplore ‹n› · SpringerLink ‹n›"]
    A2["Registros de otros métodos (n = ‹pendiente›)<br/>Google Académico ‹n› · bola de nieve ‹n›"]
    B["Eliminados antes del cribado:<br/>duplicados (n = ‹pendiente›)<br/>marcados por herramienta (n = ‹pendiente›)"]
  end
  subgraph CR["Cribado"]
    C["Registros cribados por título/resumen (n = ‹pendiente›)"]
    D["Registros excluidos (n = ‹pendiente›)"]
    E["Informes buscados a texto completo (n = ‹pendiente›)"]
    F["Informes no recuperados (n = ‹pendiente›)"]
    G["Informes evaluados para elegibilidad (n = ‹pendiente›)"]
    H["Informes excluidos (n = ‹pendiente›):<br/>CE1 tema ‹n› · CE2 método ‹n› · CE3 sin disrupción/respuesta ‹n›<br/>CE4 sin indicadores ‹n› · CE5 publicación ‹n›"]
  end
  subgraph IN["Incluidos"]
    I["Estudios incluidos en la revisión (n = ‹pendiente›)<br/>Informes de estudios incluidos (n = ‹pendiente›)"]
  end
  A --> B --> C
  A2 --> E
  C --> D
  C --> E --> F
  E --> G --> H
  G --> I
```

## Tabla de conteos (fuente para el diagrama)

| Caja | Conteo | Fuente |
|---|---|---|
| Registros por base | ‹pendiente› | `registro_busquedas.csv` |
| Duplicados | ‹pendiente› | informe de deduplicación de Zotero/Rayyan |
| Cribados | ‹pendiente› | Rayyan |
| Excluidos en cribado | ‹pendiente› | Rayyan |
| κ de Cohen (piloto, 50 registros) | ‹pendiente› | hoja de cálculo del piloto |
| Texto completo evaluado | ‹pendiente› | `registro_texto_completo.csv` |
| Excluidos por motivo | ‹pendiente› | `registro_texto_completo.csv` |
| Incluidos | ‹pendiente› | `matriz_extraccion.csv` (filas con `estado = incluido`) |
