import { useEffect, useLayoutEffect, useMemo, useRef, useState, type PointerEvent } from 'react';
import { L_KM, L_P_KM, formatear, kmActual, nombresEscenario, nombresProducto } from '../dominio';
import type { PuntoSerie, ResultadoCorrida } from '../types/contracts';
import { Dialogo } from './Shell';
import { BotonIcono, Carga, ErrorDatos, Icono } from './ui';
import { resolver } from '../rutas';

type Coord = [number, number];
type Tramo = { properties: { km_inicio: number; km_fin: number }; geometry: { coordinates: Coord[] } };
type Geo = { features: Tramo[] };
type Punto = [number, number];
const ciudades: { nombre: string; coord: Coord; km: number; clase: string }[] = [
  { nombre: 'Cúcuta', coord: [-72.5078, 7.8939], km: 0, clase: 'origen' },
  { nombre: 'Pamplona', coord: [-72.6479, 7.3754], km: L_P_KM, clase: 'alterno' },
  { nombre: 'Bucaramanga', coord: [-73.1227, 7.1193], km: L_KM, clase: 'destino' },
];
const localidades: [string, Coord][] = [
  ['Los Patios', [-72.505, 7.835]], ['Villa del Rosario', [-72.466, 7.818]], ['Chinácota', [-72.601, 7.608]],
  ['Pamplonita', [-72.639, 7.438]], ['Chitagá', [-72.665, 7.137]], ['Berlín', [-72.867, 7.177]],
  ['California', [-72.946, 7.347]], ['Tona', [-72.966, 7.202]], ['Floridablanca', [-73.085, 7.062]],
  ['Girón', [-73.17, 7.067]], ['Rionegro', [-73.154, 7.266]], ['Sardinata', [-72.801, 8.085]],
  ['Durania', [-72.659, 7.715]], ['Bochalema', [-72.65, 7.61]], ['Cáchira', [-73.051, 7.743]],
  ['Mutiscua', [-72.747, 7.299]], ['Silos', [-72.756, 7.204]], ['Labateca', [-72.495, 7.298]],
  ['Herrán', [-72.483, 7.509]], ['San Antonio del Táchira', [-72.449, 7.815]],
];
const secundarias: Coord[][] = [
  [[-73.17,7.067],[-73.183,7.102],[-73.159,7.174],[-73.158,7.213],[-73.154,7.266],[-73.165,7.337],[-73.20,7.402],[-73.187,7.482],[-73.149,7.574],[-73.187,7.697],[-73.182,7.84]],
  [[-73.123,7.119],[-73.079,7.179],[-73.054,7.21],[-73.034,7.278],[-73.01,7.298],[-72.968,7.322],[-72.946,7.347],[-72.929,7.38]],
  [[-72.508,7.894],[-72.553,7.931],[-72.593,7.939],[-72.655,7.969],[-72.696,8.004],[-72.762,8.028],[-72.801,8.085]],
  [[-72.558,7.777],[-72.601,7.765],[-72.628,7.74],[-72.659,7.715],[-72.678,7.662],[-72.651,7.610],[-72.60,7.608]],
  [[-72.649,7.375],[-72.667,7.328],[-72.658,7.291],[-72.681,7.258],[-72.67,7.219],[-72.677,7.184],[-72.665,7.137],[-72.658,7.065]],
  [[-72.665,7.137],[-72.607,7.164],[-72.592,7.21],[-72.57,7.251],[-72.532,7.283],[-72.495,7.298],[-72.458,7.287],[-72.411,7.275]],
  [[-72.505,7.835],[-72.477,7.817],[-72.449,7.815],[-72.42,7.788],[-72.417,7.737],[-72.396,7.673],[-72.422,7.619],[-72.451,7.561],[-72.483,7.509],[-72.461,7.462]],
  [[-73.09,7.142],[-73.055,7.175],[-73.013,7.195],[-72.966,7.202],[-72.941,7.203],[-72.91,7.199],[-72.867,7.177]],
  [[-73.123,7.119],[-73.11,7.083],[-73.085,7.062],[-73.063,7.034],[-73.052,6.982],[-73.027,6.936]],
];

function longitud(a: Coord, b: Coord) {
  const rad = Math.PI / 180;
  return 2 * Math.asin(Math.sqrt(Math.sin((b[1] - a[1]) * rad / 2) ** 2 +
    Math.cos(a[1] * rad) * Math.cos(b[1] * rad) * Math.sin((b[0] - a[0]) * rad / 2) ** 2));
}
function medir(tramo: Tramo) {
  const coords = tramo.geometry.coordinates;
  const distancias = [0];
  coords.slice(1).forEach((p, i) => distancias.push(distancias[i] + longitud(coords[i], p)));
  const { km_inicio: a, km_fin: b } = tramo.properties;
  return { coords, kms: distancias.map(d => a + (b - a) * d / distancias.at(-1)!) };
}
function enKm(tramos: ReturnType<typeof medir>[], km: number): Coord {
  const tramo = tramos[km <= L_P_KM ? 0 : 1];
  const i = tramo.kms.findIndex(v => v >= km);
  if (i === 0) return tramo.coords[0];
  if (i < 0) return tramo.coords.at(-1)!;
  const f = (km - tramo.kms[i - 1]) / (tramo.kms[i] - tramo.kms[i - 1]);
  const a = tramo.coords[i - 1], b = tramo.coords[i];
  return [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])];
}
function entre(tramos: ReturnType<typeof medir>[], desde: number, hasta: number): Coord[] {
  const vertices = tramos.flatMap(t => t.coords.filter((_, i) => desde < t.kms[i] && t.kms[i] < hasta));
  return [enKm(tramos, desde), ...vertices, enKm(tramos, hasta)];
}

function mercator([lon, lat]: Coord, zoom: number): Punto {
  const escala = 256 * 2 ** zoom;
  const sin = Math.sin(lat * Math.PI / 180);
  return [escala * (lon + 180) / 360, escala * (.5 - Math.log((1 + sin) / (1 - sin)) / (4 * Math.PI))];
}
function inversa([x, y]: Punto, zoom: number): Coord {
  const escala = 256 * 2 ** zoom;
  return [x / escala * 360 - 180, Math.atan(Math.sinh(Math.PI * (1 - 2 * y / escala))) * 180 / Math.PI];
}

const relieve = Array.from({ length: 75 }, (_, i) => {
  const cruce = -74.15 + i * .039;
  return Array.from({ length: 77 }, (_, j): Coord => {
    const lat = 6.62 + j * .024;
    const ladera = .05 * Math.sin(i / 5) * Math.exp(-((lat - 7.32) ** 2) / .16);
    return [cruce + ladera + .19 * (lat - 7.5) + .021 * Math.sin(j / 3.7 + i / 3.8)
      + .049 * Math.sin(j / 8 - i / 7), lat];
  });
});

function LienzoMapa({ geo, corrida, punto, seguimiento, expandir }: {
  geo: Geo; corrida: ResultadoCorrida; punto: PuntoSerie; seguimiento: boolean; expandir?: () => void;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [tam, setTam] = useState({ w: 720, h: 380 });
  const [manual, setManual] = useState<number | null>(null);
  const inicial: Coord = [-72.808, 7.505];
  const [centro, setCentro] = useState<Coord>(inicial);
  const arrastre = useRef<{ x: number; y: number; centro: Punto } | null>(null);
  const tramos = useMemo(() => geo.features.map(medir), [geo]);
  // Medida síncrona al montar (corrección funcional de DL-16, conservada): el ResizeObserver puede no notificar en
  // pestañas en segundo plano o sin interfaz, y el mapa quedaba proyectado con 720 px en pantallas estrechas.
  useLayoutEffect(() => {
    const r = ref.current?.getBoundingClientRect();
    if (r && r.width > 0 && r.height > 0) setTam({ w: r.width, h: r.height });
  }, []);
  useEffect(() => {
    const ele = ref.current;
    if (!ele) return;
    const obs = new ResizeObserver(([entrada]) => setTam({ w: entrada.contentRect.width, h: entrada.contentRect.height }));
    obs.observe(ele);
    return () => obs.disconnect();
  }, []);
  const [ix, iy] = mercator(ciudades[0].coord, 0), [fx, fy] = mercator(ciudades[2].coord, 0);
  const ajuste = Math.min((tam.w - 84) / Math.abs(fx - ix), (tam.h - 82) / Math.abs(fy - iy));
  const z = manual ?? Math.max(6, Math.min(12, Math.ceil(Math.log2(Math.max(1, ajuste)))));
  const escala = manual === null ? Math.min(1, ajuste / 2 ** z) : 1;
  const [cx, cy] = mercator(centro, z);
  const izquierda = cx - tam.w / (2 * escala), arriba = cy - tam.h / (2 * escala);
  const proyectar = (coord: Coord): Punto => {
    const [x, y] = mercator(coord, z);
    return [(x - izquierda) * escala, (y - arriba) * escala];
  };
  const camino = (coords: Coord[]) => coords.map((coord, i) => {
    const [x, y] = proyectar(coord);
    return `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`;
  }).join(' ');
  const km = kmActual(punto);
  const camion = proyectar(enKm(tramos, km));
  const normal = entre(tramos, 0, L_P_KM);
  const posterior = entre(tramos, L_P_KM, L_KM);
  const rojo = punto.c < 1;
  const frio = punto.temp_c > 4;
  const incidente = proyectar(enKm(tramos, 118));
  const rotulos: { x: number; y: number; ancho: number }[] = [];
  const poblados = localidades.flatMap(([nombre, coord]) => {
    const [x, y] = proyectar(coord);
    const ancho = nombre.length * 4.7;
    if (rotulos.some(r => Math.abs(r.y-y) < 11 && x < r.x+r.ancho+5 && x+ancho+5 > r.x)) return [];
    rotulos.push({ x, y, ancho });
    return [{ nombre, x, y }];
  });
  const zoom = (paso: number) => setManual(Math.min(13, Math.max(6, z + paso)));
  const iniciar = (e: PointerEvent<HTMLDivElement>) => {
    if (e.button !== 0 || (e.target as HTMLElement).closest('button,a')) return;
    arrastre.current = { x: e.clientX, y: e.clientY, centro: [cx, cy] };
    e.currentTarget.setPointerCapture(e.pointerId);
  };
  function mover(e: PointerEvent<HTMLDivElement>) {
    const a = arrastre.current;
    if (a) setCentro(inversa([a.centro[0] - (e.clientX - a.x) / escala, a.centro[1] - (e.clientY - a.y) / escala], z));
  }
  return <div ref={ref} className="mapa-lienzo" role="region" aria-label="Mapa interactivo del corredor, Cúcuta, Pamplona y Bucaramanga"
    onPointerDown={iniciar} onPointerMove={mover} onPointerUp={() => { arrastre.current = null; }} onPointerCancel={() => { arrastre.current = null; }}
    tabIndex={0} onKeyDown={e => {
      if (e.target !== e.currentTarget) return;
      if (e.key === '+' || e.key === '-') { e.preventDefault(); zoom(e.key === '+' ? 1 : -1); }
      const direcciones: Record<string, Punto> = { ArrowUp: [0,-40], ArrowDown: [0,40], ArrowLeft: [-40,0], ArrowRight: [40,0] };
      const d = direcciones[e.key];
      if (d) { e.preventDefault(); setCentro(inversa([cx+d[0], cy+d[1]], z)); }
    }}>
    <svg className="mapa-dibujo" width={tam.w} height={tam.h} aria-hidden="true">
      {relieve.map((linea, i) => <path key={i} d={camino(linea)} fill="none" stroke="var(--map-border)"
        strokeWidth={i % 5 === 0 ? 7 : 1.2} opacity={i % 5 === 0 ? .19 : .26} />)}
      {secundarias.map((linea, i) => <path key={i} d={camino(linea)} fill="none" stroke="var(--map-road)" strokeWidth={3.4} opacity=".8" />)}
      <path d={camino([[-72.43,8.16],[-72.475,8.04],[-72.463,7.94],[-72.478,7.886],[-72.467,7.828],[-72.434,7.766],[-72.417,7.692],[-72.441,7.562],[-72.46,7.452],[-72.412,7.296],[-72.385,7.185]])}
        fill="none" stroke="var(--map-border)" strokeWidth="1.2" strokeDasharray="6 5" />
      {poblados.map(({ nombre, x, y }) => <g key={nombre}><circle cx={x} cy={y} r="1.8" fill="var(--map-border)" />
        <text x={x+5} y={y-4} className="mapa-poblado">{nombre}</text></g>)}
      {([['NORTE DE SANTANDER', [-73.04,7.62]], ['TÁCHIRA', [-72.34,7.68]], ['SANTANDER', [-73.15,7.36]]] as [string, Coord][])
        .map(([nombre, coord]) => { const [x,y] = proyectar(coord); return <text key={nombre} x={x} y={y} className="mapa-region">{nombre}</text>; })}
    </svg>
    <svg className="mapa-dibujo mapa-superior" width={tam.w} height={tam.h} aria-hidden="true">
      <path d={camino([...normal, ...posterior])} className="ruta-contorno" />
      <path d={camino(normal)} className="ruta-linea" stroke="var(--route-normal)" />
      <path d={camino(posterior)} className="ruta-linea" stroke={rojo ? 'var(--route-disrupted)' : 'var(--threshold)'}
        strokeDasharray={rojo ? undefined : '6 5'} />
      {!rojo && punto.x_km > L_P_KM && <path d={camino(entre(tramos, L_P_KM, punto.x_km))}
        className="ruta-linea" stroke="var(--route-normal)" />}
      {punto.delta > 0 && <path d={camino(entre(tramos, Math.min(punto.x_km, L_P_KM), Math.max(punto.x_km, L_P_KM)))}
        className="ruta-linea" stroke="var(--route-divert)" />}
    </svg>
    {ciudades.map(c => {
      const [x,y] = proyectar(c.coord);
      return <div key={c.nombre} className={`mapa-ciudad ${c.clase}`} style={{ left: x, top: y }}>
        <span className="mapa-marca"><Icono nombre={c.clase === 'alterno' ? 'caja' : 'lugar'} tamano={15} /></span>
        <span className="mapa-etiqueta"><strong>{c.nombre}</strong><small>km {c.km}</small></span>
      </div>;
    })}
    {(rojo || frio) && <div className={`mapa-incidente ${frio ? 'frio' : ''}`} style={{ left: incidente[0], top: incidente[1] }}>
      <span><Icono nombre={frio ? 'termometro' : 'alerta'} tamano={15} /></span>
      <strong>{frio ? 'Falla de frío' : punto.c === 0 ? 'Bloqueo vial' : 'Retraso vial'} · {frio ? '15 °C' : `c = ${formatear(punto.c, punto.c ? 1 : 0)}`}</strong>
    </div>}
    <div className="mapa-camion" title={`Camión · km ${formatear(km)}`} style={{ left: camion[0], top: camion[1] }}>
      <Icono nombre={seguimiento ? 'norte' : 'camion'} tamano={18} />
    </div>
    <div className="mapa-chip"><Icono nombre="camion" tamano={16} /><span>Lote en ruta · {nombresProducto[corrida.config.producto]} · {corrida.config.escenario}</span></div>
    <div className="mapa-utilidades">
      {expandir && <BotonIcono icono="expandir" etiqueta="Expandir mapa" onClick={expandir} />}
      <BotonIcono icono="lugar" etiqueta="Centrar corredor" onClick={() => { setManual(null); setCentro(inicial); }} />
    </div>
    <div className="mapa-zoom"><BotonIcono icono="mas" etiqueta="Acercar mapa" disabled={z >= 13} onClick={() => zoom(1)} />
      <BotonIcono icono="menos" etiqueta="Alejar mapa" disabled={z <= 6} onClick={() => zoom(-1)} /></div>
    <div className="mapa-atribucion">Mapa esquemático · Ruta aproximada</div>
  </div>;
}

export function MapaCorredor({ corrida, punto, seguimiento = false }: {
  corrida: ResultadoCorrida; punto: PuntoSerie; seguimiento?: boolean;
}) {
  const [geo, setGeo] = useState<Geo>();
  const [error, setError] = useState('');
  const [intento, setIntento] = useState(0);
  const [expandido, setExpandido] = useState(false);
  useEffect(() => {
    const ctrl = new AbortController();
    // Copia que publica sim_core/export.py desde sim_core/datos/corredor.geojson (T-10)
    fetch(resolver('/data/corredor.geojson'), { signal: ctrl.signal }).then(r => {
      if (!r.ok) throw new Error('El archivo del corredor no está disponible.');
      return r.json() as Promise<Geo>;
    }).then(setGeo).catch(e => { if (!ctrl.signal.aborted) setError(e.message); });
    return () => ctrl.abort();
  }, [intento]);
  if (error) return <ErrorDatos error={error} reintentar={() => { setError(''); setIntento(n => n + 1); }} />;
  if (!geo) return <Carga texto="Cargando corredor…" />;
  return <>
    <LienzoMapa geo={geo} corrida={corrida} punto={punto} seguimiento={seguimiento} expandir={() => setExpandido(true)} />
    {expandido && <Dialogo titulo={`Corredor · ${nombresEscenario[corrida.config.escenario]}`} cerrar={() => setExpandido(false)} className="mapa-dialogo">
      <LienzoMapa geo={geo} corrida={corrida} punto={punto} seguimiento={seguimiento} />
    </Dialogo>}
  </>;
}

