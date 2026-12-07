---
name: cuadro-de-construccion
description: Genera en DXF (AutoCAD) el polígono de un terreno y su cuadro de construcción (rumbos, distancias, coordenadas, superficie y perímetro) a partir de coordenadas de vértices. Úsala para levantamientos topográficos, escrituras, deslindes o tareas de topografía.
---

# Cuadro de construcción (topografía)

Convierte una lista de vértices (x = Este, y = Norte, en metros) en un plano listo para AutoCAD con:
polígono, número de vértice, distancia de cada lado, superficie al centro, norte y el cuadro de
construcción (EST, PV, RUMBO, DISTANCIA, V, coordenadas Y/X) con superficie en m² y ha y perímetro.

## Requisitos
`pip install ezdxf matplotlib`

## Pasos
1. Pide al usuario las coordenadas (de una libreta, un Excel/CSV, un PDF de escritura o una foto). Si solo
   tiene rumbos y distancias, conviértelos a coordenadas partiendo de un punto (p. ej. 1000, 1000).
2. Escribe un JSON como `ejemplos/terreno_lote.json` (título, propietario opcional, vértices en orden de recorrido).
3. Ejecuta: `python scripts/generar.py datos.json terreno.dxf --png vista.png`
4. Revisa la vista previa PNG. Entrega el DXF: se abre en AutoCAD con File > Open y luego `ZOOM` `E`.
5. Reporta la superficie y el perímetro que imprime el script.

## Capas
T-POLIGONAL (rojo), T-VERTICES (verde), T-DISTANCIAS (amarillo), T-CUADRO (cian), T-TEXTOS.

## Nivel profesional
El plano sale como lámina de entrega: marco, membrete (clave T-01), retícula de coordenadas UTM con etiquetas E/N,
ángulos interiores en cada vértice, polígono achurado, colindancias por lado, escala gráfica, norte y notas.
El cuadro incluye la comprobación de la suma de ángulos interiores, (n − 2) · 180°.

Campos opcionales del JSON:
- `sistema`: texto del sistema de coordenadas (p. ej. "UTM ZONA 14N, datum ITRF2008").
- `colindancias`: una por lado, en el mismo orden que los vértices (lado 1-2, 2-3, ...).
- `membrete`: proyecto, plano, ubicacion, propietario, proyecto_por, reviso, fecha, escala, clave.
- `notas`: lista de textos (si no se da, usa notas estándar).
