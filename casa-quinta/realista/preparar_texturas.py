"""Crea las texturas del modelo a partir de las de Poly Haven (assets/texturas), ajustando tono y contraste.
Salida: tex/<nombre>_diff.jpg, _nor.jpg, _rough.jpg y tex/tamanos.json (lado real de cada textura, en metros)."""
import json, os, shutil
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(AQUI, "assets", "texturas"); OUT = os.path.join(AQUI, "tex")
os.makedirs(OUT, exist_ok=True)
# nombre: (fuente, tamaño real en m, color medio objetivo RGB o None, contraste, gris, px)
RECETAS = {
    "piso_roble":   ("laminate_floor_02", 1.2, (196, 160, 118), 0.85, False, 2048),
    "pared":        ("white_plaster_02", 1.0, (236, 232, 224), 0.18, True, 1024),
    "cielo":        ("white_plaster_02", 1.4, (240, 238, 233), 0.10, True, 512),
    "roble":        ("white_oak_veneer", 0.6, (202, 164, 120), 0.75, False, 1024),
    "lino":         ("rough_linen", 0.25, (226, 216, 198), 0.55, True, 1024),
    "tela_sofa":    ("wool_boucle", 0.3, (178, 171, 160), 0.45, True, 1024),
    "tela_mostaza": ("waffle_pique_cotton", 0.25, (196, 146, 64), 0.6, True, 512),
    "tela_salvia":  ("waffle_pique_cotton", 0.25, (138, 158, 128), 0.6, True, 512),
    "algodon":      ("waffle_pique_cotton", 0.3, (238, 235, 228), 0.35, True, 512),
    "yute":         ("hessian_230", 0.22, (186, 156, 112), 0.85, False, 1024),
    "lana_salvia":  ("knitted_fleece", 0.25, (150, 166, 140), 0.7, True, 512),
    "lana_crema":   ("rough_linen", 0.2, (222, 212, 192), 0.6, True, 512),
    "piso_bano":    ("marble_01", 1.2, (222, 217, 208), 0.6, False, 1024),
    "azulejo":      ("long_white_tiles", 1.0, (236, 234, 228), 0.9, False, 1024),
    "piso_balcon":  ("patio_tiles", 1.6, None, 1.0, False, 1024),
    "ladrillo":     ("red_brick", 1.2, None, 1.0, False, 1024),
    "cesped":       ("sparse_grass", 2.5, (118, 128, 76), 1.0, False, 1024),
    "concreto":     ("smooth_concrete_floor", 2.0, (176, 172, 165), 0.7, True, 512),
    # ---- exterior (versión 2: lote, muralla y piscina)
    "revoque":      ("white_plaster_rough_01", 1.6, (204, 199, 191), 0.55, True, 1024),
    "fachada":      ("white_plaster_rough_01", 1.6, (150, 136, 122), 0.45, True, 1024),
    "grafito":      ("white_plaster_rough_01", 1.6, (58, 60, 63), 0.35, True, 512),
    "piedra":       ("stacked_stone_wall", 1.1, (168, 150, 128), 1.1, False, 1024),
    "deck":         ("wood_floor_deck", 1.6, (150, 116, 98), 0.8, False, 1024),
    "canto":        ("clean_pebbles", 0.7, (226, 220, 210), 1.6, False, 1024),
    "laja":         ("concrete_floor_painted", 1.0, (150, 150, 146), 0.5, True, 512),
    "vereda":       ("rectangular_paving", 2.0, (172, 168, 162), 0.8, True, 1024),
    "borde":        ("rectangular_paving", 1.2, (168, 116, 84), 0.8, False, 512),
    "mosaico":      ("marble_mosaic_tiles", 0.8, (150, 205, 210), 0.55, False, 1024),
    "empedrado":    ("cobblestone_floor_05", 2.4, None, 1.0, False, 1024),
    "cesped2":      ("leafy_grass", 2.0, (104, 132, 56), 1.0, False, 1024),
}
def ajustar(src, color, contraste, gris, px):
    im = Image.open(src).convert("RGB").resize((px, px), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    if gris: a = np.repeat(a.mean(axis=2, keepdims=True), 3, axis=2)
    if color is not None:
        m = a.reshape(-1, 3).mean(axis=0)
        a = (a - m) * contraste + np.array(color, np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
tamanos = {}
for nombre, (fuente, tam, color, c, gris, px) in RECETAS.items():
    d = os.path.join(SRC, fuente)
    ajustar(os.path.join(d, "diff.jpg"), color, c, gris, px).save(os.path.join(OUT, f"{nombre}_diff.jpg"), quality=88)
    for k in ("nor", "rough"):
        f = os.path.join(d, f"{k}.jpg")
        if os.path.exists(f): Image.open(f).convert("RGB").resize((min(px, 1024),) * 2, Image.LANCZOS).save(os.path.join(OUT, f"{nombre}_{k}.jpg"), quality=88)
    tamanos[nombre] = tam
json.dump(tamanos, open(os.path.join(OUT, "tamanos.json"), "w"), indent=1)
print("listo", len(tamanos))
