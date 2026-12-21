#!/usr/bin/env python3
"""Empaqueta avatar/ + assets/avatar/<outfit> en un único HTML autocontenido (sin servidor, sin fetch)."""
import sys, json, base64, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
outfit = sys.argv[1] if len(sys.argv) > 1 else "vestido"
d = root / "assets/avatar" / outfit
meta = json.loads((d / "capas.json").read_text())
files = {f: "data:image/webp;base64," + base64.b64encode((d / f).read_bytes()).decode()
         for f in [*[s["file"] for s in meta["states"].values()], *[l["file"] for l in meta["layers"].values()]]}
js = (root / "avatar/aurelia-avatar.js").read_text().replace("export class", "class")
html = (root / "avatar/index.html").read_text()
embed = f"window.__EMBED__ = {{ meta: {json.dumps(meta)}, files: {json.dumps(files)}, onState: null }};\n{js}\n"
html = html.replace("import { AureliaAvatar } from './aurelia-avatar.js';", "")
html = html.replace('<script type="module">', f'<script type="module">\n{embed}', 1)
html = html.replace("{ onState: s =>", "{ onState: s =>", 1)
out = root / f"avatar/aurelia-{outfit}-demo.html"; out.write_text(html); print(out, round(out.stat().st_size / 1024), "KB")
