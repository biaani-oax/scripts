# 🎄 Esferas: names on laser ornaments

> **What it does:** takes a list of names and a laser ornament template (sphere 🔴, tree 🌲, star ⭐…), and builds a cut-ready SVG. Each name is sized to touch the ring, the ⭐🌙 hang down into the letters, the 🌲 grow up to meet them, the 🏠 chimney reaches up, and everything is joined with <kbd>Ctrl</kbd> + <kbd>+</kbd>.

---

## ⚡ Quick start

From **any folder**, in PowerShell or cmd:

```powershell
python encaje_nombres.py -f nombres.txt --debug
```

Then open **`encaje_nombres_salida.svg`** in Inkscape. It's saved in the folder you ran the command from. Done ✅

> [!TIP]
> `--debug` also writes **`encaje_nombres_salida.png`**, a black preview of how the pieces look after the union. Check it before you open Inkscape.

> [!IMPORTANT]
> 🧭 **Where things are**
> - The scripts live in `inkscape/navidad/esferas/` of the [scripts](../../../README.md) repo. The commands below are run **from this folder**. From another folder, use the full path, e.g. `python ~/scripts/inkscape/navidad/esferas/encaje_nombres.py -f nombres.txt`.
> - Any Python 3.9+ with numpy and Pillow works: `pip install -r requirements.txt` at the repo root (macOS/Linux: `python3`). On Windows, Inkscape's own Python (`C:\Program Files\Inkscape\bin\python.exe`) also has them.
> - 📂 The names file and `-o` are read **relative to your current folder**, and the output is written there. Templates are looked for there first, then next to the script.
> - 🩺 New computer, or "Inkscape not found"? From the repo root: `python inkscape/check_inkscape.py`. It checks Python, numpy/Pillow, `inkscape --version` and the font, and says how to fix each one on Windows, macOS or Linux.
> - 🔤 **Hello Autumn** is a paid font, so it is not in git: install it on each computer (and optionally copy the `.otf` into the repo's `fonts/` folder so the accent check can read it).
> - 📝 `nombres_ejemplo.txt` is a sample list. Keep real customer lists out of the repo (it is public).

---

## 🗺️ Workflow

```mermaid
flowchart LR
    A["📝 nombres.txt"] --> B["🐍 encaje_nombres.py"]
    T["🔴 template<br/>Encaje_01_esfera_12cm.svg"] --> B
    B --> C["🖼️ preview .png<br/>(--debug)"]
    B --> D["📄 salida .svg"]
    D --> E{"🟣 magenta<br/>circles?"}
    E -- "no" --> F["🔥 laser<br/>(layer: unido)"]
    E -- "yes" --> G["✏️ fix in layer<br/>nombres (editable)"]
    G --> H["Ctrl + '+'"] --> F
    style A fill:#fff3bf,stroke:#f08c00,color:#000
    style T fill:#ffe3e3,stroke:#e03131,color:#000
    style B fill:#d0ebff,stroke:#1971c2,color:#000
    style C fill:#f3f0ff,stroke:#7048e8,color:#000
    style D fill:#d3f9d8,stroke:#2f9e44,color:#000
    style E fill:#fff0f6,stroke:#c2255c,color:#000
    style F fill:#2f9e44,stroke:#2b8a3e,color:#fff
    style G fill:#fff3bf,stroke:#f08c00,color:#000
    style H fill:#fff3bf,stroke:#f08c00,color:#000
```

---

## 📝 The names file

```text
# lines starting with # are ignored
Tony
Victor
Luis Octavio      ← two words: the script tries 1 and 2 lines, keeps the bigger
Luis/Octavio      ← "/" forces the line break exactly there
```

You can also pass names straight on the command line:

```powershell
python encaje_nombres.py Tony Erika "Luis Octavio"
```

---

## 📄 What you get: the SVG layers

| Layer | Visible? | What's inside | What to do with it |
|---|:---:|---|---|
| 🟢 **unido (para cortar)** | 👁️ yes | One red cutting path per name, already joined | **Send to the laser** |
| 🟡 **nombres (editable)** | 🙈 hidden | Template + **live text**, one group per name | Unhide to fix a name by hand, then <kbd>Ctrl</kbd> + <kbd>+</kbd> |
| 🟣 **avisos (borrar)** | 👁️ yes | Magenta circles around pieces that would **fall off** | ⚠️ **Delete or hide before cutting** |

> [!WARNING]
> If you fix a name in **nombres (editable)**, delete that name's copy in **unido** and do the union again yourself: select the group → <kbd>Ctrl</kbd> + <kbd>Shift</kbd> + <kbd>G</kbd> → <kbd>Ctrl</kbd> + <kbd>+</kbd>.

---

## 🎛️ All options

### 📥 Input / output

| Option | Default | Meaning |
|---|---|---|
| `nombres…` | | Names on the command line |
| `-f`, `--archivo` | | Names file, one per line |
| `-p`, `--plantilla` | `Encaje_01_esfera_12cm.svg` | Template SVG |
| `-o`, `--salida` | `encaje_nombres_salida.svg` | Output file |
| `--fuente` | `Hello Autumn` | Font (must be installed) |
| `--columnas` | `4` | Ornaments per row in the output |
| `--debug` | off | Also write the black PNG preview |
| `--sin-union` | off | Skip the automatic <kbd>Ctrl</kbd> + <kbd>+</kbd> (faster, no **unido** layer) |

### 🔠 Name size & position

| Option | Default | ⬆️ Bigger value → | ⬇️ Smaller value → |
|---|---|---|---|
| `--dy` | `4` | name sits **lower** | name sits **higher** (negative = up) |
| `--lados` | `0.9` | end letters dig **deeper** into the ring | lighter touch |
| `--cobertura` | `0.45` | the last letter (r, a…) crosses the ring along **more of its height** → bigger name | smaller name, may hang on a tail |

### ⭐🌲 Moving pieces

| Option | Default | ⬆️ Bigger value → | ⬇️ Smaller value → |
|---|---|---|---|
| `--hundir` | `0.6` | ⭐🌙🏠 sink **deeper** into the letters | just touching |
| `--hundir-arboles` | `1.5` | 🌲 tops sink **deeper** | only the tip touches |
| `--desliz` | `4` | ⭐🌙 may slide **further** sideways to sit better | stay near their original place |
| `--sin-piezas` | off | Don't move stars, trees or chimney at all | |

> [!NOTE]
> 📏 Units are the template's: **1 unit = 1.2 mm** for the 12 cm sphere. The sink options (`--hundir…`, `--lados`) are counted in **stroke widths of the font**, so they scale with the letter size.

---

## 🍳 Recipes

```powershell
# 🔁 everyday run
python encaje_nombres.py -f nombres.txt --debug

# ⬇️ names a bit lower (longer strings, shorter trees)
python encaje_nombres.py -f nombres.txt --dy 6 --debug

# 🔠 bigger names, last letter crosses the ring more
python encaje_nombres.py -f nombres.txt --cobertura 0.6 --debug

# 🌲 trees bite deeper into the letters
python encaje_nombres.py -f nombres.txt --hundir-arboles 2 --debug

# 📦 a separate file per batch
python encaje_nombres.py -f pedido_lunes.txt -o pedido_lunes.svg --debug

# ⏩ quick draft, no union (about twice as fast)
python encaje_nombres.py -f nombres.txt --sin-union --debug
```

---

## 📟 Reading the console output

```diff
  Victor   Victor   size 53.2  star:25(+3.0) star:23(+4.0) star:18(-3.5) tree:4 tree:8 chimney:4 ...
+ All pieces attached.
- Luis Octavio ... LOOSE: 1 piece(s) not attached -> magenta circle(s)
```

| Text | Meaning |
|---|---|
| `size 53.2` | Final font size |
| `star:25(+3.0)` | String lengthened **25 units**, slid **3 units right** |
| `tree:8` | Tree grew **8 units** taller (all three layers) |
| `chimney:4` | Chimney grew **4 units** |
| `-` | Nothing above or below that piece, so it was left as is |
| `string slid onto loose bit +7` | A string moved **7 units** sideways to catch an *i* dot |
| 🟢 `All pieces attached.` | Nothing falls off: ready to cut |
| 🔴 `LOOSE: …` | Look for the 🟣 magenta circle and fix it by hand |

---

## 🪵 Nesting onto MDF boards

Put the joined pieces onto your boards: **mirrored** (burnt side goes to the back), rotated as needed, **one layer per board in the same SVG**, ready for Falcon Design Studio.

```powershell
# all in one go: names → union → boards, allowing up to 6% shrink
python encaje_nombres.py -f nombres.txt --optimizar-espacio --encoger-max 6 --debug

# a file you already made (e.g. after fixing something by hand)
python encaje_tableros.py encaje_nombres_salida.svg --encoger-max 6 --debug
```

| Option | Default | Meaning |
|---|---|---|
| `--optimizar-espacio` / `--optimize-space` | off | (`encaje_nombres` only) nest after the union |
| `--tablero` | `300x200` | Board size **W x H** in mm |
| `--separacion` | `2` | mm between pieces |
| `--margen` | `2` | mm from the board edge |
| `--paso-angulo` | `5` | Rotation step in degrees (smaller = tighter, slower) |
| `--encoger-max` / `--max-shrink` | `0` | Max **%** the pieces may shrink to fit more per board |
| `--debug` | off | timings + `…_tableros.png` overview of all boards |

📤 **Output:** layers **`tablero 1`, `tablero 2`, …** added to the **same SVG**.
- The page becomes the board size.
- Only `tablero 1` is visible; every other layer is hidden, and none is deleted.
- To cut board N, show only layer `tablero N`.
- Running it again replaces the old `tablero` layers.

> [!TIP]
> 🧠 **How it decides:**
> 1. It packs the plain template (sphere + hanger) onto one board, which gives "slots". Hangers tuck into corners and gaps.
> 2. With `--encoger-max`, it picks the **biggest** scale that needs the **fewest** boards. All pieces get the same scale.
> 3. Real names drop into the slots. A name whose tail doesn't fit gets any angle or spot that's free.
>
> Sphere 12 cm on 300x200, gap and margin 2 mm: **4 per board at 100%, 5 per board at 94.4%** (`--encoger-max 6`).

> [!WARNING]
> ⏱️ About **1 minute** with `--encoger-max`, and less without it. The pieces are **mirrored**: names read backwards on screen. That's correct!
>
> 💾 It **rewrites the SVG**. Save and close it in Inkscape first, or Inkscape's next save will wipe the `tablero` layers.

> [!IMPORTANT]
> 🟣 Fix any **magenta-circle** pieces *before* nesting. The boards are built from the **unido** layer, so if you fix something by hand, redo its <kbd>Ctrl</kbd> + <kbd>+</kbd> in **unido**, save, then run `encaje_tableros` on that file.

---

## 🩺 Troubleshooting

| Problem | Why | Fix |
|---|---|---|
| 🟣 Magenta circle on an *i* dot | All three strings are already holding letters | Move a ⭐ string onto the dot by hand, or let the dot touch the letter |
| 🔤 *José* comes out as *Jose* | **Hello Autumn has no accent glyphs** (é is drawn as e) | Use another font with `--fuente`, or draw the accent by hand |
| 📏 Two-line names look small | Only the longer line touches the ring | Try `Luis/Octavio` vs one line, or adjust by hand |
| 🐢 It's slow | The Inkscape union takes most of the time | `--sin-union` for drafts |
| ❌ "Inkscape not found" | Not installed or not on PATH | Run `python check_inkscape.py`: it says what to do on your OS |

---

## 🧩 Adding a new template (tree 🌲, star ⭐, …)

1. Save the **blank** template as an SVG with **one path**, absolute coordinates, `viewBox` in units (like the sphere).
2. Add it to `PLANTILLAS` at the top of `encaje_nombres.py`:

```python
'Encaje_02_arbol.svg': dict(
    centro=(50.0, 56.6),   # centre of the inner opening
    radio_int=36.9,        # radius of the opening (its arcs use this radius)
    radio_ext=42.9,        # outer edge of the ring
    dy=4.0,                # one-line names: + lower / - higher
    dy_2lineas=0.0,        # two-line names
    semilla=(8.1, 56.6),   # a point that is solid material, away from holes
),
```

3. Run it with `-p Encaje_02_arbol.svg`.

> [!CAUTION]
> The automatic ⭐/🌲 moves assume a **round opening** built from arcs of `radio_int`. A non-round figure (tree, star…) will need its own rules, so ask Claude to adapt the script.

---

## 🔡 Fonts: TTF vs OTF

| | **OTF** (`Hello Autumn.otf`) | **TTF** (`Hello Autumn.ttf`) |
|---|---|---|
| Curves | Cubic (CFF), more detailed | Quadratic, simplified |
| Size | ~4–5× bigger | Smaller |
| Letters | Same | Same |
| **Use** | ✅ **This one** (it's the one installed) | Don't install both: same name → conflicts |
