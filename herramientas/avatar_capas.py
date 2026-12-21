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

# Tomas de cuerpo entero: la cabeza es ~0.42x de la de los bustos y no se registra por plantilla.
# (cuello_x, cuello_y, escala_cabeza) medidos a mano sobre los sprites del kit V4.
MANUAL = {"cuerpo_completo": (516, 290, 0.42), "sentada": (400, 235, 0.42)}

def registrar(d, pre, neutral_rgba):
    """Localiza la cabeza de cada sprite respecto a `neutral` (plantilla de borde + búsqueda de escala)
    y devuelve el punto del cuello en coordenadas de cada sprite."""
    import glob
    def gray(a):
        al = a[..., 3:] / 255
        return cv2.GaussianBlur(cv2.cvtColor((a[..., :3] * al).astype("uint8"), cv2.COLOR_RGB2GRAY), (0, 0), 1.2)
    X0, Y0, X1, Y1 = 250, 0, 780, 420
    T = gray(neutral_rgba)[Y0:Y1, X0:X1]; out = {}
    for f in sorted(glob.glob(str(d / f"{pre}_*.png"))):
        name = pathlib.Path(f).stem[len(pre) + 1:]
        if name in MANUAL:
            x, y, hs = MANUAL[name]; out[name] = dict(neck=[x, y], hs=hs, score=None); continue
        g = gray(np.array(Image.open(f).convert("RGBA")).astype(np.float32)); best = (-1,)
        for sc in np.concatenate([np.linspace(0.9, 1.15, 11)]):
            r = cv2.resize(g, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
            _, mv, _, ml = cv2.minMaxLoc(cv2.matchTemplate(r, T, cv2.TM_CCOEFF_NORMED))
            if mv > best[0]: best = (mv, sc, ml)
        mv, sc, (lx, ly) = best
        out[name] = dict(neck=[round((lx + 512 - X0) / sc), round((ly + 490 - Y0) / sc)], hs=round(1 / sc, 3), score=round(float(mv), 3))
    return out

def main(d, pre, out):
    d, out = pathlib.Path(d), pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    n, hb, pa = (load(d, pre, s) for s in ("neutral", "hablando", "parpadeo"))
    capas = {}
    for nombre, src, box, kw in (("boca_abierta", hb, BOX_BOCA, {}),
                                  ("ojos_cerrados", pa, BOX_OJOS, dict(union=True, grow=8))):
        p, rect = patch(src, mask(n, src, box, **kw))
        Image.fromarray(p.clip(0, 255).astype("uint8")).save(out / f"{nombre}.webp", lossless=True)
        capas[nombre] = dict(file=f"{nombre}.webp", rect=rect)
    reg = registrar(d, pre, n)
    estados = {}
    for name, r in reg.items():
        if name in ("hablando", "parpadeo", "parpadeo_hablando"): continue   # son variantes de neutral: viven como parches
        Image.open(d / f"{pre}_{name}.png").convert("RGBA").save(out / f"{name}.webp", quality=88, method=6)
        estados[name] = dict(file=f"{name}.webp", neck=r["neck"], hs=r["hs"], parches=(name not in MANUAL), registro=r["score"])
    meta = dict(size=[1024, 1536], base=estados["neutral"]["file"], states=estados, layers=capas)
    (out / "capas.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 4: raise SystemExit(__doc__)
    main(*sys.argv[1:])
