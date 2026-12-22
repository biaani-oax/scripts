# names-as-figures

Keychains where the word **is** the figure: from above you see a heart (or star, or the first letter), from the front you read the word.

```sh
python names_as_figures.py Saavi
```

1. Writes `output/SAAVI_heart/SAAVI_heart.scad` and opens it in OpenSCAD.
2. Look at it, close OpenSCAD.
3. Answer `Y` and it writes `SAAVI_heart.3mf`, a Bambu Studio project with printer and filaments set. Slice and print.

If you edit the values in that `.scad` and save before closing, the export uses your changes. On macOS/Linux type `python3`.
Setup is the same as the rest of the repo: `pip install -r requirements.txt` and `python openscad/check_openscad.py`.

## Options

| I want... | Type |
|---|---|
| Another figure | `"Saavi:capybara, Mateo:letter"` (`letter` = first letter of the word) |
| To see all the figures | `--list-figures`, or the picture in [figures/](figures/README.md) |
| A surprise | `--random-figures` |
| Many keychains in one print | `"Saavi:paw, Mateo:ghost" --one-plate` |
| The chain already attached | `--chain 40` (mm, rounded to whole links) |
| No ring | `--no-ring` |
| The word on another side | `--read-from bottom` (`top`, `left`, `right`). By default it goes along the widest part |
| A bigger one, for long names | `--size 60` |
| Base and letters in different colors | `--colors white red` |
| Another font | `--font "DejaVu Serif:style=Bold"` or `--font my_font.ttf` |
| Lowercase | `--keep-case` |
| A1 mini | `--a1-mini` |
| Straight to Bambu Studio, no preview | `--bambu` |
| Only the `.scad` | `--no-view` |
| Export a `.scad` I edited | `python names_as_figures.py output/SAAVI_heart/SAAVI_heart.scad --bambu` |

You can also open `names_as_figures.scad` by itself and play with the Customizer (Window > Customizer).
For accents and exact centering use the Python script, which measures the word.

## Good to know

- **Font:** URW Bookman Demi. Of five fonts tried with 20 names it left the least material hanging in the air, and its J does not go below the line. On Windows/macOS see [fonts/README.md](fonts/README.md).
- **Supports:** the script checks the keychain layer by layer and turns supports on in the project only when a letter would start in mid-air (`--supports on|off` to decide yourself).
- **Accents and dots:** they get a small post underneath so they do not float.
- **Chain:** drawn from scratch for this script, prints in place, first link fused to the figure.
- Uses `../names-and-icons` for the Bambu Studio profiles, so keep both folders.

## From another script

```python
import sys
sys.path.insert(0, "<repo>/openscad/keychains/names-as-figures")
import names_as_figures
code = names_as_figures.main(["Saavi", "--bambu", "--out", "my_output"])   # 0 = all done
```
