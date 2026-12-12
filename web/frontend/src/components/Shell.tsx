import { useLayoutEffect, useRef, type FormEvent, type ReactNode } from 'react';
import { ESCENARIOS, ESTRATEGIAS, PRODUCTOS, type ConfigCorrida } from '../types/contracts';
import { baseConfig, nombresEscenario, nombresEstrategia, nombresProducto } from '../dominio';
import { BotonIcono, Icono, type Glifo } from './ui';
import { conBase } from '../rutas';

export const vistas: { id: string; etiqueta: string; ruta: string; icono: Glifo }[] = [
  { id: 'panel', etiqueta: 'Panel', ruta: '/', icono: 'panel' },
  { id: 'seguimiento', etiqueta: 'Seguimiento', ruta: '/seguimiento', icono: 'mapa' },
  { id: 'experimentos', etiqueta: 'Experimentos', ruta: '/experimentos', icono: 'barras' },
  { id: 'sala', etiqueta: 'Sala IA', ruta: '/sala', icono: 'ia' },
  { id: 'modelo', etiqueta: 'Modelo', ruta: '/modelo', icono: 'libro' },
];

export type Navegar = (ruta: string) => void;
export type Tema = 'light' | 'dark';
export function Enlace({ ruta, navegar, children, ...props }: {
  ruta: string; navegar: Navegar; children: ReactNode; className?: string; title?: string; 'aria-current'?: 'page';
}) {
  return <a href={conBase(ruta)} {...props} onClick={evento => {
    if (evento.button === 0 && !evento.metaKey && !evento.ctrlKey && !evento.shiftKey && !evento.altKey) {
      evento.preventDefault();
      navegar(ruta);
    }
  }}>{children}</a>;
}

export function Dialogo({ titulo, cerrar, children, className = '' }: { titulo: string; cerrar: () => void; children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDialogElement>(null);
  // CL-11: el foco vuelve al control que abrió el diálogo. Con useEffect, close() corría con el <dialog> ya
  // desmontado y el foco caía en <body>; useLayoutEffect cierra antes de desmontar y devuelve el foco.
  useLayoutEffect(() => {
    const dialogo = ref.current;
    const previo = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    dialogo?.showModal();
    return () => {
      if (dialogo?.open) dialogo.close();
      if (previo?.isConnected) previo.focus();
    };
  }, []);
  return <dialog ref={ref} className={`dialogo ${className}`} aria-label={titulo} onCancel={evento => { evento.preventDefault(); cerrar(); }}
    onClick={evento => { if (evento.target === evento.currentTarget) cerrar(); }}>
    <div className="dialogo-cabecera"><h2>{titulo}</h2><BotonIcono icono="cerrar" etiqueta="Cerrar" onClick={cerrar} /></div>
    {children}
  </dialog>;
}

export function TopNav({ vista, tema, alternar, alerta, buscar, abrirConfig, abrirAlertas, navegar }: {
  vista: string; tema: Tema; alternar: () => void; alerta: boolean; buscar: () => void;
  abrirConfig: () => void; abrirAlertas: () => void; navegar: Navegar;
}) {
  return <header className="topbar">
    <div className="topbar-marca">
      <BotonIcono className="menu-movil" icono="menu" etiqueta="Configurar corrida" onClick={abrirConfig} />
      <Enlace ruta="/" navegar={navegar} className="marca"><span><Icono nombre="ruta" tamano={21} /></span>DesvíoLab</Enlace>
    </div>
    <nav className="topbar-nav" aria-label="Vistas principales">
      {vistas.map(v => <Enlace key={v.id} ruta={v.ruta} navegar={navegar} className={vista === v.id ? 'activo' : ''}
        aria-current={vista === v.id ? 'page' : undefined}><Icono nombre={v.icono} tamano={15} /><span>{v.etiqueta}</span></Enlace>)}
    </nav>
    <div className="topbar-acciones">
      <BotonIcono icono="buscar" etiqueta="Buscar corridas" onClick={buscar} />
      <div className="alerta-nav"><BotonIcono icono="campana" etiqueta={alerta ? 'Notificaciones, alerta activa' : 'Notificaciones'} onClick={abrirAlertas} />
        {alerta && <i aria-hidden="true" />}<span className="sr" aria-live="polite">{alerta ? 'Alerta activa en el lote' : ''}</span></div>
      <BotonIcono icono={tema === 'dark' ? 'sol' : 'luna'} etiqueta={tema === 'dark' ? 'Activar tema claro' : 'Activar tema oscuro'} onClick={alternar} />
      <span className="rol" title="Operador" aria-label="Operador">OP</span>
    </div>
  </header>;
}

export function Sidebar({ config, actualizar, simular, ocupado, abrir, navegar }: {
  config: ConfigCorrida; actualizar: (config: ConfigCorrida) => void; simular: () => void;
  ocupado: boolean; abrir: () => void; navegar: Navegar;
}) {
  return <aside className="sidebar" aria-label="Configuración de la corrida">
    <div className="config-heading"><span className="cuadro-icono"><Icono nombre="ajustes" /></span><div><h2>Configuración</h2><p>Nueva corrida</p></div></div>
    <div className="sidebar-form"><RunConfig config={config} actualizar={actualizar} simular={simular} ocupado={ocupado} /></div>
    <div className="sidebar-compacto">
      <BotonIcono icono="ajustes" etiqueta="Configurar corrida" onClick={abrir} />
      <BotonIcono icono={config.producto} etiqueta={nombresProducto[config.producto]} onClick={abrir} />
      <BotonIcono icono="play" etiqueta="Simular" onClick={simular} disabled={ocupado} />
    </div>
    <div className="sidebar-pie">
      <button type="button" onClick={abrir} className="sidebar-enlace" title="Ajustes"><Icono nombre="ajustes" /><span>Ajustes</span></button>
      <Enlace ruta="/modelo" navegar={navegar} className="sidebar-enlace" title="Acerca del modelo"><Icono nombre="libro" /><span>Acerca del modelo</span></Enlace>
    </div>
  </aside>;
}

export function RunConfig({ config, actualizar, simular, ocupado }: {
  config: ConfigCorrida; actualizar: (c: ConfigCorrida) => void;
  simular: () => void; ocupado: boolean;
}) {
  const cambiar = <K extends keyof ConfigCorrida>(clave: K, valor: ConfigCorrida[K]) => actualizar({ ...config, [clave]: valor });
  const enviar = (evento: FormEvent) => { evento.preventDefault(); simular(); };
  return <form className="config" onSubmit={enviar}>
    <fieldset><legend>Producto</legend><div className="config-productos">
      {PRODUCTOS.map(p => <button type="button" key={p} aria-pressed={p === config.producto} className={p === config.producto ? 'seleccionado' : ''}
        onClick={() => cambiar('producto', p)}><Icono nombre={p} className={p} tamano={15} />{nombresProducto[p]}</button>)}
    </div></fieldset>
    <label className="etiqueta">Escenario
      <span className="select-contenedor"><span className={`color-escenario ${config.escenario.toLowerCase()}`} /><select value={config.escenario}
        onChange={e => cambiar('escenario', e.target.value as ConfigCorrida['escenario'])}>
        {ESCENARIOS.map(d => <option key={d} value={d}>{d} · {nombresEscenario[d]}</option>)}
      </select><Icono nombre="chevron" tamano={14} /></span>
    </label>
    <fieldset><legend>Estrategia</legend><div className="segmentado config-estrategias">
      {ESTRATEGIAS.map(e => <button type="button" key={e} aria-pressed={config.estrategia === e} title={nombresEstrategia[e]}
        onClick={() => cambiar('estrategia', e)}>{e}</button>)}
    </div><small className="muted config-etiqueta-estrategia">{nombresEstrategia[config.estrategia]}</small></fieldset>
    <div className="config-numeros">
      <CampoNumero etiqueta="Semilla" valor={config.semilla} min={-Number.MAX_SAFE_INTEGER} alCambiar={v => cambiar('semilla', v)} />
      <CampoNumero etiqueta="Réplica" valor={config.replica} min={0} alCambiar={v => cambiar('replica', v)} />
    </div>
    <button className="boton primario simular" disabled={ocupado}><Icono nombre="play" tamano={16} />{ocupado ? 'Simulando…' : 'Simular'}</button>
  </form>;
}

function CampoNumero({ etiqueta, valor, min, alCambiar }: { etiqueta: string; valor: number; min: number; alCambiar: (v: number) => void }) {
  return <label className="etiqueta">{etiqueta}<input type="number" className="mono" min={min} max={Number.MAX_SAFE_INTEGER} step={1}
    required value={Number.isNaN(valor) ? '' : valor} onChange={e => alCambiar(e.target.valueAsNumber)} /></label>;
}

export function ConfigDialogo({ config, actualizar, cerrar, simular, ocupado, aviso }: {
  config: ConfigCorrida; actualizar: (c: ConfigCorrida) => void; cerrar: () => void; simular: () => void; ocupado: boolean; aviso?: string;
}) {
  return <Dialogo titulo="Configurar corrida" cerrar={cerrar} className="config-dialogo">
    <RunConfig config={config} actualizar={actualizar} simular={simular} ocupado={ocupado} />
    {aviso && <p className="negativo" role="alert">{aviso}</p>}
    <button className="boton texto" onClick={() => actualizar(baseConfig)}>Restaurar configuración inicial</button>
  </Dialogo>;
}
