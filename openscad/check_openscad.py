#!/usr/bin/env python3
"""Verifica que los scripts de openscad/ puedan correr en esta computadora:
Python, OpenSCAD (que se pueda llamar desde la terminal) y una prueba de render.
Si falta algo, dice cómo instalarlo o agregarlo al PATH en Windows, macOS o Linux.

Uso (desde la raíz del repo):  python openscad/check_openscad.py
                               (en macOS/Linux: python3 si 'python' no existe)
"""
import os, platform, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# mismas rutas que usan los scripts (cada script trae su copia para poder correr solo)
OPENSCAD_PATHS = [
    r"C:\Program Files\OpenSCAD\openscad.com", r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
    "/Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD",
    "/Applications/OpenSCAD-Nightly.app/Contents/MacOS/OpenSCAD",
    "/opt/homebrew/bin/openscad", "/usr/local/bin/openscad", "/usr/bin/openscad", "/snap/bin/openscad",
]


def find_openscad():
    for p in (os.environ.get("OPENSCAD"), shutil.which("openscad.com"), shutil.which("openscad"),
              shutil.which("openscad-nightly"), *OPENSCAD_PATHS):
        if p and os.path.isfile(p):
            return p
    return None

OK, BAD, WARN = "[OK]  ", "[FALTA]", "[AVISO]"

HOW_TO = {
    "Windows": """\
  Instalar:   winget install OpenSCAD.OpenSCAD
              (o el instalador de https://openscad.org/downloads.html)
  Agregar al PATH (PowerShell, una sola vez; luego abre una terminal nueva):
    [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";C:\\Program Files\\OpenSCAD", "User")
  Comprobar:  openscad --version""",
    "Darwin": """\
  Instalar:   brew install --cask openscad
              (versión de desarrollo, más rápida:  brew install --cask openscad@snapshot)
  Si 'openscad' no queda en el PATH, agrégalo a ~/.zshrc y abre una terminal nueva:
    echo 'export PATH="/Applications/OpenSCAD.app/Contents/MacOS:$PATH"' >> ~/.zshrc
    (con @snapshot la app se llama OpenSCAD-Nightly.app o similar: ls /Applications | grep -i openscad)
  Si macOS bloquea la app la primera vez: ábrela una vez desde Finder con clic derecho > Abrir.
  Comprobar:  openscad --version""",
    "Linux": """\
  Instalar (Ubuntu/Debian):  sudo apt update && sudo apt install openscad
  Versión más nueva: AppImage de https://openscad.org/downloads.html  ->  chmod +x y muévela a
    ~/.local/bin/openscad   (ese folder ya está en el PATH en Ubuntu; si no, abre una terminal nueva)
  Si usas Flatpak, el comando 'openscad' no existe; crea uno:
    printf '#!/bin/sh\\nexec flatpak run org.openscad.OpenSCAD "$@"\\n' > ~/.local/bin/openscad && chmod +x ~/.local/bin/openscad
  Comprobar:  openscad --version""",
}


def main():
    system = platform.system()
    problems = 0
    print(f"Sistema: {system} {platform.release()} ({platform.machine()})")

    v = sys.version_info
    if v >= (3, 8):
        print(f"{OK} Python {v.major}.{v.minor}.{v.micro}")
    else:
        print(f"{BAD} Python {v.major}.{v.minor}: se necesita 3.8 o más nuevo")
        problems += 1

    on_path = shutil.which("openscad")
    exe = find_openscad()

    if not exe:
        print(f"{BAD} OpenSCAD no está instalado o no lo encuentro.\n{HOW_TO.get(system, HOW_TO['Linux'])}")
        print("  También puedes indicar la ruta con la variable de entorno OPENSCAD.")
        return 1

    r = subprocess.run([exe, "--version"], capture_output=True, text=True, errors="replace")
    version = (r.stdout + r.stderr).strip().splitlines()
    version = version[-1] if version else "?"
    if r.returncode:
        print(f"{BAD} {exe} --version falló:\n{r.stderr}")
        return 1
    print(f"{OK} {version}  ->  {exe}")

    if on_path:
        print(f"{OK} 'openscad' se puede llamar desde la terminal")
    else:
        print(f"{WARN} 'openscad' no está en el PATH. Los scripts igual lo encuentran, pero para usarlo"
              f" en la terminal:\n{HOW_TO.get(system, HOW_TO['Linux'])}")

    # prueba de render: texto extruido con la fuente por defecto de OpenSCAD
    with tempfile.TemporaryDirectory() as tmp:
        scad, stl = Path(tmp) / "prueba.scad", Path(tmp) / "prueba.stl"
        scad.write_text('linear_extrude(1) text("Ok", size=5);\n', encoding="utf-8")
        r = subprocess.run([exe, "-o", str(stl), str(scad)], capture_output=True, text=True,
                           errors="replace")
        if r.returncode or not stl.is_file() or stl.stat().st_size == 0:
            print(f"{BAD} OpenSCAD no pudo exportar un STL de prueba:\n{r.stderr[-800:]}")
            problems += 1
        else:
            print(f"{OK} render de prueba (STL con texto)")

    print("\nTodo listo." if not problems else f"\n{problems} problema(s) por resolver.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
