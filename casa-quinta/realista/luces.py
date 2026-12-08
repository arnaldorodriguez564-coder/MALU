"""Iluminación de casa.blend: día (cielo y sol de tarde que entra por el frente) y noche (lámparas cálidas)."""
import bpy, json, math, os
from mathutils import Vector
AQUI = os.path.dirname(os.path.abspath(__file__))
DIR = os.environ.get("CASA_DIR", AQUI)   # carpeta de la versión (lamparas.json)


def lin(rgb):
    return tuple(((c / 255) ** 2.2) for c in rgb) + (1.0,)


def luz_dia():
    w = bpy.data.worlds.get("cielo") or bpy.data.worlds.new("cielo"); bpy.context.scene.world = w
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type not in ("OUTPUT_WORLD",): nt.nodes.remove(n)
    sky = nt.nodes.new("ShaderNodeTexSky")
    try: sky.sky_type = "NISHITA"
    except Exception: pass
    elev, azim = math.radians(40), math.radians(200)
    for at, v in (("sun_elevation", elev), ("sun_rotation", azim), ("altitude", 300), ("air_density", 1.2), ("dust_density", 2.0), ("sun_intensity", 0.6), ("sun_disc", False)):
        if hasattr(sky, at): setattr(sky, at, v)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 0.12
    nt.links.new(sky.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], [n for n in nt.nodes if n.type == "OUTPUT_WORLD"][0].inputs[0])
    sol = bpy.data.objects.get("sol")
    if sol is None:
        sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); bpy.context.scene.collection.objects.link(sol)
    # la luz viaja hacia +y (entra por el frente) y hacia abajo, como en el visor web
    d = Vector((0.30, 0.65, -0.70)).normalized()
    sol.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sol.data.energy = 5.5; sol.data.angle = math.radians(3.0); sol.data.color = (1.0, 0.86, 0.68)
    sol.hide_render = False
    bpy.data.materials["pantalla"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    if bpy.data.materials.get("aplique"): bpy.data.materials["aplique"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    for o in bpy.data.objects:
        if o.name.startswith("noche_"): o.hide_render = True
    plafones_luz()


def plafones_luz():
    """Luz de los plafones de los cuartos sin ventana: encendida de día y de noche."""
    if not any(o.name.startswith("plafonluz_") for o in bpy.data.objects):
        for i, l in enumerate(json.load(open(os.path.join(DIR, "lamparas.json")))):
            if l["tipo"] != "plafon": continue
            ld = bpy.data.lights.new(f"plafonluz_{i}", "AREA"); ld.shape = "DISK"; ld.size = 0.3
            ld.energy = 3 * l["area"] + 10; ld.color = (1.0, 0.88, 0.74)
            ob = bpy.data.objects.new(f"plafonluz_{i}", ld); ob.location = (l["x"], l["y"], l["z"] - 0.01)
            bpy.data.collections["EXT"].objects.link(ob)


def luz_noche():
    w = bpy.data.worlds.get("noche") or bpy.data.worlds.new("noche"); bpy.context.scene.world = w
    bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.012, 0.016, 0.03, 1); bg.inputs[1].default_value = 1.0
    if bpy.data.objects.get("sol"): bpy.data.objects["sol"].hide_render = True
    bpy.data.materials["pantalla"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.0
    if bpy.data.materials.get("aplique"): bpy.data.materials["aplique"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 8.0
    if not any(o.name.startswith("noche_") for o in bpy.data.objects):
        for i, l in enumerate(json.load(open(os.path.join(DIR, "lamparas.json")))):
            if l["tipo"] == "plafon": continue
            foco = l["tipo"] == "foco"
            ld = bpy.data.lights.new(f"noche_{i}", "SPOT" if foco else "POINT")
            ld.energy = {"pie": 60, "mesa": 30, "colgante": 70, "aplique": 18, "foco": 45, "pileta": 70}[l["tipo"]]
            ld.color = {"pie": (1.0, 0.72, 0.45), "mesa": (1.0, 0.72, 0.45), "colgante": (1.0, 0.72, 0.45), "pileta": (0.75, 0.92, 1.0)}.get(l["tipo"], (1.0, 0.78, 0.55))
            ld.shadow_soft_size = 0.06
            if foco: ld.spot_size = math.radians(80); ld.spot_blend = 0.6
            ob = bpy.data.objects.new(f"noche_{i}", ld); ob.location = (l["x"], l["y"], l["z"]); bpy.data.collections["EXT"].objects.link(ob)
    for o in bpy.data.objects:
        if o.name.startswith("noche_"): o.hide_render = False
    plafones_luz()


def ajustes_render():
    bpy.context.scene.render.engine = "CYCLES"; bpy.context.scene.cycles.device = "CPU"
    bpy.context.scene.cycles.samples = 256; bpy.context.scene.cycles.use_denoising = True
    bpy.context.scene.cycles.max_bounces = 6; bpy.context.scene.cycles.diffuse_bounces = 4; bpy.context.scene.cycles.glossy_bounces = 3
    bpy.context.scene.cycles.transparent_max_bounces = 8; bpy.context.scene.cycles.caustics_reflective = False; bpy.context.scene.cycles.caustics_refractive = False
    bpy.context.scene.view_settings.view_transform = "AgX"
    try: bpy.context.scene.view_settings.look = "AgX - Base Contrast"
    except Exception: pass
    bpy.context.scene.view_settings.exposure = 0.0


