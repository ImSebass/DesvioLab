import { useState } from 'react';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import { obtenerParametros } from '../api/datos';
import { Dialogo } from '../components/Shell';
import { BotonIcono, Carga, Encabezado, ErrorDatos, Producto, Tarjeta, Vacio, useDatos } from '../components/ui';
import { formatear } from '../dominio';
import { resolver } from '../rutas';

// Qué es cada figura frente al simulador (DL-16): se distingue lo que corre de lo que solo ilustra.
type Procedencia = 'propuesta' | 'ilustrativo';
type Figura = { titulo: string; archivo: string; texto: string; procedencia: Procedencia; respaldo?: string; notaRespaldo?: string };

const PROCEDENCIA: Record<Procedencia, { etiqueta: string; detalle: string }> = {
  propuesta: { etiqueta: 'Figura conceptual de la propuesta', detalle: 'El simulador implementa sus relaciones en sim_core.' },
  ilustrativo: { etiqueta: 'Esquema ilustrativo, no ejecutado', detalle: 'No produce resultados: los datos del sitio salen del simulador en Python.' },
};

function Procedencia({ tipo }: { tipo: Procedencia | 'ejecutado' }) {
  const texto = tipo === 'ejecutado' ? 'Ejecutado en el simulador' : PROCEDENCIA[tipo].etiqueta;
  return <span className={`procedencia procedencia--${tipo}`}>{texto}</span>;
}

const figuras: Figura[] = [
  { titulo: 'Diagrama causal', archivo: '/img/diagrama_causal.png', texto: 'Bucles de degradación, alerta y desvío del lote.', procedencia: 'propuesta' },
  { titulo: 'Diagrama de Forrester', archivo: '/img/forrester.png', texto: 'Niveles y flujos del inventario, la calidad y el movimiento.', procedencia: 'propuesta' },
  { titulo: 'Diagrama de bloques', archivo: '/img/diagrama_bloques_simulink.png',
    texto: 'Subsistemas del modelo en Simulink: perturbaciones, Arrhenius, calidad, movimiento, decisión, inventario, co-flujos e indicadores.', procedencia: 'ilustrativo',
    respaldo: '/img/diagrama_bloques_esquema.png',
    notaRespaldo: 'Se muestra el esquema equivalente en PNG. El modelo de Simulink (scripts/simulink/construir_diagrama_desviolab.m) está escrito pero no se ha ejecutado en MATLAB.' },
];

/** Imagen de una figura; si falta el archivo (p. ej., el PNG de Simulink aún no generado), usa su respaldo. */
function ImagenFigura({ figura, alCambiar }: { figura: Figura; alCambiar?: (respaldo: boolean) => void }) {
  const [respaldo, setRespaldo] = useState(false);
  return <img src={resolver(respaldo && figura.respaldo ? figura.respaldo : figura.archivo)} alt={figura.texto}
    onError={() => { if (figura.respaldo && !respaldo) { setRespaldo(true); alCambiar?.(true); } }} />;
}

const ecuaciones = [
  { titulo: 'Calidad y temperatura', nota: 'Cinética de primer orden. La temperatura de Arrhenius se expresa en kelvin.', codigo: [
    String.raw`\frac{dQ}{dt}=-k(T)Q(t)\tag{1}`,
    String.raw`k(T)=k_{\mathrm{ref}}\exp\!\left[\frac{E_a}{R_g}\left(\frac{1}{T_{\mathrm{ref}}}-\frac{1}{T}\right)\right]\tag{2}`,
  ] },
  { titulo: 'Inventario y descargue', nota: 'Los flujos dependen de la llegada, la decisión enclavada δ y el rechazo enclavado φ.', codigo: [
    String.raw`\dot I=-(F_E+F_D+F_W),\quad \dot E=F_E,\quad \dot R=F_D,\quad \dot W=F_W\tag{3}`,
    String.raw`F_E=(1-\delta)(1-\phi)a_E\frac{I}{\tau_u}\tag{4}`,
    String.raw`F_D=\delta(1-\phi)a_D\frac{I}{\tau_u}\tag{5}`,
    String.raw`F_W=\phi\frac{I}{\tau_W}\tag{6}`,
  ] },
  { titulo: 'Calidad estimada al arribo', nota: 'Con tramo pendiente y capacidad cero, el tiempo restante es infinito y la calidad estimada miope es cero. E3 puede incorporar un reporte de vía.', codigo: [
    String.raw`d_{\mathrm{pre}}=\max(L_P-X,0),\quad d_{\mathrm{post}}=\max(L-\max(X,L_P),0)`,
    String.raw`\tau_{\mathrm{rem}}=\begin{cases}0 & a_E=1\ \text{o}\ X\ge L\\ d_{\mathrm{pre}}/v_0 & d_{\mathrm{post}}=0\\ +\infty & c(t)\le 10^{-9}\\ d_{\mathrm{pre}}/v_0+d_{\mathrm{post}}/(v_0 c(t)) & \text{en otro caso}\end{cases}`,
    String.raw`Q_{\mathrm{est}}(t)=Q(t)\exp[-k(T)\tau_{\mathrm{rem}}(t)]\tag{7'}`,
  ] },
  { titulo: 'Índice de resiliencia', nota: 'Promedio temporal del valor conservado, con precio relativo α = 0,70 en el mercado secundario.', codigo: [
    String.raw`IR=\frac{1}{t_f-t_0}\int_{t_0}^{t_f}\frac{P(t)}{P_0}\,dt\tag{8}`,
    String.raw`P(t)=p_{\mathrm{dest}}\,I(t)Q(t)+S_E(t)+\alpha S_R(t),\qquad P_0=I_0Q_0`,
  ] },
  { titulo: 'Movimiento y desvío', nota: 'Cúcuta es el km 0, Pamplona el km 80 y Bucaramanga el km 200. Solo el tramo posterior a Pamplona recibe la disrupción vial.', codigo: [
    String.raw`\dot X=(1-\delta)(1-a_E)v_0 c_{\mathrm{ef}},\qquad c_{\mathrm{ef}}=\begin{cases}1 & X<L_P\\ c(t) & X\ge L_P\end{cases}\tag{9}`,
    String.raw`\dot Y=\delta(1-a_D)v_0,\qquad a_D=1\ \text{si}\ Y\ge |X(t_\delta)-L_P|\tag{10}`,
  ] },
  { titulo: 'Calidad acumulada', nota: 'Cada salida aprovechada acumula su masa multiplicada por la calidad del lote.', codigo: [
    String.raw`\dot S_E=F_E Q,\qquad \dot S_R=F_D Q\tag{11}`,
  ] },
  { titulo: 'Confianza del operador', nota: 'Aₙ = 1 si la recomendación del viaje n era la mejor con la información disponible al recomendar (reporte de vía y cinética nominal, con su incertidumbre). La confianza se usa como probabilidad de aceptación.', codigo: [
    String.raw`C_{n+1}=C_n+\lambda(A_n-C_n),\qquad \lambda=1-e^{-1/\tau_C},\qquad p_{\mathrm{acep}}=C_n\tag{12}`,
  ] },
];

export default function Modelo() {
  const [ampliada, setAmpliada] = useState<Figura>();
  const [enRespaldo, setEnRespaldo] = useState<Record<string, boolean>>({});
  const { datos, error, reintentar, cargando } = useDatos(obtenerParametros, 'parametros');
  return <div className="modelo">
    <Encabezado titulo="Modelo de simulación" subtitulo="Dinámica de sistemas y decisiones de desvío para productos perecederos" />
    <div className="modelo-figuras">{figuras.map(figura => <Tarjeta key={figura.archivo} titulo={figura.titulo}
      accion={<BotonIcono icono="expandir" etiqueta={`Ampliar ${figura.titulo.toLowerCase()}`} onClick={() => setAmpliada(figura)} />}>
      <button className="figura-modelo" onClick={() => setAmpliada(figura)} aria-label={`Ver ${figura.titulo.toLowerCase()} en detalle`}>
        <ImagenFigura figura={figura} alCambiar={r => setEnRespaldo(e => ({ ...e, [figura.archivo]: r }))} /></button>
      <Procedencia tipo={figura.procedencia} />
      <p className="muted">{figura.texto} {PROCEDENCIA[figura.procedencia].detalle}{enRespaldo[figura.archivo] && figura.notaRespaldo ? ` ${figura.notaRespaldo}` : ''}</p>
    </Tarjeta>)}</div>
    {ampliada && <Dialogo titulo={ampliada.titulo} cerrar={() => setAmpliada(undefined)} className="figura-dialogo">
      <ImagenFigura figura={ampliada} /></Dialogo>}
    <Tarjeta titulo={<>Parámetros por producto <Procedencia tipo="ejecutado" /></>} className="modelo-parametros">
      {cargando ? <Carga /> : error ? <ErrorDatos error={error} reintentar={reintentar} /> : !datos?.datos.length
        ? <Vacio titulo="Sin parámetros disponibles" detalle="Reintenta la consulta de productos." accion={<button className="boton" onClick={reintentar}>Reintentar</button>} /> :
        <table><thead><tr>{['Producto', 'Eₐ (kJ/mol)', 'k ref (h⁻¹)', 'Vida útil a 4 °C (días)', 'Fuente'].map(t => <th key={t} scope="col">{t}</th>)}</tr></thead>
          <tbody>{datos.datos.map(p => <tr key={p.producto}><td data-etiqueta="Producto"><Producto producto={p.producto} /></td>
            <td data-etiqueta="Eₐ (kJ/mol)">{formatear(p.ea_kj_mol)}</td><td data-etiqueta="k ref (h⁻¹)" className="mono">{formatear(p.k_ref_h,5)}</td>
            <td data-etiqueta="Vida útil (días)">{formatear(p.vida_util_4c_d)}</td><td data-etiqueta="Fuente">{p.fuente}</td></tr>)}</tbody></table>}
    </Tarjeta>
    <div className="modelo-subtitulo"><h2>Ecuaciones del modelo</h2><Procedencia tipo="ejecutado" />
      <p className="muted">Son las ecuaciones que integra sim_core (RK4, dt = 0,25 h, eventos por bisección), con la numeración de la propuesta. La (7') es la forma sin división por cero de la (7).</p></div>
    <div className="modelo-ecuaciones">{ecuaciones.map(eq => <Tarjeta titulo={eq.titulo} key={eq.titulo}>
      <p className="muted">{eq.nota}</p>{eq.codigo.map(codigo =>
        <div key={codigo} className="ecuacion" dangerouslySetInnerHTML={{ __html: katex.renderToString(codigo, { displayMode: true, throwOnError: true }) }} />)}
    </Tarjeta>)}</div>
  </div>;
}
