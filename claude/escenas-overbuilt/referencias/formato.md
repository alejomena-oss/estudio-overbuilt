# Formato de escena.json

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
| `id` | `estudio` (fondo infinito claro), `oscuro` (fondo negro con dos tiras de luz), `mesa` (madera con luz de ventana), `taller` (hormigón y ladrillo), `dia`, `atardecer` (asfalto y cielo), `recorte` (sin fondo; en foto sale PNG transparente) | `estudio` |
| `color` | `"#rrggbb"` del fondo o la pared. No hace nada en `dia` ni `atardecer` | el suyo |
| `giro` | grados: gira las luces del escenario alrededor del objeto | 0 |
| `luz` | multiplica las luces del escenario. 0 las apaga | 1 |
| `exposicion` | pasos de fotografía, de -2 a 2 | 0 |
| `sombra` | solo en `recorte`: sombra en el suelo | true |

En vídeo, `recorte` no sale transparente.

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
| `oculto` | esconde esa pieza | | |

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
| `modo` | `giro` (la cámara da una vuelta) o `claves` (recorrido) |
| `seg`, `sentido` | solo en `giro`: duración, y 1 o -1 |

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
