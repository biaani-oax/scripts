"""Buscar Inkscape, OpenSCAD y fuentes instaladas, igual en Windows, macOS y Linux."""
import functools
import os
import platform
import shutil
import struct
import subprocess
from pathlib import Path

SISTEMA = platform.system()          # 'Windows', 'Darwin', 'Linux'

RUTAS_INKSCAPE = [
    r"C:\Program Files\Inkscape\bin\inkscape.exe", r"C:\Program Files (x86)\Inkscape\bin\inkscape.exe",
    "/Applications/Inkscape.app/Contents/MacOS/inkscape",
    os.path.expanduser("~/Applications/Inkscape.app/Contents/MacOS/inkscape"),
    "/usr/bin/inkscape", "/usr/local/bin/inkscape", "/opt/homebrew/bin/inkscape", "/snap/bin/inkscape",
]
RUTAS_OPENSCAD = [
    r"C:\Program Files\OpenSCAD\openscad.com", r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
    "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
    "/Applications/OpenSCAD-Nightly.app/Contents/MacOS/OpenSCAD",
    "/opt/homebrew/bin/openscad", "/usr/local/bin/openscad", "/usr/bin/openscad", "/snap/bin/openscad",
]


def _buscar(variable, nombres, rutas):
    for p in (os.environ.get(variable), *(shutil.which(n) for n in nombres), *rutas):
        if p and os.path.isfile(p):
            return p
    return None


@functools.lru_cache(None)
def inkscape():
    """Ruta de Inkscape (variable INKSCAPE, PATH o instalación típica), o None."""
    return _buscar("INKSCAPE", ["inkscape.com", "inkscape"], RUTAS_INKSCAPE)


@functools.lru_cache(None)
def openscad():
    """Ruta de OpenSCAD (variable OPENSCAD, PATH o instalación típica), o None."""
    return _buscar("OPENSCAD", ["openscad.com", "openscad", "openscad-nightly"], RUTAS_OPENSCAD)


def correr_inkscape(*argumentos):
    """Corre Inkscape sin ventana. Devuelve stdout; lanza RuntimeError si falla."""
    exe = inkscape()
    if not exe:
        raise RuntimeError("Inkscape no encontrado. Revisa con:  python inkscape/check_inkscape.py")
    r = subprocess.run([exe, *map(str, argumentos)], capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise RuntimeError(f"Inkscape falló:\n{r.stderr[-2000:]}")
    return r.stdout


# ---------------------------------------------------------------- fuentes
def _carpetas_fuentes():
    casa = Path.home()
    if SISTEMA == "Windows":
        return [Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts",
                Path(os.environ.get("LOCALAPPDATA", casa)) / "Microsoft" / "Windows" / "Fonts"]
    if SISTEMA == "Darwin":
        return [Path("/System/Library/Fonts"), Path("/Library/Fonts"), casa / "Library" / "Fonts"]
    return [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"),
            casa / ".local" / "share" / "fonts", casa / ".fonts"]


def familias(ruta):
    """Familias (ids 1 y 16 de la tabla 'name') de un .ttf/.otf."""
    datos = Path(ruta).read_bytes()
    nombres = set()
    for i in range(struct.unpack(">H", datos[4:6])[0]):
        etiqueta, _, inicio, _ = struct.unpack(">4sIII", datos[12 + 16 * i:28 + 16 * i])
        if etiqueta != b"name":
            continue
        _, cuantos, textos = struct.unpack(">HHH", datos[inicio:inicio + 6])
        for j in range(cuantos):
            plat, _, _, nid, largo, pos = struct.unpack(">6H", datos[inicio + 6 + 12 * j:inicio + 18 + 12 * j])
            if nid in (1, 16) and plat in (1, 3):
                crudo = datos[inicio + textos + pos:inicio + textos + pos + largo]
                nombres.add(crudo.decode("utf-16-be" if plat == 3 else "mac_roman", "ignore").strip())
    return nombres


@functools.lru_cache(None)
def fuentes_instaladas():
    """Familias instaladas (en minúsculas). En Linux usa fc-list si existe."""
    if SISTEMA == "Linux" and shutil.which("fc-list"):
        r = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True, errors="replace")
        return frozenset(f.strip().lower() for linea in r.stdout.splitlines() for f in linea.split(","))
    encontradas = set()
    for carpeta in _carpetas_fuentes():
        for f in carpeta.rglob("*") if carpeta.is_dir() else []:
            if f.suffix.lower() in (".ttf", ".otf"):
                try:
                    encontradas |= {n.lower() for n in familias(f)}
                except (OSError, struct.error):
                    pass
    return frozenset(encontradas)


GENERICAS = {"sans", "sans-serif", "serif", "monospace", "cursive", "fantasy"}


def fuente_instalada(familia):
    """True si la familia está instalada (las genéricas como 'Sans' siempre existen)."""
    nombre = familia.split(":")[0].strip().lower()
    return nombre in GENERICAS or nombre in fuentes_instaladas()
