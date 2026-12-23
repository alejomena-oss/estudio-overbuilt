# Estudio Overbuilt

Prepara escenas 3D en un editor ligero y renderízalas con trazado de rayos usando la gráfica de tu ordenador. Fotos y vídeos, sin saber Blender.

## Instalar
Baja el tuyo de [la última versión](https://github.com/alejomena-oss/estudio-overbuilt/releases/latest):

- **Windows 10 u 11:** `Estudio-Overbuilt-Windows.exe`. No pide administrador. Si sale «Windows protegió su PC», dale a *Más información* y *Ejecutar de todas formas*: es porque el programa no está firmado.
- **Mac:** `Estudio-Overbuilt-Mac.zip` si tiene chip Apple (M1 o posterior), o `Estudio-Overbuilt-Mac-Intel.zip` si es Intel. Ábrelo, arrastra la app a Aplicaciones y ábrela. La primera vez el Mac la bloquea por no estar firmada: ve a *Ajustes del Sistema > Privacidad y seguridad*, baja hasta el aviso y dale a *Abrir igualmente*. Probada en un Mac con chip Apple; la de Intel, todavía no.

La primera vez que lo abres baja Blender (unos 400 MB) mientras tú ya puedes ir montando la escena. Hacen falta 3 GB libres.

Va mucho mejor con gráfica NVIDIA, AMD o Apple. Sin ninguna compatible funciona con el procesador, pero lento.

Si lo prefieres, en Mac puedes instalarlo desde la Terminal, sin avisos: `curl -fsSL https://raw.githubusercontent.com/alejomena-oss/estudio-overbuilt/main/escritorio/instala-mac.sh | bash`

## Usar
1. **Modelos:** añade STEP, STL, 3MF, OBJ, PLY o GLB.
2. **Escenario, Material y Cámara:** elige y coloca.
3. **Animar:** mueve las piezas de un conjunto por separado, en bucle si quieres, y unas montadas en otras.
4. **Render:** foto o vídeo, y a renderizar. Los terminados están en *Renders*.

Todo se queda en tu ordenador. Al cerrar la ventana, los renders siguen; para pararlo del todo, botón de la versión y *Cerrar el programa*.

## Actualizar
Botón de la versión, arriba a la derecha, y *Buscar última versión*.

## Que Claude te prepare las escenas
Baja `escenas-overbuilt.skill` de la misma página y dásela a tu Claude. Luego pídele la escena que quieras, pasándole tus modelos. Te devuelve un `.zip`: arrástralo al estudio.
