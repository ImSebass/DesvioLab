import { useEffect, useRef, useState, type FormEvent } from 'react';
import { obtenerCorridas, obtenerExperimento, obtenerTelemetria, preguntarSala, registrarDecision, SesionExpirada, sesionVigente, type Fuente } from '../api/datos';
import { buscarCorrida } from '../components/TablaCorridas';
import { Barra, BotonIcono, Carga, ErrorDatos, Icono, Vacio, useDatos } from '../components/ui';
import { Enlace, type Navegar } from '../components/Shell';
import { ALPHA, L_P_KM, Q_D, Q_MIN_D, Q_MIN_E, baseConfig, decimalesEs, textoRechazo, destinoAccion, formatear, fraccion, horas, nombresEscenario, nombresProducto, pct, pctEntero, puntoEn, textoVida, vidaRemanente } from '../dominio';
import { ESCENARIOS, PRODUCTOS, type ConfigCorrida, type DecisionOperador, type EscenarioId, type MensajeTelemetria, type ProductoId, type RecomendacionAgente, type ResultadoCorrida } from '../types/contracts';

// Mismo tope que el servidor (sim_core/asistente.py, MAX_CARACTERES_PREGUNTA)
const MAX_CARACTERES_PREGUNTA = 500;
/** CL-13: los saltos de línea de la respuesta separan párrafos (la hoja de estilos no conserva \n). */
export function parrafos(texto: string): string[] {
  const partes = texto.split(/\n\s*\n/).map(p => p.replace(/\s*\n\s*/g, ' ').trim()).filter(Boolean);
  return partes.length ? partes : [texto];
}
/**
 * CL-AUD-06: el asistente con IA cita cada dato con su ruta en el contexto, p. ej.
 * «[estado_actual.q]». La cita se valida en el servidor (CL-IA-05) pero ensucia la
 * lectura: se quita del texto visible y se conserva en un desplegable «Datos citados».
 */
const PATRON_CITA = /\s*\[([A-Za-z_][A-Za-z0-9_]*(?:\[[^\]\n]*\])*(?:\.[A-Za-z_][A-Za-z0-9_]*(?:\[[^\]\n]*\])*)*)\]/g;
export function separarCitas(texto: string): { texto: string; citas: string[] } {
  const citas: string[] = [];
  const limpio = texto.replace(PATRON_CITA, (cita, ruta: string) => {
    if (!ruta.includes('.') && !ruta.includes('_')) return cita;
    if (!citas.includes(ruta)) citas.push(ruta);
    return '';
  });
  return { texto: limpio, citas };
}
const sugerencias = ['Simular D3 con fresa', '¿Por qué desviar?', 'Comparar E2 vs E3', 'Explicar el umbral Q_d'];
// T-47: 'ia' = respuesta del asistente con LLM; 'plantilla' = respuesta predefinida (modo sin IA)
type Mensaje = { usuario: string; respuesta: string; telemetria?: MensajeTelemetria[]; modo?: 'ia' | 'plantilla'; modelo?: string | null; cache?: boolean; motivo?: string | null };
type Sesion = {
  id: number; lote: string; contexto: string; mensajes: Mensaje[]; iniciada?: number;
};

export function Sala({ corrida, loteSolicitado, origen, decisionesInteractivas, contexto, productoContexto, navegar, simular, cambiarCorrida, revision }: {
  corrida: ResultadoCorrida; loteSolicitado: string; origen: Fuente<ResultadoCorrida>['origen']; decisionesInteractivas: DecisionOperador[];
  contexto: string; productoContexto: ProductoId; navegar: Navegar;
  simular: (config: ConfigCorrida) => Promise<Fuente<ResultadoCorrida>>;
  cambiarCorrida: (corrida: ResultadoCorrida, decision: DecisionOperador) => void; revision: number;
}) {
  const [sesiones, setSesiones] = useState<Sesion[]>([{ id: 1, lote: loteSolicitado, contexto, mensajes: [] }]);
  const [activo, setActivo] = useState(1);
  const [busqueda, setBusqueda] = useState('');
  const [texto, setTexto] = useState('');
  const [adjunto, setAdjunto] = useState(false);
  const [ocupado, setOcupado] = useState(false);
  const decidiendo = useRef(false);
  const [error, setError] = useState('');
  const [reloj, setReloj] = useState(() => Date.now());
  const proxima = useRef(2);
  const final = useRef<HTMLDivElement>(null);
  const { datos, cargando, error: errorLista, reintentar } = useDatos(() => obtenerCorridas({ estrategia: 'E3' }), `sala-${revision}`);
  const sesion = sesiones.find(s => s.id === activo)!;
  const cargandoLote = sesion.lote !== corrida.run_id || corrida.run_id !== loteSolicitado;
  // T-12: la decisión humana k se aplica al ciclo de decisión k. Tras k decisiones humanas, el ciclo
  // pendiente es el que resolvió el operador simulado (corrida.decisiones[k]); su recomendación es la
  // emitida en su t_alerta_h. Si no quedan ciclos, se muestra la última decisión humana.
  const activa = !cargandoLote && sesion.iniciada !== undefined;
  const k = decisionesInteractivas.length;
  const ciclo = activa ? corrida.decisiones[k] : undefined;
  const ultimaHumana = activa ? decisionesInteractivas.at(-1) : undefined;
  const recDe = (t: number) => corrida.recomendaciones.findLast(r => r.t_h !== null && Math.abs(r.t_h - t) < 1e-3);
  const rec = !activa ? undefined : ciclo ? recDe(ciclo.t_alerta_h) ?? corrida.recomendaciones[k]
    : ultimaHumana ? recDe(ultimaHumana.t_alerta_h) : corrida.recomendaciones[0];
  const instante = ciclo?.t_alerta_h ?? rec?.t_h ?? null;
  const puedeDecidir = origen === 'api' && ciclo !== undefined && rec !== undefined;
  // AG-H006: el cierre de KPIs finales y «Ver seguimiento» dependen de que exista ciclo pendiente
  // en servidor, incluso si la sesión expiró (401) mientras esperaba la decisión k.
  const cicloPendiente = origen === 'api' && corrida.config.estrategia === 'E3'
    && (cargandoLote || k < corrida.decisiones.length);
  // H-11: el escalamiento por cercanía solo aplica ANTES de llegar a Pamplona (X < L_P). La regla la
  // aplica el servidor; aquí solo se muestra (DL-07: el navegador no es la autoridad del escalamiento).
  const xActual = puntoEn(corrida.serie, instante ?? 0).x_km;
  const distancia = Math.abs(L_P_KM - xActual);
  const cercaPamplona = xActual < L_P_KM && L_P_KM - xActual <= 10;
  const minutos = sesion.iniciada === undefined ? 0 : Math.max(0, (reloj - sesion.iniciada)/1000);
  const restante = Math.max(0, Math.ceil(120 - minutos));
  const motivos = cercaPamplona ? 'a_menos_de_10km_pamplona' : restante === 0 ? 'sin_respuesta_2h' : null;
  const rol = motivos ? 'Supervisor' : 'Operador';
  const coincidencias = [...(datos?.datos ?? [])].sort((a,b) => Number(b.run_id === corrida.run_id) - Number(a.run_id === corrida.run_id) ||
    Number(b.escenario === 'D3') - Number(a.escenario === 'D3')).filter(r => buscarCorrida(r, busqueda));
  const sesionVisible = sesiones.filter(s => !busqueda || `sesión ${s.id} ${s.lote}`.toLowerCase().includes(busqueda.toLowerCase()));

  useEffect(() => {
    if (!puedeDecidir) return;
    setReloj(Date.now());
    const timer = window.setInterval(() => setReloj(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [puedeDecidir, sesion.iniciada]);
  useEffect(() => {
    if (sesion.mensajes.length) final.current?.scrollIntoView({ block: 'nearest', behavior: 'instant' });
  }, [sesion.mensajes.length]);
  useEffect(() => {
    if (sesion.lote === loteSolicitado) return;
    const coincidencia = sesiones.findLast(s => s.lote === loteSolicitado);
    if (coincidencia) seleccionar(coincidencia);
    else nueva(loteSolicitado);
  // Las selecciones internas actualizan la sesión antes de navegar.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loteSolicitado]);

  function actualizar(id: number, cambios: (s: Sesion) => Sesion) {
    setSesiones(lista => lista.map(s => s.id === id ? cambios(s) : s));
  }
  function nueva(lote = corrida.run_id) {
    const id = proxima.current++;
    setSesiones(lista => [...lista, { id, lote, contexto: '', mensajes: [] }]);
    setActivo(id); setTexto(''); setError(''); setAdjunto(false);
    if (lote !== loteSolicitado) navegar(`/sala?lote=${encodeURIComponent(lote)}`);
  }
  function seleccionar(s: Sesion) {
    setActivo(s.id); setError(''); setTexto(''); setAdjunto(false);
    if (s.lote !== loteSolicitado) navegar(`/sala?lote=${encodeURIComponent(s.lote)}`);
  }

  async function enviar(prompt: string) {
    const pregunta = prompt.trim();
    if (!pregunta || ocupado || cargandoLote) return;
    const id = activo;
    const conAdjunto = adjunto;
    setTexto(''); setAdjunto(false); setOcupado(true); setError('');
    let lote = corrida;
    let fuente = origen;
    try {
      const consulta = pregunta.toLowerCase();
      let respuesta: string;
      let recomendacion: RecomendacionAgente | undefined;
      const nuevaCorrida = /simular/.test(consulta) && /d[0-4]/.test(consulta);
      // T-47: con el simulador, el asistente responde con el contexto que el backend arma para el ciclo
      // pendiente (el backend lo limita a la alerta pendiente). H-10: sin ciclo pendiente (todos cerrados)
      // el contexto llega al final de la corrida, no se congela en la última alerta.
      // Sin simulador, respuestas predefinidas. La sesión la emite el servidor (DL-04).
      const pendiente = ciclo ?? (lote.run_id === corrida.run_id ? corrida.decisiones[k] : undefined);
      const sesionAntes = sesionVigente();
      const ia = !nuevaCorrida && fuente === 'api' ? await preguntarSala({
        // Antes de la primera respuesta el ciclo aún no está activo: se usa igualmente el pendiente (E2E)
        run_id: lote.run_id, t_h: pendiente ? pendiente.t_alerta_h : lote.config.tf_h, pregunta,
      }) : null;
      const modo: Mensaje['modo'] = nuevaCorrida ? undefined : ia?.fuente === 'llm' ? 'ia' : 'plantilla';
      if (nuevaCorrida) {
        const escenario = consulta.match(/d[0-4]/)![0].toUpperCase() as ConfigCorrida['escenario'];
        const producto = PRODUCTOS.find(p => consulta.includes(p)) ?? productoContexto;
        const resultado = await simular({ ...baseConfig, producto, escenario });
        lote = resultado.datos;
        fuente = resultado.origen;
        // CL-12: simular navega a ?lote=<nuevo>; la sesión toma el lote antes de cualquier otra espera
        // (p. ej., la telemetría). Si no, el efecto de loteSolicitado no la encontraba, abría otra sesión
        // vacía y la respuesta quedaba escrita en una sesión oculta.
        const nuevoLote = lote.run_id;
        actualizar(id, s => ({ ...s, lote: nuevoLote }));
        // T-55 (I2): con un ciclo por decidir, el participante no ve el resultado final del lote
        respuesta = fuente === 'api' && lote.decisiones.length > 0
          ? `Corrida ${lote.run_id} cargada. Tiene un ciclo de decisión pendiente; los indicadores finales se muestran cuando se cierran los ciclos.`
          : `Corrida ${fuente === 'exportado' ? 'exportada ' : ''}${lote.run_id} cargada. Valor recuperado de ${pct(lote.indicadores.valor_recuperado_pct)} e IR de ${formatear(lote.indicadores.indice_resiliencia, 2)}.`;
        recomendacion = lote.recomendaciones[0];
      } else if (ia) {
        respuesta = ia.respuesta;
        recomendacion = lote.recomendaciones[0];
      } else if (/umbral|q_d/.test(consulta)) {
        respuesta = `Q_d es el umbral de alerta del ${pctEntero(Q_D)}. El comprador de Bucaramanga acepta el lote desde el ${pctEntero(Q_MIN_E)} y Pamplona desde el ${pctEntero(Q_MIN_D)}. La alerta deja margen para decidir antes de llegar al mínimo de aceptación.`;
      } else if (/compar|e2.*e3/.test(consulta)) {
        const escenario = ESCENARIOS.includes(sesion.contexto as EscenarioId) ? sesion.contexto as EscenarioId : lote.config.escenario;
        const exp = await obtenerExperimento(sesion.contexto ? productoContexto : lote.config.producto);
        const dupla = (['E2', 'E3'] as const).map(e => exp.datos.celdas.find(c => c.escenario === escenario && c.estrategia === e));
        respuesta = `E2 desvía al caer la calidad estimada por debajo del ${pctEntero(Q_D)}. E3 usa el reporte de vía para estimar cuánto se recuperaría al esperar o desviar. El operador decide y puede escalar el caso al supervisor.`;
        if (dupla.every(c => c !== undefined)) {
          respuesta += ` En ${nombresProducto[exp.datos.producto]} · ${escenario}, el valor medio es ${pct(dupla[0]!.valor_recuperado_pct.media)} para E2 y ${pct(dupla[1]!.valor_recuperado_pct.media)} para E3.`;
        }
      } else if (lote.recomendaciones.length) {
        recomendacion = lote.recomendaciones[0];
        const punto = puntoEn(lote.serie, recomendacion.t_h ?? 0);
        respuesta = `A las ${horas(punto.t_h)} el lote conservaba ${fraccion(punto.q)} de calidad. La calidad estimada con la capacidad observada era ${fraccion(punto.q_est)}.`;
      } else {
        respuesta = `El lote ${lote.run_id} tiene un valor recuperado de ${pct(lote.indicadores.valor_recuperado_pct)} y un desperdicio de ${pct(lote.indicadores.desperdicio_pct)}. Las recomendaciones se activan con una alerta en corridas E3.`;
      }
      let telemetria: MensajeTelemetria[] | undefined;
      if (conAdjunto) {
        const { datos: muestras } = await obtenerTelemetria(lote.run_id, fuente);
        const instante = recomendacion?.t_h ?? lote.eventos.find(e => e.tipo === 'alerta')?.t_h ?? 0;
        const indice = Math.max(0, muestras.findLastIndex(m => m.t_h <= instante));
        // T-55 (I2): solo muestras hasta el instante del ciclo, nunca la posterior
        telemetria = muestras.slice(Math.max(0, indice-1), indice+1);
        if (muestras[indice]) respuesta += ` Telemetría a las ${horas(muestras[indice].t_h)}: ${formatear(muestras[indice].x_km)} km y ${formatear(muestras[indice].temp_c)} °C.`;
      }
      const inicio = Date.now();
      const sesionRenovada = ia !== null && sesionVigente() !== sesionAntes;
      if (sesionRenovada && k > 0 && !nuevaCorrida) {
        const reiniciada = await simular(lote.config);
        lote = reiniciada.datos;
        fuente = reiniciada.origen;
        recomendacion = lote.recomendaciones[0];
        respuesta += '\n\n(La sesión expiró en el servidor y se renovó; el lote se reinició desde el ciclo 0.)';
      }
      actualizar(id, s => ({ ...s, lote: lote.run_id,
        mensajes: [...s.mensajes, { usuario: pregunta, respuesta, telemetria, modo, modelo: ia?.modelo, cache: ia?.desde_cache, motivo: ia?.motivo_plantilla }],
        // rc.3: el servidor mide el retardo desde que entrega el ciclo a SU sesión; con una sesión nueva
        // (p. ej., tras reiniciarse el servidor) el reloj de respuesta vuelve a empezar aquí.
        iniciada: nuevaCorrida || (sesionRenovada && recomendacion) ? (recomendacion ? inicio : undefined)
          : s.iniciada ?? (recomendacion ? inicio : undefined),
      }));
      setReloj(inicio);
    } catch (e) {
      setTexto(pregunta);
      setError(e instanceof Error ? e.message : 'No se pudo consultar al agente.');
    } finally { setOcupado(false); }
  }

  async function decidir(aceptar: boolean, automatico = false) {
    // Un doble clic llega antes de que React aplique «ocupado»: la marca síncrona lo descarta (E2E)
    if (!rec || instante === null || !puedeDecidir || ocupado || decidiendo.current) return;
    decidiendo.current = true;
    const tDecision = Math.min(corrida.config.tf_h, instante + Math.min(2, minutos / 60));
    const recomendada = ciclo?.accion_recomendada ?? rec.accion;
    const decision: DecisionOperador = {
      lote_id: corrida.run_id, t_alerta_h: instante, t_decision_h: tDecision, retardo_h: tDecision - instante,
      // T-48: la Sala solo dice si se aceptó o rechazó; la acción la fija el servidor con el modo de
      // rechazo por defecto del simulador («statu quo»: rechazar mantiene la ruta). Se envía la recomendada.
      accion_recomendada: recomendada, accion_tomada: recomendada, aceptada: aceptar,
      actor: motivos ? 'supervisor' : 'operador', escalado: !!motivos, motivo_escalamiento: motivos,
      confianza_operador: corrida.decisiones[0]?.confianza_operador ?? corrida.config.confianza_inicial,
    };
    setOcupado(true); setError('');
    try {
      const resultado = await registrarDecision(decision);
      const aplicada = resultado.decisiones[k];
      const esperada = motivos ? true : aceptar;
      if (!aplicada || aplicada.aceptada !== esperada) {
        throw new Error('El simulador no confirmó la decisión en esta corrida.');
      }
      cambiarCorrida(resultado, aplicada);
      // El reloj de respuesta se reinicia para el siguiente ciclo de decisión
      const ahora = Date.now();
      actualizar(activo, s => ({ ...s, iniciada: ahora })); setReloj(ahora);
    } catch (e) {
      // rc.3: una sesión nueva no recibió este ciclo; el reloj se detiene hasta volver a cargar el lote
      if (e instanceof SesionExpirada) actualizar(activo, s => ({ ...s, iniciada: undefined }));
      setError((automatico ? 'Escalamiento pendiente. ' : '') + (e instanceof Error ? e.message : 'No se pudo registrar la decisión.'));
    } finally { decidiendo.current = false; setOcupado(false); }
  }
  const intentoEscala = useRef('');
  useEffect(() => {
    const clave = `${corrida.run_id}-${activo}-${sesion.iniciada}-${k}`;
    if (!puedeDecidir || ocupado || restante > 0 || intentoEscala.current === clave) return;
    intentoEscala.current = clave;
    void decidir(true, true);
  // El reloj inicia el escalamiento una sola vez por recomendación.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [restante, activo, sesion.iniciada, puedeDecidir, ocupado, corrida.run_id, k]);
  const mandar = (e: FormEvent) => { e.preventDefault(); void enviar(texto); };
  const tieneConversacion = sesion.mensajes.length > 0;
  return <div className={`sala ${tieneConversacion ? 'sala--conversacion' : ''}`}>
    <aside className="sala-lista">
      <div className="sala-marca"><span className="cuadro-icono"><Icono nombre="ia" /></span><div><h2>Sala IA</h2><small>Decisión Humano–IA</small></div></div>
      <label className="buscador"><Icono nombre="buscar" tamano={15} /><input type="search" value={busqueda}
        placeholder="Buscar sesiones…" aria-label="Buscar sesiones o corridas" onChange={e => setBusqueda(e.target.value)} /></label>
      <div className="sala-listado">
        <h3>Corridas ({coincidencias.length})</h3>
        {cargando ? <Carga /> : errorLista ? <ErrorDatos error={errorLista} reintentar={reintentar} /> : coincidencias.length
          ? coincidencias.slice(0, busqueda ? 20 : 5).map(r => <button type="button" key={r.run_id} className={r.run_id === corrida.run_id ? 'sala-item activo' : 'sala-item'}
            onClick={() => nueva(r.run_id)} disabled={ocupado}><Icono nombre="caja" tamano={15} /><span>{nombresProducto[r.producto]} · {r.escenario}
              <small className="mono">{r.run_id}</small></span></button>) : <p className="muted">Sin corridas E3 para esta búsqueda.</p>}
        <h3>Sesiones ({sesionVisible.length}) <BotonIcono icono="mas" etiqueta="Nueva sesión" disabled={ocupado} onClick={() => nueva()} /></h3>
        {sesionVisible.map(s => <button type="button" className={s.id === activo ? 'sala-item activo' : 'sala-item'} key={s.id}
          aria-pressed={s.id === activo} disabled={ocupado} onClick={() => seleccionar(s)}><Icono nombre="archivo" tamano={15} />
          <span>Sesión {s.id.toString().padStart(2,'0')}<small>{s.mensajes[0]?.usuario || 'Nueva consulta'}</small></span></button>)}
      </div>
      <div className="sala-rol"><span className="rol">{rol === 'Supervisor' ? 'SV' : 'OP'}</span><div><b>{rol}</b><small className="mono">SESIÓN-{activo.toString().padStart(2,'0')}</small></div></div>
    </aside>
    <div className="sala-chat">
      {!tieneConversacion ? <div className="sala-bienvenida"><span className="sala-chispa"><Icono nombre="ia" tamano={27} /></span>
        <h1>Buenas tardes, operador</h1><p>¿Qué lote revisamos hoy?</p></div> : <div className="sala-hilo">
        <h1>Decisión del lote</h1>
        {sesion.mensajes.map((m,i) => <div className="sala-mensajes" key={i}>
          <div className="mensaje-usuario">{m.usuario}{m.telemetria && <details className="mensaje-telemetria">
            <summary>Telemetría · {m.telemetria.length} mensajes</summary><pre>{JSON.stringify(m.telemetria, null, 2)}</pre>
          </details>}</div>
          <div className="mensaje-agente"><span className="cuadro-icono"><Icono nombre="ia" tamano={16} /></span>
            <div><b>Asistente DesvíoLab</b>{m.modo === 'plantilla' ? (m.motivo === 'respuesta_no_verificada'
                ? <span className="chip modo-asistente" title="La respuesta de la IA citaba datos que no se pudieron verificar con el lote; se muestra en su lugar una plantilla calculada con los datos del lote.">Respuesta verificada sin IA</span>
                : <span className="chip modo-asistente" title="El asistente con IA no está disponible; esta respuesta es una plantilla calculada con los datos del lote.">Modo sin IA: respuestas predefinidas</span>)
              : m.modo === 'ia' && <span className="chip modo-asistente" title="Respuesta generada por un modelo de lenguaje con los datos del lote en el instante de la decisión. La decisión es suya.">IA{m.modelo ? ` · ${m.modelo}` : ''}{m.cache ? ' · caché' : ''}</span>}
              {(() => { const { texto, citas } = separarCitas(m.respuesta); return <>
                {parrafos(texto).map((p, j) => <p key={j}>{p}</p>)}
                {citas.length > 0 && <details className="mensaje-telemetria"><summary>Datos citados · {citas.length}</summary>
                  <pre>{citas.join('\n')}</pre></details>}</>; })()}</div></div>
        </div>)}
        {rec && <TarjetaRecomendacion rec={rec} corrida={corrida} disponible={puedeDecidir} origen={origen}
          decision={ciclo ? undefined : ultimaHumana} minutos={restante} distancia={distancia} cercaPamplona={cercaPamplona}
          ocupado={ocupado} aceptar={() => void decidir(true)} rechazar={() => void decidir(false)} />}
        <div ref={final} />
      </div>}
      {sesion.contexto && !tieneConversacion && <p className="sala-contexto"><Icono nombre="barras" tamano={16} /> Experimentos · {nombresProducto[productoContexto]}{sesion.contexto !== 'experimentos' && ` · ${sesion.contexto}`}</p>}
      <form className="prompt" onSubmit={mandar}>
        <label className="sr" htmlFor="mensaje-sala">Mensaje al agente</label>
        {/* CL-13: el servidor rechaza preguntas de más de 500 caracteres; Enter no envía mientras un IME compone */}
        <textarea id="mensaje-sala" rows={tieneConversacion ? 2 : 3} value={texto} onChange={e => setTexto(e.target.value)}
          maxLength={MAX_CARACTERES_PREGUNTA} aria-describedby="mensaje-sala-limite"
          placeholder="Pregunta por la calidad, la ruta o la decisión del lote…" onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); void enviar(texto); }
          }} />
        <span id="mensaje-sala-limite" className="sr">Máximo {MAX_CARACTERES_PREGUNTA} caracteres; quedan {MAX_CARACTERES_PREGUNTA - texto.length}.</span>
        {adjunto && <span className="chip adjunto"><Icono nombre="archivo" tamano={15} />telemetría · {corrida.run_id}<BotonIcono icono="cerrar" etiqueta="Quitar telemetría" onClick={() => setAdjunto(false)} /></span>}
        <div className="prompt-pie"><button type="button" className="boton texto" onClick={() => setAdjunto(!adjunto)} aria-pressed={adjunto}><Icono nombre="mas" tamano={15} /> Telemetría del lote</button>
          <button type="submit" className="boton-icono enviar-prompt" title="Enviar mensaje" aria-label="Enviar mensaje" disabled={!texto.trim() || ocupado || cargandoLote}><Icono nombre="enviar" /></button></div>
      </form>
      {(ocupado || cargandoLote) && <p className="sala-estado" role="status">{cargandoLote ? 'Cargando el lote…' : 'Procesando solicitud…'}</p>}
      {error && <p className="sala-error negativo" role="alert">{error}</p>}
      {!tieneConversacion && <div className="sugerencias">{sugerencias.map(s => <button key={s} type="button" className="boton" disabled={ocupado || cargandoLote} onClick={() => void enviar(s)}>{s}</button>)}</div>}
    </div>
    {tieneConversacion && <Reporte corrida={corrida} navegar={navegar} oculto={cicloPendiente} />}
  </div>;
}

function TarjetaRecomendacion({ rec, corrida, disponible, origen, decision, minutos, distancia, cercaPamplona, ocupado, aceptar, rechazar }: {
  rec: RecomendacionAgente; corrida: ResultadoCorrida; disponible: boolean; origen: Fuente<ResultadoCorrida>['origen'];
  decision?: DecisionOperador; minutos: number;
  distancia: number; cercaPamplona: boolean; ocupado: boolean; aceptar: () => void; rechazar: () => void;
}) {
  const [info, setInfo] = useState(false);
  const punto = puntoEn(corrida.serie, rec.t_h ?? 0);
  const estadoEscala = decision ? `Decisión registrada · ${destinoAccion(decision.accion_tomada)} · ${decision.actor}${decision.aceptada === false ? ' (rechazó la recomendación)' : ''}` :
    origen === 'exportado' ? 'Conecta el simulador para registrar una decisión.' :
    !disponible ? 'La corrida no tiene una alerta pendiente.' : cercaPamplona
      ? `Escalado al supervisor · A ${formatear(distancia)} km de Pamplona`
      : minutos ? null : 'Tiempo agotado · Se escala al supervisor';
  return <section className="recomendacion">
    <div className="recomendacion-cabecera"><span className="chip incidente-chip"><Icono nombre="alerta" tamano={15} /> Alerta · {punto.c === 0 ? 'Cierre reportado' : `Q est. ${fraccion(punto.q_est)}`}</span>
      <span className="chip">{rec.fuente === 'llm' ? 'LLM' : 'Agente sustituto'}</span></div>
    <h2 className={rec.accion === 'desviar' ? 'positivo' : 'accion-continuar'}>{destinoAccion(rec.accion)}</h2>
    <div className="valores-esperados">{[
      ['Continuar', rec.valor_esperado_continuar, 'var(--route-normal)'],
      ['Desviar', rec.valor_esperado_desviar, 'var(--route-divert)'],
    ].map(([etiqueta, v, color]) => <div key={etiqueta} style={{ '--tono': color } as React.CSSProperties}><span>{etiqueta}</span><b>{fraccion(Number(v))}</b><Barra valor={Number(v)*100} /></div>)}</div>
    <p>{decimalesEs(rec.justificacion)}</p>
    <p className="recomendacion-vida"><Icono nombre="reloj" tamano={15} />
      {vidaRemanente(punto.q, punto.k_h) > 0
        ? <>Vida útil remanente a la temperatura actual: <b>{textoVida(vidaRemanente(punto.q, punto.k_h))}</b> hasta {pctEntero(Q_MIN_E)} (Bucaramanga) y {textoVida(vidaRemanente(punto.q, punto.k_h, Q_MIN_D))} hasta {pctEntero(Q_MIN_D)} (Pamplona).</>
        : <>La calidad ya está bajo el {pctEntero(Q_MIN_E)} de Bucaramanga; quedan {textoVida(vidaRemanente(punto.q, punto.k_h, Q_MIN_D))} hasta el {pctEntero(Q_MIN_D)} de Pamplona.</>}</p>
    <div className="confianza-agente"><span>Confianza del agente</span><Barra valor={rec.confianza_agente*100} /><b>{fraccion(rec.confianza_agente)}</b></div>
    {disponible && !decision && <div className="recomendacion-botones">
      <button className="boton primario" disabled={ocupado} onClick={aceptar}><Icono nombre="verificar" tamano={16} /> Aceptar</button>
      {!cercaPamplona && minutos > 0 && <button className="boton" disabled={ocupado} onClick={rechazar} title={textoRechazo(rec.accion)}>Rechazar</button>}
      <button className="boton texto" aria-expanded={info} onClick={() => setInfo(!info)}>{info ? 'Menos información' : 'Más información'}</button>
    </div>}
    {disponible && !decision && !cercaPamplona && minutos > 0 && <p className="recomendacion-rechazo">{textoRechazo(rec.accion)}</p>}
    {info && <p className="recomendacion-info">Bucaramanga exige Q ≥ {pctEntero(Q_MIN_E)}. Pamplona acepta Q ≥ {pctEntero(Q_MIN_D)} y paga el {pctEntero(ALPHA)} del precio inicial. La decisión es suya: aceptar ejecuta la recomendación del agente; rechazar no hace lo contrario, mantiene la ruta actual.</p>}
    {/* CL-14: la cuenta atrás cambia cada segundo; solo los cambios de estado se anuncian al lector de pantalla */}
    <p className="escalamiento"><Icono nombre={decision ? 'verificar' : 'reloj'} tamano={16} />
      {estadoEscala ?? `Se escala en ${Math.floor(minutos/60)} h ${minutos % 60} min simulados`}</p>
    <span className="sr" aria-live="polite">{estadoEscala ?? ''}</span>
    <details><summary>JSON para auditoría</summary><pre>{JSON.stringify(rec, null, 2)}</pre></details>
  </section>;
}

function Reporte({ corrida, navegar, oculto }: { corrida: ResultadoCorrida; navegar: Navegar; oculto: boolean }) {
  const i = corrida.indicadores;
  const alerta = corrida.eventos.find(e => e.tipo === 'alerta');
  return <aside className="sala-reporte">
    <span className="chip reporte-chip">Reporte del lote</span>
    <h2>{nombresProducto[corrida.config.producto]}</h2><p className="mono">{corrida.run_id}</p>
    <p>{corrida.config.escenario} · {nombresEscenario[corrida.config.escenario]}</p>
    {oculto ? <p className="muted">Los indicadores finales se muestran cuando se cierra el ciclo de decisión.</p> :
    <div className="reporte-kpis">{[
      ['Valor recuperado', pct(i.valor_recuperado_pct)], ['Desperdicio', pct(i.desperdicio_pct)],
      ['Resiliencia', formatear(i.indice_resiliencia, 2)], ['Calidad media', i.calidad_media === null ? '—' : fraccion(i.calidad_media)],
    ].map(([etiqueta,v]) => <div key={etiqueta}><span>{etiqueta}</span><strong>{v}</strong></div>)}</div>}
    <h3>Análisis de situación</h3>
    {alerta ? <div className="reporte-alerta"><b>Alerta del lote</b><p>{decimalesEs(alerta.detalle)} · {horas(alerta.t_h)}</p></div> :
      <Vacio titulo="Sin alertas" detalle="La corrida está disponible para inspección." />}
    {oculto
      ? <button type="button" className="boton" disabled title="Disponible al cerrar los ciclos de decisión">Ver seguimiento</button>
      : <Enlace ruta={`/seguimiento/${encodeURIComponent(corrida.run_id)}`} navegar={navegar} className="boton">Ver seguimiento</Enlace>}
  </aside>;
}
