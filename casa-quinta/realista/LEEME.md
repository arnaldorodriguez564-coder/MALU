# Modelo realista (Blender + luz horneada)

`../modelo_3d_realista.html` es el resultado: un solo archivo que se abre con doble clic en Chrome o Edge, **sin internet**.
Trae three.js, el modelo y los mapas de luz adentro.

## Cómo se hizo

1. `descargar_polyhaven.py`: baja modelos y texturas fotográficas de Poly Haven (licencia CC0) a `assets/`.
2. `preparar_texturas.py`: tiñe las texturas con los colores del proyecto (roble claro, blanco cálido, lino, verde salvia) y las deja en `tex/`.
3. `construir.py`: arma la casa en Blender a partir de `planta_baja.json`, `planta_alta.json` y `muebles.json`, con las mismas medidas que las láminas A-01 y A-02. Guarda el resultado en `casa.blend`.
4. `hornear.py`: hace tres pasos.
   - `preparar` une las piezas por planta y crea una segunda UV para la luz.
   - `hornear dia|noche` calcula la luz con Cycles: sol, cielo, rebotes entre paredes, lámparas y plafones. Le quita el ruido y la guarda en `lm/`.
   - `exportar` saca `web/casa.glb`.
5. `gltfpack -i web/casa.glb -o web/casa_c.glb -cc -kn -km -ke -kv -vp 16 -vt 14 -vn 10` comprime la geometría.
6. `web/armar.py --node-modules <carpeta con esbuild y three@0.160>` arma el HTML.

`render.py` saca fotos fijas con Cycles a `fotos/`, por ejemplo:

```
python render.py salon quincho suite --muestras 128 --ancho 1600
python render.py salon --noche
```

## Notas

- Los dormitorios y los baños no tienen ventanas en el plano, así que llevan un plafón encendido de día.
- La luz está calculada para muebles y puertas en su lugar: si se mueve un mueble, hay que volver a hornear.
- `assets/`, `tex/`, `lm/`, los `.blend` y los `.glb` no se suben al repositorio porque se regeneran con los scripts.
