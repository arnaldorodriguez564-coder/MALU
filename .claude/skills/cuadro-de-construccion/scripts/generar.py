"""Plano topográfico profesional: polígono, cuadro de construcción, ángulos internos, cuadrícula de coordenadas,
colindancias, escala gráfica, notas y membrete, a partir de las coordenadas de los vértices.

Uso:  python generar.py datos.json salida.dxf [--png vista.png]
JSON: {"titulo", "sistema": "UTM ZONA 14N · ITRF2008", "vertices": [{"id": "1", "x": E, "y": N}, ...],
       "colindancias": ["Lote 13", "Calle Roble", ...]   # una por lado, en el mismo orden (opcional)
       "membrete": {"proyecto", "ubicacion", "propietario", "proyecto_por", "reviso", "fecha", "escala", "clave"},
       "notas": [...]}
"""
import json, math, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

def dms(a):
    d = int(a); m = int((a - d) * 60); s = round(((a - d) * 60 - m) * 60, 2)
    if s >= 60: s -= 60; m += 1
    if m >= 60: m -= 60; d += 1
    return d, m, s

def rumbo(dx, dy):
    az = math.degrees(math.atan2(dx, dy)) % 360
    if az <= 90:   q, a = ("N", "E"), az
    elif az <= 180: q, a = ("S", "E"), 180 - az
    elif az <= 270: q, a = ("S", "W"), az - 180
    else:           q, a = ("N", "W"), 360 - az
    d, m, s = dms(a)
    return f"{q[0]} {d:02d}°{m:02d}'{s:05.2f}\" {q[1]}", az

def nice(v):
    for n in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if n >= v: return n
    return 1000

def membrete(msp, txt, X1, Y0, h, M, plano):
    W, H = 46 * h, 10 * h; x0 = X1 - W
    L = lambda a, b, **k: msp.add_line(a, b, dxfattribs={"layer": "T-MARCO", **k})
    for y in (Y0, Y0 + H): L((x0, y), (X1, y), lineweight=50)
    L((x0, Y0), (x0, Y0 + H), lineweight=50)
    c1, c2 = x0 + 0.58 * W, x0 + 0.8 * W
    L((c1, Y0), (c1, Y0 + H)); L((c2, Y0), (c2, Y0 + H))
    rows = [("PROYECTO", M.get("proyecto", "LEVANTAMIENTO TOPOGRÁFICO")), ("PLANO", M.get("plano", plano)),
            ("UBICACIÓN", M.get("ubicacion", "-")), ("PROPIETARIO", M.get("propietario", "-"))]
    for i, (k, v) in enumerate(rows):
        y = Y0 + H - (i + 1) * H / 4
        if i: L((x0, y + H / 4), (c1, y + H / 4), color=8)
        txt(k, (x0 + h * 0.6, y + H / 4 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
        txt(v, (x0 + h * 0.6, y + h * 0.9), h * (1.0 if i < 2 else 0.85), TA.MIDDLE_LEFT)
    for i, (k, v) in enumerate([("LEVANTÓ / DIBUJÓ", M.get("proyecto_por", "-")), ("REVISÓ", M.get("reviso", "-")),
                                ("FECHA", M.get("fecha", "-"))]):
        y = Y0 + H - (i + 1) * H / 3
        if i: L((c1, y + H / 3), (c2, y + H / 3), color=8)
        txt(k, (c1 + h * 0.5, y + H / 3 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
        txt(v, (c1 + h * 0.5, y + h * 1.1), h * 0.8, TA.MIDDLE_LEFT)
    L((c2, Y0 + H / 2), (X1, Y0 + H / 2), color=8)
    txt("ESCALA", (c2 + h * 0.5, Y0 + H - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
    txt(M.get("escala", "1:500"), (c2 + h * 0.5, Y0 + H * 0.68), h * 1.2, TA.MIDDLE_LEFT)
    txt("CLAVE", (c2 + h * 0.5, Y0 + H / 2 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
    txt(M.get("clave", "T-01"), (c2 + h * 0.5, Y0 + H * 0.2), h * 1.8, TA.MIDDLE_LEFT, 4)
    return x0, Y0 + H

def main(src, out, png=None):
    data = json.load(open(src, encoding="utf-8"))
    V = data["vertices"]; n = len(V); col = data.get("colindancias")
    xs = [v["x"] for v in V]; ys = [v["y"] for v in V]
    signed = sum(xs[i] * ys[(i + 1) % n] - xs[(i + 1) % n] * ys[i] for i in range(n)) / 2
    area = abs(signed); ccw = signed > 0
    span = max(max(xs) - min(xs), max(ys) - min(ys))
    h = span / 55

    doc = ezdxf.new("R2018", setup=True); doc.units = ezdxf.units.M
    msp = doc.modelspace()
    for nm, c, lt in (("T-POLIGONAL", 1, "CONTINUOUS"), ("T-VERTICES", 3, "CONTINUOUS"), ("T-TEXTOS", 7, "CONTINUOUS"),
                      ("T-CUADRO", 4, "CONTINUOUS"), ("T-DISTANCIAS", 2, "CONTINUOUS"), ("T-ANGULOS", 6, "CONTINUOUS"),
                      ("T-CUADRICULA", 8, "CONTINUOUS"), ("T-COLINDANCIAS", 30, "CONTINUOUS"), ("T-MARCO", 7, "CONTINUOUS")):
        doc.layers.add(nm, color=c, linetype=lt)
    doc.styles.add("TOPO", font="arial.ttf")
    def txt(s, p, hh=h, al=TA.MIDDLE_CENTER, color=256, lay="T-TEXTOS", rot=0):
        msp.add_text(s, height=hh, rotation=rot, dxfattribs={"layer": lay, "style": "TOPO", "color": color}).set_placement(p, align=al)

    # ---- cuadrícula de coordenadas
    step = nice(span / 4)
    gx0 = math.floor((min(xs) - span * 0.12) / step) * step; gx1 = math.ceil((max(xs) + span * 0.12) / step) * step
    gy0 = math.floor((min(ys) - span * 0.12) / step) * step; gy1 = math.ceil((max(ys) + span * 0.12) / step) * step
    msp.add_lwpolyline([(gx0, gy0), (gx1, gy0), (gx1, gy1), (gx0, gy1)], close=True, dxfattribs={"layer": "T-CUADRICULA"})
    gx = gx0
    while gx <= gx1 + 1e-6:
        gy = gy0
        while gy <= gy1 + 1e-6:
            c = h * 0.5
            msp.add_line((gx - c, gy), (gx + c, gy), dxfattribs={"layer": "T-CUADRICULA"})
            msp.add_line((gx, gy - c), (gx, gy + c), dxfattribs={"layer": "T-CUADRICULA"})
            gy += step
        txt(f"E {gx:,.0f}", (gx, gy0 - h * 1.2), h * 0.6, TA.TOP_CENTER, 8)
        gx += step
    gy = gy0
    while gy <= gy1 + 1e-6:
        txt(f"N {gy:,.0f}", (gx0 - h * 0.6, gy), h * 0.6, TA.MIDDLE_RIGHT, 8, rot=0)
        gy += step

    # ---- polígono, vértices, distancias, ángulos
    pts = [(v["x"], v["y"]) for v in V]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "T-POLIGONAL", "lineweight": 50})
    hatch = msp.add_hatch(dxfattribs={"layer": "T-POLIGONAL"})
    hatch.set_pattern_fill("ANSI31", color=8, scale=span / 60)
    hatch.paths.add_polyline_path(pts, is_closed=True)
    cx, cy = sum(xs) / n, sum(ys) / n
    suma = 0
    for i, v in enumerate(V):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        msp.add_circle(p1, h * 0.35, dxfattribs={"layer": "T-VERTICES"})
        dx, dy = p1[0] - cx, p1[1] - cy; L = math.hypot(dx, dy) or 1
        txt(str(v["id"]), (p1[0] + dx / L * h * 1.6, p1[1] + dy / L * h * 1.6), h * 1.2, lay="T-VERTICES")
        a_in = math.degrees(math.atan2(p0[1] - p1[1], p0[0] - p1[0])); a_out = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
        ang = (a_in - a_out) % 360 if ccw else (a_out - a_in) % 360
        suma += ang
        start, end = (a_out, a_in) if ccw else (a_in, a_out)
        msp.add_arc(p1, h * 2.2, start, end, dxfattribs={"layer": "T-ANGULOS"})
        mid = math.radians(start + ((end - start) % 360) / 2)
        d_, m_, s_ = dms(ang)
        txt(f"{d_}°{m_:02d}'{s_:04.1f}\"", (p1[0] + math.cos(mid) * h * 4.2, p1[1] + math.sin(mid) * h * 4.2), h * 0.6, lay="T-ANGULOS")
    rows, perim = [], 0
    for i in range(n):
        a, b = V[i], V[(i + 1) % n]
        dx, dy = b["x"] - a["x"], b["y"] - a["y"]; d = math.hypot(dx, dy); perim += d
        r, az = rumbo(dx, dy)
        rows.append((a["id"], b["id"], r, d, b))
        ang = math.degrees(math.atan2(dy, dx))
        if ang > 90: ang -= 180
        if ang < -90: ang += 180
        mx, my = (a["x"] + b["x"]) / 2, (a["y"] + b["y"]) / 2
        nx, ny = mx - cx, my - cy; L = math.hypot(nx, ny) or 1
        txt(f"{d:.2f} m", (mx - nx / L * h * 0.9, my - ny / L * h * 0.9), h * 0.75, lay="T-DISTANCIAS", rot=ang)
        if col and i < len(col):
            txt(col[i].upper(), (mx + nx / L * h * 2.2, my + ny / L * h * 2.2), h * 0.7, lay="T-COLINDANCIAS", rot=ang)
    txt("SUPERFICIE", (cx, cy + h * 0.9), h * 1.1)
    txt(f"{area:,.2f} m²", (cx, cy - h * 0.6), h * 1.3)
    cierre = abs(suma - (n - 2) * 180)

    # ---- hoja
    Wt_cols = [("EST", 3.5), ("PV", 3.5), ("RUMBO", 15), ("DISTANCIA", 9), ("V", 3.5), ("Y (NORTE)", 12), ("X (ESTE)", 11)]
    th = h * 0.7; rh = h * 1.7
    widths = [w * th for _, w in Wt_cols]; Wt = sum(widths)
    PX = gx1 + h * 6
    FX0, FY0 = gx0 - h * 9, gy0 - h * 5
    FX1 = PX + max(Wt, 46 * h) + h * 3
    FY1 = gy1 + h * 5
    msp.add_lwpolyline([(FX0, FY0), (FX1, FY0), (FX1, FY1), (FX0, FY1)], close=True, dxfattribs={"layer": "T-MARCO", "lineweight": 70})
    txt(data.get("titulo", "LEVANTAMIENTO TOPOGRÁFICO"), (gx0, gy1 + h * 2), h * 1.5, TA.BOTTOM_LEFT)
    # cuadro de construcción
    X0, Y0 = PX, gy1
    body = [[str(r[0]), str(r[1]), r[2], f"{r[3]:.3f}", str(r[4]["id"]), f"{r[4]['y']:,.3f}", f"{r[4]['x']:,.3f}"] for r in rows]
    nr = 2 + len(body) + 3
    for k in range(nr + 1):
        msp.add_line((X0, Y0 - k * rh), (X0 + Wt, Y0 - k * rh), dxfattribs={"layer": "T-CUADRO"})
    for xx in (X0, X0 + Wt):
        msp.add_line((xx, Y0), (xx, Y0 - nr * rh), dxfattribs={"layer": "T-CUADRO"})
    x = X0
    for ww in widths[:-1]:
        x += ww; msp.add_line((x, Y0 - rh), (x, Y0 - (2 + len(body)) * rh), dxfattribs={"layer": "T-CUADRO"})
    txt("CUADRO DE CONSTRUCCIÓN", (X0 + Wt / 2, Y0 - rh / 2), th * 1.2)
    x = X0
    for (name, _), ww in zip(Wt_cols, widths):
        txt(name, (x + ww / 2, Y0 - rh * 1.5), th, color=4); x += ww
    for r_, row in enumerate(body):
        x = X0
        for val, ww in zip(row, widths):
            txt(val, (x + ww / 2, Y0 - rh * (2.5 + r_)), th); x += ww
    yb = Y0 - rh * (2 + len(body))
    for k, s in enumerate([f"SUPERFICIE = {area:,.3f} m²  ({area / 10000:.4f} ha)", f"PERÍMETRO = {perim:,.3f} m",
                           f"Σ ÁNGULOS INTERNOS = {suma:.4f}°  (teórica {(n - 2) * 180}°, dif. {cierre:.4f}°)"]):
        txt(s, (X0 + th, yb - rh * (k + 0.5)), th, TA.MIDDLE_LEFT)
    y = yb - rh * 3 - h * 2
    if col:
        txt("COLINDANCIAS", (X0, y), th * 1.2, TA.BOTTOM_LEFT); y -= rh * 0.9
        for i, c in enumerate(col):
            txt(f"LADO {rows[i][0]}-{rows[i][1]}  ({rows[i][2]}, {rows[i][3]:.2f} m): {c}", (X0, y), th * 0.85, TA.MIDDLE_LEFT); y -= rh * 0.8
        y -= h
    notas = data.get("notas", [f"Coordenadas en {data.get('sistema', 'sistema local')}.", "Distancias horizontales en metros.",
                               "Rumbos referidos al norte de la cuadrícula.", "Superficie calculada por coordenadas (fórmula de Gauss)."])
    txt("NOTAS", (X0, y), th * 1.2, TA.BOTTOM_LEFT); y -= rh * 0.9
    for i, s in enumerate(notas):
        txt(f"{i + 1}. {s}", (X0, y), th * 0.85, TA.MIDDLE_LEFT); y -= rh * 0.8
    # escala gráfica y norte
    sb = nice(span / 5); sx, sy = gx0, gy0 - h * 3.3
    for k in range(4):
        x1 = sx + k * sb / 2
        pts_ = [(x1, sy), (x1 + sb / 2, sy), (x1 + sb / 2, sy + h * 0.5), (x1, sy + h * 0.5)]
        if k % 2 == 0:
            msp.add_solid([pts_[0], pts_[1], pts_[3], pts_[2]], dxfattribs={"layer": "T-MARCO"})
        else:
            msp.add_lwpolyline(pts_, close=True, dxfattribs={"layer": "T-MARCO"})
        txt(f"{k * sb / 2:g}", (x1, sy - h * 0.4), h * 0.55, TA.TOP_CENTER)
    txt(f"{2 * sb:g} m", (sx + 2 * sb, sy - h * 0.4), h * 0.55, TA.TOP_CENTER)
    txt("ESCALA GRÁFICA", (sx + 2 * sb + h * 2.5, sy + h * 0.25), h * 0.6, TA.MIDDLE_LEFT)
    nx_, ny_ = gx1 - h * 2.5, gy1 - h * 3
    msp.add_circle((nx_, ny_), h * 1.3, dxfattribs={"layer": "T-MARCO"})
    msp.add_solid([(nx_, ny_ + h * 1.3), (nx_ - h * 0.45, ny_ - h * 0.8), (nx_ + h * 0.45, ny_ - h * 0.8)], dxfattribs={"layer": "T-MARCO"})
    txt("N", (nx_, ny_ + h * 1.8), h, TA.BOTTOM_CENTER)
    membrete(msp, txt, FX1, FY0, h, data.get("membrete", {}), "CUADRO DE CONSTRUCCIÓN")

    doc.set_modelspace_vport(height=(FY1 - FY0) * 1.05, center=((FX0 + FX1) / 2, (FY0 + FY1) / 2))
    doc.saveas(out)
    print(f"DXF: {out} | superficie {area:,.3f} m2 | perímetro {perim:,.3f} m | Σ ángulos {suma:.4f}° (dif {cierre:.4f}°)")
    if png: preview(doc, png)

def preview(doc, png):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import RenderContext, Frontend
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    fig = plt.figure(figsize=(16, 9.5)); ax = fig.add_axes([0, 0, 1, 1])
    Frontend(RenderContext(doc), MatplotlibBackend(ax)).draw_layout(doc.modelspace())
    fig.savefig(png, dpi=140, facecolor="#212830"); print("PNG:", png)

if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], a[a.index("--png") + 1] if "--png" in a else None)
