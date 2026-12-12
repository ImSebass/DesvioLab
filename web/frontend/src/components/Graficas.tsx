import { useId, useState, type CSSProperties, type ReactNode } from 'react';
import { colorEstrategia, formatear, fraccion, horas, patronEstrategia, puntoEn } from '../dominio';
import type { PuntoSerie, ResultadoCorrida } from '../types/contracts';

type Dato = { x: number; y: number };
type Linea = {
  etiqueta: string; color: string; datos: Dato[]; patron?: string; area?: boolean;
  puntos?: (string | null)[]; formato?: (valor: number) => string;
};

export function GraficaLineas({ lineas, maxX, maxY = 100, cursor, alMover, ejesX, ejesY, ejeDerecho, marcar, umbrales = [], banda, franja, unidadX = 'h', formatoY, altura = 196, etiqueta, extra }: {
  lineas: Linea[]; maxX: number; maxY?: number; cursor?: number; alMover?: (t: number) => void;
  ejesX?: number[]; ejesY?: number[]; marcar?: { x: number; y: number }; umbrales?: { y: number; texto: string }[];
  ejeDerecho?: { y: number; texto: string }[];
  banda?: { desde: number; hasta: number; color: string }; franja?: { desde: number; hasta: number; color: string }; unidadX?: string; formatoY: (y: number) => string;
  altura?: number; etiqueta: string; extra?: ReactNode;
}) {
  const gradiente = useId();
  const [selector, setSelector] = useState<number | null>(null);
  const W = 520, H = altura, izq = 39, der = 46, arriba = 10, abajo = 26;
  const ancho = W - izq - der, alto = H - arriba - abajo;
  const x = (v: number) => izq + v * ancho / maxX;
  const y = (v: number) => arriba + (1 - v / maxY) * alto;
  const dibujar = (valores: Dato[]) => valores.map((p, i) => `${i ? 'L' : 'M'}${x(p.x)},${y(p.y)}`).join(' ');
  const ticksX = ejesX ?? Array.from({ length: 5 }, (_, i) => maxX * i / 4);
  const ticksY = ejesY ?? [0, maxY / 2, maxY];
  let ultimoRotulo = -Infinity;
  const rotulosUmbral = [...umbrales].sort((a,b) => b.y - a.y).map(u => {
    ultimoRotulo = Math.max(y(u.y) + 3, ultimoRotulo + 13);
    return { ...u, rotuloY: ultimoRotulo };
  });
  const visible = lineas.map(l => ({ ...l, datos: l.datos.filter(p => p.x <= maxX && Number.isFinite(p.y)) }));
  const marca = cursor === undefined ? undefined : Math.min(cursor, maxX);
  const mostrar = selector ?? (marcar && marcar.x <= maxX ? marcar.x : null);
  function valorCercano(datos: Dato[], t: number) {
    return datos.reduce<Dato | undefined>((prev, p) => !prev || Math.abs(p.x-t) < Math.abs(prev.x-t) ? p : prev, undefined);
  }
  return <div className="grafica-lineas" style={{ '--alto-grafica': `${altura}px` } as CSSProperties}>
    <div className="grafica-lienzo" tabIndex={0} role="group" aria-label={etiqueta} onBlur={() => setSelector(null)}
      onKeyDown={e => {
        if (!['ArrowLeft', 'ArrowRight', 'Home', 'End', 'Enter'].includes(e.key)) return;
        e.preventDefault();
        if (e.key === 'Enter' && selector !== null) { alMover?.(selector); return; }
        const nueva = e.key === 'Home' ? 0 : e.key === 'End' ? maxX : Math.max(0, Math.min(maxX, (selector ?? marca ?? 0) + (e.key === 'ArrowRight' ? 1 : -1) * maxX / 24));
        setSelector(nueva);
      }}
      onPointerMove={e => {
        const caja = e.currentTarget.getBoundingClientRect();
        setSelector(Math.min(maxX, Math.max(0, ((e.clientX - caja.left) / caja.width * W - izq) / ancho * maxX)));
      }}
      onPointerLeave={() => setSelector(null)}
      onClick={() => { if (selector !== null) alMover?.(selector); }}>
      <svg viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
        <defs><linearGradient id={gradiente} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor={lineas[0]?.color} stopOpacity=".35" /><stop offset="100%" stopColor={lineas[0]?.color} stopOpacity=".02" />
        </linearGradient></defs>
        {franja && <rect x={izq} y={y(franja.hasta)} width={ancho} height={Math.max(0, y(franja.desde)-y(franja.hasta))} fill={franja.color} opacity=".19" />}
        {banda && banda.desde < maxX && <rect x={x(banda.desde)} y={arriba} width={Math.max(0, x(Math.min(maxX, banda.hasta))-x(banda.desde))}
          height={alto} fill={banda.color} opacity=".12" />}
        {ticksY.map(v => <g key={v}><line x1={izq} x2={W-der} y1={y(v)} y2={y(v)} className="linea-grilla" />
          <text x={izq-6} y={y(v)+4} textAnchor="end">{formatoY(v)}</text></g>)}
        {ejeDerecho?.map(v => <text key={v.y} x={W-der+5} y={y(v.y)+4}>{v.texto}</text>)}
        {ticksX.map(v => <text key={v} x={x(v)} y={H-5} textAnchor="middle">{formatear(v, Number.isInteger(v) ? 0 : 1)}{unidadX && ` ${unidadX}`}</text>)}
        {rotulosUmbral.map(({ y: umbral, texto, rotuloY }) => <g key={texto}>
          <line x1={izq} x2={W-der} y1={y(umbral)} y2={y(umbral)} stroke="var(--threshold)" strokeDasharray="4 4" opacity=".6" />
          <text x={W-der+5} y={rotuloY}>{texto}</text>
        </g>)}
        {visible.map(l => l.datos.length > 0 && <g key={l.etiqueta}>
          {l.area && <path d={`${dibujar(l.datos)} L${x(l.datos.at(-1)!.x)},${y(0)} L${x(l.datos[0].x)},${y(0)} Z`} fill={`url(#${gradiente})`} />}
          <path d={dibujar(l.datos)} stroke={l.color} fill="none" strokeWidth={l.area ? 2.5 : 1.65}
            strokeDasharray={l.patron} strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
          {l.puntos && l.datos.map((p, i) => {
            const tipo = l.puntos?.[i];
            if (!tipo) return null;
            return tipo === 'rombo'
              ? <rect key={i} x={x(p.x)-2.6} y={y(p.y)-2.6} width="5.2" height="5.2" fill={l.color}
                  transform={`rotate(45 ${x(p.x)} ${y(p.y)})`} />
              : <circle key={i} cx={x(p.x)} cy={y(p.y)} r="3.1" stroke={l.color} strokeWidth="1.5"
                  fill={tipo === 'lleno' ? l.color : 'var(--surface-inverse)'} />;
          })}
        </g>)}
        {marca !== undefined && <line x1={x(marca)} x2={x(marca)} y1={arriba} y2={H-abajo} stroke="var(--brand)" strokeDasharray="4 4" opacity=".6" />}
        {marcar && marcar.x <= maxX && <g>
          <circle cx={x(marcar.x)} cy={y(marcar.y)} r="8" fill={lineas[0]?.color} opacity=".26" />
          <circle cx={x(marcar.x)} cy={y(marcar.y)} r="3.9" stroke="var(--surface-inverse)" fill={lineas[0]?.color} />
        </g>}
      </svg>
      {mostrar !== null && selector !== null && <div className="grafica-tooltip" style={{ left: `${Math.min(79, Math.max(10, 100 * x(mostrar) / W))}%` }}>
        <strong>{formatear(mostrar, unidadX === 'h' ? 1 : 0)} {unidadX}</strong>
        {visible.map(l => {
          const cercano = valorCercano(l.datos, mostrar);
          return cercano && <span key={l.etiqueta}><i style={{ background: l.color }} />{l.etiqueta} <b>{(l.formato ?? formatoY)(cercano.y)}</b></span>;
        })}
      </div>}
    </div>
    <div className="leyenda leyenda-grafica">
      {lineas.map(l => <span key={l.etiqueta}><i style={{ background: l.color }} />{l.etiqueta}</span>)}{extra}
    </div>
  </div>;
}

export function GraficaCalidad({ corrida, limite, tiempo, cambiar }: { corrida: ResultadoCorrida; limite: number; tiempo: number; cambiar: (t: number) => void }) {
  const { serie, inicio_disrupcion_h: inicio, duracion_disrupcion_h: duracion, indicadores, config } = corrida;
  const puntos = [...serie.filter(p => p.t_h < limite), puntoEn(serie, limite)];
  const decision = indicadores.t_decision_h;
  return <GraficaLineas etiqueta="Calidad observada y estimada al arribo" maxX={limite} altura={154}
    cursor={tiempo} alMover={cambiar} formatoY={v => fraccion(v / 100).replace(',0', '')}
    ejesY={[0,25,50,75,100]} ejesX={Array.from({ length: 7 }, (_, i) => limite / 6 * i)}
    marcar={decision === null ? undefined : { x: decision, y: puntoEn(serie, decision).q * 100 }}
    umbrales={[{ y: 75, texto: 'Qd' }, { y: 70, texto: 'Qmín,E' }, { y: 50, texto: 'Qmín,D' }]}
    banda={inicio === null || duracion === null ? undefined : { desde: inicio, hasta: inicio + duracion, color: `var(--${config.escenario.toLowerCase()})` }}
    lineas={[
      { etiqueta: `Q(t) · ${config.estrategia}`, color: colorEstrategia(config.estrategia), patron: patronEstrategia[config.estrategia],
        datos: puntos.map(p => ({ x: p.t_h, y: p.q * 100 })), area: true },
      { etiqueta: 'Q estimada', color: 'var(--threshold)', patron: '4 4', datos: puntos.map(p => ({ x: p.t_h, y: p.q_est * 100 })) },
    ]} />;
}

export function Inventario({ punto }: { punto: PuntoSerie }) {
  const valores = [
    ['inventario', 'En tránsito', punto.inventario_kg],
    ['entregado', 'Entregado', punto.entregado_kg],
    ['rescatado', 'Rescatado', punto.rescatado_kg],
    ['perdido', 'Perdido', punto.perdido_kg],
  ] as const;
  const total = Math.max(1, valores.reduce((n, [, , v]) => n + v, 0));
  return <>
    <div className="barra-inventario" role="img" aria-label={valores.map(([, nombre, v]) => `${nombre} ${fraccion(v/total)}`).join(', ')}>
      {valores.filter(([, , v]) => v > 0).map(([id, nombre, v]) => <span key={id} title={`${nombre} · ${formatear(v, 0)} kg`}
        style={{ width: fraccionCSS(v/total), background: `var(--${id})` }} />)}
    </div>
    <div className="leyenda leyenda-inventario">{valores.map(([id, nombre, v]) => <span key={id}>
      <i style={{ background: `var(--${id})` }} />{nombre}<b>{fraccion(v/total)}</b>
    </span>)}</div>
  </>;
}
const fraccionCSS = (n: number) => `${100*n}%`;

export function TextoHora({ t }: { t: number }) { return <span className="mono">{horas(t)}</span>; }
