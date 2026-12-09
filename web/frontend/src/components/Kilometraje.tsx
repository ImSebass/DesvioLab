import { L_KM, L_P_KM, Q_D, Q_MIN_E, estadoEn, formatear, horas, kmActual, nombresEscenario, nombresEstado, pct } from '../dominio';
import type { PuntoSerie, ResultadoCorrida } from '../types/contracts';

// Geometría del esquema lineal: km 0 → 200 sobre el ancho útil del lienzo (DL-16, elemento central del diseño)
const ANCHO = 1000, IZQ = 46, DER = 954, Y_VIA = 96;
const xKm = (km: number) => IZQ + (Math.min(L_KM, Math.max(0, km)) / L_KM) * (DER - IZQ);
// Mojones cada 20 km derivados de L_KM (catálogo generado desde params.py; auditoría rc.3, RC3-07)
const MOJONES = Array.from({ length: Math.floor(L_KM / 20) + 1 }, (_, i) => i * 20);

/**
 * Kilometraje del corredor: la vía como un esquema lineal con mojones cada 20 km, el tramo expuesto a la
 * disrupción (Pamplona–Bucaramanga), el camión en su kilómetro y, sobre él, la lectura de calidad.
 * Es un esquema (distancias a escala, sin geografía); el mapa aproximado está en el panel del corredor.
 */
export function Kilometraje({ corrida, punto }: { corrida: ResultadoCorrida; punto: PuntoSerie }) {
  const km = kmActual(punto);
  const estado = estadoEn(corrida, punto);
  const escenario = corrida.config.escenario;
  const vial = escenario !== 'D0' && escenario !== 'D4';
  const disrupcionActiva = vial ? punto.c < 1 : escenario === 'D4' && punto.temp_c > 4.05;
  const desviado = punto.delta === 1;
  const q = punto.q, qEst = punto.q_est;
  const bajoUmbral = !desviado && qEst < Q_D;
  const xCamion = xKm(km);
  const placaIzquierda = xCamion > ANCHO - 210;
  const descripcion = `Kilómetro ${formatear(km, 0)} de ${L_KM}. ${nombresEstado[estado]}. Calidad ${pct(100 * q)}` +
    (desviado ? '. Desviado a Pamplona.' : `; estimada al llegar a Bucaramanga ${pct(100 * qEst)}.`) +
    (disrupcionActiva ? ` ${nombresEscenario[escenario]} en curso.` : '');
  return <section className="kilometraje" aria-label="Posición del lote en el corredor">
    <div className="km-lectura">
      <div className="km-hito">
        <span className="km-hito-placa">km</span>
        <strong>{formatear(km, 0)}</strong>
        <span className="muted">de {L_KM}</span>
      </div>
      <dl className="km-cifras">
        <div><dt>Calidad ahora</dt><dd>{pct(100 * q)}</dd></div>
        <div className={bajoUmbral ? 'km-riesgo' : ''}>
          <dt>{desviado ? 'Destino' : 'Estimada al llegar'}</dt>
          <dd>{desviado ? 'Pamplona' : pct(100 * qEst)}</dd>
        </div>
        <div><dt>Hora de viaje</dt><dd>{horas(Math.round(punto.t_h * 10) / 10)}</dd></div>
        <div><dt>Estado</dt><dd className={`km-estado estado--${estado}`}>{nombresEstado[estado]}</dd></div>
      </dl>
    </div>
    <svg viewBox={`0 0 ${ANCHO} 150`} className="km-lienzo" role="img" aria-label={descripcion}>
      <defs>
        <pattern id="km-rayado" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
          <rect width="10" height="10" fill="var(--senal)" /><rect width="5" height="10" fill="var(--senal-tinta)" opacity=".85" />
        </pattern>
      </defs>
      {/* Tramo expuesto: solo Pamplona–Bucaramanga recibe disrupciones viales (CLAUDE.md §2) */}
      <rect x={xKm(L_P_KM)} y={Y_VIA - 15} width={xKm(L_KM) - xKm(L_P_KM)} height="30" rx="3"
        className={`km-expuesto ${vial && disrupcionActiva ? 'activo' : ''}`} fill={vial && disrupcionActiva ? 'url(#km-rayado)' : undefined} />
      <line x1={IZQ} x2={DER} y1={Y_VIA} y2={Y_VIA} className="km-via" />
      <line x1={IZQ} x2={DER} y1={Y_VIA} y2={Y_VIA} className="km-eje" />
      {/* Recorrido hecho */}
      {!desviado && <line x1={IZQ} x2={xCamion} y1={Y_VIA} y2={Y_VIA} className="km-hecho" />}
      {desviado && <>
        <line x1={IZQ} x2={xKm(punto.x_km)} y1={Y_VIA} y2={Y_VIA} className="km-hecho" />
        <line x1={xKm(punto.x_km)} x2={xCamion} y1={Y_VIA} y2={Y_VIA} className="km-desvio" />
      </>}
      {MOJONES.map(m => <g key={m} className="km-mojon">
        <line x1={xKm(m)} x2={xKm(m)} y1={Y_VIA + 18} y2={Y_VIA + 25} />
        {m % 40 === 0 && m !== 0 && m !== L_P_KM && m !== L_KM && <text x={xKm(m)} y={Y_VIA + 40} textAnchor="middle">km {m}</text>}
      </g>)}
      {[{ km: 0, nombre: 'Cúcuta', detalle: 'despacho', clase: 'origen' },
        { km: L_P_KM, nombre: 'Pamplona', detalle: 'mayorista, α = 0,70', clase: 'alterno' },
        { km: L_KM, nombre: 'Bucaramanga', detalle: 'comprador principal', clase: 'destino' }].map(c =>
        <g key={c.nombre} className={`km-ciudad ${c.clase}`} transform={`translate(${xKm(c.km)} ${Y_VIA})`}>
          <rect x="-6" y="-6" width="12" height="12" rx="2" />
          <text y="44" textAnchor={c.km === 0 ? 'start' : c.km === L_KM ? 'end' : 'middle'} x={c.km === 0 ? -6 : c.km === L_KM ? 6 : 0}>
            <tspan className="km-ciudad-nombre">{c.nombre}</tspan>
            <tspan x={c.km === 0 ? -6 : c.km === L_KM ? 6 : 0} dy="16" className="km-ciudad-detalle">km {c.km}, {c.detalle}</tspan>
          </text>
        </g>)}
      {/* Camión y su placa de calidad */}
      <g className={`km-camion ${desviado ? 'desviado' : ''} ${bajoUmbral ? 'riesgo' : ''}`} transform={`translate(${xCamion} ${Y_VIA})`}
       >
        <line y1="-12" y2="-34" className="km-mastil" />
        <g transform={`translate(${placaIzquierda ? -196 : 0} -82)`}>
          <rect width="196" height="48" rx="4" className="km-placa" />
          <text x="11" y="19" className="km-placa-etiqueta">{desviado ? 'Q, rumbo a Pamplona' : 'Q ahora / al llegar'}</text>
          <text x="11" y="40" className="km-placa-valor">
            {desviado ? pct(100 * q) : `${formatear(100 * q)} / ${formatear(100 * qEst)} %`}
          </text>
        </g>
        <circle r="11" className="km-camion-marca" />
        <path d={desviado ? 'M4 -4 L-3 0 L4 4' : 'M-3 -4 L4 0 L-3 4'} className="km-camion-flecha" />
      </g>
    </svg>
    <p className="km-pie">
      <span><i className="km-ley-expuesto" />Tramo expuesto a disrupciones viales</span>
      <span><i className="km-ley-hecho" />Recorrido</span>
      <span><i className="km-ley-desvio" />Regreso a Pamplona</span>
      <span className="muted">Umbrales: alerta {pct(100 * Q_D)}, aceptación en Bucaramanga {pct(100 * Q_MIN_E)}</span>
    </p>
  </section>;
}
