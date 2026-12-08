import { useState } from 'react';
import { etiquetaFuente, obtenerCorridas, type Fuente } from '../api/datos';
import { detalleEscenario, formatear, nombresEscenario, nombresEstrategia, nombresProducto, pct, signo } from '../dominio';
import type { PuntoSerie, ResultadoCorrida } from '../types/contracts';
import { GraficaCalidad, Inventario } from '../components/Graficas';
import { Kilometraje } from '../components/Kilometraje';
import { MapaCorredor } from '../components/MapaCorredor';
import { Enlace, type Navegar } from '../components/Shell';
import { TablaCorridas } from '../components/TablaCorridas';
import { Encabezado, Escenario, Icono, Kpi, Tarjeta, useDatos } from '../components/ui';

export function Panel({ corrida, punto, navegar, cambiarTiempo, abrirConfig, revision, origen }: {
  corrida: ResultadoCorrida; punto: PuntoSerie; navegar: Navegar; cambiarTiempo: (t: number) => void;
  abrirConfig: () => void; revision: number; origen: Fuente<ResultadoCorrida>['origen'];
}) {
  const [rango, setRango] = useState<number>();
  const [detalleInventario, setDetalleInventario] = useState(false);
  const ind = corrida.indicadores;
  const { producto, escenario, estrategia, tf_h } = corrida.config;
  const referencia = useDatos(() => obtenerCorridas({ producto, escenario, estrategia: 'E1' }), `${producto}-${escenario}-${revision}`).datos?.datos;
  const comparativa = referencia?.find(r => r.replica === corrida.config.replica);
  const delta = comparativa && estrategia !== 'E1' ? ind.valor_recuperado_pct - comparativa.valor_recuperado_pct : null;
  const rangoVisible = Math.min(rango ?? tf_h, tf_h);
  return <>
    <Encabezado titulo="Panel de simulación" subtitulo={`${nombresProducto[producto]} en ${nombresEscenario[escenario].toLowerCase()}, estrategia ${estrategia} (${nombresEstrategia[estrategia].toLowerCase()}), réplica ${corrida.config.replica}`}>
      <span className="chip etiqueta-fuente"><i />{etiquetaFuente[origen]}</span>
      <Enlace className="boton" ruta={`/seguimiento/${corrida.run_id}`} navegar={navegar}>
        <Icono nombre="mapa" tamano={16} /> Seguir lote
      </Enlace>
    </Encabezado>
    <Kilometraje corrida={corrida} punto={punto} />
    <div className="panel-grid">
      <div className="panel-izq">
        <div className="panel-kpis">
          <Kpi etiqueta="Valor recuperado" valor={formatear(ind.valor_recuperado_pct)} unidad="%" icono="valor" invertido
            detalle={delta === null ? 'Indicador principal' : <span className={delta >= 0 ? 'positivo' : 'negativo'}>{signo(delta)} pp vs. E1</span>} />
          <Kpi etiqueta="Desperdicio" valor={formatear(ind.desperdicio_pct)} unidad="%" icono="caja" tono="var(--perdido)"
            detalle={`${pct(ind.inventario_aprovechado_pct)} aprovechado`} />
          <Kpi etiqueta="Resiliencia (IR)" valor={formatear(ind.indice_resiliencia, 2)} icono="escudo" tono="var(--entregado)"
            detalle="Índice de resiliencia" />
          <Kpi etiqueta="Pérdida de calidad" valor={formatear(ind.perdida_calidad_pp)} unidad="pp" icono="gota" tono="var(--brand-2)"
            detalle="Desde el despacho" />
        </div>
        <Tarjeta titulo="Estado del inventario" className="tarjeta-inventario" accion={<button type="button" className="boton-icono" title="Ver inventario en kilogramos"
          aria-label="Ver inventario en kilogramos" aria-expanded={detalleInventario} onClick={() => setDetalleInventario(!detalleInventario)}>
          <Icono nombre="puntos" /></button>}>
          <Inventario punto={punto} />
          {detalleInventario && <p className="detalle-inventario">{formatear(punto.inventario_kg, 0)} kg en tránsito, {formatear(punto.entregado_kg, 0)} kg entregados, {formatear(punto.rescatado_kg, 0)} kg rescatados y {formatear(punto.perdido_kg, 0)} kg perdidos</p>}
        </Tarjeta>
        <Tarjeta titulo="Calidad Q(t)" className="tarjeta-calidad" accion={<label className="select-simple">
          <span className="sr">Horizonte de la gráfica</span><select value={rangoVisible} onChange={e => setRango(Number(e.target.value))}>
            {[12,24,48,tf_h].filter((v, i, lista) => v <= tf_h && lista.indexOf(v) === i).map(t => <option key={t} value={t}>{t} h</option>)}
          </select><Icono nombre="chevron" tamano={13} /></label>}>
          <GraficaCalidad corrida={corrida} limite={rangoVisible} tiempo={punto.t_h} cambiar={cambiarTiempo} />
        </Tarjeta>
        <section className="tarjeta tarjeta-escenario">
          <div className="escenario-encabezado"><span className="cuadro-icono"><Icono nombre={escenario === 'D4' ? 'termometro' : 'alerta'} /></span>
            <span>Escenario activo</span><button className="boton" onClick={abrirConfig}>Cambiar <Icono nombre="flecha" tamano={14} /></button></div>
          <h2>{escenario}: {nombresEscenario[escenario]}</h2><p>{detalleEscenario[escenario]}</p>
        </section>
      </div>
      <div className="panel-der">
        <Tarjeta className="tarjeta-mapa" titulo="Corredor logístico" accion={<Escenario escenario={escenario} largo />}>
          <MapaCorredor corrida={corrida} punto={punto} />
          <div className="mapa-pie leyenda"><span><i className="normal" />Operación normal</span><span><i className="disrupcion" />Disrupción</span>
            <span><i className="desvio" />Desvío a Pamplona</span><span className="tiempo-mapa"><Icono nombre="reloj" tamano={14} />{formatear(punto.t_h)} h</span></div>
        </Tarjeta>
        <TablaCorridas navegar={navegar} actual={corrida.run_id} revision={revision} />
      </div>
    </div>
  </>;
}
