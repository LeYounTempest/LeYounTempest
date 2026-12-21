#!/usr/bin/env python3
"""Exporta assets/avatar/<atuendo> a PNG de lienzo completo (1024x1536, RGBA) para PNGTuber Plus / veadotube / OBS.

  capas/       estado_<x>.png · boca_abierta__<x>.png · ojos_cerrados__<x>.png
               Todas del mismo tamaño: al arrastrarlas a la app quedan alineadas sin tocar posiciones.
               Los parches de boca/ojos vienen ya colocados y escalados para cada expresión.
  compuestos/  <x>__ojosAbiertos_bocaCerrada.png, __ojosAbiertos_bocaAbierta, __ojosCerrados_bocaCerrada, __ojosCerrados_bocaAbierta
               4 imágenes completas por expresión (sin deriva de textura: salen de la misma base). Para apps de intercambio de imagen.
Uso: python3 herramientas/avatar_exportar.py [atuendo=vestido] [salida=exportar]"""
import sys, json, pathlib
from PIL import Image
root = pathlib.Path(__file__).resolve().parent.parent
outfit = sys.argv[1] if len(sys.argv) > 1 else "vestido"; out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "exportar") / outfit
d = root / "assets/avatar" / outfit; m = json.loads((d / "capas.json").read_text()); W, H = m["size"]
(out / "capas").mkdir(parents=True, exist_ok=True); (out / "compuestos").mkdir(exist_ok=True)
patches = {k: (Image.open(d / v["file"]).convert("RGBA"), v["rect"]) for k, v in m["layers"].items()}
def colocar(img, rect, st):   # punto de neutral → estado: cuello + (p - (512,490))·hs   (mismo cálculo que el reproductor)
    x, y, w, h = rect; k = st["hs"]; lienzo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lienzo.alpha_composite(img.resize((max(1, round(w * k)), max(1, round(h * k))), Image.LANCZOS), (round(st["neck"][0] + (x - 512) * k), round(st["neck"][1] + (y - 490) * k)))
    return lienzo
for name, st in m["states"].items():
    base = Image.open(d / st["file"]).convert("RGBA"); base.save(out / "capas" / f"estado_{name}.png", optimize=True)
    if not st["parches"]: continue
    boca = colocar(*patches["boca_abierta"], st); ojos = colocar(*patches["ojos_cerrados"], st)
    boca.save(out / "capas" / f"boca_abierta__{name}.png", optimize=True); ojos.save(out / "capas" / f"ojos_cerrados__{name}.png", optimize=True)
    for oc in (0, 1):
        for ba in (0, 1):
            im = base.copy()
            if oc: im.alpha_composite(ojos)
            if ba: im.alpha_composite(boca)
            im.save(out / "compuestos" / f"{name}__{'ojosCerrados' if oc else 'ojosAbiertos'}_{'bocaAbierta' if ba else 'bocaCerrada'}.png", optimize=True)
print(out, sum(1 for _ in out.rglob("*.png")), "PNG")
