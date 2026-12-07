---
name: perfil-de-terreno
description: Dibuja en DXF (AutoCAD) un perfil longitudinal de terreno con rasante de proyecto, pendientes, zonas de corte y terraplén y la tabla de cadenamientos y elevaciones. Úsala para caminos, calles, drenajes, canales o tareas de vías terrestres.
---

# Perfil de terreno con rasante (ingeniería civil)

## Requisitos
`pip install ezdxf matplotlib shapely`

## Pasos
1. Pide los datos del terreno: cadenamiento (m) y elevación de cada estación (de nivelación, estación total o un
   Excel). Pide la rasante como puntos de inflexión vertical (PIV): cadenamiento y elevación. Si el usuario no
   tiene rasante, propón una con pendientes razonables (caminos: 0.5 % a 8 %) y dile cuál propusiste.
2. Escribe un JSON como `ejemplos/camino_rural.json` (exageración vertical, escala horizontal, intervalo de la tabla).
3. Ejecuta: `python scripts/generar.py datos.json perfil.dxf --png vista.png`
4. Revisa la vista previa. Reporta el área de corte y de terraplén que imprime el script (en el perfil, m²).
5. Entrega el DXF (File > Open en AutoCAD, luego `ZOOM` `E`).

## Qué dibuja
Retícula de elevaciones, terreno natural (naranja), rasante (rojo) con pendiente de cada tramo, achurado de
corte (rojo) y terraplén (verde), y tabla: cadenamiento 0+000.00, elevación de terreno, de rasante, espesor de corte y de terraplén.

## Nivel profesional
- Curvas verticales parabólicas: en `rasante` cada PIV interior puede llevar un tercer valor, la longitud de curva
  L en metros: `[cadenamiento, elevación, L]`. Se rotulan PCV, PIV, PTV y K = L / |p2 − p1|.
- Subrasante: `espesor_pavimento` (m) dibuja la línea de subrasante bajo la rasante.
- Volúmenes de terracerías por áreas medias usando la sección tipo:
  `seccion: {ancho_corona, talud_corte, talud_terraplen}` (taludes como horizontal:vertical, p. ej. 1.5 = 1.5:1).
  La tabla agrega ÁREA CORTE y ÁREA TERRAPLÉN, y el resumen da los m³ totales.
- `membrete` (clave PL-01), marco y notas como en las demás skills.
