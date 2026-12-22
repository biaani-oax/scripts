#!/usr/bin/env python3
"""Genera llaveros con nombre: STL por pieza y proyecto .3mf listo para Bambu Studio.

Ejemplos:
  python names_and_icons.py "Saavi:heart, Sofía:cat"
  python names_and_icons.py names.txt
  python names_and_icons.py "Saavi, Mateo" --random-figures
  python names_and_icons.py names.txt --random-colors red, green, white, black
  python names_and_icons.py names.txt --random-fonts
  python names_and_icons.py "Saavi:heart" --length 80
  python names_and_icons.py names.txt --one-plate --random-colors red, green, white, black
  python names_and_icons.py names.txt --one-plate --a1-mini --no-ams --colors white
  python names_and_icons.py --list-figures

Alturas por defecto (mm): base 1.6, letras 1.6, figura 0.4

Desde otro script de Python:
  import sys; sys.path.insert(0, "<repo>/openscad/keychains/names-and-icons")
  import names_and_icons
  code = names_and_icons.main(["Saavi:heart", "--out", "salida"])   # 0 = todo bien
"""
import argparse, datetime, difflib, hashlib, json, os, random, re, shutil, struct, subprocess, sys, unicodedata, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent
FIGURES, LIB = ROOT / "figures", ROOT / "lib"
# Perfiles de Bambu Studio que van dentro del .3mf. Otra carpeta: variable BAMBU_PERFILES
PROFILES = Path(os.environ.get("BAMBU_PERFILES") or LIB)
PROFILE_FILES = ("project_settings.json", "a1_mini.json")
COLORS = {"black": "#000000", "white": "#FFFFFF", "red": "#C52C18", "green": "#18C241",
          "yellow": "#F4EE2A", "blue": "#0A2989", "pink": "#F55A74", "orange": "#FF6A13",
          "purple": "#5E43B7"}
PIECES = ["base", "letras", "figura"]
TEXT_SIZE, FIGURE_SIZE = 12, 14
FIXED_LENGTH = 12        # argolla + márgenes: no cambian con --length
MARGIN, GAP = 5, 4       # orilla de la cama y separación entre llaveros (mm)
TOWER_AREA = 55          # esquina reservada para la torre de purga (mm)


OPENSCAD_PATHS = [
    r"C:\Program Files\OpenSCAD\openscad.com", r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
    "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
    "/Applications/OpenSCAD-Nightly.app/Contents/MacOS/OpenSCAD",
    "/opt/homebrew/bin/openscad", "/usr/local/bin/openscad", "/usr/bin/openscad", "/snap/bin/openscad",
]


def find_openscad():
    """OpenSCAD: variable OPENSCAD, luego el PATH, luego las rutas de instalación típicas."""
    for p in (os.environ.get("OPENSCAD"), shutil.which("openscad.com"), shutil.which("openscad"),
              shutil.which("openscad-nightly"), *OPENSCAD_PATHS):
        if p and os.path.isfile(p):
            return p
    sys.exit("OpenSCAD not found. Run:  python openscad/check_openscad.py  (from the repo root)")


def openscad(scad, out, piece):
    r = subprocess.run([find_openscad(), "-o", str(out), "-D", f'pieza="{piece}"', str(scad)],
                       capture_output=True, text=True, errors="replace")
    if r.returncode or not out.is_file():
        raise RuntimeError(f"OpenSCAD failed on {scad.name} ({piece}):\n{r.stderr}")


def x_range(scad, piece):
    """Extremo izquierdo y derecho (mm) de una forma 2D, leídos de un SVG."""
    svg = scad.with_name(f"_{piece}.svg")
    openscad(scad, svg, piece)
    data = " ".join(re.findall(r'\sd="([^"]*)"', svg.read_text(), re.S))
    xs = [float(x) for x in re.findall(r"(-?[\d.]+(?:e-?\d+)?),", data)]
    svg.unlink()
    if not xs:
        raise RuntimeError(f"Nothing to draw for {piece} in {scad.name}")
    return min(xs), max(xs)


def read_stl(path):
    index, verts, tris, tri = {}, [], [], []
    for x, y, z in re.findall(r"vertex (\S+) (\S+) (\S+)", path.read_text()):
        key = (float(x), float(y), float(z))
        if key not in index:
            index[key] = len(verts)
            verts.append(key)
        tri.append(index[key])
        if len(tri) == 3:
            tris.append(tri)
            tri = []
    return verts, tris


def count_parts(mesh):
    parent = list(range(len(mesh[0])))

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for a, b, c in mesh[1]:
        parent[root(b)] = root(a)
        parent[root(c)] = root(a)
    return len({root(t[0]) for t in mesh[1]})


def font_name(path):
    """'Familia:style=Estilo' leído de la tabla 'name' de un .ttf/.otf."""
    data = path.read_bytes()
    for i in range(struct.unpack(">H", data[4:6])[0]):
        tag, _, offset, _ = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
        if tag != b"name":
            continue
        _, count, strings = struct.unpack(">HHH", data[offset:offset + 6])
        found = {}
        for j in range(count):
            plat, _, lang, nid, length, start = struct.unpack(
                ">6H", data[offset + 6 + 12 * j:offset + 18 + 12 * j])
            if nid in (1, 2) and (plat, lang) in ((3, 0x409), (1, 0)):
                raw = data[offset + strings + start:offset + strings + start + length]
                found.setdefault((nid, plat), raw.decode("utf-16-be" if plat == 3 else "mac_roman"))
        family = found.get((1, 3)) or found.get((1, 1))
        if family:
            style = found.get((2, 3)) or found.get((2, 1)) or "Regular"
            return f"{family}:style={style}"
    raise ValueError(f"Cannot read the font name of {path.name}")


def scad_string(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def luminance(hexcolor):
    r, g, b = (int(hexcolor[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b


def project_settings(args, colors):
    """Perfil de la impresora ajustado al número de filamentos, o None si faltan los JSON."""
    if missing_profiles():
        return None
    a1 = json.loads((PROFILES / "project_settings.json").read_text(encoding="utf-8"))   # 3 filamentos
    mini = json.loads((PROFILES / "a1_mini.json").read_text(encoding="utf-8"))          # 1 filamento
    project = mini if args.a1_mini else a1
    n = len(colors)
    for key, one in mini.items():
        if isinstance(one, list) and one and isinstance(a1.get(key), list) and len(a1[key]) == 3 * len(one):
            project[key] = project[key][:len(one)] * n
    project["filament_colour"] = colors
    project["filament_multi_colour"] = colors
    project["default_filament_colour"] = [""] * n
    # Purga aproximada: más material al pasar de un color oscuro a uno claro
    project["flush_volumes_matrix"] = [
        "0" if i == j else str(int(280 + max(0, luminance(b) - luminance(a)) * 1.4))
        for i, a in enumerate(colors) for j, b in enumerate(colors)]
    project["enable_prime_tower"] = "1" if n > 1 else "0"
    project["wipe_tower_x"] = ["8"]
    project["wipe_tower_y"] = [str(bed_size(args) - 45)]
    project.update(getattr(args, "settings", None) or {})      # ajustes extra de otros scripts (soportes...)
    return project


def missing_profiles():
    return [f for f in PROFILE_FILES if not (PROFILES / f).is_file()]


def bed_size(args):
    return 180 if args.a1_mini else 256


def bounds(meshes):
    lo = [min(v[i] for m in meshes for v in m[0]) for i in range(3)]
    hi = [max(v[i] for m in meshes for v in m[0]) for i in range(3)]
    return lo, hi


def write_3mf(path, items, colors, args):
    """items: lista de (nombre, mallas, (x, y) del centro en la cama).
    args.parts (opcional, para otros scripts): por cada item, lista de (nombre de la pieza, filamento)."""
    ns = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
          'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
          'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" '
          'requiredextensions="p"')
    head = f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {ns}>\n'
    uid = "81cb-4c03-9d28-80fed5dfa1dc"
    objects, resources, build, settings, instances = [], [], [], [], []
    given = getattr(args, "parts", None)
    total, used = sum(len(m) for _, m, _ in items), 0
    for k, (name, meshes, (px, py)) in enumerate(items):
        lo, hi = bounds(meshes)
        mid = [(a + b) / 2 for a, b in zip(lo, hi)]
        comps, parts = [], []
        names = given[k] if given else [(piece, n) for n, piece in enumerate(PIECES[:len(meshes)], 1)]
        for (verts, tris), (piece, filament) in zip(meshes, names):
            used += 1
            i = used
            v = "".join(f'<vertex x="{x - mid[0]:.6f}" y="{y - mid[1]:.6f}" z="{z - mid[2]:.6f}"/>\n'
                        for x, y, z in verts)
            t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in tris)
            objects.append(f'<object id="{i}" p:UUID="{i:08x}-{uid}" type="model">'
                           f"<mesh><vertices>\n{v}</vertices><triangles>\n{t}</triangles></mesh></object>\n")
            comps.append(f'<component p:path="/3D/Objects/object_1.model" objectid="{i}" '
                         f'p:UUID="{0x10000 + i:08x}-{uid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
            extruder = filament if len(colors) > 1 else 1
            parts.append(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{piece}"/>'
                         f'<metadata key="extruder" value="{extruder}"/></part>')
        obj = total + 1 + k
        resources.append(f'<object id="{obj}" p:UUID="{0x20000 + obj:08x}-{uid}" type="model">'
                         f'<components>{"".join(comps)}</components></object>')
        place = f"1 0 0 0 1 0 0 0 1 {px:.3f} {py:.3f} {(hi[2] - lo[2]) / 2:.6f}"
        build.append(f'<item objectid="{obj}" p:UUID="{0x30000 + obj:08x}-{uid}" '
                     f'transform="{place}" printable="1"/>')
        settings.append(f'<object id="{obj}"><metadata key="name" value={quoteattr(name)}/>'
                        f'<metadata key="extruder" value="1"/>{"".join(parts)}</object>')
        instances.append(f'<model_instance><metadata key="object_id" value="{obj}"/>'
                         '<metadata key="instance_id" value="0"/></model_instance>')
    main = (head + '<metadata name="Application">BambuStudio-02.09.02.65</metadata>\n'
            '<metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            f'<resources>{"".join(resources)}</resources>\n'
            f'<build p:UUID="2c7c17d8-22b5-4d84-8835-1976022ea369">{"".join(build)}</build></model>')
    config = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>' + "".join(settings) +
              '<plate><metadata key="plater_id" value="1"/>' + "".join(instances) + '</plate></config>')
    rel = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/'
           'package/2006/relationships"><Relationship Target="{}" Id="rel-1" '
           'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    types = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/'
             '2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-'
             'package.relationships+xml"/><Default Extension="model" ContentType="application/'
             'vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", rel.format("/3D/3dmodel.model"))
        z.writestr("3D/3dmodel.model", main)
        z.writestr("3D/_rels/3dmodel.model.rels", rel.format("/3D/Objects/object_1.model"))
        z.writestr("3D/Objects/object_1.model",
                   head + "<resources>\n" + "".join(objects) + "</resources><build/></model>")
        z.writestr("Metadata/model_settings.config", config)
        settings = project_settings(args, colors)
        if settings is not None:            # sin perfiles: Bambu Studio lo abre como modelo
            z.writestr("Metadata/project_settings.config", json.dumps(settings, indent=4))


def pack(sizes, bed, tower):
    """Acomoda en filas. Devuelve una lista de placas: [(indice, x, y), ...]."""
    plates, placed = [], []
    x = y = MARGIN
    row = 0
    queue = sorted(range(len(sizes)), key=lambda i: -sizes[i][1])
    for i in queue:
        w, h = sizes[i]
        while True:
            left = TOWER_AREA if tower and y + h > bed - TOWER_AREA else MARGIN
            x = max(x, left)
            if x + w <= bed - MARGIN and y + h <= bed - MARGIN:
                placed.append((i, x + w / 2, y + h / 2))
                x, row = x + w + GAP, max(row, h)
                break
            if row:                                   # siguiente fila
                x, y, row = MARGIN, y + row + GAP, 0
            elif placed:                              # siguiente placa
                plates.append(placed)
                placed, x, y = [], MARGIN, MARGIN
            else:
                raise SystemExit(f"A keychain of {w:.0f} x {h:.0f} mm does not fit on the plate.")
    plates.append(placed)
    return plates


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:16]


def describe_changes(old, new):
    labels = {"name": "name", "figure": "figure", "font": "font", "colors": "colors", "length": "length",
              "text_size": "text size", "figure_size": "figure size", "base_height": "base height",
              "letter_height": "letter height", "figure_height": "figure height",
              "figure_file": "figure drawing", "template": "template"}
    parts = []
    for key, label in labels.items():
        if key == "figure_file" and old.get("figure") != new.get("figure"):
            continue                    # ya se dijo que cambió la figura
        if old.get(key) != new.get(key):
            a, b = old.get(key, "-"), new.get(key)
            if key in ("figure_file", "template"):
                parts.append(f"{label} edited")
            else:
                parts.append(f"{label} {a} -> {b}")
    return "; ".join(parts) or "output missing"


def make(job, args):
    name, figure, font, font_file, colors, slug = job
    folder = args.out / "individuals" / slug
    inputs = {
        "name": name, "figure": figure, "font": font, "colors": [c[1] for c in colors],
        "length": args.length, "text_size": args.text_size, "figure_size": args.figure_size,
        "base_height": args.base_height, "letter_height": args.letter_height,
        "figure_height": args.figure_height,
        "figure_file": digest(FIGURES / f"{figure}.scad"), "template": digest(LIB / "llavero.scad"),
    }
    marker = folder / "llaveros.json"
    status = "new"
    if folder.exists():
        old = json.loads(marker.read_text(encoding="utf-8")).get("inputs", {}) if marker.exists() else {}
        if old == inputs and (folder / f"{slug}.3mf").is_file() and not args.force:
            meshes = [read_stl(folder / f"{p}.stl") for p in PIECES]
            print(f"KEEP  {name}  [{figure}]  unchanged")
            return slug, meshes, "kept"
        status = "rebuilt"
        reason = describe_changes(old, inputs)
        shutil.move(str(folder), str(args.backup / slug))
        print(f"CHANGED  {name}  [{figure}]  {reason}  -> old copy in backup")
    folder.mkdir(parents=True, exist_ok=True)
    scad = folder / f"{slug}.scad"
    rel = lambda p: Path(os.path.relpath(p, folder)).as_posix()
    values = {"texto": name, "fuente": font}
    numbers = {"tamano_texto": args.text_size or TEXT_SIZE, "ancho_figura": args.figure_size or FIGURE_SIZE,
               "alto_base": args.base_height, "alto_letras": args.letter_height,
               "extra_figura": args.figure_height}

    def write(extra):
        lines = [f"include <{rel(LIB / 'llavero.scad')}>",
                 f"include <{rel(FIGURES / (figure + '.scad'))}>"]
        if font_file:
            lines.append(f"use <{font_file.as_posix()}>")
        lines += [f"{k} = {scad_string(v)};" for k, v in values.items()]
        lines += [f"{k} = {v};" for k, v in {**numbers, **extra}.items()]
        scad.write_text("\n".join(lines) + "\n", encoding="utf-8")

    stl = {p: folder / f"{p}.stl" for p in PIECES}

    def build_base():
        write({})
        text_left, text_right = x_range(scad, "medir_texto")
        figure_left, _ = x_range(scad, "medir_figura")
        try:
            ring_left, _ = x_range(scad, "medir_argolla")
        except RuntimeError:            # no hay letras a la altura de la argolla
            ring_left = text_left
        ring = ring_left - 2 - 5 / 2
        x = text_right - figure_left + 0.3
        # Acerca la figura hasta que la base salga de una sola pieza
        for shift, shape in [(0, "contorno"), (1, "contorno"), (2, "contorno"), (0, "capsula")]:
            write({"figura_x": round(x - shift, 3), "argolla_x": round(ring, 3),
                   "forma_base": scad_string(shape)})
            openscad(scad, stl["base"], "base")
            mesh = read_stl(stl["base"])
            if count_parts(mesh) == 1:
                break
        else:
            print(f"  warning: the base of '{name}' is in several parts, check it")
        lo, hi = bounds([mesh])
        return hi[0] - lo[0]

    length = build_base()
    if args.length:
        # Texto y figura escalan juntos; argolla y márgenes se quedan igual
        for _ in range(3):
            if abs(length - args.length) <= 0.5:
                break
            factor = (args.length - FIXED_LENGTH) / (length - FIXED_LENGTH)
            numbers["tamano_texto"] = round(numbers["tamano_texto"] * factor, 3)
            numbers["ancho_figura"] = round(numbers["ancho_figura"] * factor, 3)
            length = build_base()
    if numbers["ancho_figura"] < 11:
        print(f"  warning: the figure of '{name}' is only {numbers['ancho_figura']:.0f} mm, fine lines may not print")
    openscad(scad, stl["letras"], "letras")
    openscad(scad, stl["figura"], "figura")
    meshes = [read_stl(stl[p]) for p in PIECES]
    lo, hi = bounds(meshes)
    names = ("base", "letters", "figure") if len(colors) == 3 else ("color",)
    used = ", ".join(f"{p}={c[0]}" for p, c in zip(names, colors))
    print(f"OK  {name}  [{figure}]  {hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} x {hi[2] - lo[2]:.1f} mm  {used}")
    bed = bed_size(args)
    if max(hi[0] - lo[0], hi[1] - lo[1]) > bed - 2 * MARGIN:
        raise RuntimeError("too big for the plate, use a smaller --length")
    project = folder / f"{slug}.3mf"
    write_3mf(project, [(slug, meshes, (bed / 2, bed / 2))], [c[1] for c in colors], args)
    (folder / "llaveros.json").write_text(
        json.dumps({"inputs": inputs, "made": datetime.datetime.now().isoformat(timespec="seconds")},
                   indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"    {project}")
    return slug, meshes, status


def figure_names():
    return sorted(p.stem for p in FIGURES.glob("*.scad"))


def fail(errors):
    """Muestra todos los errores y los nombres válidos. No se genera nada."""
    print("\nNothing was generated. Please fix:\n")
    for e in errors:
        print(f"  x {e}")
    figures = figure_names()
    print(f"\nValid figure names ({len(figures)}):")
    for i in range(0, len(figures), 4):
        print("  " + "".join(f"{f:<18}" for f in figures[i:i + 4]).rstrip())
    sys.exit(2)


def hint(word, valid):
    close = difflib.get_close_matches(word.lower().replace(" ", "_").replace("-", "_"), valid, 1, 0.6)
    return f" Did you mean '{close[0]}'?" if close else ""


def parse_colors(words, option, errors):
    result = []
    for w in re.split(r"[,\s]+", " ".join(words).strip()):
        if not w:
            continue
        if re.fullmatch(r"#[0-9a-fA-F]{6}", w):
            result.append((w, w.upper()))
        elif w.lower() in COLORS:
            result.append((w.lower(), COLORS[w.lower()]))
        else:
            errors.append(f"{option}: unknown color '{w}'.{hint(w, list(COLORS))} "
                          f"Valid: {', '.join(COLORS)} or \"#RRGGBB\"")
    return result


def parse_entries(text, figures, random_figures, errors):
    """Lee 'nombre:figura, ...' (texto o .txt) y anota todo lo que esté mal escrito."""
    chunks = [("", text)]
    if text.lower().endswith(".txt"):
        path = Path(text)
        if not path.is_file() and not path.is_absolute() and (ROOT / path).is_file():
            path = ROOT / path          # no está aquí: usa el de la carpeta del script
            print(f"Using {path}")
        if not path.is_file():
            errors.append(f"File not found: {path}")
            return []
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        chunks = [(f"{path.name} line {n}: ", line) for n, line in enumerate(lines, 1)
                  if not line.lstrip().startswith("#")]
    entries = []
    for where, chunk in chunks:
        for item in chunk.split(","):
            item = item.strip()
            if not item:
                continue
            name, colon, figure = item.partition(":")
            name, figure = name.strip().strip("<>").strip(), figure.strip().strip("<>").strip().lower()
            bad = f"{where}'{item}': "
            words = name.split()
            if not name:
                errors.append(bad + "the name is missing before ':'")
            elif item.count(":") > 1:
                errors.append(bad + "more than one ':'. Is a comma missing between two names?")
            elif re.search(r"[;=|]", item):
                errors.append(bad + "use ':' between name and figure, and ',' between entries")
            elif not colon and re.search(r"\.\w{1,4}$", name):
                errors.append(bad + "looks like a file name, but only .txt files are read")
            elif not colon and len(words) > 1 and words[-1].lower() in figures:
                errors.append(bad + f"missing ':'. Did you mean '{' '.join(words[:-1])}:{words[-1].lower()}'?")
            elif colon and not figure:
                errors.append(bad + "the figure is missing after ':'")
            elif figure and figure not in figures and not random_figures:
                errors.append(bad + f"unknown figure '{figure}'.{hint(figure, figures)}")
            else:
                entries.append((name, figure))
    return entries


def bag(items, rng):
    """Entrega elementos al azar sin repetir hasta usarlos todos."""
    pool = []
    while True:
        if not pool:
            pool = rng.sample(items, len(items))
        yield pool.pop()


class Parser(argparse.ArgumentParser):
    def error(self, message):
        fail([message])


def main(argv=None):
    """Corre el generador. argv: argumentos como en la terminal (None = sys.argv). Devuelve 0 si todo salió bien."""
    ap = Parser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                allow_abbrev=False)
    ap.add_argument("names", nargs="?", help='"Name:figure, Name:figure" or a .txt file')
    ap.add_argument("--random-figures", action="store_true", help="random figure for every name")
    ap.add_argument("--colors", nargs="+", metavar="COLOR",
                    help="BASE LETTERS FIGURE, or one color with --no-ams")
    ap.add_argument("--random-colors", nargs="+", metavar="COLOR",
                    help="random colors from this list (same ones for all with --one-plate)")
    ap.add_argument("--one-plate", action="store_true", help="put all names together on as few plates as possible")
    ap.add_argument("--a1-mini", action="store_true", help="A1 mini profile and 180 mm plate")
    ap.add_argument("--no-ams", action="store_true", help="print everything in a single color")
    ap.add_argument("--font", default="Charline:style=Regular")
    ap.add_argument("--random-fonts", nargs="?", const=ROOT / "fonts", type=Path, metavar="FOLDER")
    ap.add_argument("--length", type=float, metavar="MM",
                    help="total keychain length; text and figure scale to match")
    ap.add_argument("--text-size", type=float, help=f"default {TEXT_SIZE}")
    ap.add_argument("--figure-size", type=float, help=f"default {FIGURE_SIZE}")
    ap.add_argument("--base-height", type=float, default=1.6, help="mm, default 1.6")
    ap.add_argument("--letter-height", type=float, default=1.6, help="mm, default 1.6")
    ap.add_argument("--figure-height", type=float, default=0.4, help="mm, default 0.4")
    ap.add_argument("--out", type=Path, help="default: output folder inside the current folder")
    ap.add_argument("--force", action="store_true", help="rebuild every individual, even if unchanged")
    ap.add_argument("--seed", type=int, help="repeat the same random choices")
    ap.add_argument("--list-figures", action="store_true")
    args, extra = ap.parse_known_args(argv)

    figures = figure_names()
    if args.list_figures:
        print("\n".join(figures))
        return 0

    # ---------- Revisar TODO antes de generar ----------
    errors = []
    for word in extra:
        if word.startswith("-"):
            options = [o for a in ap._actions for o in a.option_strings]
            close = difflib.get_close_matches(word, options, 1, 0.6)
            errors.append(f"unknown option '{word}'." + (f" Did you mean '{close[0]}'?" if close else ""))
        else:
            errors.append(f"unexpected '{word}'. Put all the names inside one pair of quotes")
    if not args.names:
        errors.append("give the names or a .txt file")
    if args.length is not None:
        if args.text_size is not None or args.figure_size is not None:
            errors.append("use --length or --text-size/--figure-size, not both")
        if not args.length >= 30:
            errors.append("--length must be at least 30 mm")
    for flag, value in (("text-size", args.text_size), ("figure-size", args.figure_size)):
        if value is not None and not value > 0:
            errors.append(f"--{flag} must be greater than 0")
    for flag, value in (("base", args.base_height), ("letter", args.letter_height), ("figure", args.figure_height)):
        if not value >= 0.2:
            errors.append(f"--{flag}-height must be at least 0.2")
        elif abs(value / 0.2 - round(value / 0.2)) > 1e-6:
            print(f"warning: --{flag}-height {value} is not a multiple of the 0.2 mm layer")

    fonts = []
    if args.random_fonts:
        for f in sorted(args.random_fonts.resolve().glob("*")):
            if f.suffix.lower() in (".ttf", ".otf"):
                try:
                    fonts.append((font_name(f), f))
                except (ValueError, struct.error):
                    errors.append(f"cannot read the font file {f}")
        if not fonts:
            errors.append(f"--random-fonts: no .ttf or .otf files in {args.random_fonts}")

    # fuentes incluidas en fonts/: se cargan por archivo, así no hace falta instalarlas
    bundled = {}
    for f in sorted((ROOT / "fonts").glob("*")):
        if f.suffix.lower() in (".ttf", ".otf"):
            try:
                bundled[font_name(f)] = f
            except (ValueError, struct.error):
                pass

    count = 1 if args.no_ams else 3
    before = len(errors)
    palette = list(dict((c[1], c) for c in parse_colors(args.random_colors or [], "--random-colors", errors)).values())
    if args.random_colors and len(errors) == before and len(palette) < count:
        errors.append(f"--random-colors needs at least {count} different colors")
    default = ["white"] if args.no_ams else ["black", "green", "red"]
    before = len(errors)
    fixed = parse_colors(args.colors or default, "--colors", errors)
    if len(errors) == before and len(fixed) != count:
        errors.append("--colors needs 1 color with --no-ams, 3 colors otherwise")

    entries = []
    if args.names:
        before = len(errors)
        entries = parse_entries(args.names, figures, args.random_figures, errors)
        if not entries and len(errors) == before:
            errors.append("no names found")
    if errors:
        fail(errors)
    find_openscad()
    for f in missing_profiles():
        print(f"WARNING: {PROFILES / f} is missing: the .3mf files will have no printer profile "
              "(pick printer and filaments in Bambu Studio). See maker/mercaderia/comun/bambu.py")

    args.out = (args.out or Path.cwd() / "output").resolve()
    rng = random.Random(args.seed)
    random_figure = bag(figures, rng)
    random_font = bag(fonts, rng) if fonts else None

    def pick():
        return rng.sample(palette, count) if palette else fixed

    plate_colors = pick() if args.one_plate else None
    jobs, slugs = [], set()
    for name, figure in entries:
        if args.random_figures:
            figure = next(random_figure)
        figure = figure or "heart"
        font, font_file = next(random_font) if random_font else (args.font, bundled.get(args.font))
        colors = plate_colors or pick()
        ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
        base_slug = re.sub(r"[^A-Za-z0-9]+", "_", ascii_name).strip("_") or "llavero"
        slug, n = base_slug, 2
        while slug.lower() in slugs:
            slug, n = f"{base_slug}_{n}", n + 1
        slugs.add(slug.lower())
        jobs.append((name, figure, font, font_file, colors, slug))

    def run(job):
        try:
            return make(job, args)
        except Exception as e:
            print(f"FAILED {job[0]}: {e}")
            return None

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    args.backup = args.out / "backup" / stamp
    (args.out / "individuals").mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        results = list(pool.map(run, jobs))
    done = [r for r in results if r]
    kept = sum(1 for r in done if r[2] == "kept")
    rebuilt = sum(1 for r in done if r[2] == "rebuilt")
    new = sum(1 for r in done if r[2] == "new")
    print(f"\nIndividuals: {new} new, {rebuilt} rebuilt, {kept} kept  ->  {args.out / 'individuals'}")
    if rebuilt:
        print(f"Replaced copies: {args.backup}")
    if args.one_plate and done:
        sizes = []
        for _, meshes, _ in done:
            lo, hi = bounds(meshes)
            sizes.append((hi[0] - lo[0], hi[1] - lo[1]))
        folder = args.out / "plates" / f"plates_{stamp}"
        folder.mkdir(parents=True, exist_ok=True)
        plates = pack(sizes, bed_size(args), tower=count > 1)
        for n, plate in enumerate(plates, 1):
            path = folder / f"plate_{n}.3mf"
            write_3mf(path, [(*done[i][:2], (x, y)) for i, x, y in plate], [c[1] for c in plate_colors], args)
            print(f"Plate {n}: {len(plate)} keychains  {path}")
    print(f"{len(done)} of {len(jobs)} done.")
    return 0 if len(done) == len(jobs) else 1


if __name__ == "__main__":
    sys.exit(main())
