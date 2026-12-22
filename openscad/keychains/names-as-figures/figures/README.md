# Figure library

Outlines seen from above, for keychains where the word is the figure. All drawn from scratch for this repo.

The script finds every file here by itself: `python names_as_figures.py "Saavi:capybara"`. `heart`, `star` and `letter` are built into the script.

![figures](figures_preview.png)

| Theme | Figures |
|---|---|
| Animals | `axolotl` `capybara` `dinosaur` `octopus` `butterfly` `paw` |
| Nature | `cactus` `mushroom` `cherries` |
| Fun | `ghost` |

## Add a figure

Copy any `.scad`, rename it (lowercase, `_` for spaces) and draw inside `drawing()`. Open it in OpenSCAD to see it. Each file has:

- `figure()`: the 2D outline, 46 mm wide and centered on 0,0.
- `ring_at()`: `[x, y, angle]`, where the ring goes and which way it points.

Tips: one single piece, nothing thinner than 2.5 mm, and wide shapes, so the word has room. Only the outline counts: eyes or inner lines would be hidden by the letters.

`_shapes.scad` has the brushes (`dot`, `oval`, `limb`, `both`, `soft`). Files starting with `_` are not figures.
