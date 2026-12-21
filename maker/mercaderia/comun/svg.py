"""Documento SVG en milímetros (1 unidad = 1 mm), con capas de Inkscape.

Colores de láser (Falcon A1 / Falcon Design Studio / LightBurn separan por color):
  CORTE    rojo,  trazo fino, sin relleno   -> cortar
  GRABADO  negro, relleno                   -> grabar (rellenar)
  MARCA    azul,  trazo fino                -> marcar sin cortar (línea de doblez, guía física)
  GUIA     cian, capa "guia (no grabar)"    -> solo para ver; no va en el archivo para láser

Flujo típico de un producto:
    doc = Documento(200, 100)
    doc.corte("piezas", [(0, 0), (200, 0), (200, 100), (0, 100)])
    doc.texto("grabado", "Ana", caja=(10, 10, 180, 80), familia="Hello Autumn")
    doc.guardar(ruta)                 # editable: texto vivo + guías
    doc.guardar_laser(ruta_laser)     # texto convertido a trazos, sin guías (necesita Inkscape)
"""
import base64
import math
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from . import programas

CORTE, GRABADO, MARCA, GUIA = "#FF0000", "#000000", "#0000FF", "#00A0A0"
TRAZO = 0.1                 # mm: "hairline" para corte y marca
PX_POR_MM = 96 / 25.4       # Inkscape mide en px a 96 dpi
REF = 10.0                  # tamaño de letra con el que se mide (mm)
INTERLINEA = 1.1            # em, nombres en dos líneas ("Luis/Octavio")

_avisado = set()


def aviso_unico(texto):
    if texto not in _avisado:
        _avisado.add(texto)
        print(f"aviso: {texto}")


def n(v):
    return f"{v:.3f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def ruta_d(puntos, cerrar=True):
    d = "M " + " L ".join(f"{n(float(x))},{n(float(y))}" for x, y in puntos)
    return d + (" Z" if cerrar else "")


class Texto:
    def __init__(self, ident, texto, caja, familia, color, tam_max, estilo):
        self.id, self.lineas = ident, [l.strip() for l in texto.split("/") if l.strip()] or [texto]
        self.caja, self.familia, self.color, self.tam_max, self.estilo = caja, familia, color, tam_max, estilo
        self.tam, self.x, self.y = tam_max, caja[0] + caja[2] / 2, caja[1] + caja[3] / 2
        self.medida = None          # (x, y, ancho, alto) a tamaño REF con ancla en (0, 0)

    def xml(self, tam=None, x=None, y=None):
        tam = self.tam if tam is None else tam
        x, y = (self.x, self.y) if x is None else (x, y)
        estilo = (f"font-size:{n(float(tam))}px;font-family:{quoteattr(self.familia)[1:-1]};"
                  f"text-anchor:middle;fill:{self.color};stroke:none;{self.estilo}")
        partes = [f'<tspan x="{n(float(x))}" dy="{0 if i == 0 else INTERLINEA}em">{escape(l)}</tspan>'
                  for i, l in enumerate(self.lineas)]
        return (f'<text id="{self.id}" x="{n(float(x))}" y="{n(float(y))}" '
                f'style="{estilo}" xml:space="preserve">{"".join(partes)}</text>')


class Documento:
    def __init__(self, ancho, alto, titulo=""):
        self.ancho, self.alto, self.titulo = float(ancho), float(alto), titulo
        self.capas = {}             # nombre -> (es_guia, [elementos (str o Texto)])
        self.textos = []

    # ------------------------------------------------------------ dibujar
    def capa(self, nombre, guia=False):
        return self.capas.setdefault(nombre, (guia, []))[1]

    def corte(self, capa, puntos, color=CORTE):
        self.capa(capa).append(f'<path d="{ruta_d(puntos)}" style="fill:none;stroke:{color};'
                               f'stroke-width:{TRAZO}"/>')

    def linea(self, capa, puntos, color=MARCA, ancho=TRAZO, extra=""):
        self.capa(capa).append(f'<path d="{ruta_d(puntos, cerrar=False)}" style="fill:none;stroke:{color};'
                               f'stroke-width:{ancho};{extra}"/>')

    def rect(self, capa, x, y, w, h, relleno="none", borde=None, ancho=TRAZO, extra=""):
        trazo = f"stroke:{borde};stroke-width:{ancho}" if borde else "stroke:none"
        self.capa(capa).append(f'<rect x="{n(float(x))}" y="{n(float(y))}" width="{n(float(w))}" '
                               f'height="{n(float(h))}" style="fill:{relleno};{trazo};{extra}"/>')

    def guia(self, x, y, w, h):
        """Rectángulo punteado en la capa de guías (no se graba)."""
        self.capa("guia (no grabar)", guia=True)
        self.rect("guia (no grabar)", x, y, w, h, borde=GUIA, ancho=0.3, extra="stroke-dasharray:2,1")

    def texto(self, capa, texto, caja, familia, color=GRABADO, tam_max=200.0, estilo=""):
        """Texto centrado que crece hasta llenar 'caja' = (x, y, ancho, alto) sin pasar de tam_max (mm).
        '/' en el texto = salto de línea. El tamaño final se calcula en ajustar_textos()."""
        t = Texto(f"texto{len(self.textos) + 1}", texto, caja, familia, color, tam_max, estilo)
        self.textos.append(t)
        self.capa(capa).append(t)
        return t

    def imagen(self, capa, ruta, x, y, w, h):
        ruta = Path(ruta)
        tipo = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                ".svg": "image/svg+xml"}.get(ruta.suffix.lower(), "image/png")
        datos = base64.b64encode(ruta.read_bytes()).decode()
        self.capa(capa).append(f'<image x="{n(float(x))}" y="{n(float(y))}" width="{n(float(w))}" '
                               f'height="{n(float(h))}" preserveAspectRatio="xMidYMid meet" '
                               f'href="data:{tipo};base64,{datos}"/>')

    # ------------------------------------------------------------ texto a la medida
    def ajustar_textos(self):
        """Mide cada texto con Inkscape (fuente real) y lo escala para llenar su caja, centrado."""
        pendientes = [t for t in self.textos if t.medida is None]
        if not pendientes:
            return
        for t in pendientes:
            if not programas.fuente_instalada(t.familia):
                aviso_unico(f"la fuente '{t.familia}' no está instalada: se usará otra parecida. "
                            "Instálala para que el resultado sea el definitivo.")
        if programas.inkscape():
            cuerpo = "".join(t.xml(REF, 0, 0) for t in pendientes)
            with tempfile.TemporaryDirectory() as tmp:
                prueba = Path(tmp) / "medir.svg"
                prueba.write_text(self._envolver(cuerpo, 1000, 1000), encoding="utf-8")
                medidas = {}
                for linea in programas.correr_inkscape("--query-all", prueba).splitlines():
                    partes = linea.split(",")
                    if len(partes) == 5:
                        medidas[partes[0]] = [float(v) / PX_POR_MM for v in partes[1:]]
            for t in pendientes:
                t.medida = medidas.get(t.id)
        else:
            aviso_unico("sin Inkscape el tamaño del texto es aproximado (instálalo para medirlo bien)")
        for t in pendientes:
            if not t.medida or t.medida[2] <= 0:          # estimación: 0.55 em por letra
                largo = max(len(l) for l in t.lineas)
                alto = REF * (1 + INTERLINEA * (len(t.lineas) - 1))
                t.medida = (-0.275 * REF * largo, -0.75 * REF, 0.55 * REF * largo, alto)
            mx, my, mw, mh = t.medida
            cx, cy, cw, ch = t.caja
            t.tam = min(t.tam_max, REF * min(cw / mw, ch / mh))
            k = t.tam / REF
            t.x, t.y = cx + cw / 2 - (mx + mw / 2) * k, cy + ch / 2 - (my + mh / 2) * k

    # ------------------------------------------------------------ escribir
    def _envolver(self, cuerpo, ancho=None, alto=None):
        ancho, alto = ancho or self.ancho, alto or self.alto
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg" '
                'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
                f'width="{n(ancho)}mm" height="{n(alto)}mm" viewBox="0 0 {n(ancho)} {n(alto)}">\n'
                + (f"<title>{escape(self.titulo)}</title>\n" if self.titulo else "") + cuerpo + "\n</svg>\n")

    def xml(self, espejo=False, guias=True):
        self.ajustar_textos()
        bloques = []
        for i, (nombre, (es_guia, elementos)) in enumerate(self.capas.items(), 1):
            if es_guia and not guias:
                continue
            cuerpo = "\n".join(e.xml() if isinstance(e, Texto) else e for e in elementos)
            bloques.append(f'<g id="capa{i}" inkscape:groupmode="layer" inkscape:label={quoteattr(nombre)}>\n'
                           f"{cuerpo}\n</g>")
        cuerpo = "\n".join(bloques)
        if espejo:
            cuerpo = f'<g id="espejo" transform="matrix(-1,0,0,1,{n(self.ancho)},0)">\n{cuerpo}\n</g>'
        return self._envolver(cuerpo)

    def guardar(self, ruta, espejo=False, guias=True):
        Path(ruta).write_text(self.xml(espejo, guias), encoding="utf-8")
        return Path(ruta)

    def guardar_laser(self, ruta, espejo=False):
        """SVG para el láser: sin guías y con el texto convertido a trazos (Falcon Design Studio
        no siempre tiene la fuente). Sin Inkscape se guarda con texto vivo y se avisa."""
        ruta = Path(ruta)
        if not programas.inkscape():
            aviso_unico("sin Inkscape el SVG para láser conserva el texto como texto")
            return self.guardar(ruta, espejo, guias=False)
        with tempfile.TemporaryDirectory() as tmp:
            temporal = Path(tmp) / "entrada.svg"
            self.guardar(temporal, espejo, guias=False)
            programas.correr_inkscape("--export-text-to-path", "--export-plain-svg",
                                      f"--export-filename={ruta}", temporal)
        return ruta

    def guardar_png(self, ruta, dpi=300, espejo=False, fondo="#FFFFFF"):
        """PNG para imprimir (sublimación). Necesita Inkscape; devuelve None si no está."""
        ruta = Path(ruta)
        if not programas.inkscape():
            aviso_unico("sin Inkscape no se genera el PNG; imprime desde el SVG")
            return None
        with tempfile.TemporaryDirectory() as tmp:
            temporal = Path(tmp) / "entrada.svg"
            self.guardar(temporal, espejo, guias=False)
            programas.correr_inkscape("--export-type=png", f"--export-dpi={dpi}",
                                      f"--export-background={fondo}", "--export-background-opacity=1",
                                      f"--export-filename={ruta}", temporal)
        return ruta


def circunferencia(diametro):
    return math.pi * diametro
