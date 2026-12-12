import { useState } from 'react';
import { obtenerCorridas, type Filtros } from '../api/datos';
import { nombresEscenario, nombresProducto, pct } from '../dominio';
import { ESTRATEGIAS, type EstrategiaId, type ResumenCorrida } from '../types/contracts';
import { Enlace, type Navegar } from './Shell';
import { BotonIcono, Carga, ErrorDatos, Escenario, Estado, Estrategia, Icono, Producto, Tarjeta, Vacio, useDatos } from './ui';

export function buscarCorrida(r: ResumenCorrida, termino: string) {
  const normalizar = (s: string) => s.normalize('NFD').replace(/\p{Diacritic}/gu, '').toLowerCase().trim();
  return normalizar(`${r.run_id} ${nombresProducto[r.producto]} ${r.escenario} ${nombresEscenario[r.escenario]} ${r.estrategia}`).includes(normalizar(termino));
}

export function TablaCorridas({ navegar, actual, revision, filtros = {}, busqueda = '', soloTodas = false }: {
  navegar: Navegar; actual: string; revision: number; filtros?: Filtros; busqueda?: string; soloTodas?: boolean;
}) {
  const [estrategia, setEstrategia] = useState<EstrategiaId | undefined>();
  const [pagina, setPagina] = useState(0);
  const consulta = { ...filtros, estrategia: estrategia ?? filtros.estrategia };
  const { datos, cargando, error, reintentar } = useDatos(() => obtenerCorridas(consulta), JSON.stringify([revision, consulta]));
  const resultados = [...(datos?.datos ?? [])].filter(r => buscarCorrida(r, busqueda)).sort((a, b) =>
    Number(b.run_id === actual) - Number(a.run_id === actual) || a.producto.localeCompare(b.producto, 'es-CO') ||
    Number(b.escenario === 'D3') - Number(a.escenario === 'D3') || a.run_id.localeCompare(b.run_id, 'es-CO'));
  const porPagina = soloTodas ? 8 : 5;
  const maximo = Math.max(0, Math.ceil(resultados.length / porPagina) - 1);
  const visible = Math.min(pagina, maximo);
  return <Tarjeta className="tabla-corridas" titulo="Corridas" accion={!soloTodas && <div className="segmentado filtro-estrategia" role="group" aria-label="Filtrar corridas por estrategia">
    <button aria-pressed={!estrategia} onClick={() => { setEstrategia(undefined); setPagina(0); }}>Todas</button>
    {ESTRATEGIAS.map(e => <button key={e} aria-pressed={estrategia === e} onClick={() => { setEstrategia(e); setPagina(0); }}>{e}</button>)}
  </div>}>
    {cargando ? <Carga /> : error ? <ErrorDatos error={error} reintentar={reintentar} /> : !resultados.length
      ? <Vacio titulo="Sin corridas para estos filtros" detalle="Cambia los filtros o simula otra configuración."
          accion={estrategia && <button className="boton" onClick={() => setEstrategia(undefined)}>Ver todas</button>} />
      : <>
        <table>
          <thead><tr>{['ID de corrida', 'Producto', 'Escenario', 'Estrategia', 'Valor rec.', 'Desperdicio', 'Estado'].map(t => <th key={t} scope="col">{t}</th>)}</tr></thead>
          <tbody>{resultados.slice(visible * porPagina, (visible + 1) * porPagina).map(r => {
            const ruta = `/seguimiento/${encodeURIComponent(r.run_id)}`;
            return <tr key={r.run_id} onClick={evento => { if (!(evento.target as Element).closest('a')) navegar(ruta); }}
              className={r.run_id === actual ? 'corrida-actual' : ''}>
              <td data-etiqueta="ID"><Enlace ruta={ruta} navegar={navegar} className="mono"
                title={r.run_id}><span>{r.run_id}</span><Icono nombre="externa" tamano={12} /></Enlace></td>
              <td data-etiqueta="Producto"><Producto producto={r.producto} /></td>
              <td data-etiqueta="Escenario"><Escenario escenario={r.escenario} /></td>
              <td data-etiqueta="Estrategia"><Estrategia estrategia={r.estrategia} /></td>
              <td data-etiqueta="Valor rec.">{pct(r.valor_recuperado_pct)}</td>
              <td data-etiqueta="Desperdicio">{pct(r.desperdicio_pct)}</td>
              <td data-etiqueta="Estado"><Estado estado={r.estado} /></td>
            </tr>;
          })}</tbody>
        </table>
        <div className="tabla-pie"><span>{visible * porPagina + 1}–{Math.min((visible + 1) * porPagina, resultados.length)} de {resultados.length} corridas</span>
          <div><BotonIcono icono="anterior" etiqueta="Página anterior" disabled={visible === 0} onClick={() => setPagina(visible - 1)} />
            <BotonIcono icono="siguiente" etiqueta="Página siguiente" disabled={visible === maximo} onClick={() => setPagina(visible + 1)} /></div>
        </div>
      </>}
  </Tarjeta>;
}
