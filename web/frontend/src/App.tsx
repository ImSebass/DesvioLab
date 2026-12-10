import { Component, lazy, Suspense, useEffect, useState, type ErrorInfo, type ReactNode } from 'react';
import { ID_INICIAL, obtenerCorrida, obtenerCorridas, simular, type Fuente } from './api/datos';
import { ConfigDialogo, Dialogo, Enlace, Sidebar, TopNav, type Tema } from './components/Shell';
import { buscarCorrida } from './components/TablaCorridas';
import { Carga, ErrorDatos, Estado, Icono, Vacio, useDatos } from './components/ui';
import { baseConfig, horas, nombresEvento, puntoEn } from './dominio';
import { PRODUCTOS, type ConfigCorrida, type DecisionOperador, type ProductoId, type ResultadoCorrida } from './types/contracts';
import { Experimentos } from './views/Experimentos';
import { Panel } from './views/Panel';
import { Sala } from './views/Sala';
import { Seguimiento } from './views/Seguimiento';
import { conBase, sinBase } from './rutas';

const Modelo = lazy(() => import('./views/Modelo'));

// T-17: un error de render en una vista no deja la aplicación en blanco; se reinicia al cambiar de vista.
export class LimiteError extends Component<{ children: ReactNode }, { error?: Error }> {
  state: { error?: Error } = {};
  static getDerivedStateFromError(error: Error) { return { error }; }
  componentDidCatch(error: Error, info: ErrorInfo) { console.error('Error en la vista', error, info.componentStack); }
  render() {
    return this.state.error
      ? <ErrorDatos error={`La vista falló: ${this.state.error.message}`} reintentar={() => this.setState({ error: undefined })} />
      : this.props.children;
  }
}
// T-60: la ruta lógica no incluye la subruta del sitio publicado (rutas.ts)
const rutaActual = () => sinBase(window.location.pathname) + window.location.search;
const mediaTema = window.matchMedia('(prefers-color-scheme: dark)');
function leerTema(): Tema | null {
  try {
    const guardado = localStorage.getItem('desviolab-tema');
    return guardado === 'dark' || guardado === 'light' ? guardado : null;
  } catch { return null; }
}
function cursorInicial(r: ResultadoCorrida) {
  return r.eventos.find(e => e.tipo === 'alerta')?.t_h ??
    r.eventos.find(e => e.tipo === 'inicio_disrupcion' || e.tipo === 'inicio_falla_frio')?.t_h ?? 0;
}
const rutaLote = (id: string) => `/seguimiento/${encodeURIComponent(id)}`;
// Decisiones humanas registradas en la Sala, una por ciclo de decisión y en orden (CLAUDE.md §6, T-12)
type CorridaCargada = Fuente<ResultadoCorrida> & { decisionesInteractivas?: DecisionOperador[] };
const avisoCorrida = ({ datos, origen }: Fuente<ResultadoCorrida>) => origen === 'api'
  ? `Corrida ${datos.run_id} disponible.` : `Corrida exportada ${datos.run_id} cargada.`;

export default function App() {
  const [ruta, setRuta] = useState(rutaActual);
  const [config, setConfig] = useState<ConfigCorrida>(baseConfig);
  const [idActual, setIdActual] = useState(ID_INICIAL);
  const [tiempo, setTiempo] = useState<{ id: string; t: number }>();
  const [revision, setRevision] = useState(0);
  const [guardadas, setGuardadas] = useState<Record<string, CorridaCargada>>({});
  const [ultima, setUltima] = useState<CorridaCargada>();
  const [ocupado, setOcupado] = useState(false);
  const [aviso, setAviso] = useState<{ texto: string; error?: boolean }>();
  const [dialogo, setDialogo] = useState<'config' | 'buscar' | 'alertas'>();
  const [temaElegido, setTemaElegido] = useState(leerTema);
  const [temaSistema, setTemaSistema] = useState<Tema>(mediaTema.matches ? 'dark' : 'light');
  const tema = temaElegido ?? temaSistema;
  const url = new URL(ruta, window.location.origin);
  const partida = url.pathname.split('/').filter(Boolean);
  const vista = partida[0] ?? 'panel';
  const idRuta = vista === 'seguimiento' ? partida[1] : vista === 'sala' ? url.searchParams.get('lote') : null;
  let id = idRuta || idActual;
  try { if (vista === 'seguimiento' && idRuta) id = decodeURIComponent(idRuta); } catch { /* La API informa el identificador inválido. */ }
  const requiereCorrida = ['panel', 'seguimiento', 'sala'].includes(vista);
  const consulta = useDatos(() => guardadas[id] ? Promise.resolve(guardadas[id]) : requiereCorrida
    ? obtenerCorrida(id) : Promise.resolve({ datos: null, origen: 'exportado' }),
  requiereCorrida ? `corrida-${id}` : 'vista-sin-corrida');
  const fuente = guardadas[id] ?? (consulta.datos?.datos ? consulta.datos as Fuente<ResultadoCorrida> : undefined);
  const contexto = url.searchParams.get('escenario') ?? url.searchParams.get('contexto') ?? '';
  const contextoProducto = url.searchParams.get('producto');
  const productoSala = PRODUCTOS.includes(contextoProducto as ProductoId) ? contextoProducto as ProductoId : config.producto;
  const visible = fuente ?? (vista === 'sala' && !consulta.error ? ultima : undefined);
  const corrida = visible?.datos;
  const t = corrida && tiempo?.id === corrida.run_id ? tiempo.t : corrida && cursorInicial(corrida);
  const punto = corrida?.serie.length && t !== undefined ? puntoEn(corrida.serie, t) : undefined;
  const humanasSala = visible?.decisionesInteractivas?.length ?? 0;
  const cicloPendienteSala = vista === 'sala' && visible?.origen === 'api' && corrida?.config.estrategia === 'E3'
    ? corrida.decisiones[humanasSala] : undefined;
  const tiposAlerta = ['alerta', 'inicio_disrupcion', 'inicio_falla_frio', 'escalamiento'];
  const eventosAlertas = (corrida?.eventos ?? []).filter(e => {
    if (!tiposAlerta.includes(e.tipo)) return false;
    if (!cicloPendienteSala) return true;
    if (e.t_h > cicloPendienteSala.t_alerta_h + 1e-9) return false;
    if (e.tipo === 'escalamiento' && e.t_h >= cicloPendienteSala.t_alerta_h - 1e-9) return false;
    return true;
  });

  useEffect(() => {
    const cambio = () => setRuta(rutaActual());
    window.addEventListener('popstate', cambio);
    return () => window.removeEventListener('popstate', cambio);
  }, []);
  useEffect(() => {
    const cambio = (e: MediaQueryListEvent) => setTemaSistema(e.matches ? 'dark' : 'light');
    mediaTema.addEventListener('change', cambio);
    return () => mediaTema.removeEventListener('change', cambio);
  }, []);
  useEffect(() => { document.documentElement.dataset.theme = tema; }, [tema]);
  useEffect(() => {
    if (fuente) setUltima(fuente);
    if (fuente && idRuta) setIdActual(fuente.datos.run_id);
  // El identificador de ruta solo se aplica cuando la consulta carga la corrida correspondiente.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fuente]);

  function navegar(siguiente: string) {
    setDialogo(undefined);
    if (siguiente === rutaActual()) return;
    const cambiaVista = siguiente.split('?')[0] !== sinBase(window.location.pathname);
    history.pushState(null, '', conBase(siguiente));
    if (cambiaVista) window.scrollTo(0, 0);
    setRuta(siguiente);
  }
  function alternar() {
    const nuevo = tema === 'dark' ? 'light' : 'dark';
    setTemaElegido(nuevo);
    try { localStorage.setItem('desviolab-tema', nuevo); } catch { /* Preferencia en memoria. */ }
  }
  function guardar(resultado: CorridaCargada) {
    const r = resultado.datos;
    setGuardadas(prev => ({ ...prev, [r.run_id]: resultado }));
    setIdActual(r.run_id); setRevision(n => n + 1); setTiempo({ id: r.run_id, t: cursorInicial(r) });
  }
  async function simularDesdeSala(c: ConfigCorrida) {
    const resultado = await simular(c);
    guardar(resultado);
    if (idRuta || resultado.datos.run_id !== corrida?.run_id) navegar(`/sala?lote=${encodeURIComponent(resultado.datos.run_id)}`);
    return resultado;
  }
  async function simularDesdeConfig() {
    if (ocupado) return;
    if (!Number.isSafeInteger(config.semilla) || !Number.isSafeInteger(config.replica) || config.replica < 0) {
      setAviso({ texto: 'Ingresa una semilla entera y una réplica entera mayor o igual a cero.', error: true });
      return;
    }
    setOcupado(true); setAviso(undefined);
    try {
      const resultado = await simular(config);
      guardar(resultado); setDialogo(undefined);
      if (vista === 'seguimiento') navegar(rutaLote(resultado.datos.run_id));
      else navegar('/');
      setAviso({ texto: avisoCorrida(resultado) });
    } catch (e) {
      setAviso({ texto: e instanceof Error ? e.message : 'No se pudo iniciar la corrida.', error: true });
    } finally { setOcupado(false); }
  }
  const abrirConfig = () => { setAviso(undefined); setDialogo('config'); };
  const cambiarTiempo = (t: number) => { if (corrida) setTiempo({ id: corrida.run_id, t }); };
  return <div className={`app app--${vista}`}>
    <a className="salto" href="#contenido">Saltar al contenido</a>
    <TopNav vista={vista} tema={tema} alternar={alternar} alerta={cicloPendienteSala && corrida
      ? puntoEn(corrida.serie, cicloPendienteSala.t_alerta_h).alerta : !!punto?.alerta} navegar={navegar}
      abrirConfig={abrirConfig} abrirAlertas={() => setDialogo('alertas')} buscar={() => setDialogo('buscar')} />
    <div className="shell">
      <Sidebar config={config} actualizar={setConfig} simular={() => void simularDesdeConfig()} ocupado={ocupado}
        abrir={abrirConfig} navegar={navegar} />
      <main id="contenido" className="contenido" tabIndex={-1}>
        {aviso && dialogo !== 'config' && <Aviso texto={aviso.texto} error={aviso.error} cerrar={() => setAviso(undefined)} />}
        <LimiteError key={vista}>
        {vista === 'experimentos' ? <Experimentos productoInicial={config.producto} navegar={navegar} />
          : vista === 'modelo' ? <Suspense fallback={<Carga />}><Modelo /></Suspense>
            : !requiereCorrida ? <Vacio titulo="Vista desconocida" accion={<Enlace ruta="/" navegar={navegar} className="boton">Volver al Panel</Enlace>} />
              : consulta.error && !fuente ? <ErrorDatos error={consulta.error} reintentar={consulta.reintentar} />
                : !corrida || !visible ? <Carga texto="Cargando corrida…" />
                  : !punto ? <Vacio titulo="Corrida sin serie temporal" detalle="Selecciona una corrida con datos disponibles."
                    accion={<button className="boton" onClick={abrirConfig}>Configurar corrida</button>} />
                    : vista === 'panel' ? <Panel corrida={corrida} punto={punto} navegar={navegar} cambiarTiempo={cambiarTiempo}
                      abrirConfig={abrirConfig} revision={revision} origen={visible.origen} />
                      : vista === 'seguimiento' ? <Seguimiento key={corrida.run_id} corrida={corrida} punto={punto} origen={visible.origen} navegar={navegar} cambiarTiempo={cambiarTiempo}
                        abrirConfig={abrirConfig} revision={revision} />
                        : <Sala corrida={corrida} loteSolicitado={id} origen={visible.origen} decisionesInteractivas={visible.decisionesInteractivas ?? []}
                          contexto={contexto} productoContexto={productoSala} navegar={navegar} simular={simularDesdeSala}
                          cambiarCorrida={(r, decision) => guardar({ datos: r, origen: 'api',
                            decisionesInteractivas: [...(visible.decisionesInteractivas ?? []), decision] })}
                          revision={revision} />}
        </LimiteError>
      </main>
    </div>
    {dialogo === 'config' && <ConfigDialogo config={config} actualizar={setConfig} cerrar={() => setDialogo(undefined)}
      simular={() => void simularDesdeConfig()} ocupado={ocupado} aviso={aviso?.error ? aviso.texto : undefined} />}
    {dialogo === 'buscar' && <Buscar cerrar={() => setDialogo(undefined)} navegar={navegar} revision={revision} />}
    {dialogo === 'alertas' && <Dialogo titulo="Notificaciones del lote" cerrar={() => setDialogo(undefined)}>
      {corrida && eventosAlertas.length
        ? eventosAlertas.map((e, i) => <button key={i}
          className="resultado-busqueda" onClick={() => {
            if (cicloPendienteSala) { setDialogo(undefined); return; }
            cambiarTiempo(e.t_h); setDialogo(undefined); navegar(rutaLote(corrida.run_id));
          }}>
          <Icono nombre="alerta" /><span><b>{nombresEvento[e.tipo]} · {horas(e.t_h)}</b><small>
            {cicloPendienteSala && (e.tipo === 'inicio_disrupcion' || e.tipo === 'inicio_falla_frio')
              ? `${corrida.config.escenario} · Disrupción en curso` : e.detalle}
          </small></span></button>)
        : <Vacio titulo="Sin notificaciones" detalle="Las alertas e incidentes del lote aparecerán aquí." />}
    </Dialogo>}
  </div>;
}

function Aviso({ texto, error, cerrar }: { texto: string; error?: boolean; cerrar: () => void }) {
  return <div className={`aviso ${error ? 'aviso-error' : ''}`} role={error ? 'alert' : 'status'}>
    <Icono nombre={error ? 'alerta' : 'info'} /><span>{texto}</span><button type="button" className="boton-icono" aria-label="Cerrar aviso" onClick={cerrar}><Icono nombre="cerrar" /></button>
  </div>;
}
function Buscar({ cerrar, navegar, revision }: { cerrar: () => void; navegar: (ruta: string) => void; revision: number }) {
  const [termino, setTermino] = useState('');
  const { datos, error, cargando, reintentar } = useDatos(obtenerCorridas, `buscar-${revision}`);
  const resultados = (datos?.datos ?? []).filter(r => buscarCorrida(r, termino));
  return <Dialogo titulo="Buscar corridas" cerrar={cerrar}>
    <label className="buscador buscar-dialogo"><Icono nombre="buscar" /><input type="search" value={termino}
      onChange={e => setTermino(e.target.value)} placeholder="ID, producto, escenario o estrategia" aria-label="Buscar corridas" /></label>
    {cargando ? <Carga /> : error ? <ErrorDatos error={error} reintentar={reintentar} /> : resultados.length
      ? <div className="resultados-busqueda">{resultados.slice(0, 12).map(r => <Enlace key={r.run_id} ruta={rutaLote(r.run_id)}
        navegar={navegar} className="resultado-busqueda"><Icono nombre="caja" /><span className="mono">{r.run_id}</span><Estado estado={r.estado} /></Enlace>)}</div>
      : <Vacio titulo="No hay coincidencias" detalle="Prueba con otro producto, escenario o ID de lote." />}
  </Dialogo>;
}
