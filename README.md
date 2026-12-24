# scripts

Scripts personales, separados por herramienta y por tema. Todos se corren con Python, igual en Windows, macOS y Linux.

```sh
git clone https://github.com/biaani-oax/scripts.git
cd scripts
pip install -r requirements.txt
```

En macOS/Linux usa `python3` / `pip3` si `python` / `pip` no existen.

## Contenido

| Carpeta | Qué hay | Necesita |
|---|---|---|
| [openscad/keychains/names-and-icons](openscad/keychains/names-and-icons) | Llaveros con nombre y figura, `.3mf` listo para Bambu Studio | OpenSCAD: `python openscad/check_openscad.py` |
| [openscad/keychains/names-as-figures](openscad/keychains/names-as-figures) | Llaveros donde la palabra vista desde arriba forma un corazón, estrella o letra, `.3mf` listo para Bambu Studio | OpenSCAD, Pillow y la carpeta `names-and-icons` |
| [inkscape/navidad/esferas](inkscape/navidad/esferas) | Nombres en esferas navideñas para corte láser (unión y acomodo en tableros de MDF, SVG para Falcon Design Studio) | Inkscape 1.2+ y la fuente Hello Autumn: `python inkscape/check_inkscape.py` |
| [laser/regalos/tarjeta-recuerdo](laser/regalos/tarjeta-recuerdo) | Tarjetas de regalo tamaño crédito para láser: retrato, datos graciosos, mensaje y QR; marco al azar que se repite con `--seed` | Las fuentes Caladea e Inter; ComfyUI solo con `--ia` |
| [configfiles/rpi](configfiles/rpi) | `dietpi.txt` y plantilla de WiFi para una Raspberry Pi 3B con DietPi (Tailscale, Wake on LAN) | Nada, se copian a la SD |
| [maker/mercaderia](maker/mercaderia) | Mercadería del maker space: de nombres o CSV a SVG para láser (caja con kerf, termos en rotativo, esferas) y STL/3MF (llaveros), más plantillas de sublimación | Inkscape, OpenSCAD: `python maker/mercaderia/pruebas.py` |

## Convenciones

- `<herramienta>/<tema>/<script>/`, por ejemplo `openscad/keychains/names-and-icons/`.
- Cada script vive en su carpeta con todo lo que usa y corre solo: `python openscad/keychains/names-and-icons/names_and_icons.py ...`
- El archivo principal se llama como la carpeta con `_` en vez de `-` (para poder importarlo) y tiene `main(argv)` que devuelve 0 si todo salió bien, para llamarlo desde otros scripts.
- Nada de `.sh` / `.cmd`: el punto de entrada es siempre Python.
- Los `check_*.py` de cada herramienta revisan los programas externos y explican cómo instalarlos.
- No se suben fuentes, resultados (`output/`) ni datos personales.
