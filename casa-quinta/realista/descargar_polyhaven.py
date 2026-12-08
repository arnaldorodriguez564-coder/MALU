"""Descarga modelos y texturas CC0 de Poly Haven (polyhaven.com) a ./assets.
Uso: python descargar_polyhaven.py modelos id1 id2 ...   |   python descargar_polyhaven.py texturas id1 ...
"""
import json, os, sys, urllib.request
UA = {"User-Agent": "casa-quinta-modelo/1.0"}
from concurrent.futures import ThreadPoolExecutor
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
def get(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0: return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r, open(dest, "wb") as f: f.write(r.read())
def api(i):
    return json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{i}", headers=UA)))
def modelo(i, res="1k"):
    g = api(i)["gltf"][res]["gltf"]
    d = os.path.join(BASE, "modelos", i)
    get(g["url"], os.path.join(d, f"{i}.gltf"))
    for rel, f in g["include"].items(): get(f["url"], os.path.join(d, rel))
    return i
def textura(i, res="1k"):
    f = api(i); d = os.path.join(BASE, "texturas", i)
    for k, n in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        if k in f and res in f[k]: get(f[k][res]["jpg"]["url"], os.path.join(d, f"{n}.jpg"))
    return i
if __name__ == "__main__":
    tipo, ids = sys.argv[1], sys.argv[2:]
    res = os.environ.get("RES", "1k")
    fn = modelo if tipo == "modelos" else textura
    def uno(i):
        try: fn(i, res); return "ok " + i
        except Exception as e: return f"FALLO {i}: {e!r}"
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(uno, ids): print(r)
