"""
encaje_nombres.py - place names (editable text) on laser-cut ornament templates.

For every name it copies the template (sphere, ...) and puts the name on it.
The output SVG has three layers:
  * nombres (editable)  - template + live text, hidden; adjust here if needed
  * unido (para cortar) - the same, already Ctrl + "+" (one cutting path per name)
  * avisos (borrar)     - magenta circles around pieces that would fall off

Rules (v2):
  * Sides: the thick stroke of the first and last letter crosses the inner
    circle, so the circle line falls near the inner edge of that stroke.
    Thin tails/swashes are ignored for this and may stick out of the sphere.
  * Top: every hanging piece (string + star/moon) is lengthened until it sinks
    into the letters below it.
  * Bottom: every rising piece (tree, house) is raised until it sinks into the
    letters above it. Holes inside a piece (house windows) move with it.

Usage (any Python 3.9+ with numpy + Pillow: pip install -r requirements.txt):
    python encaje_nombres.py -f nombres.txt
    python encaje_nombres.py Tony Erika "Luis Octavio"
    python encaje_nombres.py "Luis/Octavio"          # "/" forces a line break
    python encaje_nombres.py -f nombres.txt --debug  # also writes a PNG preview
"""
import argparse
import copy
import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

try:
    import numpy as np
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit('Needs numpy and Pillow: run "pip install -r requirements.txt" '
             '(or use Inkscape\'s bundled Python on Windows).')

SVG = 'http://www.w3.org/2000/svg'
INK = 'http://www.inkscape.org/namespaces/inkscape'
SODI = 'http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd'
ET.register_namespace('', SVG)
ET.register_namespace('inkscape', INK)
ET.register_namespace('sodipodi', SODI)

HERE = os.path.dirname(os.path.abspath(__file__))

# Geometry of each template, in the template's own user units (viewBox).
#   centro      : centre of the inner opening
#   radio_int   : radius of the inner opening (its arcs use this radius)
#   radio_ext   : outer edge of the ring (only used for warnings)
#   dy          : vertical shift of the text centre (negative = up)
#   dy_2lineas  : same, for names on two lines
#   semilla     : a point that is solid material in the template (for the
#                 loose-piece check), away from holes
PLANTILLAS = {
    'Encaje_01_esfera_12cm.svg': dict(centro=(50.0, 56.6), radio_int=36.9,
                                      radio_ext=42.9, dy=4.0, dy_2lineas=0.0, semilla=(8.1, 56.6)),
}

FONT_DEFAULT = 'Hello Autumn'
LINE_HEIGHT = 0.80          # in em, for two-line names
REF_SIZE = 10.0             # font size used for the measuring render
PX_MEASURE = 16             # px per unit, measuring render (at REF_SIZE)
PX_FINAL = 10               # px per unit, render of the placed names
CELL = 110.0                # spacing of the measuring grid


# Where Inkscape usually lives when it is not on PATH (Windows, macOS, Linux).
INKSCAPE_CANDIDATES = (
    r'C:\Program Files\Inkscape\bin\inkscape.exe',
    r'C:\Program Files (x86)\Inkscape\bin\inkscape.exe',
    '/Applications/Inkscape.app/Contents/MacOS/inkscape',
    os.path.expanduser('~/Applications/Inkscape.app/Contents/MacOS/inkscape'),
    '/usr/bin/inkscape',
    '/usr/local/bin/inkscape',
)


def inkscape_candidates():
    """INKSCAPE env var first, then PATH, then the usual install folders."""
    import shutil
    seen = []
    for c in (os.environ.get('INKSCAPE'), shutil.which('inkscape')) + INKSCAPE_CANDIDATES:
        if c and c not in seen and (os.path.isfile(c) or c == 'inkscape'):
            seen.append(c)
    return seen


def find_inkscape():
    for c in inkscape_candidates():
        try:
            subprocess.run([c, '--version'], capture_output=True, check=True, timeout=120)
            return c
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            pass
    sys.exit('Inkscape not found. Run "python inkscape/check_inkscape.py" (from the repo root) to see how to install it '
             'or put it on PATH (or set the INKSCAPE environment variable to its full path).')


# ================================================================ font check
def font_cmap(path):
    """{code point: glyph id} from a TTF/OTF cmap (format 4)."""
    b = open(path, 'rb').read()
    n = struct.unpack('>H', b[4:6])[0]
    off = next(struct.unpack('>I', b[20 + 16 * i:24 + 16 * i])[0]
               for i in range(n) if b[12 + 16 * i:16 + 16 * i] == b'cmap')
    nsub = struct.unpack('>H', b[off + 2:off + 4])[0]
    for i in range(nsub):
        _, _, so = struct.unpack('>HHI', b[off + 4 + 8 * i:off + 12 + 8 * i])
        t = off + so
        if struct.unpack('>H', b[t:t + 2])[0] != 4:
            continue
        sx2 = struct.unpack('>H', b[t + 6:t + 8])[0]
        seg = sx2 // 2
        ends = struct.unpack(f'>{seg}H', b[t + 14:t + 14 + sx2])
        o = t + 16 + sx2
        starts = struct.unpack(f'>{seg}H', b[o:o + sx2]); o += sx2
        deltas = struct.unpack(f'>{seg}h', b[o:o + sx2]); o += sx2
        ro_pos = o
        ranges = struct.unpack(f'>{seg}H', b[o:o + sx2])
        cmap = {}
        for k in range(seg):
            for c in range(starts[k], ends[k] + 1):
                if c == 0xFFFF:
                    continue
                if ranges[k] == 0:
                    g = (c + deltas[k]) & 0xFFFF
                else:
                    p = ro_pos + 2 * k + ranges[k] + 2 * (c - starts[k])
                    g = struct.unpack('>H', b[p:p + 2])[0]
                    g = (g + deltas[k]) & 0xFFFF if g else 0
                cmap[c] = g
        return cmap
    return {}


def check_glyphs(names, font):
    import unicodedata
    for ext in ('otf', 'ttf'):
        # next to the script, or in the repo's fonts/ folder (fonts are not in git: copied by hand)
        p = next((q for q in (os.path.join(HERE, f'{font}.{ext}'),
                              os.path.join(HERE, '..', '..', '..', 'fonts', f'{font}.{ext}'))
                  if os.path.exists(q)), None)
        if not p:
            continue
        cm = font_cmap(p)
        for nm in names:
            for ch in sorted(set(nm) - set('/ ')):
                g = cm.get(ord(ch), 0)
                base = unicodedata.normalize('NFD', ch)[0]
                if g == 0:
                    print(f'  WARNING: "{nm}": {font} has no "{ch}"')
                elif base != ch and cm.get(ord(base)) == g:
                    print(f'  NOTE: "{nm}": {font} draws "{ch}" as a plain "{base}" (no accent)')
        return


# ================================================================ path utils
TOK = re.compile(r'[MLAZHVmlazhv]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?')


def parse_path(d):
    """Absolute M/L/H/V/A/Z only. Returns [{'start':(x,y), 'segs':[...]}];
    seg = ('L', x, y) or ('A', rx, ry, rot, large, sweep, x, y)."""
    toks = TOK.findall(d)
    subs, i, cmd, cur = [], 0, None, (0.0, 0.0)
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            if t.islower() and t not in 'z':
                raise ValueError(f'relative command "{t}" not supported; save the template with absolute coordinates')
            cmd = t.upper(); i += 1
            if cmd == 'Z':
                cur = subs[-1]['start']
                continue
        if cmd == 'M':
            cur = (float(toks[i]), float(toks[i + 1])); i += 2
            subs.append({'start': cur, 'segs': []}); cmd = 'L'
        elif cmd == 'L':
            cur = (float(toks[i]), float(toks[i + 1])); i += 2
            subs[-1]['segs'].append(('L',) + cur)
        elif cmd == 'H':
            cur = (float(toks[i]), cur[1]); i += 1
            subs[-1]['segs'].append(('L',) + cur)
        elif cmd == 'V':
            cur = (cur[0], float(toks[i])); i += 1
            subs[-1]['segs'].append(('L',) + cur)
        elif cmd == 'A':
            v = [float(x) for x in toks[i:i + 7]]; i += 7
            cur = (v[5], v[6])
            subs[-1]['segs'].append(('A', *v))
        else:
            raise ValueError(f'unexpected token {t}')
    return subs


def fmt(v):
    return f'{v:.4f}'.rstrip('0').rstrip('.')


def path_to_d(subs):
    out = []
    for sp in subs:
        out.append(f'M{fmt(sp["start"][0])},{fmt(sp["start"][1])}')
        for s in sp['segs']:
            if s[0] == 'L':
                out.append(f'L{fmt(s[1])},{fmt(s[2])}')
            else:
                out.append(f'A{fmt(s[1])},{fmt(s[2])} {fmt(s[3])} {int(s[4])} {int(s[5])} {fmt(s[6])},{fmt(s[7])}')
        out.append('Z')
    return ' '.join(out)


def arc_pts(p0, rx, ry, phi, fa, fs, p1, n=24):
    """Points along an SVG arc (endpoint parameterisation), excluding p0."""
    x1, y1 = p0; x2, y2 = p1
    if rx == 0 or ry == 0 or (x1 == x2 and y1 == y2):
        return [p1]
    ph = math.radians(phi); c, s = math.cos(ph), math.sin(ph)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = c * dx + s * dy, -s * dx + c * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0.0, num / den)) * (-1 if fa == fs else 1)
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = c * cxp - s * cyp + (x1 + x2) / 2
    cy = s * cxp + c * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    pts = []
    for k in range(1, n + 1):
        t = t1 + dt * k / n
        pts.append((cx + rx * math.cos(t) * c - ry * math.sin(t) * s,
                    cy + rx * math.cos(t) * s + ry * math.sin(t) * c))
    return pts


def seg_polyline(p0, segs):
    pts, cur = [p0], p0
    for s in segs:
        if s[0] == 'L':
            cur = (s[1], s[2]); pts.append(cur)
        else:
            pts += arc_pts(cur, s[1], s[2], s[3], s[4], s[5], (s[6], s[7]))
            cur = (s[6], s[7])
    return pts


def find_features(subs, geo):
    """Pieces of the inner opening outline that stick into the opening.
    Returns (hole_index, [feature]); feature = dict(i0, i1, kind, poly)."""
    r = geo['radio_int']
    hole = next(k for k, sp in enumerate(subs)
                if sum(1 for s in sp['segs'] if s[0] == 'A' and abs(s[1] - r) < 1e-3) >= 3)
    segs = subs[hole]['segs']
    is_circ = [s[0] == 'A' and abs(s[1] - r) < 1e-3 for s in segs]
    ends = [subs[hole]['start']] + [(s[-2], s[-1]) for s in segs]   # ends[k] = point before segs[k]
    feats, k = [], 0
    while k < len(segs):
        if is_circ[k]:
            k += 1
            continue
        i0 = k
        while k < len(segs) and not is_circ[k]:
            k += 1
        i1 = k                                   # segs[i0:i1] form the piece
        poly = seg_polyline(ends[i0], segs[i0:i1])
        cy = sum(p[1] for p in poly) / len(poly)
        feats.append(dict(i0=i0, i1=i1, poly=poly,
                          kind='top' if cy < geo['centro'][1] else 'bottom'))
    return hole, feats


# ================================================================ text
def make_text(lines, size, x, y0, font, tid):
    lh = size * LINE_HEIGHT
    t = ET.Element(f'{{{SVG}}}text', {
        'id': tid, '{http://www.w3.org/XML/1998/namespace}space': 'preserve',
        'x': f'{x:.4f}', 'y': f'{y0:.4f}',
        'style': (f"font-size:{size:.4f}px;line-height:{LINE_HEIGHT};"
                  f"font-family:'{font}';-inkscape-font-specification:'{font}';"
                  "text-align:center;text-anchor:middle;fill:#000000;stroke:none"),
    })
    for i, ln in enumerate(lines):
        ts = ET.SubElement(t, f'{{{SVG}}}tspan', {
            f'{{{SODI}}}role': 'line', 'id': f'{tid}-l{i}',
            'x': f'{x:.4f}', 'y': f'{y0 + i * lh:.4f}'})
        ts.text = ln
    return t


def layouts(name):
    if '/' in name:
        return [[p.strip() for p in name.split('/') if p.strip()]]
    words = name.split()
    out = [[' '.join(words)]]
    if len(words) >= 2:
        best = min(range(1, len(words)),
                   key=lambda k: abs(len(' '.join(words[:k])) - len(' '.join(words[k:]))))
        out.append([' '.join(words[:best]), ' '.join(words[best:])])
    return out


def render_grid(inkscape, items, W, H, px, tmp, tag):
    """items: list of elements already positioned in a W x H canvas. Returns bool ink array."""
    root = ET.Element(f'{{{SVG}}}svg', {'width': f'{W}', 'height': f'{H}', 'viewBox': f'0 0 {W} {H}'})
    for e in items:
        root.append(e)
    svgp, pngp = os.path.join(tmp, f'{tag}.svg'), os.path.join(tmp, f'{tag}.png')
    ET.ElementTree(root).write(svgp, encoding='utf-8', xml_declaration=True)
    subprocess.run([inkscape, svgp, '--export-type=png', '--export-area-page',
                    f'--export-width={int(round(W * px))}', '--export-background=white',
                    '--export-background-opacity=1', f'--export-filename={pngp}'],
                   capture_output=True, check=True)
    return np.array(Image.open(pngp).convert('L')) < 128


# ================================================================ morphology
def erode(a, k):
    for _ in range(k):
        b = a.copy()
        b[1:, :] &= a[:-1, :]; b[:-1, :] &= a[1:, :]
        b[:, 1:] &= a[:, :-1]; b[:, :-1] &= a[:, 1:]
        b[0, :] = b[-1, :] = False; b[:, 0] = b[:, -1] = False
        a = b
    return a


def dilate(a, k):
    for _ in range(k):
        b = a.copy()
        b[1:, :] |= a[:-1, :]; b[:-1, :] |= a[1:, :]
        b[:, 1:] |= a[:, :-1]; b[:, :-1] |= a[:, 1:]
        a = b
    return a


def body_and_stroke(ink):
    """Thick part of the letters (thin tails removed) and main stroke width in px."""
    area = ink.sum()
    a, h = ink, 0
    while a.sum() > 0.25 * area and h < 200:
        a = erode(a, 1); h += 1
    r = max(1, int(round(0.6 * h)))
    body = dilate(erode(ink, r), r) & ink
    return body, 2 * h


# ================================================================ fitting
def _side_profile(body, side, sw_px):
    """Outermost body pixel of each row of the end letter on one side.
    The end letter = body pixels within ~4 stroke widths of the extreme."""
    ys, xs = np.nonzero(body)
    if side == 'L':
        lim = xs.min() + 4 * sw_px
        m = xs <= lim
    else:
        lim = xs.max() - 4 * sw_px
        m = xs >= lim
    ys, xs = ys[m], xs[m]
    rows = {}
    for y, x in zip(ys, xs):
        if y not in rows or (x < rows[y] if side == 'L' else x > rows[y]):
            rows[y] = x
    r = np.array(sorted(rows.items()), dtype=float)
    return np.c_[r[:, 1] + 0.5, r[:, 0] + 0.5] / PX_MEASURE     # (x, y) per row


def fit(ink_cell, geo, k_side, cover, cover_l=0.0):
    """ink_cell: bool image of one candidate at REF_SIZE (PX_MEASURE px/unit).
    Smallest scale where, on both sides, the end letter crosses the inner
    circle by k_side stroke widths, and the last letter also crosses it in at
    least `cover` of its rows (cover_l for the first letter; 0 = off, because
    tall capitals would make the name huge).
    Returns (s, tx, ty, bc, stroke_units) where final = (tx,ty) + (p - bc) * s."""
    body, sw_px = body_and_stroke(ink_cell)
    if not body.any():
        body = ink_cell
    ys, xs = np.nonzero(body)
    P = np.c_[xs + 0.5, ys + 0.5] / PX_MEASURE
    bc = (P.min(0) + P.max(0)) / 2
    L = _side_profile(body, 'L', sw_px) - bc
    R = _side_profile(body, 'R', sw_px) - bc
    (cx, cy), ri = geo['centro'], geo['radio_int']
    ty = cy + geo['dy']
    sw = sw_px / PX_MEASURE

    def score(pts, s, tx, cov):
        dist = np.hypot(tx + pts[:, 0] * s - cx, ty + pts[:, 1] * s - cy) - ri
        sc = dist.max() / (k_side * sw * s)
        return min(sc, (dist >= 0).mean() / cov) if cov > 0 else sc

    def balanced(s):
        lo, hi = cx - 25, cx + 25
        for _ in range(40):
            tx = (lo + hi) / 2
            if score(L, s, tx, cover_l) > score(R, s, tx, cover):
                lo = tx
            else:
                hi = tx
        tx = (lo + hi) / 2
        return tx, min(score(L, s, tx, cover_l), score(R, s, tx, cover))

    lo, hi = 0.05, 50.0
    for _ in range(40):
        s = (lo + hi) / 2
        tx, p = balanced(s)
        if p < 1.0:
            lo = s
        else:
            hi = s
    s = hi
    tx, _ = balanced(s)
    return s, tx, ty, bc, sw * s


# ================================================================ main
def load_template(path):
    t = ET.parse(path).getroot()
    vb = [float(v) for v in t.get('viewBox').replace(',', ' ').split()]
    w = t.get('width', '')
    mmpu = float(w[:-2]) / vb[2] if w.endswith('mm') else 0.2645833
    shapes = [e for e in t if e.tag.split('}')[1] in ('path', 'g', 'circle', 'rect',
                                                     'ellipse', 'polygon', 'polyline')]
    return shapes, vb, mmpu


def main(argv=None):
    """Runs it. argv: arguments as on the command line (None = sys.argv). Returns 0 if all went well."""
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('nombres', nargs='*', help='names ("/" forces a line break)')
    ap.add_argument('-f', '--archivo', help='text file, one name per line')
    ap.add_argument('-p', '--plantilla', default='Encaje_01_esfera_12cm.svg')
    ap.add_argument('-o', '--salida', default='encaje_nombres_salida.svg')
    ap.add_argument('--fuente', default=FONT_DEFAULT)
    ap.add_argument('--columnas', type=int, default=4)
    ap.add_argument('--dy', type=float, help='vertical shift of the text (negative = up)')
    ap.add_argument('--lados', type=float, default=0.9,
                    help='how far the end strokes cross the inner circle, in stroke widths (default 0.9)')
    ap.add_argument('--cobertura', type=float, default=0.45,
                    help='share of the end letter\'s height that must cross the inner circle (default 0.45)')
    ap.add_argument('--hundir-arboles', type=float, default=1.5,
                    help='how deep tree tops sink into the letters, in stroke widths (default 1.5)')
    ap.add_argument('--hundir', type=float, default=0.6,
                    help='how deep stars/moon/chimney sink into the letters, in stroke widths (default 0.6)')
    ap.add_argument('--desliz', type=float, default=4.0,
                    help='how far a star/moon may slide sideways to sit better on the letters (default 4)')
    ap.add_argument('--sin-union', action='store_true',
                    help='skip the automatic Ctrl + "+" (no "unido" layer; faster)')
    ap.add_argument('--sin-piezas', action='store_true', help='do not move stars/trees')
    ap.add_argument('--debug', action='store_true', help='also write a PNG preview next to the output')
    import encaje_tableros
    ap.add_argument('--optimizar-espacio', '--optimize-space', dest='optimizar', action='store_true',
                    help='after the union, nest the pieces (mirrored) onto boards: one layer per board')
    encaje_tableros.add_args(ap)
    a = ap.parse_args(argv)

    names = list(a.nombres)
    if a.archivo:
        with open(a.archivo, encoding='utf-8-sig') as fh:   # -sig: ignore a Windows BOM
            names += [ln.strip() for ln in fh if ln.strip() and not ln.startswith('#')]
    if not names:
        ap.error('no names given')

    # template: as given / in the current folder, else next to this script
    tpl_path = os.path.abspath(a.plantilla)
    if not os.path.exists(tpl_path):
        tpl_path = os.path.join(HERE, a.plantilla)
    if not os.path.exists(tpl_path):
        sys.exit(f'Template not found: {a.plantilla}')
    if os.path.basename(tpl_path) not in PLANTILLAS:
        sys.exit(f'No settings for template "{os.path.basename(tpl_path)}": add it to PLANTILLAS in {__file__}')
    geo = dict(PLANTILLAS[os.path.basename(tpl_path)])
    if a.dy is not None:
        geo['dy'] = a.dy
    shapes, vb, mmpu = load_template(tpl_path)
    check_glyphs(names, a.fuente)
    inkscape = find_inkscape()

    cands, owner = [], []
    for i, nm in enumerate(names):
        for lay in layouts(nm):
            cands.append(lay); owner.append(i)

    tmp = tempfile.mkdtemp(prefix='encaje_')
    # ---- pass 1: measure every candidate at REF_SIZE
    cols = 6
    rows = (len(cands) + cols - 1) // cols
    els = [make_text(lay, REF_SIZE, (k % cols) * CELL + CELL / 2, (k // cols) * CELL + CELL / 2,
                     a.fuente, f'm{k}') for k, lay in enumerate(cands)]
    ink = render_grid(inkscape, els, cols * CELL, rows * CELL, PX_MEASURE, tmp, 'measure')
    cpx = int(CELL * PX_MEASURE)

    best = {}
    for k, (lay, i) in enumerate(zip(cands, owner)):
        x0, y0 = (k % cols) * cpx, (k // cols) * cpx
        cell = ink[y0:y0 + cpx, x0:x0 + cpx]
        if not cell.any():
            continue
        g2 = dict(geo, dy=geo.get('dy_2lineas', geo['dy'])) if len(lay) > 1 else geo
        s, tx, ty, bc, sw = fit(cell, g2, a.lados, a.cobertura)
        # text anchor was at the cell centre -> final anchor position
        ax = tx + (CELL / 2 - bc[0]) * s
        ay = ty + (CELL / 2 - bc[1]) * s
        if i not in best or s > best[i][0]:
            best[i] = (s, ax, ay, lay, sw)

    # ---- pass 2: render the placed names in template coordinates
    gcols = min(a.columnas, len(names))
    grows = (len(names) + gcols - 1) // gcols
    gap = 5.0
    cw, ch = vb[2] + gap, vb[3] + gap
    els = []
    for i, nm in enumerate(names):
        if i in best:
            s, ax, ay, lay, sw = best[i]
            g = ET.Element(f'{{{SVG}}}g', {'transform': f'translate({(i % gcols) * cw - vb[0]},{(i // gcols) * ch - vb[1]})'})
            g.append(make_text(lay, REF_SIZE * s, ax, ay, a.fuente, f'f{i}'))
            els.append(g)
    W, H = gcols * cw - gap, grows * ch - gap
    ink2 = render_grid(inkscape, els, W, H, PX_FINAL, tmp, 'final')

    # ---- build output
    root = ET.Element(f'{{{SVG}}}svg', {
        'width': f'{W * mmpu:.3f}mm', 'height': f'{H * mmpu:.3f}mm',
        'viewBox': f'0 0 {W:.3f} {H:.3f}', 'version': '1.1'})
    layer = ET.SubElement(root, f'{{{SVG}}}g', {
        'id': 'capa-nombres', f'{{{INK}}}groupmode': 'layer', f'{{{INK}}}label': 'nombres'})
    avisos = ET.SubElement(root, f'{{{SVG}}}g', {
        'id': 'capa-avisos', f'{{{INK}}}groupmode': 'layer', f'{{{INK}}}label': 'avisos (borrar)'})
    base_path = next((e for e in shapes if e.tag.endswith('path')), None)
    total = 0

    for i, nm in enumerate(names):
        label = nm.replace('/', ' ')
        slug = ''.join(c if c.isalnum() else '_' for c in label).strip('_')
        ox, oy = (i % gcols) * cw - vb[0], (i // gcols) * ch - vb[1]
        g = ET.SubElement(layer, f'{{{SVG}}}g', {
            'id': f'g-{slug}-{i}', f'{{{INK}}}label': label,
            'transform': f'translate({ox:.3f},{oy:.3f})'})
        if i not in best:
            print(f'  WARNING: "{nm}" rendered no ink, skipped')
            continue
        s, ax, ay, lay, sw = best[i]

        # name ink in template coordinates
        px0, py0 = int(round(((i % gcols) * cw) * PX_FINAL)), int(round(((i // gcols) * ch) * PX_FINAL))
        sub = ink2[py0:py0 + int(vb[3] * PX_FINAL), px0:px0 + int(vb[2] * PX_FINAL)]

        islands, msgs = [], []
        for sh in shapes:
            e = copy.deepcopy(sh)
            e.set('id', f'{e.get("id", "forma")}-{slug}-{i}')
            if sh is base_path:
                d, islands, msgs = arrange(e.get('d'), sub, geo, vb, sw * a.hundir, not a.sin_piezas,
                                           dict(desliz=a.desliz, sep=7.0, arboles=sw * a.hundir_arboles))
                e.set('d', d)
            g.append(e)
        g.append(make_text(lay, REF_SIZE * s, ax, ay, a.fuente, f'texto-{slug}-{i}'))
        print(f'  {label:<18} {" / ".join(lay):<20} size {REF_SIZE * s:5.1f}  ' + '  '.join(msgs))
        for (x, y, r) in islands:
            ET.SubElement(avisos, f'{{{SVG}}}circle', {
                'cx': f'{ox + x:.2f}', 'cy': f'{oy + y:.2f}', 'r': f'{max(r + 1.5, 3):.2f}',
                'style': 'fill:none;stroke:#ff00ff;stroke-width:0.6'})
        if islands:
            total += len(islands)
            print(f'      LOOSE: {len(islands)} piece(s) not attached -> magenta circle(s)')
    print('  All pieces attached.' if not total else f'  {total} loose piece(s) in total, see layer "avisos".')

    out = os.path.abspath(a.salida)          # relative to the folder you run it from
    if a.debug:   # preview as it will look after the union: solid black + magenta warnings
        prev = copy.deepcopy(root)
        for e in prev.iter():
            if e.tag.endswith('path'):
                e.set('style', 'fill:#000000;fill-rule:evenodd;stroke:none')
                for k in ('fill', 'stroke', 'stroke-width'):
                    e.attrib.pop(k, None)
        pv = os.path.join(tmp, 'preview.svg')
        ET.ElementTree(prev).write(pv, encoding='utf-8', xml_declaration=True)
        png = os.path.splitext(out)[0] + '.png'
        subprocess.run([inkscape, pv, '--export-type=png', '--export-width=2400',
                        '--export-background=white', f'--export-filename={png}'], capture_output=True)
        print(f'Preview {png}')

    if a.sin_union:
        ET.ElementTree(root).write(out, encoding='utf-8', xml_declaration=True)
    else:
        add_union_layer(root, layer, inkscape, tmp, out, cut_style(base_path))
    print(f'Saved {out}')

    if a.optimizar:
        if a.sin_union:
            print('  --optimizar-espacio needs the union: run it without --sin-union.')
        else:
            if not encaje_tableros.nest(out, inkscape, encaje_tableros.parse_board(a.tablero), a.separacion,
                                 a.margen, a.paso_angulo, a.encoger_max, debug=a.debug):
                return 1
    return 0


# ================================================================ union layer
def cut_style(path_el):
    """Style of the template's cutting line, as a style string."""
    st = dict(kv.split(':', 1) for kv in (path_el.get('style') or '').split(';') if ':' in kv)
    for k in ('fill', 'stroke', 'stroke-width', 'fill-rule'):
        if path_el.get(k):
            st[k] = path_el.get(k)
    st.setdefault('fill', 'none')
    st.setdefault('stroke', '#ff0000')
    st.setdefault('stroke-width', '0.0833')
    return ';'.join(f'{k}:{v}' for k, v in st.items())


def add_union_layer(root, layer, inkscape, tmp, out, style):
    """Copy every name group into a 'unido' layer and let Inkscape do the
    Ctrl + "+" (text to path + union) on each copy. The editable layer is kept, hidden."""
    unido = ET.Element(f'{{{SVG}}}g', {
        'id': 'capa-unido', f'{{{INK}}}groupmode': 'layer', f'{{{INK}}}label': 'unido (para cortar)'})
    root.insert(list(root).index(layer) + 1, unido)
    acts = []
    for g in layer:
        gc = copy.deepcopy(g)
        for e in gc.iter():
            if e.get('id'):
                e.set('id', e.get('id') + '-u')
        # inner group: ungrouping it leaves its children selected; the second
        # ungroup splits the text (one path per line) so the union takes all of it
        inner = ET.SubElement(gc, f'{{{SVG}}}g', {'id': gc.get('id') + 'i'})
        for e in [e for e in gc if e is not inner]:
            gc.remove(e); inner.append(e)
        unido.append(gc)
        if any(e.tag.endswith('text') for e in inner):
            acts.append(f'select-by-id:{inner.get("id")};selection-ungroup;object-to-path;'
                        'selection-ungroup;path-union;select-clear')
    layer.set(f'{{{INK}}}label', 'nombres (editable)')
    layer.set('style', 'display:none')
    src = os.path.join(tmp, 'antes_de_unir.svg')
    ET.ElementTree(root).write(src, encoding='utf-8', xml_declaration=True)
    r = subprocess.run([inkscape, src, '--actions=' + ';'.join(acts) +
                        f';export-filename:{out};export-overwrite;export-do'],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(out):
        ET.ElementTree(root).write(out, encoding='utf-8', xml_declaration=True)
        print('  WARNING: Inkscape could not do the union; saved without the "unido" layer.')
        return
    # restore the cutting-line style on the unioned paths, check nothing was left as text
    tree = ET.parse(out)
    lay = next(e for e in tree.getroot().iter() if e.get('id') == 'capa-unido')
    left = 0
    for e in lay.iter():
        t = e.tag.split('}')[1]
        if t == 'path':
            e.set('style', style)
            for k in ('fill', 'stroke', 'stroke-width', 'fill-rule'):
                e.attrib.pop(k, None)
        elif t == 'text':
            left += 1
    if left:
        print(f'  WARNING: {left} name(s) could not be unioned; they are still text in "unido".')
    tree.write(out, encoding='utf-8', xml_declaration=True)


# ================================================================ moving pieces
def _ends(sp):
    return [sp['start']] + [(s[-2], s[-1]) for s in sp['segs']]


def feature_poly(subs, hole, f):
    sp = subs[hole]
    return seg_polyline(_ends(sp)[f['i0']], sp['segs'][f['i0']:f['i1']])


def _set_end(seg, x, y):
    s = list(seg); s[-2], s[-1] = x, y
    return tuple(s)


def hshift(subs, hole, f, dx, geo):
    """Slide a hanging piece sideways; its two ends slide along the circle."""
    segs = subs[hole]['segs']
    (cx, cy), r = geo['centro'], geo['radio_int']

    def on_circle(x):
        return x, cy - math.sqrt(max(0.0, r * r - (x - cx) ** 2))
    for k in range(f['i0'], f['i1'] - 1):
        segs[k] = _set_end(segs[k], segs[k][-2] + dx, segs[k][-1])
    k = f['i1'] - 1                                   # ends on the circle
    segs[k] = _set_end(segs[k], *on_circle(segs[k][-2] + dx))
    if f['i0'] == 0:
        sp = subs[hole]; sp['start'] = on_circle(sp['start'][0] + dx)
    else:
        k = f['i0'] - 1                               # circle arc arriving at the piece
        segs[k] = _set_end(segs[k], *on_circle(segs[k][-2] + dx))


def vshift(subs, hole, f, d, extra_holes):
    """Move the inner points of a piece vertically by d (its two ends stay on the circle)."""
    segs = subs[hole]['segs']
    for k in range(f['i0'], f['i1'] - 1):
        segs[k] = _set_end(segs[k], segs[k][-2], segs[k][-1] + d)
    for h in extra_holes:
        sp = subs[h]
        sp['start'] = (sp['start'][0], sp['start'][1] + d)
        sp['segs'] = [_set_end(s, s[-2], s[-1] + d) for s in sp['segs']]


def holes_inside(subs, hole, poly):
    xs = [p[0] for p in poly]; ys = [p[1] for p in poly]
    out = []
    for h, sp in enumerate(subs):
        if h != hole and all(min(xs) < x < max(xs) and min(ys) < y < max(ys)
                             for x, y in seg_polyline(sp['start'], sp['segs'])):
            out.append(h)
    return out


def poly_mask(poly, shape, vb):
    m = Image.new('1', (shape[1], shape[0]), 0)
    ImageDraw.Draw(m).polygon([((x - vb[0]) * PX_FINAL, (y - vb[1]) * PX_FINAL) for x, y in poly], fill=1)
    return np.array(m, dtype=bool)


def vgap(poly, kind, ink, vb):
    """Pixels the piece must travel to touch the letters (None if nothing in its way)."""
    mask = poly_mask(poly, ink.shape, vb)
    best = None
    for c in np.nonzero(mask.any(0))[0]:
        col = np.nonzero(mask[:, c])[0]
        ic = np.nonzero(ink[:, c])[0]
        if kind == 'top':
            nxt = ic[ic > col.max()]
            gap = nxt.min() - col.max() if len(nxt) else None
        else:
            nxt = ic[ic < col.min()]
            gap = col.min() - nxt.max() if len(nxt) else None
        if gap is not None:
            best = gap if best is None else min(best, gap)
    return best


def _interior(subs, hole, f):
    """Indices k of segs whose END point is an inner point of the piece."""
    return list(range(f['i0'], f['i1'] - 1))


def _poly_with(subs, hole, f, newpts):
    """Polyline of the piece with some inner points replaced {k: (x, y)}."""
    s2 = copy.deepcopy(subs)
    segs = s2[hole]['segs']
    for k, (x, y) in newpts.items():
        segs[k] = _set_end(segs[k], x, y)
    return feature_poly(s2, hole, f), s2


def _mask_px(poly, shape, vb):
    m = poly_mask(poly, shape, vb)
    ys, xs = np.nonzero(m)
    return ys, xs


def _hits(ys, xs, ink, d):
    """Ink pixels under the mask pixels moved d px down (d<0: up)."""
    yy = ys + d
    ok = (yy >= 0) & (yy < ink.shape[0])
    return int(ink[yy[ok], xs[ok]].sum())


def place_top(subs, hole, f, ink, geo, vb, sink, dx_fixed, target, others, opts):
    """Hanging piece (string + star/moon). Tries sideways shifts and keeps the one
    where the head sits best on the letters. Returns (dx, d) applied to subs."""
    segs = subs[hole]['segs']
    inner = _interior(subs, hole, f)
    head_top = segs[inner[0]][-1]                    # where the string meets the head
    px = PX_FINAL
    if dx_fixed is not None:
        cands = [dx_fixed]
    else:
        step = 0.5
        n = int(opts['desliz'] / step)
        cands = [k * step for k in range(-n, n + 1)]
    sx0 = (_ends(subs[hole])[f['i0']][0] + _ends(subs[hole])[f['i1']][0]) / 2
    best = None
    for dx in cands:
        if any(abs(sx0 + dx - o) < opts['sep'] for o in others):
            continue
        poly = [(x + dx, y) for x, y in feature_poly(subs, hole, f)]
        ys, xs = _mask_px(poly, ink.shape, vb)
        hm = ys >= head_top * px
        hy, hx = ys[hm], xs[hm]
        if len(hy) == 0:
            continue
        head_h = hy.max() - hy.min() + 1
        if target is not None:
            d = int(round((target - max(p[1] for p in poly)) * px))
            sc = 0
        else:
            dc = next((d for d in range(0, int(45 * px)) if _hits(ys, xs, ink, d)), None)
            if dc is None:
                continue
            want = 0.3 * len(hy)
            d = dc + int(sink * px)
            cap = dc + max(int(sink * px), int(0.6 * head_h))
            while d < cap and _hits(hy, hx, ink, d) < want:
                d += 1
            sc = _hits(hy, hx, ink, d) - 2 * abs(dx) * px     # area, small penalty for sliding
        if best is None or sc > best[0]:
            best = (sc, dx, d)
    if best is None:
        return None
    _, dx, d = best
    if dx:
        hshift(subs, hole, f, dx, geo)
    vshift(subs, hole, f, d / px, [])
    return dx, d / px


def place_tree(subs, hole, f, ink, geo, vb, sink):
    """Stretch a tree upwards (all its layers) until its top sinks into the letters."""
    segs = subs[hole]['segs']
    inner = _interior(subs, hole, f)
    pts = {k: (segs[k][-2], segs[k][-1]) for k in inner}
    base = max(y for _, y in pts.values())
    tip = min(y for _, y in pts.values())
    h = base - tip
    if h <= 0:
        return None
    top_lim = geo['centro'][1] - geo['radio_int'] + 2

    def scaled(k):
        return {j: (x, base - (base - y) * k) for j, (x, y) in pts.items()}

    def touches(k):
        poly, _ = _poly_with(subs, hole, f, scaled(k))
        ys, xs = _mask_px(poly, ink.shape, vb)
        return _hits(ys, xs, ink, 0) > 0
    kmax = (base - top_lim) / h
    if kmax <= 1 or not touches(kmax):
        return None
    lo, hi = 1.0, kmax
    if not touches(1.0):
        for _ in range(30):
            m = (lo + hi) / 2
            lo, hi = (lo, m) if touches(m) else (m, hi)
    else:
        hi = 1.0
    # grow past first contact by `sink`, in small steps, but never let the tip
    # come out through the top of a thin letter
    tx = next(x for x, y in pts.values() if y == tip)
    H, W = ink.shape

    def tip_in_ink(k):
        yy = base - (base - tip) * k + 0.3          # just inside the tip
        r, c = int(yy * PX_FINAL), int(tx * PX_FINAL)
        return 0 <= r < H and 0 <= c < W and bool(ink[r, c])
    k, entered = hi, tip_in_ink(hi)
    step = 0.1 / h
    while k + step <= kmax and (k + step - hi) * h <= sink:
        inside = tip_in_ink(k + step)
        if entered and not inside:
            break
        entered = entered or inside
        k += step
    for j, (x, y) in scaled(k).items():
        segs[j] = _set_end(segs[j], x, y)
    return (k - 1) * h


def place_house(subs, hole, f, ink, geo, vb, sink):
    """House stays; only the chimney (highest flat edge) grows up to the letters."""
    segs = subs[hole]['segs']
    inner = _interior(subs, hole, f)
    flat = [(segs[a][-1], a, b) for a, b in zip(inner, inner[1:])
            if abs(segs[a][-1] - segs[b][-1]) < 1e-6]
    if not flat:
        return None
    y0, a, b = min(flat)
    x1, x2 = sorted((segs[a][-2], segs[b][-2]))
    rect = [(x1, y0), (x2, y0), (x2, y0 + 0.3), (x1, y0 + 0.3)]
    gap = vgap(rect, 'bottom', ink, vb)
    if gap is None:
        return None
    d = gap / PX_FINAL + sink
    if d > 45:
        return None
    segs[a] = _set_end(segs[a], segs[a][-2], y0 - d)
    segs[b] = _set_end(segs[b], segs[b][-2], y0 - d)
    return d


def place(subs0, hole, feats, ink, geo, vb, sink, dxs, targets=None, opts=None):
    """dxs: {piece: fixed sideways shift}; targets: {piece: y} where a slid piece's
    tip must end (centre of the loose bit it holds), ignoring other letters.
    Returns (subs, messages, {piece: sideways shift used})."""
    targets = targets or {}
    subs = copy.deepcopy(subs0)
    msgs, used = [], {}
    e0 = _ends(subs0[hole])
    sx = {k: (e0[f['i0']][0] + e0[f['i1']][0]) / 2 for k, f in enumerate(feats)}
    tops = [k for k, f in enumerate(feats) if f['kind'] == 'top']
    # fixed pieces first so the free ones keep away from them
    order = sorted(tops, key=lambda k: (k not in dxs, sx[k]))
    for k in order:
        f = feats[k]
        others = [sx[j] + used[j] for j in used] + [sx[j] + dxs[j] for j in dxs if j != k and j not in used]
        r = place_top(subs, hole, f, ink, geo, vb, sink, dxs.get(k), targets.get(k), others, opts)
        if r is None:
            msgs.append('star:-')
            used[k] = 0.0
        else:
            used[k] = r[0]
            msgs.append(f'star:{r[1]:.0f}' + (f'({r[0]:+.1f})' if r[0] else ''))
    for k, f in enumerate(feats):
        if f['kind'] != 'bottom':
            continue
        poly = feature_poly(subs, hole, f)
        if holes_inside(subs, hole, poly):
            r = place_house(subs, hole, f, ink, geo, vb, sink)
            msgs.append('chimney:' + ('-' if r is None else f'{r:.0f}'))
        else:
            r = place_tree(subs, hole, f, ink, geo, vb, opts.get('arboles', sink))
            msgs.append('tree:' + ('-' if r is None else f'{r:.0f}'))
    return subs, msgs, used


def solid_mask(subs, ink, vb):
    """The piece as it will be after the union: template (even-odd) + letters."""
    acc = np.zeros(ink.shape, dtype=bool)
    for sp in subs:
        acc ^= poly_mask(seg_polyline(sp['start'], sp['segs']), ink.shape, vb)
    return acc | ink


def islands(solid, geo, vb, min_area_units=0.3):
    """Solid regions not connected to the template's ring. Returns [(x, y, r)] in template units."""
    # .copy(): floodfill silently does nothing on an image that shares numpy's buffer
    img = Image.fromarray(np.where(solid, 0, 255).astype(np.uint8)).copy()
    sx, sy = geo['semilla']
    seed = (int((sx - vb[0]) * PX_FINAL), int((sy - vb[1]) * PX_FINAL))
    if img.getpixel(seed) != 0:
        print('  WARNING: loose-piece check skipped, seed point is not solid')
        return []
    ImageDraw.floodfill(img, seed, 128)
    out = []
    while True:
        arr = np.array(img)
        ys, xs = np.nonzero(arr == 0)
        if len(xs) == 0:
            return out
        ImageDraw.floodfill(img, (int(xs[0]), int(ys[0])), 64)
        arr = np.array(img)
        ys, xs = np.nonzero(arr == 64)
        if len(xs) / PX_FINAL ** 2 >= min_area_units:
            x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
            out.append(((x0 + x1) / 2 / PX_FINAL + vb[0], (y0 + y1) / 2 / PX_FINAL + vb[1],
                        max(x1 - x0, y1 - y0) / 2 / PX_FINAL))
        img.paste(32, mask=Image.fromarray(((arr == 64) * 255).astype(np.uint8)))


def arrange(d, ink, geo, vb, sink, move=True, opts=None, max_slide=20.0):
    """Fit the template pieces to the name, then slide hanging pieces sideways
    onto loose bits (i dots...). Returns (d, loose islands, messages)."""
    opts = opts or dict(desliz=4.0, sep=7.0)
    subs0 = parse_path(d)
    hole, feats = find_features(subs0, geo)
    if not move:
        return d, islands(solid_mask(subs0, ink, vb), geo, vb), []
    subs, msgs, used = place(subs0, hole, feats, ink, geo, vb, sink, {}, None, opts)
    isl = islands(solid_mask(subs, ink, vb), geo, vb)
    tops = [k for k, f in enumerate(feats) if f['kind'] == 'top']
    e0 = _ends(subs0[hole])
    dxs, tg = dict(used), {}

    def sx(k, dd):   # x of the string
        f = feats[k]
        return (e0[f['i0']][0] + e0[f['i1']][0]) / 2 + dd.get(k, 0.0)

    slid = []
    progress = True
    while isl and progress:
        progress = False
        for (x, y, r) in isl:
            for k in sorted(tops, key=lambda k: abs(sx(k, dxs) - x)):
                if abs(sx(k, dxs) - x) > max_slide:
                    break
                if k in tg or any(abs(x - sx(j, dxs)) < opts['sep'] for j in tops if j != k):
                    continue
                nd = dict(dxs); nd[k] = x - sx(k, {})
                nt = dict(tg); nt[k] = y + 0.3 * r
                s2, m2, u2 = place(subs0, hole, feats, ink, geo, vb, sink, nd, nt, opts)
                i2 = islands(solid_mask(s2, ink, vb), geo, vb)
                if len(i2) < len(isl):
                    dxs, tg, subs, msgs, isl = u2, nt, s2, m2, i2
                    slid.append(f'{nd[k]:+.0f}')
                    progress = True
                    break
            if progress:
                break
    out = [' '.join(msgs)]
    if slid:
        out.append('| string slid onto loose bit ' + ' '.join(slid))
    return path_to_d(subs), isl, out


if __name__ == '__main__':
    sys.exit(main())
