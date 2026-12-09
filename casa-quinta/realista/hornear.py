"""Horneado de luz (lightmaps) de casa.blend para el visor web.

  python hornear.py preparar            une los objetos por planta y crea la 2.a UV "lm" -> casa_lm.blend
  python hornear.py hornear dia|noche   calcula con Cycles la luz (sol, cielo, rebotes, lámparas) -> lm/*.jpg
  python hornear.py exportar            exporta la geometría y materiales -> web/casa.glb

La luz se guarda como irradiancia (sin el color del material): en el visor se multiplica por las texturas
de cada material, así el roble, el lino y las paredes conservan todo su detalle.
"""
import bpy, os, sys, json, math, ctypes
import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
args = sys.argv[1:]
paso = args[0] if args else "preparar"
def opt(k, d):
    return type(d)(args[args.index(k) + 1]) if k in args else d

DIR = os.environ.get("CASA_DIR", AQUI)        # versión 2 (casa en el lote): CASA_DIR=v2
if DIR == AQUI: GRUPOS = {"PB": opt("--pb", 2048), "PA": opt("--pa", 2048), "EXT": opt("--ext", 1024)}
else: GRUPOS = {"PB": 2048, "PA": 2048, "EXT": 2048, "MUR": 2048, "VEC": 1024}
LM = os.path.join(DIR, "lm"); WEB = os.path.join(DIR, "web")
os.makedirs(LM, exist_ok=True); os.makedirs(WEB, exist_ok=True)


def seleccionar(obs, activo=None):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = activo or obs[0]


def trozos_de(o):
    """UV "lm" de un objeto, en trozos: las piezas escaneadas usan su UV propia; el resto, proyección automática."""
    me = o.data
    lm = me.uv_layers.new(name="lm"); me.uv_layers.active = lm; me.uv_layers["UVMap"].active_render = True
    nf = len(me.polygons)
    ids = np.zeros(nf, dtype=np.int32)
    if "ph_id" in me.attributes: me.attributes["ph_id"].data.foreach_get("value", ids)
    if (ids == 0).any():
        me.vertices.foreach_set("select", [False] * len(me.vertices)); me.edges.foreach_set("select", [False] * len(me.edges))
        me.polygons.foreach_set("select", (ids == 0).tolist())
        seleccionar([o]); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_mode(type="FACE")
        grande = sum(p.area for p in me.polygons) > 15
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003 if grande else 0.015, area_weight=0.0, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
    me = o.data; lm = me.uv_layers["lm"]
    nl = len(me.loops)
    uv0 = np.empty(nl * 2, np.float32); me.uv_layers["UVMap"].data.foreach_get("uv", uv0); uv0 = uv0.reshape(-1, 2)
    uvl = np.empty(nl * 2, np.float32); lm.data.foreach_get("uv", uvl); uvl = uvl.reshape(-1, 2)
    ls = np.empty(nf, np.int32); me.polygons.foreach_get("loop_start", ls)
    lt = np.empty(nf, np.int32); me.polygons.foreach_get("loop_total", lt)
    cara_de_lazo = np.repeat(np.arange(nf), lt)
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tl = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    tp = np.empty(nt, np.int32); me.loop_triangles.foreach_get("polygon_index", tp)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    lv = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", lv)
    p3 = co[lv[tl]]
    A3 = 0.5 * np.linalg.norm(np.cross(p3[:, 1] - p3[:, 0], p3[:, 2] - p3[:, 0]), axis=1)
    out = []
    for k in np.unique(ids):
        caras = ids == k; lazos = caras[cara_de_lazo]
        if k > 0:
            u = uv0[lazos]; mn, mx = u.min(0), u.max(0)
            u = (u - mn) / np.maximum(mx - mn, 1e-6)          # su atlas propio, llevado a 0..1
            uvl[lazos] = u
        t = caras[tp]
        q = uvl[tl[t]]
        a = 0.5 * np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1]))
        u = uvl[lazos]
        out.append(dict(o=o, lazos=np.nonzero(lazos)[0], A=float(A3[t].sum()), a=float(a.sum()), mn=u.min(0), mx=u.max(0)))
    lm.data.foreach_set("uv", uvl.ravel())
    return out


def empaquetar(trozos, res):
    """Repisas: cada trozo recibe un rectángulo proporcional a su superficie real (misma densidad de luz)."""
    gap = 4.0 / res
    trozos = [t for t in trozos if t["A"] > 1e-6 and t["a"] > 1e-9]
    def armar(k):
        pos, x, y, fila = [], gap, gap, 0.0
        for t in sorted(trozos, key=lambda t: -(t["mx"][1] - t["mn"][1]) * math.sqrt(t["A"] / t["a"])):
            s = k * math.sqrt(t["A"] / t["a"]); w = (t["mx"][0] - t["mn"][0]) * s; h = (t["mx"][1] - t["mn"][1]) * s
            if w > 1 - 2 * gap: return None
            if x + w > 1 - gap: x, y, fila = gap, y + fila + gap, 0.0
            pos.append((t, s, x, y)); x += w + gap; fila = max(fila, h)
        return pos if y + fila <= 1 - gap else None
    lo, hi = 1e-4, 10.0
    for _ in range(40):
        m = math.sqrt(lo * hi)
        if armar(m): lo = m
        else: hi = m
    pos = armar(lo)
    por_obj = {}
    for t, s, x, y in pos:
        por_obj.setdefault(t["o"].name, []).append((t, s, x, y))
    for nombre, lista in por_obj.items():
        me = bpy.data.objects[nombre].data; lm = me.uv_layers["lm"]
        uv = np.empty(len(me.loops) * 2, np.float32); lm.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
        for t, s, x, y in lista:
            uv[t["lazos"]] = (uv[t["lazos"]] - t["mn"]) * s + np.array([x, y])
        lm.data.foreach_set("uv", uv.ravel())
    total = sum(t["A"] for t in trozos)
    print(f"  {len(trozos)} trozos, {total:.0f} m2, {lo * res / 100:.1f} texeles por cm (aprox.)", flush=True)


def preparar():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(DIR, "casa.blend"))
    for g in GRUPOS:
        col = bpy.data.collections[g]
        obs = [o for o in col.objects if o.type == "MESH" and "VIDRIO" not in o.name and "AGUA" not in o.name]
        seleccionar(obs)
        bpy.ops.object.make_single_user(object=True, obdata=True)
        bpy.ops.object.convert(target="MESH")          # aplica modificadores (solidify, subsurf)
        trozos = []
        for o in obs:                                  # una sola UV de texturas, con el mismo nombre en todos
            me = o.data
            me.transform(o.matrix_world); o.matrix_world.identity()
            if not me.uv_layers: me.uv_layers.new(name="UVMap")
            while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
            me.uv_layers[0].name = "UVMap"
            if "losa" in o.name:                       # la cara de arriba queda bajo el piso y la de abajo nunca se ve
                import bmesh
                bm = bmesh.new(); bm.from_mesh(me)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.5], context="FACES")
                bm.to_mesh(me); bm.free()
            trozos += trozos_de(o)
        empaquetar(trozos, GRUPOS[g])
        seleccionar(obs)
        if len(obs) > 1: bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active; ob.name = ob.data.name = f"{g}_lm"
        ob.data.uv_layers.active = ob.data.uv_layers["lm"]; ob.data.uv_layers["UVMap"].active_render = True
        print(g, len(ob.data.polygons), "caras", flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, "casa_lm.blend"))


# ------------------------------------------------------------------ eliminación de ruido (OIDN de Blender)
def oidn(rgb):
    lib = None
    for d in sys.path + [os.path.dirname(bpy.__file__)]:
        p = os.path.join(d, "bpy", "lib", "libOpenImageDenoise.so.2") if not d.endswith("bpy") else os.path.join(d, "lib", "libOpenImageDenoise.so.2")
        if os.path.exists(p): lib = ctypes.CDLL(p); break
    if lib is None: print("sin OIDN"); return rgb
    lib.oidnNewDevice.restype = ctypes.c_void_p; lib.oidnNewFilter.restype = ctypes.c_void_p
    for f in ("oidnCommitDevice", "oidnCommitFilter", "oidnExecuteFilter", "oidnReleaseFilter", "oidnReleaseDevice"):
        getattr(lib, f).argtypes = [ctypes.c_void_p]
    lib.oidnNewFilter.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
    lib.oidnSetSharedFilterImage.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int,
                                            ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t, ctypes.c_size_t]
    lib.oidnGetDeviceError.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_char_p)]
    h, w, _ = rgb.shape
    src = np.ascontiguousarray(rgb, dtype=np.float32); out = np.zeros_like(src)
    dev = lib.oidnNewDevice(1); lib.oidnCommitDevice(dev)
    flt = lib.oidnNewFilter(dev, b"RT")
    lib.oidnSetFilterBool.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_bool]
    lib.oidnSetFilterBool(flt, b"hdr", True)
    lib.oidnSetSharedFilterImage(flt, b"color", src.ctypes.data, 3, w, h, 0, 0, 0)
    lib.oidnSetSharedFilterImage(flt, b"output", out.ctypes.data, 3, w, h, 0, 0, 0)
    lib.oidnCommitFilter(flt); lib.oidnExecuteFilter(flt)
    msg = ctypes.c_char_p()
    if lib.oidnGetDeviceError(dev, ctypes.byref(msg)): print("OIDN:", msg.value)
    lib.oidnReleaseFilter(flt); lib.oidnReleaseDevice(dev)
    return out


def srgb(x):
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-9), 1 / 2.4) - 0.055)


def hornear(modo):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(DIR, "casa_lm.blend"))
    from luces import luz_dia, luz_noche, ajustes_render
    ajustes_render(); (luz_noche if modo == "noche" else luz_dia)()
    sc = bpy.context.scene
    sc.cycles.samples = opt("--muestras", 256); sc.cycles.use_denoising = False
    sc.render.bake.margin = 8; sc.render.bake.margin_type = "EXTEND"; sc.render.bake.use_clear = True
    solo = [a for a in args[2:] if a in GRUPOS]
    for g, res in GRUPOS.items():
        if solo and g not in solo: continue
        ob = bpy.data.objects[f"{g}_lm"]
        img = bpy.data.images.new(f"lm_{g}_{modo}", res, res, float_buffer=True)
        for slot in ob.material_slots:
            nt = slot.material.node_tree
            n = nt.nodes.get("LM") or nt.nodes.new("ShaderNodeTexImage"); n.name = "LM"; n.image = img
            nt.nodes.active = n
        seleccionar([ob])
        import time; t = time.time()
        bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, uv_layer="lm", margin=8)
        px = np.empty(res * res * 4, dtype=np.float32); img.pixels.foreach_get(px)
        rgb = px.reshape(res, res, 4)[::-1, :, :3]                     # fila 0 = arriba
        np.save(os.path.join(LM, f"{g}_{modo}_crudo.npy"), rgb.astype(np.float16))
        print(f"{g} {modo}: {res}px, {time.time() - t:.0f} s", flush=True)
        guardar(g, modo)


def rellenar(rgb, valido):
    """Llena los huecos entre piezas con el color de las vecinas (empujar y tirar por una pirámide), así
    los niveles chicos del mapa (vista de lejos) no mezclan negro en los bordes."""
    niveles = [(rgb * valido[..., None], valido.astype(np.float32))]
    while niveles[-1][1].shape[0] > 1:
        c, w = niveles[-1]
        c2 = c.reshape(c.shape[0] // 2, 2, c.shape[1] // 2, 2, 3).sum(axis=(1, 3))
        w2 = w.reshape(w.shape[0] // 2, 2, w.shape[1] // 2, 2).sum(axis=(1, 3))
        niveles.append((c2, w2))
    lleno = niveles[-1][0] / np.maximum(niveles[-1][1], 1e-9)[..., None]
    for c, w in reversed(niveles[:-1]):
        arriba = np.repeat(np.repeat(lleno, 2, axis=0), 2, axis=1)
        propio = c / np.maximum(w, 1e-9)[..., None]
        k = np.clip(w, 0, 1)[..., None]
        lleno = propio * k + arriba * (1 - k)
    return lleno.astype(np.float32)


def guardar(g, modo):
    """Quita el ruido y guarda el mapa como JPG (valor / escala, curva sRGB); la escala va a escalas.json."""
    rgb = np.load(os.path.join(LM, f"{g}_{modo}_crudo.npy")).astype(np.float32)
    vacio = rgb.max(axis=2) <= 1e-6
    rgb = np.maximum(oidn(rgb), 0); rgb[vacio] = 0
    if g == "EXT" and DIR == AQUI:   # bajo la casa no llega luz; si se oculta una planta, ahí se ve pasto como el de al lado
        lum = rgb.mean(axis=2); vacio |= lum < 0.04 * np.median(lum[~vacio])
    valido = ~vacio
    esc = float(np.percentile(rgb.max(axis=2)[valido], 99.7)) if valido.any() else 1.0
    medio = [float(v) for v in np.median(rgb[valido], axis=0)] if valido.any() else [0.0, 0.0, 0.0]
    rgb = rellenar(rgb, valido)
    enc = (srgb(np.clip(rgb / esc, 0, 1)) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(enc).save(os.path.join(LM, f"{g}_{modo}.jpg"), quality=92)
    ruta = os.path.join(LM, "escalas.json")
    escalas = json.load(open(ruta)) if os.path.exists(ruta) else {}
    escalas[f"{g}_{modo}"] = esc
    escalas[f"{g}_{modo}_medio"] = medio
    json.dump(escalas, open(ruta, "w"), indent=1)
    print(f"  {g}_{modo}.jpg escala {esc:.3f}", flush=True)


def afilar_biseles(o, ancho=0.0045, junta=0.0015, extra=0.0003):
    """Biseles chicos (contramarcos, hojas de puerta, frentes de muebles): contra un muro, la ranura del bisel deja
    ver la franja del muro que quedó en sombra bajo la pieza y en pantalla sale una línea punteada oscura.
    Cada vértice del bisel va al plano de la cara recta de su pieza que tiene delante (dentro de 4,5 mm, mismo
    material): el bisel queda sin área y las caras rectas llegan a la arista viva. Si esa cara apoya contra otra
    (un muro a menos de 1,5 mm, mirando al revés), el vértice entra 0,3 mm en el muro para que no quede grieta.
    La UV de luz no cambia: se hace al exportar, sin volver a hornear."""
    import bmesh
    me = o.data
    ph = np.zeros(len(me.polygons), dtype=np.int32)              # las piezas escaneadas no se tocan
    if "ph_id" in me.attributes: me.attributes["ph_id"].data.foreach_get("value", ph)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    planos, inclinadas = {}, []
    for f in bm.faces:
        if ph[f.index]: continue
        n = f.normal; c = [abs(x) for x in n]
        if max(c) > 0.999:                                       # cara recta: su plano y su extensión en los otros ejes
            a = c.index(max(c)); b, d = [k for k in range(3) if k != a]
            vs = [v.co for v in f.verts]
            planos.setdefault((a, 1 if n[a] > 0 else -1, f.material_index), []).append(
                (vs[0][a], min(v[b] for v in vs), max(v[b] for v in vs), min(v[d] for v in vs), max(v[d] for v in vs)))
        elif sum(x > 0.02 for x in c) >= 2:                      # cara inclinada y angosta: parte de un bisel
            ejes = [k for k in range(3) if c[k] > 0.02]
            if all(max(v.co[k] for v in f.verts) - min(v.co[k] for v in f.verts) <= ancho for k in ejes): inclinadas.append(f)
    tablas, todas = {}, {}
    for k, lst in planos.items():
        tablas[k] = np.array(sorted(lst)); todas.setdefault(k[:2], []).extend(lst)
    todas = {k: np.array(sorted(lst)) for k, lst in todas.items()}
    def cerca(arr, a, lo, hi, v):          # caras de la tabla con plano en [lo, hi] que cubren al vértice
        b, d = [k for k in range(3) if k != a]
        sub = arr[np.searchsorted(arr[:, 0], lo - 1e-7):np.searchsorted(arr[:, 0], hi + 1e-7)]
        return sub[(sub[:, 1] - ancho <= v.co[b]) & (v.co[b] <= sub[:, 2] + ancho) & (sub[:, 3] - ancho <= v.co[d]) & (v.co[d] <= sub[:, 4] + ancho)]
    suma, mat = {}, {}
    for f in inclinadas:
        for v in f.verts:
            suma[v] = suma[v] + f.normal * f.calc_area() if v in suma else f.normal * f.calc_area(); mat[v] = f.material_index
    movidos = 0
    for v, nv in suma.items():
        if nv.length == 0: continue
        nv = nv.normalized(); co = v.co.copy()
        for a in range(3):
            if abs(nv[a]) < 0.15: continue
            s_ = 1 if nv[a] > 0 else -1; arr = tablas.get((a, s_, mat[v]))
            if arr is None: continue
            sub = cerca(arr, a, *((v.co[a], v.co[a] + ancho) if s_ > 0 else (v.co[a] - ancho, v.co[a])), v)
            if not len(sub): continue
            p = sub[np.argmin(np.abs(sub[:, 0] - v.co[a])), 0]
            muro = todas.get((a, -s_))
            muro = cerca(muro, a, *((p, p + junta) if s_ > 0 else (p - junta, p)), v) if muro is not None else []
            meta = (muro[np.argmin(np.abs(muro[:, 0] - p)), 0] + s_ * extra) if len(muro) else p
            if abs(meta - v.co[a]) > 1e-6: co[a] = meta       # también los que ya estaban en el plano: todos entran al muro
        if (co - v.co).length > 1e-7: v.co = co; movidos += 1
    bm.to_mesh(me); bm.free()
    print(f"{o.name}: {len(inclinadas)} caras de bisel, {movidos} vértices llevados a la arista viva")


def separar_coplanares(o, retiro=0.0005):
    """Caras rectas en el mismo plano, mirando al mismo lado, que se pisan (las puntas de los contramarcos
    verticales sobre el dintel): titilan. La región más chica se retira medio milímetro hacia atrás."""
    import bmesh
    me = o.data
    ph = np.zeros(len(me.polygons), dtype=np.int32)
    if "ph_id" in me.attributes: me.attributes["ph_id"].data.foreach_get("value", ph)
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    eje = {}
    for f in bm.faces:
        if ph[f.index]: continue
        c = [abs(x) for x in f.normal]
        if max(c) > 0.999:
            a = c.index(max(c)); eje[f] = (a, 1 if f.normal[a] > 0 else -1, round(f.verts[0].co[a], 5))
    region, regiones = {}, []
    for f0, k in eje.items():                 # regiones: caras recta unidas por aristas, mismo plano y sentido
        if f0 in region: continue
        r = [f0]; region[f0] = len(regiones); pila = [f0]
        while pila:
            for e in pila.pop().edges:
                for g in e.link_faces:
                    if g not in region and eje.get(g) == k: region[g] = len(regiones); r.append(g); pila.append(g)
        regiones.append((k, r))
    def poli2d(f, a):
        b, d = [i for i in range(3) if i != a]; return [(v.co[b], v.co[d]) for v in f.verts]
    def recorte(P, Q):                        # intersección de dos polígonos convexos (Sutherland-Hodgman)
        def lado(p, a, b): return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        if sum(Q[i][0] * Q[(i + 1) % len(Q)][1] - Q[(i + 1) % len(Q)][0] * Q[i][1] for i in range(len(Q))) < 0: Q = Q[::-1]   # antihorario
        out = P
        for i in range(len(Q)):
            a, b = Q[i], Q[(i + 1) % len(Q)]; ent, out = out, []
            for j in range(len(ent)):
                p, q = ent[j], ent[(j + 1) % len(ent)]; lp, lq = lado(p, a, b), lado(q, a, b)
                if lp >= 0: out.append(p)
                if (lp >= 0) != (lq >= 0):
                    t = lp / (lp - lq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
            if not out: return 0.0
        return abs(sum(out[i][0] * out[(i + 1) % len(out)][1] - out[(i + 1) % len(out)][0] * out[i][1] for i in range(len(out)))) / 2
    cubeta = {}
    for i, (k, r) in enumerate(regiones): cubeta.setdefault(k, []).append(i)
    caja = []
    for k, r in regiones:
        pts = [p for f in r for p in poli2d(f, k[0])]
        caja.append((min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts), sum(f.calc_area() for f in r)))
    mover, n = set(), 0
    for k, ids in cubeta.items():
        for x, i in enumerate(ids):
            for j in ids[x + 1:]:
                A, B = caja[i], caja[j]
                if min(A[1], B[1]) - max(A[0], B[0]) < 1e-3 or min(A[3], B[3]) - max(A[2], B[2]) < 1e-3: continue   # franjas de menos de 1 mm: no titilan
                area = sum(recorte(poli2d(f, k[0]), poli2d(g, k[0])) for f in regiones[i][1] for g in regiones[j][1])
                if area < 1e-6: continue
                chica = i if A[4] < B[4] else j; n += 1
                for f in regiones[chica][1]:
                    for v in f.verts: mover.add((v, k[0], k[1]))
    for v, a, s_ in mover:
        co = v.co.copy(); co[a] -= s_ * retiro; v.co = co
    bm.to_mesh(me); bm.free()
    print(f"{o.name}: {n} pares de caras coplanares separadas")


def exportar():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(DIR, "casa_lm.blend"))
    for o in list(bpy.data.objects):
        if o.type != "MESH": bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.name.endswith("_lm"): afilar_biseles(o); separar_coplanares(o)
    for m in bpy.data.materials:
        if m.node_tree and m.node_tree.nodes.get("LM"): m.node_tree.nodes.remove(m.node_tree.nodes["LM"])
        if m.name == "cielo": m.use_backface_culling = True
    lim = opt("--tex", 512)
    for im in bpy.data.images:
        if im.size[0] == 0: continue
        tope = 1024 if os.sep + "tex" + os.sep in bpy.path.abspath(im.filepath) else lim
        if max(im.size) > tope:
            f = tope / max(im.size); im.scale(max(1, int(im.size[0] * f)), max(1, int(im.size[1] * f)))
    bpy.ops.export_scene.gltf(filepath=os.path.join(WEB, "casa.glb"), export_format="GLB", export_image_format="JPEG",
                              export_jpeg_quality=85, export_texcoords=True, export_normals=True, export_tangents=False,
                              export_materials="EXPORT", export_cameras=False, export_lights=False, export_yup=True,
                              export_apply=True)
    print("glb", os.path.getsize(os.path.join(WEB, "casa.glb")) // 1024, "KB")


if paso == "guardar": guardar(args[1], args[2])
else: {"preparar": preparar, "exportar": exportar}.get(paso, lambda: hornear(args[1] if len(args) > 1 else "dia"))()
