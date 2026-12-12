import { useEffect, useState, type CSSProperties, type KeyboardEvent } from 'react';
import { obtenerTelemetria, type Filtros, type Fuente } from '../api/datos';
import { GraficaLineas, TextoHora } from '../components/Graficas';
import { MapaCorredor } from '../components/MapaCorredor';
import { Enlace, type Navegar } from '../components/Shell';
import { TablaCorridas } from '../components/TablaCorridas';
import { BotonIcono, Carga, Encabezado, ErrorDatos, Estado, Icono, Kpi, Tarjeta, Vacio, useDatos } from '../components/ui';
import { decimalesEs, destinoAccion, reiniciaReproduccion, estadoEn, finRecorrido, formatear, fraccion, horas, nombresEscenario, nombresEvento, nombresEstrategia, nombresProducto, pctEntero, textoVida, vidaRemanente, L_P_KM, Q_MIN_D, Q_MIN_E } from '../dominio';
import { ESCENARIOS, ESTRATEGIAS, PRODUCTOS, type MensajeTelemetria, type PuntoSerie, type ResultadoCorrida } from '../types/contracts';

const pestañas = ['General', 'Telemetría', 'Agente IA', 'Decisiones'] as const;
type Pestaña = typeof pestañas[number];

function Filtro<K extends keyof Filtros>({ campo, etiqueta, opciones, valor, cambiar, rotulo }: {
  campo: K; etiqueta: string; opciones: readonly NonNullable<Filtros[K]>[]; valor: Filtros[K];
  cambiar: (campo: K, valor: Filtros[K]) => void; rotulo: (v: NonNullable<Filtros[K]>) => string;
}) {
  return <label className="filtro-seguimiento">
    <span>{valor ? rotulo(valor as NonNullable<Filtros[K]>) : etiqueta}</span><b>{valor ? 1 : opciones.length}</b><Icono nombre="chevron" tamano={14} />
    <select aria-label={etiqueta} value={valor ?? ''} onChange={e => cambiar(campo, (e.target.value || undefined) as Filtros[K])}>
      <option value="">Todos</option>{opciones.map(v => <option key={v} value={v}>{rotulo(v)}</option>)}
    </select>
  </label>;
}

export function Seguimiento({ corrida, punto, origen, cambiarTiempo, navegar, abrirConfig, revision }: {
  corrida: ResultadoCorrida; punto: PuntoSerie; origen: Fuente<ResultadoCorrida>['origen']; cambiarTiempo: (t: number) => void;
  navegar: Navegar; abrirConfig: () => void; revision: number;
}) {
  const [vista, setVista] = useState<'mapa' | 'lista'>('mapa');
  const [filtros, setFiltros] = useState<Filtros>({});
  const [busqueda, setBusqueda] = useState('');
  const [activo, setActivo] = useState(false);
  const [velocidad, setVelocidad] = useState(4);
  const horizonte = corrida.config.tf_h;
  const fin = finRecorrido(corrida);
  useEffect(() => {
    if (!activo) return;
    let previo = performance.now(), tiempo = punto.t_h;
    // Termina al llegar al destino; si se arrastró el cursor más allá, sigue hasta el horizonte (CL-AUD-04).
    const limite = tiempo < fin ? fin : horizonte;
    const reloj = window.setInterval(() => {
      const ahora = performance.now();
      tiempo = Math.min(limite, tiempo + (ahora - previo) / 1000 * velocidad);
      previo = ahora;
      cambiarTiempo(tiempo);
      if (tiempo >= limite) setActivo(false);
    }, 95);
    return () => window.clearInterval(reloj);
  // La reproducción tiene un cursor de alta resolución mientras el temporizador está activo.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activo, velocidad, horizonte, fin, corrida.run_id]);
  const saltar = (t: number) => { setActivo(false); cambiarTiempo(t); };
  const retroceso = punto.delta && punto.x_km > L_P_KM ? punto.y_km : 0;
  const perdida = Math.max(0, (corrida.q0 - punto.q) * 100);
  const vidaE = vidaRemanente(punto.q, punto.k_h, Q_MIN_E), vidaD = vidaRemanente(punto.q, punto.k_h, Q_MIN_D);
  const [vidaValor, vidaUnidad] = !Number.isFinite(vidaE) ? ['∞', ''] : vidaE >= 48 ? [formatear(vidaE / 24), 'd'] : [formatear(vidaE), 'h'];
  function filtro<K extends keyof Filtros>(campo: K, valor: Filtros[K]) {
    setFiltros(prev => ({ ...prev, [campo]: valor })); setVista('lista');
  }
  return <div className="seguimiento">
    <div className="seguimiento-banda">
      <div className="seguimiento-filtros">
        <label className="buscador"><Icono nombre="buscar" tamano={17} /><input type="search" placeholder="Buscar por ID, producto o escenario…" value={busqueda}
          aria-label="Buscar por ID, producto o escenario" onChange={e => { setBusqueda(e.target.value); setVista('lista'); }} /></label>
        <div className="lista-filtros">
          <Filtro campo="producto" etiqueta="Producto" opciones={PRODUCTOS} valor={filtros.producto} cambiar={filtro} rotulo={p => nombresProducto[p]} />
          <Filtro campo="escenario" etiqueta="Escenario" opciones={ESCENARIOS} valor={filtros.escenario} cambiar={filtro} rotulo={d => `${d} · ${nombresEscenario[d]}`} />
          <Filtro campo="estrategia" etiqueta="Estrategia" opciones={ESTRATEGIAS} valor={filtros.estrategia} cambiar={filtro} rotulo={e => `${e} · ${nombresEstrategia[e]}`} />
        </div>
      </div>
      <Encabezado titulo="Seguimiento del lote" subtitulo="Ruta, cadena de frío e hitos de decisión">
        <div className="segmentado vista-mapa" role="group" aria-label="Modo de seguimiento">
          <button aria-pressed={vista === 'mapa'} onClick={() => setVista('mapa')}><Icono nombre="mapa" tamano={15} />Vista mapa</button>
          <button aria-pressed={vista === 'lista'} onClick={() => { setActivo(false); setVista('lista'); }}><Icono nombre="lista" tamano={15} />Vista lista</button>
        </div>
        <button className="boton primario" onClick={abrirConfig}><Icono nombre="mas" tamano={16} /> Nueva corrida</button>
      </Encabezado>
    </div>
    {vista === 'lista' ? <TablaCorridas navegar={ruta => { setVista('mapa'); navegar(ruta); }} actual={corrida.run_id} revision={revision}
      filtros={filtros} busqueda={busqueda} soloTodas /> : <div className="seguimiento-grid">
      <TarjetaLote corrida={corrida} punto={punto} origen={origen} saltar={saltar} navegar={navegar} revision={revision} />
      <div className="seguimiento-der">
        <div className="seguimiento-kpis">
          <Kpi etiqueta="Distancia" valor={formatear(punto.x_km + punto.y_km)} unidad="km" icono="ruta" tono="var(--route-normal)"
            detalle={retroceso ? <span className="negativo">↑ {formatear(retroceso)} km de regreso</span> : 'Desde Cúcuta'} />
          <Kpi etiqueta="Calidad actual" valor={formatear(punto.q * 100)} unidad="%" icono="gota" tono="var(--route-divert)"
            detalle={perdida > 0 ? <span className="negativo">↓ {formatear(perdida)} pp desde el despacho</span> : 'Calidad inicial'} />
          <Kpi etiqueta="Valor esperado" valor={formatear(punto.valor_rel * 100)} unidad="%" icono="valor" tono="var(--brand-2)"
            detalle={punto.valor_rel < .999 ? `↓ ${formatear((1-punto.valor_rel) * 100)} pp desde el despacho` : 'Sin cambios'} />
          <Kpi etiqueta="Vida útil remanente" valor={vidaValor} unidad={vidaUnidad} icono="reloj" tono="var(--d4)"
            definicion="Horas hasta el mínimo de Bucaramanga con la temperatura del instante: ln(Q / Q_min,E) / k(T)."
            detalle={vidaE > 0 ? `Hasta ${pctEntero(Q_MIN_E)}; ${textoVida(vidaD)} hasta ${pctEntero(Q_MIN_D)}`
              : vidaD > 0 ? <span className="negativo">Bajo {pctEntero(Q_MIN_E)}: solo Pamplona ({textoVida(vidaD)})</span>
              : <span className="negativo">Bajo {pctEntero(Q_MIN_D)}: sin mercado</span>} />
        </div>
        <Tarjeta className="tarjeta-mapa mapa-seguimiento" titulo="Ruta del lote" accion={<Estado estado={estadoEn(corrida, punto)} />}>
          <MapaCorredor corrida={corrida} punto={punto} seguimiento />
          <div className="reproductor">
            <BotonIcono className="reproductor-play" icono={activo ? 'pausa' : 'play'} etiqueta={activo ? 'Pausar reproducción' : 'Reproducir corrida'}
              onClick={() => { if (!activo && reiniciaReproduccion(punto.t_h, fin, horizonte)) cambiarTiempo(0); setActivo(!activo); }} />
            <div className="reproductor-tiempo"><label htmlFor="tiempo-ruta"><span>Tiempo simulado</span><TextoHora t={punto.t_h} /></label>
              <input id="tiempo-ruta" type="range" min={0} max={horizonte} step={Math.min(.05, horizonte / 100)} value={punto.t_h}
                onChange={e => saltar(e.target.valueAsNumber)} aria-valuetext={horas(punto.t_h)} />
              <div><span>0 h</span><span>{horas(horizonte)}</span></div>
            </div>
            <label className="select-simple"><span className="sr">Velocidad de reproducción</span><select value={velocidad} onChange={e => setVelocidad(Number(e.target.value))}>
              {[1,4,16].map(v => <option key={v} value={v}>{v}×</option>)}</select><Icono nombre="chevron" tamano={13} /></label>
          </div>
        </Tarjeta>
      </div>
    </div>}
  </div>;
}

function TarjetaLote({ corrida, punto, origen, saltar, navegar, revision }: {
  corrida: ResultadoCorrida; punto: PuntoSerie; origen: Fuente<ResultadoCorrida>['origen'];
  saltar: (t: number) => void; navegar: Navegar; revision: number;
}) {
  const [tab, setTab] = useState<Pestaña>('General');
  const llegada = corrida.eventos.find(e => e.tipo === (punto.delta ? 'llegada_pamplona' : 'llegada_bucaramanga'));
  const alerta = corrida.eventos.find(e => ['inicio_disrupcion','inicio_falla_frio'].includes(e.tipo));
  function teclado(e: KeyboardEvent<HTMLButtonElement>) {
    const indice = pestañas.indexOf(tab);
    const siguiente = e.key === 'ArrowRight' ? (indice+1)%pestañas.length
      : e.key === 'ArrowLeft' ? (indice+pestañas.length-1)%pestañas.length
        : e.key === 'Home' ? 0 : e.key === 'End' ? pestañas.length-1 : -1;
    if (siguiente >= 0) {
      e.preventDefault(); setTab(pestañas[siguiente]); document.getElementById(`tab-${siguiente}`)?.focus();
    }
  }
  return <Tarjeta className="tarjeta-lote">
    <div className="lote-titulo">
      <span className="cuadro-icono"><Icono nombre="camion" /></span>
      <div><small>ID de lote</small><h2 className="mono">{corrida.run_id}</h2></div>
      <Estado estado={estadoEn(corrida, punto)} />
    </div>
    <div className="lote-ruta">
      <div><i /><strong>Cúcuta</strong><span>Despacho · 0 h</span></div>
      <div><i /><strong>{punto.delta ? 'Pamplona' : 'Bucaramanga'}</strong><span>{llegada ? `${punto.t_h >= llegada.t_h ? 'Llegada' : 'ETA'} · ${horas(llegada.t_h)}` : 'ETA pendiente'}</span></div>
    </div>
    <div className="segmentado lote-pestanas" role="tablist" aria-label="Detalles del lote">
      {pestañas.map((t, i) => <button key={t} id={`tab-${i}`} role="tab" type="button" aria-selected={tab === t}
        aria-controls="contenido-lote" tabIndex={tab === t ? 0 : -1} onKeyDown={teclado} onClick={() => setTab(t)}>{t}</button>)}
    </div>
    <div id="contenido-lote" role="tabpanel" aria-labelledby={`tab-${pestañas.indexOf(tab)}`} className="lote-contenido">
      {tab === 'General' && <>
        <div className="lote-general-titulo"><h3>Temperatura y calidad</h3>
          {alerta && <button type="button" className="chip incidente-chip" onClick={() => saltar(alerta.t_h)}><Icono nombre="alerta" tamano={13} />{decimalesEs(alerta.detalle)}</button>}</div>
        <GraficaLineas etiqueta="Temperatura y calidad por hora" altura={110} cursor={punto.t_h} alMover={saltar}
          maxX={corrida.config.tf_h} ejesX={[0, .5, 1].map(v => v * corrida.config.tf_h)} formatoY={v => `${formatear(v,0)} %`}
          ejeDerecho={[0, 10, 20].map(v => ({ y: v * 5, texto: `${v} °C` }))}
          lineas={[
            { etiqueta: 'Calidad (%)', color: 'var(--route-normal)', datos: corrida.serie.map(p => ({ x: p.t_h, y: p.q * 100 })) },
            { etiqueta: 'Temperatura (°C)', color: 'var(--text)', datos: corrida.serie.map(p => ({ x: p.t_h, y: p.temp_c * 5 })),
              formato: v => `${formatear(v / 5)} °C`,
              puntos: corrida.serie.map((_, i) => i % Math.max(1, Math.round(corrida.serie.length / 9)) === 0 ? 'rombo' : null) },
          ]} />
        <Capacidad corrida={corrida} t={punto.t_h} saltar={saltar} />
      </>}
      {tab === 'Telemetría' && <Telemetria corrida={corrida} punto={punto} origen={origen} revision={revision} />}
      {tab === 'Agente IA' && (corrida.recomendaciones.length ? corrida.recomendaciones.map((r, i) =>
        <div className="actividad-lote" key={i}><Icono nombre="ia" /><div><h3>{destinoAccion(r.accion)}</h3><p>{decimalesEs(r.justificacion)}</p>
          <Enlace className="boton texto" ruta={`/sala?lote=${encodeURIComponent(corrida.run_id)}`} navegar={navegar}>Abrir Sala IA</Enlace></div></div>)
        : <Vacio titulo="Sin recomendaciones" detalle="La recomendación se activa ante una alerta en las estrategias E2R y E3." />)}
      {tab === 'Decisiones' && (corrida.decisiones.length ? corrida.decisiones.map((d, i) =>
        <div className="actividad-lote" key={i}><Icono nombre="verificar" /><div><h3>{destinoAccion(d.accion_tomada)}</h3>
          <p>{d.actor} · {horas(d.t_decision_h)} · Retardo {horas(d.retardo_h)}{d.escalado ? ' · Escalado' : ''}</p></div></div>)
        : <Vacio titulo="Sin decisiones registradas" detalle="Las decisiones de desvío aparecerán aquí." />)}
    </div>
    <footer className="lote-pie"><span className="cuadro-icono"><Icono nombre="camion" /></span>
      <div><strong>Camión refrigerado</strong><small>{formatear(corrida.serie[0].inventario_kg, 0)} kg · {nombresProducto[corrida.config.producto]}</small></div>
      <b>{formatear(punto.x_km + punto.y_km)} km</b>
    </footer>
  </Tarjeta>;
}

function Capacidad({ corrida, t, saltar }: { corrida: ResultadoCorrida; t: number; saltar: (t: number) => void }) {
  const { serie, config: { tf_h } } = corrida;
  const segmentos = serie.filter((p, i) => i === 0 || p.c !== serie[i-1].c || p.delta !== serie[i-1].delta);
  const hitos = corrida.eventos.filter(e => ['alerta', 'decision', 'inicio_falla_frio'].includes(e.tipo));
  const posicion = (h: number) => `${h / tf_h * 100}%`;
  return <div className="capacidad">
    <h3>Capacidad de la vía <span className="mono">c(t)</span></h3>
    <div className="capacidad-hitos">
      {hitos.map((e, i) => <button key={i} type="button" className={e.tipo === 'decision' ? 'hito decision' : 'hito'}
        title={`${nombresEvento[e.tipo]} · ${horas(e.t_h)}`} aria-label={`${nombresEvento[e.tipo]} · ${horas(e.t_h)}`}
        style={{ left: posicion(e.t_h) }} onClick={() => saltar(e.t_h)}><i /></button>)}
    </div>
    <div className="capacidad-barra" role="group" aria-label="Línea de tiempo de capacidad">
      {segmentos.map((p, i) => <button type="button" key={p.t_h} title={`${horas(p.t_h)} · Capacidad ${fraccion(p.c)}`}
        style={{ '--tono': p.delta ? 'var(--route-divert)' : p.c < 1 ? 'var(--route-disrupted)' : 'var(--route-normal)',
          opacity: p.c < 1 && !p.delta ? 1 - .6*p.c : 1,
          width: posicion((segmentos[i+1]?.t_h ?? tf_h) - p.t_h) } as CSSProperties}
        onClick={() => saltar(p.t_h)} aria-label={`${horas(p.t_h)} · Capacidad ${fraccion(p.c)}`} />)}
      <span className="capacidad-cursor" style={{ left: posicion(t) }} />
    </div>
    <div className="capacidad-eje">{Array.from({ length: 7 }, (_, i) => <span key={i}>{horas(tf_h * i / 6)}</span>)}</div>
  </div>;
}

function Telemetria({ corrida, punto, origen, revision }: {
  corrida: ResultadoCorrida; punto: PuntoSerie; origen: Fuente<ResultadoCorrida>['origen']; revision: number;
}) {
  const { datos, cargando, error, reintentar } = useDatos(() => obtenerTelemetria(corrida.run_id, origen), `${corrida.run_id}-${origen}-${revision}`);
  const muestras = datos?.datos;
  if (cargando) return <Carga />;
  if (error) return <ErrorDatos error={error} reintentar={reintentar} />;
  if (!muestras?.length) return <Vacio titulo="Sin telemetría" detalle="Selecciona una corrida con mensajes disponibles." />;
  const cerca = Math.max(0, muestras.findLastIndex((m: MensajeTelemetria) => m.t_h <= punto.t_h));
  return <div className="telemetria-lista">
    <div className="telemetria-topico mono">{muestras[0].topico}</div>
    <table><thead><tr>{['t (h)', 'X (km)', 'T (°C)', 'Q (%)', 'Q est. (%)'].map(k => <th scope="col" key={k}>{k}</th>)}</tr></thead>
      <tbody>{muestras.slice(Math.max(0, cerca-3), Math.max(7, cerca+4)).map((m, i) =>
        <tr key={`${m.t_h}-${i}`} className={m === muestras[cerca] ? 'telemetria-activa' : ''}>
          <td>{formatear(m.t_h, 2)}</td><td>{formatear(m.x_km)}</td><td>{formatear(m.temp_c)}</td>
          <td>{formatear(m.q * 100)}</td><td>{formatear(m.q_est * 100)}</td>
        </tr>)}</tbody>
    </table>
  </div>;
}
