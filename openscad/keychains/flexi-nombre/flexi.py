#!/usr/bin/env python3
"""flexi.py - convierte una palabra en un llavero flexi (articulado) de 2 colores.

Crea STL por color y un .3mf para Bambu Studio. Se imprime armado, plano y sin soportes.

Uso:
  python3 flexi.py Saavi                              estilo "teclas" con su union
  python3 flexi.py Saavi --style oruga                otro estilo
  python3 flexi.py Saavi --style burbuja --joint aro  cualquier estilo con cualquier union
  python3 flexi.py Saavi --style all                  los 5 estilos, un .3mf cada uno
  python3 flexi.py Saavi --joint all                  un estilo con las 5 uniones
  python3 flexi.py "Saavi, Mateo, Ana Sofia"          varios nombres (un espacio = corazon)
  python3 flexi.py --test                             placa de prueba para comparar uniones
  python3 flexi.py --list                             estilos, uniones y colores

Estilos:  teclas  burbuja  oruga  dragon  letras  (y ficha, el liso de las pruebas)
Uniones:  perno  cadena  rotula  bisagra  aro
Necesita: Python 3 y OpenSCAD (variable OPENSCAD si no lo encuentra). Nada mas.
"""
import argparse, json, os, re, shutil, struct, subprocess, sys, tempfile, unicodedata, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parent
LIB, FONTS = ROOT / "lib", ROOT / "fonts"
COLORS = {"black": "#000000", "white": "#FFFFFF", "red": "#C52C18", "green": "#18C241",
          "yellow": "#F4EE2A", "blue": "#0A2989", "pink": "#F55A74", "orange": "#FF6A13",
          "purple": "#5E43B7", "teal": "#1FA7A0", "gray": "#8A8F98"}

# fuente, colores (cuerpo, letra), union, alto del cuerpo, alto del relieve, alto y ancho maximo de
# letra, medio ancho del cuerpo (None = segun la letra), separacion, redondeo de la letra
STYLES = {
    "teclas":  dict(font="Hack-Bold.ttf", colors=("white", "black"), joint="cadena", hb=11.0, ht=1.0,
                    gh=8.6, gw=9.2, hw=8.0, gap=1.3, round=0.0, about="teclas de teclado, letra en relieve"),
    "burbuja": dict(font="URWGothic-Demi.otf", colors=("red", "white"), joint="perno", hb=7.2, ht=1.4,
                    gh=13.0, gw=None, hw=None, gap=0.9, round=0.35, about="contorno inflado alrededor de cada letra"),
    "oruga":   dict(font="tuffy_bold.ttf", colors=("green", "black"), joint="rotula", hb=7.2, ht=1.2,
                    gh=9.0, gw=9.4, hw=8.5, gap=0.8, round=0.2, about="oruga con cara, antenas y patitas"),
    "dragon":  dict(font="URWBookman-Demi.otf", colors=("black", "red"), joint="aro", hb=7.2, ht=1.2,
                    gh=9.0, gw=10.0, hw=8.0, gap=1.3, round=0.0, about="dragon con cabeza, cresta y cola"),
    "letras":  dict(font="NotoSansDisplay-Bold.ttf", colors=("green", "white"), joint="bisagra", hb=7.2, ht=2.4,
                    gh=16.0, gw=None, hw=None, gap=1.2, round=0.0, about="letras macizas, dos colores por altura"),
    "ficha":   dict(font="tuffy_bold.ttf", colors=("white", "black"), joint="perno", hb=7.2, ht=0.8,
                    gh=9.0, gw=9.6, hw=8.0, gap=1.3, round=0.0, about="bloque liso, para comparar uniones"),
}
MAIN_STYLES = [s for s in STYLES if s != "ficha"]
# alto, retiro hembra, retiro macho, largo minimo entre pivotes (igual que datos() en flexi.scad)
JOINTS = {
    "perno":   (7.2, lambda c: 1.0, lambda c: 4.8, 14.2, "pasador vertical: gira de lado, plano"),
    "cadena":  (7.2, lambda c: 3.8, lambda c: 3.8, 11.6, "eslabones cruzados: suelta, hacia todos lados"),
    "rotula":  (6.0, lambda c: 4.4, lambda c: 6.0 + c, 14.4, "bola en casquillo: de lado, arriba y torsion"),
    "bisagra": (7.2, lambda c: 4.2 + c, lambda c: 4.2 + c, 12.8, "conos horizontales: se enrolla hacia arriba/abajo"),
    "aro":     (7.2, lambda c: 4.2 + c, lambda c: 4.2 + c, 12.8, "anillo en barra: arriba/abajo y un poco de lado"),
}
MARGIN, GAP, TOWER = 5, 5, 55
OPENSCAD_PATHS = [
    r"C:\Program Files\OpenSCAD\openscad.com", r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
    "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD", "/opt/homebrew/bin/openscad",
    "/usr/local/bin/openscad", "/usr/bin/openscad", "/snap/bin/openscad"]


def find_openscad():
    for p in (os.environ.get("OPENSCAD"), shutil.which("openscad.com"), shutil.which("openscad"), *OPENSCAD_PATHS):
        if p and os.path.isfile(p):
            return p
    sys.exit("No encuentro OpenSCAD. Instalalo o pon su ruta en la variable OPENSCAD.")


def openscad(scad, out, *defs):
    cmd = [find_openscad(), "-o", str(out)]
    for d in defs:
        cmd += ["-D", d]
    r = subprocess.run(cmd + [str(scad)], capture_output=True, text=True, errors="replace")
    if r.returncode or not Path(out).is_file():
        raise RuntimeError(f"OpenSCAD fallo ({' '.join(defs)}):\n{r.stderr[-1500:]}")


def scad(v):
    if v is None:
        return "undef"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(scad(x) for x in v) + "]"
    return f"{v:.4f}".rstrip("0").rstrip(".")


def font_name(path):
    """'Familia:style=Estilo', leido de la tabla 'name' de un .ttf/.otf."""
    data = path.read_bytes()
    for i in range(struct.unpack(">H", data[4:6])[0]):
        tag, _, offset, _ = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
        if tag != b"name":
            continue
        _, count, strings = struct.unpack(">HHH", data[offset:offset + 6])
        found = {}
        for j in range(count):
            plat, _, lang, nid, length, start = struct.unpack(">6H", data[offset + 6 + 12 * j:offset + 18 + 12 * j])
            if nid in (1, 2) and (plat, lang) in ((3, 0x409), (1, 0)):
                raw = data[offset + strings + start:offset + strings + start + length]
                found.setdefault((nid, plat), raw.decode("utf-16-be" if plat == 3 else "mac_roman"))
        family = found.get((1, 3)) or found.get((1, 1))
        if family:
            return f"{family}:style={found.get((2, 3)) or found.get((2, 1)) or 'Regular'}"
    raise ValueError(f"No pude leer el nombre de la fuente {path.name}")


def font_setup(font):
    """Devuelve (linea 'use', nombre) para un archivo o para una fuente instalada."""
    for p in (FONTS / font, Path(font).expanduser()):
        if p.is_file():
            return f"use <{p.resolve().as_posix()}>\n", font_name(p)
    return "", font


_glyphs = {}


def glyph_box(use, font, char, tmp):
    """Caja (x0, y0, x1, y1) de una letra a tamano 10."""
    key = (font, char)
    if key not in _glyphs:
        stem = f"g{abs(hash(key)):x}"
        src, svg = tmp / f"{stem}.scad", tmp / f"{stem}.svg"
        src.write_text(f'{use}text({scad(char)}, size=10, font={scad(font)}, $fn=32);', encoding="utf-8")
        try:
            openscad(src, svg)
        except RuntimeError:
            raise SystemExit(f'La fuente "{font}" no tiene la letra "{char}". Prueba otra con --font.')
        data = " ".join(re.findall(r'\sd="([^"]*)"', svg.read_text(), re.S))
        pts = [(float(x), -float(y)) for x, y in re.findall(r"(-?[\d.]+(?:e-?\d+)?),(-?[\d.]+(?:e-?\d+)?)", data)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        _glyphs[key] = (min(xs), min(ys), max(xs), max(ys))
    return _glyphs[key]


def layout(word, style, joint, use, font, clearance, tmp, two_rings=False):
    """Mide cada letra y coloca los eslabones y pivotes sobre el eje X."""
    st = STYLES[style]
    hj, sl, sr, lmin, _ = JOINTS[joint]
    sl, sr = sl(clearance), sr(clearance)
    roof = st["hb"] - hj - clearance >= 1.6                    # la union queda bajo techo
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda c: glyph_box(use, font, c, tmp), sorted(set(re.sub(r"[\s♥★]", "", word)) | {"H"})))
    cap = glyph_box(use, font, "H", tmp)[3]
    links = []
    for ch in word:
        kind = "corazon" if ch in " ♥" else "estrella" if ch == "★" else "letra"
        s, dx, dy, w = 1.0, 0.0, 0.0, st["gh"]
        accent = False
        if kind == "letra":
            x0, y0, x1, y1 = glyph_box(use, font, ch, tmp)
            s = st["gh"] / cap
            if st["gw"]:
                s = min(s, st["gw"] / (x1 - x0), st["gh"] * 1.1 / (y1 - y0))
                dy = -s * (y0 + y1) / 2
            else:
                dy = -st["gh"] / 2
            dx, w = -s * (x0 + x1) / 2, s * (x1 - x0)
            accent = len(unicodedata.normalize("NFD", ch)) > 1 or ch in "ij!?¡¿:;="
        edge = 2.4 if style == "burbuja" else 0
        hw = st["hw"] or w / 2 + edge
        links.append(dict(kind=kind, ch=ch, s=s, dx=dx, dy=dy, hw=hw, margin=hw - w / 2, ring=0, accent=accent))
    extra = dict(ch="", s=1, dx=0, dy=0, margin=3.5, ring=0, accent=False)
    if style == "oruga":
        links.insert(0, dict(extra, kind="cabeza", hw=10.0, ring=-1))
    elif style == "dragon":
        links.insert(0, dict(extra, kind="cabeza", hw=11.0))
        links.append(dict(extra, kind="cola", hw=7.0, ring=1))
    else:
        links[0]["ring"] = -1
    if two_rings:
        links[-1]["ring"] = 1
    x = 0.0
    for i, k in enumerate(links):
        k["left"] = k["right"] = None
        if i:
            # la letra no debe quedar volando sobre el hueco de la union
            gl = max(st["gap"], 0 if roof or joint == "perno" else sl + 0.2 - links[i - 1]["margin"])
            gr = max(st["gap"], 0 if roof else sr + 0.2 - k["margin"])
            p = links[i - 1]
            pivot = p["x"] + p["hw"] + gl
            if p["left"] is not None and pivot - p["left"] < lmin:      # letra angosta (I, 1): alarga
                short = lmin - (pivot - p["left"])
                p["x"] += short / 2
                pivot += short
            p["right"] = k["left"] = pivot
            k["x"] = pivot + gr + k["hw"]
        else:
            k["x"] = x
    return [[k["kind"], k["ch"], k["s"], k["dx"], k["dy"], k["x"], k["hw"], k["left"], k["right"],
             k["ring"], k["accent"]] for k in links]


def scad_source(word, style, joint, use, font, clearance, colors, links):
    st = STYLES[style]
    head = {"JOINT": joint, "STYLE": style, "FONT": font, "CLEARANCE": clearance, "HB": st["hb"], "HT": st["ht"],
            "ROUND": st["round"], "GLYPH": st["gh"], "COLOR1": colors[0], "COLOR2": colors[1], "LINKS": links}
    return (f"// Llavero flexi: {word} | estilo {style} | union {joint}. Abrelo en OpenSCAD y presiona F5.\n"
            + use + "".join(f"{k} = {scad(v)};\n" for k, v in head.items()) + 'GLIFO = "A";\n\n'
            + (LIB / "flexi.scad").read_text(encoding="utf-8"))


def read_stl(path):
    index, verts, tris, tri = {}, [], [], []
    for m in re.finditer(r"vertex (\S+) (\S+) (\S+)", path.read_text()):
        key = tuple(float(v) for v in m.groups())
        if key not in index:
            index[key] = len(verts)
            verts.append(key)
        tri.append(index[key])
        if len(tri) == 3:
            tris.append(tuple(tri))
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


def merge(meshes):
    verts, tris = [], []
    for v, t in meshes:
        n = len(verts)
        verts += v
        tris += [(a + n, b + n, c + n) for a, b, c in t]
    return verts, tris


def write_stl(path, mesh):
    verts, tris = mesh
    with open(path, "wb") as f:
        f.write(b"flexi.py".ljust(80) + struct.pack("<I", len(tris)))
        for t in tris:
            a, b, c = (verts[i] for i in t)
            u, w = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
            n = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            d = sum(x * x for x in n) ** 0.5 or 1
            f.write(struct.pack("<12fH", *(x / d for x in n), *a, *b, *c, 0))


def bounds(meshes):
    vs = [v for m in meshes for v in m[0]]
    return [min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]


def luminance(h):
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return 0.299 * r + 0.587 * g + 0.114 * b


def project_settings(colors, mini_bed):
    """Perfil de Bambu Studio (A1 o A1 mini) para n filamentos, o None si faltan los JSON."""
    try:
        a1 = json.loads((LIB / "project_settings.json").read_text(encoding="utf-8"))      # 3 filamentos
        mini = json.loads((LIB / "a1_mini.json").read_text(encoding="utf-8"))             # 1 filamento
    except OSError:
        return None
    project, n = (mini if mini_bed else a1), len(colors)
    for key, one in mini.items():
        if isinstance(one, list) and one and isinstance(a1.get(key), list) and len(a1[key]) == 3 * len(one):
            project[key] = project[key][:len(one)] * n
    project.update({
        "filament_colour": colors, "filament_multi_colour": colors, "default_filament_colour": [""] * n,
        "flush_volumes_matrix": ["0" if i == j else str(int(280 + max(0, luminance(b) - luminance(a)) * 1.4))
                                 for i, a in enumerate(colors) for j, b in enumerate(colors)],
        "enable_prime_tower": "1", "enable_support": "0",
        "wipe_tower_x": ["8"], "wipe_tower_y": [str((180 if mini_bed else 256) - 45)]})
    return project


def write_3mf(path, items, palette, mini_bed):
    """items: (nombre, [base, letras], [filamento de cada pieza], (x, y) del centro)."""
    ns = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
          'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
          'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')
    head = f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {ns}>\n'
    uid = "5d2e-4b61-a7c4-90f1c3b8e612"
    objects, resources, build, conf, instances = [], [], [], [], []
    for k, (name, meshes, fil, (px, py)) in enumerate(items):
        lo, hi = bounds(meshes)
        mid = [(a + b) / 2 for a, b in zip(lo, hi)]
        comps, parts = [], []
        for n, ((verts, tris), piece) in enumerate(zip(meshes, ("base", "letras")), 1):
            i = 2 * k + n
            v = "".join(f'<vertex x="{x - mid[0]:.5f}" y="{y - mid[1]:.5f}" z="{z - mid[2]:.5f}"/>\n' for x, y, z in verts)
            t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in tris)
            objects.append(f'<object id="{i}" p:UUID="{i:08x}-{uid}" type="model"><mesh><vertices>\n{v}</vertices>'
                           f"<triangles>\n{t}</triangles></mesh></object>\n")
            comps.append(f'<component p:path="/3D/Objects/object_1.model" objectid="{i}" '
                         f'p:UUID="{0x10000 + i:08x}-{uid}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>')
            parts.append(f'<part id="{i}" subtype="normal_part"><metadata key="name" value="{piece}"/>'
                         f'<metadata key="extruder" value="{fil[n - 1]}"/></part>')
        obj = 2 * len(items) + 1 + k
        resources.append(f'<object id="{obj}" p:UUID="{0x20000 + obj:08x}-{uid}" type="model">'
                         f'<components>{"".join(comps)}</components></object>')
        build.append(f'<item objectid="{obj}" p:UUID="{0x30000 + obj:08x}-{uid}" '
                     f'transform="1 0 0 0 1 0 0 0 1 {px:.3f} {py:.3f} {(hi[2] - lo[2]) / 2:.5f}" printable="1"/>')
        conf.append(f'<object id="{obj}"><metadata key="name" value={quoteattr(name)}/>'
                    f'<metadata key="extruder" value="{fil[0]}"/>{"".join(parts)}</object>')
        instances.append(f'<model_instance><metadata key="object_id" value="{obj}"/>'
                         '<metadata key="instance_id" value="0"/></model_instance>')
    main = (head + '<metadata name="Application">BambuStudio-02.09.02.65</metadata>\n'
            '<metadata name="BambuStudio:3mfVersion">1</metadata>\n'
            f'<resources>{"".join(resources)}</resources>\n'
            f'<build p:UUID="6c0de1f2-41aa-4c55-9be0-7d3f2a9c1b04">{"".join(build)}</build></model>')
    config = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>' + "".join(conf) +
              '<plate><metadata key="plater_id" value="1"/>' + "".join(instances) + "</plate></config>")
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
        z.writestr("3D/Objects/object_1.model", head + "<resources>\n" + "".join(objects) + "</resources><build/></model>")
        z.writestr("Metadata/model_settings.config", config)
        settings = project_settings(palette, mini_bed)
        if settings:
            z.writestr("Metadata/project_settings.config", json.dumps(settings, indent=4))


def pack(sizes, bed):
    """Filas en la cama. Devuelve placas: [[(indice, x, y), ...], ...]."""
    plates, placed, x, y, row = [], [], MARGIN, MARGIN, 0
    for i in sorted(range(len(sizes)), key=lambda i: -sizes[i][1]):
        w, h = sizes[i]
        if w > bed - 2 * MARGIN:
            raise SystemExit(f"Un llavero mide {w:.0f} mm y la cama util {bed - 2 * MARGIN} mm: "
                             "usa menos letras, --scale 0.9 o --style burbuja.")
        while True:
            left = TOWER if y + h > bed - TOWER else MARGIN        # esquina de la torre de purga
            x = max(x, left)
            if x + w <= bed - MARGIN and y + h <= bed - MARGIN:
                placed.append((i, x + w / 2, y + h / 2))
                x, row = x + w + GAP, max(row, h)
                break
            if row:
                x, y, row = MARGIN, y + row + GAP, 0
            elif placed:
                plates.append(placed)
                placed, x, y = [], MARGIN, MARGIN
            else:
                raise SystemExit(f"Un llavero de {w:.0f} x {h:.0f} mm no cabe junto a la torre de purga.")
    return plates + [placed]


def preview(folder, items, out):
    """PNG opcional con OpenSCAD; si no hay pantalla, solo se omite."""
    y, lines = 0.0, []
    for stem, colors, h in items:
        for piece, c in zip(("base", "letras"), colors):
            c = "#33363B" if c == "#000000" else "#EDEDE8" if c == "#FFFFFF" else c     # que se distingan
            lines.append(f'color("{c}") translate([0, {-y:.1f}, 0]) import("{stem}-{piece}.stl");')
        y += h + 8
    src = folder / "_preview.scad"
    src.write_text("\n".join(lines), encoding="utf-8")
    try:
        subprocess.run([find_openscad(), "-o", str(out), "--imgsize=1600,1200", "--viewall", "--autocenter",
                        "--camera=0,0,0,35,0,0,0", "--colorscheme=Tomorrow", str(src)], capture_output=True, timeout=300)
    except subprocess.TimeoutExpired:
        pass
    src.unlink()
    return out.is_file()


def color(word):
    word = word.strip().lower()
    if re.fullmatch(r"#[0-9a-f]{6}", word):
        return word.upper()
    if word in COLORS:
        return COLORS[word]
    raise SystemExit(f'Color "{word}" desconocido. Usa #RRGGBB o: {", ".join(COLORS)}')


def slug(s):
    s = unicodedata.normalize("NFKD", s.replace("♥", "corazon").replace("★", "estrella"))
    return re.sub(r"[^A-Za-z0-9]+", "_", s.encode("ascii", "ignore").decode()).strip("_") or "nombre"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="?", help='una palabra, o varias separadas por comas')
    ap.add_argument("--style", default="teclas", choices=[*STYLES, "all"])
    ap.add_argument("--joint", choices=[*JOINTS, "all"], help="si no se pone, la propia del estilo")
    ap.add_argument("--font", help="archivo .ttf/.otf o nombre de una fuente instalada")
    ap.add_argument("--colors", help='cuerpo,letra: "black,yellow" o "#112233,#FFFFFF"')
    ap.add_argument("--clearance", type=float, default=0.4, help="holgura de las uniones en mm (0.4)")
    ap.add_argument("--scale", type=float, default=1.0, help="tamano total; la holgura se conserva")
    ap.add_argument("--keep-case", action="store_true", help="respeta minusculas (si no, todo en mayusculas)")
    ap.add_argument("--a1-mini", action="store_true", help="cama de 180 mm en vez de la A1 de 256 mm")
    ap.add_argument("--out", default="flexi-salida", help="carpeta de salida (./flexi-salida)")
    ap.add_argument("--scad-only", action="store_true", help="solo crea el .scad para verlo en OpenSCAD")
    ap.add_argument("--test", action="store_true", help="placa de prueba: 5 uniones, mismo cuerpo, argolla doble")
    ap.add_argument("--dry-run", action="store_true", help="muestra largo y piezas sin crear nada")
    ap.add_argument("--list", action="store_true", help="lista estilos, uniones y colores")
    a = ap.parse_args(argv)
    if a.list:
        print("Estilos:", *(f"  {n:9}{s['about']} (union {s['joint']})" for n, s in STYLES.items()), sep="\n")
        print("Uniones:", *(f"  {n:9}{j[-1]}" for n, j in JOINTS.items()), sep="\n")
        print("Colores:", ", ".join(COLORS))
        return 0
    if not a.names and not a.test:
        ap.error("falta la palabra (o usa --test)")
    if not 0.2 <= a.clearance <= 0.6:
        ap.error("--clearance va de 0.2 a 0.6 mm")
    if not 0.7 <= a.scale <= 2:
        ap.error("--scale va de 0.7 a 2")
    if a.test:
        jobs = [(w, "ficha", j) for w, j in (("PER", "perno"), ("CAD", "cadena"), ("ROT", "rotula"),
                                             ("BIS", "bisagra"), ("ARO", "aro"))]
    else:
        words = [" ".join(w.split()) for w in a.names.split(",") if w.strip()]
        words = words if a.keep_case else [w.upper() for w in words]
        styles = MAIN_STYLES if a.style == "all" else [a.style]
        jobs = [(w, s, j) for w in words for s in styles
                for j in (JOINTS if a.joint == "all" else [a.joint or STYLES[s]["joint"]])]
        if not jobs:
            ap.error("falta la palabra")

    # La escala agranda todo el modelo; la holgura se compensa para que en la pieza sea la pedida
    clearance = a.clearance / a.scale
    out = Path(a.out).expanduser().resolve()
    bed = 180 if a.a1_mini else 256
    with tempfile.TemporaryDirectory() as t:
        tmp, made = Path(t), []
        for word, style, joint in jobs:
            st = STYLES[style]
            use, font = font_setup(a.font or st["font"])
            colors = [color(c) for c in (a.colors.split(",") if a.colors else st["colors"])]
            if len(colors) != 2:
                ap.error('--colors lleva dos colores: "cuerpo,letra"')
            links = layout(word, style, joint, use, font, clearance, tmp, two_rings=a.test)
            stem = f"{slug(word)}-{style}-{joint}" + (f"-c{a.clearance:g}" if a.clearance != 0.4 else "")
            made.append(dict(word=word, style=style, joint=joint, stem=stem, links=links, colors=colors,
                             zc=st["hb"] * a.scale, src=scad_source(word, style, joint, use, font, clearance, colors, links)))
        for m in made:
            n = m["links"]
            m["length"] = (n[-1][5] + n[-1][6] - n[0][5] + n[0][6] + 9 * (n[0][9] != 0) + 9 * (n[-1][9] > 0)) * a.scale
            if m["length"] > bed - 2 * MARGIN:
                raise SystemExit(f"{m['stem']} mediria unos {m['length']:.0f} mm y la cama util {bed - 2 * MARGIN} mm: "
                                 "usa menos letras, otro estilo o --scale 0.8.")
        if a.dry_run:
            for m in made:
                n, length = m["links"], m["length"]
                print(f"{m['stem']}: {len(n)} eslabones, unos {length:.0f} mm, cambio de color a z = {m['zc']:.1f} mm")
            return 0
        out.mkdir(parents=True, exist_ok=True)
        for m in made:
            (out / f"{m['stem']}.scad").write_text(m["src"], encoding="utf-8")
        if a.scad_only:
            print(*(out / f"{m['stem']}.scad" for m in made), sep="\n")
            return 0

        def render(task):
            m, piece, i = task
            stl = tmp / f"{m['stem']}-{piece}-{i}.stl"
            openscad(out / f"{m['stem']}.scad", stl, f'pieza="{piece}"', f"solo={i}")
            verts, tris = read_stl(stl)
            return [tuple(c * a.scale for c in v) for v in verts], tris
        tasks = [(m, p, i) for m in made for p in ("base", "letras") for i in range(len(m["links"]))]
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool:
            done = list(pool.map(render, tasks))
        bad = 0
        for m in made:
            base = [r for r, k in zip(done, tasks) if k[0] is m and k[1] == "base"]
            top = [r for r, k in zip(done, tasks) if k[0] is m and k[1] == "letras"]
            for i, mesh in enumerate(base):
                if count_parts(mesh) != 1:
                    bad += 1
                    print(f"AVISO {m['stem']}: el eslabon {i + 1} salio en {count_parts(mesh)} pedazos; "
                          "prueba otra fuente o estilo.", file=sys.stderr)
            m["meshes"] = [merge(base), merge(top)]
            for piece, mesh in zip(("base", "letras"), m["meshes"]):
                write_stl(out / f"{m['stem']}-{piece}.stl", mesh)
            lo, hi = bounds(m["meshes"])
            m["size"] = [h - l for l, h in zip(lo, hi)]
            print(f"{m['stem']}: {m['size'][0]:.0f} x {m['size'][1]:.0f} x {m['size'][2]:.1f} mm, "
                  f"{len(m['links'])} eslabones, cambio de color a z = {m['zc']:.1f} mm")

    title = "prueba-uniones" if a.test else made[0]["stem"] if len(made) == 1 else f"{slug(made[0]['word'])}-placa"
    # Con los mismos colores van juntos en una placa: un solo cambio de filamento. Con colores
    # distintos, un .3mf por llavero: juntos cambiarian de filamento en cada capa.
    if len({tuple(m["colors"]) for m in made}) == 1:
        groups = [(title if n == 1 else f"{title}-{n}", plate)
                  for n, plate in enumerate(pack([m["size"][:2] for m in made], bed), 1)]
    else:
        pack([m["size"][:2] for m in made], bed)                         # solo revisa que quepan
        groups = [(m["stem"], [(i, bed / 2, bed / 2)]) for i, m in enumerate(made)]
    for name, plate in groups:
        palette = made[plate[0][0]]["colors"]
        path = out / f"{name}.3mf"
        write_3mf(path, [(made[i]["stem"], made[i]["meshes"], [1, 2], (x, y)) for i, x, y in plate], palette, a.a1_mini)
        print(f"-> {path}")
    if preview(out, [(m["stem"], m["colors"], m["size"][1]) for m in made], out / f"{title}.png"):
        print(f"-> {out / (title + '.png')}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
