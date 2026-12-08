"""Arma recorrido_v2.html (three.js, modelo, mapas de luz y cielo en un solo archivo) para grabar el video.
Uso: python v2/web/armar.py --node-modules RUTA [--salida RUTA]"""
import base64, json, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.dirname(AQUI); REAL = os.path.dirname(V2)
args = sys.argv[1:]
nm = args[args.index("--node-modules") + 1]
salida = args[args.index("--salida") + 1] if "--salida" in args else os.path.join(V2, "recorrido_v2.html")
env = dict(os.environ, NODE_PATH=nm)
app = subprocess.run([os.path.join(nm, ".bin", "esbuild"), os.path.join(AQUI, "video.js"), "--bundle", "--minify", "--format=iife",
                      "--target=es2020", "--legal-comments=none"], capture_output=True, text=True, env=env, check=True).stdout
glb = os.path.join(V2, "web", "casa_c.glb")
b64 = lambda p: base64.b64encode(open(p, "rb").read()).decode()
datos = [f'<script type="text/plain" id="glb">{b64(glb)}</script>',
         f'<script type="text/plain" id="cielo">{b64(os.path.join(REAL, "assets", "cielo", "nubes_4k.jpg"))}</script>']
for g in ("PB", "PA", "EXT", "MUR", "VEC"):
    for m in ("dia", "noche"):      # solo hay luz de día: el mapa de noche es el mismo
        datos.append(f'<script type="text/plain" id="lm-{g}_{m}">{b64(os.path.join(V2, "lm", f"{g}_dia.jpg"))}</script>')
esc = json.load(open(os.path.join(V2, "lm", "escalas.json")))
for g in ("PB", "PA", "EXT", "MUR", "VEC"):
    esc[f"{g}_noche"] = esc[f"{g}_dia"]; esc[f"{g}_noche_medio"] = esc[f"{g}_dia_medio"]
aj = os.path.join(AQUI, "ajustes.json")
if os.path.exists(aj): esc.update(json.load(open(aj)))
html = open(os.path.join(AQUI, "plantilla.html"), encoding="utf-8").read()
html = html.replace("__ESCALAS__", json.dumps(esc)).replace("__DATOS__", "\n".join(datos)).replace("__APP__", app.replace("</script", "<\\/script"))
open(salida, "w", encoding="utf-8").write(html)
print(salida, os.path.getsize(salida) // 1024, "KB")
