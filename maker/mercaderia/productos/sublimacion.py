"""Plantillas de sublimación con nombre: tazas y playeras.

Por cada nombre salen:
  <base>.svg               para revisar y editar (se lee normal)
  <base>_imprimir.svg      en ESPEJO, listo para el papel de sublimación
  <base>_imprimir.png      en espejo a 300 dpi (necesita Inkscape)

Las medidas de cada plantilla son el área de impresión más el sangrado; ajústalas a tu
papel y tu prensa con --ancho/--alto. En las tazas el asa queda en las orillas del diseño:
el nombre va al centro (frente) o, con --copias 2, a los dos lados.
"""
from pathlib import Path

from comun import salida
from comun.parametros import Param
from comun.svg import Documento

NOMBRE = "sublimacion"
DESCRIPCION = "Plantilla de sublimación para taza o playera (SVG + PNG en espejo)"
SALIDA = "SVG + PNG"

# ancho x alto del área de impresión (mm). Valores comunes; ajústalos a tus insumos.
PLANTILLAS = {
    "taza11": (216, 89),          # taza 11 oz, vuelta completa
    "taza15": (216, 102),         # taza 15 oz
    "playera": (250, 300),        # frente de playera adulto
    "playera_nino": (200, 250),   # frente de playera infantil
}

PARAMETROS = [
    Param("plantilla", str, "taza11", "producto", opciones=tuple(PLANTILLAS), corto="-p"),
    Param("frase", str, "", "texto pequeño debajo del nombre (opcional)"),
    Param("color", str, "#1A1A1A", "color del nombre (#RRGGBB)"),
    Param("color_frase", str, "#555555", "color de la frase (#RRGGBB)"),
    Param("fondo", str, "", "color de fondo (#RRGGBB); vacío = sin fondo"),
    Param("imagen", str, "", "PNG/JPG/SVG que va arriba del nombre (opcional)"),
    Param("fuente", str, "Hello Autumn", "fuente del nombre"),
    Param("fuente_frase", str, "Sans", "fuente de la frase"),
    Param("copias", int, 1, "tazas: 1 = al frente, 2 = a los dos lados", opciones=(1, 2)),
    Param("ancho", float, 0, "ancho del área (mm); 0 = el de la plantilla", minimo=0),
    Param("alto", float, 0, "alto del área (mm); 0 = el de la plantilla", minimo=0),
    Param("sangrado", float, 2, "mm extra por lado para que no queden orillas blancas", minimo=0),
    Param("margen", float, 8, "espacio libre del diseño a la orilla (mm)", minimo=0),
    Param("dpi", int, 300, "resolución del PNG", minimo=72),
    Param("sin_espejo", bool, False, "no voltear el archivo para imprimir (papel que no lo requiere)"),
]


def color_valido(valor):
    return len(valor) == 7 and valor[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in valor[1:])


def generar(pedidos, carpeta):
    nombres, hechos = salida.Nombres(), []
    for o in pedidos:
        for campo in ("color", "color_frase") + (("fondo",) if o["fondo"] else ()):
            if not color_valido(o[campo]):
                raise ValueError(f"{o['nombre']}: {campo} '{o[campo]}' debe ser #RRGGBB")
        w0, h0 = PLANTILLAS[o["plantilla"]]
        s = o["sangrado"]
        W, H = (o["ancho"] or w0) + 2 * s, (o["alto"] or h0) + 2 * s
        doc = Documento(W, H, titulo=f"Sublimación {o['plantilla']} {o['nombre']}")
        if o["fondo"]:
            doc.rect("fondo", 0, 0, W, H, relleno=o["fondo"])
        doc.capa("diseño")
        doc.guia(s, s, W - 2 * s, H - 2 * s)                       # orilla real del área
        m = s + o["margen"]
        taza = o["plantilla"].startswith("taza")
        if taza and o["copias"] == 2:                    # un nombre en cada lado de la taza
            centros, ancho_caja = [W / 4, 3 * W / 4], W / 2 - 2 * m
        elif taza:                                       # solo el frente (media vuelta)
            centros, ancho_caja = [W / 2], W / 2 - 2 * m
        else:
            centros, ancho_caja = [W / 2], W - 2 * m
        alto_util = H - 2 * m
        for c in centros:
            y, x = m, c - ancho_caja / 2
            if o["imagen"]:
                ruta = Path(o["imagen"])
                if not ruta.is_file():
                    raise ValueError(f"no existe la imagen {ruta}")
                alto_img = alto_util * 0.45
                doc.imagen("diseño", ruta, x, y, ancho_caja, alto_img)
                y += alto_img + 2
            resto = H - m - y
            alto_nombre = resto * (0.65 if o["frase"] else 1)
            doc.texto("diseño", o["nombre"], (x, y, ancho_caja, alto_nombre), o["fuente"], color=o["color"])
            if o["frase"]:
                doc.texto("diseño", o["frase"], (x, y + alto_nombre + 1, ancho_caja, resto - alto_nombre - 1),
                          o["fuente_frase"], color=o["color_frase"], tam_max=12)
        base = f"{o['plantilla']}_{nombres(o['nombre'], 'diseno')}"
        espejo = not o["sin_espejo"]
        hechos.append(doc.guardar(carpeta / f"{base}.svg"))
        hechos.append(doc.guardar(carpeta / f"{base}_imprimir.svg", espejo=espejo, guias=False))
        png = doc.guardar_png(carpeta / f"{base}_imprimir.png", dpi=o["dpi"], espejo=espejo)
        if png:
            hechos.append(png)
        print(f"OK  sublimación  {o['plantilla']}  {o['nombre']}  {W:.0f} x {H:.0f} mm"
              f"{'  (espejo)' if espejo else ''}")
    return hechos
