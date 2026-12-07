---
name: brida-mecanica
description: Genera en DXF (AutoCAD) el plano de fabricación de una brida (vista frontal con barrenos y corte A-A achurado) con cotas y cuadro de datos, a partir de sus dimensiones. Úsala para dibujo mecánico, tuberías, prácticas de dibujo industrial o planos de taller.
---

# Brida paramétrica (ingeniería mecánica)

## Requisitos
`pip install ezdxf matplotlib`

## Pasos
1. Pide el tamaño y la clase (por ejemplo 4" clase 150 RF) o las medidas en mm. Si da tamaño y clase, usa las
   dimensiones de ASME B16.5 y dile al usuario que las verifique contra la norma o el catálogo del fabricante.
2. Escribe un JSON como `ejemplos/brida_4in_150.json`:
   D_ext, D_barrenos (círculo de barrenos), n_barrenos, d_barreno, espesor, D_cara y h_cara (cara realzada),
   D_cuello, L_total y D_interior; más título, material y norma.
3. Ejecuta: `python scripts/generar.py datos.json brida.dxf --png vista.png`
4. Revisa la vista previa y entrega el DXF.

## Qué dibuja
Vista frontal (diámetros, barrenos equiespaciados, ejes, cota de diámetro y nota de barrenos), corte A-A con
achurado ANSI31 y barrenos cortados, cotas de espesor, longitud y diámetros, y cuadro de datos con material y norma.
Para otras piezas de revolución (poleas, bujes, tapas) se puede adaptar el perfil de la función `half()`.

## Nivel profesional
- Barrenos a horcajadas de los ejes (desfasados 180°/n), como pide ASME B16.5.
- Símbolo de acabado en la cara (`acabado_cara`, p. ej. "125-250 µin AARH") y peso calculado con
  `densidad_g_cm3` (7.85 para acero al carbón). Es el peso de la geometría dibujada; compáralo con el catálogo.
- Tabla de tolerancias generales ISO 2768-m, sistema de proyección (`proyeccion`, tercer ángulo por defecto) y notas.
- `membrete`: dibujo, reviso, fecha, escala, clave (M-01).
