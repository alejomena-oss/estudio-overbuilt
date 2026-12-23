# Recetas

Todo en unidades de escena: el primer modelo mide 1.

## Encuadre
- Tres cuartos clásico: `pos [1.6, 1.15, 3]`, `mira [0, 0.42, 0]`, `lente 50`. Para objetos bajos, baja `mira` a la mitad de su altura.
- Distancia para que quepa con aire: `t × lente / 14` (a 50 mm, 3,6 veces). `t` es el alto del objeto en formatos apaisados y su ancho en verticales; en 1:1, el mayor de los dos y `/ 25`.
- Heroico: cámara a la altura del objeto o por debajo de su mitad, lente de 35. Detalle: lente de 85 a 100, `desenfoque` 0.3 y `foco` en la zona.
- Técnico o de catálogo: lente de 85 o más desde lejos, que deforma menos.

## Luz
- Los escenarios ya vienen iluminados. Prueba primero sin focos.
- Dramático: `oscuro` con `luz` 0.45 y dos focos `suave` de colores opuestos por detrás, a los lados (como el ejemplo).
- El metal pulido se define por lo que refleja: `oscuro` o `estudio`, y gira las luces con `giro` hasta que la forma se lea.
- Vidrio: mejor sobre `estudio` o `oscuro` con luz por detrás.
- Quemado o plano: baja `luz` o `exposicion` antes de tocar los materiales.

## Despiece
1. `trocea.py` para tener cada pieza en su archivo, con su `pos` montada.
2. Base de `objetos`: todo montado.
3. Clave 1: montado, cámara cerca. Clave 2 (2 a 3 s): cada pieza separada sobre su eje de montaje, con huecos parecidos, y la cámara más lejos para que quepa. Clave 3 (1,5 s): igual que la 2, para mirarlo. Clave 4: montado otra vez (basta con no poner `objetos`).
4. El orden de separación tiene que ser el real: lo que se quita primero, más lejos.

## Giro de producto
`"modo": "giro", "seg": 8` hace un bucle perfecto. Para girar la pieza y dejar la cámara quieta, claves cada 90° sobre Y con `rot` `[0, sin(θ/2), 0, cos(θ/2)]`.

## Tapa que se abre
El objeto gira sobre el centro de su base, no sobre la bisagra. Mueve y gira a la vez: con la bisagra en `B`, y `p` la posición cerrada, `pos = B + R·(p − B)`. Pon claves intermedias cada 30 o 45°, porque entre claves la posición va en curva suave, no en arco.

## Caídas y golpes
No hay física: anímalo. Claves cortas (0,2 a 0,4 s) al caer y un rebote pequeño, con `estela` activada.

## Duraciones
Plano fijo con algo moviéndose: 3 a 5 s. Recorrido: 2 a 3 s por tramo. Menos de 1,5 s entre dos cámaras muy distintas marea.

## Fallos típicos
- Todo diminuto o gigante: el primer objeto no es el principal, o el STL no está en milímetros.
- Pieza en el suelo en vez de en su sitio: se importa apoyada; hay que darle `pos`.
- Pieza tumbada: el GLB venía con Z arriba. Gíralo o exporta en STL.
- En el vídeo, algo salta a su sitio original: faltaba repetirlo en esa clave.
- La cámara atraviesa el objeto: el camino entre claves es una curva; mete una intermedia por fuera.
