"""Plano de fabricación de una brida slip-on (vista frontal + corte A-A) con cotas.

Uso:  python generar.py ejemplo.json salida.dxf [--png vista.png]
JSON (mm): {"titulo", "material", "norma", "D_ext", "D_barrenos", "n_barrenos", "d_barreno",
            "espesor", "D_cara", "h_cara", "D_cuello", "L_total", "D_interior"}
"""
import json, math, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

def main(src, out, png=None):
    p = json.load(open(src, encoding="utf-8"))
    R = p["D_ext"] / 2; Rb = p["D_barrenos"] / 2; rh = p["d_barreno"] / 2
    Rf = p["D_cara"] / 2; Rc = p["D_cuello"] / 2; Ri = p["D_interior"] / 2
    t = p["espesor"]; hf = p["h_cara"]; Lt = p["L_total"]; n = p["n_barrenos"]
    h = R / 22                                            # altura de texto

    doc = ezdxf.new("R2018", setup=True); doc.units = ezdxf.units.MM
    msp = doc.modelspace()
    for nm, c, lt in (("M-VISIBLE", 7, "CONTINUOUS"), ("M-OCULTA", 8, "HIDDEN"), ("M-CENTRO", 1, "CENTER"),
                      ("M-CORTE", 4, "CONTINUOUS"), ("M-COTAS", 3, "CONTINUOUS"), ("M-TEXTOS", 7, "CONTINUOUS"),
                      ("M-MARCO", 7, "CONTINUOUS")):
        doc.layers.add(nm, color=c, linetype=lt)
    doc.header["$LTSCALE"] = R / 40
    doc.styles.add("MEC", font="arial.ttf")
    ds = doc.dimstyles.new("MEC")
    for k, v in dict(dimtxt=h * 0.9, dimasz=h * 0.8, dimexe=h * 0.5, dimexo=h * 0.4, dimgap=h * 0.3,
                     dimdec=1, dimzin=8, dimtad=1, dimclrd=3, dimclre=3, dimtxsty="MEC", dimdsep=46).items():
        ds.dxf.set(k, v)
    txt = lambda s, pt, hh=h, al=TA.MIDDLE_CENTER, lay="M-TEXTOS", color=256: msp.add_text(
        s, height=hh, dxfattribs={"layer": lay, "style": "MEC", "color": color}).set_placement(pt, align=al)
    V = {"layer": "M-VISIBLE", "lineweight": 50}

    # ---------- Vista frontal (centro en 0,0) ----------
    for r in (R, Rf):
        msp.add_circle((0, 0), r, dxfattribs=V)
    msp.add_circle((0, 0), Ri, dxfattribs=V)
    msp.add_circle((0, 0), Rc, dxfattribs={"layer": "M-OCULTA"})
    msp.add_circle((0, 0), Rb, dxfattribs={"layer": "M-CENTRO"})
    for k in range(n):
        a = 2 * math.pi * k / n + math.pi / 2 + math.pi / n
        cx, cy = Rb * math.cos(a), Rb * math.sin(a)
        msp.add_circle((cx, cy), rh, dxfattribs=V)
        msp.add_line((cx - rh * 1.4 * math.cos(a), cy - rh * 1.4 * math.sin(a)),
                     (cx + rh * 1.4 * math.cos(a), cy + rh * 1.4 * math.sin(a)), dxfattribs={"layer": "M-CENTRO"})
    e = R * 1.12
    msp.add_line((-e, 0), (e, 0), dxfattribs={"layer": "M-CENTRO"})
    msp.add_line((0, -e), (0, e), dxfattribs={"layer": "M-CENTRO"})
    msp.add_diameter_dim(center=(0, 0), radius=R, angle=210, dimstyle="MEC",
                         override={"dimtoh": 1}, dxfattribs={"layer": "M-COTAS"}).render()
    # nota de barrenos con directriz
    a = math.pi / 2 - math.pi / n
    hx, hy = Rb * math.cos(a) + rh * 0.7, Rb * math.sin(a) + rh * 0.7
    msp.add_leader([(hx, hy), (R * 0.9, R * 1.05), (R * 1.15, R * 1.05)], dimstyle="MEC", dxfattribs={"layer": "M-COTAS"})
    txt(f"{n} BARR. Ø{p['d_barreno']:g} EQ. ESP.", (R * 1.17, R * 1.05), h * 0.9, TA.MIDDLE_LEFT)
    txt(f"EN Ø{p['D_barrenos']:g} (C.B.)", (R * 1.17, R * 1.05 - h * 1.4), h * 0.9, TA.MIDDLE_LEFT)
    # línea de corte A-A
    for y in (e + h, -e - h):
        msp.add_line((-0.0, y), (0, y - math.copysign(h * 2, y)), dxfattribs={"layer": "M-VISIBLE", "lineweight": 70})
        txt("A", (h * 1.3, y), h * 1.2)
    txt("VISTA FRONTAL", (0, -R - h * 8.5), h * 1.3)

    # ---------- Corte A-A (a la derecha) ----------
    X = R * 2.2                                           # cara realzada empieza en X
    def half(s):                                         # s = +1 arriba, -1 abajo
        pts = [(X, Ri), (X, Rf), (X + hf, Rf), (X + hf, R), (X + hf + t, R), (X + hf + t, Rc),
               (X + Lt, Rc), (X + Lt, Ri)]
        return [(x, s * y) for x, y in pts]
    for s in (1, -1):
        prof = half(s)
        msp.add_lwpolyline(prof, close=True, dxfattribs=V)
        # barreno cortado por el plano A-A (hueco en el achurado)
        hole = [(X + hf, s * (Rb - rh)), (X + hf + t, s * (Rb - rh)), (X + hf + t, s * (Rb + rh)), (X + hf, s * (Rb + rh))]
        msp.add_lwpolyline(hole, close=True, dxfattribs=V)
        hatch = msp.add_hatch(dxfattribs={"layer": "M-CORTE"})
        hatch.set_pattern_fill("ANSI31", color=4, scale=h / 6)
        hatch.paths.add_polyline_path(prof, is_closed=True, flags=1)
        hatch.paths.add_polyline_path(hole, is_closed=True, flags=0)
        msp.add_line((X - h, s * Rb), (X + hf + t + h, s * Rb), dxfattribs={"layer": "M-CENTRO"})
    msp.add_line((X - h * 2, 0), (X + Lt + h * 2, 0), dxfattribs={"layer": "M-CENTRO"})
    # líneas de interior visibles detrás del corte
    msp.add_line((X, Ri), (X, -Ri), dxfattribs=V); msp.add_line((X + Lt, Ri), (X + Lt, -Ri), dxfattribs=V)
    def dim(p1, p2, base, angle=0, text="<>"):
        msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, text=text, dimstyle="MEC",
                           dxfattribs={"layer": "M-COTAS"}).render()
    b = -R - h * 3
    dim((X + hf, -R), (X + hf + t, -R), (0, b))
    dim((X, -Ri), (X + Lt, -Rc), (0, b - h * 3), text="<> TOTAL")
    dim((X, Rf), (X + hf, Rf), (0, R + h * 2))
    right = X + Lt + h * 4
    dim((X + Lt, Rc), (X + Lt, -Rc), (right, 0), 90, "Ø<>")
    dim((X + hf + t, R), (X + hf + t, -R), (right + h * 4, 0), 90, "Ø<>")
    dim((X, Ri), (X, -Ri), (X - h * 4, 0), 90, "Ø<>")
    dim((X, Rf), (X, -Rf), (X - h * 8, 0), 90, "Ø<>")
    txt("CORTE A-A", (X + Lt / 2, -R - h * 8.5), h * 1.3)

    # ---------- Rugosidad en la cara realzada ----------
    sx, sy = X - h * 4, R + h * 2.5
    msp.add_line((X, (Ri + Rf) / 2), (sx, sy), dxfattribs={"layer": "M-COTAS"})
    msp.add_line((sx, sy), (sx - h * 0.6, sy + h * 0.9), dxfattribs={"layer": "M-COTAS"})
    msp.add_line((sx, sy), (sx + h * 1.2, sy + h * 1.8), dxfattribs={"layer": "M-COTAS"})
    msp.add_line((sx + h * 1.2, sy + h * 1.8), (sx + h * 6.5, sy + h * 1.8), dxfattribs={"layer": "M-COTAS"})
    txt(p.get("acabado_cara", "125-250 µin AARH"), (sx + h * 1.4, sy + h * 2.0), h * 0.7, TA.BOTTOM_LEFT, "M-COTAS")

    # ---------- Peso calculado ----------
    import math as _m
    vol = (_m.pi * (Rf ** 2 - Ri ** 2) * hf + _m.pi * (R ** 2 - Ri ** 2) * t - n * _m.pi * rh ** 2 * t
           + _m.pi * (Rc ** 2 - Ri ** 2) * (Lt - hf - t))
    dens = p.get("densidad_g_cm3", 7.85); peso = vol * dens / 1e6

    # ---------- Hoja: marco, notas, tolerancias y membrete ----------
    x0, x1 = -R * 1.55, X + Lt + R * 1.25; y0, y1 = -R * 2.75, R * 1.55
    msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": "M-MARCO", "lineweight": 70})
    W, H = R * 2.05, R * 0.62; mx0, my1 = x1 - W, y0 + H
    L = lambda a, b, **k: msp.add_line(a, b, dxfattribs={"layer": "M-MARCO", **k})
    L((mx0, y0), (mx0, my1), lineweight=50); L((mx0, my1), (x1, my1), lineweight=50)
    c1, c2 = mx0 + 0.55 * W, mx0 + 0.8 * W
    L((c1, y0), (c1, my1)); L((c2, y0), (c2, my1))
    filas = [("PIEZA", p.get("titulo", "BRIDA")), ("MATERIAL", p.get("material", "-")), ("NORMA", p.get("norma", "-")),
             ("PESO CALCULADO", f"{peso:.2f} kg  (ρ = {dens} g/cm³)")]
    for i, (k, v) in enumerate(filas):
        yy = my1 - (i + 1) * H / 4
        if i: L((mx0, yy + H / 4), (c1, yy + H / 4), color=8)
        txt(k, (mx0 + h * 0.4, yy + H / 4 - h * 0.6), h * 0.45, TA.MIDDLE_LEFT, color=8)
        txt(v, (mx0 + h * 0.4, yy + h * 0.6), h * (0.8 if i == 0 else 0.62), TA.MIDDLE_LEFT)
    M = p.get("membrete", {})
    for i, (k, v) in enumerate([("DIBUJÓ", M.get("dibujo", "-")), ("REVISÓ", M.get("reviso", "-")), ("FECHA", M.get("fecha", "-"))]):
        yy = my1 - (i + 1) * H / 3
        if i: L((c1, yy + H / 3), (c2, yy + H / 3), color=8)
        txt(k, (c1 + h * 0.4, yy + H / 3 - h * 0.6), h * 0.45, TA.MIDDLE_LEFT, color=8)
        txt(v, (c1 + h * 0.4, yy + h * 0.8), h * 0.62, TA.MIDDLE_LEFT)
    L((c2, y0 + H / 2), (x1, y0 + H / 2), color=8)
    txt("ESCALA", (c2 + h * 0.4, my1 - h * 0.6), h * 0.45, TA.MIDDLE_LEFT, color=8)
    txt(M.get("escala", "1:2"), (c2 + h * 0.4, y0 + H * 0.68), h * 1.0, TA.MIDDLE_LEFT)
    txt("CLAVE", (c2 + h * 0.4, y0 + H / 2 - h * 0.6), h * 0.45, TA.MIDDLE_LEFT, color=8)
    txt(M.get("clave", "M-01"), (c2 + h * 0.4, y0 + H * 0.2), h * 1.3, TA.MIDDLE_LEFT, color=4)
    # tolerancias generales
    tx, ty = mx0, my1 + h * 1.0
    tol = [("RANGO (mm)", "TOL."), ("0.5 – 6", "±0.1"), ("6 – 30", "±0.2"), ("30 – 120", "±0.3"), ("120 – 400", "±0.5"), ("ÁNGULOS", "±0°30'")]
    rh2 = h * 1.05; tw = W * 0.55
    txt("TOLERANCIAS GENERALES ISO 2768-m", (tx, ty + len(tol) * rh2 + h * 0.4), h * 0.6, TA.BOTTOM_LEFT)
    for k, (a, b) in enumerate(tol):
        yy = ty + (len(tol) - k - 1) * rh2
        msp.add_lwpolyline([(tx, yy), (tx + tw, yy), (tx + tw, yy + rh2), (tx, yy + rh2)], close=True, dxfattribs={"layer": "M-MARCO", "color": 8})
        txt(a, (tx + h * 0.4, yy + rh2 / 2), h * 0.5, TA.MIDDLE_LEFT, color=4 if k == 0 else 256)
        txt(b, (tx + tw * 0.68, yy + rh2 / 2), h * 0.5, TA.MIDDLE_LEFT, color=4 if k == 0 else 256)
    txt("SISTEMA DE PROYECCIÓN: " + p.get("proyeccion", "TERCER ÁNGULO"), (tx + tw + h, ty + h * 0.3), h * 0.5, TA.BOTTOM_LEFT)
    # notas
    notas = p.get("notas", ["Acotaciones en milímetros.", "Eliminar rebabas y aristas vivas.",
                            f"Cara realzada con acabado serrado concéntrico {p.get('acabado_cara', '125-250 µin AARH')}.",
                            "Barrenos equiespaciados, a horcajadas de los ejes principales (en el corte se muestran girados al plano).",
                            f"Marcar en el borde: {p.get('marcado', 'fabricante, tamaño, clase, material y colada')}."])
    txt("NOTAS", (x0 + h, y0 + H + h * 0.6), h * 0.8, TA.BOTTOM_LEFT)
    for i, s_ in enumerate(notas):
        txt(f"{i + 1}. {s_}", (x0 + h, y0 + H - h * (0.4 + 1.2 * i)), h * 0.55, TA.TOP_LEFT)

    doc.set_modelspace_vport(height=(y1 - y0) * 1.05, center=((x0 + x1) / 2, (y0 + y1) / 2))
    doc.saveas(out); print(f"DXF: {out} | peso calculado {peso:.2f} kg")
    if png: preview(doc, png)

def preview(doc, png):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    fig = plt.figure(figsize=(14, 8)); ax = fig.add_axes([0, 0, 1, 1])
    Frontend(RenderContext(doc), MatplotlibBackend(ax)).draw_layout(doc.modelspace())
    fig.savefig(png, dpi=130, facecolor="#212830"); print("PNG:", png)

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[a.index("--png") + 1] if "--png" in a else None)
