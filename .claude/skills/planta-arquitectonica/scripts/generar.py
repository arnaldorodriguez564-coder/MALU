"""Planta arquitectónica de nivel profesional a partir de un JSON de cuartos, puertas, ventanas y muebles.

Uso:  python generar.py proyecto.json salida.dxf [--png vista.png] [--pdf plano.pdf] [--hoja A2]
      (si el JSON trae "plantas", arma una lámina con varias plantas lado a lado; ver SKILL.md)
--hoja A0..A4 ajusta el marco a ese papel (horizontal) a la escala del membrete; --pdf lo imprime a escala exacta,
en blanco y negro y con grosores de pluma (sin --hoja, el PDF usa la hoja más chica en que entra).
Coordenadas en metros, a ejes de muro, origen en la esquina inferior izquierda de la construcción.
Ver SKILL.md para el formato completo. Todas las secciones salvo "cuartos" son opcionales.
"""
import json, math, os, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import box
from shapely.ops import unary_union

# ------------------------------------------------------------------ bloques
def R(b, x1, y1, x2, y2):
    b.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True)

def bloques(doc):
    nb = doc.blocks.new
    b = nb("PUERTA"); b.add_line((0, 0), (0, 1)); b.add_arc((0, 0), 1, 0, 90)
    b = nb("VENTANA")
    for y in (-0.5, -0.06, 0.06, 0.5):
        b.add_line((0, y), (1, y))
    b.add_line((0, -0.5), (0, 0.5)); b.add_line((1, -0.5), (1, 0.5))
    # recámaras
    b = nb("CAMA"); R(b, 0, 0, 1.4, 1.9); R(b, 0.08, 1.48, 0.66, 1.84); R(b, 0.74, 1.48, 1.32, 1.84)
    b.add_line((0, 1.25), (1.4, 0.55)); b.add_line((0, 1.4), (1.4, 1.4))
    b = nb("CAMA_IND"); R(b, 0, 0, 1.0, 1.9); R(b, 0.12, 1.48, 0.88, 1.84); b.add_line((0, 1.25), (1.0, 0.7))
    b = nb("BURO"); R(b, 0, 0, 0.45, 0.4); b.add_circle((0.225, 0.2), 0.1)
    b = nb("CLOSET"); R(b, 0, 0, 1.6, 0.6); b.add_line((0, 0.5), (1.6, 0.5))
    for x in (0.2, 0.5, 0.8, 1.1, 1.4):
        b.add_line((x, 0.5), (x - 0.12, 0.08))
    b = nb("ESCRITORIO"); R(b, 0, 0, 1.2, 0.6); R(b, 0.4, 0.65, 0.8, 1.05)
    # estar
    b = nb("SOFA"); R(b, 0, 0, 2.2, 0.9); R(b, 0, 0, 2.2, 0.22); R(b, 0, 0, 0.2, 0.9); R(b, 2.0, 0, 2.2, 0.9)
    b.add_line((0.9, 0.22), (0.9, 0.9)); b.add_line((1.3, 0.22), (1.3, 0.9))
    b = nb("SILLON"); R(b, 0, 0, 0.8, 0.8); R(b, 0, 0, 0.8, 0.2); R(b, 0, 0, 0.15, 0.8); R(b, 0.65, 0, 0.8, 0.8)
    b = nb("MESA_CENTRO"); R(b, 0, 0, 1.2, 0.6); R(b, 0.05, 0.05, 1.15, 0.55)
    b = nb("MUEBLE_TV"); R(b, 0, 0, 1.8, 0.45); b.add_line((0.2, 0.4), (1.6, 0.4))
    b = nb("COMEDOR6"); R(b, 0.45, 0, 1.35, 1.8)
    for y in (0.15, 0.7, 1.25):
        R(b, 0, y, 0.4, y + 0.4); R(b, 1.4, y, 1.8, y + 0.4)
    b = nb("COMEDOR"); R(b, 0, 0.4, 1.2, 1.2)
    for cx in (0.3, 0.9):
        R(b, cx - 0.2, 0, cx + 0.2, 0.35); R(b, cx - 0.2, 1.25, cx + 0.2, 1.6)
    # baños
    b = nb("WC"); R(b, 0, 0, 0.42, 0.2); b.add_ellipse((0.21, 0.45), major_axis=(0, 0.25), ratio=0.72)
    b = nb("LAVABO"); R(b, 0, 0, 0.55, 0.45); b.add_ellipse((0.275, 0.22), major_axis=(0.18, 0), ratio=0.65)
    b = nb("REGADERA"); R(b, 0, 0, 0.9, 0.9); b.add_line((0, 0), (0.9, 0.9)); b.add_line((0, 0.9), (0.9, 0)); b.add_circle((0.45, 0.45), 0.05)
    # cocina y servicio
    b = nb("COCINA_INTEGRAL"); R(b, 0, 0, 3.0, 0.6); R(b, 1.25, 0.08, 1.95, 0.52)
    b.add_line((1.6, 0.08), (1.6, 0.52)); b.add_circle((1.42, 0.3), 0.06); b.add_circle((1.78, 0.3), 0.06)
    for cx in (0.3, 0.68):
        for cy in (0.17, 0.43):
            b.add_circle((cx, cy), 0.1)
    b = nb("COCINETA"); R(b, 0, 0, 1.8, 0.6); R(b, 0.1, 0.08, 0.7, 0.52)
    for cx in (1.15, 1.5):
        for cy in (0.17, 0.43):
            b.add_circle((cx, cy), 0.09)
    b = nb("REFRI"); R(b, 0, 0, 0.75, 0.7); b.add_line((0, 0.6), (0.75, 0.6)); b.add_line((0.375, 0), (0.375, 0.6))
    b = nb("LAVADERO"); R(b, 0, 0, 0.7, 0.6); R(b, 0.08, 0.08, 0.62, 0.35); b.add_line((0.08, 0.42), (0.62, 0.42))
    b = nb("LAVADORA"); R(b, 0, 0, 0.65, 0.65); b.add_circle((0.325, 0.3), 0.22)
    # exterior
    b = nb("AUTO")
    b.add_lwpolyline([(0.15, 0), (1.75, 0), (1.9, 0.35), (1.9, 4.25), (1.75, 4.6), (0.15, 4.6), (0, 4.25), (0, 0.35)], close=True)
    R(b, 0.2, 1.1, 1.7, 1.9); R(b, 0.25, 3.2, 1.65, 3.8); b.add_line((0.2, 1.9), (0.25, 3.2)); b.add_line((1.7, 1.9), (1.65, 3.2))
    b = nb("ARBOL"); b.add_circle((0, 0), 1.0); b.add_circle((0, 0), 0.08)
    for k in range(8):
        a = math.radians(k * 45)
        b.add_line((0.12 * math.cos(a), 0.12 * math.sin(a)), (0.8 * math.cos(a + 0.3), 0.8 * math.sin(a + 0.3)))
    b = nb("MACETA"); b.add_circle((0, 0), 0.3); b.add_circle((0, 0), 0.15)

PISOS = {  # patrón, escala, ángulo
    "ceramico": ("NET", 2.4, 0), "madera": ("LINE", 1.2, 0), "deck": ("LINE", 1.2, 90),
    "jardin": ("GRASS", 0.5, 0), "concreto": ("AR-CONC", 0.03, 0), "adoquin": ("BRICK", 0.6, 0),
}

def nuevo_doc():
    doc = ezdxf.new("R2018", setup=True); doc.units = ezdxf.units.M
    for n, c, lt in (("A-MUROS", 7, "CONTINUOUS"), ("A-MUROS-RELLENO", 8, "CONTINUOUS"), ("A-PUERTAS", 2, "CONTINUOUS"),
                     ("A-VENTANAS", 4, "CONTINUOUS"), ("A-MOBILIARIO", 3, "CONTINUOUS"), ("A-SANITARIOS", 5, "CONTINUOUS"),
                     ("A-PISOS", 251, "CONTINUOUS"), ("A-JARDIN", 94, "CONTINUOUS"), ("A-COTAS", 1, "CONTINUOUS"),
                     ("A-EJES", 8, "CENTER"), ("A-TEXTOS", 7, "CONTINUOUS"), ("A-CORTES", 6, "DASHDOT"),
                     ("A-TERRENO", 30, "PHANTOM"), ("A-CANCELERIA", 4, "CONTINUOUS"), ("A-MARCO", 7, "CONTINUOUS")):
        doc.layers.add(n, color=c, linetype=lt)
    doc.header["$LTSCALE"] = 0.03
    doc.styles.add("ARQ", font="arial.ttf")
    ds = doc.dimstyles.new("ARQ")
    for k, v in dict(dimtxt=0.16, dimtsz=0.08, dimexe=0.1, dimexo=0.12, dimgap=0.05, dimdec=2, dimzin=0,
                     dimdsep=46, dimtad=1, dimclrd=1, dimclre=1, dimtxsty="ARQ").items():
        ds.dxf.set(k, v)
    bloques(doc)
    return doc

def herramientas(msp):
    def txt(s, p, hh=0.15, al=TA.MIDDLE_CENTER, col=256, lay="A-TEXTOS", rot=0):
        msp.add_text(s, height=hh, rotation=rot, dxfattribs={"layer": lay, "style": "ARQ", "color": col}).set_placement(p, align=al)
    def rect(x1, y1, x2, y2, lay="A-MARCO", **kw):
        msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True, dxfattribs={"layer": lay, **kw})
    return txt, rect

def dibujar(doc, d, tipos_p, tipos_v):
    """Dibuja una planta en el espacio modelo, sin marco ni panel. tipos_p y tipos_v se comparten entre plantas de una
    misma lámina, así las claves de cancelería (P-1, V-1) son únicas en toda la hoja."""
    msp = doc.modelspace(); txt, rect = herramientas(msp)
    te, ti = d.get("muro_exterior", 0.15), d.get("muro_interior", 0.12)
    rooms = d["cuartos"]; interiores = [r for r in rooms if not r.get("exterior")]

    # ------------------------------------------------ terreno y exteriores
    T = d.get("terreno")
    if T:
        rect(T["x"], T["y"], T["x"] + T["ancho"], T["y"] + T["largo"], "A-TERRENO", lineweight=35)
    for r in rooms:
        piso = r.get("piso")
        if piso in PISOS:
            pat, sc, ang = PISOS[piso]
            h = msp.add_hatch(dxfattribs={"layer": "A-JARDIN" if piso == "jardin" else "A-PISOS"})
            # las escalas de PISOS están pensadas para los patrones en pulgadas; el dibujo es métrico (patrones ISO, en mm)
            h.set_pattern_fill(pat, color=94 if piso == "jardin" else 251, scale=sc / 25.4, angle=ang)
            h.paths.add_polyline_path([(r["x"], r["y"]), (r["x"] + r["ancho"], r["y"]),
                                       (r["x"] + r["ancho"], r["y"] + r["largo"]), (r["x"], r["y"] + r["largo"])], is_closed=True)
        if r.get("exterior"):
            rect(r["x"], r["y"], r["x"] + r["ancho"], r["y"] + r["largo"], "A-TERRENO", color=8, linetype="DASHED")

    # ------------------------------------------------ muros
    polys = [box(r["x"], r["y"], r["x"] + r["ancho"], r["y"] + r["largo"]) for r in interiores]
    outer = unary_union(polys)
    rings = [p.exterior for p in (outer.geoms if hasattr(outer, "geoms") else [outer])]
    walls = unary_union([p.exterior.buffer(ti / 2, cap_style=2, join_style=2) for p in polys] +
                        [r.buffer(te / 2, cap_style=2, join_style=2) for r in rings])
    def en_fachada(o):
        pt = box(o["x"] - 0.01, o["y"] - 0.01, o["x"] + 0.01, o["y"] + 0.01)
        return min(r.distance(pt) for r in rings) < 0.02
    thick = lambda o: te if en_fachada(o) else ti
    holes = []
    for o in d.get("puertas", []) + d.get("ventanas", []):
        w = o["ancho"] / 2; t = thick(o) + 0.02
        holes.append(box(o["x"] - w, o["y"] - t, o["x"] + w, o["y"] + t) if o["muro"] == "h"
                     else box(o["x"] - t, o["y"] - w, o["x"] + t, o["y"] + w))
    walls = walls.difference(unary_union(holes))
    for p in (walls.geoms if hasattr(walls, "geoms") else [walls]):
        h = msp.add_hatch(dxfattribs={"layer": "A-MUROS-RELLENO"})
        h.set_pattern_fill("ANSI31", color=8, scale=0.02)
        for i, ring in enumerate([p.exterior] + list(p.interiors)):
            pts = list(ring.coords)[:-1]
            msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "A-MUROS", "lineweight": 50})
            h.paths.add_polyline_path(pts, is_closed=True, flags=1 if i == 0 else 0)

    # ------------------------------------------------ cancelería con claves
    def tag(s, p, circ):
        if circ:
            msp.add_circle(p, 0.2, dxfattribs={"layer": "A-CANCELERIA"})
        else:
            rect(p[0] - 0.24, p[1] - 0.13, p[0] + 0.24, p[1] + 0.13, "A-CANCELERIA")
        txt(s, p, 0.11, lay="A-CANCELERIA")
    for o in d.get("puertas", []):
        if o.get("tipo") == "vano":
            continue
        w = o["ancho"]; s = 1 if o.get("abre", "+") == "+" else -1; t = thick(o)
        fin = o.get("bisagra", "inicio") == "fin"
        key = (w, o.get("alto", 2.10), o.get("descripcion", "Abatible, tambor de madera"))
        clave = tipos_p.setdefault(key, {"clave": f"P-{len(tipos_p) + 1}", "n": 0}); clave["n"] += 1
        if o["muro"] == "h":
            ins = (o["x"] + (w / 2 if fin else -w / 2), o["y"] + s * t / 2); rot, xs, ys = 0, -w if fin else w, s * w
            tp = (o["x"], o["y"] - s * 0.35)
        else:
            ins = (o["x"] + s * t / 2, o["y"] + (w / 2 if fin else -w / 2)); rot, xs, ys = 90, -w if fin else w, -s * w
            tp = (o["x"] - s * 0.38, o["y"])
        msp.add_blockref("PUERTA", ins, dxfattribs={"layer": "A-PUERTAS", "xscale": xs, "yscale": ys, "rotation": rot})
        tag(clave["clave"], tp, False)
    for o in d.get("ventanas", []):
        w = o["ancho"]; t = thick(o)
        key = (w, o.get("alto", 1.20), o.get("antepecho", 0.90))
        clave = tipos_v.setdefault(key, {"clave": f"V-{len(tipos_v) + 1}", "n": 0}); clave["n"] += 1
        if o["muro"] == "h":
            ins = (o["x"] - w / 2, o["y"]); rot = 0
        else:
            ins = (o["x"], o["y"] - w / 2); rot = 90
        msp.add_blockref("VENTANA", ins, dxfattribs={"layer": "A-VENTANAS", "xscale": w, "yscale": t, "rotation": rot})
        # clave por fuera de la fachada
        if o["muro"] == "h":
            inside = outer.contains(box(o["x"] - 0.01, o["y"] + 0.2, o["x"] + 0.01, o["y"] + 0.22))
            tag(clave["clave"], (o["x"], o["y"] + (-0.5 if inside else 0.5)), True)
        else:
            inside = outer.contains(box(o["x"] + 0.2, o["y"] - 0.01, o["x"] + 0.22, o["y"] + 0.01))
            tag(clave["clave"], (o["x"] + (-0.5 if inside else 0.5), o["y"]), True)

    for m in d.get("muebles", []):
        t = m["tipo"].upper()
        lay = "A-SANITARIOS" if t in ("WC", "LAVABO", "REGADERA", "LAVADERO") else ("A-JARDIN" if t in ("ARBOL", "MACETA") else "A-MOBILIARIO")
        msp.add_blockref(t, (m["x"], m["y"]), dxfattribs={"layer": lay, "rotation": m.get("rot", 0)})

    # ------------------------------------------------ nombres, áreas y niveles
    areas = []
    for r in rooms:
        a = (r["ancho"] - (0 if r.get("exterior") else ti)) * (r["largo"] - (0 if r.get("exterior") else ti))
        areas.append((r["nombre"], a, bool(r.get("exterior"))))
        cx = r["x"] + r["ancho"] / 2 + r.get("etiqueta_dx", 0); cy = r["y"] + r["largo"] / 2 + r.get("etiqueta_dy", 0)
        k = r.get("etiqueta_escala", 1.0)      # < 1 achica la etiqueta en locales chicos
        txt(r["nombre"].upper(), (cx, cy + 0.1 * k), 0.2 * k, TA.BOTTOM_CENTER)
        txt(f"{a:.2f} m²", (cx, cy - 0.02 * k), 0.12 * k, TA.TOP_CENTER, 8)
        npt = r.get("npt", 0.0 if r.get("exterior") else d.get("npt_interior", 0.15))
        txt(f"N.P.T. {'±' if npt == 0 else '+' if npt > 0 else ''}{npt:.2f}", (cx, cy - 0.24 * k), 0.1 * k, TA.TOP_CENTER, 8)

    # ------------------------------------------------ ejes y cotas
    xs = sorted({round(v, 3) for r in interiores for v in (r["x"], r["x"] + r["ancho"])})
    ys = sorted({round(v, 3) for r in interiores for v in (r["y"], r["y"] + r["largo"])})
    bx0, by0, bx1, by1 = (T["x"], T["y"], T["x"] + T["ancho"], T["y"] + T["largo"]) if T else outer.bounds
    top = max(by1, outer.bounds[3]) + 0.6; left = min(bx0, outer.bounds[0]) - 0.6
    def dim(p1, p2, base, ang=0):
        msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=ang, dimstyle="ARQ", dxfattribs={"layer": "A-COTAS"}).render()
    def escalonar(vs):
        # ejes a menos de un globo de distancia: el globo siguiente se corre 0.7 hacia afuera para que no se pisen
        off = []
        for i, v in enumerate(vs):
            off.append(0.7 if i and v - vs[i - 1] < 0.66 and off[-1] == 0 else 0.0)
        return off
    ox, oy = escalonar(xs), escalonar(ys)
    for i, (x, o) in enumerate(zip(xs, ox)):
        msp.add_line((x, outer.bounds[1] - 0.3), (x, top + 1.5 + o), dxfattribs={"layer": "A-EJES"})
        msp.add_circle((x, top + 1.8 + o), 0.3, dxfattribs={"layer": "A-TEXTOS"})
        txt(str(i + 1), (x, top + 1.8 + o), 0.24)
    for i, (y, o) in enumerate(zip(ys, oy)):
        msp.add_line((left - 1.5 - o, y), (outer.bounds[2] + 0.3, y), dxfattribs={"layer": "A-EJES"})
        msp.add_circle((left - 1.8 - o, y), 0.3, dxfattribs={"layer": "A-TEXTOS"})
        txt(chr(65 + i), (left - 1.8 - o, y), 0.24)
    for a, b in zip(xs, xs[1:]):
        dim((a, ys[-1]), (b, ys[-1]), (0, top + 0.1))
    dim((xs[0], ys[-1]), (xs[-1], ys[-1]), (0, top + 0.7))
    for a, b in zip(ys, ys[1:]):
        dim((xs[0], a), (xs[0], b), (left - 0.1, 0), 90)
    dim((xs[0], ys[0]), (xs[0], ys[-1]), (left - 0.7, 0), 90)
    if T:
        dim((bx0, by0), (bx1, by0), (0, by0 - 0.7))
        dim((bx1, by0), (bx1, by1), (bx1 + 0.7, 0), 90)
        txt("COLINDANCIA", ((bx0 + bx1) / 2, by1 + 0.15), 0.12, TA.BOTTOM_CENTER, 8)
        txt(d.get("calle", "CALLE"), ((bx0 + bx1) / 2, by0 - 1.5), 0.3, TA.MIDDLE_CENTER)
        msp.add_line((bx0 - 1, by0 - 1.1), (bx1 + 1, by0 - 1.1), dxfattribs={"layer": "A-TERRENO", "color": 8})
        txt("BANQUETA", ((bx0 + bx1) / 2, by0 - 0.85), 0.1, TA.MIDDLE_CENTER, 8)

    # ------------------------------------------------ cortes
    for c in d.get("cortes", []):
        (x1, y1), (x2, y2) = c["p1"], c["p2"]
        msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer": "A-CORTES"})
        L = math.hypot(x2 - x1, y2 - y1); ux, uy = (x2 - x1) / L, (y2 - y1) / L
        nx, ny = (-uy, ux) if c.get("mira", "+") == "+" else (uy, -ux)
        for (px, py), lab in (((x1, y1), c["nombre"]), ((x2, y2), c["nombre"] + "'")):
            msp.add_line((px, py), (px + nx * 0.6, py + ny * 0.6), dxfattribs={"layer": "A-CORTES", "linetype": "CONTINUOUS", "lineweight": 50})
            tip = (px + nx * 0.6, py + ny * 0.6)
            msp.add_solid([(tip[0] + nx * 0.25, tip[1] + ny * 0.25), (tip[0] + ux * 0.12, tip[1] + uy * 0.12),
                           (tip[0] - ux * 0.12, tip[1] - uy * 0.12)], dxfattribs={"layer": "A-CORTES"})
            msp.add_circle((px - ux * 0.35 * (1 if lab == c["nombre"] else -1), py - uy * 0.35 * (1 if lab == c["nombre"] else -1)), 0.25,
                           dxfattribs={"layer": "A-CORTES", "linetype": "CONTINUOUS"})
            txt(lab, (px - ux * 0.35 * (1 if lab == c["nombre"] else -1), py - uy * 0.35 * (1 if lab == c["nombre"] else -1)), 0.18)

    return dict(areas=areas, outer=outer, te=te, T=T, left=left, top=top, by0=by0, bx1=bx1, ox=ox, oy=oy)

def main(src, out, png=None, pdf=None, hoja=None):
    d = json.load(open(src, encoding="utf-8"))
    if "plantas" in d:
        return lamina(d, os.path.dirname(os.path.abspath(src)), out, png, pdf, hoja)
    doc = nuevo_doc(); tipos_p, tipos_v = {}, {}
    g = dibujar(doc, d, tipos_p, tipos_v)
    outer, T = g["outer"], g["T"]
    a_int = sum(a for _, a, e in g["areas"] if not e)
    a_cons = outer.buffer(g["te"] / 2, join_style=2).area
    filas = [[n, f"{a:.2f}"] for n, a, e in g["areas"] if not e]
    filas += [["Construida (a paños exteriores)", f"{a_cons:.2f}"]]
    if T:
        filas += [["Terreno", f"{T['ancho'] * T['largo']:.2f}"], ["Área libre", f"{T['ancho'] * T['largo'] - a_cons:.2f}"]]
    caja = (g["left"] - 2.6 - max(g["oy"]), (g["by0"] if T else outer.bounds[1]) - 2.2,
            max(g["bx1"], outer.bounds[2]) + 1.8, g["top"] + 2.6 + max(g["ox"]))
    hoja, esc, X0, Y0 = componer_hoja(doc, d, caja, filas, tipos_p, tipos_v, hoja or d.get("hoja"), bool(pdf))
    doc.saveas(out)
    print(f"DXF: {out} | área interior {a_int:.2f} m² | construida {a_cons:.2f} m² | puertas {sum(v['n'] for v in tipos_p.values())} | ventanas {sum(v['n'] for v in tipos_v.values())}")
    if png: preview(doc, png)
    if pdf: imprimir(doc, pdf, hoja, esc, X0, Y0)

def desplazar(d, dx, dy):
    """Copia del JSON de una planta con todas sus coordenadas corridas (dx, dy)."""
    d = json.loads(json.dumps(d))
    for k in ("cuartos", "puertas", "ventanas", "muebles"):
        for o in d.get(k, []):
            o["x"] = round(o["x"] + dx, 6); o["y"] = round(o["y"] + dy, 6)
    if d.get("terreno"):
        d["terreno"]["x"] += dx; d["terreno"]["y"] += dy
    for c in d.get("cortes", []):
        c["p1"] = [c["p1"][0] + dx, c["p1"][1] + dy]; c["p2"] = [c["p2"][0] + dx, c["p2"][1] + dy]
    return d

def extension(d):
    """Caja del dibujo de una planta (ejes, cotas y claves incluidos) en sus propias coordenadas."""
    from ezdxf import bbox
    doc = nuevo_doc(); dibujar(doc, d, {}, {})
    e = bbox.extents(doc.modelspace())
    return e.extmin.x, e.extmin.y, e.extmax.x, e.extmax.y

def ancho_texto(s, h):
    try:
        from ezdxf.fonts import fonts
        return fonts.make_font("LiberationSans-Regular.ttf", cap_height=h).text_width(s)  # mismas medidas que Arial
    except Exception:
        return 0.68 * h * len(s)

def lamina(L, base, out, png=None, pdf=None, hoja=None):
    """Varias plantas lado a lado en una sola hoja, con un solo panel de tablas y un solo membrete.
    L["plantas"]: lista de {"archivo": JSON de la planta (relativo a este JSON), "titulo", "abreviatura"}."""
    from ezdxf import bbox
    plantas = [(p, json.load(open(os.path.join(base, p["archivo"]), encoding="utf-8"))) for p in L["plantas"]]
    doc = nuevo_doc(); msp = doc.modelspace(); txt, rect = herramientas(msp)
    tipos_p, tipos_v = {}, {}
    sep = L.get("separacion", 2.5)
    cajas = [extension(d) for _, d in plantas]
    y_titulo = min(c[1] for c in cajas) - 1.0          # todos los títulos a la misma altura
    x = 0.0; filas = []; total = 0.0; a_int = 0.0
    for (p, d), c in zip(plantas, cajas):
        g = dibujar(doc, desplazar(d, round(x - c[0], 3), 0), tipos_p, tipos_v)
        cons = g["outer"].buffer(g["te"] / 2, join_style=2).area; total += cons
        a_int += sum(a for _, a, e in g["areas"] if not e)
        filas += [[p["titulo"], ""]] + [[n, f"{a:.2f}"] for n, a, e in g["areas"] if not e]
        filas += [[f"Construida {p.get('abreviatura', p['titulo'].lower())} (a paños exteriores)", f"{cons:.2f}"]]
        ob = g["outer"].bounds; cx = (ob[0] + ob[2]) / 2
        txt(p["titulo"], (cx, y_titulo), 0.35, TA.BOTTOM_CENTER)
        w = ancho_texto(p["titulo"], 0.35) / 2 + 0.3
        msp.add_line((cx - w, y_titulo - 0.12), (cx + w, y_titulo - 0.12), dxfattribs={"layer": "A-TEXTOS", "lineweight": 50})
        txt(f"ESCALA {L.get('membrete', {}).get('escala', '1:50')}", (cx, y_titulo - 0.3), 0.16, TA.TOP_CENTER)
        x += c[2] - c[0] + sep
    filas += [["Construida total", f"{total:.2f}"]]
    e = bbox.extents(msp)
    caja = (e.extmin.x - 0.5, e.extmin.y - 0.8, e.extmax.x + 0.5, e.extmax.y + 0.8)
    hoja, esc, X0, Y0 = componer_hoja(doc, L, caja, filas, tipos_p, tipos_v, hoja or L.get("hoja"), bool(pdf))
    doc.saveas(out)
    print(f"DXF: {out} | {len(plantas)} plantas | área interior {a_int:.2f} m² | construida {total:.2f} m² | "
          f"puertas {sum(v['n'] for v in tipos_p.values())} | ventanas {sum(v['n'] for v in tipos_v.values())}")
    if png: preview(doc, png)
    if pdf: imprimir(doc, pdf, hoja, esc, X0, Y0)

def componer_hoja(doc, d, caja, filas_areas, tipos_p, tipos_v, hoja=None, ajustar=False):
    """Marco, panel de tablas, notas, norte y membrete alrededor de lo ya dibujado. caja = (X0, Y0, PX, Y1): marco
    izquierdo, inferior y superior y el borde izquierdo del panel cuando la hoja no se ajusta a un papel."""
    msp = doc.modelspace(); txt, rect = herramientas(msp)
    X0, Y0, PX, Y1 = caja
    # alto mínimo de la hoja para que tablas y notas no tapen el membrete
    alto_tablas = sum(0.72 + (n + 1) * 0.36 for n in (len(filas_areas), len(tipos_p), len(tipos_v)))
    alto_notas = 0.35 + 0.3 * len(d.get("notas", [0] * 4))
    minimo = 0.62 * 7.6 + 0.4 + 0.7 + alto_tablas + alto_notas
    Y1 = max(Y1, Y0 + minimo)
    X1 = PX + 6.4
    esc = escala(d)
    if hoja or ajustar:
        # marco del tamaño del papel a la escala del membrete; el dibujo queda centrado a la izquierda del panel
        hoja = hoja or next((h for h in ("A4", "A3", "A2", "A1", "A0") if cabe(h, esc, X1 - X0, Y1 - Y0)), "A0")
        if not cabe(hoja, esc, X1 - X0, Y1 - Y0):
            raise SystemExit(f"El plano no entra en {hoja} a 1:{esc}: necesita {(X1 - X0) * 1000 / esc + MARGEN[0] + MARGEN[1]:.0f} x "
                             f"{(Y1 - Y0) * 1000 / esc + 2 * MARGEN[1]:.0f} mm")
        from ezdxf import bbox
        e = bbox.extents(msp)                     # solo el dibujo: el marco y el panel todavía no existen
        W, H = marco_m(hoja, esc); panel = X1 - PX
        X0 = (e.extmin.x + e.extmax.x) / 2 - (W - panel) / 2; X1 = X0 + W; PX = X1 - panel
        Y0 = (e.extmin.y + e.extmax.y) / 2 - H / 2; Y1 = Y0 + H
        doc.header["$LTSCALE"] = 0.01 * esc       # ejes y trazos con rayas de unos 20 mm en el papel
    rect(X0, Y0, X1, Y1, "A-MARCO", lineweight=70)
    msp.add_line((PX, Y0), (PX, Y1), dxfattribs={"layer": "A-MARCO", "lineweight": 50})
    def tabla(y, titulo, cols, filas):
        rh = 0.36; W = X1 - PX - 0.4; x0 = PX + 0.2
        txt(titulo, (x0, y), 0.2, TA.BOTTOM_LEFT); y -= 0.12
        allrows = [[c for c, _ in cols]] + filas
        for k in range(len(allrows) + 1):
            msp.add_line((x0, y - k * rh), (x0 + W, y - k * rh), dxfattribs={"layer": "A-MARCO", "color": 8})
        xx = x0
        for (c, f), _ in zip(cols, range(len(cols))):
            msp.add_line((xx, y), (xx, y - len(allrows) * rh), dxfattribs={"layer": "A-MARCO", "color": 8}); xx += W * f
        msp.add_line((x0 + W, y), (x0 + W, y - len(allrows) * rh), dxfattribs={"layer": "A-MARCO", "color": 8})
        for k, row in enumerate(allrows):
            xx = x0
            for (c, f), v in zip(cols, row):
                txt(str(v), (xx + 0.08, y - (k + 0.5) * rh), 0.12 if k else 0.11, TA.MIDDLE_LEFT, 7 if k else 4); xx += W * f
        return y - len(allrows) * rh - 0.6
    y = Y1 - 0.7 - (1.3 if Y1 - Y0 - minimo >= 1.3 else 0)   # con lugar, las tablas empiezan debajo del norte
    y = tabla(y, "CUADRO DE ÁREAS (m²)", [("LOCAL", 0.72), ("ÁREA", 0.28)], filas_areas)
    filas = [[v["clave"], f"{k[0]:.2f}", f"{k[1]:.2f}", v["n"], k[2]] for k, v in tipos_p.items()]
    y = tabla(y, "CANCELERÍA · PUERTAS", [("CLAVE", 0.14), ("ANCHO", 0.15), ("ALTO", 0.13), ("CANT", 0.12), ("DESCRIPCIÓN", 0.46)], filas)
    filas = [[v["clave"], f"{k[0]:.2f}", f"{k[1]:.2f}", f"{k[2]:.2f}", v["n"]] for k, v in tipos_v.items()]
    y = tabla(y, "CANCELERÍA · VENTANAS", [("CLAVE", 0.16), ("ANCHO", 0.2), ("ALTO", 0.2), ("ANTEPECHO", 0.26), ("CANT", 0.18)], filas)
    notas = d.get("notas", ["Cotas en metros, a ejes de muro.", "Las cotas rigen sobre el dibujo.",
                             "Verificar medidas en obra antes de ejecutar.", "N.P.T. = nivel de piso terminado."])
    txt("NOTAS GENERALES", (PX + 0.2, y), 0.2, TA.BOTTOM_LEFT); y -= 0.35
    for i, n in enumerate(notas):
        txt(f"{i + 1}. {n}", (PX + 0.2, y - i * 0.3), 0.12, TA.MIDDLE_LEFT)
    # norte
    nx_, ny_ = X1 - 1.0, Y1 - 1.0
    msp.add_circle((nx_, ny_), 0.45, dxfattribs={"layer": "A-MARCO"})
    msp.add_solid([(nx_, ny_ + 0.45), (nx_ - 0.15, ny_ - 0.25), (nx_ + 0.15, ny_ - 0.25)], dxfattribs={"layer": "A-MARCO"})
    txt("N", (nx_, ny_ + 0.6), 0.22, TA.BOTTOM_CENTER)
    # membrete
    M = d.get("membrete", {})
    campos = [("PROYECTO", M.get("proyecto", "CASA HABITACIÓN")), ("UBICACIÓN", M.get("ubicacion", "-")),
              ("PROPIETARIO", M.get("propietario", "-")), ("PLANO", M.get("plano", "PLANTA ARQUITECTÓNICA")),
              ("PROYECTÓ", M.get("proyecto_por", "-")), ("FECHA", M.get("fecha", "-"))]
    hb = 0.62; ymb = Y0 + hb * (len(campos) + 1.6)
    msp.add_line((PX, ymb), (X1, ymb), dxfattribs={"layer": "A-MARCO", "lineweight": 50})
    for i, (k, v) in enumerate(campos):
        yy = ymb - hb * (i + 1)
        msp.add_line((PX, yy), (X1, yy), dxfattribs={"layer": "A-MARCO", "color": 8})
        txt(k, (PX + 0.2, yy + hb * 0.72), 0.09, TA.MIDDLE_LEFT, 8)
        txt(v, (PX + 0.2, yy + hb * 0.32), 0.16, TA.MIDDLE_LEFT)
    yy = ymb - hb * (len(campos) + 1.6)
    msp.add_line((PX + 3.2, Y0), (PX + 3.2, ymb - hb * len(campos)), dxfattribs={"layer": "A-MARCO", "color": 8})
    txt("ESCALA", (PX + 0.2, Y0 + hb * 1.3), 0.09, TA.MIDDLE_LEFT, 8)
    txt(M.get("escala", "1:75"), (PX + 0.2, Y0 + hb * 0.65), 0.22, TA.MIDDLE_LEFT)
    txt("CLAVE", (PX + 3.4, Y0 + hb * 1.3), 0.09, TA.MIDDLE_LEFT, 8)
    txt(M.get("clave", "A-01"), (PX + 3.4, Y0 + hb * 0.6), 0.45, TA.MIDDLE_LEFT, 4)

    doc.set_modelspace_vport(height=(Y1 - Y0) * 1.04, center=((X0 + X1) / 2, (Y0 + Y1) / 2))
    return hoja, esc, X0, Y0

# ------------------------------------------------------------------ hoja e impresión
PAPEL = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594), "A0": (1189, 841)}  # mm, horizontal
MARGEN = (20, 10)  # mm: izquierdo (para encuadernar) y los demás

def escala(d):
    return int(str(d.get("membrete", {}).get("escala", "1:75")).split(":")[-1])

def marco_m(hoja, esc):
    pw, ph = PAPEL[hoja]
    return (pw - MARGEN[0] - MARGEN[1]) * esc / 1000, (ph - 2 * MARGEN[1]) * esc / 1000

def cabe(hoja, esc, w, h):
    W, H = marco_m(hoja, esc)
    return w <= W + 1e-6 and h <= H + 1e-6

# capa: (grosor de pluma en mm, gris de 0 = negro a 1 = blanco)
PLUMAS = {"A-MUROS": (0.50, 0), "A-MUROS-RELLENO": (0.09, 0.45), "A-PUERTAS": (0.25, 0), "A-VENTANAS": (0.25, 0),
          "A-MOBILIARIO": (0.13, 0.45), "A-SANITARIOS": (0.18, 0.3), "A-PISOS": (0.05, 0.78), "A-JARDIN": (0.09, 0.6),
          "A-COTAS": (0.13, 0), "A-EJES": (0.13, 0.4), "A-TEXTOS": (0.18, 0), "A-CORTES": (0.35, 0),
          "A-TERRENO": (0.25, 0.2), "A-CANCELERIA": (0.18, 0), "A-MARCO": (0.18, 0)}

def imprimir(doc, ruta, hoja, esc, X0, Y0):
    """PDF vectorial a escala exacta: 1 m del dibujo = 1000/esc mm del papel."""
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.config import Configuration, BackgroundPolicy, ColorPolicy, LineweightPolicy
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    st = doc.styles.get("ARQ")
    if st: st.dxf.font = "LiberationSans-Regular.ttf"   # mismas medidas que Arial, que en Linux no suele estar
    def pluma(ent, p):
        g, gris = PLUMAS.get(p.layer.upper(), (0.18, 0))
        if ent.dxf.hasattr("color") and ent.dxf.color == 8: gris = max(gris, 0.45)
        if ent.dxf.hasattr("lineweight") and ent.dxf.lineweight > 0: g = ent.dxf.lineweight / 100
        v = round(255 * gris); p.color = f"#{v:02x}{v:02x}{v:02x}"; p.lineweight = g
    pw, ph = PAPEL[hoja]; k = esc / 1000
    fig = plt.figure(figsize=(pw / 25.4, ph / 25.4)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_axis_off()
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.COLOR,
                        lineweight_policy=LineweightPolicy.ABSOLUTE, lineweight_scaling=1.0)
    fe = Frontend(RenderContext(doc), MatplotlibBackend(ax, adjust_figure=False), config=cfg)
    fe.push_property_override_function(pluma)
    fe.draw_layout(doc.modelspace(), finalize=True)
    x0, y0 = X0 - MARGEN[0] * k, Y0 - MARGEN[1] * k
    ax.set_xlim(x0, x0 + pw * k); ax.set_ylim(y0, y0 + ph * k); ax.set_aspect("equal", adjustable="box")
    fig.savefig(ruta, format="pdf", facecolor="white")
    plt.close(fig)
    print(f"PDF: {ruta} | {hoja} horizontal ({pw} x {ph} mm) a 1:{esc}")

def preview(doc, png):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    fig = plt.figure(figsize=(16, 11)); ax = fig.add_axes([0, 0, 1, 1])
    Frontend(RenderContext(doc), MatplotlibBackend(ax)).draw_layout(doc.modelspace())
    fig.savefig(png, dpi=140, facecolor="#212830"); print("PNG:", png)

if __name__ == "__main__":
    a = sys.argv[1:]
    op = lambda k: a[a.index(k) + 1] if k in a else None
    main(a[0], a[1], op("--png"), op("--pdf"), op("--hoja"))
