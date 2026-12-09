import { useState, type CSSProperties } from 'react';
import { etiquetaFuente, obtenerConfianza, obtenerExperimento } from '../api/datos';
import { GraficaLineas } from '../components/Graficas';
import { Dialogo, Enlace, type Navegar } from '../components/Shell';
import { Barra, BotonIcono, Carga, Encabezado, ErrorDatos, Icono, Kpi, Producto, Tarjeta, Vacio, useDatos } from '../components/ui';
import { colorEstrategia, formatear, fraccion, nombresEscenario, nombresEstrategia, nombresProducto, pct } from '../dominio';
import { ESCENARIOS, ESTRATEGIAS, PRODUCTOS, type CeldaExperimento, type EscenarioId, type EstrategiaId, type ProductoId, type ResultadoExperimento } from '../types/contracts';

const media = (lista: number[]) => lista.length ? lista.reduce((a,b) => a+b, 0) / lista.length : 0;
const medir = (celdas: CeldaExperimento[], clave: 'valor_recuperado_pct' | 'desperdicio_pct' | 'indice_resiliencia') =>
  media(celdas.map(c => c[clave].media));
const mejor = (celdas: CeldaExperimento[]) => celdas.reduce<CeldaExperimento | undefined>((a,b) =>
  !a || b.valor_recuperado_pct.media > a.valor_recuperado_pct.media ? b : a, undefined);

export function Experimentos({ productoInicial, navegar }: { productoInicial: ProductoId; navegar: Navegar }) {
  const [producto, setProducto] = useState(productoInicial);
  const [escenario, setEscenario] = useState<EscenarioId | undefined>('D3');
  const [detalle, setDetalle] = useState(false);
  const { datos, cargando, error, reintentar } = useDatos(() => obtenerExperimento(producto), producto);
  const exp = datos?.datos;
  const celdas = exp?.celdas ?? [];
  const seleccion = escenario ? celdas.filter(c => c.escenario === escenario) : celdas;
  const valores = {
    valor: medir(seleccion, 'valor_recuperado_pct'),
    desperdicio: medir(seleccion, 'desperdicio_pct'),
    ir: medir(seleccion, 'indice_resiliencia'),
    innecesarios: media(seleccion.map(c => c.pct_desvios_innecesarios)),
  };
  const ganador = [...ESTRATEGIAS].sort((a,b) => medir(seleccion.filter(c => c.estrategia === b), 'valor_recuperado_pct') -
    medir(seleccion.filter(c => c.estrategia === a), 'valor_recuperado_pct'))[0];
  const estilo = colorEstrategia(ganador);
  return <div className="experimentos">
    <Encabezado titulo="Resultados del experimento" subtitulo="Comparación factorial de E1, E2, E2R y E3 en los escenarios D0–D4">
      <label className="select-simple selector-producto"><Icono nombre={producto} className={producto} tamano={16} /><span className="sr">Producto del experimento</span>
        <select value={producto} onChange={e => setProducto(e.target.value as ProductoId)}>
          {PRODUCTOS.map(p => <option key={p} value={p}>{nombresProducto[p]}</option>)}</select><Icono nombre="chevron" tamano={13} /></label>
      <span className="chip chip-replicas"><Icono nombre="barras" tamano={14} />{exp?.replicas ?? 30} réplicas</span>
      <Enlace ruta={`/sala?contexto=experimentos&producto=${producto}${escenario ? `&escenario=${escenario}` : ''}`} navegar={navegar} className="boton primario"><Icono nombre="ia" tamano={16} /> Preguntar a la IA</Enlace>
    </Encabezado>
    {cargando ? <Carga /> : error ? <ErrorDatos error={error} reintentar={reintentar} /> : !datos || !exp || !celdas.length
      ? <Tarjeta><Vacio titulo="Sin resultados disponibles" detalle="Selecciona otro producto." /></Tarjeta> : <>
        <div className="experimentos-sublinea">
          <span className="chip etiqueta-fuente"><i />{etiquetaFuente[datos.origen]}</span>
          <div className="segmentado" role="group" aria-label="Escenario de los indicadores">
            <button type="button" aria-pressed={!escenario} onClick={() => setEscenario(undefined)}>Todos</button>
            {ESCENARIOS.map(d => <button type="button" key={d} aria-pressed={escenario === d} title={nombresEscenario[d]} onClick={() => setEscenario(d)}>{d}</button>)}
          </div>
          <span className="muted">{escenario ? `${escenario}: ${nombresEscenario[escenario]}` : 'Promedio de los cinco escenarios'}</span>
        </div>
        <div className="experimentos-kpis">
          <Kpi etiqueta="Valor recuperado medio" valor={formatear(valores.valor)} unidad="%" icono="valor" tono={estilo}
            definicion="100 × (S_E + α × S_R) / (I₀ × Q₀)" detalle={<span>Mayor valor medio: <b>{ganador}</b> ({nombresEstrategia[ganador].toLowerCase()})</span>} progreso={valores.valor} />
          <Kpi etiqueta="Desperdicio medio" valor={formatear(valores.desperdicio)} unidad="%" icono="caja" tono="var(--perdido)"
            definicion="100 × W / I₀" progreso={valores.desperdicio} />
          <Kpi etiqueta="IR medio" valor={formatear(valores.ir, 2)} icono="escudo" tono="var(--entregado)"
            definicion="Promedio temporal del valor relativo P(t) / P₀" progreso={valores.ir * 100} />
          <Kpi etiqueta="Desvíos innecesarios" valor={formatear(valores.innecesarios)} unidad="%" icono="ruta" tono="var(--brand-2)"
            definicion="Porcentaje de desvíos en los que el lote se habría aceptado en Bucaramanga" progreso={valores.innecesarios} />
        </div>
        <div className="experimentos-principal">
          <Tarjeta titulo="Valor recuperado por escenario y estrategia" className="tarjeta-barras"
            accion={<BotonIcono icono="expandir" etiqueta="Ampliar comparación por escenario" onClick={() => setDetalle(true)} />}>
            <Comparacion celdas={celdas} escenario={escenario} cambiar={setEscenario} />
          </Tarjeta>
          <Tarjeta titulo={escenario ? `Destino del inventario en ${escenario}` : 'Destino del inventario, todos los escenarios'} className="tarjeta-dona">
            <Destinos celdas={seleccion} />
          </Tarjeta>
        </div>
        <div className="experimentos-secundario">
          <PorProducto activo={producto} elegir={setProducto} />
          <Tarjeta titulo="Por escenario"><div className="lista-progreso">
            {ESCENARIOS.map(d => {
              const valor = medir(celdas.filter(c => c.escenario === d), 'valor_recuperado_pct');
              return <button key={d} type="button" className="progreso-fila" aria-pressed={d === escenario} onClick={() => setEscenario(d === escenario ? undefined : d)}>
                <span><b className="mono">{d}</b> {nombresEscenario[d]}<strong>{pct(valor)}</strong></span><Barra valor={valor} /></button>;
            })}
          </div></Tarjeta>
          <Estadistica exp={exp} escenario={escenario} />
        </div>
        <div className="experimentos-final">
          <Tarjeta titulo="Matriz de valor recuperado" className="tarjeta-matriz">
            <table><thead><tr><th scope="col">Estrategia</th>{ESCENARIOS.map(d => <th key={d} scope="col">{d}</th>)}</tr></thead>
              <tbody>{ESTRATEGIAS.map(e => <tr key={e}><th scope="row"><span className="matriz-estrategia"><Marca estrategia={e} />{e}</span><span>{nombresEstrategia[e]}</span></th>
                {ESCENARIOS.map(d => {
                  const grupo = celdas.filter(c => c.escenario === d);
                  const celda = grupo.find(c => c.estrategia === e);
                  const valor = celda?.valor_recuperado_pct.media ?? 0;
                  return <td key={d}><button type="button" className={celda && mejor(grupo) === celda ? 'matriz-ganador' : ''}
                    style={{ '--intensidad': `${valor}%` } as CSSProperties} onClick={() => setEscenario(d === escenario ? undefined : d)}
                    aria-label={`${e} ${d}, ${celda ? pct(valor) : 'sin datos'}`} aria-pressed={escenario === d}>{celda ? pct(valor) : '—'}</button></td>;
                })}</tr>)}</tbody></table>
          </Tarjeta>
          <Confianza producto={producto} />
        </div>
        {detalle && <Dialogo titulo="Valor recuperado por escenario" cerrar={() => setDetalle(false)} className="grafica-dialogo">
          <Comparacion celdas={celdas} escenario={escenario} cambiar={setEscenario} />
        </Dialogo>}
      </>}
  </div>;
}

// Forma propia de cada estrategia: se distinguen sin depender del color (DL-16, accesibilidad)
const FORMAS: Record<EstrategiaId, string> = {
  E1: 'M-5 0a5 5 0 1 0 10 0a5 5 0 1 0 -10 0',
  E2: 'M-4.5 -4.5h9v9h-9z',
  E2R: 'M0 -6l6 6-6 6-6-6z',
  E3: 'M0 -6l6 10.4h-12z',
};
function Marca({ estrategia }: { estrategia: EstrategiaId }) {
  return <svg width="14" height="14" viewBox="-7 -7 14 14" aria-hidden="true"><path d={FORMAS[estrategia]} fill={colorEstrategia(estrategia)} /></svg>;
}

/** Puntos con IC 95 % por escenario: las diferencias entre estrategias son de pocos puntos y una barra las esconde. */
function Comparacion({ celdas, escenario, cambiar }: { celdas: CeldaExperimento[]; escenario?: EscenarioId; cambiar: (d?: EscenarioId) => void }) {
  const minimo = Math.max(0, Math.floor(Math.min(...celdas.map(c => c.valor_recuperado_pct.ic95_inf), 100) / 10) * 10 - 0);
  const x = (v: number) => 100 * (Math.max(minimo, v) - minimo) / (100 - minimo);
  const marcas = Array.from({ length: Math.round((100 - minimo) / 10) + 1 }, (_, i) => minimo + 10 * i);
  return <div className="comparacion">
    <div className="comparacion-eje" aria-hidden="true">{marcas.map(m => <span key={m} style={{ left: `${x(m)}%` }}>{m}</span>)}</div>
    {ESCENARIOS.map(d => {
      const grupo = celdas.filter(c => c.escenario === d);
      const ganador = mejor(grupo);
      return <button type="button" key={d} className="comparacion-fila" aria-pressed={escenario === d} onClick={() => cambiar(escenario === d ? undefined : d)}
        aria-label={`${d}, ${nombresEscenario[d]}: ` + grupo.map(c => `${c.estrategia} ${pct(c.valor_recuperado_pct.media)}`).join(', ')}>
        <span className="comparacion-nombre"><b>{d}</b><small>{nombresEscenario[d]}</small></span>
        <span className="comparacion-pista" aria-hidden="true">
          {marcas.map(m => <i key={m} className="comparacion-guia" style={{ left: `${x(m)}%` }} />)}
          {ESTRATEGIAS.map((e, i) => {
            const celda = grupo.find(c => c.estrategia === e);
            if (!celda) return null;
            const s = celda.valor_recuperado_pct;
            return <span key={e} className={`comparacion-serie ${celda === ganador ? 'ganadora' : ''}`}
              style={{ '--desde': `${x(s.ic95_inf)}%`, '--hasta': `${x(s.ic95_sup)}%`, '--media': `${x(s.media)}%`, '--fila': i, '--color-serie': colorEstrategia(e) } as CSSProperties}
              title={`${d}, ${e}: ${pct(s.media)} (IC 95 %: ${pct(s.ic95_inf)} a ${pct(s.ic95_sup)})`}>
              <span className="comparacion-ic" />
              <svg viewBox="-7 -7 14 14" className="comparacion-punto"><path d={FORMAS[e]} /></svg>
            </span>;
          })}
        </span>
        <span className="comparacion-mejor">{ganador ? <><Marca estrategia={ganador.estrategia} />{pct(ganador.valor_recuperado_pct.media)}</> : '—'}</span>
      </button>;
    })}
    <div className="leyenda leyenda-barras">{ESTRATEGIAS.map(e => <span key={e}><Marca estrategia={e} />{e}: {nombresEstrategia[e]}</span>)}
      <span className="muted">Punto: media de las réplicas. Trazo: IC 95 %. Eje en %, desde {minimo}.</span></div>
  </div>;
}

/** Fracción entregada, rescatada en Pamplona y perdida, por estrategia, en la selección. */
function Destinos({ celdas }: { celdas: CeldaExperimento[] }) {
  const partes = [
    { clave: 'frac_entregado', etiqueta: 'Entregado', color: 'var(--entregado)' },
    { clave: 'frac_rescatado', etiqueta: 'Rescatado', color: 'var(--rescatado)' },
    { clave: 'frac_perdido', etiqueta: 'Perdido', color: 'var(--perdido)' },
  ] as const;
  return <div className="destinos">
    {ESTRATEGIAS.map(e => {
      const grupo = celdas.filter(c => c.estrategia === e);
      if (!grupo.length) return null;
      const valores = partes.map(p => ({ ...p, valor: media(grupo.map(c => c[p.clave])) }));
      return <div key={e} className="destinos-fila">
        <span className="destinos-nombre"><Marca estrategia={e} />{e}</span>
        <span className="destinos-barra" role="img" aria-label={`${e}: ` + valores.map(v => `${v.etiqueta.toLowerCase()} ${fraccion(v.valor)}`).join(', ')}>
          {valores.filter(v => v.valor > 0).map(v => <span key={v.clave} style={{ width: `${100 * v.valor}%`, background: v.color }} />)}
        </span>
        <span className="destinos-perdido">{fraccion(valores[2].valor)}<small> perdido</small></span>
      </div>;
    })}
    <div className="leyenda">{partes.map(p => <span key={p.clave}><i style={{ background: p.color }} />{p.etiqueta}</span>)}</div>
  </div>;
}

function PorProducto({ activo, elegir }: { activo: ProductoId; elegir: (p: ProductoId) => void }) {
  const lectura = useDatos(async () => {
    const resultados = await Promise.allSettled(PRODUCTOS.map(p => obtenerExperimento(p)));
    const errores = resultados.filter(r => r.status === 'rejected');
    if (errores.length === PRODUCTOS.length) throw errores[0].reason;
    return { origen: 'api', datos: resultados.map(r => r.status === 'fulfilled' ? r.value.datos : null) };
  }, 'productos');
  return <Tarjeta titulo="Por producto">
    {lectura.cargando ? <Carga /> : lectura.error ? <ErrorDatos error={lectura.error} reintentar={lectura.reintentar} /> : <div className="lista-progreso">
      {(lectura.datos?.datos ?? []).map((exp, i) => {
        const id = PRODUCTOS[i], valor = exp && medir(exp.celdas, 'valor_recuperado_pct');
        return <button key={id} type="button" className="progreso-fila" aria-pressed={id === activo} onClick={() => elegir(id)}>
          <span><Producto producto={id} /><strong>{valor === null ? '—' : pct(valor)}</strong></span><Barra valor={valor ?? 0} /></button>;
      })}
    </div>}
  </Tarjeta>;
}

function Estadistica({ exp, escenario }: { exp: ResultadoExperimento; escenario?: EscenarioId }) {
  const prueba = exp.pruebas.find(p => p.escenario === (escenario ?? 'D3')) ?? exp.pruebas[0];
  const cientifico = (n: number | null) => n === null ? '—' : n < .001 ? n.toExponential(1).replace('.', ',') : formatear(n, 3);
  // T-56: E3 frente a E2R aísla el aporte del humano; sin E2R (datos anteriores), E3 frente a E2
  const par = prueba?.pares.find(p => p.a === 'E3' && p.b === 'E2R') ?? prueba?.pares.find(p => p.a === 'E3' && p.b === 'E2') ?? prueba?.pares[0];
  return <Tarjeta titulo={prueba ? `Pruebas estadísticas en ${prueba.escenario}` : 'Pruebas estadísticas'}>
    {!prueba ? <Vacio titulo="Sin prueba disponible" detalle="Selecciona otro escenario para consultar las pruebas estadísticas." /> :
      <div className="estadistica"><div><b>Friedman</b><span title={prueba.motivo_sin_p ?? undefined}>χ² = {prueba.friedman_chi2 === null ? '—' : formatear(prueba.friedman_chi2)}, p = {cientifico(prueba.friedman_p)}</span></div>
        <div><span>Kendall W</span><b>{prueba.kendall_w === null ? '—' : formatear(prueba.kendall_w, 2)}</b></div>
        {prueba.pares.map(p => <div key={`${p.a}-${p.b}`}><span>{p.a} frente a {p.b} <small className="muted">(Wilcoxon, Holm)</small></span>
          <b title={p.motivo_sin_p ?? undefined}>p = {cientifico(p.p_ajustado_holm)}, r = {formatear(p.tamano_efecto_r, 2)}</b></div>)}
        {par && <div className="estadistica-ganancia"><Barra valor={par.pct_gana_a} />
          <span>{par.a} gana en {pct(par.pct_gana_a)} de pares</span><span>{par.b}: el resto o empate</span></div>}
      </div>}
  </Tarjeta>;
}

function Confianza({ producto }: { producto: ProductoId }) {
  const { datos, cargando, error, reintentar } = useDatos(() => obtenerConfianza(producto), producto);
  const campana = datos?.datos, viajes = campana?.viajes ?? [];
  const ordenado = viajes.map(v => v.confianza).sort((a,b) => a-b);
  const cuantil = (p: number) => ordenado[Math.floor(p * (ordenado.length-1))] ?? 0;
  return <Tarjeta titulo="Campaña de confianza" accion={<span className="chip chip-replicas">{viajes.length || 40} viajes</span>}>
    {cargando ? <Carga /> : error ? <ErrorDatos error={error} reintentar={reintentar} /> : !campana || !viajes.length
      ? <Vacio titulo="Sin viajes registrados" detalle="Selecciona un producto con una campaña disponible." /> : <>
      <GraficaLineas etiqueta="Confianza del operador por viaje" maxX={viajes.at(-1)!.n} maxY={1} formatoY={fraccion} unidadX=""
        altura={142} ejesX={[1,10,20,30,40].filter(n => n <= viajes.at(-1)!.n)}
        umbrales={[{ y: cuantil(.1), texto: 'P10' }, { y: cuantil(.9), texto: 'P90' }]}
        franja={{ desde: cuantil(.1), hasta: cuantil(.9), color: 'var(--brand-2)' }}
        lineas={[{ etiqueta: 'Confianza Cₙ', color: colorEstrategia('E3'), datos: viajes.map(v => ({ x: v.n, y: v.confianza })),
          puntos: viajes.map(v => v.acierto === null ? null : v.acierto ? 'lleno' : 'hueco'), area: true }]}
        extra={<span>Punto lleno: acierto. Punto hueco: error.</span>} />
      <div className="confianza-pie"><span>Confianza final <b>{fraccion(campana.confianza_final)}</b></span><span>Acierto <b>{fraccion(campana.tasa_acierto_agente)}</b></span></div>
    </>}
  </Tarjeta>;
}
