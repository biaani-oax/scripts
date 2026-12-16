# 🔑 names-and-icons: Cheatsheet

> **What it does:** takes a list of `name:figure` pairs and builds name keychains: one STL per color layer and a `.3mf` project ready for Bambu Studio (A1 or A1 mini, with or without AMS).

---

## ⚡ Quick start

```sh
python names_and_icons.py "Saavi:heart"
```

Then open **`output/individuals/Saavi/Saavi.3mf`** (in the folder you ran it from) in Bambu Studio, slice and print. Done ✅

> [!IMPORTANT]
> Same command on Windows, macOS and Linux (on macOS/Linux type `python3` if `python` is not found). It works from any folder: `python <repo>/openscad/keychains/names-and-icons/names_and_icons.py ...`. Put quotes around names typed on the command line. Results go to an `output` folder inside the folder you run it from (use `--out` to choose another).
>
> `names.txt` is read from the current folder; if it isn't there, the one next to `names_and_icons.py` is used.

## 🧰 Setup (once per computer)

```sh
git clone https://github.com/biaani-oax/scripts.git
cd scripts
pip install -r requirements.txt          # nothing to install today: standard library only
python openscad/check_openscad.py        # checks OpenSCAD and explains how to install it / add it to PATH
```

Fonts are not in the repo (licenses). Copy `Charline font.otf` (default font) and any others into `fonts/` next to this file; they load from there without installing. Without them OpenSCAD silently uses its default font.

## 🐍 From another script

```python
import sys
sys.path.insert(0, "<repo>/openscad/keychains/names-and-icons")
import names_and_icons
code = names_and_icons.main(["Saavi:heart", "--out", "my_output"])   # 0 = all done
```

Bad arguments raise `SystemExit` (as on the command line). To keep it fully separate, run it as a process instead: `subprocess.run([sys.executable, path_to_names_and_icons_py, "Saavi:heart"])`.

---

## 🗺️ Workflow

```mermaid
flowchart LR
    A["📝 names.txt<br/>or command line"] --> B["🐍 names_and_icons.py"]
    F["🧩 figures/*.scad"] --> B
    N["🔤 fonts/<br/>(optional)"] --> B
    B --> C["⚙️ OpenSCAD<br/>base / letras / figura .stl"]
    C --> D["📦 .3mf project"]
    D --> E["🖨️ Bambu Studio<br/>slice + print"]
    style A fill:#fff3bf,stroke:#f08c00,color:#000
    style B fill:#d0ebff,stroke:#1971c2,color:#000
    style F fill:#ffe3e3,stroke:#e03131,color:#000
    style N fill:#f3f0ff,stroke:#7048e8,color:#000
    style C fill:#fff0f6,stroke:#c2255c,color:#000
    style D fill:#d3f9d8,stroke:#2f9e44,color:#000
    style E fill:#2f9e44,stroke:#2b8a3e,color:#fff
```

---

## 📝 The names file

```text
# lines starting with # are ignored
Saavi:heart, Sofía:cat
Mateo:soccer_ball
José Luis:star        ← two words are fine
Iñaki                 ← no figure = heart
```

```powershell
python names_and_icons.py names.txt
```

---

## 🎨 Figures (32)

| Theme | Names to type |
|---|---|
| ❤️ Classic | `heart` `flower` `star` `butterfly` `bow` `crown` `unicorn` `cupcake` |
| 🐾 Animals | `cat` `dog` `bunny` `panda` `fish` |
| ✌️ Hands | `like` `peace` `korean_heart` `crossed_fingers` `ok_sign` `rock` |
| 🎮 Games | `gamepad` `cube_monster` `pixel_sword` `palm_sunset` `chess_pawn` |
| 🎵 Music | `lightstick` `headphones` `music_note` |
| 📺 Trends | `retro_tv` `boba` |
| ⚽ Sport | `soccer_ball` `american_football` `football_helmet` |

---

## 🎛️ All options

### 📥 Input / output

| Option | Default | Meaning |
|---|---|---|
| `"Name:figure, …"` or `file.txt` | | Who to make |
| `--random-figures` | off | Random figure for **every** name (ignores the typed ones) |
| `--list-figures` | | Print the figure names |
| `--out FOLDER` | `output` | Where to write |
| `--seed N` | | Repeat the same random choices |

### 🖨️ Printer & plate

| Option | Default | Meaning |
|---|---|---|
| `--one-plate` | off | All names together, split into more plates if needed |
| `--a1-mini` | off (A1) | A1 mini profile, 180 × 180 mm plate |
| `--no-ams` | off | Single color |

### 🌈 Colors

| Option | Default | Meaning |
|---|---|---|
| `--colors BASE LETTERS FIGURE` | `black green red` | Fixed colors (**one** color with `--no-ams`, default `white`) |
| `--random-colors LIST` | off | Random colors from your list. Needs 3 (1 with `--no-ams`) |

Color names: `black` `white` `red` `green` `yellow` `blue` `pink` `orange` `purple`, or `"#RRGGBB"` (quotes needed in PowerShell).

### 🔤 Fonts

| Option | Default | Meaning |
|---|---|---|
| `--font "Family:style=X"` | `Charline:style=Regular` | A font in `fonts/` or **installed** on the system |
| `--random-fonts [FOLDER]` | `fonts` | Random `.ttf`/`.otf` from a folder, no install needed |

### 📏 Size & thickness (mm)

| Option | Default | Meaning |
|---|---|---|
| `--length` | automatic | Total length with ring; text and figure scale together |
| `--text-size` | `12` | Text only (not with `--length`) |
| `--figure-size` | `14` | Figure only (not with `--length`) |
| `--base-height` | `1.6` | Base thickness |
| `--letter-height` | `1.6` | Letter thickness |
| `--figure-height` | `0.4` | Color cap on the figure |

> [!NOTE]
> Use multiples of **0.2** (the layer height).

---

## 🍳 Recipes

```powershell
# 🔁 everyday run
python names_and_icons.py names.txt

# 🖨️ full A1 plate, same random colors on every plate
python names_and_icons.py names.txt --one-plate --random-colors red, green, white, black

# 🐣 A1 mini, one color
python names_and_icons.py names.txt --one-plate --a1-mini --no-ams --colors white

# 🎲 surprise figures
python names_and_icons.py names.txt --random-figures

# 📏 every keychain 75 mm long
python names_and_icons.py names.txt --length 75

# 🎨 choose base, letters, figure
python names_and_icons.py names.txt --colors white black red

# 🔤 random fonts (copy font files into fonts\ first)
python names_and_icons.py names.txt --random-fonts

# 💪 sturdier base
python names_and_icons.py names.txt --base-height 2.2
```

---

## 📂 What you get

```text
output/
├── individuals/            one folder per name (only the ones that changed are rebuilt)
│   ├── Saavi\              Saavi.3mf + base/letras/figura .stl + .scad + llaveros.json
│   └── Mateo\
├── plates\                 one folder per --one-plate run, always rebuilt
│   └── plates_20261214_143656\   plate_1.3mf, plate_2.3mf…
└── backup\                 old copies of individuals that were replaced
    └── 20261214_143701\   Mateo\ (the previous version)
```

### 🔁 Only what changed is rebuilt

Each run compares every name with its last version (figure, colors, font, sizes, heights, and the figure's drawing). Then:

| Printed as | Meaning | What happens |
|---|---|---|
| `KEEP Luis [cat] unchanged` | Nothing changed | Individual is not touched |
| `CHANGED Luis [dog] figure cat -> dog` | Something changed | Old copy moved to `backup`, new one built |
| `… 1 new` | Name not built before | Built |

- **Plates** are rebuilt on every `--one-plate` run, from the individuals.
- **Changing a name** (Ana → Anna) creates a new folder. The old `Ana` folder stays in `individuals`; delete it yourself if you don't want it.
- **`--force`** rebuilds everything, even unchanged names.
- **Random options** (`--random-figures`, `--random-colors`, `--random-fonts`) change the choice on each run, so those names are rebuilt. Use `--seed 1` or fixed names to keep them.

> [!WARNING]
> Files from older runs (`output\Saavi_heart\`, `plates_…` directly in `output`) are not used by the new layout. Move them into `individuals` or `plates` if you still need them.

---

## 📟 Reading the console output

```diff
+ OK  Saavi  [heart]  68 x 21 x 3.6 mm  base=black, letters=green, figure=red
+ Plate 1: 22 keychains  …\plate_1.3mf
- FAILED Saavi: ...
```

| Message | What to do |
|---|---|
| `the base … is in several parts` | Open the `.3mf` and check for loose pieces; try another font |
| `the figure … is only 9 mm` | Raise `--length` or set a bigger size |
| `is not a multiple of the 0.2 mm layer` | Use 0.4, 0.6, 0.8… |
| `too big for the plate` / `does not fit` | Lower `--length` |
| `Unknown figure` | Check `--list-figures` |

---

### 🛑 Input check

Everything is checked **before** anything is generated. If something is misspelled (figure, color, option, missing `:` or comma), you get **all** the mistakes at once, with line numbers for `.txt` files, plus the list of valid figures.

```diff
- Nothing was generated. Please fix:
-   x 'Saavi:hart': unknown figure 'hart'. Did you mean 'heart'?
```

---

## ✅ First test plan

- [ ] **1.** `python names_and_icons.py "Saavi:heart"` → print one, check thickness and ring
- [ ] **2.** `python names_and_icons.py "Saavi:korean_heart, Saavi:cat" --one-plate` → check that fine lines print
- [ ] **3.** `python names_and_icons.py names.txt --one-plate --a1-mini --no-ams` → mini, one color
- [ ] **4.** `python names_and_icons.py names.txt --length 75` → measure it with a ruler

Before each print: check the color preview, map colors to AMS slots, and use a clean plate and nozzle. Keep the **prime tower** on.

---

## 🩺 Troubleshooting

| Problem | Why | Fix |
|---|---|---|
| Font looks different | `--font` not installed or misspelled (no error is shown) | Check the name in OpenSCAD: **Help → Font List** |
| `No .ttf or .otf files` | `fonts\` is empty | Copy font files there |
| Muddy colors | Purge amounts are estimates | Bambu Studio → **Flushing volumes** → recalculate |
| `OpenSCAD not found` | Not installed / not found | `python openscad/check_openscad.py`, or set `OPENSCAD` to its path |
| PLA blob on nozzle | Often a part came loose | Wash the plate, watch the first layer |

> [!TIP]
> **Two or three colors without AMS:** slice, then right-click the layer slider at **1.8 mm** → **Add Pause**, and again at **3.4 mm**. Swap filament at each pause (default heights only).

---

## 🧩 Adding a new figure

1. Create `figures\my_figure.scad`. Draw inside a box from **-0.5 to 0.5**:

```openscad
// My figure
module silueta_u() circle(d = 1);            // full shape (letter color)
module tapa_u() difference() {               // colored cap
    silueta_u();
    capsula([-0.2, 0], [0.2, 0], 0.06);      // lines: at least 0.05 wide
}
```

2. Use it: `python names_and_icons.py "Saavi:my_figure"`

Helpers: `capsula(a, b, width)` draws a rounded bar, `borde(gap)` draws a separation line around a shape.
