"""Perfil longitudinal profesional (vías terrestres): terreno, rasante con curvas verticales parabólicas,
subrasante, cortes y terraplenes, tabla de datos, volúmenes por áreas extremas, notas y membrete.

Uso:  python generar.py datos.json salida.dxf [--png vista.png]
JSON: {"titulo", "exageracion_vertical": 10, "escala_h": 1000, "intervalo_tabla": 20,
       "terreno": [[cad, elev], ...],
       "rasante": [[cad, elev], [cad, elev, L_curva], ..., [cad, elev]],   # PIVs; L opcional en los intermedios
       "espesor_pavimento": 0.45,            # dibuja la subrasante (opcional)
       "seccion": {"ancho_corona": 7.0, "talud_corte": 0.5, "talud_terraplen": 1.5},   # para volúmenes (opcional)
       "membrete": {...}, "notas": [...]}
"""
import json, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import Polygon

def lin(pts, x):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if x1 <= x <= x2:
            return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
    return pts[0][1] if x < pts[0][0] else pts[-1][1]

def cad(x):
    return f"{int(x // 1000)}+{x % 1000:06.2f}"

class Rasante:
    """Tangentes entre PIVs + parábolas simétricas de longitud L centradas en cada PIV."""
    def __init__(self, piv):
        self.p = [(a[0], a[1]) for a in piv]
        self.curvas = []
        for i in range(1, len(piv) - 1):
            if len(piv[i]) > 2 and piv[i][2]:
                L = piv[i][2]; x, z = self.p[i]
                g1 = (z - self.p[i - 1][1]) / (x - self.p[i - 1][0]); g2 = (self.p[i + 1][1] - z) / (self.p[i + 1][0] - x)
                self.curvas.append(dict(x=x, z=z, L=L, g1=g1, g2=g2, pcv=x - L / 2, ptv=x + L / 2, zpcv=z - g1 * L / 2))
    def z(self, x):
        for c in self.curvas:
            if c["pcv"] <= x <= c["ptv"]:
                s = x - c["pcv"]
                return c["zpcv"] + c["g1"] * s + (c["g2"] - c["g1"]) / (2 * c["L"]) * s * s
        return lin(self.p, x)

def membrete(msp, txt, X1, Y0, h, M, plano, lay):
    W, H = 46 * h, 10 * h; x0 = X1 - W
    L = lambda a, b, **k: msp.add_line(a, b, dxfattribs={"layer": lay, **k})
    for y in (Y0, Y0 + H): L((x0, y), (X1, y), lineweight=50)
    L((x0, Y0), (x0, Y0 + H), lineweight=50)
    c1, c2 = x0 + 0.58 * W, x0 + 0.8 * W
    L((c1, Y0), (c1, Y0 + H)); L((c2, Y0), (c2, Y0 + H))
    rows = [("PROYECTO", M.get("proyecto", "-")), ("PLANO", M.get("plano", plano)),
            ("UBICACIÓN", M.get("ubicacion", "-")), ("CLIENTE", M.get("cliente", "-"))]
    for i, (k, v) in enumerate(rows):
        y = Y0 + H - (i + 1) * H / 4
        if i: L((x0, y + H / 4), (c1, y + H / 4), color=8)
        txt(k, (x0 + h * 0.6, y + H / 4 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
        txt(v, (x0 + h * 0.6, y + h * 0.9), h * (1.0 if i < 2 else 0.85), TA.MIDDLE_LEFT)
    for i, (k, v) in enumerate([("PROYECTÓ", M.get("proyecto_por", "-")), ("REVISÓ", M.get("reviso", "-")), ("FECHA", M.get("fecha", "-"))]):
        y = Y0 + H - (i + 1) * H / 3
        if i: L((c1, y + H / 3), (c2, y + H / 3), color=8)
        txt(k, (c1 + h * 0.5, y + H / 3 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
        txt(v, (c1 + h * 0.5, y + h * 1.1), h * 0.8, TA.MIDDLE_LEFT)
    L((c2, Y0 + H / 2), (X1, Y0 + H / 2), color=8)
    txt("ESCALA", (c2 + h * 0.5, Y0 + H - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
    txt(M.get("escala", "H 1:1000 · V 1:100"), (c2 + h * 0.5, Y0 + H * 0.68), h * 0.6, TA.MIDDLE_LEFT)
    txt("CLAVE", (c2 + h * 0.5, Y0 + H / 2 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, 8)
    txt(M.get("clave", "PL-01"), (c2 + h * 0.5, Y0 + H * 0.2), h * 1.8, TA.MIDDLE_LEFT, 4)

def area_seccion(hh, b, t):
    """Área trapecial aproximada de corte/terraplén para un espesor hh en el eje (m²)."""
    return b * hh + t * hh * hh

def main(src, out, png=None):
    d = json.load(open(src, encoding="utf-8"))
    T = d["terreno"]; R = Rasante(d["rasante"]); ev = d.get("exageracion_vertical", 10)
    step = d.get("intervalo_tabla", 20); esp = d.get("espesor_pavimento")
    x0, x1 = T[0][0], T[-1][0]; L = x1 - x0; h = L / 160
    fine = [x0 + i * (L / 400) for i in range(401)]
    zr = [R.z(x) for x in fine]
    zmin = min(min(p[1] for p in T), min(zr)) - (esp or 0); zmax = max(max(p[1] for p in T), max(zr))
    zb = int(zmin) - 2; zt = int(zmax) + 3
    Y = lambda z: (z - zb) * ev

    doc = ezdxf.new("R2018", setup=True); doc.units = ezdxf.units.M
    msp = doc.modelspace()
    for n, c, lt in (("C-TERRENO", 30, "CONTINUOUS"), ("C-RASANTE", 1, "CONTINUOUS"), ("C-SUBRASANTE", 6, "DASHED"),
                     ("C-CURVAS", 2, "CONTINUOUS"), ("C-CORTE", 1, "CONTINUOUS"), ("C-TERRAPLEN", 3, "CONTINUOUS"),
                     ("C-RETICULA", 8, "CONTINUOUS"), ("C-TEXTOS", 7, "CONTINUOUS"), ("C-TABLA", 4, "CONTINUOUS"),
                     ("C-MARCO", 7, "CONTINUOUS")):
        doc.layers.add(n, color=c, linetype=lt)
    doc.header["$LTSCALE"] = h * 2
    doc.styles.add("CIV", font="arial.ttf")
    def txt(s, p, hh=h, al=TA.MIDDLE_CENTER, color=256, lay="C-TEXTOS", rot=0):
        msp.add_text(s, height=hh, rotation=rot, dxfattribs={"layer": lay, "style": "CIV", "color": color}).set_placement(p, align=al)
    Lw = lambda a, b, lay="C-RETICULA", **k: msp.add_line(a, b, dxfattribs={"layer": lay, **k})

    for z in range(zb, zt + 1):
        Lw((x0, Y(z)), (x1, Y(z)), color=8 if z % 5 else 9)
        txt(f"{z:.0f}", (x0 - h, Y(z)), h * 0.85, TA.MIDDLE_RIGHT)
    xs = [x0 + i * step for i in range(int(L // step) + 1)]
    for x in xs:
        Lw((x, Y(zb)), (x, Y(zt)))

    tline = [(x, Y(z)) for x, z in T]
    rline = [(x, Y(z)) for x, z in zip(fine, zr)]
    msp.add_lwpolyline(tline, dxfattribs={"layer": "C-TERRENO", "lineweight": 40})
    msp.add_lwpolyline(rline, dxfattribs={"layer": "C-RASANTE", "lineweight": 60})
    if esp:
        msp.add_lwpolyline([(x, Y(z - esp)) for x, z in zip(fine, zr)], dxfattribs={"layer": "C-SUBRASANTE"})

    big = 1e4
    bot = Polygon(tline + [(x1, -big), (x0, -big)]).buffer(0)
    rdn = Polygon(rline + [(x1, -big), (x0, -big)]).buffer(0)
    corte, terra = bot.difference(rdn), rdn.difference(bot)
    for geom, lay, color, pat in ((corte, "C-CORTE", 1, "ANSI31"), (terra, "C-TERRAPLEN", 3, "ANSI37")):
        for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
            if g.is_empty or g.area < 1e-6: continue
            hatch = msp.add_hatch(dxfattribs={"layer": lay})
            hatch.set_pattern_fill(pat, color=color, scale=h * 0.6)
            hatch.paths.add_polyline_path(list(g.exterior.coords)[:-1], is_closed=True)

    # PIVs, tangentes y curvas verticales
    P = R.p
    for (xa, za), (xb, zb2) in zip(P, P[1:]):
        Lw((xa, Y(za)), (xb, Y(zb2)), "C-CURVAS", linetype="DASHED")
        xm = (xa + xb) / 2
        txt(f"P = {(zb2 - za) / (xb - xa) * 100:+.2f} %", (xm, Y(zt) - h * 2), h * 1.1, color=1)
    for x, z in P:
        msp.add_circle((x, Y(z)), h * 0.45, dxfattribs={"layer": "C-CURVAS"})
    for c in R.curvas:
        tipo = "CRESTA" if c["g2"] < c["g1"] else "COLUMPIO"
        K = c["L"] / abs((c["g2"] - c["g1"]) * 100)
        for xx, lab in ((c["pcv"], "PCV"), (c["ptv"], "PTV")):
            Lw((xx, Y(R.z(xx))), (xx, Y(zt) - h * 4), "C-CURVAS")
            txt(f"{lab} {cad(xx)}  Elev. {R.z(xx):.2f}", (xx - h * 0.6, Y(zt) - h * 4.3), h * 0.7, TA.TOP_RIGHT, rot=90, lay="C-CURVAS")
        Lw((c["x"], Y(c["z"])), (c["x"], Y(zt) - h * 4), "C-CURVAS", color=8)
        txt(f"PIV {cad(c['x'])}  Elev. {c['z']:.2f}", (c["x"] - h * 0.6, Y(zt) - h * 4.3), h * 0.7, TA.TOP_RIGHT, rot=90, lay="C-CURVAS")
        txt(f"CURVA EN {tipo}  L = {c['L']:.0f} m  K = {K:.1f}", (c["x"], Y(zt) - h * 3.2), h * 0.75, lay="C-CURVAS")

    # tabla inferior
    sec = d.get("seccion")
    rows = ["CADENAMIENTO", "ELEV. TERRENO", "ELEV. RASANTE", "ESP. CORTE (m)", "ESP. TERRAPLÉN (m)"]
    if sec: rows += ["ÁREA CORTE (m²)", "ÁREA TERRAPLÉN (m²)"]
    rh = h * 2.6; tb = Y(zb) - h * 2
    ys = [tb, tb - rh * 3.3] + [tb - rh * (3.3 + k) for k in range(1, len(rows))]
    rowc = [(a + b) / 2 for a, b in zip(ys, ys[1:])]
    for yy in ys: Lw((x0 - h * 22, yy), (x1, yy), "C-TABLA")
    for r, yy in zip(rows, rowc): txt(r, (x0 - h * 21, yy), h * 0.85, TA.MIDDLE_LEFT)
    Lw((x0 - h * 22, ys[0]), (x0 - h * 22, ys[-1]), "C-TABLA")
    vc = vt = 0; prev = None
    for x in xs:
        zt_ = lin(T, x); zr_ = R.z(x); dz = zt_ - zr_
        vals = [cad(x), f"{zt_:.2f}", f"{zr_:.2f}", f"{dz:.2f}" if dz > 0 else "", f"{-dz:.2f}" if dz < 0 else ""]
        if sec:
            ac = area_seccion(dz, sec["ancho_corona"], sec.get("talud_corte", 0.5)) if dz > 0 else 0
            at = area_seccion(-dz, sec["ancho_corona"], sec.get("talud_terraplen", 1.5)) if dz < 0 else 0
            vals += [f"{ac:.1f}" if ac else "", f"{at:.1f}" if at else ""]
            if prev:
                vc += (ac + prev[0]) / 2 * (x - prev[2]); vt += (at + prev[1]) / 2 * (x - prev[2])
            prev = (ac, at, x)
        for i, v in enumerate(vals):
            txt(v, (x, rowc[i]), h * 0.8, rot=90 if i == 0 else 0)

    # encabezado, leyenda, notas, marco y membrete
    top = Y(zt) + h * 2
    txt(d.get("titulo", "PERFIL LONGITUDINAL"), (x0 - h * 22, top + h * 3.5), h * 2, TA.BOTTOM_LEFT)
    txt(f"Esc. H 1:{d.get('escala_h', 1000)}  ·  Esc. V 1:{int(d.get('escala_h', 1000) / ev)}  (exageración {ev}x)",
        (x0 - h * 22, top + h * 1.2), h * 1.0, TA.BOTTOM_LEFT)
    leg = [("Terreno natural", "C-TERRENO", {}), ("Rasante de proyecto", "C-RASANTE", {}), ("Tangentes y PIV", "C-CURVAS", {"linetype": "DASHED"})]
    if esp: leg.append((f"Subrasante (pavimento {esp:.2f} m)", "C-SUBRASANTE", {}))
    lx = x1 - h * 48
    for k, (lab, lay, kw) in enumerate(leg):
        yy = top + h * (4.2 - 1.5 * k)
        Lw((lx, yy), (lx + h * 6, yy), lay, lineweight=50, **kw); txt(lab, (lx + h * 7, yy), h * 0.9, TA.MIDDLE_LEFT)
    ybot = ys[-1] - h * 3
    notas = d.get("notas", ["Cadenamientos y elevaciones en metros.", "Curvas verticales parabólicas simétricas.",
                            "Volúmenes aproximados por el método de áreas extremas con sección tipo."])
    txt("NOTAS", (x0 - h * 22, ybot), h * 1.1, TA.TOP_LEFT)
    for i, s in enumerate(notas):
        txt(f"{i + 1}. {s}", (x0 - h * 22, ybot - h * (2 + 1.4 * i)), h * 0.8, TA.TOP_LEFT)
    if sec:
        txt("RESUMEN DE VOLÚMENES", (x0 + h * 40, ybot), h * 1.1, TA.TOP_LEFT)
        for i, s in enumerate([f"Corte: {vc:,.0f} m³", f"Terraplén: {vt:,.0f} m³",
                               f"Sección: corona {sec['ancho_corona']:.2f} m · taludes {sec.get('talud_corte', 0.5)}:1 corte, {sec.get('talud_terraplen', 1.5)}:1 terraplén"]):
            txt(s, (x0 + h * 40, ybot - h * (2 + 1.4 * i)), h * 0.85, TA.TOP_LEFT)
    FX0, FX1 = x0 - h * 25, x1 + h * 4; FY1 = top + h * 7; FY0 = ybot - h * 14
    msp.add_lwpolyline([(FX0, FY0), (FX1, FY0), (FX1, FY1), (FX0, FY1)], close=True, dxfattribs={"layer": "C-MARCO", "lineweight": 70})
    membrete(msp, txt, FX1, FY0, h, d.get("membrete", {}), "PERFIL LONGITUDINAL", "C-MARCO")

    doc.set_modelspace_vport(height=(FY1 - FY0) * 1.05, center=((FX0 + FX1) / 2, (FY0 + FY1) / 2))
    doc.saveas(out)
    print(f"DXF: {out} | curvas verticales {len(R.curvas)}" + (f" | corte {vc:,.0f} m³ | terraplén {vt:,.0f} m³" if sec else ""))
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
