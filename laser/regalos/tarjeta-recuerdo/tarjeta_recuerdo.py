#!/usr/bin/env python3
"""
tarjeta_recuerdo.py - Tarjetas de recuerdo tamaño crédito (86 x 54 mm) para láser.

Lee uno o varios .json (uno por persona) y los acomoda en un lote. Produce:
  frente_foto.png   los retratos, para grabar como imagen
  frente.svg        letras y marco (negro) + contorno de la tarjeta
  reverso.svg       mensaje y QR (negro) + contorno de la tarjeta
  plantilla.svg     solo aluminio: base de MDF con huecos para acomodar
  vista.png         cómo debería verse; no se graba
  lote.json         seed, tipografías y recorte usados, para repetirlo igual
Todos miden lo mismo: al importarlos, céntralos en el mismo punto.

Ejemplos:
  python tarjeta_recuerdo.py papa.json                              # marco al azar; dice qué seed tocó
  python tarjeta_recuerdo.py papa.json --seed 7                     # siempre el mismo marco
  python tarjeta_recuerdo.py --muestras 24                          # hoja con los seeds 1 a 24 para elegir
  python tarjeta_recuerdo.py papa.json --seed 7 --estilo guia       # el azar, dentro de un estilo
  python tarjeta_recuerdo.py papa.json --marco greca-clasico        # los marcos de la primera versión
  python tarjeta_recuerdo.py papa.json --fuente "Playfair Display" --fuente-reverso Caveat
  python tarjeta_recuerdo.py --fuentes play                         # busca tipografías instaladas
  python tarjeta_recuerdo.py papa.json --ia                         # "foto" es una foto normal: la dibuja en ComfyUI
  python tarjeta_recuerdo.py papa.json mama.json -m aluminio -o lote1

madera:   el láser oscurece. El contorno rojo es corte.
aluminio: tarjeta negra anodizada, el láser aclara. Retrato y QR salen
          invertidos a propósito. El contorno verde es guía: NO se graba.

En el .json también se pueden fijar "seed", "estilo", "marco", "fuente",
"fuente_reverso" y "recorte". Lo que se escribe en la terminal manda.
Con --ia se usa laser-foto-grafito-claude-008 (no está en este repo). Se busca
en ~/syncthing/archivos/scripts/dev y en ~/drafts/laser, o di dónde con --grafito.

Necesita: pip install -r requirements.txt (en la raíz del repo)
"""
import argparse
import hashlib
import json
import random
import shutil
import subprocess
import sys
from io import BytesIO
from math import atan2, comb, cos, pi, sin
from pathlib import Path

import numpy as np
import segno
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from shapely import affinity
from shapely.geometry import Polygon
from shapely.ops import unary_union

import marcos

W, H, R = 86, 54, 3            # tarjeta, mm
COLS, SEP = 3, 8               # tarjetas por fila y separación
PX = 20                        # píxeles por mm (0.05 mm)
MODULO = 0.9                   # mm por cuadrito del QR
LETRA_MIN = 1.5                # altura mínima de mayúscula, mm
OVALO = (21.2, 24.6, 13.2, 17.4)   # centro x, y, radios
AQUI = Path(__file__).resolve().parent
MAX_CAMA = (305, 381)
GRAFITO = [Path("~/syncthing/archivos/scripts/dev"), Path("~/drafts/laser")]
# Retrato reducido de laser-foto-grafito, a la resolución de la tarjeta. La espera es larga por si hay cola.
REDUCIDA = ["--mini", "--intervalo", f"{1 / PX:g}", "--espera", "120"]


class Error(Exception):
    pass


# ---------- letras ----------
# papel de cada letra -> (peso, cursiva)
PAPELES = {"normal": (400, False), "media": (500, False), "negrita": (700, False), "cursiva": (400, True)}
PROPIAS = {"normal": "Caladea-Regular.ttf", "media": "Inter-Medium.otf",
           "negrita": "Caladea-Bold.ttf", "cursiva": "Caladea-Italic.ttf"}


class Letra:
    """Un archivo de fuente, con su peso si es variable."""

    def __init__(self, ruta, indice=0, peso=400):
        try:
            self.f = TTFont(ruta, fontNumber=indice)
        except Exception as e:
            raise Error(f"no pude abrir la tipografía {ruta}: {e}")
        lugar = {}
        if "fvar" in self.f:
            for eje in self.f["fvar"].axes:
                if eje.axisTag == "wght":
                    lugar["wght"] = min(max(peso, eje.minValue), eje.maxValue)
        self.g, self.c, self.hechas = self.f.getGlyphSet(location=lugar), self.f.getBestCmap() or {}, {}
        if ord("H") not in self.c:
            raise Error(f"{ruta} no trae letras normales")
        self.cap = self.forma("H").bounds[3]

    def forma(self, ch):
        """Contorno del glifo como figura, uniendo trazos encimados."""
        if ch not in self.hechas:
            pen = DecomposingRecordingPen(self.g)
            self.g[self.c[ord(ch)]].draw(pen)
            anillos, p = [], []
            for op, v in pen.value:
                if op == "moveTo":
                    p = [v[0]]
                elif op == "lineTo":
                    p.append(v[0])
                elif op == "curveTo":
                    p += curva([p[-1], *v])
                elif op == "qCurveTo":
                    v = list(v)
                    if v[-1] is None:        # contorno sin puntos sobre la curva
                        v[-1] = tuple((m + n) / 2 for m, n in zip(v[-2], v[0]))
                        p = [v[-1]]
                    for k in range(len(v) - 1):
                        fin = v[k + 1] if k == len(v) - 2 else tuple((m + n) / 2 for m, n in zip(v[k], v[k + 1]))
                        p += curva([p[-1], v[k], fin])
                elif len(p) > 2:
                    anillos.append(p)
            anillos = [(Polygon(q), sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]))) for q in anillos]
            if anillos:
                signo = max(anillos, key=lambda t: abs(t[1]))[1] > 0
                lleno = unary_union([q.buffer(0) for q, s in anillos if (s > 0) == signo])
                vacio = unary_union([q.buffer(0) for q, s in anillos if (s > 0) != signo])
                self.hechas[ch] = lleno.difference(vacio)
            else:
                self.hechas[ch] = Polygon()
        return self.hechas[ch]


def curva(p, n=7):
    k = len(p) - 1
    return [tuple(sum(comb(k, i) * (1 - t) ** (k - i) * t ** i * p[i][e] for i in range(k + 1)) for e in (0, 1))
            for t in (j / n for j in range(1, n + 1))]


FORMATOS = ("TrueType", "CFF")          # las Type 1 (.pfb, .t1) no se pueden leer


def instaladas(texto=""):
    if not shutil.which("fc-list"):
        raise Error("falta fc-list (paquete fontconfig); usa la ruta de un archivo .ttf u .otf")
    r = subprocess.run(["fc-list", "-f", "%{fontformat}|%{family}\n"], capture_output=True, text=True).stdout
    nombres = [l.split("|", 1)[1] for l in r.splitlines() if l.split("|", 1)[0] in FORMATOS]
    return sorted({n.split(",")[0].replace("\\", "") for n in nombres if texto.lower() in n.lower()})


def propia(papel):
    """Caladea e Inter: de la carpeta fuentes/ o instaladas. Si faltan, la más parecida, con aviso."""
    local = AQUI / "fuentes" / PROPIAS[papel]
    if local.is_file():
        return Letra(local)
    quiero = PROPIAS[papel].split("-")[0]
    if shutil.which("fc-list"):
        hay = instaladas()
        for nombre in (quiero, "Noto Serif", "DejaVu Serif", "Liberation Serif", "Ubuntu"):
            if nombre in hay:
                if nombre != quiero:
                    print(f"Aviso: falta la tipografía {quiero}; uso {nombre}. Mira el README.", file=sys.stderr)
                return familia(nombre)[papel]
    raise Error(f"falta la tipografía {quiero}: copia {PROPIAS[papel]} a {local.parent} o usa --fuente")


def familia(nombre):
    """Carga los cuatro papeles de una familia: propia, archivo o instalada en el sistema."""
    if not nombre:
        return {k: propia(k) for k in PROPIAS}
    ruta = Path(nombre).expanduser()
    if ruta.suffix.lower() in (".ttf", ".otf", ".ttc"):
        if not ruta.is_file():
            raise Error(f"no existe la tipografía {ruta}")
        return {k: Letra(ruta, 0, p) for k, (p, _) in PAPELES.items()}
    casi = instaladas(nombre)
    exacta = next((f for f in casi if f.lower() == nombre.lower()), None)
    if not exacta:
        raise Error(f"no está instalada la tipografía {nombre!r}" + (f"; parecidas: {', '.join(casi[:8])}" if casi else ""))
    out = {}
    for k, (peso, cursiva) in PAPELES.items():
        fc = {400: 80, 500: 100, 700: 200}[peso]
        r = subprocess.run(["fc-match", "-a", "-f", "%{fontformat}|%{index}|%{file}\n", f"{exacta}:weight={fc}:slant={100 if cursiva else 0}"],
                           capture_output=True, text=True).stdout
        _, indice, archivo = next(l for l in r.splitlines() if l.startswith(FORMATOS)).split("|", 2)
        out[k] = Letra(archivo, int(indice) & 0xFFFF, peso)
    return out


def ancho(texto, fuente, alto):
    for ch in texto:
        if ord(ch) not in fuente.c:
            raise Error(f"la letra {ch!r} no existe en la tipografía ({texto!r}); quita emojis o cambia de fuente")
    return sum(fuente.g[fuente.c[ord(ch)]].width for ch in texto) * alto / fuente.cap


def texto(t, x, y, fuente, alto, ancla="i", cabe=None):
    """Texto como trazos. alto = altura de mayúscula en mm; y = línea base."""
    if cabe:
        while ancho(t, fuente, alto) > cabe:
            alto -= 0.05
            if alto < LETRA_MIN:
                raise Error(f"no cabe y quedaría ilegible, acórtalo o usa una letra más angosta: {t!r}")
    s, w = alto / fuente.cap, ancho(t, fuente, alto)
    x -= {"i": 0, "c": w / 2, "d": w}[ancla]
    out = []
    for ch in t:
        out.append(affinity.affine_transform(fuente.forma(ch), [s, 0, 0, -s, x, y]))
        x += fuente.g[fuente.c[ord(ch)]].width * s
    return figura(unary_union(out))


def figura(g):
    """Figura de shapely -> path de SVG con sus huecos."""
    d = ""
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and not p.is_empty:
            d += "".join(poli(list(a.coords)[:-1]) for a in [p.exterior, *p.interiors])
    return fig(d)


def parrafo(t, fuente, alto, cabe):
    lineas, act = [], ""
    for p in t.split():
        if act and ancho(act + " " + p, fuente, alto) > cabe:
            lineas.append(act)
            act = p
        else:
            act = (act + " " + p).strip()
    return lineas + [act]


# ---------- figuras (todas rellenas, relleno par-impar) ----------
def fig(d):
    return f'<path fill-rule="evenodd" d="{d}"/>'


def poli(pts):
    return "M" + "L".join(f"{x:.3f} {y:.3f}" for x, y in pts) + "Z"


def caja(x, y, w, h, r=0):
    if not r:
        return f"M{x:.3f} {y:.3f}h{w:.3f}v{h:.3f}h{-w:.3f}Z"
    a = f"a{r:g} {r:g} 0 0 1 "
    return (f"M{x+r:.3f} {y:.3f}h{w-2*r:.3f}{a}{r:g} {r:g}v{h-2*r:.3f}{a}{-r:g} {r:g}"
            f"h{-(w-2*r):.3f}{a}{-r:g} {-r:g}v{-(h-2*r):.3f}{a}{r:g} {-r:g}Z")


def aro(x, y, w, h, r, g):
    return caja(x, y, w, h, r) + caja(x + g, y + g, w - 2 * g, h - 2 * g, max(r - g, 0))


def elipse(cx, cy, a, b=None):
    b = b or a
    return f"M{cx-a:.3f} {cy:.3f}a{a:g} {b:g} 0 1 0 {2*a:g} 0a{a:g} {b:g} 0 1 0 {-2*a:g} 0Z"


def petalo(x, y, ang, largo, gordo, desde=0.0):
    p = lambda u, v: (x + u * cos(ang) - v * sin(ang), y + u * sin(ang) + v * cos(ang))
    a, b, c1, c2 = p(desde, 0), p(largo, 0), p((desde + largo) / 2, gordo), p((desde + largo) / 2, -gordo)
    return "M%.3f %.3fQ%.3f %.3f %.3f %.3fQ%.3f %.3f %.3f %.3fZ" % (*a, *c1, *b, *c2, *a)


def flor(x, y, r):
    return elipse(x, y, r * .2) + "".join(petalo(x, y, i * pi / 4, r, r * .36, r * .3) for i in range(8))


def lados(ini):
    """Los 4 lados de la banda: largo útil y función (avance, profundidad) -> x, y."""
    return [(W - 2 * ini, lambda u, v: (ini + u, v)), (H - 2 * ini, lambda u, v: (W - v, ini + u)),
            (W - 2 * ini, lambda u, v: (W - ini - u, H - v)), (H - 2 * ini, lambda u, v: (v, H - ini - u))]


def marco_clasico(tipo):
    """Los marcos fijos de la primera versión."""
    if tipo == "flores-clasico":
        d, esq = "", 7.6
        for largo, f in lados(esq):
            for v in (1.5, 4.6):       # líneas que se interrumpen en las flores
                d += poli([f(0, v), f(largo, v), f(largo, v + .25), f(0, v + .25)])
            n = round(largo / 3.2)
            p = largo / n
            (x, y), (x2, y2) = f(0, 0), f(1, 0)
            a = atan2(y2 - y, x2 - x)
            for i in range(n):         # guía de hojas
                x, y = f(i * p + p / 2, 3.17)
                d += petalo(x, y, a + .62, 1.55, .5, .25) + petalo(x, y, a - .62, 1.55, .5, .25)
                d += petalo(x, y, a + pi, 1.3, .3, .15)
        for x in (4.2, W - 4.2):
            for y in (4.2, H - 4.2):
                d += flor(x, y, 2.9)
        return [fig(d)]
    d = aro(1.5, 1.5, W - 3, H - 3, 2, .25)
    if tipo == "sencillo":
        return [fig(d + aro(2.3, 2.3, W - 4.6, H - 4.6, 1.4, .2))]
    d += aro(4.6, 4.6, W - 9.2, H - 9.2, .6, .25)
    if tipo == "greca-clasico":
        esq = 4.6
        # greca escalonada: gancho en una cuadrícula de 6 x 5
        g = ["111110", "100010", "101010", "101110", "100000"]
        for largo, f in lados(esq):
            n = round(largo / 2.6)
            p = largo / n
            u, v = p / 6, 2.1 / 5
            for i in range(n):
                for fila, s in enumerate(g):
                    j = 0
                    while j < 6:
                        if s[j] == "1":
                            k = j
                            while k < 6 and s[k] == "1":
                                k += 1
                            a, b = i * p + j * u, 2.15 + fila * v
                            d += poli([f(a, b), f(i * p + k * u, b), f(i * p + k * u, b + v), f(a, b + v)])
                            j = k
                        else:
                            j += 1
        return [fig(d)]
    raise Error(f"marco desconocido: {tipo} ({', '.join(marcos.FIJOS)})")


def contorno_celdas(m, x0, y0, t):
    """Une los cuadritos del QR en contornos cerrados, sin costuras entre filas."""
    sig = {}
    n, k = m.shape
    en = lambda i, j: 0 <= i < n and 0 <= j < k and m[i, j]
    for i in range(n):
        for j in range(k):
            if m[i, j]:
                for a, b, (vi, vj) in (((j, i), (j+1, i), (i-1, j)), ((j+1, i), (j+1, i+1), (i, j+1)),
                                       ((j+1, i+1), (j, i+1), (i+1, j)), ((j, i+1), (j, i), (i, j-1))):
                    if not en(vi, vj):
                        sig.setdefault(a, []).append(b)
    d = ""
    while sig:
        a = ini = next(iter(sig))
        pts = [a]
        while True:
            b = sig[a].pop()
            if not sig[a]:
                del sig[a]
            if b == ini:
                break
            pts.append(b)
            a = b
        d += poli([(x0 + x * t, y0 + y * t) for x, y in pts])
    return d


# ---------- caras ----------
def cara_frente(c, material, letra, marco):
    cx, cy, a, b = OVALO
    el = [marco]
    if c["marco"]:
        d = elipse(cx, cy, a + .65, b + .65) + elipse(cx, cy, a + .35, b + .35)
        n = 44
        d += "".join(elipse(cx + (a + 1.45) * cos(2*pi*i/n), cy + (b + 1.45) * sin(2*pi*i/n), .32) for i in range(n))
        el.append(fig(d))
    else:
        el.append(figura(marcos.ovalo(cx, cy, a, b, c["seed"])))
    el.append(texto(c.get("vigencia", "Vigencia: para siempre"), cx, 47.2, letra["cursiva"], 1.7, "c", cabe=29))
    x, tope = 38.4, W - 6.4
    w = tope - x
    el.append(texto(c["nombre"], x, 10.6, letra["negrita"], 3.7, cabe=w))
    el.append(texto(c["titulo"], x, 14.4, letra["cursiva"], 2, cabe=w))
    el.append(fig(caja(x, 15.9, w, .2)))
    datos = c["datos"]
    if not 1 <= len(datos) <= 5:
        raise Error("pon de 1 a 5 datos")
    paso = min(31.2 / len(datos), 7.6)
    for i, (et, val) in enumerate(datos):
        y = 15.9 + i * paso + (paso - 6.24) / 2
        el.append(texto(et, x, y + 2.75, letra["media"], 1.5, cabe=w))
        el.append(texto(val, x, y + 5.55, letra["negrita"], 2.05, cabe=w))
    return el


def cara_reverso(c, material, letra, marco):
    el = [marco]
    q = segno.make(c["url"], error="q", micro=False, boost_error=False)
    m = np.array([list(f) for f in q.matrix], bool)
    lado = len(m) * MODULO
    libre = 4 * MODULO
    if lado + 2 * libre > 37:
        raise Error(f"la dirección es muy larga para el QR ({len(c['url'])} letras): usa una corta")
    x0, y0 = W - 6.4 - libre - lado, 6.4 + libre
    d = contorno_celdas(m, x0, y0, MODULO)
    if material == "aluminio":     # se graba el fondo; los cuadritos quedan negros
        d += caja(x0 - libre, y0 - libre, lado + 2 * libre, lado + 2 * libre)
    el.append(fig(d))
    cq, by = x0 + lado / 2, y0 + lado + libre
    ax = lado + 2 * libre - 1
    el.append(texto(c.get("pie_qr", "Escanéame"), cq, by + 3.1, letra["negrita"], 1.9, "c", cabe=ax))
    visible = c["url"].split("://")[-1].lower()
    el.append(texto(visible, cq, by + 6.2, letra["media"], 1.5, "c", cabe=ax))
    x, w = 7.2, x0 - libre - 7.2 - 1.2
    alto = 2.6
    while True:
        ls = parrafo(c["mensaje"], letra["cursiva"], alto, w)
        paso = alto * 1.95
        if len(ls) * paso <= 27 and all(ancho(l, letra["cursiva"], alto) <= w for l in ls):
            break
        alto -= .05
        if alto < 1.7:
            raise Error("el mensaje es muy largo, acórtalo")
    total = len(ls) * paso + 5.6
    y = 6 + (36 - total) / 2 + alto
    for l in ls:
        el.append(texto(l, x, y, letra["cursiva"], alto))
        y += paso
    el.append(fig(caja(x, y - .6, 9, .2)))
    el.append(texto(c["firma"], x, y + 3.4, letra["negrita"], 2, cabe=w))
    el.append(texto("Recuerdo familiar.", x, 44.4, letra["media"], 1.5, cabe=w))
    el.append(texto("Sin validez oficial.", x, 47, letra["media"], 1.5, cabe=w))
    return el


def abrir(ruta):
    im = ImageOps.exif_transpose(Image.open(ruta)).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")


def recortar(im, rec, holgura=1.0):
    """rec = [centro x, centro y, alto] como fracción de la imagen."""
    fx, fy, fa = rec
    alto = fa * im.height * holgura
    an = alto * OVALO[2] / OVALO[3]
    lienzo = Image.new("RGB", (round(an), round(alto)), "white")
    lienzo.paste(im, (-round(fx * im.width - an / 2), -round(fy * im.height - alto / 2)))
    return lienzo


def buscar_cara(im):
    """Encuadra la cabeza en un dibujo de fondo blanco: parte de arriba de la silueta."""
    ch = im.convert("L")
    ch.thumbnail((400, 400))
    m = np.asarray(ch.filter(ImageFilter.MedianFilter(5))) < 225
    filas = np.nonzero(m.sum(1) > ch.width * .02)[0]
    if not len(filas):
        raise Error("el retrato está vacío; revisa la imagen o pon \"recorte\" en el .json")
    y0, ancho_max, x0, x1 = filas[0], 0, ch.width, 0
    for y in range(y0, ch.height):
        x = np.nonzero(m[y])[0]
        if len(x):
            x0, x1 = min(x0, x[0]), max(x1, x[-1])
            ancho_max = max(ancho_max, x1 - x0)
        if y - y0 >= 1.3 * ancho_max and y - y0 > 10:
            break
    alto = (y - y0) * 1.32
    return [round(float(v), 3) for v in ((x0 + x1) / 2 / ch.width, (y0 - alto * .06 + alto / 2) / ch.height, alto / ch.height)]


def dibujar(foto, a, zona=None):
    """Pasa la foto por el script de grafito, en chico. Guarda el resultado para no repetir la IA.
    zona = x, y, ancho y alto en % de la foto; sin ella, el otro script busca el rostro."""
    guion = a.grafito or next((g for d in GRAFITO for g in sorted(d.expanduser().glob(
        "laser-foto-grafito-claude-*/laser-foto-grafito-claude-*.py"))), None)
    if not guion or not guion.is_file():
        raise Error("no encuentro laser-foto-grafito-claude-008; di dónde está con --grafito")
    b = BytesIO()
    foto.save(b, "PNG")
    args = [*REDUCIDA, *(["--recorte", *(f"{v:.3f}" for v in zona)] if zona else []), *(["--sin-ia"] if a.sin_ia else []), *(["--semilla", str(a.semilla_ia)] if a.semilla_ia is not None else []),
            *(["--comfy", a.comfy] if a.comfy else [])]
    clave = hashlib.sha256(b.getvalue() + " ".join(args).encode()).hexdigest()[:12]
    d = a.salida / "dibujos"
    listo = d / clave / "retrato_mini.png"
    if a.redibujar or not listo.is_file():
        (d / clave).mkdir(parents=True, exist_ok=True)
        ent = d / clave / "retrato.png"
        ent.write_bytes(b.getvalue())
        r = subprocess.run([sys.executable, str(guion), str(ent), "--salida", str(d / clave), *args])
        if r.returncode or not listo.is_file():
            raise Error("no salió el dibujo; el motivo está arriba")
    else:
        print(f"Uso el dibujo ya hecho ({clave}); para repetirlo: --redibujar")
    return abrir(listo)


def retrato(c, base, a):
    """Retrato del tamaño de la tarjeta: negro = donde quema el láser."""
    im = abrir(base / Path(c["foto"]).expanduser())
    rec = c.get("recorte")
    if a.ia:
        zona = None
        if rec:                    # se dibuja solo la cara, con 12 % de holgura
            fx, fy, alto = rec[0], rec[1], rec[2] * 1.12
            an = alto * im.height * OVALO[2] / OVALO[3] / im.width
            zona, rec = [100 * v for v in (fx - an / 2, fy - alto / 2, an, alto)], [.5, .5, 1 / 1.12]
        else:
            c["recorte"] = None    # el encuadre sale del dibujo ya recortado: no sirve para la foto
        im = dibujar(im, a, zona)
    if not rec:
        rec = buscar_cara(im)
        if not a.ia:
            c["recorte"] = rec
    lienzo, material = recortar(im, rec).convert("L"), a.material
    cx, cy, rx, ry = (round(v * PX) for v in OVALO)
    r = lienzo.resize((2 * rx, 2 * ry), Image.LANCZOS)
    r = ImageOps.autocontrast(r, cutoff=(1, 0)).filter(ImageFilter.UnsharpMask(3, 90, 2))
    if material == "aluminio":
        r = ImageOps.invert(r)
    masc = Image.new("L", (8 * rx, 8 * ry), 0)
    ImageDraw.Draw(masc).ellipse((0, 0, 8 * rx - 1, 8 * ry - 1), fill=255)
    out = Image.new("L", (W * PX, H * PX), 255)
    out.paste(r, (cx - rx, cy - ry), masc.resize(r.size, Image.LANCZOS))
    return out


# ---------- salida ----------
def svg(ruta, tam, caras, contorno, color, nombre_contorno):
    A, B = tam
    s = [f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" '
         f'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{A:g}mm" height="{B:g}mm" viewBox="0 0 {A:g} {B:g}">']
    if caras:
        s.append('<g inkscape:groupmode="layer" inkscape:label="1-grabado" id="grabado" fill="#000000" stroke="none">')
        for (x, y), el in caras:
            s.append(f'<g transform="translate({x:g} {y:g})">' + "\n".join(el) + "</g>")
        s.append("</g>")
    s.append(f'<g inkscape:groupmode="layer" inkscape:label="{nombre_contorno}" id="contorno" fill="none" '
             f'stroke="{color}" stroke-width="0.1">' + "\n".join(contorno) + "</g>\n</svg>\n")
    Path(ruta).write_text("\n".join(s), encoding="utf-8")


def vista(d, material):
    try:
        import cairosvg
    except (ImportError, OSError):
        print("Sin cairosvg: no se hizo vista.png")
        return
    fondo, quema = ((205, 166, 118), (62, 36, 20)) if material == "madera" else ((30, 30, 33), (208, 208, 204))
    caras = []
    for nombre in ("frente", "reverso"):
        foto = Image.open(d / "frente_foto.png")
        s = (d / f"{nombre}.svg").read_text(encoding="utf-8")
        b = cairosvg.svg2png(bytestring=s.encode(), output_width=foto.width, output_height=foto.height, background_color="white")
        g = np.asarray(Image.open(BytesIO(b)).convert("L"))
        if nombre == "frente":
            g = np.minimum(g, np.asarray(foto))
        t = (g / 255.0)[..., None]
        caras.append((t * np.array(fondo) + (1 - t) * np.array(quema)).astype("uint8"))
    raya = np.full((40, caras[0].shape[1], 3), 255, "uint8")
    Image.fromarray(np.vstack([caras[0], raya, caras[1]])).save(d / "vista.png")


def hoja_muestras(n, desde, estilo, salida):
    """Hoja con los marcos de varios seeds, para escoger."""
    import cairosvg
    cols, pw, ph = 4, 90, 63
    filas = -(-n // cols)
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cols*pw+4} {filas*ph+4}"><rect width="100%" height="100%" fill="#fff"/>']
    f = propia("media")
    for i in range(n):
        sem = desde + i
        g, desc = marcos.generar(W, H, sem, estilo)
        ov = marcos.ovalo(*OVALO, sem)
        s.append(f'<g transform="translate({i%cols*pw+4} {i//cols*ph+4})"><path d="{caja(0, 0, W, H, R)}" fill="#dcbf95"/>'
                 f'<g fill="#3e2414">{figura(g)}{figura(ov)}{texto(f"seed {sem}", 40, 26, f, 4)}{texto(desc.split(",")[0], 40, 32, f, 2.4)}</g></g>')
    s.append("</svg>")
    salida.mkdir(parents=True, exist_ok=True)
    ruta = salida / f"muestras_{desde}-{desde+n-1}{'_' + estilo if estilo else ''}.png"
    cairosvg.svg2png(bytestring="".join(s).encode(), write_to=str(ruta), output_width=2400)
    print(f"Muestras en {ruta}")


def correr(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("json", nargs="*", type=Path, help="un .json por persona")
    p.add_argument("-m", "--material", choices=["madera", "aluminio"], default="madera")
    p.add_argument("-o", "--salida", type=Path, default=Path("salida"))
    g = p.add_argument_group("marco")
    g.add_argument("--seed", type=int, help="número del marco; sin él sale uno al azar")
    g.add_argument("--estilo", choices=marcos.ESTILOS, help="limita el azar a un estilo")
    g.add_argument("--marco", choices=marcos.FIJOS, help="marco fijo, sin azar")
    g.add_argument("--muestras", type=int, metavar="N", help="solo saca una hoja con N marcos, desde --seed (o 1)")
    g = p.add_argument_group("tipografía")
    g.add_argument("--fuente", help="para el frente: nombre instalado o archivo .ttf/.otf")
    g.add_argument("--fuente-reverso", help="para el reverso; si falta, usa la del frente")
    g.add_argument("--fuentes", nargs="?", const="", metavar="BUSCA", help="lista las tipografías instaladas")
    g = p.add_argument_group("retrato con ComfyUI")
    g.add_argument("--ia", action="store_true", help="convierte la foto en dibujo antes de grabar")
    g.add_argument("--sin-ia", action="store_true", help="con --ia: dibuja con filtros, para probar con la torre apagada")
    g.add_argument("--redibujar", action="store_true", help="repite el dibujo aunque ya exista")
    g.add_argument("--semilla-ia", type=int, help="semilla de ComfyUI (no es la del marco)")
    g.add_argument("--comfy", help="dirección directa de ComfyUI, en vez de ssh")
    g.add_argument("--grafito", type=Path, help="ruta de laser-foto-grafito-claude-008.py")
    a = p.parse_args(argv)
    if a.fuentes is not None:
        print("\n".join(instaladas(a.fuentes)) or "ninguna")
        return
    if a.muestras:
        return hoja_muestras(a.muestras, a.seed if a.seed is not None else 1, a.estilo, a.salida)
    if not a.json:
        p.error("falta el .json de la persona (o usa --muestras o --fuentes)")
    a.ia = a.ia or a.sin_ia
    n, cols = len(a.json), min(len(a.json), COLS)
    filas = -(-n // cols)
    tam = (cols * W + (cols - 1) * SEP, filas * H + (filas - 1) * SEP)
    if tam[0] + 20 > MAX_CAMA[0] or tam[1] + 20 > MAX_CAMA[1]:
        raise Error("son demasiadas tarjetas para la cama: haz dos lotes")
    pos = [((i % cols) * (W + SEP), (i // cols) * (H + SEP)) for i in range(n)]
    frentes, reversos, foto, datos = [], [], Image.new("L", (tam[0] * PX, tam[1] * PX), 255), []
    for ruta, xy in zip(a.json, pos):
        try:
            c = json.loads(ruta.read_text(encoding="utf-8"))
            if a.marco or a.estilo or a.seed is not None:      # la terminal manda sobre el .json
                c["marco"] = a.marco
            c["marco"] = c.get("marco")
            c["estilo"] = a.estilo or c.get("estilo")
            c["seed"] = a.seed if a.seed is not None else c.get("seed", random.randrange(1, 10000))
            c["fuente"] = a.fuente or c.get("fuente")
            c["fuente_reverso"] = a.fuente_reverso or (a.fuente if a.fuente else c.get("fuente_reverso")) or c["fuente"]
            if c["marco"]:
                marco, desc = marco_clasico(c["marco"])[0], c["marco"]
            else:
                if c["estilo"] and c["estilo"] not in marcos.ESTILOS:
                    raise Error(f"estilo desconocido: {c['estilo']} ({', '.join(marcos.ESTILOS)})")
                forma, desc = marcos.generar(W, H, c["seed"], c["estilo"])
                marco, desc = figura(forma), f"seed {c['seed']}: {desc}"
            frente = familia(c["fuente"])
            reverso = frente if c["fuente_reverso"] == c["fuente"] else familia(c["fuente_reverso"])
            frentes.append((xy, cara_frente(c, a.material, frente, marco)))
            reversos.append((xy, cara_reverso(c, a.material, reverso, marco)))
            foto.paste(retrato(c, ruta.parent, a), (xy[0] * PX, xy[1] * PX))
            datos.append({"json": str(ruta), "material": a.material,
                          **{k: c[k] for k in ("seed", "estilo", "marco", "fuente", "fuente_reverso", "recorte")}})
            print(f"{ruta.name}: {desc}")
        except KeyError as e:
            raise Error(f"{ruta}: falta el campo {e}")
        except (Error, OSError, ValueError) as e:
            raise Error(f"{ruta}: {e}")
    a.salida.mkdir(parents=True, exist_ok=True)
    cont = [f'<path d="{caja(x, y, W, H, R)}"/>' for x, y in pos]
    color, nom = ("#ff0000", "2-corte") if a.material == "madera" else ("#00a000", "guia-NO-GRABAR")
    svg(a.salida / "frente.svg", tam, frentes, cont, color, nom)
    svg(a.salida / "reverso.svg", tam, reversos, cont, "#00a000", "guia-NO-GRABAR")
    foto.save(a.salida / "frente_foto.png", dpi=(PX * 25.4,) * 2)
    if a.material == "aluminio":
        M, h = 10, .2          # margen de la base y holgura por lado
        hue = [f'<path d="{caja(x + M - h, y + M - h, W + 2*h, H + 2*h, R)}"/>' for x, y in pos]
        hue += [f'<path d="{caja(0, 0, tam[0] + 2*M, tam[1] + 2*M, 3)}"/>']
        svg(a.salida / "plantilla.svg", (tam[0] + 2*M, tam[1] + 2*M), [], hue, "#ff0000", "corte")
    (a.salida / "lote.json").write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    vista(a.salida, a.material)
    print(f"Listo: {n} tarjeta(s), {tam[0]} x {tam[1]} mm, en {a.salida}")


def main(argv=None):
    """Devuelve 0 si todo salió bien, para llamarlo desde otros scripts."""
    try:
        correr(argv)
        return 0
    except Error as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
