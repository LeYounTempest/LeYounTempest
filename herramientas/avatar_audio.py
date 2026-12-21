#!/usr/bin/env python3
"""Genera voz.wav (espeak-ng, voz de prueba) y datos.json (RMS a 60 Hz + línea de tiempo de estados) para avatar_render.js.
Sustituye `lines` por tu guion; si ya tienes tu voz grabada, calcula el RMS de tu WAV (mono) y rellena `timeline` a mano.
Requiere: espeak-ng, numpy."""
import subprocess, json, wave, numpy as np
# (expresión mientras habla, texto). Estilo PNGtuber: la pose cambia de golpe (con salto) y la boca/parpadeo funcionan en todas.
lines = [("neutral", "Soy Aurelia. Una dragona ancestral."),
         ("pensativa", "Durante siglos custodié tesoros imposibles."),
         ("enfado", "Ahora tengo que custodiar la RAM de LeYoun."),
         ("triste", "Y me temo que es una tarea bastante más difícil."),
         ("contenta", "Gracias por ver. Soy Aurelia, de LeYounTempest.")]
sr, gap, lead = 22050, 0.5, 0.5
chunks, tl, t = [np.zeros(int(lead * sr), np.int16)], [], lead
for i, (st, tx) in enumerate(lines):
    subprocess.run(["espeak-ng", "-v", "es-419+f4", "-s", "148", "-p", "52", "-w", f"l{i}.wav", tx], check=True)
    w = wave.open(f"l{i}.wav"); assert w.getframerate() == sr; a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    tl.append(dict(state=st, text=tx, t0=round(t, 3), t1=round(t + len(a) / sr, 3)))
    chunks += [a, np.zeros(int(gap * sr), np.int16)]; t += len(a) / sr + gap
chunks.append(np.zeros(int(1.2 * sr), np.int16)); y = np.concatenate(chunks)   # cola
y = (y.astype(np.float32) / np.abs(y).max() * 0.85 * 32767).astype(np.int16)
w = wave.open("voz.wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes()); w.close()
f = y.astype(np.float32) / 32768; hop, win = sr / 60, int(0.023 * sr)
rms = [float(np.sqrt(np.mean(f[max(0, int(k * hop) - win):int(k * hop) + 1] ** 2) + 1e-12)) for k in range(int(len(y) / sr * 60))]
json.dump(dict(dur=len(y) / sr, fps=60, rms=rms, timeline=tl), open("datos.json", "w"))
