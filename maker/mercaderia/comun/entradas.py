"""Leer pedidos: nombres en la línea de comandos, un .txt o un .csv.

Cada pedido es un dict con al menos "nombre". En un .csv, las demás columnas con el
nombre de una opción del producto (diametro, figura, frase...) cambian esa opción
solo para esa fila; las columnas vacías usan el valor general.

  "Ana, Luis Octavio"      dos nombres (coma = separador)
  nombres.txt              uno o varios por línea; '#' = comentario
  pedidos.csv              encabezado obligatorio con la columna "nombre"
  "Ana:cat"                con atajo: el texto tras ':' llena la opción corta del producto
"""
import csv
import io
import re
import unicodedata
from pathlib import Path

COLUMNA_NOMBRE = ("nombre", "nombres", "name", "names")


def clave(texto):
    """'Diámetro (mm)' -> 'diametro_mm'; 'alto-texto' -> 'alto_texto'."""
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", plano).strip("_")


def _de_texto(texto, origen, atajo, errores):
    pedidos = []
    for trozo in texto.split(","):
        trozo = trozo.strip()
        if not trozo:
            continue
        pedido = {"nombre": trozo, "_origen": origen}
        if atajo and ":" in trozo:
            nombre, _, valor = trozo.partition(":")
            if not nombre.strip() or not valor.strip() or ":" in valor:
                errores.append(f"{origen}'{trozo}': usa 'nombre:{atajo}' (un solo ':')")
                continue
            pedido.update(nombre=nombre.strip(), **{atajo: valor.strip()})
        pedidos.append(pedido)
    return pedidos


def _de_csv(ruta, errores):
    texto = ruta.read_text(encoding="utf-8-sig")
    filas = [l for l in texto.splitlines() if l.strip() and not l.lstrip().startswith("#")]
    if not filas:
        errores.append(f"{ruta.name}: está vacío")
        return []
    try:
        dialecto = csv.Sniffer().sniff(filas[0], delimiters=",;\t")
    except csv.Error:
        dialecto = csv.excel
    lector = csv.DictReader(io.StringIO("\n".join(filas)), dialect=dialecto)
    columnas = {c: clave(c) for c in lector.fieldnames or []}
    if not any(c in COLUMNA_NOMBRE for c in columnas.values()):
        errores.append(f"{ruta.name}: falta la columna 'nombre' en el encabezado "
                       f"(tiene: {', '.join(lector.fieldnames or [])})")
        return []
    pedidos = []
    for n, fila in enumerate(lector, 2):
        pedido = {"_origen": f"{ruta.name} fila {n}: "}
        for original, valor in fila.items():
            if original is None:
                errores.append(f"{ruta.name} fila {n}: tiene más celdas que el encabezado")
                continue
            c = columnas[original]
            c = "nombre" if c in COLUMNA_NOMBRE else c
            if valor is not None and valor.strip():
                pedido[c] = valor.strip()
        if pedido.get("nombre"):
            pedidos.append(pedido)
    return pedidos


def leer(fuentes, atajo=None, errores=None):
    """fuentes: textos o rutas (.txt/.csv). Devuelve la lista de pedidos.

    Los problemas se agregan a 'errores' (para mostrarlos todos juntos)."""
    errores = [] if errores is None else errores
    pedidos = []
    for fuente in fuentes:
        ruta = Path(fuente)
        if ruta.suffix.lower() in (".csv", ".txt", ".tsv"):
            if not ruta.is_file():
                errores.append(f"No existe el archivo: {ruta}")
                continue
            if ruta.suffix.lower() in (".csv", ".tsv"):
                pedidos += _de_csv(ruta, errores)
            else:
                for n, linea in enumerate(ruta.read_text(encoding="utf-8-sig").splitlines(), 1):
                    if not linea.lstrip().startswith("#"):
                        pedidos += _de_texto(linea, f"{ruta.name} línea {n}: ", atajo, errores)
        else:
            pedidos += _de_texto(fuente, "", atajo, errores)
    return pedidos
