#!/usr/bin/env python3
"""Llaveros palabra + figura: vistos desde arriba son la figura, de frente se lee la palabra.

Ejemplos:
  python names_as_figures.py Saavi                      # corazón: lo abre en OpenSCAD y luego pregunta si exporta
  python names_as_figures.py "Saavi:capybara, Mateo:letter"
  python names_as_figures.py --list-figures
  python names_as_figures.py "Saavi, Mateo, Ana" --random-figures --one-plate      # todos en una placa
  python names_as_figures.py Saavi --chain 40           # cadena de unos 40 mm ya unida
  python names_as_figures.py Saavi --bambu              # sin preguntar: directo al .3mf de Bambu Studio
  python names_as_figures.py Saavi --colors white red   # base y letras de distinto color (AMS)
  python names_as_figures.py output/SAAVI_heart/SAAVI_heart.scad --bambu   # exporta un .scad que editaste

Desde otro script de Python:
  import sys; sys.path.insert(0, "<repo>/openscad/keychains/names-as-figures")
  import names_as_figures
  code = names_as_figures.main(["Saavi", "--bambu", "--out", "salida"])   # 0 = todo bien
"""
import argparse, json, os, random, re, shutil, subprocess, sys, unicodedata
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "names-and-icons"))
import names_and_icons as nai      # de ahí salen OpenSCAD, los perfiles y el .3mf de Bambu Studio

TEMPLATE = ROOT / "names_as_figures.scad"
LIBRARY = ROOT / "figures"         # un .scad por figura; los que empiezan con _ no son figuras
BUILTIN = ["heart", "star", "letter"]
FIGURES = BUILTIN + sorted(p.stem for p in LIBRARY.glob("*.scad") if not p.name.startswith("_"))
FONT = "URW Bookman:style=Demi"
SINK = 0.5                         # igual que sink en el .scad
PX = 10                            # pixeles por mm al medir la palabra
SIZE, LONG_SIZE = 46, 70          # mm de largo de la palabra; el segundo para figuras alargadas
LINK_PITCH, LINK_EXTRA = 8, 5.6    # mm: igual que pitch y (link_l + 0.6 - pitch) en el .scad
MAX_OVERHANG = 2.0                 # mm en el aire que aguanta sin soportes (un puente de 4 mm cuenta como 2)
MAX_ISLAND = 1.0                   # mm2 que pueden empezar sin nada debajo


# ---------- OpenSCAD ----------
def openscad(scad, out, *defines, options=()):
    cmd = [nai.find_openscad(), "-o", str(out), *options]
    for d in defines:
        cmd += ["-D", d]
    r = subprocess.run(cmd + [str(scad)], capture_output=True, text=True, errors="replace")
    if r.returncode or not Path(out).is_file():
        raise RuntimeError(f"OpenSCAD failed on {scad.name}:\n{r.stderr[-1500:]}")
    return r.stderr


def polygons(scad, show, *defines):
    """Contornos 2D (mm, y hacia arriba) de lo que dibuja el .scad con ese 'show'."""
    svg = scad.with_name(f"_{show}.svg")
    try:
        openscad(scad, svg, f'show="{show}"', *defines)
        data = " ".join(re.findall(r'\sd="([^"]*)"', svg.read_text(encoding="utf-8"), re.S))
    finally:
        svg.unlink(missing_ok=True)
    number = r"-?[\d.]+(?:e[-+]?\d+)?"
    loops = [[(float(x), -float(y)) for x, y in re.findall(f"({number}),({number})", loop)]
             for loop in data.split("M") if loop.strip()]
    if not loops:
        raise RuntimeError("the word is empty with this font")
    return loops


def raster(loops, box):
    """Imagen 1 bit: fila 0 = lo más alto."""
    x0, y0, x1, y1 = box
    img = Image.new("1", (round((x1 - x0) * PX) + 1, round((y1 - y0) * PX) + 1))
    for loop in loops:             # par-impar: los huecos de las letras quedan vacíos
        one = Image.new("1", img.size)
        ImageDraw.Draw(one).polygon([((x - x0) * PX, (y1 - y) * PX) for x, y in loop], fill=1)
        img = ImageChops.logical_xor(img, one)
    return img


def rows_of(img):
    """Filas de abajo hacia arriba; cada fila es una lista de tramos [inicio, fin)."""
    w, h = img.size
    data, rows = img.convert("L").tobytes(), []
    for y in range(h - 1, -1, -1):
        line, runs, x = data[y * w:(y + 1) * w], [], 0
        while (x := line.find(b"\xff", x)) >= 0:
            end = line.find(b"\x00", x)
            end = w if end < 0 else end
            runs.append((x, end))
            x = end
        rows.append(runs)
    return rows


# ---------- Medir la palabra ----------
def floating_posts(rows):
    """Piezas que no llegan a la base (puntos, acentos) -> postes [x, z0, z1, ancho] en pixeles."""
    parent = {}

    def root(a):
        while parent[a] != a:
            a = parent[a]
        return a

    for z, runs in enumerate(rows):
        for i, (a, b) in enumerate(runs):
            parent[z, i] = (z, i)
            for j, (c, d) in enumerate(rows[z - 1] if z else []):
                if a < d and c < b:
                    p, q = root((z, i)), root((z - 1, j))
                    parent[max(p, q)] = min(p, q)
    parts = {}
    for z, i in parent:
        parts.setdefault(root((z, i)), []).append((z, *rows[z][i]))
    posts = []
    for (z0, _), runs in sorted(parts.items()):
        if z0 <= 1 or sum(b - a for _, a, b in runs) < 0.1 * PX * PX:
            continue
        left, right = min(r[1] for r in runs), max(r[2] for r in runs)
        width = min(max(1.8 * PX, 0.55 * (right - left)), right - left)
        best = None
        for x in range(int(left + width / 2), int(right - width / 2) + 1):
            bottom = next((z for z, a, b in sorted(runs) if a <= x < b), None)
            if bottom is None:
                continue
            under = next((z for z in range(bottom - 1, -1, -1) if any(a <= x < b for a, b in rows[z])), 0)
            score = (bottom - under) + 0.3 * abs(x - (left + right) / 2)
            if best is None or score < best[0]:
                best = (score, x, under, bottom)
        if best:
            _, x, under, bottom = best
            posts.append((x, max(0, under - 0.6 * PX), bottom + 0.6 * PX, width))
    return posts


def overhangs(rows, outline, x0):
    """Revisa capa por capa la palabra recortada con la figura, como la va a imprimir la máquina.
    Devuelve (mm del punto más lejano a su apoyo, mm2 que empiezan en el aire)."""
    q = 5                          # pixeles por mm en esta revisión (1 pixel = 0.2 mm = 1 capa a 45 grados)
    xs, ys = [p[0] for l in outline for p in l], [p[1] for l in outline for p in l]
    size = (round((max(xs) - min(xs)) * q) + 3, round((max(ys) - min(ys)) * q) + 3)
    shape = Image.new("1", size)
    for loop in outline:
        one = Image.new("1", size)
        ImageDraw.Draw(one).polygon([((x - min(xs)) * q + 1, (max(ys) - y) * q + 1) for x, y in loop], fill=1)
        shape = ImageChops.logical_xor(shape, one)
    shape, empty = shape.convert("L"), Image.new("L", size)
    grow = lambda img: img.filter(ImageFilter.MaxFilter(3))
    below, farthest, island = shape, 0, 0
    for z in range(PX // q // 2, len(rows), PX // q):
        stripes = Image.new("L", size)
        for a, b in rows[z]:
            left, right = (a / PX + x0 - min(xs)) * q + 1, (b / PX + x0 - min(xs)) * q
            if round(right) >= round(left):
                ImageDraw.Draw(stripes).rectangle([round(left), 0, round(right), size[1]], fill=255)
        layer = ImageChops.multiply(shape, stripes)
        held, steps = ImageChops.multiply(layer, grow(below)), 0
        while held != layer:
            wider = ImageChops.multiply(layer, grow(held))
            if wider == held:
                island = max(island, (layer.histogram()[255] - held.histogram()[255]) / q ** 2)
                break
            held, steps = wider, steps + 1
        farthest, below = max(farthest, steps / q), layer
    return farthest, island


def spin(loops, turn):
    c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[turn]
    return [[(x * c - y * s, x * s + y * c) for x, y in l] for l in loops]


def box_of(loops):
    xs, ys = [p[0] for l in loops for p in l], [p[1] for l in loops for p in l]
    return min(xs), min(ys), max(xs), max(ys)


def recess(loops):
    """Qué tan atrás quedan las letras, en promedio: 0 = frente recto, como fracción del ancho."""
    x0, y0, x1, y1 = box_of(loops)
    n, front = 90, []
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        ys = [a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
              for l in loops for a, b in zip(l, l[1:] + l[:1]) if (a[0] <= x) != (b[0] <= x)]
        front.append(min(ys, default=y1) - y0)
    return sum(front) / n / (x1 - x0)


def best_turn(drawn, side):
    """Giro para que la palabra corra por el lado largo y del lado donde la figura es más ancha y pareja."""
    x0, y0, x1, y1 = box_of(drawn)
    w, h = x1 - x0, y1 - y0
    if side != "auto":
        return {"bottom": 0, "right": 270, "top": 180, "left": 90}[side]
    turns = [0, 180] if w > 1.15 * h else [90, 270] if h > 1.15 * w else [0, 180, 90, 270]
    return min(turns, key=lambda t: (round(recess(spin(drawn, t)), 2), turns.index(t)))


def place(scad, values, side):
    """Lee la figura dibujada y calcula turn, fit, anchor y el ancho. Devuelve también el contorno ya girado."""
    drawn = polygons(scad, "drawn")
    # el corazón se queda como el original, con la punta al frente
    turn = 0 if side == "auto" and values["figure"] == "heart" else best_turn(drawn, side)
    turned = spin(drawn, turn)
    x0, y0, x1, y1 = box_of(turned)
    width = values["width"] or (LONG_SIZE if x1 - x0 > 2.2 * (y1 - y0) else SIZE)
    k = width / (x1 - x0)
    dx, dy = -(x0 + x1) / 2 * k, -(y0 + y1) / 2 * k
    outline = [[(x * k + dx, y * k + dy) for x, y in l] for l in turned]
    anchor = top_anchor(drawn) if values["figure"] in ("star", "letter") else []
    return {"width": width, "turn": turn, "fit": [round(k, 5), round(dx, 3), round(dy, 3)], "anchor": anchor}, outline


def measure(scad, width, height, outline):
    """Calcula shift y posts para el .scad y revisa si hacen falta soportes."""
    loops = polygons(scad, "profile", "posts=[]", "shift=[0,0]", "stretch=1")
    xs, zs = [p[0] for l in loops for p in l], [p[1] for l in loops for p in l]
    # renglón donde se apoya la mayoría de las letras: la cola de una Q o una coma se corta en la base,
    # en vez de levantar toda la palabra
    spans = [(min(z for _, z in l), max(z for _, z in l)) for l in loops]
    feet = sorted(lo for lo, hi in spans if hi - lo > 0.5 * (max(zs) - min(zs))) or [min(zs)]
    line = feet[len(feet) // 2]
    line = line if line - min(zs) > 0.6 else min(zs)       # menos que eso es lo redondo de la S o la O
    stretch = (height + SINK) / (max(zs) - line)
    shift = [round(-(min(xs) + max(xs)) / 2, 3), round(-SINK - line * stretch, 3)]
    stretch = round(stretch, 4)
    loops = [[(x + shift[0], z * stretch + shift[1]) for x, z in l] for l in loops]
    box = (-width / 2 - 1, 0, width / 2 + 1, height + 0.5)
    rows = rows_of(raster(loops, box))
    posts = [[round(x / PX + box[0], 2), round(z0 / PX, 2), round(z1 / PX, 2), round(w / PX, 2)]
             for x, z0, z1, w in floating_posts(rows)]
    loops_posts = [[(x - w / 2, a), (x + w / 2, a), (x + w / 2, b), (x - w / 2, b)] for x, a, b, w in posts]
    solid = raster(loops, box)
    for l in loops_posts:
        solid = ImageChops.logical_or(solid, raster([l], box))
    found = {"shift": shift, "stretch": stretch, "posts": posts}
    return found, overhangs(rows_of(solid), outline, box[0])


def top_anchor(outline):
    """Punto de la orilla de arriba donde cuelga la argolla."""
    xs, ys = [p[0] for l in outline for p in l], [p[1] for l in outline for p in l]
    box = (min(xs), min(ys), max(xs), max(ys))
    a, b = rows_of(raster(outline, box))[-PX][-1]          # último trazo, 1 mm abajo de la orilla
    a, b = a / PX + box[0], b / PX + box[0]
    return [round((a + b) / 2 if b - a < 12 else b - 6, 2), round(box[3] - 1, 2)]


# ---------- El .scad de cada llavero ----------
def scad_value(v):
    return nai.scad_string(v) if isinstance(v, str) else json.dumps(v)


def write_scad(path, values, font_file):
    rel = lambda p: Path(os.path.relpath(p, path.parent)).as_posix()
    try:
        folder = rel(ROOT)
    except ValueError:             # Windows: otra unidad de disco
        folder = ROOT.as_posix()
    lines = [f"include <{folder}/{TEMPLATE.name}>"]
    if values["figure"] not in BUILTIN:
        lines += [f"use <{folder}/figures/{values['figure']}.scad>",
                  "module library_figure() figure();", "function library_ring() = ring_at();"]
    if font_file:
        lines.append(f"use <{Path(font_file).as_posix()}>")
    lines += ["", "// Cambia estos valores, guarda y vuelve a correr names_as_figures.py con este archivo"]
    lines += [f"{k} = {scad_value(v)};" for k, v in values.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def read_scad(path):
    """Valores de un .scad generado antes (quizá editado a mano)."""
    text, values = path.read_text(encoding="utf-8"), {}
    for k, v in re.findall(r"^(\w+)\s*=\s*(.+?);", text, re.M):
        try:
            values[k] = json.loads(v)
        except ValueError:
            raise RuntimeError(f"{path.name}: cannot read '{k} = {v}'")
    missing = {"word", "figure", "font", "width", "letter_height", "base_height", "keychain"} - set(values)
    if missing:
        raise RuntimeError(f"{path.name} was not made by this script (missing {', '.join(sorted(missing))})")
    if values["figure"] not in FIGURES:
        raise RuntimeError(f"{path.name}: unknown figure '{values['figure']}'.{nai.hint(values['figure'], FIGURES)}")
    font = re.search(r"^use <(.+\.(?:ttf|otf))>", text, re.M | re.I)
    return values, font and font.group(1)


def prepare(path, values, font_file, side="auto"):
    """Escribe el .scad, mide la palabra y lo vuelve a escribir ya corregido. Devuelve si pide soportes."""
    values = {**values, "shift": [0, 0], "stretch": 1, "posts": [], "anchor": []}
    values.pop("turn", None), values.pop("fit", None)
    write_scad(path, {**values, "width": values["width"] or SIZE}, font_file)
    placed, outline = place(path, values, side)
    values.update(placed)
    write_scad(path, values, font_file)
    measured, (overhang, island) = measure(path, values["width"], values["letter_height"], outline)
    values.update(measured)
    write_scad(path, values, font_file)
    supports = overhang > MAX_OVERHANG or island > MAX_ISLAND
    print(f"OK  {values['word']}  [{values['figure']}]  {values['font']}")
    print(f"    farthest unsupported point {overhang:.1f} mm, starting in mid-air {island:.1f} mm2"
          f" -> {'needs supports' if supports else 'prints without supports'}")
    if values["posts"]:
        print(f"    added {len(values['posts'])} small post(s) so dots/accents do not float")
    if values["width"] / max(1, len(values["word"])) < 6:
        print(f"    warning: {len(values['word'])} characters in {values['width']:g} mm are narrow, try a bigger --size")
    print(f"    {path}")
    return values, supports


# ---------- Bambu Studio ----------
def build(path, values, args):
    """STL de la base y de las letras. Devuelve (nombre, mallas)."""
    folder, slug = path.parent, path.stem
    stl = {p: folder / f"{p}.stl" for p in ("base", "letters")}
    for part, file in stl.items():
        openscad(path, file, f'show="{part}"')
    meshes = [nai.read_stl(f) for f in stl.values()]
    links = values.get("chain_links", 0) - 1 if values["keychain"] == "chain" else 0
    parts = nai.count_parts(meshes[0])
    if parts != 1 + links:
        print(f"    warning: the base came out in {parts} parts instead of {1 + links}, check it in OpenSCAD")
    lo, hi = nai.bounds(meshes)
    if max(hi[0] - lo[0], hi[1] - lo[1]) > bed_size(args) - 10:
        raise RuntimeError("too big for the plate, use a smaller --size or --chain")
    return slug, meshes


def write_project(project, items, supports, args):
    """items: lista de (nombre, mallas, centro en la cama)."""
    on = supports if args.supports == "auto" else args.supports == "on"
    args.settings = {"enable_support": "1" if on else "0"}
    nai.write_3mf(project, items, [c[1] for c in args.colors], args)
    print(f"    Bambu Studio project ({len(items)} keychain{'s' * (len(items) > 1)}, "
          f"supports {'on' if on else 'off'}, {' + '.join(c[0] for c in args.colors)}):\n    {project}")


def bed_size(args):
    return 180 if args.a1_mini else 256


def one_plate(folder, items, supports, args):
    """Todos juntos en las menos placas posibles: un .3mf por placa."""
    sizes = []
    for _, meshes in items:
        lo, hi = nai.bounds(meshes)
        sizes.append((hi[0] - lo[0], hi[1] - lo[1]))
    plates = nai.pack(sizes, bed_size(args), len(args.colors) > 1)
    for n, plate in enumerate(plates, 1):
        write_project(folder / f"plate_{n}.3mf", [(*items[i], (x, y)) for i, x, y in plate],
                      any(supports[i] for i, _, _ in plate), args)


def ask(question):
    try:
        return input(question).strip().lower() in ("", "y", "yes", "s", "si", "sí")
    except EOFError:
        return False


def main(argv=None):
    """argv: argumentos como en la terminal (None = sys.argv). Devuelve 0 si todo salió bien."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("words", nargs="?", default="", help='"Word:figure, Word:figure", or a .scad made by this script')
    ap.add_argument("--figure", choices=FIGURES, default="heart", metavar="FIGURE",
                    help="for words without ':figure' (default heart)")
    ap.add_argument("--random-figures", action="store_true", help="a surprise figure for each word without ':figure'")
    ap.add_argument("--list-figures", action="store_true")
    ap.add_argument("--one-plate", action="store_true",
                    help="all the words together in one Bambu Studio project (does not open OpenSCAD)")
    ap.add_argument("--font", default=FONT, help=f"font name or .ttf/.otf file (default {FONT})")
    ap.add_argument("--weight", type=float, default=3, help="extra letter thickness, %% of letter size (default 3)")
    ap.add_argument("--spacing", type=float, default=1, help="space between letters, 1 = normal")
    ap.add_argument("--keep-case", action="store_true", help="do not turn the word into capitals")
    ap.add_argument("--size", type=float, metavar="MM", help="length of the word side (default 46, or 70 for long figures)")
    ap.add_argument("--read-from", choices=["auto", "bottom", "top", "left", "right"], default="auto",
                    help="side of the figure where the word is read (default: the widest)")
    ap.add_argument("--letter-height", type=float, default=11.6, metavar="MM", help="default 11.6")
    ap.add_argument("--base-height", type=float, default=2, metavar="MM", help="default 2")
    ap.add_argument("--chain", type=float, metavar="MM", help="attached print-in-place chain of about this length")
    ap.add_argument("--no-ring", action="store_true", help="no ring and no chain")
    ap.add_argument("--ring-hole", type=float, default=4.5, metavar="MM", help="default 4.5")
    ap.add_argument("--colors", nargs="+", default=["red"], metavar="COLOR", help="one color, or BASE LETTERS (AMS)")
    ap.add_argument("--supports", choices=["auto", "on", "off"], default="auto")
    ap.add_argument("--a1-mini", action="store_true", help="A1 mini profile and 180 mm plate")
    ap.add_argument("--bambu", action="store_true", help="export the Bambu Studio project without opening OpenSCAD")
    ap.add_argument("--no-view", action="store_true", help="only write the .scad")
    ap.add_argument("--out", type=Path, help="default: output folder inside the current folder")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)      # que los avisos salgan antes de abrir OpenSCAD

    if args.list_figures:
        print("\n".join(FIGURES))
        return 0

    errors = []
    args.colors = nai.parse_colors(args.colors, "--colors", errors)
    if not errors and len(args.colors) not in (1, 2):
        errors.append("--colors needs 1 color, or 2 (base and letters)")
    for flag in ("size", "letter_height", "base_height", "ring_hole", "spacing"):
        if getattr(args, flag) is not None and not getattr(args, flag) > 0:
            errors.append(f"--{flag.replace('_', '-')} must be greater than 0")
    if args.chain is not None and args.no_ring:
        errors.append("use --chain or --no-ring, not both")
    if args.chain is not None and args.chain < 20:
        errors.append("--chain must be at least 20 mm")

    font, font_file = args.font, None
    bundled = [f for d in (ROOT, nai.ROOT) for f in sorted((d / "fonts").glob("*"))
               if f.suffix.lower() in (".ttf", ".otf")]
    if font.lower().endswith((".ttf", ".otf")):
        font_file = Path(font).resolve()
        if font_file.is_file():
            font = nai.font_name(font_file)
        else:
            errors.append(f"font file not found: {font}")
    else:
        for f in bundled:
            try:
                if nai.font_name(f) == font:
                    font_file = f
            except Exception:
                pass
        if not font_file and shutil.which("fc-match"):
            family = font.split(":")[0]
            found = subprocess.run(["fc-match", "-f", "%{family}", font], capture_output=True, text=True).stdout
            if family.lower() not in found.lower():
                errors.append(f"the font '{family}' is not installed (OpenSCAD would use '{found}')")

    jobs, edited = [], args.words.lower().endswith(".scad")
    if edited:
        path = Path(args.words).resolve()
        if path.is_file() and path != TEMPLATE:
            try:
                jobs.append((path, *read_scad(path)))
            except RuntimeError as e:
                errors.append(str(e))
        else:
            errors.append(f"not a keychain .scad made by this script: {path}")
    else:
        out = (args.out or Path.cwd() / "output").resolve()
        surprise = nai.bag([f for f in FIGURES if f != "letter"], random.Random())
        used = set()
        chain_links = max(2, round((args.chain - LINK_EXTRA) / LINK_PITCH)) if args.chain else 6
        for item in filter(None, (i.strip() for i in args.words.split(","))):
            word, _, figure = (s.strip() for s in item.partition(":"))
            figure = figure.lower() or (next(surprise) if args.random_figures else args.figure)
            if not word:
                errors.append(f"'{item}': the word is missing")
            elif figure not in FIGURES:
                errors.append(f"'{item}': unknown figure '{figure}'.{nai.hint(figure, FIGURES)} Valid: {', '.join(FIGURES)}")
            else:
                word = unicodedata.normalize("NFC", word if args.keep_case else word.upper())
                ascii_name = unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode()
                slug = (re.sub(r"[^A-Za-z0-9]+", "_", ascii_name).strip("_") or "word") + "_" + figure
                base, n = slug, 2
                while slug in used:            # la misma palabra y figura dos veces
                    slug, n = f"{base}_{n}", n + 1
                used.add(slug)
                jobs.append((out / slug / f"{slug}.scad", {
                    "word": word, "figure": figure, "font": font, "weight": args.weight, "spacing": args.spacing,
                    "width": args.size, "letter_height": args.letter_height, "base_height": args.base_height,
                    "keychain": "none" if args.no_ring else "chain" if args.chain else "ring",
                    "ring_hole": args.ring_hole, "chain_links": chain_links}, font_file))
        if not jobs and not errors:
            errors.append("no words found")
    if errors:
        for e in errors:
            print(f"  x {e}", file=sys.stderr)
        return 2
    nai.find_openscad()
    if args.chain and not edited:
        print(f"Chain: {chain_links} links, about {chain_links * LINK_PITCH + LINK_EXTRA:.0f} mm")

    failed, plate = 0, []
    for path, values, file in jobs:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            values, supports = prepare(path, values, file, args.read_from)
            if args.no_view:
                continue
            if not args.bambu and not args.one_plate:
                print("    Opening OpenSCAD (F6 = full render). Close it to continue.")
                subprocess.run([nai.find_openscad(), str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if not ask("    Export the Bambu Studio project now? [Y/n] "):
                    print(f'    Later: python names_as_figures.py "{path}" --bambu')
                    continue
                values, supports = prepare(path, *read_scad(path), args.read_from)      # por si lo editaste y guardaste
            slug, meshes = build(path, values, args)
            if args.one_plate:
                plate.append(((slug, meshes), supports))
            else:
                bed = bed_size(args)
                write_project(path.with_suffix(".3mf"), [(slug, meshes, (bed / 2, bed / 2))], supports, args)
        except RuntimeError as e:
            print(f"  x {path.stem}: {e}", file=sys.stderr)
            failed += 1
    if plate:
        one_plate(jobs[0][0].parent.parent, [p[0] for p in plate], [p[1] for p in plate], args)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
