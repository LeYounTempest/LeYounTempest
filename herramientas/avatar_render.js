// Renderiza avatar/aurelia-*-demo.html a frames JPG con reloj virtual (determinista, independiente de la velocidad del equipo).
// Uso: cd <carpeta con datos.json> && NODE_PATH=$(npm root -g) node avatar_render.js   (N=12 para una prueba corta)
// Después: ffmpeg -framerate 30 -i frames/%05d.jpg -i voz.wav -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -shortest out.mp4
// Ajusta la ruta file:// de abajo a tu copia del repo.
const { chromium } = require('playwright'); const fs = require('fs');
const D = JSON.parse(fs.readFileSync('datos.json')); const FPS = 30, N = process.env.N ? +process.env.N : Math.ceil(D.dur * FPS);
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = await b.newPage({ viewport: { width: 720, height: 1280 }, deviceScaleFactor: 1.5 });
  await pg.addInitScript(() => { window.__vt = 0; performance.now = () => window.__vt * 1000; });
  const errs = []; pg.on('pageerror', e => errs.push(e.message));
  await pg.goto('file:///home/user/LeYounTempest/avatar/aurelia-vestido-demo.html?clean=1'); await pg.evaluate(() => window.av.ready);
  await pg.addStyleTag({ content: `html.clean body{background:radial-gradient(900px 700px at 50% 38%,#33153f 0%,#140a1c 55%,#0b0610 100%)}
    #av{height:92vh!important;position:fixed;left:50%;bottom:0;transform:translateX(-50%);margin:0} #cap{position:fixed;left:6%;right:6%;bottom:9%;text-align:center;font:600 34px/1.25 Georgia,serif;color:#f3e8f7;text-shadow:0 2px 10px #000,0 0 3px #000;opacity:0;transition:none}` });
  await pg.evaluate(() => { const c = document.createElement('div'); c.id = 'cap'; document.body.appendChild(c);
    const a = window.av; clearTimeout(a._blinkT); cancelAnimationFrame(a._raf); a._loop = () => {}; window.mouthT = 0; });
  // parpadeos deterministas
  const blinks = []; for (let t = 1.7; t < D.dur; t += 2.9 + (blinks.length % 3) * 0.7) blinks.push(t);
  let mouth = false, peak = 0.05, since = -1, curState = 'neutral', prevCap = '';
  const stepAt = (t) => {   // lógica por subpaso (60 Hz), igual que attach(): histéresis + mínimo 70 ms
    const r = D.rms[Math.min(D.rms.length - 1, Math.max(0, Math.round(t * 60)))];
    peak = Math.max(r, peak * 0.994);
    const want = mouth ? r > Math.max(0.025, 0.30 * peak) : r > Math.max(0.045, 0.42 * peak);
    if (want !== mouth && (t - since) * 1000 >= 70) { mouth = want; since = t; }
    const blink = blinks.some(b => t >= b && t < b + 0.13);
    let st = 'neutral'; for (const l of D.timeline) if (t >= l.t0 - 0.04) st = l.state;   // la pose se mantiene hasta la siguiente frase
    const cap = (D.timeline.find(l => t >= l.t0 - 0.05 && t <= l.t1 + 0.35) || {}).text || '';
    return { r, mouth, blink, st, cap, peak };
  };
  const t0 = Date.now();
  for (let k = 0; k < N; k++) {
    const t = k / FPS;
    for (const sub of [t - 1 / 60, t]) {
      const s = stepAt(Math.max(0, sub));
      await pg.evaluate(([sub, s]) => { const a = window.av; window.__vt = Math.max(0, sub);
        a.energy = s.r; a.peak = s.peak; if (s.st !== a.state) a.setState(s.st);
        if (a.blinking !== s.blink) { a.blinking = s.blink; a._recompose(); } a.setMouth(s.mouth);
        a._draw(Math.max(0, sub)); }, [sub, s]);
      if (sub === t) { await pg.evaluate(c => { const e = document.getElementById('cap'); e.textContent = c; e.style.opacity = c ? 1 : 0; }, s.cap); }
    }
    await pg.screenshot({ path: `frames/${String(k).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 93 });
    if (k % 60 === 0) console.log(`frame ${k}/${N}  ${((Date.now() - t0) / 1000).toFixed(0)}s`);
  }
  console.log('listo', N, 'frames en', ((Date.now() - t0) / 1000).toFixed(0), 's | errores', JSON.stringify(errs)); await b.close();
})();
