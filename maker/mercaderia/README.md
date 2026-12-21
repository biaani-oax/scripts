# 🛍️ mercaderia: personalized merchandise for the maker space

> **What it does:** one shared Python template. Give it a list of names or a CSV of orders, pick a product, and it writes files ready to make: **SVG for the laser** (Falcon A1 10 W) or **STL/3MF for 3D printing** (Bambu A1, via OpenSCAD).

Same command on Windows, macOS and Linux (on macOS/Linux type `python3` if `python` is not found).

---

## ⚡ Quick start

```sh
python maker/mercaderia/mercaderia.py --lista                       # products
python maker/mercaderia/mercaderia.py termo "Ana, Mateo" -d 75      # two names, 75 mm tumbler
python maker/mercaderia/mercaderia.py caja pedidos.csv              # one box per CSV row
python maker/mercaderia/mercaderia.py sublimacion --help            # options of a product
```

Results go to **`output/<product>/`** inside the folder you run it from (`--salida` to choose another).

## 🧰 Setup (once per computer)

```sh
git clone https://github.com/biaani-oax/scripts.git
cd scripts
pip install -r requirements.txt          # numpy + Pillow (only the lace product uses them)
python inkscape/check_inkscape.py        # Inkscape: text sizes, laser SVG, PNG
python openscad/check_openscad.py        # OpenSCAD: keychains
python maker/mercaderia/pruebas.py       # every product builds its example (~10 s)
```

| Needs | Used by | Without it |
|---|---|---|
| **Inkscape 1.2+** | all SVG products | text size is estimated, laser SVG keeps live text, no PNG |
| **OpenSCAD** | `llaveros` | `llaveros` stops with install help |
| **numpy + Pillow** | `encaje` | `encaje` stops with install help |
| **Fonts** (Hello Autumn, Charline…) | everything with a name | a similar font is used and a warning is printed |

Fonts are not in the repo (licenses): install them on each computer.

---

## 📦 Products

| Product | Output | Machine | Built on |
|---|---|---|---|
| `llaveros` | 3 STL + `.3mf` per keychain | Bambu A1 / A1 mini | `openscad/keychains/names-and-icons/names_and_icons.py` |
| `encaje` | one SVG with every ornament | Falcon A1 (cut) | `inkscape/navidad/esferas/encaje_nombres.py` |
| `caja` | SVG per sheet of MDF | Falcon A1 (cut + engrave) | new |
| `termo` | unrolled SVG, width = π × diameter | Falcon A1 + rotary | new |
| `sublimacion` | SVG + **mirrored** SVG/PNG 300 dpi | sublimation printer + press | new |

### 🔑 llaveros
```sh
python mercaderia.py llaveros "Saavi:heart, Sofía:cat"      # 'Name:figure'
python mercaderia.py llaveros pedidos.csv --una-placa        # columns: nombre, figura, ...
python mercaderia.py llaveros --figuras                      # list of figures
```

### 🎄 encaje
```sh
python mercaderia.py encaje nombres.txt                      # Luis/Octavio = two lines
python mercaderia.py encaje nombres.txt --optimizar --tablero 300x200
```
Fine tuning (`--dy`, `--cobertura`…) is still done with `encaje_nombres.py` directly: see its README.

### 📦 caja (MDF gift box with kerf)
```sh
python mercaderia.py caja "Ana" --largo 120 --ancho 80 --alto 60 --grosor 3 --kerf 0.15
python mercaderia.py caja "Ana" --largo 100 --ancho 70 --alto 50 --interior   # inside space
```
- Pieces: bottom, front, back, 2 sides; with `--tapa suelta` (default) a lid plus a **lid guide** to glue under it, so the lid doesn't slide.
- Every piece grows `kerf/2` per side, so the fingers fit tight after cutting. **Measure your kerf:** cut a 20 mm square, measure it with calipers, `kerf = 20 - measurement`.
- One SVG per MDF sheet (`--tablero 300x200`). Red = cut, black = engrave.

### 🥤 termo (laser rotary)
```sh
python mercaderia.py termo "Ana" -d 75 --alto-grabado 40
python mercaderia.py termo pedidos.csv --copias 2            # front and back
```
- The SVG is the unrolled surface: **width = π × diameter**. In Falcon Design Studio / LightBurn turn on the rotary and type the **same diameter**.
- If your rotary turns the tumbler along the laser's Y axis, add `--girar`.
- Tapered tumblers: use the diameter at the height of the name. Test on paper or masking tape first.

### ☕ sublimacion (mugs, t-shirts)
```sh
python mercaderia.py sublimacion "Sofía" -p taza11 --frase "Feliz cumpleaños" --color "#C52C18"
python mercaderia.py sublimacion pedidos.csv -p playera --imagen logo.png
```
- Templates: `taza11` 216×89, `taza15` 216×102, `playera` 250×300, `playera_nino` 200×250 mm (+ `--sangrado`). Adjust them to your paper and press with `--ancho/--alto` or in `PLANTILLAS`.
- Outputs `<name>.svg` (to check), and `_imprimir.svg` / `_imprimir.png` **mirrored** for transfer paper (`--sin-espejo` if your paper doesn't need it).

---

## 📝 Input: names, .txt or .csv

```text
# nombres.txt: one or more per line, '#' = comment
Ana
Mateo, Sofía
Luis/Octavio
```

```csv
nombre,diametro,copias
Ana,75,1
Mateo,70,2
Luis/Octavio,88,
```

- The CSV needs a **`nombre`** column. Any other column named like an option (`diametro`, `figura`, `frase`, `largo`…) changes that option **for that row only**; empty cells use the general value. Separator `,` `;` or tab; Excel's UTF-8 CSV works.
- Every error (bad value, unknown column, missing file) is listed at once and **nothing is generated** until it's fixed.
- Real customer lists stay out of git (this repo is public): keep them outside the repo.

Examples: [`ejemplos/`](ejemplos).

## 🎨 Laser colors and layers

| Color / layer | Meaning |
|---|---|
| 🔴 red `#FF0000`, thin stroke | **cut** |
| ⚫ black fill | **engrave** |
| 🔵 blue `#0000FF`, thin stroke | **score** (mark without cutting) |
| layer `guia (no grabar)`, dashed cyan | only for looking: sheet, area, center lines |

Every laser product writes two files: **`<name>.svg`** (live text + guides, to edit in Inkscape) and **`<name>_laser.svg`** (text turned into paths, no guides) → **send this one** to Falcon Design Studio.

---

## 🧩 Adding a product

1. Copy `productos/termo.py` to `productos/<new>.py`.
2. Change `NOMBRE`, `DESCRIPCION`, `SALIDA`, `PARAMETROS` and `generar(pedidos, carpeta)`.
3. Add it to `MODULOS` in `productos/__init__.py` and a test in `pruebas.py`.

```python
PARAMETROS = [Param("diametro", float, 75, "diameter (mm)", minimo=20, corto="-d")]

def generar(pedidos, carpeta):          # one dict per piece: "nombre" + every option, already checked
    for o in pedidos:
        doc = Documento(200, 100)        # mm
        doc.corte("corte", [(0, 0), (200, 0), (200, 100), (0, 100)])
        doc.texto("grabado", o["nombre"], caja=(10, 10, 180, 80), familia="Hello Autumn")
        doc.guardar(carpeta / "x.svg"); doc.guardar_laser(carpeta / "x_laser.svg")
```

| Shared module | What it gives |
|---|---|
| `comun/entradas.py` | names / .txt / .csv → orders |
| `comun/parametros.py` | one `Param` = command-line option + CSV column, with checks |
| `comun/svg.py` | SVG in mm with layers, text fitted to a box (measured by Inkscape), laser SVG, mirror, PNG |
| `comun/programas.py` | finds Inkscape, OpenSCAD and installed fonts on Windows, macOS, Linux |
| `comun/bambu.py` | Bambu Studio profiles for the `.3mf` (check / recover) |

From another script:
```python
import sys; sys.path.insert(0, "<repo>/maker/mercaderia")
import mercaderia
code = mercaderia.main(["termo", "Ana", "-d", "80", "--salida", "pedido"])   # 0 = all done
```

---

## ⚠️ Bambu profiles for the .3mf (`lib/project_settings.json`, `lib/a1_mini.json`)

The keychain `.3mf` carries the printer profile (A1 with AMS lite, 3 filaments; A1 mini, 1 filament) from `openscad/keychains/names-and-icons/lib/`. **If those files are missing**, the `.3mf` is still written **without a profile** and a warning is printed: Bambu Studio opens it as a plain model and you pick printer and filaments by hand.

**To recover them** (pending step if they are lost):
1. In Bambu Studio set up the A1 with 3 PLA filaments (and separately the A1 mini with 1).
2. *File → Save project as…* → `perfil_a1.3mf` (and `perfil_a1_mini.3mf`).
3. Run:
   ```sh
   python maker/mercaderia/comun/bambu.py extraer perfil_a1.3mf project_settings.json
   python maker/mercaderia/comun/bambu.py extraer perfil_a1_mini.3mf a1_mini.json
   python maker/mercaderia/comun/bambu.py revisar
   ```

The `BAMBU_PERFILES` environment variable points to another folder with these files.
