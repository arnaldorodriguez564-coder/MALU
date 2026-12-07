"""Proyecto eléctrico residencial profesional (220/127 V, 1F-3H): cuadro de cargas con balanceo de fases,
protecciones, calibres por ampacidad y por caída de tensión, conductor de puesta a tierra, tubería,
diagrama unifilar con sistema de tierras, simbología, notas y membrete.

Uso:  python generar.py datos.json salida.dxf [--png vista.png]
JSON: {"titulo", "fp": 0.9, "factor_demanda": 0.8, "longitud_alimentador": 12,
       "circuitos": [{"id": "C1", "descripcion": "Alumbrado PB", "watts": 960, "volts": 127, "longitud_m": 18}, ...],
       "membrete": {...}, "notas": [...]}
Criterios orientativos tipo NOM-001-SEDE-2012; el proyecto final lo valida un responsable (perito o UVIE).
"""
import json, sys
import ezdxf
from ezdxf.enums import TextEntityAlignment as TA

BREAKERS = [15, 20, 30, 40, 50, 60, 70, 80, 100, 125]
CAL_ORDEN = ["14", "12", "10", "8", "6", "4", "2", "1/0"]
CAL_POR_INT = {15: "14", 20: "12", 30: "10", 40: "8", 50: "6", 60: "6", 70: "4", 80: "4", 100: "2", 125: "1/0"}
SECCION = {"14": 2.08, "12": 3.31, "10": 5.26, "8": 8.37, "6": 13.3, "4": 21.15, "2": 33.6, "1/0": 53.5}      # mm² cobre
AREA_THW = {"14": 8.97, "12": 11.7, "10": 15.7, "8": 28.2, "6": 46.8, "4": 62.8, "2": 86.0, "1/0": 143.0}  # mm² con aislamiento
TUBO = [(13, 78), (19, 137), (25, 222), (32, 387), (38, 526), (51, 867)]                                    # Ø mm, 40 % de llenado
TIERRA = [(15, "14"), (20, "12"), (60, "10"), (100, "8"), (200, "6")]                                       # tipo Tabla 250-122

def breaker(i):
    return next(b for b in BREAKERS if b >= i * 1.25)

def caida(L, I, V, cal):
    return 4 * L * I / (V * SECCION[cal])

def tierra(itm):
    return next(c for a, c in TIERRA if itm <= a)

def tubo(cals):
    area = sum(AREA_THW[c] for c in cals)
    return next(d for d, a in TUBO if a >= area)

def calcular(c, fp, emax=3.0):
    c["I"] = c["watts"] / (c["volts"] * fp)
    c["int"] = breaker(c["I"]); c["polos"] = 2 if c["volts"] > 127 else 1
    cal = CAL_POR_INT[c["int"]]; L = c.get("longitud_m", 15)
    while caida(L, c["I"], c["volts"], cal) > emax and cal != CAL_ORDEN[-1]:
        cal = CAL_ORDEN[CAL_ORDEN.index(cal) + 1]
    c["cal"], c["L"] = cal, L
    c["e"] = caida(L, c["I"], c["volts"], cal)
    c["ct"] = tierra(c["int"])
    c["cond"] = [cal] * (2 if c["polos"] == 1 else 2) + [c["ct"]]       # fase+neutro (o 2 fases) + tierra
    c["tubo"] = tubo(c["cond"])

def membrete(msp, txt, X1, Y0, h, M, plano, lay):
    W, H = 46 * h, 10 * h; x0 = X1 - W
    L = lambda a, b, **k: msp.add_line(a, b, dxfattribs={"layer": lay, **k})
    for y in (Y0, Y0 + H): L((x0, y), (X1, y), lineweight=50)
    L((x0, Y0), (x0, Y0 + H), lineweight=50)
    c1, c2 = x0 + 0.58 * W, x0 + 0.8 * W
    L((c1, Y0), (c1, Y0 + H)); L((c2, Y0), (c2, Y0 + H))
    rows = [("PROYECTO", M.get("proyecto", "-")), ("PLANO", M.get("plano", plano)),
            ("UBICACIÓN", M.get("ubicacion", "-")), ("PROPIETARIO", M.get("propietario", "-"))]
    for i, (k, v) in enumerate(rows):
        y = Y0 + H - (i + 1) * H / 4
        if i: L((x0, y + H / 4), (c1, y + H / 4), color=8)
        txt(k, (x0 + h * 0.6, y + H / 4 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, color=8)
        txt(v, (x0 + h * 0.6, y + h * 0.9), h * (1.0 if i < 2 else 0.85), TA.MIDDLE_LEFT)
    for i, (k, v) in enumerate([("PROYECTÓ", M.get("proyecto_por", "-")), ("REVISÓ / UVIE", M.get("reviso", "-")), ("FECHA", M.get("fecha", "-"))]):
        y = Y0 + H - (i + 1) * H / 3
        if i: L((c1, y + H / 3), (c2, y + H / 3), color=8)
        txt(k, (c1 + h * 0.5, y + H / 3 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, color=8)
        txt(v, (c1 + h * 0.5, y + h * 1.1), h * 0.65, TA.MIDDLE_LEFT)
    L((c2, Y0 + H / 2), (X1, Y0 + H / 2), color=8)
    txt("ESCALA", (c2 + h * 0.5, Y0 + H - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, color=8)
    txt(M.get("escala", "S/E"), (c2 + h * 0.5, Y0 + H * 0.68), h * 1.1, TA.MIDDLE_LEFT)
    txt("CLAVE", (c2 + h * 0.5, Y0 + H / 2 - h * 0.9), h * 0.55, TA.MIDDLE_LEFT, color=8)
    txt(M.get("clave", "IE-01"), (c2 + h * 0.5, Y0 + H * 0.2), h * 1.8, TA.MIDDLE_LEFT, color=4)

def main(src, out, png=None):
    d = json.load(open(src, encoding="utf-8")); fp = d.get("fp", 0.9)
    C = d["circuitos"]
    for c in C:
        calcular(c, fp)
    mono = [c for c in C if c["polos"] == 1]
    bif = sum(c["watts"] for c in C if c["polos"] == 2) / 2
    best = min(range(2 ** len(mono)), key=lambda m: abs(sum(c["watts"] * (1 if m >> i & 1 else -1) for i, c in enumerate(mono))))
    for i, c in enumerate(mono):
        c["fase"] = "A" if best >> i & 1 else "B"
    for c in C:
        if c["polos"] == 2: c["fase"] = "A-B"
    load = {"A": bif + sum(c["watts"] for c in mono if c["fase"] == "A"), "B": bif + sum(c["watts"] for c in mono if c["fase"] == "B")}
    total = sum(c["watts"] for c in C)
    desb = (max(load.values()) - min(load.values())) / max(load.values()) * 100
    fd = d.get("factor_demanda", 1.0)
    Imax = max(load.values()) * fd / (127 * fp)
    main_int = breaker(Imax)
    La = d.get("longitud_alimentador", 10); cal_a = CAL_POR_INT[main_int]
    while caida(La, Imax, 127, cal_a) > 2.0 and cal_a != CAL_ORDEN[-1]:
        cal_a = CAL_ORDEN[CAL_ORDEN.index(cal_a) + 1]
    e_a = caida(La, Imax, 127, cal_a); ct_a = tierra(main_int); tubo_a = tubo([cal_a] * 3 + [ct_a])

    doc = ezdxf.new("R2018", setup=True); msp = doc.modelspace()
    for n, col, lt in (("E-BUS", 1, "CONTINUOUS"), ("E-CIRCUITOS", 4, "CONTINUOUS"), ("E-SIMBOLOS", 2, "CONTINUOUS"),
                       ("E-TIERRA", 3, "CONTINUOUS"), ("E-TEXTOS", 7, "CONTINUOUS"), ("E-TABLA", 3, "CONTINUOUS"),
                       ("E-MARCO", 7, "CONTINUOUS")):
        doc.layers.add(n, color=col, linetype=lt)
    doc.styles.add("ELEC", font="arial.ttf")
    h = 2.5
    def txt(s, p, hh=h, al=TA.MIDDLE_LEFT, lay="E-TEXTOS", color=256):
        msp.add_text(s, height=hh, dxfattribs={"layer": lay, "style": "ELEC", "color": color}).set_placement(p, align=al)
    L = lambda a, b, lay="E-CIRCUITOS", lw=25, **k: msp.add_line(a, b, dxfattribs={"layer": lay, "lineweight": lw, **k})

    def interruptor(x, y, label):
        L((x, y), (x + 4, y)); msp.add_circle((x + 4.6, y), 0.6, dxfattribs={"layer": "E-SIMBOLOS"})
        msp.add_arc((x + 7, y), 2.4, 20, 160, dxfattribs={"layer": "E-SIMBOLOS"})
        msp.add_circle((x + 9.4, y), 0.6, dxfattribs={"layer": "E-SIMBOLOS"}); L((x + 10, y), (x + 14, y))
        txt(label, (x + 7, y + 3.4), h * 0.75, TA.BOTTOM_CENTER)
    def tierra_sym(x, y, lay="E-TIERRA"):
        for k, w in enumerate((3, 2, 1)):
            L((x - w, y - k * 0.9), (x + w, y - k * 0.9), lay, 35)

    # ---- acometida, medidor, principal, tierras
    bx, top = 40, 0
    txt("ACOMETIDA CFE 220/127 V · 1F-3H · 60 Hz", (bx, top + 22), h, TA.MIDDLE_CENTER)
    L((bx, top + 19), (bx, top + 14), "E-BUS", 50)
    msp.add_circle((bx, top + 10), 4, dxfattribs={"layer": "E-SIMBOLOS"}); txt("M", (bx, top + 10), h * 1.3, TA.MIDDLE_CENTER)
    txt("MEDIDOR CFE", (bx + 6, top + 10), h * 0.8)
    L((bx, top + 6), (bx, top + 2), "E-BUS", 50)
    msp.add_arc((bx, top - 1), 3, 110, 250, dxfattribs={"layer": "E-SIMBOLOS"})
    L((bx, top - 4), (bx, top - 8), "E-BUS", 50)
    txt(f"INT. PRINCIPAL 2P-{main_int} A", (bx + 5, top - 0.5), h * 0.9)
    txt(f"ALIMENTADOR 2-{cal_a} + 1-{cal_a}N + 1-{ct_a}d AWG · T.{tubo_a} mm · e = {e_a:.2f} %", (bx + 5, top - 4.2), h * 0.7)
    # varilla de tierra
    L((bx - 4, top + 10), (bx - 24, top + 10), "E-TIERRA"); L((bx - 24, top + 10), (bx - 24, top + 4), "E-TIERRA")
    tierra_sym(bx - 24, top + 4)
    txt("VARILLA COPPERWELD 5/8\" x 3.05 m", (bx - 24, top + 0.5), h * 0.6, TA.TOP_CENTER)
    txt("R ≤ 25 Ω", (bx - 24, top - 1.8), h * 0.6, TA.TOP_CENTER)
    # tablero
    n = len(C); yb0 = top - 12; yb1 = yb0 - n * 9
    msp.add_lwpolyline([(bx - 6, yb0 + 3), (bx + 106, yb0 + 3), (bx + 106, yb1 - 3), (bx - 6, yb1 - 3)], close=True,
                       dxfattribs={"layer": "E-MARCO", "linetype": "DASHED"})
    txt(f"CENTRO DE CARGA · {n} CIRCUITOS · BARRA DE TIERRA AISLADA", (bx - 5, yb1 - 6.5), h * 0.8)
    L((bx, top - 8), (bx, yb0 + 3), "E-BUS", 50)
    L((bx - 2, yb0), (bx - 2, yb1), "E-BUS", 70); L((bx + 2, yb0), (bx + 2, yb1), "E-BUS", 70)
    L((bx - 4.5, yb0), (bx - 4.5, yb1), "E-TIERRA", 50)
    txt("A", (bx - 2, yb0 + 1.6), h * 0.75, TA.BOTTOM_CENTER); txt("B", (bx + 2, yb0 + 1.6), h * 0.75, TA.BOTTOM_CENTER)
    txt("T", (bx - 4.5, yb0 + 1.6), h * 0.75, TA.BOTTOM_CENTER, "E-TIERRA")
    for k, c in enumerate(C):
        y = yb0 - 4 - k * 9
        xs = bx - 2 if c["fase"] in ("A", "A-B") else bx + 2
        msp.add_circle((xs, y), 0.6, dxfattribs={"layer": "E-BUS"})
        if c["fase"] == "A-B":
            msp.add_circle((bx + 2, y), 0.6, dxfattribs={"layer": "E-BUS"})
        L((xs, y), (bx + 4, y))
        interruptor(bx + 4, y, f"{c['polos']}P-{c['int']}A")
        txt(f"{c['id']}  {c['descripcion']}", (bx + 20, y + 1.5), h * 0.85)
        fases = f"2-{c['cal']}" if c["polos"] == 2 else f"1-{c['cal']} + 1-{c['cal']}N"
        txt(f"{c['watts']:.0f} W · {c['volts']} V · {fases} + 1-{c['ct']}d AWG · T.{c['tubo']} · {c['L']:.0f} m · e={c['e']:.2f}%",
            (bx + 20, y - 2), h * 0.62)

    # ---- cuadro de cargas
    cols = [("CIRC.", 8), ("DESCRIPCIÓN", 30), ("W", 9), ("FASE A", 10), ("FASE B", 10), ("V", 6), ("I (A)", 8),
            ("PROT.", 10), ("L (m)", 7), ("CAL.", 7), ("TIERRA", 8), ("e %", 7), ("TUBO", 8)]
    X0 = bx + 118; Y0 = top + 16; rh = 5.0
    Wt = sum(w for _, w in cols)
    rows = []
    for c in C:
        a = c["watts"] / 2 if c["fase"] == "A-B" else (c["watts"] if c["fase"] == "A" else 0)
        b = c["watts"] / 2 if c["fase"] == "A-B" else (c["watts"] if c["fase"] == "B" else 0)
        rows.append([c["id"], c["descripcion"], f"{c['watts']:,.0f}", f"{a:,.0f}" if a else "", f"{b:,.0f}" if b else "",
                     str(c["volts"]), f"{c['I']:.1f}", f"{c['polos']}P-{c['int']}", f"{c['L']:.0f}", c["cal"], c["ct"],
                     f"{c['e']:.2f}", f"{c['tubo']}"])
    rows.append(["", "TOTAL INSTALADO", f"{total:,.0f}", f"{load['A']:,.0f}", f"{load['B']:,.0f}", "", f"{Imax:.1f}",
                 f"2P-{main_int}", f"{La:.0f}", cal_a, ct_a, f"{e_a:.2f}", f"{tubo_a}"])
    txt(d.get("titulo", "CUADRO DE CARGAS"), (X0, Y0 + 12), h * 1.25, TA.BOTTOM_LEFT)
    txt("CUADRO DE CARGAS", (X0, Y0 + 3), h * 1.1, TA.BOTTOM_LEFT)
    nr = len(rows) + 1
    for k in range(nr + 1):
        L((X0, Y0 - k * rh), (X0 + Wt, Y0 - k * rh), "E-TABLA")
    x = X0
    for name, w in cols:
        L((x, Y0), (x, Y0 - nr * rh), "E-TABLA"); txt(name, (x + w / 2, Y0 - rh / 2), h * 0.62, TA.MIDDLE_CENTER, color=3); x += w
    L((x, Y0), (x, Y0 - nr * rh), "E-TABLA")
    for r, row in enumerate(rows):
        x = X0
        for (name, w), v in zip(cols, row):
            al = TA.MIDDLE_LEFT if name == "DESCRIPCIÓN" else TA.MIDDLE_CENTER
            txt(v, (x + (1 if al == TA.MIDDLE_LEFT else w / 2), Y0 - rh * (r + 1.5)), h * 0.62, al); x += w
    yn = Y0 - rh * (nr + 1.2)
    res = [f"Carga instalada {total:,.0f} W · demanda {max(load.values()) * fd:,.0f} W por fase (factor de demanda {fd})",
           f"Desbalanceo entre fases = {desb:.1f} %  ({'cumple, menor a 5 %' if desb <= 5 else 'REVISAR: mayor a 5 %'})",
           f"Caída de tensión máx. en derivados = {max(c['e'] for c in C):.2f} % (límite 3 %) · alimentador {e_a:.2f} % (límite 2 %)"]
    txt("RESUMEN", (X0, yn), h * 1.0, TA.BOTTOM_LEFT)
    for i, s in enumerate(res):
        txt(s, (X0, yn - 4 - i * 4), h * 0.72)
    # simbología
    ys = yn - 22
    txt("SIMBOLOGÍA", (X0, ys), h * 1.0, TA.BOTTOM_LEFT)
    msp.add_circle((X0 + 3, ys - 5), 2, dxfattribs={"layer": "E-SIMBOLOS"}); txt("M", (X0 + 3, ys - 5), h * 0.7, TA.MIDDLE_CENTER)
    txt("Medidor CFE", (X0 + 8, ys - 5), h * 0.7)
    msp.add_arc((X0 + 45, ys - 6), 2.4, 20, 160, dxfattribs={"layer": "E-SIMBOLOS"}); txt("Interruptor termomagnético", (X0 + 50, ys - 5), h * 0.7)
    tierra_sym(X0 + 3, ys - 11); txt("Conexión a tierra", (X0 + 8, ys - 12), h * 0.7)
    L((X0 + 42, ys - 12), (X0 + 48, ys - 12), "E-BUS", 70); txt("Barra de fase (A, B)", (X0 + 50, ys - 12), h * 0.7)
    # notas
    yn2 = ys - 22
    notas = d.get("notas", ["Criterios de cálculo tipo NOM-001-SEDE-2012.", "Conductores de cobre THW-LS 75 °C; d = desnudo (tierra).",
                            "Caída de tensión: e % = 4·L·I / (V·S). Calibre aumentado si e > 3 %.",
                            "Tubería conduit PVC pesado, llenado máximo 40 %.",
                            "Proyecto orientativo: debe revisarlo y firmarlo un perito o UVIE."])
    txt("NOTAS", (X0, yn2), h * 1.0, TA.BOTTOM_LEFT)
    for i, s in enumerate(notas):
        txt(f"{i + 1}. {s}", (X0, yn2 - 4 - i * 3.8), h * 0.65)

    # ---- marco y membrete
    FX0, FX1 = bx - 40, X0 + Wt + 14
    FY1 = Y0 + 22; FY0 = min(yb1 - 14, yn2 - 4 - len(notas) * 3.8 - 32)
    msp.add_lwpolyline([(FX0, FY0), (FX1, FY0), (FX1, FY1), (FX0, FY1)], close=True, dxfattribs={"layer": "E-MARCO", "lineweight": 70})
    membrete(msp, txt, FX1, FY0, h, d.get("membrete", {}), "DIAGRAMA UNIFILAR Y CUADRO DE CARGAS", "E-MARCO")
    doc.set_modelspace_vport(height=(FY1 - FY0) * 1.05, center=((FX0 + FX1) / 2, (FY0 + FY1) / 2))
    doc.saveas(out)
    print(f"DXF: {out} | total {total} W | A {load['A']:.0f} W | B {load['B']:.0f} W | desbalance {desb:.1f}% | "
          f"principal 2P-{main_int}A | e máx {max(c['e'] for c in C):.2f}%")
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
