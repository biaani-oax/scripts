"""Caja de regalo de MDF con uniones de dedos y compensación de kerf, con el nombre grabado.

Piezas: fondo, frente, trasera, 2 costados y (con --tapa suelta) tapa + guía de tapa que se
pega debajo para que la tapa no se deslice. Las paredes llevan dedos en las esquinas
verticales y en el fondo; el borde de arriba queda liso.

Medidas exteriores por defecto (--interior para dar el espacio útil). El kerf (ancho del
haz) agranda cada pieza kerf/2 por lado, así las uniones quedan justas después de cortar.
Para medir tu kerf: corta un cuadrado de 20 mm, mídelo con vernier: kerf = 20 - medida.
"""
from comun import salida
from comun.parametros import Param
from comun.svg import Documento, GRABADO

NOMBRE = "caja"
DESCRIPCION = "Caja de regalo de MDF con dedos y kerf (SVG para láser)"
SALIDA = "SVG"
PARAMETROS = [
    Param("largo", float, 120, "largo exterior (mm), frente", minimo=20),
    Param("ancho", float, 80, "ancho exterior (mm), costado", minimo=20),
    Param("alto", float, 60, "alto de las paredes, con fondo (mm)", minimo=15),
    Param("grosor", float, 3.0, "grosor del MDF (mm)", minimo=1),
    Param("kerf", float, 0.15, "ancho del corte del láser (mm); Falcon A1 10 W en MDF 3 mm: 0.1-0.2", minimo=0),
    Param("dedo", float, 10, "ancho aproximado de cada dedo (mm)", minimo=3),
    Param("interior", bool, False, "largo/ancho/alto son el espacio interior, no la medida exterior"),
    Param("tapa", str, "suelta", "tapa: suelta (tapa + guía pegada debajo) o ninguna", opciones=("suelta", "ninguna")),
    Param("holgura", float, 0.4, "juego entre la guía de la tapa y las paredes (mm)", minimo=0),
    Param("fuente", str, "Hello Autumn", "fuente del nombre"),
    Param("margen_texto", float, 8, "espacio libre alrededor del nombre en la tapa (mm)", minimo=0),
    Param("tablero", str, "300x200", "tamaño de la hoja de MDF, ANCHOxALTO en mm"),
]

SEPARACION = 3      # mm entre piezas en la hoja
ORILLA = 3          # mm de la orilla de la hoja


# ------------------------------------------------------------------ geometría
def tramos(largo, dedo, grosor):
    """Divide un borde en un número impar de tramos iguales (>= 3) de ~dedo mm."""
    n = max(3, int(round(largo / dedo)))
    if n % 2 == 0:
        n += 1 if largo / (n + 1) >= grosor * 1.5 else -1
    n = max(3, n)
    paso = largo / n
    return [(i * paso, (i + 1) * paso) for i in range(n)]


def profundidades(tipo, n):
    """'A' = dedos (primer y último tramo llenos), 'B' = ranuras (complemento), 'L' = liso."""
    if tipo == "L":
        return [0] * n
    return [(i % 2 == (1 if tipo == "A" else 0)) for i in range(n)]


def pieza(w, h, bordes, dedo, t):
    """Contorno de un panel de w x h con bordes (abajo, derecha, arriba, izquierda) de tipo A/B/L.

    Coordenadas y hacia abajo; se recorre el rectángulo en sentido horario visual.
    Una esquina se recorta si cualquiera de sus dos bordes tiene ranura en ella."""
    esquinas = [(0, h), (w, h), (w, 0), (0, 0)]           # abajo-izq, abajo-der, arriba-der, arriba-izq
    lados = []
    for k, tipo in enumerate(bordes):
        p0, p1 = esquinas[k], esquinas[(k + 1) % 4]
        largo = abs(p1[0] - p0[0]) + abs(p1[1] - p0[1])
        u = ((p1[0] - p0[0]) / largo, (p1[1] - p0[1]) / largo)
        adentro = (u[1], -u[0])                           # hacia el interior del panel
        t_ = tramos(largo, dedo, t)
        lados.append((p0, u, adentro, t_, [t * d for d in profundidades(tipo, len(t_))]))
    puntos = []
    for k, (p0, u, adentro, t_, prof) in enumerate(lados):
        anterior, siguiente = lados[k - 1], lados[(k + 1) % 4]
        corta_ini = prof[0] or anterior[4][-1]
        corta_fin = prof[-1] or siguiente[4][0]
        pos = lambda s, d: (p0[0] + u[0] * s + adentro[0] * d, p0[1] + u[1] * s + adentro[1] * d)
        for i, ((a, b), d) in enumerate(zip(t_, prof)):
            if i == 0 and corta_ini:
                puntos += [pos(t, t), pos(t, d)]
                a = t
            puntos.append(pos(a, d))
            if i == len(t_) - 1 and corta_fin:
                puntos += [pos(b - t, d), pos(b - t, t)]
            else:
                puntos.append(pos(b, d))
    return limpiar(puntos)


def limpiar(puntos):
    """Quita puntos repetidos y los que quedan en medio de una recta."""
    p = []
    for q in puntos:
        q = (round(q[0], 6), round(q[1], 6))
        if not p or q != p[-1]:
            p.append(q)
    if p[0] == p[-1]:
        p.pop()
    cambio = True
    while cambio and len(p) > 3:
        cambio = False
        for i in range(len(p)):
            a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
            if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) < 1e-9:
                p.pop(i)
                cambio = True
                break
    return p


def area(p):
    return sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))) / 2


def compensar(p, d):
    """Agranda un polígono ortogonal d mm hacia afuera (mitad del kerf)."""
    if not d:
        return p
    sentido = 1 if area(p) > 0 else -1
    nuevo = []
    for i in range(len(p)):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        normales = []
        for (x0, y0), (x1, y1) in ((a, b), (b, c)):
            L = abs(x1 - x0) + abs(y1 - y0)
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            normales.append((uy * sentido, -ux * sentido))     # hacia afuera
        nuevo.append((b[0] + d * (normales[0][0] + normales[1][0]), b[1] + d * (normales[0][1] + normales[1][1])))
    return nuevo


def piezas_caja(o):
    """Lista de (nombre, contorno sin kerf, ancho, alto, grabar_nombre)."""
    t, f = o["grosor"], o["dedo"]
    X, Y, Z = o["largo"], o["ancho"], o["alto"]
    if o["interior"]:
        X, Y, Z = X + 2 * t, Y + 2 * t, Z + t
    lista = [
        ("fondo", pieza(X, Y, "AAAA", f, t), X, Y, False),
        ("frente", pieza(X, Z, "BALA", f, t), X, Z, o["tapa"] == "ninguna"),
        ("trasera", pieza(X, Z, "BALA", f, t), X, Z, False),
        ("costado", pieza(Y, Z, "BBLB", f, t), Y, Z, False),
        ("costado", pieza(Y, Z, "BBLB", f, t), Y, Z, False),
    ]
    if o["tapa"] == "suelta":
        gx, gy = X - 2 * t - 2 * o["holgura"], Y - 2 * t - 2 * o["holgura"]
        rect = lambda w, h: [(0, 0), (w, 0), (w, h), (0, h)]
        lista += [("tapa", rect(X, Y), X, Y, True), ("guia de tapa", rect(gx, gy), gx, gy, False)]
    return lista, (X, Y, Z)


def acomodar(medidas, hoja):
    """Filas sencillas, de la pieza más alta a la más baja. Devuelve [(hoja, x, y)] por pieza."""
    W, H = hoja
    orden = sorted(range(len(medidas)), key=lambda i: -medidas[i][1])
    lugares, x, y, fila, h_i = [None] * len(medidas), ORILLA, ORILLA, 0, 0
    for i in orden:
        w, h = medidas[i]
        if w > W - 2 * ORILLA or h > H - 2 * ORILLA:
            raise ValueError(f"una pieza de {w:.0f} x {h:.0f} mm no cabe en la hoja de {W:.0f} x {H:.0f} mm")
        if x + w > W - ORILLA:
            x, y, fila = ORILLA, y + fila + SEPARACION, 0
        if y + h > H - ORILLA:
            x, y, fila, h_i = ORILLA, ORILLA, 0, h_i + 1
        lugares[i] = (h_i, x, y)
        x, fila = x + w + SEPARACION, max(fila, h)
    return lugares


def generar(pedidos, carpeta):
    nombres, hechos = salida.Nombres(), []
    for o in pedidos:
        try:
            hoja = tuple(float(v) for v in o["tablero"].lower().split("x"))
            assert len(hoja) == 2
        except (ValueError, AssertionError):
            raise ValueError(f"--tablero '{o['tablero']}': usa ANCHOxALTO, por ejemplo 300x200")
        lista, (X, Y, Z) = piezas_caja(o)
        k = o["kerf"] / 2
        contornos = [compensar(p, k) for _, p, *_ in lista]
        medidas = [(w + 2 * k, h + 2 * k) for _, _, w, h, _ in lista]
        lugares = acomodar(medidas, hoja)
        base = nombres(o["nombre"], "caja")
        for numero in range(max(l[0] for l in lugares) + 1):
            doc = Documento(*hoja, titulo=f"Caja {o['nombre']} {X:.0f}x{Y:.0f}x{Z:.0f} mm, MDF {o['grosor']} mm")
            doc.capa("grabado")
            doc.guia(0, 0, *hoja)
            for (nombre, _, w, h, grabar), p, (hn, x, y) in zip(lista, contornos, lugares):
                if hn != numero:
                    continue
                doc.corte("corte", [(px + x + k, py + y + k) for px, py in p])
                if grabar:
                    m = o["margen_texto"] + (o["grosor"] if nombre == "frente" else 0)
                    doc.texto("grabado", o["nombre"], (x + k + m, y + k + m, w - 2 * m, h - 2 * m), o["fuente"])
            sufijo = f"_hoja{numero + 1}" if max(l[0] for l in lugares) else ""
            hechos.append(doc.guardar(carpeta / f"caja_{base}{sufijo}.svg"))
            hechos.append(doc.guardar_laser(carpeta / f"caja_{base}{sufijo}_laser.svg"))
        print(f"OK  caja  {o['nombre']}  exterior {X:.0f} x {Y:.0f} x {Z:.0f} mm  "
              f"({len(lista)} piezas, kerf {o['kerf']} mm)")
    return hechos
