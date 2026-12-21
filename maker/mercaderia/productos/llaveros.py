"""Llaveros con nombre y figura para la Bambu A1: usa openscad/keychains/names-and-icons/names_and_icons.py.

Salen tres STL por llavero (base, letras, figura) y un .3mf listo para Bambu Studio con
colores por pieza. El .3mf lleva el perfil de lib/project_settings.json y lib/a1_mini.json;
si faltan se genera sin perfil y se avisa (ver comun/bambu.py para recuperarlos).
Lista de figuras:  python mercaderia.py llaveros --figuras
"""
import sys

from comun import bambu
from comun.parametros import Param

NOMBRE = "llaveros"
DESCRIPCION = "Llaveros nombre + figura (STL + 3MF para Bambu A1, OpenSCAD)"
SALIDA = "STL + 3MF"
ATAJO = "figura"                       # "Ana:cat" = nombre Ana, figura cat
CARPETA = bambu.LLAVEROS
PARAMETROS = [
    Param("figura", str, "heart", "figura (ver --figuras); también 'Nombre:figura'"),
    Param("fuente", str, "Charline:style=Regular", "fuente de OpenSCAD 'Familia:style=Estilo'"),
    Param("colores", str, "", "base letras figura, p. ej. 'black green red' (vacío = esos)"),
    Param("largo", float, 0, "largo total del llavero (mm); 0 = el natural del nombre", minimo=0),
    Param("una_placa", bool, False, "todos juntos en el menor número de placas"),
    Param("a1_mini", bool, False, "perfil A1 mini y placa de 180 mm"),
    Param("sin_ams", bool, False, "un solo color (sin AMS)"),
    Param("figuras_al_azar", bool, False, "una figura al azar para cada nombre"),
]
LOTE = ("fuente", "colores", "largo", "una_placa", "a1_mini", "sin_ams", "figuras_al_azar")


def modulo():
    if str(CARPETA) not in sys.path:
        sys.path.insert(0, str(CARPETA))
    import names_and_icons
    return names_and_icons


def figuras():
    return modulo().figure_names()


def generar(pedidos, carpeta):
    nai = modulo()
    bambu.avisar()
    grupos = {}
    for o in pedidos:
        if "," in o["nombre"] or ":" in o["nombre"]:
            raise ValueError(f"'{o['nombre']}': el nombre de un llavero no puede llevar ',' ni ':'")
        grupos.setdefault(tuple(o[k] for k in LOTE), []).append(f"{o['nombre']}:{o['figura']}")
    for clave, entradas in grupos.items():
        o = dict(zip(LOTE, clave))
        argv = [", ".join(entradas), "--out", str(carpeta), "--font", o["fuente"]]
        if o["colores"]:
            argv += ["--colors", *o["colores"].replace(",", " ").split()]
        if o["largo"]:
            argv += ["--length", str(o["largo"])]
        argv += [bandera for k, bandera in (("una_placa", "--one-plate"), ("a1_mini", "--a1-mini"),
                                            ("sin_ams", "--no-ams"), ("figuras_al_azar", "--random-figures"))
                 if o[k]]
        try:
            codigo = nai.main(argv)
        except SystemExit as e:
            raise RuntimeError(f"names_and_icons.py no generó nada (código {e.code})") from None
        if codigo:
            raise RuntimeError(f"names_and_icons.py: {codigo} = algunos llaveros fallaron (mira arriba)")
    return sorted(carpeta.glob("individuals/*/*.3mf")) + sorted(carpeta.glob("plates/*/*.3mf"))
