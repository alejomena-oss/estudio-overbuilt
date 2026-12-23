---
name: escenas-overbuilt
description: Prepara escenas 3D (fotos y vídeos de producto, mecanismos en movimiento, despieces, giros, recorridos de cámara) para el programa Estudio Overbuilt. Úsala cuando pidan una escena, un render o una animación para el estudio, o pasen modelos STL, STEP, OBJ, 3MF, PLY o GLB para renderizar.
---

# Escenas para Estudio Overbuilt

Estudio Overbuilt es un programa de Windows y Mac. La persona monta una escena 3D en un editor ligero y su propia gráfica la renderiza con Blender (Cycles, trazado de rayos). Tú no tienes acceso a su programa: **le entregas un `.zip`, ella lo importa y le da a Renderizar**.

Programa: https://github.com/alejomena-oss/estudio-overbuilt/releases/latest

## Cómo trabajar

1. **Mira qué te dan.** Modelos propios: úsalos tal cual (STL, STEP, OBJ, 3MF, PLY, GLB). Si no hay modelo, constrúyelo (abajo). Si falta algo que cambie el resultado (foto o vídeo, formato, qué piezas se mueven), pregunta; el resto decídelo tú y dilo.
2. **Si se tienen que mover piezas** (una tapa, una suspensión, un despiece) y el archivo ya las trae por separado (STEP o GLB de un conjunto), usa `movs`, en `referencias/formato.md`: mueve piezas por su nombre, en bucle, y unas montadas en otras. Solo si quieres tratarlas como modelos distintos, `python scripts/trocea.py modelo.glb carpeta/` saca cada pieza y te da la `pos` que la deja montada en su sitio. Fíjate en los nombres y medidas que imprime: el orden de las piezas puede no ser el que esperas.
3. **Escribe `escena.json`** (formato completo en `referencias/formato.md`; ideas de luz, cámara y movimiento en `referencias/recetas.md`).
4. **Haz el zip**: `escena.json`, `modelos/` e `imagenes/` en la raíz.
5. **Compruébalo siempre**: `python scripts/comprueba.py escena.zip`. Corrige todo lo que marque.
6. **Míralo antes de entregarlo** si puedes instalar paquetes: `scripts/vista.py` (abajo). Es el mismo motor, así que verás encuadres malos, piezas que flotan o luces quemadas. Sin eso, di que no lo has visto.
7. **Entrega el zip** y explica: «Arrástralo al estudio, o Importar. Repasa el movimiento con Previsualizar movimiento, en Render, y dale a Renderizar».

## Lo imprescindible del formato

Ejemplo mínimo que funciona. Lo que falta lo rellena el programa.

```json
{"nombre": "Soporte de móvil",
 "entorno": {"id": "estudio"},
 "camara": {"pos": [1.6, 1.15, 3], "mira": [0, 0.42, 0], "lente": 50},
 "objetos": [{"id": "sop", "nombre": "Soporte", "modelo": "soporte.stl", "mat": {"*": {"tipo": "impresion", "color": "#e8662a"}}}],
 "salida": {"tipo": "foto", "formato": "16:9", "res": 1080, "calidad": "buena"}}
```

- **Ejes de three.js:** X derecha, **Y arriba**, Z hacia la cámara. El suelo es y = 0.
- **Escala:** el primer modelo se escala para que su lado mayor mida **1**. Piensa todo en esa unidad: una cámara a 3 está a tres veces el tamaño del objeto. Los demás modelos conservan su tamaño real respecto al primero.
- **No pongas `k` ni `esc`** salvo que quieras otra cosa. La excepción es `trocea.py`: usa la `k` que te da, para que la unidad sea el conjunto y no la primera pieza. `"esc": 2` (un número) es el doble de su tamaño real. Una lista `[x,y,z]` es la escala final ya multiplicada por `k`: evítala.
- **Cada modelo se centra en X y Z y se apoya en el suelo al importarlo.** Su origen es el centro de su base, y ahí gira. `pos` es donde va ese punto.
- **Unidades de los archivos:** STL, OBJ, 3MF y PLY en milímetros y con Z arriba; GLB en metros y con Y arriba; STEP, las suyas.
- **`rot`** es un cuaternión `[x, y, z, w]`. Girar θ grados sobre Y: `[0, sin(θ/2), 0, cos(θ/2)]`.
- **Materiales:** `"*"` es todo el modelo; `p0`, `p1`… cada malla, en el orden del archivo.

## Construir modelos

Con lo que tengas: `trimesh`, `build123d` o `cadquery` (mejor para piezas mecánicas, exporta STEP), OpenSCAD. Consejos:
- Redondea o achaflana las aristas vistas (0,5 a 2 mm). Una arista perfecta no refleja luz y canta a ordenador.
- Una malla por material o por pieza, para poder darles acabados distintos.
- Menos de 1 millón de triángulos por modelo. El límite son 6 millones.
- No dejes piezas coplanares ni una dentro de otra.

## Ver la escena tú mismo

Necesita Python 3.11 y unos 400 MB. Va con el procesador, así que usa el tamaño pequeño que trae.

```bash
pip install uv; uv venv -p 3.11 v && uv pip install -p v/bin/python "bpy==4.5.18" trimesh pillow networkx lxml scipy
v/bin/python scripts/vista.py escena.zip vista.png        # foto, o una viñeta por cada posición del recorrido
```

Si hay archivos STEP, añade `cadquery-ocp==7.9.3.1.1`. Usa Blender **4.5**; con la 5 el motor falla. Es una vista rápida con ruido: juzga encuadre, posiciones y luz, no el grano.

## Reglas

- Nada de rutas absolutas ni archivos que no vayan en el zip.
- No inventes campos: los que no existen se ignoran sin avisar.
- No prometas tiempos de render: dependen de su gráfica, y el programa los calcula tras el primero.
- Vídeo: empieza en `borrador`. A 24 fps, 10 segundos son 240 fotogramas.
- `ejemplo/demo-cafetera/` es una escena completa y buena de referencia, descomprimida: tres luces de color, recorrido de cámara y la pieza girando.
