"""Construye en Blender la residencia tipo quinta, con medidas de planta_baja.json / planta_alta.json
y los muebles de muebles.json (los mismos que revisa validar_muebles.py).

Coordenadas: x, y del plano en metros (origen abajo a la izquierda, frente en y = 0), z = altura.
La planta alta se arma al lado (x + 15,5 m), igual que en el visor web, para recorrer cada planta por separado.
Modelos y texturas: Poly Haven (CC0), en assets/ (ver descargar_polyhaven.py y preparar_texturas.py).

Uso:  python construir.py            -> guarda casa.blend
"""
import bpy, bmesh, json, math, os, random
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
CASA = os.path.dirname(AQUI)
T, H, PUERTA_ALTO, SEP = 0.15, 2.70, 2.10, 15.5
TEX = json.load(open(os.path.join(AQUI, "tex", "tamanos.json")))
PH = os.path.join(AQUI, "assets", "modelos")
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene


def lin(rgb):  # sRGB 0-255 -> lineal
    return tuple(((c / 255) ** 2.2) for c in rgb) + (1.0,)


# ===================================================================== materiales
MATS = {}


def mat_tex(nombre, rough=None, norm=0.4, base=None, metal=0.0):
    """Material con texturas de tex/<base or nombre>_*.jpg; la escala real va en un nodo Mapping."""
    base = base or nombre
    m = bpy.data.materials.new(nombre); nt = m.node_tree
    P = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    s = 1 / TEX[base]; mp.inputs["Scale"].default_value = (s, s, 1)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])

    def img(k, noncolor):
        f = os.path.join(AQUI, "tex", f"{base}_{k}.jpg")
        if not os.path.exists(f): return None
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(f, check_existing=True)
        if noncolor: n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs[0], n.inputs[0]); return n
    d = img("diff", False); nt.links.new(d.outputs[0], P.inputs["Base Color"])
    r = img("rough", True)
    if r is not None and rough is None: nt.links.new(r.outputs[0], P.inputs["Roughness"])
    else: P.inputs["Roughness"].default_value = rough if rough is not None else 0.7
    n = img("nor", True)
    if n is not None and norm > 0:
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = norm
        nt.links.new(n.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], P.inputs["Normal"])
    P.inputs["Metallic"].default_value = metal
    MATS[nombre] = m; return m


def mat_color(nombre, rgb, rough=0.5, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(nombre); P = m.node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value = lin(rgb); P.inputs["Roughness"].default_value = rough
    P.inputs["Metallic"].default_value = metal
    if coat: P.inputs["Coat Weight"].default_value = coat
    MATS[nombre] = m; return m


def mat_vidrio():
    """Vidrio que deja pasar el sol (los rayos de sombra lo atraviesan) y refleja un poco."""
    m = bpy.data.materials.new("vidrio"); nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL": nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMixShader")
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.02
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (0.97, 0.99, 1, 1)
    mx2 = nt.nodes.new("ShaderNodeMixShader"); mx2.inputs[0].default_value = 0.08
    nt.links.new(tr.outputs[0], mx2.inputs[1]); nt.links.new(gl.outputs[0], mx2.inputs[2])
    mx.inputs[0].default_value = 0.0
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(mx2.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    MATS["vidrio"] = m; return m


def mat_pantalla():
    """Pantalla de lino de las lámparas: de día tela; de noche brilla (Emission Strength se cambia al hornear)."""
    m = mat_tex("pantalla", rough=0.9, norm=0.2, base="lino")
    P = m.node_tree.nodes["Principled BSDF"]
    P.inputs["Emission Color"].default_value = lin((255, 196, 130))
    P.inputs["Emission Strength"].default_value = 0.0
    P.inputs["Subsurface Weight"].default_value = 0.0
    return m


for n in ("piso_roble", "pared", "cielo", "roble", "lino", "tela_sofa", "tela_mostaza", "tela_salvia", "algodon",
          "yute", "lana_salvia", "lana_crema", "piso_bano", "azulejo", "piso_balcon", "ladrillo", "cesped", "concreto"):
    mat_tex(n, norm={"pared": 0.15, "cielo": 0.08, "piso_roble": 0.35}.get(n, 0.4),
            rough={"pared": 0.92, "cielo": 0.95}.get(n))
mat_color("blanco", (236, 233, 226), 0.45)          # laca blanca de roperos y zócalos
mat_color("verde", (169, 196, 164), 0.42, coat=0.1)  # muebles de cocina verde claro
mat_color("negro", (30, 29, 28), 0.4, 0.6)            # marcos de aluminio y herrajes
mat_color("acero", (200, 202, 204), 0.25, 1.0)
mat_color("laton", (200, 160, 95), 0.3, 1.0)
mat_color("loza", (246, 246, 244), 0.08, coat=0.6)
mat_color("vidrio_negro", (14, 14, 15), 0.08, coat=0.8)
mat_color("ceramica", (232, 226, 214), 0.35)
mat_color("espejo", (240, 240, 240), 0.02, 1.0)
mat_color("hoja_eucalipto", (120, 145, 118), 0.6)
mat_color("tallo", (90, 70, 50), 0.7)
mat_color("flor", (244, 240, 228), 0.6)
mat_color("flor2", (226, 170, 80), 0.6)
for i, c in enumerate([(120, 140, 112), (190, 128, 74), (226, 216, 196), (84, 98, 106), (160, 72, 56), (206, 172, 92), (58, 70, 60)]):
    mat_color(f"tapa{i}", c, 0.7)
mat_color("paginas", (240, 232, 214), 0.9)
mat_vidrio(); mat_pantalla()
_pl = mat_color("plafon", (250, 248, 244), 0.3)
_pl.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = lin((255, 236, 210))
_pl.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.0
M = MATS

# ===================================================================== geometría básica
COL = {}
for k in ("PB", "PA", "EXT", "BIBLIO"):
    c = bpy.data.collections.new(k); escena.collection.children.link(c); COL[k] = c
COL["BIBLIO"].hide_render = True


def uv_planar(me, escala=1.0):
    """UV en metros proyectando cada cara sobre su plano dominante (sirve para muros, pisos y muebles)."""
    if not me.uv_layers: me.uv_layers.new(name="UVMap")
    uv = me.uv_layers[0].data
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for li in p.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if ax == 2: uv[li].uv = (v.x / escala, v.y / escala)
            elif ax == 1: uv[li].uv = (v.x / escala, v.z / escala)
            else: uv[li].uv = (v.y / escala, v.z / escala)


def objeto(nombre, bm, mats, col, uv=True):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    if uv: uv_planar(me)
    ob = bpy.data.objects.new(nombre, me); col.objects.link(ob); return ob


def caja(col, x0, y0, z0, x1, y1, z1, mat, nombre="caja", bev=0.0, seg=3, sub=0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, z1 - z0), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), verts=bm.verts)
    if bev > 0:
        bev = min(bev, (x1 - x0) / 2.01, (y1 - y0) / 2.01, (z1 - z0) / 2.01)
        bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bev, segments=seg, profile=0.5, affect="EDGES")
    ob = objeto(nombre, bm, [mat], col)
    if sub:
        md = ob.modifiers.new("sub", "SUBSURF"); md.levels = md.render_levels = sub
    if bev > 0 or sub:
        for p in ob.data.polygons: p.use_smooth = True
    return ob


def girar(ob, ang, eje):
    """Gira la malla sobre su propio centro."""
    pts = [v.co for v in ob.data.vertices]
    c = sum(pts, Vector()) / len(pts)
    ob.data.transform(Matrix.Translation(c) @ Matrix.Rotation(ang, 4, eje) @ Matrix.Translation(-c))


def plano(col, x0, y0, x1, y1, z, mat, nombre, abajo=False):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]
    f = bm.faces.new(vs if not abajo else vs[::-1]); bm.normal_update()
    return objeto(nombre, bm, [mat], col)


def cil(col, r, h, x, y, z0, mat, seg=24, r2=None, nombre="cil", tapa=True, suave=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=tapa, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bmesh.ops.translate(bm, vec=(x, y, z0 + h / 2), verts=bm.verts)
    ob = objeto(nombre, bm, [mat], col)
    if suave:
        for p in ob.data.polygons: p.use_smooth = abs(p.normal.z) < 0.9
    return ob


def esfera(col, r, x, y, z, mat, esc=(1, 1, 1), seg=20, nombre="esf"):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    bmesh.ops.scale(bm, vec=esc, verts=bm.verts); bmesh.ops.translate(bm, vec=(x, y, z), verts=bm.verts)
    ob = objeto(nombre, bm, [mat], col)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


# ---------------------------------------------------------------- modelos de Poly Haven
_biblio = {}
_ph_id = [0]


def ph_original(i):
    if i in _biblio: return _biblio[i]
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(PH, i, f"{i}.gltf"))
    nuevos = [o for o in bpy.data.objects if o not in antes]
    for o in nuevos:
        for c in list(o.users_collection): c.objects.unlink(o)
        COL["BIBLIO"].objects.link(o)
    mallas = [o for o in nuevos if o.type == "MESH"]
    _biblio[i] = mallas; return mallas


def ph(col, i, W=None, D=None, Hh=None, x=0, y=0, z=0, rot=0.0, uniforme=True, filtro=None, escala=None):
    """Copia del modelo i (malla propia, para su mapa de luz) ajustada a W x D (y alto Hh), apoyada en z."""
    partes = []
    for o in ph_original(i):
        if filtro and not filtro(o): continue
        me = o.data.copy(); me.transform(o.matrix_world)
        # cada pieza escaneada se marca: su UV propia sirve de mapa de luz (ver hornear.py)
        _ph_id[0] += 1; at = me.attributes.new("ph_id", "INT", "FACE")
        at.data.foreach_set("value", [_ph_id[0]] * len(me.polygons))
        n = bpy.data.objects.new(i, me); col.objects.link(n); partes.append(n)
    if rot:
        R = Matrix.Rotation(rot, 4, "Z")
        for p in partes: p.data.transform(R)
    pts = [v.co for p in partes for v in p.data.vertices]
    mn = Vector([min(v[k] for v in pts) for k in range(3)]); mx = Vector([max(v[k] for v in pts) for k in range(3)])
    dim = mx - mn
    if escala is not None: s = Vector((escala, escala, escala))
    else:
        sx = W / dim.x if W else None; sy = D / dim.y if D else None; sz = Hh / dim.z if Hh else None
        if uniforme:
            k = min(v for v in (sx, sy, sz) if v); s = Vector((k, k, k))
        else:
            k = [v for v in (sx, sy, sz) if v]; avg = sum(k) / len(k)
            s = Vector((sx or avg, sy or avg, sz or avg))
    c = Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
    M_ = Matrix.Translation(Vector((x, y, z))) @ Matrix.Diagonal((s.x, s.y, s.z, 1)) @ Matrix.Translation(-c)
    for p in partes: p.data.transform(M_)
    return partes


def unir(partes, nombre, col):
    """Aplica modificadores y une las piezas de un mueble en un solo objeto."""
    partes = [p for p in partes if p is not None]
    if not partes: return None
    dg = bpy.context.evaluated_depsgraph_get()
    for p in partes:
        if p.modifiers:
            ev = p.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev)
            old = p.data; p.modifiers.clear(); p.data = me; bpy.data.meshes.remove(old)
    bpy.ops.object.select_all(action="DESELECT")
    for p in partes: p.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]
    if len(partes) > 1: bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active; ob.name = nombre
    # uv principal se llama UVMap en todas (las de Poly Haven ya la traen)
    if ob.data.uv_layers: ob.data.uv_layers[0].name = "UVMap"
    return ob


# ===================================================================== planos
def cargar(archivo, clave):
    d = json.load(open(os.path.join(CASA, archivo), encoding="utf-8"))
    cuartos = []
    for c in d["cuartos"]:
        n = c["nombre"]
        if n == "Balcón": n = "Balcón izq." if c["x"] == 0 else "Balcón der."
        tipo = "balcon" if c.get("exterior") else "bano" if n.startswith("Baño") or n.startswith("Lav") else "social"
        cuartos.append(dict(n=n, x=c["x"], y=c["y"], w=c["ancho"], l=c["largo"], ext=c.get("exterior", False), tipo=tipo))
    ab = []
    for p in d["puertas"]:
        ab.append(dict(x=p["x"], y=p["y"], m=p["muro"], w=p["ancho"], kind="vano" if p.get("tipo") == "vano" else "puerta",
                       abre=p.get("abre", "+"), bis=p.get("bisagra", "inicio")))
    for v in d.get("ventanas", []):
        ab.append(dict(x=v["x"], y=v["y"], m=v["muro"], w=v["ancho"], kind="ventana", alto=v["alto"], ante=v["antepecho"]))
    return dict(clave=clave, cuartos=cuartos, ab=ab, off=0 if clave == "PB" else SEP)


PLANOS = [cargar("planta_baja.json", "PB"), cargar("planta_alta.json", "PA")]


def interior_en(plan, x, y):
    for c in plan["cuartos"]:
        if not c["ext"] and c["x"] < x < c["x"] + c["w"] and c["y"] < y < c["y"] + c["l"]: return c
    return None


def construir_planta(plan):
    col, o, clave = COL[plan["clave"]], plan["off"], plan["clave"]
    piezas_muro, piezas_zoc, piezas_marco, piezas_vid, piezas_cort = [], [], [], [], []
    # ---- losa, pisos y cielorrasos
    xs = [c["x"] for c in plan["cuartos"]] + [c["x"] + c["w"] for c in plan["cuartos"]]
    ys = [c["y"] for c in plan["cuartos"]] + [c["y"] + c["l"] for c in plan["cuartos"]]
    caja(col, min(xs) - T / 2 + o, min(ys) - T / 2, -0.22, max(xs) + T / 2 + o, max(ys) + T / 2, -0.003, M["concreto"], f"{clave}_losa")
    pisos = {"social": "piso_roble", "bano": "piso_bano", "balcon": "piso_balcon"}
    por_mat = {}
    for c in plan["cuartos"]:
        p = plano(col, c["x"] + o, c["y"], c["x"] + c["w"] + o, c["y"] + c["l"], 0.0, M[pisos[c["tipo"]]], f"{clave}_piso")
        por_mat.setdefault(pisos[c["tipo"]], []).append(p)
        if not c["ext"]:
            cp = plano(col, c["x"] + o, c["y"], c["x"] + c["w"] + o, c["y"] + c["l"], H - 0.002, M["cielo"], f"{clave}_cielo", abajo=True)
            por_mat.setdefault("cielo", []).append(cp)
    for k, ps in por_mat.items(): unir(ps, f"{clave}_{'cielorraso' if k == 'cielo' else 'piso_' + k}", col)
    # ---- muros con aberturas (mismo método que el visor web)
    lineas = {"h": {}, "v": {}}
    for c in plan["cuartos"]:
        if c["ext"]: continue
        for m, k, a, b in (("h", c["y"], c["x"], c["x"] + c["w"]), ("h", c["y"] + c["l"], c["x"], c["x"] + c["w"]),
                           ("v", c["x"], c["y"], c["y"] + c["l"]), ("v", c["x"] + c["w"], c["y"], c["y"] + c["l"])):
            lineas[m].setdefault(round(k, 3), []).append([a, b])

    def tramo(m, k, s, e, z0, z1):
        if e - s < 1e-3 or z1 - z0 <= 1e-4: return
        if m == "h": piezas_muro.append(caja(col, s + o, k - T / 2, z0, e + o, k + T / 2, z1, M["pared"]))
        else:  # 1 mm más delgados: sus caras no coinciden con los bordes de los vanos de los muros "h"
            piezas_muro.append(caja(col, k - T / 2 + 0.001 + o, s, z0, k + T / 2 - 0.001 + o, e, z1, M["pared"]))

    for m in ("h", "v"):
        for k, ivs in lineas[m].items():
            ivs.sort(); unidos = []
            for iv in ivs:
                if unidos and iv[0] <= unidos[-1][1] + 1e-6: unidos[-1][1] = max(unidos[-1][1], iv[1])
                else: unidos.append(list(iv))
            for a, b in unidos:
                ops = []
                for ab in plan["ab"]:
                    if ab["m"] != m or abs((ab["y"] if m == "h" else ab["x"]) - k) > 0.01: continue
                    cc = ab["x"] if m == "h" else ab["y"]
                    if cc + ab["w"] / 2 > a and cc - ab["w"] / 2 < b: ops.append(dict(ab, a=cc - ab["w"] / 2, b=cc + ab["w"] / 2))
                ops.sort(key=lambda q: q["a"])
                # los extremos quedan 1,5 mm dentro del muro que cruza: si la tapa coincidiera con su cara,
                # Cycles la sombrearía negra (dos caras en el mismo plano)
                cur = a - T / 2 + 0.0015
                for q in ops:
                    tramo(m, k, cur, q["a"], 0, H)
                    if q["kind"] == "puerta":
                        tramo(m, k, q["a"], q["b"], PUERTA_ALTO, H); puerta(col, plan, q, m, k)
                    elif q["kind"] == "ventana":
                        tramo(m, k, q["a"], q["b"], 0, q["ante"]); tramo(m, k, q["a"], q["b"], q["ante"] + q["alto"], H)
                        ventana(col, plan, q, m, k, piezas_marco, piezas_vid, piezas_cort)
                    cur = q["b"]
                tramo(m, k, cur, b + T / 2 - 0.0015, 0, H)
    unir(piezas_muro, f"{clave}_muros", col)
    # ---- zócalos blancos de 8 cm en la cara interior de cada local
    for c in plan["cuartos"]:
        if c["ext"]: continue
        x0, x1, y0, y1 = c["x"] + T / 2, c["x"] + c["w"] - T / 2, c["y"] + T / 2, c["y"] + c["l"] - T / 2
        for m, k, a, b, lado, cara in (("h", c["y"], x0, x1, +1, y0), ("h", c["y"] + c["l"], x0, x1, -1, y1),
                                        ("v", c["x"], y0, y1, +1, x0), ("v", c["x"] + c["w"], y0, y1, -1, x1)):
            cortes = []
            for q in plan["ab"]:
                if q["m"] != m or abs((q["y"] if m == "h" else q["x"]) - k) > 0.01: continue
                if q["kind"] == "ventana" and q["ante"] > 0: continue
                cc = q["x"] if m == "h" else q["y"]; cortes.append((cc - q["w"] / 2, cc + q["w"] / 2))
            segs, cur = [], a
            for s_, e_ in sorted(cortes):
                if e_ <= cur or s_ >= b: continue
                if s_ > cur: segs.append((cur, s_))
                cur = max(cur, e_)
            if cur < b: segs.append((cur, b))
            for s_, e_ in segs:
                if e_ - s_ < 0.02: continue
                if m == "h": piezas_zoc.append(caja(col, s_ + o, cara if lado > 0 else cara - 0.014, 0, e_ + o, cara + 0.014 if lado > 0 else cara, 0.08, M["blanco"]))
                else: piezas_zoc.append(caja(col, (cara if lado > 0 else cara - 0.014) + o, s_, 0, (cara + 0.014 if lado > 0 else cara) + o, e_, 0.08, M["blanco"]))
    unir(piezas_zoc, f"{clave}_zocalos", col)
    unir(piezas_marco, f"{clave}_aberturas", col)
    if piezas_vid: unir(piezas_vid, f"{clave}_VIDRIO", col)
    if piezas_cort: unir(piezas_cort, f"{clave}_cortinas", col)


def puerta(col, plan, q, m, k):
    """Hoja de roble abierta 90° con picaporte negro y contramarcos blancos."""
    o, s, fin = plan["off"], (-1 if q["abre"] == "-" else 1), q["bis"] == "fin"
    c = q["x"] if m == "h" else q["y"]; w = q["w"]; partes = []
    piv = c + w / 2 - 0.02 if fin else c - w / 2 + 0.02
    if m == "h":
        y0, y1 = sorted((k + s * T / 2, k + s * (T / 2 + w)))
        partes.append(caja(col, piv - 0.02 + o, y0, 0.005, piv + 0.02 + o, y1, PUERTA_ALTO - 0.01, M["roble"], bev=0.003))
        yh = k + s * (T / 2 + w - 0.08)
        for d in (-1, 1):
            partes.append(cil(col, 0.009, 0.05, piv + d * 0.045 + o, yh, 1.0, M["negro"]))
        for d in (-1, 1):  # contramarcos
            cara = k + d * T / 2
            for xx in (c - w / 2 - 0.06, c + w / 2):
                partes.append(caja(col, xx + o, min(cara, cara + d * 0.015), 0, xx + 0.06 + o, max(cara, cara + d * 0.015), PUERTA_ALTO + 0.06, M["blanco"], bev=0.003))
            partes.append(caja(col, c - w / 2 - 0.06 + o, min(cara, cara + d * 0.015), PUERTA_ALTO, c + w / 2 + 0.06 + o, max(cara, cara + d * 0.015), PUERTA_ALTO + 0.06, M["blanco"], bev=0.003))
    else:
        x0, x1 = sorted((k + s * T / 2, k + s * (T / 2 + w)))
        partes.append(caja(col, x0 + o, piv - 0.02, 0.005, x1 + o, piv + 0.02, PUERTA_ALTO - 0.01, M["roble"], bev=0.003))
        xh = k + s * (T / 2 + w - 0.08)
        for d in (-1, 1):
            partes.append(cil(col, 0.009, 0.05, xh + o, piv + d * 0.045, 1.0, M["negro"]))
        for d in (-1, 1):
            cara = k + d * T / 2
            for yy in (c - w / 2 - 0.06, c + w / 2):
                partes.append(caja(col, min(cara, cara + d * 0.015) + o, yy, 0, max(cara, cara + d * 0.015) + o, yy + 0.06, PUERTA_ALTO + 0.06, M["blanco"], bev=0.003))
            partes.append(caja(col, min(cara, cara + d * 0.015) + o, c - w / 2 - 0.06, PUERTA_ALTO, max(cara, cara + d * 0.015) + o, c + w / 2 + 0.06, PUERTA_ALTO + 0.06, M["blanco"], bev=0.003))
    unir(partes, f"{plan['clave']}_puerta", col)


def ventana(col, plan, q, m, k, marcos, vidrios, cortinas_):
    """Carpintería de aluminio negro (corrediza), vidrio, alféizar y cortinas de lino por dentro."""
    o = plan["off"]; c = q["x"]; a, b = c - q["w"] / 2, c + q["w"] / 2; z0, z1 = q["ante"], q["ante"] + q["alto"]
    f, e = 0.045, 0.06
    def put(x0, x1, za, zb, prof=e, mat=M["negro"], lista=marcos, dy=0.0):
        lista.append(caja(col, x0 + o, k - prof / 2 + dy, za, x1 + o, k + prof / 2 + dy, zb, mat, bev=0.002 if mat is M["negro"] else 0))
    put(a, b, z0, z0 + f); put(a, b, z1 - f, z1); put(a, a + f, z0, z1); put(b - f, b, z0, z1)
    hojas = max(2, round(q["w"] / 0.8))
    for i in range(1, hojas): put(c - q["w"] / 2 + i * q["w"] / hojas - 0.02, c - q["w"] / 2 + i * q["w"] / hojas + 0.02, z0, z1, 0.05)
    put(a + f, b - f, z0 + f, z1 - f, 0.008, M["vidrio"], vidrios)
    if q["ante"] > 0:  # alféizar
        marcos.append(caja(col, a - 0.05 + o, k - T / 2 - 0.03, z0 - 0.03, b + 0.05 + o, k + T / 2 + 0.04, z0, M["blanco"], bev=0.004))
    # cortinas: del lado interior
    s = 1 if interior_en(plan, c, k + 0.3) else -1
    cuarto = interior_en(plan, c, k + s * 0.3)
    ix0, ix1 = cuarto["x"] + T / 2 + 0.01, cuarto["x"] + cuarto["w"] - T / 2 - 0.01
    pw = min(0.45, 0.2 + q["w"] * 0.08); sol = 0.05 if q["ante"] > 0 else 0.0
    yc = k + s * (T / 2 + 0.08); arriba = min(H - 0.03, z1 + 0.14); abajo = 0.012
    for x0, x1 in ((max(ix0, a - pw + sol), a + sol), (b - sol, min(ix1, b + pw - sol))):
        ancho = x1 - x0; pl = max(4, round(ancho / 0.075)); nx = pl * 8; nz = 24
        bm = bmesh.new(); filas = []
        for j in range(nz + 1):
            zz = abajo + (arriba - 0.04 - abajo) * j / nz; fila = []
            for i in range(nx + 1):
                u = i / nx; xx = x0 + ancho * u
                amp = 0.028 * (1 + 0.35 * (1 - j / nz))           # se abre un poco abajo
                yy = yc + s * amp * math.sin(u * pl * 2 * math.pi) + s * 0.006 * math.sin(j * 0.7 + i * 0.3)
                fila.append(bm.verts.new((xx + o, yy, zz)))
            filas.append(fila)
        for j in range(nz):
            for i in range(nx): bm.faces.new((filas[j][i], filas[j][i + 1], filas[j + 1][i + 1], filas[j + 1][i]))
        md = bmesh.ops.solidify if False else None
        ob = objeto("cortina", bm, [M["lino"]], col)
        for p in ob.data.polygons: p.use_smooth = True
        sol_ = ob.modifiers.new("esp", "SOLIDIFY"); sol_.thickness = 0.004
        cortinas_.append(ob)
    xa, xb = max(ix0, a - pw + sol) - 0.04, min(ix1, b + pw - sol) + 0.04
    barral = cil(col, 0.011, xb - xa, 0, 0, 0, M["negro"], seg=12)
    barral.data.transform(Matrix.Translation(Vector(((xa + xb) / 2 + o, yc, arriba - 0.02))) @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Translation(Vector((0, 0, -(xb - xa) / 2))))
    cortinas_.append(barral)


# ===================================================================== muebles
MUEBLES = json.load(open(os.path.join(CASA, "muebles.json"), encoding="utf-8"))
LAMPARAS = []   # (planta, x, y, z, tipo) para la iluminación de noche


def patas(col, W, D, h, ins=0.05, r=0.02, mat=None, r2=None):
    return [cil(col, r, h, sx * (W / 2 - ins), sy * (D / 2 - ins), 0, mat or M["roble"], seg=12, r2=r2 if r2 else r * 0.75)
            for sx in (-1, 1) for sy in (-1, 1)]


def B(col, w, d, h, x, y, z0, mat, bev=0.004, sub=0, seg=3):
    return caja(col, x - w / 2, y - d / 2, z0, x + w / 2, y + d / 2, z0 + h, mat, bev=bev, sub=sub, seg=seg)


# Marco local de cada pieza: ancho W en X, fondo D en Y, frente hacia -Y, apoyada en z = 0.
def p_sofa(c, W, D, p):
    P = patas(c, W, D, 0.12, 0.09, 0.022, M["roble"])
    P.append(B(c, W, D, 0.2, 0, 0, 0.12, M["tela_sofa"], bev=0.025))
    n = 3 if W > 1.6 else 2; cw = (W - 0.3) / n; prof = D - 0.24
    for i in range(n):
        P.append(B(c, cw - 0.012, prof, 0.15, -W / 2 + 0.15 + (i + 0.5) * cw, -D / 2 + prof / 2 + 0.01, 0.31, M["tela_sofa"], bev=0.045, seg=4))
        r = B(c, cw - 0.02, 0.2, 0.44, -W / 2 + 0.15 + (i + 0.5) * cw, D / 2 - 0.14, 0.34, M["tela_sofa"], bev=0.06, seg=4)
        girar(r, -0.14, "X"); P.append(r)
    for sx in (-1, 1): P.append(B(c, 0.15, D, 0.42, sx * (W / 2 - 0.075), 0, 0.2, M["tela_sofa"], bev=0.04, seg=4))
    P.append(B(c, W - 0.3, 0.16, 0.36, 0, D / 2 - 0.08, 0.3, M["tela_sofa"], bev=0.03))
    # almohadones de Poly Haven y una manta de lana mostaza doblada sobre el brazo
    P += ph(c, "throw_pillows_01", W=min(0.95, W * 0.48), x=-W / 2 + 0.6, y=D / 2 - 0.3, z=0.42, rot=0.0)
    P.append(B(c, 0.34, D * 0.82, 0.05, W / 2 - 0.36, -0.02, 0.46, M["tela_mostaza"], bev=0.02, seg=3))
    return P


def p_sillon(c, W, D, p): return ph(c, "modern_arm_chair_01", W=W, D=D)
def p_mesa_centro(c, W, D, p): return ph(c, "modern_coffee_table_01", W=W, D=D, Hh=0.40, rot=math.pi / 2, uniforme=False)


def p_mesa_comedor(c, W, D, p):
    P = [B(c, W, D, 0.035, 0, 0, 0.715, M["roble"], bev=0.006)]
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(cil(c, 0.028, 0.715, sx * (W / 2 - 0.09), sy * (D / 2 - 0.09), 0, M["roble"], seg=16, r2=0.032))
    for sy in (-1, 1): P.append(B(c, W - 0.22, 0.022, 0.07, 0, sy * (D / 2 - 0.09), 0.645, M["roble"], bev=0.003))
    for sx in (-1, 1): P.append(B(c, 0.022, D - 0.22, 0.07, sx * (W / 2 - 0.09), 0, 0.645, M["roble"], bev=0.003))
    return P


def p_silla(c, W, D, p):
    P = []
    for sx in (-1, 1):
        P.append(cil(c, 0.016, 0.44, sx * (W / 2 - 0.05), -D / 2 + 0.06, 0, M["roble"], seg=12, r2=0.019))
        t = cil(c, 0.016, 0.84, sx * (W / 2 - 0.05), D / 2 - 0.06, 0, M["roble"], seg=12, r2=0.019); P.append(t)
    P.append(B(c, W - 0.04, D - 0.06, 0.03, 0, 0, 0.43, M["roble"], bev=0.008))
    P.append(B(c, W - 0.09, D - 0.12, 0.04, 0, -0.005, 0.46, M["lino"], bev=0.016, seg=3))
    P.append(B(c, W - 0.06, 0.022, 0.13, 0, D / 2 - 0.055, 0.66, M["roble"], bev=0.008))
    for sx in (-1, 1): P.append(B(c, 0.018, D - 0.16, 0.025, sx * (W / 2 - 0.05), 0, 0.39, M["roble"], bev=0.003))
    return P


def p_aparador(c, W, D, p):
    P = []
    for sx in (-1, 1):
        for sy in (-1, 1): P.append(cil(c, 0.018, 0.16, sx * (W / 2 - 0.06), sy * (D / 2 - 0.06), 0, M["roble"], seg=12, r2=0.013))
    P.append(B(c, W, D, 0.6, 0, 0, 0.16, M["roble"], bev=0.006))
    n = max(2, round(W / 0.45)); fw = (W - 0.04) / n
    for i in range(n):
        x = -W / 2 + 0.02 + (i + 0.5) * fw
        P.append(B(c, fw - 0.006, 0.018, 0.54, x, -D / 2 - 0.006, 0.19, M["verde"], bev=0.003))
        P.append(esfera(c, 0.014, x + (fw / 2 - 0.06) * (1 if i % 2 == 0 else -1), -D / 2 - 0.022, 0.46, M["laton"], seg=12))
    return P


def p_heladera(c, W, D, p):
    P = [B(c, W - 0.02, D - 0.05, 1.85, 0, 0.0, 0, M["acero"], bev=0.015)]
    P.append(B(c, W - 0.03, 0.01, 0.008, 0, -D / 2 + 0.02, 1.2, M["negro"], bev=0))
    for z, h in ((0.55, 0.55), (1.3, 0.35)): P.append(B(c, 0.022, 0.035, h, W / 2 - 0.08, -D / 2 + 0.005, z, M["acero"], bev=0.006))
    return P


def p_bajo(c, W, D, p, tapa=True):
    P = [B(c, W - 0.002, D - 0.08, 0.1, 0, 0.03, 0, M["negro"], bev=0)]
    P.append(B(c, W, D - 0.04, 0.76, 0, 0.01, 0.1, M["verde"], bev=0.002))
    n = max(1, round(W / 0.6)); fw = W / n
    for i in range(n):
        x = -W / 2 + (i + 0.5) * fw
        P.append(B(c, fw - 0.004, 0.019, 0.73, x, -D / 2 + 0.02, 0.115, M["verde"], bev=0.003))
        P.append(B(c, 0.16, 0.022, 0.014, x, -D / 2, 0.79, M["laton"], bev=0.004))
    if tapa: P.append(B(c, W + 0.002, D, 0.04, 0, 0, 0.86, M["roble"], bev=0.004))
    return P


def p_bajo_pileta(c, W, D, p):
    P = p_bajo(c, W, D, p)
    sw = min(0.55, W - 0.15)
    P.append(B(c, sw, 0.42, 0.003, 0, -0.01, 0.901, M["acero"], bev=0))
    P.append(B(c, sw - 0.04, 0.38, 0.004, 0, -0.01, 0.899, M["negro"], bev=0))
    P.append(cil(c, 0.022, 0.05, 0, D / 2 - 0.08, 0.9, M["laton"], seg=16))
    P.append(cil(c, 0.012, 0.28, 0, D / 2 - 0.08, 0.95, M["laton"], seg=12))
    caño = B(c, 0.022, 0.22, 0.022, 0, D / 2 - 0.19, 1.21, M["laton"], bev=0.008); P.append(caño)
    return P


def p_bajo_coccion(c, W, D, p):
    P = p_bajo(c, W, D, p)
    P.append(B(c, min(0.58, W - 0.04), 0.51, 0.006, 0, 0, 0.9, M["vidrio_negro"], bev=0.002))
    for a, b, r in ((-0.14, -0.12, 0.09), (0.14, -0.12, 0.07), (-0.14, 0.12, 0.07), (0.14, 0.12, 0.09)):
        P.append(cil(c, r, 0.001, a, b, 0.906, M["acero"], seg=32))
    P.append(B(c, W - 0.08, 0.02, 0.48, 0, -D / 2 - 0.004, 0.2, M["vidrio_negro"], bev=0.004))
    P.append(B(c, W - 0.16, 0.03, 0.02, 0, -D / 2 - 0.02, 0.64, M["acero"], bev=0.008))
    return P


def p_alacena(c, W, D, p):
    P = [B(c, W, D, 0.7, 0, 0, 1.45, M["verde"], bev=0.002)]
    n = max(1, round(W / 0.5)); fw = W / n
    for i in range(n):
        x = -W / 2 + (i + 0.5) * fw
        P.append(B(c, fw - 0.004, 0.019, 0.69, x, -D / 2 - 0.009, 1.455, M["verde"], bev=0.003))
        P.append(B(c, 0.022, 0.022, 0.12, x + (fw / 2 - 0.05) * (1 if i % 2 else -1), -D / 2 - 0.028, 1.48, M["laton"], bev=0.006))
    return P


def p_campana(c, W, D, p):
    return [B(c, W, D, 0.08, 0, 0, 1.52, M["acero"], bev=0.004), B(c, 0.32, 0.26, 1.1, 0, D / 2 - 0.13, 1.6, M["acero"], bev=0.004)]


def p_churrasquera(c, W, D, p):
    P = [B(c, W, D, 0.9, 0, 0, 0, M["ladrillo"], bev=0.004)]
    P.append(B(c, W - 0.18, 0.03, 0.5, 0, -D / 2 + 0.005, 0.22, M["vidrio_negro"], bev=0))
    for i in range(9): P.append(cil(c, 0.005, 0.001, 0, 0, 0, M["acero"]) if False else B(c, W - 0.22, 0.01, 0.008, 0, -D / 2 - 0.004, 0.6 + i * 0.03, M["acero"], bev=0))
    P.append(B(c, W + 0.04, D + 0.03, 0.05, 0, -0.015, 0.9, M["concreto"], bev=0.006))
    P.append(B(c, W * 0.82, D * 0.78, 0.55, 0, D * 0.1, 1.5, M["ladrillo"], bev=0.004))
    P.append(B(c, W * 0.45, D * 0.45, 0.66, 0, D * 0.25, 2.04, M["ladrillo"], bev=0.004))
    return P


def p_cama(c, W, D, p):
    doble = W > 1.2; P = patas(c, W, D, 0.12, 0.07, 0.025, M["roble"])
    P.append(B(c, W, D, 0.18, 0, 0, 0.12, M["roble"], bev=0.01))
    P.append(B(c, W - 0.05, D - 0.08, 0.2, 0, -0.02, 0.29, M["algodon"], bev=0.05, seg=4))
    # acolchado blanco que cae por los costados
    P.append(B(c, W + 0.03, D * 0.7, 0.26, 0, -D / 2 + D * 0.35 - 0.02, 0.26, M["algodon"], bev=0.07, seg=5))
    P.append(B(c, W + 0.05, 0.42, 0.04, 0, -D / 2 + 0.25, 0.505, M["tela_mostaza"] if doble else M["tela_salvia"], bev=0.018))
    n = 2 if doble else 1; pw = (W - 0.16) / n
    for i in range(n):
        P.append(B(c, pw - 0.05, 0.36, 0.15, -W / 2 + 0.08 + (i + 0.5) * pw, D / 2 - 0.27, 0.48, M["algodon"], bev=0.065, seg=5))
    if doble: P.append(B(c, 0.45, 0.14, 0.34, 0, D / 2 - 0.42, 0.5, M["tela_salvia"], bev=0.06, seg=4))
    P.append(B(c, W + 0.04, 0.08, 1.05, 0, D / 2 - 0.04, 0.08, M["lino"], bev=0.03, seg=4))
    return P


def p_mesa_luz(c, W, D, p): return ph(c, "side_table_01", W=W, D=D, Hh=0.5, uniforme=False)


def p_ropero(c, W, D, p):
    P = [B(c, W, D - 0.04, 0.08, 0, 0.02, 0, M["roble"], bev=0)]
    P.append(B(c, W, D - 0.02, 2.02, 0, 0.01, 0.08, M["blanco"], bev=0.003))
    n = max(2, round(W / 0.5)); fw = W / n
    for i in range(n):
        x = -W / 2 + (i + 0.5) * fw
        P.append(B(c, fw - 0.004, 0.019, 1.99, x, -D / 2 + 0.005, 0.095, M["blanco"], bev=0.003))
        P.append(B(c, 0.024, 0.03, 0.36, x + (fw / 2 - 0.05) * (1 if i % 2 else -1), -D / 2 - 0.015, 0.92, M["roble"], bev=0.008))
    return P


def p_planta(c, W, D, p):
    h = p.get("h", 1.2)
    i = "potted_plant_01" if h >= 1.25 else "potted_plant_02" if h >= 0.7 else "potted_plant_04"
    return ph(c, i, W=W * 1.25, D=D * 1.25, Hh=h)


def pantalla(c, r1, r2, h, z):
    o = cil(c, r1, h, 0, 0, z, M["pantalla"], seg=32, r2=r2, tapa=False)
    s = o.modifiers.new("esp", "SOLIDIFY"); s.thickness = 0.003
    return o


def p_lampara_pie(c, W, D, p):
    P = []
    for a in range(3):
        ang = a * 2 * math.pi / 3; pata = cil(c, 0.012, 1.0, 0, 0, 0, M["roble"], seg=10, r2=0.009)
        pata.data.transform(Matrix.Translation(Vector((0.15 * math.cos(ang), 0.15 * math.sin(ang), 0))) @ Matrix.Rotation(0.16, 4, Vector((-math.sin(ang), math.cos(ang), 0))))
        P.append(pata)
    P.append(cil(c, 0.008, 0.55, 0, 0, 0.95, M["negro"], seg=8))
    P.append(pantalla(c, 0.21, 0.17, 0.3, 1.3))
    LAMPARAS.append((p, 1.43, "pie"))
    return P


def p_lampara_mesa(c, W, D, p):
    P = [esfera(c, 0.08, 0, 0, 0.09, M["ceramica"], esc=(1, 1, 1.15))]
    P.append(cil(c, 0.006, 0.12, 0, 0, 0.17, M["laton"], seg=8))
    P.append(pantalla(c, 0.13, 0.1, 0.17, 0.26))
    LAMPARAS.append((p, 0.33, "mesa"))
    return P


def p_colgante(c, W, D, p):
    P = ph(c, "modern_ceiling_lamp_01", Hh=0.95)
    for o in P: o.data.transform(Matrix.Translation(Vector((0, 0, H - 0.95 - 0.02 - (p.get("z") or 0)))))
    LAMPARAS.append((p, H - 0.85, "colgante"))
    return P


def p_alfombra(c, W, D, p):
    m = {"salvia": "lana_salvia", "lino": "lana_crema"}.get(p.get("estilo"), "yute")
    return [B(c, W, D, 0.012, 0, 0, 0.0, M[m], bev=0.005)]


def p_libros(c, W, D, p):
    r = random.Random(int(p["x0"] * 977 + p["y0"] * 131)); P = []; z = 0
    for i in range(2 if p.get("pocos") else 3):
        bw, bd, t = min(W, D * 1.5) * (0.86 - i * 0.08), min(D, W * 1.5) * (0.72 - i * 0.05), 0.022 + r.random() * 0.016
        tapa = B(c, bw, bd, t, 0, 0, z, M[f"tapa{r.randrange(7)}"], bev=0.002)
        pag = B(c, bw - 0.008, bd - 0.012, t - 0.006, 0.005, 0, z + 0.003, M["paginas"], bev=0)
        rot = (r.random() - 0.5) * 0.35
        for o in (tapa, pag): o.data.transform(Matrix.Rotation(rot, 4, "Z"))
        P += [tapa, pag]; z += t
    return P


def p_libros_fila(c, W, D, p): return ph(c, "book_encyclopedia_set_01", W=W, D=D)


def p_jarron(c, W, D, p):
    if p.get("ramas"):
        P = ph(c, "ceramic_vase_01", W=W, D=D, Hh=0.36)
        r = random.Random(5)
        for i in range(7):
            ang, incl = r.random() * 6.3, 0.15 + r.random() * 0.4
            R = Matrix.Rotation(ang, 4, "Z") @ Matrix.Rotation(incl, 4, "X")
            tallo = cil(c, 0.0025, 0.5, 0, 0, 0, M["tallo"], seg=5)
            tallo.data.transform(Matrix.Translation(Vector((0, 0, 0.3))) @ R); P.append(tallo)
            for k in range(8):
                hoja = esfera(c, 0.026, (0.02 if k % 2 else -0.02), 0, 0.1 + k * 0.05, M["hoja_eucalipto"], esc=(1, 0.2, 0.75), seg=8)
                hoja.data.transform(Matrix.Translation(Vector((0, 0, 0.3))) @ R); P.append(hoja)
        return P
    P = ph(c, "ceramic_vase_04", W=W * 0.8, D=D * 0.8, Hh=0.2)
    r = random.Random(9)
    for i in range(5):
        R = Matrix.Rotation(r.random() * 6.3, 4, "Z") @ Matrix.Rotation(0.1 + r.random() * 0.3, 4, "X")
        h = 0.22 + r.random() * 0.08
        t = cil(c, 0.002, h, 0, 0, 0, M["tallo"], seg=5); t.data.transform(Matrix.Translation(Vector((0, 0, 0.16))) @ R)
        f = esfera(c, 0.028, 0, 0, h, M["flor" if i % 2 else "flor2"], esc=(1, 1, 0.7), seg=12); f.data.transform(Matrix.Translation(Vector((0, 0, 0.16))) @ R)
        P += [t, f]
    return P


def p_frutero(c, W, D, p):
    R_ = min(W, D)
    P = ph(c, "wooden_bowl_01", W=R_, D=R_)
    k = R_ / 0.31
    for i, (fid, x, y, z) in enumerate((("food_apple_01", -0.05, -0.03, 0.03), ("lemon", 0.06, -0.04, 0.03), ("food_lime_01", 0.0, 0.07, 0.03),
                                        ("food_pomegranate_01", 0.05, 0.05, 0.035), ("food_apple_01", -0.06, 0.05, 0.035), ("food_pears_asian_01", 0.0, 0.0, 0.075))):
        P += ph(c, fid, escala=0.9 if fid != "food_pears_asian_01" else 0.6, x=x * k, y=y * k, z=z * k, rot=i * 1.1,
                filtro=(lambda o: True))
    return P


def p_inodoro(c, W, D, p):
    P = [B(c, W - 0.06, 0.17, 0.36, 0, D / 2 - 0.09, 0.4, M["loza"], bev=0.03, seg=4)]
    base = cil(c, 0.17, 0.4, 0, 0, 0, M["loza"], seg=32, r2=0.19); base.data.transform(Matrix.Translation(Vector((0, -0.02, 0))) @ Matrix.Diagonal((1, 1.25, 1, 1))); P.append(base)
    tapa = cil(c, 0.19, 0.03, 0, 0, 0.4, M["loza"], seg=32); tapa.data.transform(Matrix.Translation(Vector((0, -0.04, 0))) @ Matrix.Diagonal((1, 1.3, 1, 1))); P.append(tapa)
    P.append(cil(c, 0.012, 0.01, 0.12, D / 2 - 0.09, 0.76, M["acero"], seg=12))
    return P


def p_lavabo(c, W, D, p):
    P = [B(c, W, D, 0.55, 0, 0, 0.25, M["roble"], bev=0.005)]
    P.append(B(c, W - 0.04, D - 0.06, 0.06, 0, -0.01, 0.8, M["loza"], bev=0.02, seg=4))
    P.append(cil(c, 0.012, 0.2, 0, D / 2 - 0.06, 0.86, M["acero"], seg=12))
    P.append(B(c, 0.02, 0.12, 0.02, 0, D / 2 - 0.12, 1.04, M["acero"], bev=0.006))
    P.append(B(c, W * 0.85, 0.02, 0.75, 0, D / 2 - 0.01, 1.15, M["espejo"], bev=0.004))
    return P


def p_ducha(c, W, D, p):
    P = [B(c, W, D, 0.04, 0, 0, 0, M["loza"], bev=0.01)]
    for x0, x1, y0, y1 in ((-W / 2, -W / 2 + 0.008, D / 2 - D * 0.6, D / 2), (-W / 2, -W / 2 + W * 0.6, -D / 2, -D / 2 + 0.008)):
        pass
    P.append(cil(c, 0.012, 1.9, W / 2 - 0.15, D / 2 - 0.04, 0.04, M["acero"], seg=12))
    P.append(cil(c, 0.11, 0.015, W / 2 - 0.3, D / 2 - 0.22, 2.0, M["acero"], seg=24))
    return P


def p_ducha_vidrio(c, W, D, p):
    return [B(c, 0.008, D * 0.6, 1.95, -W / 2 + 0.004, D / 2 - D * 0.3, 0.04, M["vidrio"], bev=0),
            B(c, W * 0.6, 0.008, 1.95, -W / 2 + W * 0.3, -D / 2 + 0.004, 0.04, M["vidrio"], bev=0)]


def p_silla_ext(c, W, D, p):
    P = patas(c, W, D, 0.42, 0.04, 0.014, M["negro"], r2=0.012)
    P.append(B(c, W, D, 0.03, 0, 0, 0.42, M["roble"], bev=0.006))
    for sx in (-1, 1): P.append(cil(c, 0.012, 0.42, sx * (W / 2 - 0.04), D / 2 - 0.04, 0.45, M["negro"], seg=8))
    P.append(B(c, W, 0.025, 0.16, 0, D / 2 - 0.03, 0.68, M["roble"], bev=0.006))
    return P


def p_mesita(c, W, D, p):
    return [cil(c, 0.025, 0.56, 0, 0, 0, M["negro"], seg=12), cil(c, 0.15, 0.015, 0, 0, 0, M["negro"], seg=24),
            cil(c, W / 2, 0.025, 0, 0, 0.56, M["roble"], seg=40),
            ] + ph(c, "potted_plant_04", Hh=0.18, z=0.585)


PIEZAS = {k[2:]: v for k, v in globals().items() if k.startswith("p_")}


# caras máximas por pieza: los modelos escaneados traen mucho más detalle del que se ve a 1-3 m
TOPE = {"planta": 16000, "libros_fila": 2500, "frutero": 7000, "jarron": 3500, "mesita": 2500, "colgante": 3000}


def simplificar(ob, tope):
    n = len(ob.data.polygons)
    if n <= tope: return
    md = ob.modifiers.new("dec", "DECIMATE"); md.ratio = tope / n
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data; ob.modifiers.clear(); ob.data = me; bpy.data.meshes.remove(old)


def amueblar():
    for i, p in enumerate(MUEBLES):
        clave = "PB" if p["p"] == "pb" else "PA"; col = COL[clave]; o = 0 if clave == "PB" else SEP
        vertical = p["f"] in ("E", "W")
        W = (p["y1"] - p["y0"]) if vertical else (p["x1"] - p["x0"]); D = (p["x1"] - p["x0"]) if vertical else (p["y1"] - p["y0"])
        partes = PIEZAS[p["t"]](col, W, D, p)
        vid = PIEZAS["ducha_vidrio"](col, W, D, p) if p["t"] == "ducha" else []
        rot = {"S": 0, "N": math.pi, "E": math.pi / 2, "W": -math.pi / 2}[p["f"]]
        Mt = Matrix.Translation(Vector(((p["x0"] + p["x1"]) / 2 + o, (p["y0"] + p["y1"]) / 2, p.get("z") or 0))) @ Matrix.Rotation(rot, 4, "Z")
        for grupo, nombre in ((partes, f"{clave}_{p['t']}_{i}"), (vid, f"{clave}_VIDRIO_ducha_{i}")):
            if not grupo: continue
            ob = unir(grupo, nombre, col)
            ob.data.transform(Mt @ ob.matrix_basis); ob.matrix_basis = Matrix.Identity(4)
            simplificar(ob, TOPE.get(p["t"], 10000))
    # posiciones de las lámparas en coordenadas del mundo (para las luces de noche)
    out = []
    for p, z, tipo, *area in LAMPARAS:
        o = 0 if p["p"] == "pb" else SEP
        out.append(dict(p=p["p"], x=(p["x0"] + p["x1"]) / 2 + o, y=(p["y0"] + p["y1"]) / 2, z=(p.get("z") or 0) + z, tipo=tipo,
                        area=area[0] if area else 0))
    json.dump(out, open(os.path.join(AQUI, "lamparas.json"), "w"), indent=1)


OSCUROS = ("Dormitorio", "Suite", "Baño", "Baño 1", "Baño 2", "Lav.")


def plafones():
    """Los cuartos sin ventana ni vano al exterior (dormitorios y baños) tienen un plafón encendido."""
    for plan in PLANOS:
        for c in plan["cuartos"]:
            if c["n"] not in OSCUROS: continue
            cx, cy = c["x"] + c["w"] / 2, c["y"] + c["l"] / 2
            r = 0.2 if c["w"] * c["l"] > 6 else 0.14
            col = COL[plan["clave"]]
            aro = cil(col, r + 0.015, 0.03, cx + plan["off"], cy, H - 0.032, M["blanco"], seg=40, nombre=f"{plan['clave']}_plafon_aro")
            dis = cil(col, r, 0.012, cx + plan["off"], cy, H - 0.044, M["plafon"], seg=40, nombre=f"{plan['clave']}_plafon")
            unir([aro, dis], f"{plan['clave']}_plafon_{c['n']}", col)
            LAMPARAS.append((dict(p=plan["clave"].lower(), x0=cx, x1=cx, y0=cy, y1=cy), H - 0.06, "plafon", c["w"] * c["l"]))


# ===================================================================== exterior, luz y cámaras
def exterior():
    g = plano(COL["EXT"], -12, -14, 40, 14, -0.22, M["cesped"], "EXT_cesped")
    md = g.modifiers.new("sub", "SUBSURF"); md.subdivision_type = "SIMPLE"; md.levels = md.render_levels = 3


from luces import luz_dia, luz_noche, ajustes_render  # noqa: E402


if __name__ == "__main__":
    for pl in PLANOS: construir_planta(pl)
    plafones(); amueblar(); exterior(); luz_dia(); ajustes_render()
    for o in list(COL["BIBLIO"].objects): bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AQUI, "casa.blend"))
    n = sum(1 for o in bpy.data.objects if o.type == "MESH")
    tri = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"casa.blend: {n} objetos, {tri} caras")
