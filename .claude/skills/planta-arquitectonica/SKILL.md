---
name: planta-arquitectonica
description: Genera en DXF (AutoCAD) una planta arquitectónica con muros achurados, puertas con abatimiento, ventanas, muebles, áreas por local y cotas a ejes, a partir de una descripción de los cuartos. Úsala para casas, departamentos, locales, anteproyectos o tareas de arquitectura.
---

# Planta arquitectónica (arquitectura)

## Requisitos
`pip install ezdxf matplotlib shapely`

## Pasos
1. Entiende el programa: cuartos y medidas aproximadas, terreno, qué cuarto conecta con cuál. Si el usuario da algo
   vago ("casa de 2 recámaras en 7 x 9"), propón una distribución y dila en una frase antes de dibujar.
2. Escribe un JSON como `ejemplos/casa_2_recamaras.json`. Todas las medidas en metros, a ejes de muro, con el
   origen en la esquina inferior izquierda:
   - `cuartos`: nombre, x, y, ancho, largo (rectángulos que se tocan; los muros se generan solos). Opcional
     `etiqueta_dx` y `etiqueta_dy` para mover el texto si choca con un mueble.
   - `puertas`: x, y (centro del vano sobre el eje del muro), `muro` "h" o "v", ancho, `abre` "+" (hacia +y o +x)
     o "-", `bisagra` "inicio" (lado de menor coordenada) o "fin". `"tipo": "vano"` deja el hueco sin puerta.
   - `ventanas`: x, y (centro), `muro`, ancho.
   - `muebles`: tipo (cama, sofa, comedor, wc, lavabo, regadera, cocineta, refri), x, y de la esquina inferior
     izquierda del bloque y `rot` en grados (gira alrededor de ese punto). Déjalos a 0.08 m de la cara del muro
     y fuera del abatimiento de las puertas.
   - En locales chicos, `etiqueta_escala` (por ejemplo 0.75) achica nombre, área y N.P.T. para que no los pisen
     puertas ni muebles.
3. Ejecuta: `python scripts/generar.py datos.json planta.dxf --png vista.png`
   Para imprimir agrega `--pdf plano.pdf --hoja A2` (A4 a A0, horizontal): el marco se ajusta al papel a la escala
   del membrete (márgenes de 20 mm a la izquierda y 10 mm en los demás lados) y el PDF sale vectorial, a escala exacta,
   en blanco y negro con grosores de pluma por capa. Sin `--hoja` usa la hoja más chica en que entra; si no entra en
   la pedida, el script lo avisa con la medida necesaria.
   Varias plantas en una sola hoja (lámina): un JSON con `plantas` (lista de `{"archivo", "titulo", "abreviatura"}`,
   rutas relativas a ese JSON), `hoja`, `separacion` (m), `membrete` y `notas`. Las plantas van lado a lado, alineadas
   en y = 0, con su título y escala debajo, un cuadro de áreas por planta con totales y claves de cancelería únicas en
   toda la hoja: `python scripts/generar.py lamina.json lamina.dxf --pdf lamina.pdf`.
4. Mira la vista previa: revisa que las puertas abran hacia dentro del cuarto correcto, que los muebles no
   choquen y que ningún texto quede sobre un abatimiento, un mueble, un muro o una línea de eje. Corrige el JSON y vuelve a ejecutar si hace falta.
5. Entrega el DXF (File > Open, luego `ZOOM` `E`) y reporta el área útil.

## Nivel profesional (opcional)
- `terreno`: x, y, ancho, largo del lote (línea de colindancia, cotas del terreno, banqueta). `calle`: nombre de la calle.
- Cuartos con `"exterior": true` (cochera, jardín, terraza, patio) no llevan muros. `piso`: ceramico, madera, deck,
  jardin, concreto o adoquin. `npt` por cuarto (por defecto `npt_interior`, 0.15).
- `cortes`: nombre, p1, p2 y `mira` "+"/"-" para dibujar los cortes A-A', B-B'.
- `membrete`: proyecto, ubicacion, propietario, plano, proyecto_por, fecha, escala, clave. `notas`: lista de notas.
- Se generan solos: ejes numerados y con letra, cotas a ejes en cadena y totales, claves de cancelería (P-1, V-1)
  con su tabla, cuadro de áreas (construida, terreno y área libre) y norte.
- Muebles extra: cama_ind, buro, closet, escritorio, sillon, mesa_centro, mueble_tv, comedor6, cocina_integral,
  lavadero, lavadora, auto, arbol, maceta.

## Capas
A-MUROS, A-MUROS-RELLENO, A-PUERTAS, A-VENTANAS, A-MOBILIARIO, A-COTAS, A-TEXTOS, A-MARCO. Puertas, ventanas y
muebles son bloques, así que en AutoCAD se pueden editar todos a la vez.
