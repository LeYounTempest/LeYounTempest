// AureliaAvatar: PNGTuber por capas con movimiento por malla deformada (WebGL).
// Base + parche de boca + parche de ojos se componen en una textura 2D; un vertex shader
// deforma una malla (respiración, balanceo, inclinación de cabeza, asentimiento, falda).
// Sin capas separadas de pelo/ropa el movimiento es de cuerpo con retardo, no física real.
const W = 1024, H = 1536, GRID = [48, 72];

const VS = `
attribute vec2 a_uv;
uniform float u_t, u_sway, u_tilt, u_breath, u_nod, u_zoom, u_hs, u_ytop, u_hop, u_sy;
uniform vec2 u_neck;
varying vec2 v_uv;
float sstep(float a, float b, float x){ float t = clamp((x-a)/(b-a),0.,1.); return t*t*(3.-2.*t); }
void main(){
  v_uv = a_uv;
  vec2 px = a_uv * vec2(${W}.,${H}.);
  float h = 1.0 - a_uv.y;
  // inclinación de cabeza alrededor del cuello (peso suave: cuerpo no rota)
  float N = u_neck.y / ${H}.;
  float headW = sstep(N + 0.07*u_hs, N - 0.01*u_hs, a_uv.y);
  vec2 pivot = u_neck;
  vec2 d = px - pivot; float a = u_tilt * headW; float c = cos(a), s = sin(a);
  px = pivot + vec2(c*d.x - s*d.y, s*d.x + c*d.y);
  // balanceo del torso anclado abajo (el sprite está cortado por abajo)
  px.x += u_sway * pow(h, 1.6);
  // respiración: el pecho se expande y todo sube un poco
  float chest = exp(-pow((a_uv.y-(N+0.05*u_hs))/(0.09*u_hs), 2.));
  px.x += (a_uv.x-0.5) * ${W}. * 0.012 * u_breath * chest;
  px.y -= u_breath * 3.5 * u_hs * pow(h, 2.);
  // asentimiento al hablar
  px.y += u_nod * 7. * u_hs * headW;
  // falda ondeando, anclada abajo
  float sk = sstep(0.55, 0.8, a_uv.y) * (1. - sstep(0.90, 1.0, a_uv.y));
  px.x += sin(u_t*1.5 + a_uv.y*7.) * 2.2 * sk;
  // salto + estirar/aplastar, anclado a la base del sprite
  px.x = 512. + (px.x - 512.) / u_sy; px.y = ${H}. + (px.y - ${H}.) * u_sy; px.y -= u_hop;
  vec2 q = px / vec2(${W}.,${H}.);
  gl_Position = vec4((q.x*2.-1.)*u_zoom, u_ytop - q.y*2.*u_zoom, 0., 1.);
}`;
const FS = `precision mediump float; uniform sampler2D u_tex; varying vec2 v_uv;
void main(){ gl_FragColor = texture2D(u_tex, v_uv); }`;

export class AureliaAvatar {
  // style: 'bounce' (PNGtuber clásico: sprite rígido, salta al hablar, cambio de pose de golpe) | 'mesh' (deformación suave)
  constructor(root, { dir, meta, files, onState, motion = true, style = 'bounce' } = {}) {
    Object.assign(this, { root, dir, meta, files, onState, motion, style });
    this.y = 0; this.vy = 0; this._lastHop = -1e9; this.peak = 0.05;
    this.mouthOpen = false; this.blinking = false; this._raf = 0; this._frozen = null;
    this.energy = 0; this.nod = 0; this.look = 0; this._lookT = 0;
    this.cfg = { open: 0.045, close: 0.025, minHold: 70, blinkMin: 2500, blinkMax: 6000, blinkMs: 130,
                 swayAmp: 1, breathAmp: 1, nodAmp: 1, lookAmp: 1, hopPx: 62, gravity: 2.1, syllableHop: 0 };   // syllableHop: 0 = solo salta al cambiar de pose; >0 = también rebota al hablar (p. ej. 0.3)
    this._ready = this._load();
  }
  get ready() { return this._ready; }
  async _load() {
    const meta = this.meta ?? await (await fetch(`${this.dir}/capas.json`)).json();
    const img = file => new Promise((ok, ko) => { const im = new Image(); im.onload = () => ok(im); im.onerror = ko; im.src = this.files?.[file] ?? `${this.dir}/${file}`; });
    this.states = {};
    for (const [k, st] of Object.entries(meta.states ?? { neutral: { file: meta.base, neck: [512, 490], hs: 1, parches: true } }))
      this.states[k] = { ...st, img: await img(st.file) };
    this.state = 'neutral'; this._from = null; this._k = 1; this._fadeMs = 220;
    this.neck = [...this.states.neutral.neck]; this.hs = this.states.neutral.hs;
    this.layers = {};
    for (const [k, l] of Object.entries(meta.layers)) this.layers[k] = { img: await img(l.file), rect: l.rect };
    this.comp = Object.assign(document.createElement('canvas'), { width: W, height: H });
    this.cctx = this.comp.getContext('2d');
    this.canvas = document.createElement('canvas');
    Object.assign(this.root.style, { position: 'relative', aspectRatio: `${W}/${H}` });
    Object.assign(this.canvas.style, { position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: 'none' });
    this.root.appendChild(this.canvas);
    this._initGL(); this._ro = new ResizeObserver(() => this._resize()); this._ro.observe(this.root); this._resize();
    this._recompose(); this._scheduleBlink();
    this._pt = e => { const r = this.root.getBoundingClientRect(); this._lookT = Math.max(-1, Math.min(1, ((e.clientX - r.left) / r.width - 0.5) * 2)); };
    addEventListener('pointermove', this._pt);
    this._loop = t => { this._draw(this._frozen ?? t / 1000); this._raf = requestAnimationFrame(this._loop); };
    this._raf = requestAnimationFrame(this._loop);
    return this;
  }
  _initGL() {
    const gl = this.gl = this.canvas.getContext('webgl', { premultipliedAlpha: true, alpha: true, antialias: true });
    if (!gl) throw new Error('WebGL no disponible');
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
    const p = this.prog = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(p); gl.useProgram(p);
    const [nx, ny] = GRID, uv = [], idx = [];
    for (let j = 0; j <= ny; j++) for (let i = 0; i <= nx; i++) uv.push(i / nx, j / ny);
    for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1; idx.push(a, b, c, b, d, c); }
    this.nIdx = idx.length;
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(uv), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(p, 'a_uv'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW);
    this.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, this.tex);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.u = Object.fromEntries(['u_t', 'u_sway', 'u_tilt', 'u_breath', 'u_nod', 'u_zoom', 'u_hs', 'u_neck', 'u_ytop', 'u_hop', 'u_sy'].map(n => [n, gl.getUniformLocation(p, n)]));
  }
  _resize() {
    const r = this.root.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2);
    this.canvas.width = Math.max(1, Math.round(r.width * d)); this.canvas.height = Math.max(1, Math.round(r.height * d));
    this.gl.viewport(0, 0, this.canvas.width, this.canvas.height);
  }
  _recompose() {
    const c = this.cctx, cur = this.states[this.state]; c.clearRect(0, 0, W, H);
    if (this._from && this._k < 1) {   // la pose saliente se desplaza para que su cuello coincida con el de la entrante → una sola cabeza, no dos
      const f = this._from, bust = f.hs > 0.8 && cur.hs > 0.8, ox = bust ? cur.neck[0] - f.neck[0] : 0, oy = bust ? cur.neck[1] - f.neck[1] : 0;
      c.globalAlpha = 1; c.drawImage(f.img, ox, oy); c.globalAlpha = this._k;
    }
    c.drawImage(cur.img, 0, 0); c.globalAlpha = 1;
    // Los parches de boca/ojos están extraídos de `neutral`: solo valen sobre ese estado y sin transición.
    // Parches extraídos de `neutral`; se colocan según el registro de cuello/escala de cada estado: p_estado = cuello + (p - (512,490))·hs
    const put = l => { const [x, y, w, h] = l.rect, k = cur.hs; c.drawImage(l.img, cur.neck[0] + (x - 512) * k, cur.neck[1] + (y - 490) * k, w * k, h * k); };
    if (cur.parches && this._k >= 1) { if (this.blinking) put(this.layers.ojos_cerrados); if (this.mouthOpen) put(this.layers.boca_abierta); }
    const gl = this.gl; gl.bindTexture(gl.TEXTURE_2D, this.tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.comp);
  }
  _draw(t) {
    const { gl, u, cfg } = this, m = this.motion ? 1 : 0;
    if (this._k < 1) {   // crossfade entre estados: textura y punto del cuello se interpolan
      this._k = Math.min(1, (performance.now() - this._t0) / this._fadeMs); const e = this._k * this._k * (3 - 2 * this._k), a = this._from, b = this.states[this.state];
      this.neck = [a.neck[0] + (b.neck[0] - a.neck[0]) * e, a.neck[1] + (b.neck[1] - a.neck[1]) * e]; this.hs = a.hs + (b.hs - a.hs) * e;
      this._recompose(); if (this._k >= 1) { this._from = null; this._recompose(); }
    }
    this.look += (this._lookT - this.look) * 0.06;                       // mirada: seguimiento suave del cursor
    this.nod += ((this.mouthOpen ? 1 : 0) * (0.4 + Math.min(this.energy * 6, 0.6)) - this.nod) * 0.18; // asentimiento
    const B = this.style === 'bounce';
    if (B) {   // salto con gravedad (60 Hz); aplasta al aterrizar y estira al subir
      this.vy -= cfg.gravity * m; this.y += this.vy; if (this.y <= 0) { this.y = 0; this.vy = 0; }
    }
    const sway = B ? 0 : (Math.sin(t * 0.55) * 7 + Math.sin(t * 1.17 + 1.3) * 2.5) * cfg.swayAmp * m;
    const tilt = B ? 0 : (Math.sin(t * 0.5 + 1.0) * 0.010 + this.look * 0.035 * cfg.lookAmp + this.nod * 0.012 * Math.sin(t * 9)) * m;
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform1f(u.u_t, t); gl.uniform1f(u.u_sway, sway); gl.uniform1f(u.u_tilt, tilt);
    gl.uniform1f(u.u_breath, B ? 0 : Math.sin(t * 1.55) * cfg.breathAmp * m); gl.uniform1f(u.u_nod, B ? 0 : this.nod * cfg.nodAmp * m);
    gl.uniform1f(u.u_zoom, B ? 1.1 : 0.93); gl.uniform1f(u.u_ytop, B ? 0.9 : 0.93); gl.uniform1f(u.u_hop, B ? this.y : 0); gl.uniform1f(u.u_sy, B ? 1 + Math.max(-0.03, Math.min(0.03, this.vy * 0.0016)) + Math.sin(t * 1.55) * 0.003 * cfg.breathAmp * m : 1); gl.uniform2f(u.u_neck, this.neck[0], this.neck[1]); gl.uniform1f(u.u_hs, this.hs);
    gl.drawElements(gl.TRIANGLES, this.nIdx, gl.UNSIGNED_SHORT, 0);
  }
  // Graba canvas (con fondo opaco: WebM del navegador no conserva alfa) + el audio conectado con attach().
  // bg: color CSS, p. ej. '#00ff00' para croma, o '#0b0610'. Devuelve { stop(): Promise<Blob> }.
  startRecording({ bg = '#00ff00', fps = 60, bitrate = 8e6 } = {}) {
    const out = Object.assign(document.createElement('canvas'), { width: this.canvas.width, height: this.canvas.height });
    const c = out.getContext('2d'); let on = true;
    const paint = () => { if (!on) return; c.fillStyle = bg; c.fillRect(0, 0, out.width, out.height); c.drawImage(this.canvas, 0, 0); requestAnimationFrame(paint); };
    paint();
    const stream = out.captureStream(fps);
    this._rec?.stream.getAudioTracks().forEach(t => stream.addTrack(t));
    const mime = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm'].find(m => MediaRecorder.isTypeSupported(m));
    const mr = new MediaRecorder(stream, { mimeType: mime, videoBitsPerSecond: bitrate }), chunks = [];
    mr.ondataavailable = e => e.data.size && chunks.push(e.data); mr.start(250);
    return { stop: () => new Promise(ok => { mr.onstop = () => { on = false; ok(new Blob(chunks, { type: 'video/webm' })); }; mr.stop(); }) };
  }
  freeze(t) { this._frozen = t; }   // para pruebas deterministas
  _emit() { this.onState?.({ mouthOpen: this.mouthOpen, blinking: this.blinking, state: this.state }); }
  get stateNames() { return Object.keys(this.states); }
  // Cambia de expresión/pose. style 'bounce': corte directo + salto; 'mesh': crossfade. Los parches de boca/ojos se colocan en cada estado de busto.
  setState(name, { ms } = {}) {
    if (!this.states[name] || name === this.state) return;
    if (this.style === 'bounce') { ms = 0; this._lastHop = -1e9; this.hop(1.45); }   // corte directo + salto grande
    ms ??= 110;
    if (ms <= 0) { this.state = name; const n = this.states[name]; this._from = null; this._k = 1; this.neck = [...n.neck]; this.hs = n.hs; this._recompose(); this._emit(); return; }
    this._from = { ...this.states[this.state], neck: [...this.neck], hs: this.hs }; this.state = name;
    this._fadeMs = ms; this._k = 0; this._t0 = performance.now(); this._recompose(); this._emit();
  }
  // Impulso de salto (amount 1 ≈ hopPx píxeles del lienzo 1536). Enfriamiento corto para que no vibre.
  hop(amount = 1) { const now = performance.now(); if (now - this._lastHop < 110) return; this._lastHop = now; this.vy = Math.sqrt(2 * this.cfg.gravity * this.cfg.hopPx) * amount; }
  setMouth(v) { if (v !== this.mouthOpen) { this.mouthOpen = v; if (v && this.style === 'bounce' && this.cfg.syllableHop > 0) this.hop(this.cfg.syllableHop * (0.55 + 0.45 * Math.min(1, this.energy / Math.max(this.peak, 1e-3)))); this._recompose(); this._emit(); } }
  blink() {
    if (this.blinking) return; this.blinking = true; this._recompose(); this._emit();
    setTimeout(() => { this.blinking = false; this._recompose(); this._emit(); }, this.cfg.blinkMs);
  }
  _scheduleBlink() {
    const { blinkMin: a, blinkMax: b } = this.cfg;
    this._blinkT = setTimeout(() => { this.blink(); this._scheduleBlink(); }, a + Math.random() * (b - a));
  }
  // Conecta cualquier AudioNode (TTS, micrófono, <audio>) sin alterar su salida.
  attach(ctx, node) {
    const an = ctx.createAnalyser(); an.fftSize = 1024; node.connect(an);
    this._actx = ctx; this._rec ??= ctx.createMediaStreamDestination(); node.connect(this._rec);
    const buf = new Float32Array(an.fftSize); let since = 0, peak = 0.05;
    const tick = t => {
      an.getFloatTimeDomainData(buf);
      let s = 0; for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
      const rms = this.energy = Math.sqrt(s / buf.length);
      peak = this.peak = Math.max(rms, peak * 0.994);   // envolvente de volumen: los umbrales siguen el nivel de la voz (abre ~42 % del pico, cierra ~30 %)
      const hi = Math.max(this.cfg.open, 0.42 * peak), lo = Math.max(this.cfg.close, 0.30 * peak);
      const want = this.mouthOpen ? rms > lo : rms > hi;
      if (want !== this.mouthOpen && t - since >= this.cfg.minHold) { this.setMouth(want); since = t; }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
  destroy() { cancelAnimationFrame(this._raf); clearTimeout(this._blinkT); removeEventListener('pointermove', this._pt); this._ro?.disconnect(); this.root.replaceChildren(); }
}
