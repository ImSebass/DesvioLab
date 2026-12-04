import { useState, type CSSProperties } from 'react';
import { etiquetaFuente, obtenerConfianza, obtenerExperimento } from '../api/datos';
import { GraficaLineas } from '../components/Graficas';
import { Dialogo, Enlace, type Navegar } from '../components/Shell';
import { Barra, BotonIcono, Carga, Encabezado, ErrorDatos, Icono, Kpi, Producto, Tarjeta, Vacio, useDatos } from '../components/ui';
import { colorEstrategia, formatear, fraccion, nombresEscenario, nombresEstrategia, nombresProducto, pct } from '../dominio';
import { ESCENARIOS, ESTRATEGIAS, PRODUCTOS, type CeldaExperimento, type EscenarioId, type ProductoId, type ResultadoExperimento } from '../types/contracts';

const media = (lista: number[]) => lista.length ? lista.reduce((a,b) => a+b, 0) / lista.length : 0;
const medir = (celdas: CeldaExperimento[], clave: 'valor_recuperado_pct' | 'desperdicio_pct' | 'indice_resiliencia') =>
  media(celdas.map(c => c[clave].media));
const mejor = (celdas: CeldaExperimento[]) => celdas.reduce<CeldaExperimento | undefined>((a,b) =>
  !a || b.valor_recuperado_pct.media > a.valor_recuperado_pct.media ? b : a, undefined);

export function Experimentos({ productoInicial, navegar }: { productoInicial: ProductoId; navegar: Navegar }) {
  const [producto, setProducto] = useState(productoInicial);
  const [escenario, setEscenario] = useState<EscenarioId>();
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
  const destinos = [
    { etiqueta: 'Entregado', valor: media(seleccion.map(c => c.frac_entregado)), color: 'var(--entregado)' },
    { etiqueta: 'Rescatado', valor: media(seleccion.map(c => c.frac_rescatado)), color: 'var(--rescatado)' },
    { etiqueta: 'Perdido', valor: media(seleccion.map(c => c.frac_perdido)), color: 'var(--perdido)' },
  ];
  return <div className="experimentos">
    <Encabezado titulo="Resultados del experimento" subtitulo="Comparación factorial de E1, E2, E2R y E3 en los escenarios D0–D4">
      <label className="select-simple selector-producto"><Icono nombre={producto} className={producto} tamano={16} /><span className="sr">Producto del experimento</span>
        <select value={producto} onChange={e => { setProducto(e.target.value as ProductoId); setEscenario(undefined); }}>
          {PRODUCTOS.map(p => <option key={p} value={p}>{nombresProducto[p]}</option>)}</select><Icono nombre="chevron" tamano={13} /></label>
      <span className="chip chip-replicas"><Icono nombre="barras" tamano={14} />{exp?.replicas ?? 30} réplicas</span>
      <Enlace ruta={`/sala?contexto=experimentos&producto=${producto}${escenario ? `&escenario=${escenario}` : ''}`} navegar={navegar} className="boton primario"><Icono nombre="ia" tamano={16} /> Preguntar a la IA</Enlace>
    </Encabezado>
    {cargando ? <Carga /> : error ? <ErrorDatos error={error} reintentar={reintentar} /> : !datos || !exp || !celdas.length
      ? <Tarjeta><Vacio titulo="Sin resultados disponibles" detalle="Selecciona otro producto." /></Tarjeta> : <>
        <div className="experimentos-sublinea">
          <span className="chip etiqueta-fuente"><i />{etiquetaFuente[datos.origen]}</span>
          {escenario && <button className="boton" onClick={() => setEscenario(undefined)}>{escenario} · {nombresEscenario[escenario]} <Icono nombre="cerrar" tamano={14} /></button>}
        </div>
        <div className="experimentos-kpis">
          <Kpi etiqueta="Valor recuperado medio" valor={formatear(valores.valor)} unidad="%" icono="valor" tono={estilo}
            definicion="100 × (S_E + α × S_R) / (I₀ × Q₀)" detalle={<span className="positivo">{ganador} · Mayor valor medio</span>} progreso={valores.valor} />
          <Kpi etiqueta="Desperdicio medio" valor={formatear(valores.desperdicio)} unidad="%" icono="caja" tono="var(--perdido)"
            definicion="100 × W / I₀" progreso={valores.desperdicio} />
          <Kpi etiqueta="IR medio" valor={formatear(valores.ir, 2)} icono="escudo" tono="var(--entregado)"
            definicion="Promedio temporal del valor relativo P(t) / P₀" progreso={valores.ir * 100} />
          <Kpi etiqueta="Desvíos innecesarios" valor={formatear(valores.innecesarios)} unidad="%" icono="ruta" tono="var(--brand-2)"
            definicion="Porcentaje de desvíos en los que el lote se habría aceptado en Bucaramanga" progreso={valores.innecesarios} />
        </div>
        <div className="experimentos-principal">
          <Tarjeta titulo="Valor recuperado por escenario" className="tarjeta-barras"
            accion={<BotonIcono icono="expandir" etiqueta="Ampliar comparación por escenario" onClick={() => setDetalle(true)} />}>
            <Barras celdas={celdas} escenario={escenario} cambiar={setEscenario} />
          </Tarjeta>
          <Tarjeta titulo="Destino del inventario" className="tarjeta-dona"><Dona destinos={destinos} ir={valores.ir} /></Tarjeta>
        </div>
        <div className="experimentos-secundario">
          <PorProducto activo={producto} elegir={p => { setProducto(p); setEscenario(undefined); }} />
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
              <tbody>{ESTRATEGIAS.map(e => <tr key={e}><th scope="row">{e} <span>{nombresEstrategia[e]}</span></th>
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
          <Barras celdas={celdas} escenario={escenario} cambiar={setEscenario} />
        </Dialogo>}
      </>}
  </div>;
}

function Barras({ celdas, escenario, cambiar }: { celdas: CeldaExperimento[]; escenario?: EscenarioId; cambiar: (d?: EscenarioId) => void }) {
  return <div className="barras">
    <div className="barras-grafica">
      <div className="barras-rejilla" aria-hidden="true">{[100,75,50,25,0].map(v => <div key={v} style={{ bottom: `${v}%` }}><span>{v} %</span></div>)}</div>
      <div className="barras-grupos">
        {ESCENARIOS.map(d => {
          const grupo = celdas.filter(c => c.escenario === d);
          const ganador = mejor(grupo);
          return <div className={`barras-grupo ${escenario === d ? 'barras-activo' : ''}`} key={d}>
            <div className="barras-columnas">{ESTRATEGIAS.map(e => {
              const celda = grupo.find(c => c.estrategia === e);
              if (!celda) return <span key={e} />;
              const s = celda.valor_recuperado_pct;
              const etiqueta = `${d} · ${e}: ${pct(s.media)} (IC 95 %: ${pct(s.ic95_inf)}–${pct(s.ic95_sup)})`;
              return <button type="button" key={e} className={`barra-pildora ${celda === ganador ? 'barra-ganadora' : ''}`}
                style={{ '--altura': `${s.media}%`, '--color-serie': colorEstrategia(e) } as CSSProperties}
                title={etiqueta} aria-label={etiqueta} onClick={() => cambiar(d === escenario ? undefined : d)}>
                <span className="barra-bigote" style={{ '--desde': `${s.ic95_inf}%`, '--hasta': `${s.ic95_sup}%` } as CSSProperties} />
                <span className="barra-tooltip">{pct(s.media)}</span>
              </button>;
            })}</div>
            <button className="chip barras-escenario" aria-pressed={escenario === d} title={nombresEscenario[d]} onClick={() => cambiar(d === escenario ? undefined : d)}>{d}</button>
          </div>;
        })}
      </div>
    </div>
    <div className="leyenda leyenda-barras">{ESTRATEGIAS.map(e => <span key={e}><i style={{ background: colorEstrategia(e) }} />{e} · {nombresEstrategia[e]}</span>)}</div>
  </div>;
}

function Dona({ destinos, ir }: { destinos: { etiqueta: string; valor: number; color: string }[]; ir: number }) {
  const r = 77, c = 2 * Math.PI * r;
  let inicio = 0;
  return <div className="dona">
    <div className="dona-lienzo">
      <svg viewBox="0 0 200 200" aria-label={destinos.map(d => `${d.etiqueta} ${fraccion(d.valor)}`).join(', ')} role="img">
        <circle cx="100" cy="100" r={r} fill="none" stroke="var(--divider)" strokeWidth="26" />
        {destinos.filter(d => d.valor > 0).map(d => {
          const largo = c * d.valor;
          const offset = inicio;
          inicio += largo;
          return <circle key={d.etiqueta} cx="100" cy="100" r={r} transform="rotate(-90 100 100)" fill="none"
            stroke={d.color} strokeWidth="26" strokeLinecap={d.valor > .98 ? 'butt' : 'round'}
            strokeDasharray={`${Math.max(1, largo - (d.valor > .98 ? 0 : 30))} ${c}`} strokeDashoffset={-offset - (d.valor > .98 ? 0 : 15)} />;
        })}
      </svg>
      <div><strong>{formatear(ir, 2)}</strong><span>Índice de resiliencia</span></div>
    </div>
    <div className="leyenda dona-leyenda">{destinos.map(d => <span key={d.etiqueta}><i style={{ background: d.color }} />{d.etiqueta}<b>{fraccion(d.valor)}</b></span>)}</div>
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
  const prueba = (escenario ? exp.pruebas.find(p => p.escenario === escenario) : exp.pruebas[0]);
  const cientifico = (n: number | null) => n === null ? '—' : n < .001 ? n.toExponential(1).replace('.', ',') : formatear(n, 3);
  // T-56: E3 frente a E2R aísla el aporte del humano; sin E2R (datos anteriores), E3 frente a E2
  const par = prueba?.pares.find(p => p.a === 'E3' && p.b === 'E2R') ?? prueba?.pares.find(p => p.a === 'E3' && p.b === 'E2') ?? prueba?.pares[0];
  return <Tarjeta titulo="Estadística" accion={prueba && <span className="chip mono">{prueba.escenario}</span>}>
    {!prueba ? <Vacio titulo="Sin prueba disponible" detalle="Selecciona otro escenario para consultar las pruebas estadísticas." /> :
      <div className="estadistica"><div><b>Friedman</b><span className="mono" title={prueba.motivo_sin_p ?? undefined}>χ² {prueba.friedman_chi2 === null ? '—' : formatear(prueba.friedman_chi2)} · p {cientifico(prueba.friedman_p)}</span></div>
        <div><span>Kendall W</span><b>{prueba.kendall_w === null ? '—' : formatear(prueba.kendall_w, 2)}</b></div>
        {prueba.pares.map(p => <div key={`${p.a}-${p.b}`}><span>Wilcoxon-Holm · {p.a} vs. {p.b}</span>
          <b className="mono" title={p.motivo_sin_p ?? undefined}>p {cientifico(p.p_ajustado_holm)} · r {formatear(p.tamano_efecto_r, 2)}</b></div>)}
        {par && <div className="estadistica-ganancia"><Barra valor={par.pct_gana_a} />
          <span>{par.a} gana en {pct(par.pct_gana_a)} de pares</span><span>{par.b} · resto o empate</span></div>}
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
        extra={<span>● Acierto · ○ Error</span>} />
      <div className="confianza-pie"><span>Confianza final <b>{fraccion(campana.confianza_final)}</b></span><span>Acierto <b>{fraccion(campana.tasa_acierto_agente)}</b></span></div>
    </>}
  </Tarjeta>;
}
