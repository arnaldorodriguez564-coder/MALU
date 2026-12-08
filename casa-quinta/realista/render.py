"""Fotos de casa.blend con Cycles.  Uso: python render.py [vista ...] [--noche] [--muestras N] [--ancho N]"""
import bpy, math, os, sys
from mathutils import Vector
AQUI = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d
muestras, ancho, noche = opt("--muestras", 128), opt("--ancho", 1600), "--noche" in args
vistas = [a for a in args if not a.startswith("--") and not a.replace(".", "").isdigit()] or ["salon"]
bpy.ops.wm.open_mainfile(filepath=os.path.join(AQUI, "casa.blend"))
sys.path.insert(0, AQUI)
SEP = 15.5
# cámaras: (posición, punto mirado, lente mm) en coordenadas del plano (x, y, z)
CAM = {
    "salon":   ((7.35, 3.35, 1.55), (2.2, 2.5, 0.8), 20),
    "salon2":  ((0.6, 0.5, 1.5), (4.6, 3.2, 0.9), 20),
    "comedor": ((3.3, 0.6, 1.45), (6.6, 2.6, 0.8), 22),
    "quincho": ((8.4, 0.5, 1.6), (11.0, 2.2, 1.0), 18),
    "estar":   ((4.2, 3.6, 1.5), (1.2, 5.8, 0.9), 22),
    "suite":   ((7.0 + SEP, 3.45, 1.6), (4.3 + SEP, 5.0, 0.7), 18),
    "dormitorio": ((3.6, 3.35, 1.6), (0.8, 5.0, 0.6), 18),
    "sala_pa": ((4.35 + SEP, 0.4, 1.5), (6.6 + SEP, 2.6, 0.75), 18),
    "mini_cocina": ((8.2 + SEP, 2.5, 1.6), (11.5 + SEP, 1.7, 1.0), 18),
    "aerea_pb": ((5.9, -6.5, 11.5), (5.9, 3.2, 0.0), 26),
    "aerea_pa": ((5.9 + SEP, -6.5, 11.5), (5.9 + SEP, 3.2, 0.0), 26),
}
CAM["dormitorio"] = ((3.6 + SEP, 3.35, 1.6), (0.8 + SEP, 5.0, 0.6), 18)
from luces import luz_dia, luz_noche, ajustes_render
sc = bpy.context.scene
(luz_noche if noche else luz_dia)()
ajustes_render(); sc.cycles.samples = muestras
sc.render.resolution_x = ancho; sc.render.resolution_y = int(ancho * 9 / 16)
cam = bpy.data.objects.get("camara") or bpy.data.objects.new("camara", bpy.data.cameras.new("camara"))
if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
sc.camera = cam
os.makedirs(os.path.join(AQUI, "fotos"), exist_ok=True)
for v in vistas:
    (px, py, pz), (tx, ty, tz), lente = CAM[v]
    for o in bpy.data.objects:  # vista aérea: casa de muñecas, sin cielorrasos
        if "cielorraso" in o.name: o.hide_render = v.startswith("aerea")
    cam.location = (px, py, pz); cam.data.lens = lente; cam.data.clip_start = 0.05
    cam.rotation_euler = (Vector((tx, ty, tz)) - Vector((px, py, pz))).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(AQUI, "fotos", f"{v}{'_noche' if noche else ''}.jpg")
    sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 90
    bpy.ops.render.render(write_still=True)
    print("foto", sc.render.filepath, flush=True)
