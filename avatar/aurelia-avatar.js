// AureliaAvatar: PNGTuber por capas (base + parche de boca + parche de ojos).
// Lip-sync por RMS de un AnalyserNode con histéresis; parpadeo aleatorio.
export class AureliaAvatar {
  constructor(root, { dir, meta, files, onState } = {}) {
    this.root = root; this.dir = dir; this.meta = meta; this.files = files; this.onState = onState;
    this.mouthOpen = false; this.blinking = false; this._raf = 0;
    this.cfg = { open: 0.045, close: 0.025, minHold: 70, blinkMin: 2500, blinkMax: 6000, blinkMs: 130 };
    this._ready = this._load();
  }
  async _load() {
    const meta = this.meta ?? await (await fetch(`${this.dir}/capas.json`)).json();
    const [W, H] = meta.size;
    Object.assign(this.root.style, { position: 'relative', aspectRatio: `${W}/${H}`, containerType: 'size' });
    const mk = (file, r) => {
      const im = new Image(); im.src = this.files?.[file] ?? `${this.dir}/${file}`; im.decoding = 'async'; im.draggable = false;
      const s = im.style; s.position = 'absolute'; s.pointerEvents = 'none';
      if (r) { s.left = `${r[0] / W * 100}%`; s.top = `${r[1] / H * 100}%`; s.width = `${r[2] / W * 100}%`; s.height = `${r[3] / H * 100}%`; s.opacity = 0; }
      else { s.inset = 0; s.width = '100%'; s.height = '100%'; }
      this.root.appendChild(im); return im.decode().then(() => im);
    };
    this.base = await mk(meta.base);
    this.mouth = await mk(meta.layers.boca_abierta.file, meta.layers.boca_abierta.rect);
    this.eyes = await mk(meta.layers.ojos_cerrados.file, meta.layers.ojos_cerrados.rect);
    this._scheduleBlink();
    return this;
  }
  get ready() { return this._ready; }
  _emit() { this.onState?.({ mouthOpen: this.mouthOpen, blinking: this.blinking }); }
  setMouth(v) { if (v !== this.mouthOpen) { this.mouthOpen = v; this.mouth.style.opacity = v ? 1 : 0; this._emit(); } }
  blink() {
    if (this.blinking) return; this.blinking = true; this.eyes.style.opacity = 1; this._emit();
    setTimeout(() => { this.blinking = false; this.eyes.style.opacity = 0; this._emit(); }, this.cfg.blinkMs);
  }
  _scheduleBlink() {
    const { blinkMin: a, blinkMax: b } = this.cfg;
    this._blinkT = setTimeout(() => { this.blink(); this._scheduleBlink(); }, a + Math.random() * (b - a));
  }
  // Conecta cualquier AudioNode (voz TTS, micrófono, <audio>) sin alterar su salida.
  attach(ctx, node) {
    const an = ctx.createAnalyser(); an.fftSize = 1024; node.connect(an);
    const buf = new Float32Array(an.fftSize); let since = 0;
    const tick = (t) => {
      an.getFloatTimeDomainData(buf);
      let s = 0; for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
      const rms = Math.sqrt(s / buf.length);
      const want = this.mouthOpen ? rms > this.cfg.close : rms > this.cfg.open;
      if (want !== this.mouthOpen && t - since >= this.cfg.minHold) { this.setMouth(want); since = t; }
      this._raf = requestAnimationFrame(tick);
    };
    this._raf = requestAnimationFrame(tick);
  }
  destroy() { cancelAnimationFrame(this._raf); clearTimeout(this._blinkT); this.root.replaceChildren(); }
}
