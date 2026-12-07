---
name: diagrama-unifilar
description: Calcula el cuadro de cargas de una instalación eléctrica residencial (corriente, interruptores, calibres y balanceo de fases) y dibuja en DXF (AutoCAD) el diagrama unifilar y la tabla. Úsala para proyectos eléctricos de casas o locales, tareas de instalaciones eléctricas o trámites de CFE.
---

# Cuadro de cargas + diagrama unifilar (ingeniería eléctrica)

Pensado para México: 220/127 V, 1 fase 3 hilos, criterios tipo NOM-001-SEDE. Los resultados son orientativos:
díselo al usuario y recuerda que el diseño final lo valida un responsable (perito o UVIE).

## Requisitos
`pip install ezdxf matplotlib`

## Pasos
1. Pide la lista de circuitos: id, descripción, watts y voltaje (127 o 220). Si el usuario solo describe la casa,
   propón circuitos típicos (alumbrado ~100 W por luminaria, contactos 180 W cada uno, máximo ~1,500 a 1,800 W por
   circuito de 127 V, cargas grandes como minisplit o bomba en circuito propio) y dile qué supusiste.
2. Escribe un JSON como `ejemplos/casa_habitacion.json` (factor de potencia y factor de demanda opcionales).
3. Ejecuta: `python scripts/generar.py datos.json unifilar.dxf --png vista.png`
4. Reporta el total, las cargas por fase, el desbalanceo (debe ser menor a 5 %) y el interruptor principal.
5. Entrega el DXF.

## Qué calcula
I = W / (V · fp); interruptor = siguiente comercial ≥ 1.25 · I; calibre por interruptor (15 A → 14 AWG,
20 A → 12, 30 A → 10, 40 A → 8, 50/60 A → 6...); balanceo óptimo de los circuitos de 127 V entre fases A y B.

## Nivel profesional
- Caída de tensión por circuito: agrega `longitud_m` (tablero al punto más lejano). e % = 4·L·I / (V·S),
  con S la sección del conductor en mm². Si pasa de 3 % el script sube el calibre automáticamente.
  Para el alimentador usa `longitud_alimentador` y un límite de 2 %.
- Conductor de puesta a tierra por circuito (tipo tabla 250-122) y diámetro de tubería conduit con 40 % de llenado.
- El diagrama dibuja varilla de tierra (copperweld 5/8" × 3.05 m, R ≤ 25 Ω), barra de tierra aislada y el
  cableado de cada circuito (fases + neutro + tierra, tubería, longitud y e %).
- La tabla agrega L, CAL., TIERRA, e % y TUBO. Lleva resumen, simbología, notas, marco y `membrete` (clave IE-01).
