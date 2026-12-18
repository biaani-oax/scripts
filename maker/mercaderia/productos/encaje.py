"""Nombres en esferas de encaje para corte láser: usa inkscape/navidad/esferas/encaje_nombres.py.

Todos los nombres van a un solo SVG (capas 'unido (para cortar)', 'nombres (editable)' y
'avisos'). Con --optimizar se acomodan además en hojas de MDF (encaje_tableros.py).
Detalles y ajustes finos: inkscape/navidad/esferas/README.md
"""
import sys
import tempfile
from pathlib import Path

from comun.parametros import Param
from comun.bambu import REPO

NOMBRE = "encaje"
DESCRIPCION = "Nombres en esferas de encaje navideñas (SVG para láser)"
SALIDA = "SVG"
CARPETA = REPO / "inkscape" / "navidad" / "esferas"
PARAMETROS = [
    Param("plantilla", str, "Encaje_01_esfera_12cm.svg", "SVG de la esfera (en la carpeta actual o en la del script)"),
    Param("fuente", str, "Hello Autumn", "fuente (instalada)"),
    Param("columnas", int, 4, "esferas por fila", minimo=1),
    Param("sin_union", bool, False, "sin la unión automática (más rápido, borrador)"),
    Param("optimizar", bool, False, "acomodar en hojas de MDF (encaje_tableros.py)"),
    Param("tablero", str, "300x200", "hoja de MDF para --optimizar, ANCHOxALTO mm"),
    Param("vista_previa", bool, True, "guardar también el PNG negro de revisión"),
]
LOTE = ("plantilla", "fuente", "columnas", "sin_union", "optimizar", "tablero", "vista_previa")


def generar(pedidos, carpeta):
    if str(CARPETA) not in sys.path:
        sys.path.insert(0, str(CARPETA))
    import encaje_nombres                      # necesita numpy y Pillow

    grupos = {}
    for o in pedidos:                          # mismas opciones = mismo SVG
        grupos.setdefault(tuple(o[k] for k in LOTE), []).append(o["nombre"])
    hechos = []
    for n, (clave, nombres) in enumerate(grupos.items(), 1):
        o = dict(zip(LOTE, clave))
        sufijo = f"_{n}" if len(grupos) > 1 else ""
        destino = carpeta / f"encaje_{Path(o['plantilla']).stem}{sufijo}.svg"
        with tempfile.TemporaryDirectory() as tmp:
            lista = Path(tmp) / "nombres.txt"
            lista.write_text("\n".join(nombres) + "\n", encoding="utf-8")
            argv = ["-f", str(lista), "-p", o["plantilla"], "-o", str(destino), "--fuente", o["fuente"],
                    "--columnas", str(o["columnas"])]
            argv += ["--sin-union"] * o["sin_union"] + ["--debug"] * o["vista_previa"]
            argv += ["--optimizar-espacio", "--tablero", o["tablero"]] * o["optimizar"]
            try:
                codigo = encaje_nombres.main(argv)
            except SystemExit as e:            # el script original sale con sys.exit en sus errores
                raise RuntimeError(f"encaje_nombres.py: {e}") from None
        if codigo:
            raise RuntimeError(f"encaje_nombres.py terminó con código {codigo}")
        hechos.append(destino)
        if o["vista_previa"] and destino.with_suffix(".png").is_file():
            hechos.append(destino.with_suffix(".png"))
        print(f"OK  encaje  {len(nombres)} nombres -> {destino.name}")
    return hechos
