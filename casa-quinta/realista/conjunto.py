"""Versión 2: la casa armada (planta alta sobre la baja) dentro del lote de 12 x 42 m, como en los renders
del proyecto: muralla con pilares, paños de piedra y jardines verticales, piscina en L con deck y solárium,
camino de lajas sobre canto rodado, portón y muro de piedra con cipreses al frente, calle empedrada,
árboles y palmeras.

Coordenadas: las mismas del plano (x a lo ancho, y hacia el fondo, z arriba). El frente de la casa
(y = 0) mira al jardín; el portón está en y = -35,85, sobre la calle.

Uso:  python conjunto.py     -> v2/casa.blend y v2/lamparas.json
"""
import os, re, sys, json, math, random
import bpy, bmesh
from mathutils import Vector, Matrix

AQUI = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(AQUI, "v2"); os.makedirs(V2, exist_ok=True)
os.environ["CASA_DIR"] = V2
sys.path.insert(0, AQUI)
import construir as C                                     # materiales, planos y muebles de la versión 1

C.SEP = 0; C.PLANOS[1]["off"] = 0                         # sin separar las plantas
NPT_PA = 3.00                                             # nivel de la planta alta
M, caja, cil, esfera, plano, unir, ph = C.M, C.caja, C.cil, C.esfera, C.plano, C.unir, C.ph
T, H = C.T, C.H
SUELO = -0.22                                             # nivel del jardín (la casa está 22 cm arriba)
X0, X1, YF, YB = -0.075, 11.925, -35.85, 6.225            # lote 12 x 42 m (caras interiores de la muralla)
ALTO_MURO = 2.60
for k in ("MUR", "VEC", "VEG"):
    c = bpy.data.collections.new(k); C.escena.collection.children.link(c); C.COL[k] = c
COL = C.COL
rnd = random.Random(12)

# ===================================================================== materiales nuevos
for n in ("revoque", "fachada", "grafito", "piedra", "deck", "canto", "laja", "vereda", "borde", "mosaico", "empedrado", "cesped2"):
    C.mat_tex(n, norm={"revoque": 0.25, "fachada": 0.25, "grafito": 0.2, "piedra": 0.9, "canto": 0.8, "empedrado": 0.8}.get(n, 0.5))
C.mat_color("bronce", (62, 52, 44), 0.45, 0.55)          # portón, pilares y apliques
C.mat_color("dorado", (196, 160, 96), 0.3, 1.0)           # sillas del deck
C.mat_color("lona", (236, 232, 222), 0.8)                 # reposeras
C.mat_color("marmol", (238, 236, 232), 0.2, coat=0.4)
C.mat_color("chapa", (112, 128, 146), 0.5, 0.3)           # galpón del vecino
C.mat_color("corteza", (92, 82, 72), 0.9)
C.mat_color("palma", (150, 138, 118), 0.85)
_ap = C.mat_color("aplique", (246, 240, 228), 0.4)
_ap.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = C.lin((255, 214, 160))
_ap.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0

agua = C.MATS["vidrio"].copy(); agua.name = "agua"; M["agua"] = agua   # en Cycles deja pasar el sol al fondo


def mat_hoja():
    """Hojas: el color viene de cada vértice (tono y sombra propia de la copa)."""
    m = bpy.data.materials.new("hoja"); nt = m.node_tree; P = nt.nodes["Principled BSDF"]
    a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "Col"
    nt.links.new(a.outputs["Color"], P.inputs["Base Color"])
    P.inputs["Roughness"].default_value = 0.65
    m.use_backface_culling = False; M["hoja"] = m; return m


mat_hoja()


def srgb_lin(c): return tuple((v / 255) ** 2.2 for v in c)


# ===================================================================== utilidades
def placa(col, rects, huecos, z0, z1, mat, nombre, lados=True):
    """Losa formada por rectángulos (x0, y0, x1, y1) menos huecos, en una sola malla sin caras ocultas."""
    xs = sorted({v for r in rects + huecos for v in (r[0], r[2])}); ys = sorted({v for r in rects + huecos for v in (r[1], r[3])})
    dentro = lambda r, x, y: r[0] <= x <= r[2] and r[1] <= y <= r[3]
    celda = {}
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2
            celda[i, j] = any(dentro(r, cx, cy) for r in rects) and not any(dentro(r, cx, cy) for r in huecos)
    bm = bmesh.new(); V = {}
    def v(x, y, z):
        k = (round(x, 5), round(y, 5), round(z, 5))
        if k not in V: V[k] = bm.verts.new((x, y, z))
        return V[k]
    for (i, j), si in celda.items():
        if not si: continue
        a, b, c_, d = xs[i], xs[i + 1], ys[j], ys[j + 1]
        bm.faces.new((v(a, c_, z1), v(b, c_, z1), v(b, d, z1), v(a, d, z1)))
        if not lados: continue
        if not celda.get((i, j - 1)): bm.faces.new((v(a, c_, z0), v(b, c_, z0), v(b, c_, z1), v(a, c_, z1)))
        if not celda.get((i, j + 1)): bm.faces.new((v(b, d, z0), v(a, d, z0), v(a, d, z1), v(b, d, z1)))
        if not celda.get((i - 1, j)): bm.faces.new((v(a, d, z0), v(a, c_, z0), v(a, c_, z1), v(a, d, z1)))
        if not celda.get((i + 1, j)): bm.faces.new((v(b, c_, z0), v(b, d, z0), v(b, d, z1), v(b, c_, z1)))
    def lleno(x, y):
        for (i, j), si in celda.items():
            if si and xs[i] <= x <= xs[i + 1] and ys[j] <= y <= ys[j + 1]: return True
        return False
    orientar(bm, lambda q: not lleno(q.x, q.y))
    return C.objeto(nombre, bm, [mat], col)


def orientar(bm, bien):
    """Caras horizontales hacia arriba; las verticales, hacia donde bien(punto) es cierto."""
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        if abs(n.z) > 0.5: ok = n.z > 0
        else: ok = bien(f.calc_center_median() + n * 0.005)
        if not ok: f.normal_flip()
    bm.normal_update()


def pozo(col, rects, z_fondo, z_borde, mat, nombre):
    """Vaso de la piscina: fondo y paredes mirando hacia adentro."""
    xs = sorted({v for r in rects for v in (r[0], r[2])}); ys = sorted({v for r in rects for v in (r[1], r[3])})
    dentro = lambda x, y: any(r[0] <= x <= r[2] and r[1] <= y <= r[3] for r in rects)
    bm = bmesh.new(); V = {}
    def v(x, y, z):
        k = (round(x, 5), round(y, 5), round(z, 5))
        if k not in V: V[k] = bm.verts.new((x, y, z))
        return V[k]
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            a, b, c_, d = xs[i], xs[i + 1], ys[j], ys[j + 1]
            if not dentro((a + b) / 2, (c_ + d) / 2): continue
            bm.faces.new((v(a, c_, z_fondo), v(b, c_, z_fondo), v(b, d, z_fondo), v(a, d, z_fondo)))
            if not dentro((a + b) / 2, c_ - 0.01): bm.faces.new((v(b, c_, z_fondo), v(a, c_, z_fondo), v(a, c_, z_borde), v(b, c_, z_borde)))
            if not dentro((a + b) / 2, d + 0.01): bm.faces.new((v(a, d, z_fondo), v(b, d, z_fondo), v(b, d, z_borde), v(a, d, z_borde)))
            if not dentro(a - 0.01, (c_ + d) / 2): bm.faces.new((v(a, c_, z_fondo), v(a, d, z_fondo), v(a, d, z_borde), v(a, c_, z_borde)))
            if not dentro(b + 0.01, (c_ + d) / 2): bm.faces.new((v(b, d, z_fondo), v(b, c_, z_fondo), v(b, c_, z_borde), v(b, d, z_borde)))
    orientar(bm, lambda q: dentro(q.x, q.y))
    return C.objeto(nombre, bm, [mat], col)


def barra(col, p0, p1, r, mat, seg=8):
    """Cilindro de p0 a p1."""
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    o = cil(col, r, d.length, 0, 0, 0, mat, seg=seg)
    o.data.transform(Matrix.Translation(p0) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return o


def sin_abajo(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -0.5], context="FACES")
    bm.to_mesh(o.data); bm.free(); return o


LAMP = []      # luces de noche del exterior


# ===================================================================== casa armada
def casa():
    for pl in C.PLANOS: C.construir_planta(pl)
    C.AQUI = V2; C.plafones(); C.amueblar(); C.AQUI = AQUI     # lamparas.json va a v2/
    for o in list(COL["PA"].objects): o.location.z += NPT_PA
    # la fachada: las caras de los muros que dan afuera (o a un balcón) llevan revoque color tostado
    for pl in C.PLANOS:
        o = bpy.data.objects[f"{pl['clave']}_muros"]; me = o.data
        me.materials.append(M["fachada"]); k = len(me.materials) - 1
        for p in me.polygons:
            if abs(p.normal.z) > 0.5: continue
            q = p.center + p.normal * 0.08
            interior = any(not c["ext"] and c["x"] - 0.01 <= q.x <= c["x"] + c["w"] + 0.01 and c["y"] - 0.01 <= q.y <= c["y"] + c["l"] + 0.01 for c in pl["cuartos"])
            if not interior: p.material_index = k
    col = COL["PA"]; P = []
    # entrepiso (canto de la losa entre plantas) y techo con parapeto
    caja(col, X0, -0.075, H, X1, YB, NPT_PA - 0.22, M["fachada"], "PA_losa_entrepiso")
    P.append(sin_abajo(caja(col, X0, -0.075, NPT_PA + H, X1, YB, NPT_PA + H + 0.24, M["fachada"])))
    for x0, x1 in ((0.0, 3.905), (7.985, 11.85)):     # cielorraso exterior de los balcones
        P.append(plano(col, x0, -0.075, x1, 1.075, NPT_PA + H - 0.001, M["fachada"], "sofito", abajo=True))
    z0, z1 = NPT_PA + H + 0.24, NPT_PA + H + 0.62
    for r in ((X0, -0.075, X1, 0.075), (X0, YB - 0.15, X1, YB), (X0, -0.075, X0 + 0.15, YB), (X1 - 0.15, -0.075, X1, YB)):
        P.append(caja(col, r[0], r[1], z0, r[2], r[3], z1, M["fachada"]))
    # paredes laterales de los balcones
    P.append(caja(col, X0, -0.075, NPT_PA, 0.075, 1.074, NPT_PA + H, M["fachada"]))
    P.append(caja(col, 11.775, -0.075, NPT_PA, X1, 1.074, NPT_PA + H, M["fachada"]))
    unir(P, "PA_fachada", col)
    # pórtico grafito del módulo central (sala arriba, columnas abajo), como en los renders
    G = [caja(col, 3.70, -0.40, SUELO + 0.22, 4.16, 0.10, NPT_PA + H + 1.0, M["grafito"]),
         caja(col, 7.70, -0.40, SUELO + 0.22, 8.16, 0.10, NPT_PA + H + 1.0, M["grafito"]),
         caja(col, 3.70, -0.40, NPT_PA + H + 0.62, 8.16, 0.10, NPT_PA + H + 1.0, M["grafito"]),
         caja(col, 3.70, -0.40, NPT_PA - 0.30, 8.16, -0.076, NPT_PA - 0.02, M["grafito"])]
    unir(G, "PA_portico", col)
    # baranda de vidrio de los balcones, con pasamanos
    V, B = [], []
    for x0, x1 in ((0.075, 3.70), (8.16, 11.775)):
        V.append(caja(col, x0, -0.06, NPT_PA + 0.03, x1, -0.048, NPT_PA + 1.0, M["vidrio"]))
        B.append(caja(col, x0, -0.075, NPT_PA + 1.0, x1, -0.035, NPT_PA + 1.04, M["grafito"]))
    unir(V, "PA_VIDRIO_baranda", col); unir(B, "PA_pasamanos", col)
    # lámparas de la planta alta: a su nivel
    f = os.path.join(V2, "lamparas.json"); L = json.load(open(f))
    for l in L:
        if l["p"] == "pa": l["z"] += NPT_PA
    json.dump(L, open(f, "w"), indent=1)


# ===================================================================== lote: muralla, frente y calle
def muralla():
    col = COL["MUR"]; P, Pil, Pie, Ap, Lz = [], [], [], [], []
    for x0, x1, cara, s in ((X0 - 0.15, X0, X0, 1), (X1, X1 + 0.15, X1, -1)):
        P.append(caja(col, x0, YF, SUELO, x1, -0.076, ALTO_MURO, M["revoque"]))
        # pilares claros cada 3,5 m y apliques entre ellos
        y = -1.9
        while y > YF + 1.0:
            if cara > 5 and -12.7 < y < -6.1: y -= 3.5; continue
            Pil.append(caja(col, min(cara, cara + s * 0.05), y - 0.13, SUELO, max(cara, cara + s * 0.05), y + 0.13, ALTO_MURO + 0.04, M["pared"]))
            ya = y - 1.75
            if ya > YF + 1.0 and not (cara > 5 and -12.6 < ya < -6.0):
                Ap += aplique(col, cara, ya, s)
            y -= 3.5
    # paños de piedra en la muralla de la piscina, con jardines verticales redondos y la ducha
    cara, s = X1, -1
    for y0, y1, jardin in ((-7.15, -6.45, False), (-9.95, -8.55, True), (-12.35, -10.95, True)):
        Pie.append(caja(col, cara - 0.04, y0, SUELO, cara, y1, ALTO_MURO, M["piedra"]))
        for yy in (y0 - 0.26, y1):
            Pil.append(caja(col, cara - 0.07, yy, SUELO, cara, yy + 0.26, ALTO_MURO + 0.04, M["pared"]))
        if jardin: jardin_vertical(col, cara - 0.04, (y0 + y1) / 2)
    Ap += aplique(col, cara, -11.25 + 0.0, s) if False else []
    # ducha de la piscina
    D = [barra(col, (cara - 0.08, -6.8, SUELO + 0.1), (cara - 0.08, -6.8, 2.15), 0.02, M["acero"]),
         barra(col, (cara - 0.08, -6.8, 2.15), (cara - 0.30, -6.8, 2.15), 0.02, M["acero"]),
         cil(col, 0.09, 0.02, cara - 0.30, -6.8, 2.10, M["acero"], seg=20),
         caja(col, cara - 0.75, -7.15, -0.16, cara - 0.05, -6.45, -0.13, M["laja"])]
    unir(D, "MUR_ducha", col)
    unir(P, "MUR_muralla", col); unir(Pil, "MUR_pilares", col); unir(Pie, "MUR_piedra", col)
    unir(Ap, "MUR_apliques", col)


def aplique(col, cara, y, s, z=1.75):
    """Aplique de pared de bronce con persiana blanca (de noche se enciende)."""
    x = cara + s * 0.05
    P = [caja(col, min(cara, x), y - 0.07, z - 0.11, max(cara, x), y + 0.07, z + 0.11, M["bronce"])]
    for i in range(5):
        zz = z - 0.08 + i * 0.04
        P.append(caja(col, min(x, x + s * 0.012), y - 0.055, zz, max(x, x + s * 0.012), y + 0.055, zz + 0.022, M["aplique"]))
    LAMP.append(dict(p="ext", x=cara + s * 0.25, y=y, z=z, tipo="aplique", area=0))
    return P


def jardin_vertical(col, cara, y, z=1.35, r=0.48):
    """Maceta redonda de hormigón en la pared, llena de suculentas."""
    aro = cil(col, r, 0.12, 0, 0, 0, M["concreto"], seg=40)
    aro.data.transform(Matrix.Translation(Vector((cara, y, z))) @ Matrix.Rotation(-math.pi / 2, 4, "Y"))
    unir([aro], "MUR_maceta", col)
    hojas_en(f"VEG_jardin_{y:.1f}", [(Vector((cara - 0.12, y, z)), Vector((0.08, r * 0.92, r * 0.92)), Vector((-1, 0, 0)))], 900,
             (88, 128, 52), 0.07, plano_x=cara - 0.10)


def frente():
    col = COL["MUR"]; P, Gr, Br = [], [], []
    y0, y1 = YF - 0.15, YF            # línea de muralla al frente
    for x0, x1 in ((X0 - 0.15, 0.15), (4.35, 4.65), (5.65, 5.95), (11.75, X1 + 0.15)):
        Gr.append(caja(col, x0, y0 - 0.05, SUELO, x1, y1 + 0.05, 2.80, M["grafito"]))
    # muro de piedra con alero y focos
    P.append(caja(col, 5.95, y0, SUELO, 11.75, y1, 2.35, M["revoque"]))
    P.append(caja(col, 5.95, y0 - 0.04, SUELO + 0.35, 11.75, y0, 2.0, M["piedra"]))
    Gr.append(caja(col, 5.65, y0 - 0.85, 2.45, X1 + 0.15, y1 + 0.05, 2.62, M["grafito"]))
    for i in range(5):
        x = 6.6 + i * 1.15
        Gr.append(cil(col, 0.05, 0.01, x, y0 - 0.45, 2.44, M["aplique"], seg=16))
        LAMP.append(dict(p="ext", x=x, y=y0 - 0.45, z=2.42, tipo="foco", area=0))
    # portón corredizo y puerta peatonal: marco, listones arriba y abajo, chapa al medio
    for xa, xb in ((0.15, 4.35), (4.65, 5.65)):
        Br.append(caja(col, xa, y0 + 0.05, SUELO + 0.05, xb, y0 + 0.10, SUELO + 0.10, M["bronce"]))
        Br.append(caja(col, xa, y0 + 0.05, 2.25, xb, y0 + 0.10, 2.30, M["bronce"]))
        for xx in (xa, xb - 0.05): Br.append(caja(col, xx, y0 + 0.05, SUELO + 0.05, xx + 0.05, y0 + 0.10, 2.30, M["bronce"]))
        Br.append(caja(col, xa + 0.05, y0 + 0.065, 0.55, xb - 0.05, y0 + 0.085, 1.55, M["bronce"]))
        for k in range(6): zz = 1.62 + k * 0.105; Br.append(caja(col, xa + 0.05, y0 + 0.05, zz, xb - 0.05, y0 + 0.10, zz + 0.05, M["bronce"]))
        for k in range(5): zz = SUELO + 0.16 + k * 0.105; Br.append(caja(col, xa + 0.05, y0 + 0.05, zz, xb - 0.05, y0 + 0.10, zz + 0.05, M["bronce"]))
    Br.append(caja(col, 5.50, y0 + 0.01, 1.0, 5.52, y0 + 0.04, 1.45, M["acero"]))     # manija
    unir(P, "MUR_frente", col); unir(Gr, "MUR_pilares_frente", col); unir(Br, "MUR_porton", col)


def suelos():
    col = COL["EXT"]
    agua_r = [(7.6, -14.6, 11.2, -7.6), (7.6, -7.6, 9.65, -6.3)]
    placa(col, [(X0, YF, X1, YB)], agua_r, SUELO, SUELO, M["cesped2"], "EXT_cesped", lados=False)
    # ---- piscina en L, borde de piedra, solárium y deck
    borde_r = [(7.3, -14.9, 11.5, -7.3), (7.3, -7.3, 9.95, -6.0)]
    placa(col, [(7.0, -15.5, X1, -6.0)], borde_r + [(9.95, -7.3, X1, -6.0)], SUELO, -0.165, M["vereda"], "EXT_solarium")
    placa(col, borde_r, agua_r, SUELO, -0.135, M["borde"], "EXT_borde")
    pozo(col, agua_r, -1.45, SUELO, M["mosaico"], "EXT_vaso")  # hasta el pie del borde: más arriba compartía plano con él
    placa(col, agua_r, [], -0.19, -0.19, M["agua"], "EXT_AGUA", lados=False)
    placa(col, [(7.75, -6.0, X1, -0.06), (9.95, -7.3, X1, -6.0)], [], SUELO, -0.11, M["deck"], "EXT_deck")
    LAMP.append(dict(p="ext", x=9.4, y=-9.5, z=-0.9, tipo="pileta", area=0))
    LAMP.append(dict(p="ext", x=9.4, y=-12.8, z=-0.9, tipo="pileta", area=0))
    # ---- camino de lajas sobre canto rodado, de la galería al portón
    placa(col, [(6.05, YF + 0.05, 6.95, -0.08)], [], SUELO, -0.195, M["canto"], "EXT_canto")
    L = []; y = -0.35
    while y > YF + 0.4:
        L.append(caja(col, 6.12, y - 0.42, SUELO, 6.88, y, -0.17, M["laja"], bev=0.01, seg=2)); y -= 0.74
    unir(L, "EXT_lajas", col)
    # cantero junto al deck
    placa(col, [(6.97, -6.0, 7.75, -0.4)], [], SUELO, -0.20, M["cesped"], "EXT_cantero")
    # ---- vereda, entrada de autos, escalones, cantero de cipreses y calle empedrada
    yv0, yv1 = YF - 2.6, YF - 0.15
    placa(col, [(-14, yv0, 26, yv1)], [(0.15, yv0, 4.35, yv1), (5.95, YF - 1.25, 11.75, yv1)], SUELO, -0.17, M["vereda"], "EXT_vereda")
    placa(col, [(0.15, yv0, 4.35, yv1)], [], SUELO, -0.18, M["concreto"], "EXT_entrada")
    placa(col, [(4.55, YF - 1.25, 5.75, yv1)], [], -0.17, -0.10, M["laja"], "EXT_escalon1")
    placa(col, [(4.55, YF - 0.75, 5.75, yv1)], [], -0.10, -0.03, M["laja"], "EXT_escalon2")
    placa(col, [(5.95, YF - 1.25, 11.75, yv1)], [], SUELO, -0.16, M["cesped2"], "EXT_cantero_frente")
    placa(col, [(-14, yv0 - 0.15, 26, yv0)], [], -0.38, -0.17, M["concreto"], "EXT_cordon")
    plano(col, -14, YF - 13, 26, yv0 - 0.15, -0.38, M["empedrado"], "EXT_calle")


def vecinos():
    col = COL["VEC"]
    placa(col, [(-45, YF - 13, 60, 50)], [(X0 - 0.15, YF - 0.15, X1 + 0.15, YB), (-14, YF - 13, 26, YF - 0.15)], SUELO, SUELO, M["cesped2"], "VEC_suelo", lados=False)
    P = [caja(col, 16.5, -16, SUELO, 36, 7, 2.2, M["ladrillo"]), caja(col, 16.5, -16, 2.2, 36, 7, 5.6, M["chapa"])]
    techo = caja(col, 16.2, -16.3, 5.6, 36.3, 7.3, 5.7, M["chapa"]); P.append(techo)
    unir(P, "VEC_galpon", col)
    unir([caja(col, -16, 9, SUELO, -3, 16, 3.2, M["revoque"]), caja(col, -16.3, 8.7, 3.2, -2.7, 16.3, 3.4, M["grafito"])], "VEC_casa", col)


# ===================================================================== vegetación (copas de hojas sueltas)
def hojas_en(nombre, nubes, n, color, tam, plano_x=None, centro=None):
    """Nube de hojas: nubes = [(centro, radios, hacia_afuera_opcional)]. Color por vértice con sombra propia."""
    bm = bmesh.new(); capa = bm.loops.layers.float_color.new("Col") if False else None
    me = bpy.data.meshes.new(nombre)
    verts, caras, cols = [], [], []
    cc = centro or sum((c for c, r, _ in nubes), Vector()) / len(nubes)
    R = max(max(r) for _, r, _ in nubes)
    base = Vector(srgb_lin(color))
    for i in range(n):
        c, r, fuera = nubes[rnd.randrange(len(nubes))]
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
        k = 0.55 + 0.45 * rnd.random() ** 0.4
        p = c + Vector((d.x * r.x, d.y * r.y, d.z * r.z)) * k
        if plano_x is not None: p.x = min(p.x, plano_x)
        nrm = (fuera if fuera is not None else (p - cc)).normalized()
        nrm = (nrm + Vector((rnd.gauss(0, .45), rnd.gauss(0, .45), rnd.gauss(0, .45)))).normalized()
        u = nrm.cross(Vector((0, 0, 1)) if abs(nrm.z) < 0.9 else Vector((1, 0, 0))).normalized(); w = nrm.cross(u)
        ang = rnd.random() * 6.283; u, w = u * math.cos(ang) + w * math.sin(ang), -u * math.sin(ang) + w * math.cos(ang)
        s = tam * (0.7 + 0.6 * rnd.random())
        b = len(verts)
        verts += [p - u * s, p - w * s * 0.42, p + u * s, p + w * s * 0.42]
        caras.append((b, b + 1, b + 2, b + 3))
        lejos = (p - cc).length / max(R, 1e-3)
        sombra = max(0.28, min(1.05, 0.30 + 0.75 * lejos + 0.25 * (p.z - cc.z) / max(R, 1e-3)))
        tono = 1 + rnd.gauss(0, 0.12)
        cols.append((base.x * sombra * tono * (1 + rnd.gauss(0, .06)), base.y * sombra * tono, base.z * sombra * tono * (1 + rnd.gauss(0, .1))))
    me.from_pydata([tuple(v) for v in verts], [], caras); me.update()
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    data = []
    for f, c in zip(me.polygons, cols):
        for _ in f.loop_indices: data += [*c, 1.0]
    at.data.foreach_set("color", data)
    me.materials.append(M["hoja"])
    ob = bpy.data.objects.new(nombre, me); COL["VEG"].objects.link(ob)
    bm.free(); return ob


def arbol(x, y, h, r, n=9000, color=(74, 104, 44), i=0):
    """Árbol de copa redonda: tronco, ramas y racimos de hojas."""
    col = COL["VEG"]; P = []
    tz = SUELO + h * 0.48
    P.append(barra(col, (x, y, SUELO - 0.05), (x + rnd.uniform(-.2, .2), y + rnd.uniform(-.2, .2), tz), 0.06 + h * 0.012, M["corteza"], seg=10))
    cc = Vector((x, y, SUELO + h - r * 0.95)); nubes = []
    for k in range(7):
        a = k * 2.4 + rnd.random()
        c = cc + Vector((math.cos(a) * r * 0.45 * rnd.random() ** .5, math.sin(a) * r * 0.45 * rnd.random() ** .5, rnd.uniform(-.3, .35) * r))
        rr = r * rnd.uniform(0.45, 0.62)
        nubes.append((c, Vector((rr, rr, rr * 0.8)), None))
        P.append(barra(col, (x, y, tz - 0.3), tuple(c), 0.025 + h * 0.005, M["corteza"], seg=6))
    unir(P, f"VEG_tronco_{i}", col)
    hojas_en(f"VEG_copa_{i}", nubes, n, color, 0.065 + r * 0.014, centro=cc)


def palmera(x, y, h, i=0, hojas=15, largo=2.6, inclina=(0.0, 0.0), color=(96, 128, 50)):
    """Palmera: tronco anillado algo curvo y hojas pinnadas que se arquean."""
    col = COL["VEG"]; T_ = []
    pts = []
    for k in range(11):
        t = k / 10
        pts.append(Vector((x + inclina[0] * t * t * h, y + inclina[1] * t * t * h, SUELO + t * h)))
    for k in range(10):
        r = 0.15 - 0.04 * k / 10
        T_.append(barra(col, pts[k], pts[k + 1], r, M["palma"], seg=10))
        T_.append(barra(col, pts[k] + (pts[k + 1] - pts[k]) * 0.9, pts[k + 1], r * 1.035, M["palma"], seg=10))
    copa = pts[-1]
    T_.append(esfera(col, 0.2, copa.x, copa.y, copa.z, M["palma"], esc=(1, 1, 1.3), seg=10))
    unir(T_, f"VEG_estipe_{i}", col)
    verts, caras, cols = [], [], []
    base = Vector(srgb_lin(color))
    for f in range(hojas):
        az = f * 2.39996 + rnd.random() * 0.3
        el = math.radians(rnd.uniform(-35, 55))
        L = largo * rnd.uniform(0.8, 1.1)
        dirh = Vector((math.cos(az), math.sin(az), 0))
        lado = Vector((-math.sin(az), math.cos(az), 0))
        prev = None
        nseg = 26
        for s in range(nseg + 1):
            t = s / nseg
            caida = t * t * L * 0.55
            p = copa + dirh * (math.cos(el) * L * t) + Vector((0, 0, math.sin(el) * L * t - caida))
            if s == 0: continue
            lf = 0.62 * math.sin(math.pi * min(1, t * 1.05)) ** 0.7 * (L / 2.6) + 0.06
            tg = (p - prev).normalized() if prev is not None else dirh
            for sg in (-1, 1):
                dirl = (lado * sg * 0.85 + tg * 0.45 + Vector((0, 0, -0.35))).normalized()
                tip = p + dirl * lf
                n0 = len(verts)
                verts += [p - tg * 0.022, p + tg * 0.022, tip]
                caras.append((n0, n0 + 1, n0 + 2))
                sh = 0.55 + 0.45 * t
                cols.append((base.x * sh, base.y * sh * (1 + rnd.gauss(0, .05)), base.z * sh))
            prev = p
    me = bpy.data.meshes.new(f"VEG_fronda_{i}"); me.from_pydata([tuple(v) for v in verts], [], caras); me.update()
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER"); data = []
    for f, c in zip(me.polygons, cols):
        for _ in f.loop_indices: data += [*c, 1.0]
    at.data.foreach_set("color", data); me.materials.append(M["hoja"])
    ob = bpy.data.objects.new(f"VEG_fronda_{i}", me); col.objects.link(ob)


def cipres(x, y, h, i=0):
    col = COL["VEG"]
    nucleo = cil(col, 0.24, h * 0.9, x, y, SUELO + 0.15, M["corteza"], seg=10, r2=0.03)
    unir([nucleo], f"VEG_cipres_nucleo_{i}", col)
    nubes = []
    for k in range(8):
        t = (k + 0.5) / 8
        rr = 0.36 * (1 - t) ** 0.8 + 0.05
        nubes.append((Vector((x, y, SUELO + 0.2 + t * h * 0.95)), Vector((rr, rr, h * 0.09)), None))
    hojas_en(f"VEG_cipres_{i}", nubes, 1700, (52, 82, 40), 0.06, centro=Vector((x, y, SUELO + h * 0.6)))


def mata(x, y, i, flor):
    """Mata baja con flores."""
    c = Vector((x, y, SUELO + 0.22))
    hojas_en(f"VEG_mata_hojas_{i}", [(c, Vector((0.38, 0.38, 0.22)), None)], 700, (70, 110, 46), 0.05, centro=c - Vector((0, 0, 0.1)))
    hojas_en(f"VEG_mata_flor_{i}", [(c + Vector((0, 0, 0.1)), Vector((0.36, 0.36, 0.12)), Vector((0, 0, 1)))], 160, flor, 0.035, centro=c - Vector((0, 0, 0.3)))


def vegetacion():
    # dentro del lote
    arbol(2.2, -12.5, 6.2, 1.7, i=1, color=(80, 112, 46))
    arbol(10.6, -24.5, 5.4, 1.5, i=2, color=(84, 116, 50))
    arbol(1.6, -26.0, 5.0, 1.4, i=3, color=(78, 106, 44))
    for k, (x, y, h, inc) in enumerate(((8.3, -32.6, 7.6, (0.08, -0.02)), (9.3, -33.5, 6.4, (0.05, 0.06)), (10.6, -32.2, 8.3, (-0.06, 0.02)),
                                        (1.3, -2.5, 6.8, (0.04, -0.05)), (10.9, -17.0, 7.2, (-0.05, 0.03)))):
        palmera(x, y, h, i=k, inclina=inc)
    for k, (x, y) in enumerate(((7.35, -1.3), (7.4, -4.6))):
        palmera(x, y, 0.55, i=10 + k, hojas=13, largo=1.25, color=(104, 136, 56))
    for k in range(7):
        cipres(6.35 + k * 0.85, YF - 0.6, 2.2, i=k)
    # afuera: arboleda detrás de la muralla y del frente
    for k, (x, y, h, r) in enumerate(((-3.5, -6, 9, 2.8), (-4.0, -18, 8, 2.5), (-3.2, -30, 9.5, 3.0), (-6.5, 2, 10, 3.2),
                                      (15.0, 10.5, 9, 3.0), (4.0, 11.5, 10, 3.4), (9.5, 12.5, 8.5, 2.8), (-2.0, 12.0, 8, 2.6),
                                      (15.5, -22, 8, 2.6), (15.0, -32, 9, 2.8), (-6, -44, 8, 2.8), (3, -47, 9, 3.0), (14, -46, 8.5, 2.8))):
        arbol(x, y, h, r, n=8000, i=20 + k, color=(70 + k % 3 * 6, 98 + k % 4 * 5, 42))
    # matas y flores (Poly Haven)
    v = COL["VEG"]
    for k, (x, y, c) in enumerate(((7.25, -2.7, (232, 92, 160)), (7.45, -3.4, (246, 214, 96)), (7.25, -5.6, (232, 92, 160)),
                                    (0.5, -35.2, (226, 60, 60)), (2.6, -35.3, (246, 214, 96)))):
        mata(x, y, k, c)
    for k, (x, y) in enumerate(((11.3, -1.0), (0.6, -34.9), (3.2, -34.9))):
        partes = ph(v, "shrub_04", W=0.9, x=x, y=y, z=SUELO, rot=k)
        unir(partes, f"VEG_mata_{k}", v)


# ===================================================================== muebles del deck
def deck():
    col = COL["EXT"]; P = []
    # mesa redonda de mármol y cuatro sillas de alambre dorado
    cx, cy = 8.9, -1.7
    P += [cil(col, 0.45, 0.025, cx, cy, -0.11 + 0.72, M["marmol"], seg=40), cil(col, 0.03, 0.72, cx, cy, -0.11, M["dorado"], seg=12),
          cil(col, 0.25, 0.012, cx, cy, -0.11, M["dorado"], seg=24)]
    for k in range(4):
        a = k * math.pi / 2 + 0.6; sx, sy = cx + math.cos(a) * 0.75, cy + math.sin(a) * 0.75
        P += silla_alambre(col, sx, sy, a + math.pi)
    unir(P, "EXT_mesa_deck", col)
    # tres reposeras blancas contra la muralla, mirando a la piscina
    R = []
    for y in (-2.6, -3.75, -4.9):
        x0, x1 = 9.95, 11.75
        for xx in (x0 + 0.08, x1 - 0.1):
            for yy in (y - 0.3, y + 0.3): R.append(barra(col, (xx, yy, -0.11), (xx, yy, 0.22), 0.012, M["negro"], seg=6))
        R.append(caja(col, x0, y - 0.33, 0.22, x1 - 0.55, y + 0.33, 0.27, M["lona"], bev=0.02))
        resp = caja(col, x1 - 0.62, y - 0.33, 0.22, x1, y + 0.33, 0.27, M["lona"], bev=0.02)
        C.girar(resp, math.radians(-50), "Y"); resp.data.transform(Matrix.Translation(Vector((0.08, 0, 0.22)))); R.append(resp)
        for yy in (y - 0.35, y + 0.35): R.append(caja(col, x0, yy - 0.015, 0.2, x1 - 0.55, yy + 0.015, 0.24, M["negro"]))
    unir(R, "EXT_reposeras", col)


def silla_alambre(col, x, y, ang):
    P = []
    Rm = Matrix.Translation(Vector((x, y, -0.11))) @ Matrix.Rotation(ang, 4, "Z")
    def b(p0, p1, r=0.007):
        o = barra(col, p0, p1, r, M["dorado"], seg=5); o.data.transform(Rm); P.append(o)
    for sx in (-1, 1):
        b((sx * 0.22, -0.22, 0), (sx * 0.22, -0.2, 0.45)); b((sx * 0.22, 0.22, 0), (sx * 0.24, 0.24, 0.8))
        b((sx * 0.22, -0.2, 0.45), (sx * 0.22, 0.22, 0.45))
    for k in range(7):
        t = -0.22 + k * 0.0733
        b((t, 0.23, 0.45), (t * 1.1, 0.26, 0.8), 0.004)
    b((-0.24, 0.25, 0.8), (0.24, 0.25, 0.8))
    asiento = caja(col, -0.2, -0.2, 0.45, 0.2, 0.2, 0.49, M["grafito"], bev=0.015); asiento.data.transform(Rm); P.append(asiento)
    return P


ESTRUCTURA = re.compile(r"^(PB|PA)_(muros|fachada|portico|losa|piso_.*|aberturas|zocalos|pasamanos)$|^(EXT|MUR)_(?!.*(reposeras|mesa|silla|AGUA|VIDRIO))")


def limpiar_coplanares(tol=0.003, empuje=0.006):
    """Caras de la estructura que comparten plano y sentido (parpadeo en el visor): la menor se borra si
    la mayor la cubre entera; si solo se solapan en parte, se retira unos milímetros hacia atrás."""
    obs = [o for o in bpy.data.objects if o.type == "MESH" and ESTRUCTURA.match(o.name)]
    caras = []
    for o in obs:
        M = o.matrix_world
        for p in o.data.polygons:
            n = (M.to_3x3() @ p.normal).normalized()
            ax = max(range(3), key=lambda i: abs(n[i]))
            if abs(n[ax]) < 0.999 or p.area < 1e-5: continue
            vs = [M @ o.data.vertices[i].co for i in p.vertices]
            u, w = [i for i in range(3) if i != ax]
            bb = (min(v[u] for v in vs), max(v[u] for v in vs), min(v[w] for v in vs), max(v[w] for v in vs))
            caras.append((ax, n[ax] > 0, sum(v[ax] for v in vs) / len(vs), bb, (bb[1] - bb[0]) * (bb[3] - bb[2]), len(vs) == 4, o.name, p.index))
    cubo = {}
    for c in caras: cubo.setdefault((c[0], c[1], round(c[2] / tol)), []).append(c)
    borrar, empujar = {}, {}
    hecho = set()
    for (ax, sg, k), L in cubo.items():
        L2 = L + cubo.get((ax, sg, k + 1), [])
        for i, a in enumerate(L):
            for b in L2[i + 1:]:
                if abs(a[2] - b[2]) > tol or a[6:] == b[6:]: continue
                ou = min(a[3][1], b[3][1]) - max(a[3][0], b[3][0]); ow = min(a[3][3], b[3][3]) - max(a[3][2], b[3][2])
                if ou < 0.002 or ow < 0.002: continue
                chica, grande = (a, b) if a[4] <= b[4] else (b, a)
                if chica[6:] in hecho or grande[6:] in hecho: continue
                e = 0.001
                cubre = grande[5] and grande[3][0] - e <= chica[3][0] and chica[3][1] <= grande[3][1] + e and grande[3][2] - e <= chica[3][2] and chica[3][3] <= grande[3][3] + e
                (borrar if cubre else empujar).setdefault(chica[6], []).append((chica[7], ax, 1 if sg else -1))
                hecho.add(chica[6:])
    nb = ne = 0
    for nombre in set(borrar) | set(empujar):
        o = bpy.data.objects[nombre]; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        Mi = o.matrix_world.inverted().to_3x3()
        movidos = set()
        for idx, ax, sg in empujar.get(nombre, []):
            d = Vector((0, 0, 0)); d[ax] = -sg * empuje; d = Mi @ d
            for v in bm.faces[idx].verts:
                if v.index not in movidos: v.co += d; movidos.add(v.index)
            ne += 1
        fs = [bm.faces[idx] for idx, _, _ in borrar.get(nombre, [])]
        bmesh.ops.delete(bm, geom=fs, context="FACES_ONLY"); nb += len(fs)
        bm.to_mesh(o.data); bm.free(); o.data.update()
    print("coplanares:", nb, "caras borradas,", ne, "retiradas")


def soldar_t(tol=0.0005):
    """Uniones en T: un vértice apoyado a mitad de una arista ajena deja una rendija de un píxel entre
    triángulos (rayitas en el video). Se parte la arista en ese vértice para que las caras queden cosidas."""
    total = 0
    for o in [o for o in bpy.data.objects if o.type == "MESH" and ESTRUCTURA.match(o.name)]:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=tol)
        q = lambda x: round(x / tol)
        linea = {}
        for v in bm.verts:
            for ax in range(3):
                u, w = [i for i in range(3) if i != ax]
                linea.setdefault((ax, q(v.co[u]), q(v.co[w])), []).append(v)
        cambio = True
        while cambio:
            cambio = False
            for e in list(bm.edges):
                if not e.is_valid: continue
                a, b = e.verts; d = b.co - a.co
                ax = max(range(3), key=lambda i: abs(d[i]))
                if d.length < 2 * tol or abs(d[ax]) < d.length - tol: continue
                u, w = [i for i in range(3) if i != ax]
                lo, hi = sorted((a.co[ax], b.co[ax]))
                medio = [v for v in linea.get((ax, q(a.co[u]), q(a.co[w])), []) if v.is_valid and lo + tol < v.co[ax] < hi - tol and v not in e.verts]
                if not medio: continue
                v = min(medio, key=lambda v: abs(v.co[ax] - a.co[ax]))
                fr = (v.co[ax] - a.co[ax]) / d[ax]
                ne, nv = bmesh.utils.edge_split(e, a, fr)
                bmesh.ops.pointmerge(bm, verts=[nv, v], merge_co=v.co.copy())
                total += 1; cambio = True
        bm.to_mesh(o.data); bm.free(); o.data.update()
    print("uniones en T cosidas:", total)


def quitar_internas():
    """Caras de tabiques que quedan dentro de otro muro: de canto sobre la superficie se ven como una
    línea de un píxel. Una cara es interna si el punto justo delante de ella está encerrado en material:
    al menos cuatro de los cinco rayos por los ejes que no vuelven sobre ella chocan con el revés de otra cara."""
    from mathutils.bvhtree import BVHTree
    obs = [o for o in bpy.data.objects if o.type == "MESH" and ESTRUCTURA.match(o.name) and o.name.startswith(("PB_", "PA_"))]
    V, F = [], []
    for o in obs:
        M = o.matrix_world; b = len(V)
        V += [M @ v.co for v in o.data.vertices]; F += [[b + i for i in p.vertices] for p in o.data.polygons]
    arbol = BVHTree.FromPolygons(V, F)
    ejes = [Vector(e) for e in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    def reves(o_, d):
        loc, n, i, dist = arbol.ray_cast(o_, d, 30.0)
        return loc is not None and n.dot(d) > 0
    total = 0
    for o in [o for o in obs if re.search("muros|fachada|portico", o.name)]:
        M = o.matrix_world; N = M.to_3x3()
        malas = []
        for p in o.data.polygons:
            n = (N @ p.normal).normalized(); c = M @ p.center + n * 0.002
            if sum(reves(c, e) for e in ejes if e.dot(n) > -0.99) >= 4: malas.append(p.index)  # sin el rayo que vuelve a la propia cara
        if malas:
            bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in malas], context="FACES_ONLY")
            bm.to_mesh(o.data); bm.free(); total += len(malas)
    print("caras internas quitadas:", total)


def quitar_juntas(tol=0.002):
    """Caras opuestas en el mismo plano (dos tramos de muro que se tocan, un mueble contra la pared):
    la menor está tapada por la otra y se borra; si son iguales, la junta es interna y se borran las dos."""
    obs = [o for o in bpy.data.objects if o.type == "MESH" and ESTRUCTURA.match(o.name)]
    caras = []
    for o in obs:
        M = o.matrix_world
        for p in o.data.polygons:
            n = (M.to_3x3() @ p.normal).normalized()
            ax = max(range(3), key=lambda i: abs(n[i]))
            if abs(n[ax]) < 0.999 or p.area < 1e-5: continue
            vs = [M @ o.data.vertices[i].co for i in p.vertices]
            u, w = [i for i in range(3) if i != ax]
            bb = (min(v[u] for v in vs), max(v[u] for v in vs), min(v[w] for v in vs), max(v[w] for v in vs))
            caras.append((ax, n[ax] > 0, sum(v[ax] for v in vs) / len(vs), bb, o.name, p.index))
    cubo = {}
    for c in caras: cubo.setdefault((c[0], round(c[2] / tol)), []).append(c)
    dentro = lambda a, b, e=0.001: b[0] - e <= a[0] and a[1] <= b[1] + e and b[2] - e <= a[2] and a[3] <= b[3] + e
    borrar = set()
    for (ax, k), L in cubo.items():
        L2 = L + cubo.get((ax, k + 1), [])
        for i, a in enumerate(L):
            for b in L2[i + 1:]:
                if a[1] == b[1] or abs(a[2] - b[2]) > tol: continue
                if dentro(a[3], b[3]): borrar.add(a[4:])
                if dentro(b[3], a[3]): borrar.add(b[4:])
    por = {}
    for nombre, i in borrar: por.setdefault(nombre, []).append(i)
    for nombre, idx in por.items():
        o = bpy.data.objects[nombre]; bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in idx], context="FACES_ONLY")
        bm.to_mesh(o.data); bm.free()
    print("juntas internas quitadas:", len(borrar))


def triangular_sin_grietas():
    """Una cara con vértices alineados (p. ej. tres puntos sobre el mismo canto) se triangula con un
    triángulo de área nula y una diagonal larga que no comparte vértices con la cara vecina: grieta de un
    píxel. Se triangula aquí y se gira la arista larga de cada triángulo nulo hasta que no quede ninguno."""
    total = 0
    for o in [o for o in bpy.data.objects if o.type == "MESH" and ESTRUCTURA.match(o.name)]:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="BEAUTY", ngon_method="BEAUTY")
        for _ in range(20):
            nulos = [f for f in bm.faces if f.is_valid and f.calc_area() < 1e-7]
            if not nulos: break
            girar = []
            for f in nulos:
                e = max(f.edges, key=lambda e: e.calc_length())
                if len(e.link_faces) == 2 and e not in girar: girar.append(e)
            if not girar: break
            r = bmesh.ops.rotate_edges(bm, edges=girar, use_ccw=False)
            total += len(r["edges"])
        bm.to_mesh(o.data); bm.free(); o.data.update()
    print("diagonales giradas:", total)


def unificar_cielorrasos():
    """El cielorraso de cada planta venía en una placa por ambiente: cada una era una isla aparte en el
    mapa de luz y la junta se veía como una línea. Se rehace como una sola malla con vértices compartidos."""
    for nombre in ("PB_cielorraso", "PA_cielorraso"):
        o = bpy.data.objects.get(nombre)
        if not o: continue
        M = o.matrix_world; rects = []
        for p in o.data.polygons:
            vs = [M @ o.data.vertices[i].co for i in p.vertices]
            rects.append((min(v.x for v in vs), min(v.y for v in vs), max(v.x for v in vs), max(v.y for v in vs)))
        z = (M @ o.data.vertices[0].co).z; mat = o.data.materials[0]; col = o.users_collection[0]
        bpy.data.objects.remove(o)
        n = placa(col, rects, [], z, z, mat, nombre, lados=False)
        bm = bmesh.new(); bm.from_mesh(n.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        for f in bm.faces: f.normal_flip()      # mira hacia abajo
        bm.to_mesh(n.data); bm.free()
        print(nombre, len(rects), "placas ->", len(n.data.polygons), "caras unidas")


if __name__ == "__main__":
    casa(); muralla(); frente(); suelos(); deck(); vecinos(); vegetacion()
    unificar_cielorrasos()
    for _ in range(3): limpiar_coplanares()  # una cara resuelta puede tapar a otra: varias pasadas
    quitar_juntas()
    soldar_t()
    quitar_internas()
    triangular_sin_grietas()
    f = os.path.join(V2, "lamparas.json"); L = json.load(open(f)); L += LAMP; json.dump(L, open(f, "w"), indent=1)
    from luces import luz_dia, ajustes_render
    luz_dia(); ajustes_render()
    for o in list(COL["BIBLIO"].objects): bpy.data.objects.remove(o)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(V2, "casa.blend"))
    for k in ("PB", "PA", "EXT", "MUR", "VEC", "VEG"):
        obs = [o for o in COL[k].objects if o.type == "MESH"]
        print(k, len(obs), "objetos", sum(len(o.data.polygons) for o in obs), "caras")
