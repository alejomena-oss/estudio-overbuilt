# Formato de escena.json

Los movimientos de piezas (`movs`) piden la versión 1.18 del programa o posterior.

## El zip
```
escena.json
modelos/    los archivos que nombra "modelo"
imagenes/   los que nombran los "mapas"
```
También vale un `.json` suelto si todos los modelos ya están en la biblioteca de la persona.

## Raíz
| Campo | Qué es |
|---|---|
| `nombre` | Título de la escena y del archivo final |
| `k` | 1 / lado mayor del primer modelo, en metros. Se calcula solo. Ponlo únicamente si te lo da `trocea.py` |
| `entorno`, `objetos`, `camara`, `salida` | Abajo. Solo `objetos` es obligatorio |

## entorno
| Campo | Valores | Por defecto |
|---|---|---|
| `id` | `estudio` (fondo infinito claro), `oscuro` (fondo negro con dos tiras de luz), `mesa` (madera con luz de ventana), `taller` (hormigón y ladrillo), `dia`, `atardecer` (asfalto y cielo), `nieve` (llanura nevada y cielo de montaña, desde la 1.22), `recorte` (sin fondo; en foto sale PNG transparente) | `estudio` |
| `color` | `"#rrggbb"` del fondo o la pared. No hace nada en exteriores | el suyo |
| `giro` | grados: gira las luces del escenario alrededor del objeto | 0 |
| `luz` | multiplica las luces del escenario. 0 las apaga | 1 |
| `exposicion` | pasos de fotografía, de -2 a 2 | 0 |
| `sol` | en exteriores: altura del sol en grados, de 2 a 80. Bajo saca el relieve y alarga sombras | 42, 7 y 24 |
| `nubes` | en exteriores: 0 despejado, 1 cubierto | 0; en `nieve`, 0.4 |
| `sombra` | solo en `recorte`: sombra en el suelo | true |

En vídeo, `recorte` da dos archivos (desde la 1.19): un `.mov` transparente para montar y un `.mp4` sobre `color` (blanco si no se pone). Si la pieza flota o gira en el aire, `sombra: false`.

## objetos: modelos
| Campo | Qué es |
|---|---|
| `id` | texto corto y único. Las claves del vídeo lo usan |
| `nombre` | el que ve la persona |
| `modelo` | archivo del zip (`"tapa.stl"`) o id de 16 caracteres de su biblioteca |
| `pos` | `[x, y, z]` del centro de su base. Por defecto `[0,0,0]` |
| `rot` | cuaternión `[x,y,z,w]` |
| `esc` | número: veces su tamaño real. No lo pongas si va a tamaño real |
| `visible` | `false` lo esconde |
| `mat` | materiales, abajo |
| `piezas` | piezas recolocadas y quietas: `{"tapa": {"pos": [0, 0.02, 0]}}`, en metros del modelo. Para que se muevan, `movs` |

El mismo archivo puede salir en varios objetos (ocho tornillos, un solo `tornillo.stl`).

## objetos: focos
Un objeto con `luz` en vez de `modelo`:
```json
{"id": "roja", "nombre": "Luz roja", "pos": [-1.7, 1.3, -0.9], "luz": {"tipo": "suave", "color": "#ff4a26", "fuerza": 1.4, "suave": 0.25}}
```
- `tipo`: `suave` (panel de luz; importa la distancia) o `directa` (sol: rayos paralelos, solo importa desde dónde viene).
- `fuerza`: 1 es normal. `suave`: 0 sombra marcada, 1 muy difusa.
- `sigue`: `true` apunta sola a los modelos. **En vídeos con `claves` viene desactivado**, así que ahí pon `rot`. Un foco sin girar alumbra hacia abajo (−Y). `scripts/comprueba.py --apunta x,y,z hacia x,y,z` calcula el `rot`.
- No se ven en el render, solo su luz.

## mat
`{"*": {...}, "p3": {...}}`. Cada uno: `tipo`, y si quieres `color` (`"#rrggbb"`) y `rug` (0 espejo, 1 mate).

| tipo | acabado | tipo | acabado |
|---|---|---|---|
| `original` | el del archivo | `mate` | pintura mate |
| `acero` | pulido | `plastico` | plástico |
| `cepillado` | acero cepillado | `impresion` | impresión 3D, con capas |
| `aluminio` | mecanizado | `goma` | goma |
| `anodizado` | aluminio de color | `carbono` | fibra de carbono |
| `laton`, `cobre` | metales | `vidrio` | transparente |
| `fundicion` | hierro fundido | `madera` | madera |
| `pintura` | brillo, tipo coche | `ceramica` | cerámica |
| `propia` | liso, sin nada | `luz` | la pieza brilla; admite `fuerza` |
| `oculto` | esconde esa pieza | `nieve` | nieve con grano y destellos |

### Imágenes sobre un material
```json
{"tipo": "pintura", "color": "#101113", "img": {"modo": "frente", "mapas": {"color": "logo.png"}, "tam": 0.08, "mx": 0, "my": 0.06, "giro": 0}}
```
- `modo`: `envolver` (se repite por todas partes, para texturas) o una cara, como pegatina: `frente` (+Z), `atras`, `derecha` (+X), `izquierda`, `arriba`, `abajo`.
- `tam`: ancho de la imagen en **metros reales** del modelo. `mx`, `my`: centro, también en metros, medido desde el origen del modelo. En las caras verticales `my` es la altura. Si no pones `tam`, ocupa el 40 % del modelo, centrada.
- `mapas`: `color` obligatorio; `normal`, `rug` y `metal` opcionales, y solo con `envolver`.
- `tinta`: `true` multiplica la imagen por `color`; solo con `envolver`.
- PNG con transparencia vale. SVG también.

## camara
`pos`, `mira` (a dónde apunta), `lente` (mm, 24 a 135; 50 por defecto), `desenfoque` (0 a 1) y `foco` (punto nítido `[x,y,z]`; si falta, `mira`).

## salida
| Campo | Valores |
|---|---|
| `tipo` | `foto` o `video` |
| `formato` | `16:9`, `9:16`, `1:1`, `4:5` u otra proporción `a:b` |
| `res` | lado corto: 720, 1080, 1440, 2160 |
| `calidad` | `borrador`, `buena`, `maxima` |
| `fps` | 24, 25, 30, 60 |
| `estela` | `true`: desenfoque de movimiento |
| `modo` | `quieta` (la cámara no se mueve), `giro` (da una vuelta) o `claves` (recorrido) |
| `seg` | duración en `quieta` y `giro` |
| `sentido` | en `giro`, 1 o -1 |

### claves
```json
"claves": [
  {"camara": {"pos": [1, 0.4, 1.5], "mira": [0, 0.7, 0], "lente": 70}},
  {"seg": 3, "camara": {"pos": [0.3, 0.6, 3.4], "mira": [0, 0.5, 0]}, "objetos": {"tapa": {"pos": [0, 1.4, 0]}}},
  {"seg": 2, "camara": {"pos": [0.3, 0.6, 3.4], "mira": [0, 0.5, 0]}, "objetos": {"tapa": {"pos": [0, 1.4, 0]}}}
]
```
- Hacen falta dos o más. `seg` es lo que tarda en llegar **desde la anterior**; el de la primera no cuenta.
- En `objetos` van solo los que cambian, con `pos`, `rot` o `esc`. **Lo que no pongas vuelve a su valor base de `objetos`, no al de la clave anterior.** Para que algo se quede quieto donde estaba, repítelo.
- La cámara tampoco hereda de la clave anterior: ponla entera en cada una.
- El movimiento es una curva suave que pasa por todas las claves, con arranque y frenada. Dos claves iguales seguidas hacen una pausa, aunque la curva puede pasarse un poco.
- Entre dos giros va por el camino corto: para una vuelta entera pon claves cada 120° o menos.
- Se mueven objetos, focos y cámara. Materiales, visibilidad, intensidad y entorno no cambian durante el vídeo.

## movs: piezas que se mueven
Mueven piezas de un mismo modelo sin trocearlo, a la vez que la cámara hace lo suyo. **Es la forma buena de enseñar un mecanismo.** Va en la raíz de la escena:
```json
"movs": [
  {"id": "sus", "nombre": "Suspensión", "objeto": "bici", "piezas": ["Horquilla", "Bastidor"], "rep": "vaiven",
   "claves": [{}, {"seg": 0.6, "pos": [0, -0.03, 0.015]}]},
  {"id": "ski", "nombre": "Esquí", "objeto": "bici", "piezas": ["Esquí", "Base del esquí"], "con": "sus", "piv": [0, 0.052, 0.019],
   "claves": [{"rot": [0.1305, 0, 0, 0.9914]}, {"seg": 0.6, "rot": [-0.1305, 0, 0, 0.9914]}]},
  {"id": "rueda", "objeto": "bici", "piezas": ["Rueda"], "tipo": "giro", "eje": [1, 0, 0], "vuelta": 1.5}
]
```
| Campo | Qué es | Por defecto |
|---|---|---|
| `id`, `nombre` | | |
| `objeto` | id del modelo | el primero |
| `piezas` | nombres de las mallas del archivo, o `p0`, `p1`… `"*"` son todas. Da igual mayúsculas, acentos y espacios | `"*"` |
| `tipo` | `claves` (por posiciones) o `giro` (gira sin parar) | `claves` |
| `con` | id de otro movimiento en el que va montado: hace el suyo **y además** el del otro | nada |
| `piv` | punto alrededor del que gira | centro de sus piezas |
| `claves` | posiciones: `pos` (cuánto se desplaza), `rot` (cuánto gira sobre `piv`) y `seg` (lo que tarda desde la anterior). `{}` es su sitio original | |
| `rep` | `vaiven` (va y vuelve sin parar), `bucle` (de la última a la primera; el `seg` de la primera es lo que tarda en volver) o `una` | `vaiven` |
| `suave` | frena en cada posición. `false`: velocidad constante | true |
| `espera` | segundos antes de empezar | 0 |
| `eje`, `vuelta`, `sentido` | en `giro`: eje, segundos por vuelta, y 1 o -1 | Y, 2, 1 |

- **`pos` y `piv` van en metros del modelo y en sus ejes** (Y arriba, origen en el centro de su base), no en unidades de escena.
- Cada pieza va en **un solo** movimiento. Para sumar dos (se desliza y gira), usa `con`; el que solo lleva a otros puede no tener piezas: `"piezas": []`.
- Entre posiciones gira en arco de verdad alrededor de `piv`, por el camino corto: menos de 180° por tramo.
- `instante` (en la raíz): segundo del movimiento en el que se hace una **foto**.
- Mecanismos cerrados (biela, cuatro barras): calcula tú la posición de cada pieza cada pocos grados y ponlas como `claves` con `"suave": false`.
- Para que el vídeo se repita sin salto, `salida.seg` tiene que ser múltiplo de lo que tardan todos en repetirse (en `vaiven`, el doble de la suma de `seg`).
