"""Fotos de prueba de la versión 2 (v2/casa.blend).  Uso: python render_v2.py vista ... [--muestras N] [--ancho N] [--noche]"""
import bpy, os, sys
from mathutils import Vector
AQUI = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.join(AQUI, "v2")
os.environ["CASA_DIR"] = V2; sys.path.insert(0, AQUI)
args = sys.argv[1:]
def opt(k, d): return type(d)(args[args.index(k) + 1]) if k in args else d
muestras, ancho, noche = opt("--muestras", 32), opt("--ancho", 960), "--noche" in args
vistas = [a for a in args if not a.startswith("--") and not a.replace(".", "").isdigit()]
CAM = {
    "jardin":   ((6.0, -30.0, 1.7), (6.5, 0.0, 2.6), 20),
    "piscina":  ((6.3, -9.5, 1.6), (11.9, -9.6, 1.2), 18),
    "fachada":  ((5.9, -10.0, 1.6), (5.9, 3.0, 3.2), 18),
    "frente":   ((6.0, -45.0, 1.6), (6.0, -35.85, 1.4), 20),
    "aerea":    ((-9.0, -32.0, 19.0), (6.0, -12.0, 0.0), 20),
    "quincho":  ((9.6, 1.6, 1.6), (10.4, -6.0, 0.7), 18),
    "deck":     ((7.0, -8.5, 1.6), (10.0, 0.5, 1.4), 18),
}
bpy.ops.wm.open_mainfile(filepath=os.path.join(V2, "casa.blend"))
from luces import luz_dia, luz_noche, ajustes_render
sc = bpy.context.scene
(luz_noche if noche else luz_dia)(); ajustes_render(); sc.cycles.samples = muestras
sc.render.resolution_x = ancho; sc.render.resolution_y = int(ancho * 9 / 16)
cam = bpy.data.objects.new("camara", bpy.data.cameras.new("camara")); sc.collection.objects.link(cam); sc.camera = cam
os.makedirs(os.path.join(V2, "fotos"), exist_ok=True)
for v in vistas:
    (px, py, pz), (tx, ty, tz), lente = CAM[v]
    cam.location = (px, py, pz); cam.data.lens = lente; cam.data.clip_start = 0.05; cam.data.clip_end = 400
    cam.rotation_euler = (Vector((tx, ty, tz)) - Vector((px, py, pz))).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(V2, "fotos", f"{v}{'_noche' if noche else ''}.jpg")
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 88
    bpy.ops.render.render(write_still=True); print("foto", sc.render.filepath, flush=True)
