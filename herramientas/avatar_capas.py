#!/usr/bin/env python3
"""Genera capas de PNGTuber a partir de sprites completos.

Usa `neutral` como capa maestra y extrae solo las regiones que cambian de verdad
(boca abierta, ojos cerrados) como parches RGBA con borde difuminado. Así el resto
del personaje no vibra al alternar estados (las variantes son regeneraciones con
micro-deriva de textura en todo el cuerpo).

Uso: python3 herramientas/avatar_capas.py <carpeta_sprites> <prefijo> <salida>
  ej: python3 herramientas/avatar_capas.py kit/Normal/Vestido_Original Aurelia_normal assets/avatar/vestido
Requiere: pillow numpy scipy opencv-python-headless
"""
import sys, json, pathlib
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi

# Cajas de búsqueda (px sobre el lienzo 1024x1536) donde se espera cada región.
BOX_BOCA = (495, 385, 600, 445)
BOX_OJOS = (430, 290, 660, 370)

def load(d, pre, s):
    return np.array(Image.open(d / f"{pre}_{s}.png").convert("RGBA")).astype(np.float32)

def mask(a, b, box, thr=40, grow=6, feather=4, union=False, minpx=150):
    x0, y0, x1, y1 = box
    d = np.abs(a - b).max(2)
    m = np.zeros(d.shape, bool)
    m[y0:y1, x0:x1] = d[y0:y1, x0:x1] > thr
    m = ndi.binary_fill_holes(ndi.binary_closing(m, iterations=5))
    lab, k = ndi.label(m)
    if k == 0:
        raise SystemExit(f"sin diferencias en {box}: ¿sprites no alineados o caja equivocada?")
    s = ndi.sum(m, lab, range(1, k + 1))
    keep = [i + 1 for i in range(k) if s[i] >= minpx] if union else [int(np.argmax(s)) + 1]
    m = ndi.binary_dilation(np.isin(lab, keep), iterations=grow)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather)

def patch(src, m, pad=2):
    ys, xs = np.where(m > 0.004)
    x0, y0, x1, y1 = xs.min() - pad, ys.min() - pad, xs.max() + 1 + pad, ys.max() + 1 + pad
    rgba = src.copy()
    rgba[..., 3] = src[..., 3] * m
    return rgba[y0:y1, x0:x1], (int(x0), int(y0), int(x1 - x0), int(y1 - y0))

def main(d, pre, out):
    d, out = pathlib.Path(d), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    n, hb, pa = (load(d, pre, s) for s in ("neutral", "hablando", "parpadeo"))
    capas = {}
    for nombre, src, box, kw in (("boca_abierta", hb, BOX_BOCA, {}),
                                  ("ojos_cerrados", pa, BOX_OJOS, dict(union=True, grow=8))):
        p, rect = patch(src, mask(n, src, box, **kw))
        Image.fromarray(p.clip(0, 255).astype("uint8")).save(out / f"{nombre}.webp", lossless=True)
        capas[nombre] = dict(file=f"{nombre}.webp", rect=rect)
    Image.open(d / f"{pre}_neutral.png").convert("RGBA").save(out / "base.webp", quality=92, method=6)
    meta = dict(size=[1024, 1536], base="base.webp", layers=capas)
    (out / "capas.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    main(*sys.argv[1:])
