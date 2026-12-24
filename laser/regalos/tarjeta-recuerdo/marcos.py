"""Marcos de tarjeta generados con matemáticas. La misma semilla da siempre el mismo marco."""
from math import atan2, cos, hypot, pi, sin
from random import Random

import numpy as np
from shapely import affinity, transform
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import unary_union

DE, A = 1.4, 4.8               # la banda del marco: de 1.4 a 4.8 mm de la orilla
MEDIO, ANCHO = (DE + A) / 2, A - DE
ESQ = 7.4                      # espacio reservado para cada esquina
TRAZO = 0.24                   # línea normal
MINIMO = 0.14                  # nada más delgado que esto, ni huecos más cerrados
ESTILOS = ("guia", "greca", "ondas", "trenza", "flores", "rombos", "arcos")
FIJOS = ("flores-clasico", "greca-clasico", "sencillo")


def linea(pts, g=TRAZO):
    return LineString(pts).buffer(g / 2, quad_segs=4)


def petalo(x, y, ang, largo, gordo, desde=0.0):
    pts, n = [], 12
    for lado in (1, -1):
        for i in range(n + 1):
            t = i / n if lado > 0 else 1 - i / n
            u, v = desde + (largo - desde) * t, lado * gordo * sin(pi * t ** 0.85)
            pts.append((x + u * cos(ang) - v * sin(ang), y + u * sin(ang) + v * cos(ang)))
    return Polygon(pts).buffer(0)


def flor(x, y, r, n, gordura, centro, giro=0.0):
    ps = [petalo(x, y, giro + 2 * pi * i / n, r, r * gordura, r * (centro + .1)) for i in range(n)]
    return unary_union(ps + [Point(x, y).buffer(r * centro)])


def roseta(x, y, r, k, hondo, hueco):
    """r(θ) = 1 - hondo·|sin(kθ/2)|: de casi círculo a estrella."""
    f = lambda e: Polygon([(x + e * r * (1 - hondo * abs(sin(k * t * pi / 240))) * cos(t * pi / 120),
                            y + e * r * (1 - hondo * abs(sin(k * t * pi / 240))) * sin(t * pi / 120)) for t in range(240)]).buffer(0)
    return f(1).difference(f(hueco)) if hueco else f(1)


# Cada motivo recibe el largo de medio lado y devuelve figuras en (avance, profundidad).
# El otro medio lado es su espejo, así que todo queda simétrico.

def m_guia(r, L):
    n = max(2, round(L / r.uniform(4.2, 7)))
    p, amp = L / n, r.uniform(.35, .85)
    y = lambda u: MEDIO + amp * sin(2 * pi * u / p)
    s = [linea([(L * i / 160, y(L * i / 160)) for i in range(161)], .26)]
    por, largo, gordo, abre = r.choice([2, 3, 4]), r.uniform(1.35, 1.75), r.uniform(.36, .5), r.uniform(.5, .95)
    bolita = r.random() < .5
    for i in range(n * por):
        u = (i + .5) * p / por
        a = atan2(y(u + .05) - y(u - .05), .1)
        lado = 1 if i % 2 else -1
        s.append(petalo(u, y(u), a + lado * abre, largo, gordo))
        if bolita:
            s.append(Point(u, MEDIO - lado * 1.25).buffer(.2))
    return s


def m_flores(r, L):
    n = max(2, round(L / r.uniform(4.4, 6.4)))
    p, k = L / n, r.choice([5, 6, 8])
    ra, go, ce, hojas = r.uniform(1.15, 1.55), r.uniform(.24, .36), r.uniform(.16, .26), r.random() < .6
    s = []
    for i in range(n):
        u = (i + .5) * p
        s.append(flor(u, MEDIO, ra, k, go, ce, pi / 2))
        c = (i + 1) * p                # la última queda al centro del lado
        s += [petalo(c, MEDIO, b, 1.25, .3, .12) for b in ((.7, -.7, pi - .7, pi + .7) if hojas else (pi / 2, -pi / 2))]
    return s


def m_greca(r, L):
    """Tejido: cuadrícula al azar con simetría; se eligen patrones con cadenas y buen reparto."""
    filas, medio = 5, r.choice([3, 4, 5])
    while True:
        g = [[r.random() < .52 for _ in range(medio)] for _ in range(filas)]
        for f in (0, 1):
            if r.random() < .5:
                g[4 - f] = g[f][:]
        lleno = [(i, j) for i in range(filas) for j in range(medio) if g[i][j]]
        solo = [c for c in lleno if not any((c[0] + a, c[1] + b) in lleno for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)))]
        if .4 <= len(lleno) / (filas * medio) <= .62 and not solo and all(any(f) for f in g):
            break
    ancho = 2 * medio - 1
    n = max(1, round(L / (ancho * .58)))
    c, a = L / n / ancho, (ANCHO - .5) / filas
    s = []
    for i in range(n):
        for f in range(filas):
            for j in range(ancho):
                if g[f][min(j, ancho - 1 - j)]:
                    x, y = (i * ancho + j) * c, DE + .25 + f * a
                    s.append(box(x - .01, y - .01, x + c + .01, y + a + .01))
    return s


def m_ondas(r, L):
    n, capas = max(2, round(L / r.uniform(3.5, 7))), r.choice([2, 3])
    amp, fase = r.uniform(.6, 1.15), r.uniform(.5, 1.6)
    s = []
    for c in range(capas):
        f = lambda u: MEDIO + amp * cos(2 * pi * n * u / L + fase * c) * (1 - .15 * c)
        s.append(linea([(L * i / 220, f(L * i / 220)) for i in range(221)], .26))
    if r.random() < .6:
        for i in range(2 * n + 1):
            s.append(Point(L * i / (2 * n), DE + .3 if i % 2 else A - .3).buffer(.2))
    return s


def m_trenza(r, L):
    n, amp, g = max(3, round(L / r.uniform(2.6, 4.2))), r.uniform(.85, 1.2), r.uniform(.28, .42)
    h = lambda s: LineString([(L * i / 240, MEDIO + s * amp * sin(pi * n * L * i / 240 / L)) for i in range(241)])
    a, b = h(1), h(-1)
    s = [a.buffer(g / 2), b.buffer(g / 2)]
    for i in range(n + 1):             # en cada cruce, un hilo pasa por encima
        arriba, abajo = (0, 1) if i % 2 else (1, 0)
        cerca = Point(L * i / n, MEDIO).buffer(g * 1.9)
        s[abajo] = s[abajo].difference((a, b)[arriba].intersection(cerca).buffer(g / 2 + .17))
    if r.random() < .7:
        s += [Point(L * (i + .5) / n, MEDIO).buffer(.24) for i in range(n)]
    return s


def m_rombos(r, L):
    n = max(3, round(L / r.uniform(2.4, 4.4)))
    p, h, hueco, punto = L / n, r.uniform(1.1, 1.5), r.uniform(.45, .65), r.random() < .6
    s = []
    for i in range(n):
        c = (i + .5) * p
        q = lambda e: Polygon([(c - e * p * .46, MEDIO), (c, MEDIO - e * h), (c + e * p * .46, MEDIO), (c, MEDIO + e * h)])
        s.append(q(1).difference(q(hueco)))
        if punto:
            s.append(Point(c, MEDIO).buffer(.22))
        if i:
            s += [Polygon([(i * p - .4, y), (i * p + .4, y), (i * p, y + d)]) for y, d in ((DE + .15, .75), (A - .15, -.75))]
    return s


def m_arcos(r, L):
    n = max(3, round(L / r.uniform(3, 4.8)))
    p, capas, ab = L / n, r.choice([2, 3]), r.random() < .5
    base, d = (DE + .2, 1) if ab else (A - .2, -1)
    s = []
    for i in range(n):
        c = (i + .5) * p
        for k in range(capas):
            e = 1 - k * .32
            s.append(linea([(c + e * p * .47 * cos(pi * t / 24), base + d * e * 2.7 * sin(pi * t / 24)) for t in range(25)], .22))
        if capas == 2:
            s.append(Point(c, base + d * .7).buffer(.28))
        if i:
            s.append(petalo(i * p, base + d * 2.9, -d * pi / 2, 1.3, .24))
    return s


def esquina(r, tipo):
    """Adorno centrado en 0,0, con radio de hasta 2.7."""
    R = r.uniform(2.35, 2.7)
    if tipo == "flor":
        n = r.choice([6, 8, 8, 10, 12])
        f = flor(0, 0, R, n, r.uniform(.8, 1.15) / n * 2.2, r.uniform(.13, .22))
        return [f]
    if tipo == "roseta":
        k = r.choice([5, 6, 8, 10, 12])
        s = [roseta(0, 0, R, k, r.uniform(.15, .42), r.uniform(.68, .78)), flor(0, 0, R * .5, r.choice([4, 6, 8]), .22, .2)]
        return s
    if tipo == "sol":
        n = r.choice([12, 16])
        return [Point(0, 0).buffer(R * .42).difference(Point(0, 0).buffer(R * .25))] + [
            petalo(0, 0, 2 * pi * i / n, R if i % 2 else R * .82, .2, R * .52) for i in range(n)]
    e = R * .8                         # cuadros girados
    q = box(-e, -e, e, e)
    s = q.difference(box(-e + .3, -e + .3, e - .3, e - .3))
    d = affinity.rotate(box(-e * .6, -e * .6, e * .6, e * .6), 45)
    return [s, d.difference(affinity.scale(d, .55, .55)), Point(0, 0).buffer(.25)]


def aplica(fig, f):
    return transform(fig, lambda c: np.array([f(u, v) for u, v in c]))


def lados(W, H, ini):
    return [(W - 2 * ini, lambda u, v: (ini + u, v)), (H - 2 * ini, lambda u, v: (W - v, ini + u)),
            (W - 2 * ini, lambda u, v: (W - ini - u, H - v)), (H - 2 * ini, lambda u, v: (v, H - ini - u))]


def limpia(g):
    """Quita astillas y cierra ranuras que el láser no puede marcar."""
    m = MINIMO / 2
    g = g.buffer(m).buffer(-2 * m).buffer(m).simplify(.008)
    ps = g.geoms if isinstance(g, MultiPolygon) else [g]
    return unary_union([p for p in ps if p.area > .05])


def generar(W, H, semilla, estilo=None):
    """Devuelve (figura de shapely en mm, descripción). estilo None = lo elige la semilla."""
    r = Random(f"tarjeta-1:{semilla}")
    elegido = r.choice(ESTILOS)
    estilo = estilo or elegido
    r = Random(f"tarjeta-1:{semilla}:{estilo}")      # el estilo no altera lo demás de otra semilla
    motivo = globals()["m_" + estilo]
    orilla, remate = r.choice(["doble", "sencilla", "puntos", "gruesa"]), r.choice(["flor", "roseta", "sol", "cuadros"])
    guarda = r.getrandbits(64)
    fig = []
    for largo, f in lados(W, H, ESQ):
        medio = unary_union(motivo(Random(guarda), largo / 2)).intersection(box(0, DE - .1, largo / 2, A + .1))
        fig.append(aplica(medio, f))
        fig.append(aplica(medio, lambda u, v: f(largo - u, v)))
        for v in (DE - .4, A + .4):
            g = .42 if orilla == "gruesa" and v < DE else TRAZO
            if orilla == "puntos" and v > DE:
                n = round(largo / .95)
                fig += [aplica(Point(largo * i / n, v).buffer(.17), f) for i in range(n + 1)]
            elif orilla != "sencilla" or v > DE:
                fig.append(aplica(linea([(0, v), (largo, v)], g), f))
    adorno = unary_union(esquina(r, remate))
    for x, sx in ((MEDIO + .95, 1), (W - MEDIO - .95, -1)):
        for y, sy in ((MEDIO + .95, 1), (H - MEDIO - .95, -1)):
            fig.append(affinity.translate(affinity.scale(adorno, sx, sy, origin=(0, 0)), x, y))
    return limpia(unary_union(fig)), f"{estilo}, orilla {orilla}, esquina {remate}"


def ovalo(cx, cy, a, b, semilla):
    """Filo y adorno alrededor del retrato."""
    r = Random(f"ovalo-1:{semilla}")
    E = lambda d: affinity.scale(Point(cx, cy).buffer(1, quad_segs=48), a + d, b + d)
    s = [E(.65).difference(E(.35))]
    tipo, n = r.choice(["puntos", "rayos", "ondas", "petalos", "doble"]), 2 * r.randint(17, 24)
    # n puntos con separación pareja sobre la elipse
    pts, largo = [(t * 2 * pi / 2000) for t in range(2000)], [0.0]
    for t0, t1 in zip(pts, pts[1:] + [2 * pi]):
        largo.append(largo[-1] + hypot((a + 1.3) * (cos(t1) - cos(t0)), (b + 1.3) * (sin(t1) - sin(t0))))
    j = 0
    for i in range(n):
        while largo[j] < largo[-1] * i / n:
            j += 1
        t = 2 * pi * j / 2000
        x, y, an = cx + (a + 1.35) * cos(t), cy + (b + 1.35) * sin(t), atan2(sin(t) / b, cos(t) / a)
        if tipo == "puntos":
            s.append(Point(x, y).buffer(.32 if i % 2 else .2))
        elif tipo == "rayos":
            s.append(petalo(x - .5 * cos(an), y - .5 * sin(an), an, 1.05 if i % 2 else .7, .17))
        elif tipo == "petalos":
            s.append(petalo(x - .55 * cos(an), y - .55 * sin(an), an, 1.05, .42))
    if tipo == "ondas":
        s.append(LineString([(cx + (a + 1.35 + .3 * sin(n * t * pi / 720)) * cos(t * pi / 720),
                              cy + (b + 1.35 + .3 * sin(n * t * pi / 720)) * sin(t * pi / 720)) for t in range(1441)]).buffer(.11))
    if tipo == "doble":
        s.append(E(1.5).difference(E(1.28)))
    return limpia(unary_union(s))
