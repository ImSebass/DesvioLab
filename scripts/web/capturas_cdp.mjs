/**
 * Capturas y control de desbordamiento de la web por CDP (DL-16).
 *
 * El modo --window-size de Chrome/Edge sin interfaz tiene un ancho mínimo (~500 px), así que las capturas
 * «móviles» de capturas.sh no eran de 390 px reales. Este script emula el ancho exacto con
 * Emulation.setDeviceMetricsOverride, captura la página entera en tema claro y oscuro y mide el
 * desbordamiento horizontal: documento más ancho que la ventana o elementos visibles fuera de ella
 * (se excluyen los que recorta un contenedor con overflow distinto de visible, como el mapa).
 *
 * Uso: node scripts/web/capturas_cdp.mjs <carpeta> [url_base] [anchos separados por coma]
 * Requiere la web en marcha (p. ej. npm --prefix web run dev) y Edge o Chrome instalados. Sin dependencias.
 */
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';

const [, , carpeta = 'capturas', BASE = 'http://localhost:5173', anchosArg] = process.argv;
const ANCHOS = (anchosArg ?? '320,360,390,768,1024,1440,1920').split(',').map(Number);
const VISTAS = [['panel', '/'], ['seguimiento', '/seguimiento'], ['experimentos', '/experimentos'], ['sala', '/sala'], ['modelo', '/modelo']];
const TEMAS = ['light', 'dark'];
const NAVEGADORES = [
  ...(process.env.DESVIOLAB_NAVEGADOR ? [process.env.DESVIOLAB_NAVEGADOR] : []),
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
  '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium', '/usr/bin/chromium-browser',
  '/snap/bin/chromium', '/usr/bin/microsoft-edge',
];
const NAVEGADOR = NAVEGADORES.find(p => fs.existsSync(p));
if (!NAVEGADOR) throw new Error('No se encontró Edge, Chrome ni Chromium. Indica su ruta en DESVIOLAB_NAVEGADOR.');
const dormir = ms => new Promise(r => setTimeout(r, ms));
fs.mkdirSync(carpeta, { recursive: true });

const PUERTO = 9241;
const perfil = fs.mkdtempSync(path.join(os.tmpdir(), 'desviolab-capt-'));
const proc = spawn(NAVEGADOR, ['--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--disable-extensions',
  `--remote-debugging-port=${PUERTO}`, `--user-data-dir=${perfil}`, 'about:blank'], { stdio: 'ignore' });

async function conectar() {
  for (let i = 0; i < 75; i++) {
    try { const r = await fetch(`http://127.0.0.1:${PUERTO}/json/version`); if (r.ok) break; } catch { /* arrancando */ }
    await dormir(200);
  }
  const t = await (await fetch(`http://127.0.0.1:${PUERTO}/json/new?about:blank`, { method: 'PUT' })).json();
  const ws = new WebSocket(t.webSocketDebuggerUrl);
  await new Promise((ok, mal) => { ws.addEventListener('open', ok, { once: true }); ws.addEventListener('error', mal, { once: true }); });
  let n = 1; const pend = new Map(); const errores = [];
  ws.addEventListener('message', ev => {
    const m = JSON.parse(ev.data.toString());
    if (m.id && pend.has(m.id)) { const p = pend.get(m.id); pend.delete(m.id); m.error ? p.mal(new Error(m.error.message)) : p.ok(m.result); }
    else if (m.method === 'Runtime.exceptionThrown') errores.push(m.params.exceptionDetails?.exception?.description ?? m.params.exceptionDetails?.text);
    else if (m.method === 'Runtime.consoleAPICalled' && m.params.type === 'error') errores.push(m.params.args.map(a => a.value ?? a.description).join(' '));
  });
  const enviar = (method, params = {}) => new Promise((ok, mal) => { const id = n++; pend.set(id, { ok, mal }); ws.send(JSON.stringify({ id, method, params })); });
  const evaluar = async expr => (await enviar('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true })).result?.value;
  await enviar('Page.enable'); await enviar('Runtime.enable');
  return { enviar, evaluar, errores, cerrar: () => ws.close() };
}

// Elementos visibles que salen de la ventana sin que un ancestro los recorte.
const MEDIR = `(() => {
  const W = document.documentElement.clientWidth, fuera = [];
  const recortado = el => { for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
    const s = getComputedStyle(p); if (s.overflowX !== 'visible' || s.overflow === 'hidden' || s.overflow === 'clip') return true; } return false; };
  for (const el of document.querySelectorAll('body *')) {
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    const s = getComputedStyle(el); if (s.visibility === 'hidden' || s.display === 'none') continue;
    if ((r.right > W + 1 || r.left < -1) && !recortado(el)) fuera.push((el.tagName + '.' + [...el.classList].join('.')).slice(0, 80) + ' [' + Math.round(r.left) + ',' + Math.round(r.right) + ']');
  }
  const m = document.querySelector('.mapa-lienzo'), sv = m && m.querySelector('svg');
  return { W, scrollW: document.documentElement.scrollWidth, fuera: [...new Set(fuera)].slice(0, 12),
    mapa: m ? { lienzo: Math.round(m.getBoundingClientRect().width), dibujo: Math.round(Number(sv?.getAttribute('width') ?? 0)) } : null };
})()`;

const cdp = await conectar();
const informe = [];
for (const tema of TEMAS) {
  await cdp.enviar('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: tema }, { name: 'prefers-reduced-motion', value: 'reduce' }] });
  for (const ancho of ANCHOS) {
    const movil = ancho < 768;
    await cdp.enviar('Emulation.setDeviceMetricsOverride', { width: ancho, height: movil ? 844 : 1000, deviceScaleFactor: 1, mobile: movil });
    for (const [vista, ruta] of VISTAS) {
      const antes = cdp.errores.length;
      await cdp.enviar('Page.navigate', { url: BASE + ruta });
      for (let i = 0; i < 60 && !(await cdp.evaluar(`document.readyState === 'complete' && !document.querySelector('.carga, .esqueleto, [aria-busy="true"]') && (!document.querySelector('.tarjeta-mapa, .mapa-seguimiento') || !!document.querySelector('.mapa-lienzo svg path'))`)); i++) await dormir(150);
      await dormir(1200);
      const medida = await cdp.evaluar(MEDIR);
      const ok = medida.scrollW <= medida.W && medida.fuera.length === 0 && (!medida.mapa || Math.abs(medida.mapa.lienzo - medida.mapa.dibujo) <= 2);
      // Capturas: todos los anchos en claro; en oscuro solo móvil, tableta y escritorio de referencia.
      if (tema === 'light' || [390, 768, 1440].includes(ancho)) {
        const { cssContentSize: c } = await cdp.enviar('Page.getLayoutMetrics');
        const alto = Math.min(Math.ceil(c.height), 6000);
        const img = await cdp.enviar('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: 0, width: ancho, height: alto, scale: 1 } });
        fs.writeFileSync(path.join(carpeta, `${vista}_${ancho}_${tema === 'light' ? 'claro' : 'oscuro'}.png`), Buffer.from(img.data, 'base64'));
      }
      informe.push({ vista, ancho, tema, ok, ...medida, errores: cdp.errores.slice(antes).filter(e => !/ContentScriptManager|chrome-extension:|Receiving end does not exist/.test(String(e))) });
      console.log(`${ok ? 'OK ' : 'MAL'} ${tema.padEnd(5)} ${String(ancho).padStart(4)} ${vista.padEnd(12)} scroll=${medida.scrollW}${medida.mapa ? ` mapa=${medida.mapa.lienzo}/${medida.mapa.dibujo}` : ''}${medida.fuera.length ? ' ' + medida.fuera.join(' | ') : ''}`);
    }
  }
}
fs.writeFileSync(path.join(carpeta, 'desbordamiento.json'), JSON.stringify(informe, null, 2) + '\n');
cdp.cerrar(); proc.kill();
const malos = informe.filter(i => !i.ok || i.errores.length);
console.log(`${informe.length} combinaciones, ${malos.length} con desbordamiento o errores`);
process.exitCode = malos.length ? 1 : 0;
