"""Nombres de archivo seguros en Windows, macOS y Linux, y la carpeta de salida."""
import re
import unicodedata
from pathlib import Path


def slug(texto, defecto="pieza"):
    """'José Luis/Pérez' -> 'Jose_Luis_Perez' (sin acentos ni símbolos)."""
    plano = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9]+", "_", plano).strip("_") or defecto


class Nombres:
    """Entrega slugs únicos: Ana, Ana_2, Ana_3... (sin distinguir mayúsculas)."""

    def __init__(self):
        self.usados = set()

    def __call__(self, texto, defecto="pieza"):
        base = slug(texto, defecto)
        nombre, n = base, 2
        while nombre.lower() in self.usados:
            nombre, n = f"{base}_{n}", n + 1
        self.usados.add(nombre.lower())
        return nombre


def carpeta(base, producto):
    """<base>/<producto>/, creada si no existe. base None = ./output"""
    destino = (Path(base) if base else Path.cwd() / "output").resolve() / producto
    destino.mkdir(parents=True, exist_ok=True)
    return destino
