import { useEffect, useState, type ButtonHTMLAttributes, type CSSProperties, type ReactNode } from 'react';
import type { Fuente } from '../api/datos';
import { coloresEscenario, colorEstrategia, nombresEscenario, nombresEstado, nombresEstrategia, nombresProducto } from '../dominio';
import type { EscenarioId, EstadoLote, EstrategiaId, ProductoId } from '../types/contracts';

const trazos = {
  ruta: 'M7 5h8a3 3 0 0 1 0 6H9a3 3 0 0 0 0 6h8M5 5h.01M19 17h.01M15 14l3 3-3 3',
  panel: 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  mapa: 'm3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15',
  barras: 'M4 4v16h16M8 15v-3m5 3V8m5 7V4',
  ia: 'M12 2v4m0 12v4M2 12h4m12 0h4M12 5l2 5 5 2-5 2-2 5-2-5-5-2 5-2z',
  libro: 'M12 7c-2-3-6-3-9-2v14c3-1 7-1 9 2 2-3 6-3 9-2V5c-3-1-7-1-9 2zm0 0v14',
  buscar: 'M16 16l4 4m-2-9a7 7 0 1 1-14 0 7 7 0 0 1 14 0z',
  campana: 'M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9m-8 12a2 2 0 0 0 4 0',
  luna: 'M20.9 13.4A8.7 8.7 0 0 1 10.6 3a9 9 0 1 0 10.3 10.4z',
  sol: 'M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5m-2 7a5 5 0 1 1-10 0 5 5 0 0 1 10 0z',
  ajustes: 'M4 6h16M4 12h16M4 18h16M9 4v4m6 2v4m-5 2v4',
  editar: 'm14 5 5 5M4 20l4-1L20 7l-4-4L4 15z',
  flecha: 'M4 12h15m-6-6 6 6-6 6',
  externa: 'M6 18 18 6M8 6h10v10',
  expandir: 'M8 4H4v4m12-4h4v4M4 16v4h4m12-4v4h-4',
  puntos: 'M5 12h.01m7 0h.01m7 0h.01',
  mas: 'M4 12h16m-8-8v16',
  menos: 'M4 12h16',
  cerrar: 'm6 6 12 12M18 6 6 18',
  chevron: 'm6 9 6 6 6-6',
  siguiente: 'm9 6 6 6-6 6',
  anterior: 'm15 6-6 6 6 6',
  play: 'm8 5 12 7-12 7z',
  pausa: 'M9 5v14m6-14v14',
  camion: 'M3 6h12v11H3zM15 10h4l3 4v3h-7m-5 1a2 2 0 1 1-4 0 2 2 0 0 1 4 0zm10 0a2 2 0 1 1-4 0 2 2 0 0 1 4 0z',
  caja: 'm12 3 8 4.5v9L12 21l-8-4.5v-9L12 3zm0 9 8-4.5M12 12 4 7.5m8 4.5v9m4-15.5L8 10',
  lugar: 'M19 10c0 5-7 10-7 10S5 15 5 10a7 7 0 0 1 14 0zm-4 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0z',
  alerta: 'M12 3 2 20h20L12 3zm0 6v4m0 3h.01',
  termometro: 'M9 14.5V5a3 3 0 0 1 6 0v9.5a5 5 0 1 1-6 0zM12 9v8',
  escudo: 'M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11zM8 12l3 3 5-6',
  valor: 'm4 16 5-5 4 4 7-8M14 7h6v6',
  gota: 'M12 2c-2 4-7 8-7 13a7 7 0 0 0 14 0c0-5-5-9-7-13z',
  actividad: 'M2 12h5l3-7 4 14 3-7h5',
  reloj: 'M12 7v5l3 2m6-2a9 9 0 1 1-18 0 9 9 0 0 1 18 0z',
  lista: 'M9 6h12M9 12h12M9 18h12M4 6h.01M4 12h.01M4 18h.01',
  verificar: 'm5 12 5 5L20 7',
  enviar: 'm3 11 18-8-8 18-2-8-8-2zm18-8L11 13',
  archivo: 'M14 3H5v18h14V8l-5-5zm0 0v6h5M8 13h8m-8 4h6',
  fresa: 'M12 7c-4-3-9 0-7 5 2 5 5 9 7 9s5-4 7-9c2-5-3-8-7-5zm0 0c0-3-2-5-4-5m4 5c0-3 2-5 4-5m-7 9h.01m6 1h.01m-3 3h.01',
  lechuga: 'M5 20C2 8 12 4 21 3c-1 9-5 19-17 16m0 2 10-10',
  res: 'M13 3c3-2 9 1 8 5-1 6-8 12-14 12-4 0-5-5-3-8 2-3 6-2 9-9zm-2 9c2-3 5-3 5 0 0 2-3 5-6 5-2 0-2-2 1-5z',
  pollo: 'M10 13C7 9 9 4 15 3c5-1 8 3 5 8-2 4-7 5-9 3l-4 4c2 2-1 4-3 2-2 1-4-2-2-3-1-2 2-4 3-2l5-2z',
  menu: 'M4 6h16M4 12h16M4 18h16',
  norte: 'm12 3 6 17-6-4-6 4 6-17z',
  info: 'M12 11v5m0-8h.01m9 4a9 9 0 1 1-18 0 9 9 0 0 1 18 0z',
};

export type Glifo = keyof typeof trazos;
export function Icono({ nombre, tamano = 18, className }: { nombre: Glifo; tamano?: number; className?: string }) {
  return <svg aria-hidden="true" className={className} width={tamano} height={tamano} viewBox="0 0 24 24"
    fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={trazos[nombre]} /></svg>;
}

export function BotonIcono({ icono, etiqueta, className = '', ...props }: ButtonHTMLAttributes<HTMLButtonElement> & { icono: Glifo; etiqueta: string }) {
  return <button type="button" className={`boton-icono ${className}`} title={etiqueta} aria-label={etiqueta} {...props}><Icono nombre={icono} /></button>;
}

export function Producto({ producto }: { producto: ProductoId }) {
  return <span className="producto"><Icono nombre={producto} tamano={15} className={producto} />{nombresProducto[producto]}</span>;
}
export function Escenario({ escenario, largo = false }: { escenario: EscenarioId; largo?: boolean }) {
  return <span className="chip escenario" style={{ '--tono': coloresEscenario(escenario) } as CSSProperties}>
    {escenario === 'D4' ? <Icono nombre="termometro" tamano={13} /> : <i />}
    {escenario}{largo && ` · ${nombresEscenario[escenario]}`}
  </span>;
}
export function Estrategia({ estrategia, largo = false }: { estrategia: EstrategiaId; largo?: boolean }) {
  return <span className="chip estrategia" style={{ '--tono': colorEstrategia(estrategia) } as CSSProperties}>
    <i />{estrategia}{largo && ` · ${nombresEstrategia[estrategia]}`}
  </span>;
}
export function Estado({ estado }: { estado: EstadoLote }) {
  return <span className={`estado estado--${estado}`}><i />{nombresEstado[estado]}</span>;
}

export function Tarjeta({ titulo, accion, children, className = '' }: { titulo?: ReactNode; accion?: ReactNode; children: ReactNode; className?: string }) {
  return <section className={`tarjeta ${className}`}>
    {(titulo || accion) && <div className="tarjeta-titulo"><h2>{titulo}</h2>{accion}</div>}
    {children}
  </section>;
}
export function Encabezado({ titulo, subtitulo, children }: { titulo: string; subtitulo?: string; children?: ReactNode }) {
  return <header className="vista-encabezado"><div><h1>{titulo}</h1>{subtitulo && <p>{subtitulo}</p>}</div>
    {children && <div className="encabezado-controles">{children}</div>}</header>;
}

export function Kpi({ etiqueta, valor, unidad, icono, detalle, tono, invertido, progreso, definicion }: {
  etiqueta: string; valor: string; unidad?: string; icono: Glifo; detalle?: ReactNode; tono?: string;
  invertido?: boolean; progreso?: number; definicion?: string;
}) {
  return <div className={`tarjeta kpi ${invertido ? 'kpi--invertido' : ''}`} style={{ '--tono': tono || 'var(--brand)' } as CSSProperties}>
    <div className="kpi-arriba"><span className="cuadro-icono"><Icono nombre={icono} tamano={17} /></span>
      {definicion && <BotonIcono className="definicion" icono="info" etiqueta={definicion} />}
    </div>
    <div className="kpi-etiqueta">{etiqueta}</div>
    <div className="kpi-valor">{valor}{unidad && <small>{unidad}</small>}</div>
    {detalle && <div className="kpi-detalle">{detalle}</div>}
    {progreso !== undefined && <Barra valor={progreso} />}
  </div>;
}
export function Barra({ valor }: { valor: number }) {
  return <div className="progreso" aria-hidden="true"><span style={{ width: `${Math.min(100, Math.max(0, valor))}%` }} /></div>;
}

export type EstadoCarga<T> = { datos: Fuente<T> | null; error: string; cargando: boolean; reintentar: () => void };
export function useDatos<T>(consulta: () => Promise<Fuente<T>>, clave: string): EstadoCarga<T> {
  const [estado, setEstado] = useState<{ clave: string; datos: Fuente<T> | null; error: string }>({ clave: '', datos: null, error: '' });
  const [intento, setIntento] = useState(0);
  useEffect(() => {
    let vigente = true;
    consulta().then(datos => { if (vigente) setEstado({ clave, datos, error: '' }); })
      .catch(error => { if (vigente) setEstado({ clave, datos: null, error: error instanceof Error ? error.message : 'No fue posible cargar los datos.' }); });
    return () => { vigente = false; };
  // La clave representa todos los argumentos de la consulta.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [clave, intento]);
  return {
    datos: estado.clave === clave ? estado.datos : null,
    error: estado.clave === clave ? estado.error : '',
    cargando: estado.clave !== clave,
    reintentar: () => { setEstado({ clave: '', datos: null, error: '' }); setIntento(n => n + 1); },
  };
}
export function Carga({ texto = 'Cargando datos…' }: { texto?: string }) {
  return <div className="tarjeta skeleton" role="status"><span className="sr">{texto}</span><div /><div /><div /></div>;
}
export function ErrorDatos({ error, reintentar }: { error: string; reintentar: () => void }) {
  return <div className="tarjeta error-datos" role="alert"><Icono nombre="alerta" /><div><h2>Error al cargar los datos</h2><p>{error}</p></div>
    <button className="boton" onClick={reintentar}>Reintentar</button></div>;
}
export function Vacio({ titulo, detalle, accion }: { titulo: string; detalle?: string; accion?: ReactNode }) {
  return <div className="vacio"><span className="cuadro-icono"><Icono nombre="caja" /></span><h2>{titulo}</h2>
    {detalle && <p>{detalle}</p>}{accion}</div>;
}
