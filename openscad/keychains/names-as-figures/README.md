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
| Base and letters in different colors | `--colors white red` (1 color change) |
| Base, letters and a last layer on top | `--colors white red yellow` (2 color changes) |
| Each letter in its own color | `--letter-colors red yellow blue` (1 change per letter) |
| Letters between two figures | `--cover` |
| Choose how it lies on the bed | `--position flat`, `front` or `end` |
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
- **Position and supports:** the script measures the supports of each position and uses the one with fewest.
  - `flat`: on its base. Supports, if any, end up inside the letters. The only one for chains and `--colors`.
  - `front`: standing on the word side. The letters grow straight up, and supports, if any, are outside and easy to remove. Skipped when too little would touch the bed (a heart stands on its tip); `--position front` forces it and adds a brim.
  - `end`: standing on one end, one letter after another. Made for `--letter-colors`; needs more supports, fewer with `--cover`.
  - Standing up, the figure loses 0.8 mm on the side that touches the bed, and the ring moves to the top if it was in the way.
  - `--supports on|off` to decide yourself. With `--one-plate`, keychains that need supports go on their own plate.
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
