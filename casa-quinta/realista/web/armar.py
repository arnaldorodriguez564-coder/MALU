"""Arma modelo_3d_realista.html: un solo archivo (three.js, modelo, mapas de luz) que se abre con doble clic, sin internet.

Uso: python web/armar.py [--node-modules RUTA]   (necesita node con esbuild y three@0.160 en esa carpeta)
"""
import base64, json, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); REAL = os.path.dirname(AQUI); CASA = os.path.dirname(REAL)
args = sys.argv[1:]
nm = args[args.index("--node-modules") + 1] if "--node-modules" in args else os.path.join(AQUI, "node_modules")
salida = args[args.index("--salida") + 1] if "--salida" in args else os.path.join(CASA, "modelo_3d_realista.html")
LMD = args[args.index("--lm") + 1] if "--lm" in args else os.path.join(REAL, "lm")
env = dict(os.environ, NODE_PATH=nm)
app = subprocess.run([os.path.join(nm, ".bin", "esbuild"), os.path.join(AQUI, "app.js"), "--bundle", "--minify", "--format=iife",
                      "--target=es2020", "--legal-comments=none"], capture_output=True, text=True, env=env, check=True).stdout
glb = os.path.join(AQUI, "casa_c.glb") if os.path.exists(os.path.join(AQUI, "casa_c.glb")) else os.path.join(AQUI, "casa.glb")
b64 = lambda p: base64.b64encode(open(p, "rb").read()).decode()
datos = [f'<script type="text/plain" id="glb">{b64(glb)}</script>']
for k in ("PB_dia", "PB_noche", "PA_dia", "PA_noche", "EXT_dia", "EXT_noche"):
    datos.append(f'<script type="text/plain" id="lm-{k}">{b64(os.path.join(LMD, k + ".jpg"))}</script>')
esc = json.load(open(os.path.join(LMD, "escalas.json")))
esc.update(json.load(open(os.path.join(AQUI, "ajustes.json"))) if os.path.exists(os.path.join(AQUI, "ajustes.json")) else {})
html = open(os.path.join(AQUI, "plantilla.html"), encoding="utf-8").read()
html = (html.replace("__MUEBLES__", open(os.path.join(CASA, "muebles.json"), encoding="utf-8").read())
        .replace("__ESCALAS__", json.dumps(esc)).replace("__DATOS__", "\n".join(datos)).replace("__APP__", app.replace("</script", "<\\/script")))
open(salida, "w", encoding="utf-8").write(html)
print(salida, os.path.getsize(salida) // 1024, "KB")
