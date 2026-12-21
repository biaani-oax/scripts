#!/usr/bin/env python3
"""Mercadería del maker space: de una lista de nombres o un CSV a archivos para láser o 3D.

    python mercaderia.py --lista
    python mercaderia.py <producto> "Ana, Luis Octavio" [opciones]
    python mercaderia.py <producto> pedidos.csv [opciones]
    python mercaderia.py <producto> --help            (opciones del producto)

Ejemplos:
    python mercaderia.py llaveros "Saavi:heart, Sofía:cat"
    python mercaderia.py encaje nombres.txt
    python mercaderia.py caja "Ana" --largo 120 --ancho 80 --alto 60 --grosor 3 --kerf 0.15
    python mercaderia.py termo "Ana" --diametro 75 --copias 2
    python mercaderia.py sublimacion pedidos.csv --plantilla taza11

Los resultados van a output/<producto>/ en la carpeta actual (--salida para otra).

Desde otro script:
    import sys; sys.path.insert(0, "<repo>/maker/mercaderia")
    import mercaderia
    codigo = mercaderia.main(["termo", "Ana", "--diametro", "80", "--salida", "pedido"])   # 0 = todo bien
"""
import argparse
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
if str(AQUI) not in sys.path:
    sys.path.insert(0, str(AQUI))

from comun import entradas, parametros, salida   # noqa: E402
import productos                                 # noqa: E402


def lista(catalogo):
    print("Productos:\n")
    for nombre, m in catalogo.items():
        print(f"  {nombre:<12} {m.DESCRIPCION}  [{m.SALIDA}]")
    print("\nOpciones de cada uno:  python mercaderia.py <producto> --help")
    return 0


def main(argv=None):
    """argv: como en la terminal (None = sys.argv). Devuelve 0 si todo salió bien."""
    argv = sys.argv[1:] if argv is None else list(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    catalogo = productos.todos()
    if not argv or argv[0] in ("--lista", "-l"):
        return lista(catalogo)
    if argv[0] in ("-h", "--help"):
        print(__doc__)
        return lista(catalogo)
    nombre = argv.pop(0)
    if nombre not in catalogo:
        import difflib
        parecido = difflib.get_close_matches(nombre, catalogo, 1)
        print(f"No conozco el producto '{nombre}'." + (f" ¿Quisiste decir '{parecido[0]}'?" if parecido else ""))
        lista(catalogo)
        return 2
    m = catalogo[nombre]
    atajo = getattr(m, "ATAJO", None)

    ap = parametros.Parser(prog=f"mercaderia.py {nombre}", description=(m.__doc__ or "").strip(),
                           formatter_class=argparse.RawDescriptionHelpFormatter, allow_abbrev=False)
    ap.add_argument("entradas", nargs="*",
                    help="nombres separados por coma, o archivos .txt / .csv" +
                         (f" ('Nombre:{atajo}' también vale)" if atajo else ""))
    ap.add_argument("--salida", "-o", type=Path, help="carpeta de resultados (por defecto: ./output)")
    if nombre == "llaveros":
        ap.add_argument("--figuras", action="store_true", help="lista las figuras disponibles")
    parametros.agregar(ap, m.PARAMETROS)
    args = ap.parse_args(argv)

    if getattr(args, "figuras", False):
        print("\n".join(m.figuras()))
        return 0

    errores = []
    pedidos = entradas.leer(args.entradas, atajo, errores)
    if not args.entradas:
        errores.append("faltan los nombres: escríbelos entre comillas o da un .txt / .csv")
    elif not pedidos and not errores:
        errores.append("no se encontró ningún nombre")
    pedidos = parametros.resolver(m.PARAMETROS, args, pedidos, errores)
    if errores:
        return parametros.mostrar_errores(errores)

    carpeta = salida.carpeta(args.salida, nombre)
    try:
        hechos = m.generar(pedidos, carpeta)
    except (ValueError, RuntimeError, OSError) as e:
        print(f"\nERROR: {e}")
        return 1
    print(f"\n{len(pedidos)} pedido(s), {len(hechos)} archivo(s) en {carpeta}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
