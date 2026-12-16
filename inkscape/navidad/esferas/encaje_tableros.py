"""
encaje_tableros.py - nest laser pieces onto fixed-size boards (MDF sheets).

Used by encaje_nombres.py --optimizar-espacio, but works on its own too:
    encaje_tableros encaje_nombres_salida.svg --tablero 300x200 --encoger-max 6

How it works:
  * Each piece = one group of the "unido (para cortar)" layer (or of every visible
    layer, if that one does not exist). Its footprint is rendered by Inkscape and
    the inside is filled, so nothing is ever placed inside another ornament.
  * Pieces are MIRRORED first (burnt side goes to the back, text reads right).
  * First the plain template shape (the part every piece shares, e.g. sphere +
    hanger) is packed onto one board -> a layout of "slots". Every piece is tried
    at every --paso-angulo degrees, on a 0.5 mm grid (FFT overlap test), keeping
    --separacion mm between pieces and --margen mm from the edge.
  * --encoger-max N lets every piece shrink up to N %: the biggest scale that
    needs the fewest boards wins (all pieces get the same scale).
  * The real pieces (with their tails) are dropped into the slots; a piece whose
    tail does not fit is placed later wherever it fits (empty slots, free strips,
    or a new board).
  * Output: one layer per board ("tablero 1", "tablero 2", ...) written INTO the
    same SVG. The page becomes the board size, only "tablero 1" is visible.
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

SVG = 'http://www.w3.org/2000/svg'
INK = 'http://www.inkscape.org/namespaces/inkscape'
SODI = 'http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd'
ET.register_namespace('', SVG)
ET.register_namespace('inkscape', INK)
ET.register_namespace('sodipodi', SODI)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')

R = 2.0          # nesting grid, px per mm (0.5 mm)
OVERSAMPLE = 2   # footprint render resolution = OVERSAMPLE * R px per mm
PAD = 40.0       # user units of room around each piece in the footprint render
CELL = 220.0     # user units per piece in the footprint render
SLOT_EXTRA = 0.75   # px (0.375 mm) extra room around each slot, for the edge noise between pieces
SCALE_TOL = 0.0025   # precision of the shrink search (0.25 %)
ALT_STEPS = (0, 1, -1, 2, -2, 3, -3)   # rotation tweaks (in angle steps) when a tail blocks a slot


# ---------------------------------------------------------------- reading pieces
def _mm_per_unit(root):
    w = root.get('width', '')
    vb = [float(v) for v in root.get('viewBox').replace(',', ' ').split()]
    if w.endswith('mm'):
        return float(w[:-2]) / vb[2]
    if w.endswith('cm'):
        return float(w[:-2]) * 10 / vb[2]
    return 25.4 / 96 * (float(w.rstrip('px')) / vb[2] if w else 1.0)


def _is_layer(e):
    return e.get(f'{{{INK}}}groupmode') == 'layer'


def _collect_paths(el, chain, out):
    """Paths under el, each with the transforms between the piece group and itself."""
    for c in el:
        t = ' '.join(x for x in chain + [c.get('transform') or ''] if x)
        if c.tag.endswith('path') and c.get('d'):
            out.append((c.get('d'), c.get('style') or '', t))
        elif c.tag.endswith('g'):
            _collect_paths(c, chain + ([c.get('transform')] if c.get('transform') else []), out)


def read_pieces(svg_path):
    """Returns (pieces, mm_per_unit); piece = dict(label, style, paths=[(d, style, transform)])."""
    root = ET.parse(svg_path).getroot()
    layers = [e for e in root if _is_layer(e)]
    unido = next((l for l in layers if l.get('id') == 'capa-unido'), None)
    src = [unido] if unido is not None else [
        l for l in layers if 'display:none' not in (l.get('style') or '')
        and l.get('id') != 'capa-avisos' and not (l.get('id') or '').startswith('tablero-')]
    pieces = []
    for lay in src:
        for g in lay:
            paths = []
            if g.tag.endswith('path') and g.get('d'):
                paths = [(g.get('d'), g.get('style') or '', '')]
            else:
                _collect_paths(g, [], paths)
            if any(p.tag.endswith('text') for p in g.iter()):
                print(f'  WARNING: "{g.get(f"{{{INK}}}label")}" still has live text; run the union first')
            if paths:
                pieces.append(dict(label=g.get(f'{{{INK}}}label') or g.get('id'),
                                   style=g.get('style') if g.tag.endswith('g') else None, paths=paths))
    return pieces, _mm_per_unit(root)


def footprints(inkscape, pieces, mmpu, tmp):
    """Filled outline of every piece as points in mm, MIRRORED (x -> -x), in the
    piece's own coordinates (template units * mmpu). Also returns the 'core':
    the part all pieces share (the template itself when they all come from one)."""
    pxu = OVERSAMPLE * R * mmpu                     # px per user unit
    cols = 4
    rows = (len(pieces) + cols - 1) // cols
    W, H = cols * CELL, rows * CELL
    root = ET.Element(f'{{{SVG}}}svg', {'width': f'{W}', 'height': f'{H}', 'viewBox': f'0 0 {W} {H}'})
    for k, pc in enumerate(pieces):
        g = ET.SubElement(root, f'{{{SVG}}}g', {
            'transform': f'translate({(k % cols) * CELL + PAD},{(k // cols) * CELL + PAD})'})
        for d, _, t in pc['paths']:
            a = {'d': d, 'style': 'fill:#000;fill-rule:evenodd;stroke:#000;stroke-width:0.3'}
            if t:
                a['transform'] = t
            ET.SubElement(g, f'{{{SVG}}}path', a)
    sp, pp = os.path.join(tmp, 'huellas.svg'), os.path.join(tmp, 'huellas.png')
    ET.ElementTree(root).write(sp, encoding='utf-8', xml_declaration=True)
    _t = __import__('time').time()
    subprocess.run([inkscape, sp, '--export-type=png', '--export-area-page', f'--export-width={int(W * pxu)}',
                    '--export-background=white', '--export-background-opacity=1', f'--export-filename={pp}'],
                   capture_output=True, check=True)
    if os.environ.get('TABLEROS_TIMING'):
        print(f'    inkscape render {__import__("time").time() - _t:.1f}s')
    big = np.array(Image.open(pp).convert('L')) < 128
    cpx = int(round(CELL * pxu))
    full = np.zeros((rows * cpx, cols * cpx), dtype=bool)          # renders can be 1 px short
    h, w = min(big.shape[0], full.shape[0]), min(big.shape[1], full.shape[1])
    full[:h, :w] = big[:h, :w]
    big = full
    out, count = [], np.zeros((cpx, cpx), dtype=np.int32)
    for k in range(len(pieces)):
        y0, x0 = (k // cols) * cpx, (k % cols) * cpx
        cell = big[y0:y0 + cpx, x0:x0 + cpx]
        solid = fill_holes(cell)
        if solid[0, :].any() or solid[-1, :].any() or solid[:, 0].any() or solid[:, -1].any():
            print(f'  WARNING: "{pieces[k]["label"]}" is bigger than the render cell; footprint may be cut')
        count += solid
        out.append(_to_mm(solid, pxu, mmpu))
    # the core = what at least half the pieces cover (a strict intersection would lose
    # a pixel here and there, because every union's edge differs very slightly)
    return out, _to_mm(count * 2 >= len(pieces), pxu, mmpu)


def _spread_rows(bg, out):
    """Marks every background run (along rows) that touches an 'out' pixel."""
    H, W = bg.shape
    start = bg.copy()
    start[:, 1:] &= ~bg[:, :-1]
    ids = np.cumsum(start.ravel()).reshape(H, W)
    hit = np.zeros(int(ids.max()) + 2, dtype=bool)
    hit[ids[bg & out]] = True
    return bg & hit[ids]


def fill_holes(solid):
    """Fills everything not reachable from the border (numpy, no flood fill)."""
    bg = ~solid
    out = np.zeros_like(bg)
    out[0, :], out[-1, :], out[:, 0], out[:, -1] = bg[0, :], bg[-1, :], bg[:, 0], bg[:, -1]
    n = -1
    while n != int(out.sum()):
        n = int(out.sum())
        out = _spread_rows(bg, out)
        out = _spread_rows(bg.T, out.T).T
    return ~out


def _to_mm(solid, pxu, mmpu):
    ys, xs = np.nonzero(solid)
    u = np.c_[(xs + 0.5) / pxu - PAD, (ys + 0.5) / pxu - PAD]   # user units, piece coords
    m = u * mmpu
    m[:, 0] = -m[:, 0]                                           # mirror
    return m


# ---------------------------------------------------------------- raster helpers
def _disk(r):
    n = int(math.ceil(r))
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    return (x * x + y * y <= r * r).astype(float)


def _fft_dilate(mask, r):
    if r <= 0:
        return mask
    k = _disk(r)
    n = k.shape[0] // 2
    H, W = mask.shape[0] + 2 * n, mask.shape[1] + 2 * n
    a = np.zeros((H, W)); a[n:n + mask.shape[0], n:n + mask.shape[1]] = mask
    f = np.fft.irfft2(np.fft.rfft2(a) * np.fft.rfft2(k, a.shape), a.shape)
    f = np.roll(np.roll(f, -n, 0), -n, 1)
    return f > 0.5


def rotated_masks(points, angles, gap_px):
    """For each angle: (mask dilated by gap_px, px offset of the piece origin -> mask
    top-left, raw area px, centroid inside the mask)."""
    res = []
    for a in angles:
        t = math.radians(a)
        c, s = math.cos(t), math.sin(t)
        x = (points[:, 0] * c - points[:, 1] * s) * R
        y = (points[:, 0] * s + points[:, 1] * c) * R
        ox, oy = math.floor(x.min()), math.floor(y.min())
        xi, yi = (x - ox).astype(int), (y - oy).astype(int)
        m = np.zeros((yi.max() + 1, xi.max() + 1), dtype=bool)
        m[yi, xi] = True
        area = int(m.sum())
        pad = int(math.ceil(gap_px)) + 1
        mp = np.zeros((m.shape[0] + 2 * pad, m.shape[1] + 2 * pad), dtype=bool)
        mp[pad:-pad, pad:-pad] = m
        cen = (float(xi.mean()) + pad, float(yi.mean()) + pad)
        res.append((_fft_dilate(mp, gap_px), (ox - pad, oy - pad), area, cen))
    return res


def _rot_job(args):
    return rotated_masks(*args)


def _fast_len(n):
    """Smallest 2^a 3^b 5^c >= n (sizes numpy's FFT handles quickly)."""
    best = 1 << (n - 1).bit_length()
    p5 = 1
    while p5 < best:
        p35 = p5
        while p35 < best:
            q = p35
            while q < n:
                q *= 2
            best = min(best, q)
            p35 *= 3
        p5 *= 5
    return best


def free_spots(occ, mask):
    """bool map [Y, X]: True where mask can sit with its top-left at (X, Y)."""
    H, W = occ.shape
    h, w = mask.shape
    if h > H or w > W:
        return None
    sh = (_fast_len(H + h), _fast_len(W + w))
    corr = np.fft.irfft2(np.fft.rfft2(occ.astype(np.float32), sh) *
                         np.conj(np.fft.rfft2(mask.astype(np.float32), sh)), sh)
    return corr[:H - h + 1, :W - w + 1] < 0.5


def _best_spot(args):
    """Worker: best position of one rotated mask on the board, or None.
    Order: smallest extent in the packing direction, then the piece's centre
    as close to the packing side as possible (tucks hangers into corners)."""
    occ, mask, cen, extent, direction = args
    ok = free_spots(occ, mask)
    if ok is None or not ok.any():
        return None
    Ys, Xs = np.nonzero(ok)
    h, w = mask.shape
    cx, cy = Xs + cen[0], Ys + cen[1]
    if direction == 'x':
        key = np.maximum(extent, Xs + w) * 1e8 + cx * 1e4 + cy
    else:
        key = np.maximum(extent, Ys + h) * 1e8 + cy * 1e4 + cx
    j = int(np.argmin(key))
    return float(key[j]), int(Xs[j]), int(Ys[j])


# ---------------------------------------------------------------- packing
def _blank(board_px, margin_px):
    occ = np.zeros(board_px, dtype=bool)
    e = int(round(margin_px))
    if e > 0:
        occ[:e, :] = occ[-e:, :] = True
        occ[:, :e] = occ[:, -e:] = True
    return occ


def _place_best(pool, occ, rots, extent, direction):
    """Best (angle index, X, Y) for one piece on this board, or None."""
    res = pool.map(_best_spot, [(occ, m, cen, extent, direction) for m, _, _, cen in rots])
    cands = [(r[0], ai, r[1], r[2]) for ai, r in enumerate(res) if r is not None]
    return min(cands)[1:] if cands else None


def _extent(rots, placed, direction):
    e = 0
    for k, ai, X, Y in placed:
        m = rots[k][ai][0]
        e = max(e, X + m.shape[1] if direction == 'x' else Y + m.shape[0])
    return e


def _stamp(occ, m, X, Y):
    occ[Y:Y + m.shape[0], X:X + m.shape[1]] |= m


def _fits(occ, m, X, Y):
    H, W = occ.shape
    if X < 0 or Y < 0 or X + m.shape[1] > W or Y + m.shape[0] > H:
        return False
    return not (occ[Y:Y + m.shape[0], X:X + m.shape[1]] & m).any()


def top_up(pool, occ, placed, rots, left, direction, core_rots):
    """General greedy on one board: every leftover piece, every angle, best spot."""
    extent = _extent(rots, placed, direction)
    for k in list(left):
        if core_rots and _place_best(pool, occ, core_rots, extent, direction) is None:
            break                          # not even the shared shape fits: board is full
        r = _place_best(pool, occ, rots[k], extent, direction)
        if r is None:
            continue
        ai, X, Y = r
        m = rots[k][ai][0]
        _stamp(occ, m, X, Y)
        extent = max(extent, X + m.shape[1] if direction == 'x' else Y + m.shape[0])
        placed.append((k, ai, X, Y))
        left.remove(k)


def slot_layout(pool, core_rots, board_px, margin_px):
    """Packs copies of the core shape onto one board. Returns the best
    (slots [(angle index, origin X, origin Y)], direction, extent) over both directions."""
    best = None
    for d in ('x', 'y'):
        occ, slots, extent = _blank(board_px, margin_px), [], 0
        while True:
            r = _place_best(pool, occ, core_rots, extent, d)
            if r is None:
                break
            ai, X, Y = r
            m = core_rots[ai][0]
            _stamp(occ, m, X, Y)
            extent = max(extent, X + m.shape[1] if d == 'x' else Y + m.shape[0])
            slots.append((ai, X - core_rots[ai][1][0], Y - core_rots[ai][1][1]))   # template origin
        full = board_px[1] if d == 'x' else board_px[0]
        key = (-len(slots), extent / full)
        if best is None or key < best[0]:
            best = (key, slots, d, extent)
    return best[1:]


def fill_slots(pool, slots, core_rots, core_c, rots, order, board_px, margin_px, nang, direction):
    """Drops real pieces into the slot layout, board after board.
    A piece may not reach into a slot that is still to be filled. Returns
    (boards, pieces left over)."""
    Hb, Wb = board_px
    canvas = []
    for ai, Ox, Oy in slots:
        c = np.zeros(board_px, dtype=bool)
        m, (ox, oy), _, _ = core_rots[ai]
        if _fits(np.zeros(board_px, dtype=bool), m, Ox + ox, Oy + oy):
            _stamp(c, m, Ox + ox, Oy + oy)
        canvas.append(c)
    later = [np.zeros(board_px, dtype=bool) for _ in slots]       # slots after j, OR-ed
    for j in range(len(slots) - 2, -1, -1):
        later[j] = later[j + 1] | canvas[j + 1]
    def rotc(a):                                   # core centroid, rotated, in px from the piece origin
        t = math.radians(a * 360.0 / nang)
        c, s = math.cos(t), math.sin(t)
        return (core_c[0] * c - core_c[1] * s) * R, (core_c[0] * s + core_c[1] * c) * R

    origin = [(Ox, Oy) for _, Ox, Oy in slots]   # exact pixel origin of the template in each slot
    JIT = [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)]

    def candidates(j, ai, k):
        """Top-left positions to try for piece k in slot j: same angle first
        (exact), then small turns about the template's centre."""
        for da in ALT_STEPS:
            aj = (ai + da) % nang
            m, (ox, oy), _, _ = rots[k][aj]
            c0, c1 = rotc(ai), rotc(aj)
            gx = int(round(origin[j][0] + c0[0] - c1[0])) + ox
            gy = int(round(origin[j][1] + c0[1] - c1[1])) + oy
            for dx, dy in JIT:
                yield aj, m, gx + dx, gy + dy

    boards, left = [], list(order)
    while left:
        occ, placed = _blank(board_px, margin_px), []
        for j, (ai, _, _) in enumerate(slots):
            done = False
            blocked = occ | later[j]
            for k in left:
                for aj, m, X, Y in candidates(j, ai, k):
                    if _fits(blocked, m, X, Y):
                        _stamp(occ, m, X, Y)
                        placed.append((k, aj, X, Y))
                        left.remove(k)
                        done = True
                        break
                if done:
                    break
        if not placed:
            break
        if left and len(placed) < len(slots):      # a tail blocked a slot: try any angle/spot
            top_up(pool, occ, placed, rots, left, direction, core_rots)
        boards.append(dict(occ=occ, placed=placed))
    return boards, left


def fill_free(pool, boards, rots, left, board_px, margin_px, direction, core_rots):
    """General greedy for what is left: first into the space still free on the
    existing boards, then on new boards (packed towards one side)."""
    for bd in boards:
        if left:
            top_up(pool, bd['occ'], bd['placed'], rots, left, direction, core_rots)
    while left:
        occ, placed = _blank(board_px, margin_px), []
        top_up(pool, occ, placed, rots, left, direction, core_rots)
        if not placed:
            return left                    # pieces that fit on no empty board
        boards.append(dict(occ=occ, placed=placed))
    return []


# ---------------------------------------------------------------- output
def write_layers(svg_path, boards, pieces, rots, angles, mmpu, scale, board_mm):
    """Adds one layer per board to the SVG itself (old 'tablero' layers are replaced).
    The page becomes the board; only 'tablero 1' stays visible."""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    for e in list(root):
        if _is_layer(e) and (e.get('id') or '').startswith('tablero-'):
            root.remove(e)
    for e in root:
        if _is_layer(e):
            st = [x for x in (e.get('style') or '').split(';') if x and not x.startswith('display')]
            e.set('style', ';'.join(st + ['display:none']))
    Wmm, Hmm = board_mm
    root.set('width', f'{Wmm:g}mm')
    root.set('height', f'{Hmm:g}mm')
    root.set('viewBox', f'0 0 {Wmm / mmpu:.5f} {Hmm / mmpu:.5f}')
    for b, bd in enumerate(boards, 1):
        lay = ET.SubElement(root, f'{{{SVG}}}g', {
            'id': f'tablero-{b}', f'{{{INK}}}groupmode': 'layer', f'{{{INK}}}label': f'tablero {b}',
            'style': 'display:inline' if b == 1 else 'display:none',
            'transform': f'scale({1 / mmpu:.8f})'})                     # layer works in mm
        for k, ai, X, Y in bd['placed']:
            _, (ox, oy), _, _ = rots[k][ai]
            tx, ty = (X - ox) / R, (Y - oy) / R           # mm where the piece origin goes
            a = {f'{{{INK}}}label': pieces[k]['label'],
                 'transform': f'translate({tx:.3f},{ty:.3f}) rotate({angles[ai]:g}) '
                              f'scale({-mmpu * scale:.6f},{mmpu * scale:.6f})'}
            if pieces[k]['style']:
                a['style'] = pieces[k]['style']
            g = ET.SubElement(lay, f'{{{SVG}}}g', a)
            for d, st, t in pieces[k]['paths']:
                pa = {'d': d, 'style': st}
                if t:
                    pa['transform'] = t
                ET.SubElement(g, f'{{{SVG}}}path', pa)
    tmp = svg_path + '.tmp'
    tree.write(tmp, encoding='utf-8', xml_declaration=True)
    os.replace(tmp, svg_path)


def preview(path, boards, rots, board_px):
    Hb, Wb = board_px
    gap = 20
    img = Image.new('RGB', (len(boards) * (Wb + gap), Hb), 'white')
    for b, bd in enumerate(boards):
        x0 = b * (Wb + gap)
        ImageDraw.Draw(img).rectangle([x0, 0, x0 + Wb - 1, Hb - 1], outline=(180, 140, 90), width=2)
        for k, ai, X, Y in bd['placed']:
            m = rots[k][ai][0]
            sub = Image.fromarray((m * 255).astype(np.uint8))
            img.paste((60, 60, 60), (x0 + X, Y), sub)
    img.save(path)


# ---------------------------------------------------------------- main entry
def nest(svg_path, inkscape, board_mm=(300, 200), gap=2.0, margin=2.0, step=5.0, max_shrink=0.0, debug=False):
    import time
    t0 = time.time()

    def tick(what):
        if debug:
            print(f'    [{time.time() - t0:5.1f}s] {what}', flush=True)

    pieces, mmpu = read_pieces(svg_path)
    if not pieces:
        print('  No pieces to nest.')
        return False
    n = len(pieces)
    tmp = tempfile.mkdtemp(prefix='tableros_')
    pts, core = footprints(inkscape, pieces, mmpu, tmp)
    angles = [i * step for i in range(int(round(360 / step)))]
    nang = len(angles)
    gap_px = gap / 2 * R + 0.5                       # each piece grows half the gap (+0.25 mm safety)
    board_px = (int(board_mm[1] * R), int(board_mm[0] * R))
    margin_px = (margin - gap / 2) * R
    s_min = 1.0 - max(0.0, min(50.0, max_shrink)) / 100.0
    use_slots = len(core) > 0.5 * min(len(p) for p in pts)
    tick(f'{n} footprints')     # all pieces share one template

    from multiprocessing import Pool
    with Pool(max(1, min(20, (os.cpu_count() or 2) - 2))) as pool:
        # 1) scale: the biggest one that needs the fewest boards
        layouts = {}

        def layout(s):
            if s not in layouts:
                roomy = rotated_masks(core * s, angles, gap_px + SLOT_EXTRA)
                layouts[s] = (rotated_masks(core * s, angles, gap_px),) + slot_layout(pool, roomy, board_px, margin_px)
            return layouts[s]

        def boards_needed(s):
            k = len(layout(s)[1])
            return math.ceil(n / k) if k else 10 ** 9

        scale = 1.0
        if use_slots:
            if s_min < 1.0 and boards_needed(s_min) < boards_needed(1.0):
                target, lo, hi = boards_needed(s_min), s_min, 1.0
                while hi - lo > SCALE_TOL:
                    mid = round((lo + hi) / 2, 5)
                    if boards_needed(mid) <= target:
                        lo = mid
                    else:
                        hi = mid
                scale = lo
            core_rots, slots, direction, _ = layout(scale)
            if not slots:
                print(f'  ERROR: the template does not fit on an empty {board_mm[0]:g}x{board_mm[1]:g} mm board')
                return False
        else:
            core_rots, slots, direction = [], [], 'x'
            if s_min < 1.0:
                print('  (pieces come from different templates: --encoger-max is ignored)')

        tick(f'scale {100 * scale:.1f}% chosen ({len(layouts)} layouts tried)')
        # 2) every piece at that scale
        rots = pool.map(_rot_job, [(p * scale, angles, gap_px) for p in pts])
        order = sorted(range(n), key=lambda k: -rots[k][0][2])     # biggest (tails) first

        tick('pieces rotated')
        # 3) pieces into the slots, 4) the rest wherever it fits
        boards, left = [], order
        if slots:
            core_c = tuple(core.mean(0) * scale)
            boards, left = fill_slots(pool, slots, core_rots, core_c, rots, order, board_px, margin_px,
                                      nang, direction)
            tick(f'slots filled, {len(left)} left over')
        bad = fill_free(pool, boards, rots, left, board_px, margin_px, direction, core_rots)
    tick('done')
    if bad:
        names = ', '.join(pieces[k]['label'] for k in bad)
        print(f'  ERROR: does not fit on an empty {board_mm[0]:g}x{board_mm[1]:g} mm board: {names}')
        return False

    write_layers(svg_path, boards, pieces, rots, angles, mmpu, scale, board_mm)

    area_b = board_mm[0] * board_mm[1]
    shrink = f', shrunk {100 * (1 - scale):.1f}% (scale {100 * scale:.1f}%)' if scale < 1 else ''
    print(f'  Boards {board_mm[0]:g}x{board_mm[1]:g} mm, gap {gap:g} mm, margin {margin:g} mm, '
          f'rotation every {step:g} deg, mirrored{shrink}:')
    if slots:
        print(f'    template layout: {len(slots)} per board')
    for b, bd in enumerate(boards, 1):
        used = sum(rots[k][ai][2] for k, ai, _, _ in bd['placed']) / R ** 2
        ext_mm = _extent(rots, bd['placed'], direction) / R + margin - gap / 2
        if direction == 'x':
            free = f'free strip {max(0, board_mm[0] - ext_mm - margin):.0f} x {board_mm[1]:.0f} mm on the right'
        else:
            free = f'free strip {board_mm[0]:.0f} x {max(0, board_mm[1] - ext_mm - margin):.0f} mm at the bottom'
        names = ', '.join(pieces[k]['label'] for k, _, _, _ in bd['placed'])
        print(f'    tablero {b}: {len(bd["placed"])} pieces, {100 * used / area_b:.0f}% used, {free}  [{names}]')
    print(f'    -> layers "tablero 1..{len(boards)}" in {svg_path} (page = board, only tablero 1 visible)')
    if debug:
        p = os.path.splitext(svg_path)[0] + '_tableros.png'
        preview(p, boards, rots, board_px)
        print(f'    preview {p}')
    return True


def parse_board(s):
    w, h = s.lower().replace('mm', '').split('x')
    return float(w), float(h)


def add_args(ap):
    g = ap.add_argument_group('boards (MDF sheets)')
    g.add_argument('--tablero', default='300x200', help='board size WxH in mm (default 300x200)')
    g.add_argument('--separacion', type=float, default=2.0, help='mm between pieces (default 2)')
    g.add_argument('--margen', type=float, default=2.0, help='mm from the board edge (default 2)')
    g.add_argument('--paso-angulo', type=float, default=5.0, help='rotation step in degrees (default 5)')
    g.add_argument('--encoger-max', '--max-shrink', dest='encoger_max', type=float, default=0.0,
                   help='max %% the pieces may shrink to fit more per board (default 0 = never)')


def main(argv=None):
    """Nests an SVG. argv: arguments as on the command line (None = sys.argv). Returns 0 if all went well."""
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('svg')
    add_args(ap)
    ap.add_argument('--debug', action='store_true', help='also write a PNG preview of all boards')
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from encaje_nombres import find_inkscape
    ok = nest(os.path.abspath(a.svg), find_inkscape(), parse_board(a.tablero), a.separacion, a.margen,
              a.paso_angulo, a.encoger_max, debug=a.debug)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
