"""Nombre para termos y vasos en el rotativo del láser: diseño desenrollado según el diámetro.

El SVG mide lo que mide la superficie: ancho = π × diámetro (la vuelta completa) y alto = la
franja que se graba. El nombre queda al centro (frente, opuesto al asa) o, con --copias 2,
al frente y atrás.

En Falcon Design Studio / LightBurn activa el rotativo y pon el MISMO diámetro: el programa
convierte los mm de la vuelta en giro. Si tu rotativo gira el termo con la vuelta en el eje Y
(termo acostado a lo largo de X), usa --girar para que el diseño quede rotado 90°.
Termos cónicos: usa el diámetro a la altura del nombre. Prueba primero en papel o cinta.
"""
from comun import salida
from comun.parametros import Param
from comun.svg import Documento, GUIA, circunferencia

NOMBRE = "termo"
DESCRIPCION = "Nombre desenrollado para termo/vaso en rotativo (SVG para láser)"
SALIDA = "SVG"
PARAMETROS = [
    Param("diametro", float, 75, "diámetro del termo donde va el nombre (mm)", minimo=20, corto="-d"),
    Param("alto_grabado", float, 40, "alto de la franja a grabar (mm)", minimo=5),
    Param("ancho_texto", float, 0, "ancho máximo del nombre (mm); 0 = un tercio de la vuelta", minimo=0),
    Param("margen", float, 3, "espacio libre arriba y abajo del nombre (mm)", minimo=0),
    Param("copias", int, 1, "1 = frente, 2 = frente y atrás", opciones=(1, 2)),
    Param("fuente", str, "Hello Autumn", "fuente del nombre"),
    Param("girar", bool, False, "rotar 90° (vuelta del termo en el eje Y del láser)"),
]


def generar(pedidos, carpeta):
    nombres, hechos = salida.Nombres(), []
    for o in pedidos:
        vuelta, alto = circunferencia(o["diametro"]), o["alto_grabado"]
        ancho_texto = o["ancho_texto"] or vuelta / 3
        if 2 * o["margen"] >= alto:
            raise ValueError(f"{o['nombre']}: el margen no deja espacio en una franja de {alto:g} mm")
        if ancho_texto * o["copias"] > vuelta:
            raise ValueError(f"{o['nombre']}: {o['copias']} nombres de {ancho_texto:.0f} mm no caben "
                             f"en una vuelta de {vuelta:.0f} mm")
        doc = Documento(vuelta, alto, titulo=f"Termo {o['nombre']} Ø{o['diametro']} mm, vuelta {vuelta:.1f} mm")
        doc.capa("grabado")
        doc.guia(0, 0, vuelta, alto)
        doc.capa("guia (no grabar)", guia=True)
        centros = [vuelta / 2] if o["copias"] == 1 else [vuelta / 4, 3 * vuelta / 4]
        for c in centros:
            m = o["margen"]
            doc.texto("grabado", o["nombre"], (c - ancho_texto / 2, m, ancho_texto, alto - 2 * m), o["fuente"])
            doc.linea("guia (no grabar)", [(c, 0), (c, alto)], color=GUIA, ancho=0.2, extra="stroke-dasharray:1,1")
        for borde in (0, vuelta):           # el asa / la costura queda en las orillas
            doc.linea("guia (no grabar)", [(borde, 0), (borde, alto)], color=GUIA, ancho=0.6)
        if o["girar"]:
            doc = girado(doc)
        base = f"termo_{nombres(o['nombre'], 'termo')}_d{o['diametro']:g}"
        hechos += [doc.guardar(carpeta / f"{base}.svg"), doc.guardar_laser(carpeta / f"{base}_laser.svg")]
        print(f"OK  termo  {o['nombre']}  Ø{o['diametro']:g} mm -> vuelta {vuelta:.1f} x {alto:g} mm"
              f"{'  (girado 90°)' if o['girar'] else ''}")
    return hechos


class girado(Documento):
    """El mismo documento, rotado 90° (la vuelta queda en vertical)."""

    def __init__(self, doc):
        super().__init__(doc.alto, doc.ancho, doc.titulo + ", girado 90°")
        self.original = doc

    def xml(self, espejo=False, guias=True):
        interior = self.original.xml(espejo, guias)
        cuerpo = interior[interior.index("<g "):interior.rindex("</svg>")]
        return self._envolver(f'<g transform="matrix(0,1,-1,0,{self.ancho:.3f},0)">\n{cuerpo}</g>')
