"""Revisa la distribución de muebles de muebles.json contra los planos (planta_baja.json, planta_alta.json).

Reglas:
  1. Cada mueble queda dentro de su habitación (cara interior de los muros).
  2. Los muebles que ocupan piso no se superponen entre sí.
  3. Puertas: el barrido de la hoja y una franja de 0,90 m de fondo, del ancho de la puerta, a cada lado quedan libres.
     Vanos de paso: franja de 0,90 m a cada lado (en vanos de más de 2,40 m, una franja central de 1,20 m).
     Ventanas con antepecho: 0,60 m libres delante de cualquier mueble más alto que el antepecho.
     Puertas-ventana (antepecho 0): igual que una puerta, 0,90 m a cada lado.
  4. Dentro de cada habitación, todas sus aberturas y el frente de cada cama, ropero, aparador y mueble de
     cocina (al medio de cada tramo corrido) se conectan por un camino de 0,90 m de ancho
     (un círculo de 0,90 m de diámetro puede ir de una a otra sin tocar muebles ni muros).
     Baños y lavamanos quedan fuera de esta regla: son locales de 2,15 x 1,35 m con artefactos fijos del plano.
  5. Entre muebles de grupos distintos (no un juego como cama + mesa de luz) quedan 0,90 m o más,
     salvo los accesorios (plantas, lámparas), que solo deben respetar las reglas 3 y 4.

Uso: python validar_muebles.py
"""
import json, math, os, sys
import numpy as np
from scipy import ndimage

AQUI = os.path.dirname(os.path.abspath(__file__))
T = 0.15
PASO = 0.025
FRENTE = {"cama", "ropero", "bajo", "bajo_pileta", "bajo_coccion", "heladera", "churrasquera", "aparador"}
ACCESORIOS = {"planta", "lampara_pie", "lampara_mesa", "colgante", "alfombra", "alacena", "campana"}
ALTO = {"sofa": 0.8, "mesa_centro": 0.42, "sillon": 0.8, "mesa_comedor": 0.75, "silla": 0.88, "aparador": 0.75,
        "heladera": 1.85, "bajo": 0.9, "bajo_pileta": 0.9, "bajo_coccion": 0.9, "churrasquera": 2.7, "cama": 1.0,
        "mesa_luz": 0.5, "ropero": 2.1, "planta": 1.5, "lampara_pie": 1.55, "inodoro": 0.75, "lavabo": 0.85,
        "ducha": 2.0, "silla_ext": 0.8, "mesita": 0.6}

def cargar(nombre):
    d = json.load(open(os.path.join(AQUI, nombre), encoding="utf-8"))
    cuartos = []
    for c in d["cuartos"]:
        e = c.get("exterior", False)
        n = c["nombre"]
        if n == "Balcón":
            n = "Balcón izq." if c["x"] == 0 else "Balcón der."
        h = 0 if e else T / 2
        cuartos.append({"n": n, "ext": e, "x0": c["x"] + h, "y0": c["y"] + h,
                        "x1": c["x"] + c["ancho"] - h, "y1": c["y"] + c["largo"] - h, "eje": c})
    ab = [dict(p, kind="vano" if p.get("tipo") == "vano" else "puerta") for p in d["puertas"]]
    ab += [dict(v, kind="ventana") for v in d.get("ventanas", [])]
    return cuartos, ab

def inter(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > 1e-6 and min(a[3], b[3]) - max(a[1], b[1]) > 1e-6

def gap(a, b):
    dx = max(b[0] - a[2], a[0] - b[2], 0); dy = max(b[1] - a[3], a[1] - b[3], 0)
    return math.hypot(dx, dy)

def lados(o, cuarto):
    """Lado (+1/-1) del muro en que está el cuarto respecto de la abertura, o None si la abertura no toca el cuarto."""
    e = cuarto["eje"]; X0, Y0, X1, Y1 = e["x"], e["y"], e["x"] + e["ancho"], e["y"] + e["largo"]
    if o["muro"] == "h":
        if not (X0 - 1e-6 <= o["x"] <= X1 + 1e-6): return None
        if abs(o["y"] - Y0) < 0.01: return +1
        if abs(o["y"] - Y1) < 0.01: return -1
    else:
        if not (Y0 - 1e-6 <= o["y"] <= Y1 + 1e-6): return None
        if abs(o["x"] - X0) < 0.01: return +1
        if abs(o["x"] - X1) < 0.01: return -1
    return None

def zona(o, s, prof):
    """Rectángulo libre del lado s de la abertura, de profundidad prof desde la cara del muro."""
    w = o["ancho"]
    if o["kind"] == "vano" and w > 2.4: w = 1.2
    a, b = (o["x"] - w / 2, o["x"] + w / 2) if o["muro"] == "h" else (o["y"] - w / 2, o["y"] + w / 2)
    c = (o["y"] if o["muro"] == "h" else o["x"]) + s * T / 2
    lo, hi = (c, c + prof) if s > 0 else (c - prof, c)
    return (a, lo, b, hi) if o["muro"] == "h" else (lo, a, hi, b)

def punto_acceso(o, s):
    c = (o["y"] if o["muro"] == "h" else o["x"]) + s * (T / 2 + 0.46)
    return (o["x"], c) if o["muro"] == "h" else (c, o["y"])

errores, avisos = [], []
muebles = json.load(open(os.path.join(AQUI, "muebles.json"), encoding="utf-8"))
for planta, archivo in (("pb", "planta_baja.json"), ("pa", "planta_alta.json")):
    cuartos, ab = cargar(archivo)
    porn = {c["n"]: c for c in cuartos}
    mp = [m for m in muebles if m["p"] == planta]
    for m in mp:
        m["rect"] = (m["x0"], m["y0"], m["x1"], m["y1"])
        m["piso"] = m.get("obs", True)
    # 1. dentro de su cuarto
    for m in mp:
        c = porn.get(m["r"])
        if c is None: errores.append(f"{planta}: cuarto desconocido {m['r']}"); continue
        x0, y0, x1, y1 = m["rect"]
        if x0 < c["x0"] - 1e-6 or y0 < c["y0"] - 1e-6 or x1 > c["x1"] + 1e-6 or y1 > c["y1"] + 1e-6:
            errores.append(f"{planta}/{m['r']}: {m['t']} sale del cuarto")
    # 2. superposición
    piso = [m for m in mp if m["piso"]]
    for i, a in enumerate(piso):
        for b in piso[i + 1:]:
            if inter(a["rect"], b["rect"]):
                errores.append(f"{planta}/{a['r']}: {a['t']} se superpone con {b['t']}")
    # 3. zonas libres de aberturas
    for c in cuartos:
        for o in ab:
            s = lados(o, c)
            if s is None: continue
            zonas = []
            if o["kind"] == "ventana" and o.get("antepecho", 0) > 0:
                zonas.append((zona(o, s, 0.60), o.get("antepecho")))
            else:
                prof = 0.90
                if o["kind"] == "puerta" and (s > 0) == (o.get("abre", "+") == "+"):
                    prof = max(0.90, o["ancho"])  # barrido de la hoja
                zonas.append((zona(o, s, prof), 0))
            for z, alto_max in zonas:
                for m in mp:
                    if m["r"] != c["n"] or not m["piso"]: continue
                    if alto_max and ALTO.get(m["t"], 2) <= alto_max: continue
                    if inter(z, m["rect"]):
                        errores.append(f"{planta}/{c['n']}: {m['t']} invade la zona libre de {o['kind']} en ({o['x']}, {o['y']})")
    # 4. camino de 0,90 m entre aberturas
    for c in cuartos:
        if c["n"].startswith("Baño") or c["n"].startswith("Lav") or c["ext"]: continue
        nx = int(round((c["x1"] - c["x0"]) / PASO)); ny = int(round((c["y1"] - c["y0"]) / PASO))
        libre = np.ones((ny + 2, nx + 2), bool); libre[0, :] = libre[-1, :] = libre[:, 0] = libre[:, -1] = False
        for m in mp:
            if m["r"] != c["n"] or not m["piso"]: continue
            i0 = int(math.floor((m["x0"] - c["x0"]) / PASO)) + 1; i1 = int(math.ceil((m["x1"] - c["x0"]) / PASO)) + 1
            j0 = int(math.floor((m["y0"] - c["y0"]) / PASO)) + 1; j1 = int(math.ceil((m["y1"] - c["y0"]) / PASO)) + 1
            libre[max(j0, 0):j1, max(i0, 0):i1] = False
        dist = ndimage.distance_transform_edt(libre) * PASO
        ok = dist >= 0.45 - PASO / 2
        lab, _ = ndimage.label(ok)
        comps = []
        for o in ab:
            s = lados(o, c)
            if s is None or o["kind"] == "ventana" and o.get("antepecho", 0) > 0: continue
            px, py = punto_acceso(o, s)
            i = int(round((px - c["x0"]) / PASO)) + 1; j = int(round((py - c["y0"]) / PASO)) + 1
            i = min(max(i, 0), nx + 1); j = min(max(j, 0), ny + 1)
            # buscar la celda transitable más cercana a menos de 0,10 m
            win = lab[max(j - 4, 0):j + 5, max(i - 4, 0):i + 5]
            vals = win[win > 0]
            comps.append((o, int(np.bincount(vals).argmax()) if vals.size else 0))
        # frente de los muebles principales: también debe alcanzarse con el paso de 0,90 m
        objetivos, vistos = [], set()
        for m in mp:
            if m["r"] != c["n"] or m["t"] not in FRENTE: continue
            if "run" in m:  # un mueble de cocina corrido se revisa una vez, al medio de su frente
                if m["run"] in vistos: continue
                vistos.add(m["run"]); rs = [q["rect"] for q in mp if q.get("run") == m["run"]]
                objetivos.append((m["t"] if len(rs) == 1 else "mueble de cocina", m["f"], (min(r[0] for r in rs), min(r[1] for r in rs), max(r[2] for r in rs), max(r[3] for r in rs))))
            else:
                objetivos.append((m["t"], m["f"], m["rect"]))
        for t, f, (x0, y0, x1, y1) in objetivos:
            d = 0.46
            px, py = {"N": ((x0 + x1) / 2, y1 + d), "S": ((x0 + x1) / 2, y0 - d), "E": (x1 + d, (y0 + y1) / 2), "W": (x0 - d, (y0 + y1) / 2)}[f]
            i = int(round((px - c["x0"]) / PASO)) + 1; j = int(round((py - c["y0"]) / PASO)) + 1
            win = lab[max(j - 4, 0):j + 5, max(i - 4, 0):i + 5] if 0 <= i <= nx + 1 and 0 <= j <= ny + 1 else np.zeros(1, int)
            vals = win[win > 0]
            comps.append(({"kind": t, "x": round(px, 2), "y": round(py, 2)}, int(np.bincount(vals).argmax()) if vals.size else 0))
        sin = [o for o, k in comps if k == 0]
        for o in sin:
            errores.append(f"{planta}/{c['n']}: no hay 0,90 m libres frente a {o['kind']} en ({o['x']}, {o['y']})")
        ks = {k for _, k in comps if k}
        if len(ks) > 1:
            errores.append(f"{planta}/{c['n']}: las aberturas no se conectan con un paso de 0,90 m")
        if comps:
            avisos.append(f"{planta}/{c['n']}: {len(comps)} aberturas y frentes de muebles conectados por un paso de 0,90 m" if len(ks) <= 1 and not sin else "")
    # 5. separación entre grupos
    for i, a in enumerate(piso):
        for b in piso[i + 1:]:
            if a["r"] != b["r"] or a["g"] == b["g"] or a["t"] in ACCESORIOS or b["t"] in ACCESORIOS: continue
            if a["t"] in ("inodoro", "lavabo", "ducha") or b["t"] in ("inodoro", "lavabo", "ducha"): continue
            g = gap(a["rect"], b["rect"])
            if g < 0.90 - 1e-6:
                errores.append(f"{planta}/{a['r']}: solo {g:.2f} m entre {a['t']} y {b['t']}")

for a in avisos:
    if a: print("ok  ", a)
if errores:
    print("\nERRORES:")
    for e in errores: print(" -", e)
    sys.exit(1)
print(f"\nTodo bien: {len(muebles)} piezas revisadas.")
