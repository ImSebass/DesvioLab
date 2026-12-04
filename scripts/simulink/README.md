# Diagrama de bloques en Simulink (T-59)

Esta carpeta tiene dos scripts que dibujan la misma estructura del modelo de `CLAUDE.md` §3.

| Archivo | Qué hace | Necesita |
|---|---|---|
| `construir_diagrama_desviolab.m` | Arma `DesvioLab_bloques.slx` por código: un subsistema por bloque del modelo. Exporta la figura del nivel superior y la de cada subsistema. | MATLAB R2020a o posterior con Simulink |
| `esquema_bloques.py` | Dibuja con Matplotlib un esquema equivalente, para que la web y los documentos tengan figura mientras no exista la de Simulink | el entorno de Python del proyecto |

## Cómo generar la figura de Simulink

1. Abra MATLAB con la carpeta del repositorio como carpeta actual.
2. Ejecute:

   ```matlab
   run('scripts/simulink/construir_diagrama_desviolab.m')
   ```

3. El script escribe:
   - `scripts/simulink/DesvioLab_bloques.slx`: el modelo, editable en Simulink;
   - `web/public/img/diagrama_bloques_simulink.png`: la vista «Modelo» del sitio la muestra en lugar del esquema;
   - `docs/02_modelo_matematico/figuras/diagrama_bloques_simulink.png` y `simulink_<subsistema>.png`.
4. Versione esos archivos con un commit propio (`T-59: figura de Simulink`).

**Advertencia: el script no se ha probado.** Se escribió en un equipo sin MATLAB. Usa llamadas estándar de la API de Simulink:
- `new_system`, `add_block`, `add_line` y `set_param`;
- `Simulink.BlockDiagram.arrangeSystem` (opcional);
- `print -s` para exportar las figuras.

Si una versión rechaza alguna llamada, el error indica la línea. Los nombres de bloque no llevan «/», porque Simulink lo interpreta como separador de jerarquía.

## Qué representa y qué no

- **Subsistemas:**

  | Subsistema | Contenido |
  |---|---|
  | Perturbaciones | c(t) y T(t) de D0–D4 |
  | Arrhenius | ecuación (2), con T en kelvin |
  | Calidad | ecuación (1) |
  | Movimiento | ecuaciones (9)–(10), con X(t_δ) congelada en un subsistema habilitado |
  | Decisión | Q_est de la ecuación (7′) sin dividir por cero, alerta Q_est < Q_d y δ enclavada |
  | Inventario y flujos | ecuaciones (3)–(6) y el rechazo φ enclavado |
  | Co-flujos | ecuación (11) |
  | Indicadores | valor recuperado, desperdicio e IR de la ecuación (8) |

- **Solver:** `ode4`, que es RK4, con paso fijo de 0,25 h, como `sim_core`. El modelo puede simular el caso nominal de la fresa en D3 con E1 (`usar_regla = 0`) o E2 (`usar_regla = 1`).
- **No incluye:**
  - la localización de eventos por bisección: los cruces ocurren en el paso siguiente, así que los resultados pueden diferir algo de `sim_core`;
  - la incertidumbre Monte Carlo;
  - las estrategias E2R y E3: el agente, el operador y la confianza están en `sim_core/strategies.py`.
- **Referencia:** la implementación de referencia es `sim_core`. Este diagrama es para comunicar la estructura y para el contraste visual con Vensim y Simulink, no para producir resultados.
