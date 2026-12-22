# Figure library

Outlines seen from above, for keychains where the word is the figure. All drawn from scratch for this repo.

The script finds every file here by itself: `python names_as_figures.py "Saavi:capybara"`. `heart`, `star` and `letter` are built into the script.

![figures](figures_preview.png)

| Theme | Figures |
|---|---|
| Superheroes | `hero_mask` `hero_shield` `lightning` `comic_burst` |
| Flowers and nature | `daisy` `tulip` `rainbow` `cactus` `mushroom` `cherries` |
| Animals | `ladybug` `butterfly` `axolotl` `capybara` `dinosaur` `octopus` `paw` |
| Princess and sweet | `bow` `crown` `cupcake` `mermaid_tail` |
| Long ones (70 mm) | `caterpillar` `worm` `guitar` `microphone` `pencil` |
| Chess | `chess_pawn` `chess_rook` `chess_knight` |
| Fun | `ghost` |

## Add a figure

Copy any `.scad`, rename it (lowercase, `_` for spaces) and draw inside `drawing()`. Open it in OpenSCAD to see it. Each file has:

- `figure()`: the 2D outline, longest side 46 mm, centered on 0,0. Draw it upright: the script turns it so the word runs along the widest part.
- `ring_at()`: `[x, y, angle]`, where the ring goes and which way it points.

Tips: one single piece, nothing thinner than 2.5 mm, and at least one long, fairly even side, because the word is read there. Avoid parts that stick out a lot. Only the outline counts: eyes or inner lines would be hidden by the letters.

`_shapes.scad` has the brushes (`dot`, `oval`, `limb`, `both`, `soft`). Files starting with `_` are not figures.
