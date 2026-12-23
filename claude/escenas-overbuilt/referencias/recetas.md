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
Si el modelo ya trae sus piezas con nombre, no lo trocees: un `movs` por pieza, `rep: "una"`, y `espera` creciente para que salgan una detrás de otra. Si no:
1. `trocea.py` para tener cada pieza en su archivo, con su `pos` montada.
2. Base de `objetos`: todo montado.
3. Clave 1: montado, cámara cerca. Clave 2 (2 a 3 s): cada pieza separada sobre su eje de montaje, con huecos parecidos, y la cámara más lejos para que quepa. Clave 3 (1,5 s): igual que la 2, para mirarlo. Clave 4: montado otra vez (basta con no poner `objetos`).
4. El orden de separación tiene que ser el real: lo que se quita primero, más lejos.

## Giro con ritmo
Una vuelta a velocidad constante aburre. Encadena con `con`: un `giro` de N segundos, y montado en él un `vaiven` sobre el mismo eje de ±28° y N/4 s por tramo. Frena en los dos perfiles y corre entre medias, y sigue haciendo bucle. Un tercero por fuera, `vaiven` de N/2 s con 5 a 10° de inclinación, le da vida. Esos movimientos van con `"piezas": []`; el último de la cadena lleva las piezas.

## Giro de producto
`"modo": "giro", "seg": 8` hace un bucle perfecto. Para girar la pieza y dejar la cámara quieta, claves cada 90° sobre Y con `rot` `[0, sin(θ/2), 0, cos(θ/2)]`.

## Mecanismos: tapas, bisagras, suspensiones
Usa `movs` sobre el modelo entero, sin trocearlo.
1. Lista las piezas y dónde está cada una: `python scripts/trocea.py modelo.glb /tmp/x` imprime nombres y medidas.
2. El `piv` es el centro del pasador, tornillo o eje sobre el que gira, en metros del modelo.
3. Piensa quién va montado en quién y encadénalo con `con`: el esquí gira sobre su eje, pero sube y baja con la horquilla.
4. Las gomas y muelles no se deforman: como mucho, haz que acompañen a la pieza que las aplasta.
5. Cámara `quieta` o en vuelta lenta, `vaiven` de 0,5 a 1 s por tramo. Mira las viñetas y comprueba que nada se atraviesa en los extremos.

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

## Que algo avance por un terreno
Deja el vehículo y la cámara quietos y mueve el terreno (`movs` sobre el terreno, `suave: false`, `rep: "una"`): la cámara va "montada" en el vehículo y el horizonte cabecea solo. Para que haga bucle, el terreno se repite cada `velocidad × duración` metros. El contacto se calcula, no se hace a ojo: apoya la pieza como un sólido rígido sobre el perfil del suelo, saca altura y ángulo en cada instante y escríbelos como `claves` (30 por segundo). Escenario `nieve`, `dia` o `atardecer`; pon todo unos metros por encima de y = 0 para que el suelo del escenario quede tapado y solo haga de horizonte. Detrás, montañas quietas a cientos de metros.
