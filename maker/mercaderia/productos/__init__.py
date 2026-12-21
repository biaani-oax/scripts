"""Un módulo por producto. Para agregar uno nuevo:

  1. Copia productos/termo.py como productos/<nuevo>.py
  2. Cambia NOMBRE, DESCRIPCION, SALIDA, PARAMETROS y generar(pedidos, carpeta)
  3. Agrégalo a la lista de abajo y a pruebas.py

Cada módulo define:
  NOMBRE        palabra que se escribe en la terminal: python mercaderia.py <NOMBRE> ...
  DESCRIPCION   una línea para --lista
  SALIDA        qué archivos produce (SVG, STL + 3MF...)
  PARAMETROS    lista de comun.parametros.Param (opciones y columnas del CSV)
  ATAJO         (opcional) opción que se llena con 'Nombre:valor'
  generar(pedidos, carpeta) -> lista de archivos creados.
                pedidos: un dict por pieza con "nombre" y todas las opciones ya resueltas.
"""
import importlib

MODULOS = ["llaveros", "encaje", "caja", "termo", "sublimacion"]


def todos():
    return {nombre: importlib.import_module(f"productos.{nombre}") for nombre in MODULOS}
