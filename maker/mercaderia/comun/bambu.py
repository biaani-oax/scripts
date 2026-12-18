#!/usr/bin/env python3
"""Perfiles de Bambu Studio que el .3mf de los llaveros lleva dentro.

names_and_icons.py copia estos JSON en Metadata/project_settings.config del .3mf, así
Bambu Studio abre el proyecto con impresora, filamentos y purgas ya puestos:

  project_settings.json   Bambu A1 con AMS lite (3 filamentos)
  a1_mini.json            A1 mini, 1 filamento (de él se sacan las listas por filamento)

Viven en openscad/keychains/names-and-icons/lib/ (o en la carpeta de la variable
BAMBU_PERFILES). Si faltan, el .3mf se genera SIN perfil: Bambu Studio lo abre como
modelo y hay que elegir impresora y filamentos a mano.

▶ PASO PENDIENTE si se pierden: volver a sacarlos de un proyecto guardado en Bambu Studio.
  1. En Bambu Studio: impresora A1, placa texturizada, 3 filamentos PLA (o A1 mini, 1 filamento)
  2. Archivo > Guardar proyecto como...  ->  perfil_a1.3mf
  3. python maker/mercaderia/comun/bambu.py extraer perfil_a1.3mf project_settings.json
     python maker/mercaderia/comun/bambu.py extraer perfil_a1_mini.3mf a1_mini.json
  4. python maker/mercaderia/comun/bambu.py revisar
"""
import json
import os
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
LLAVEROS = REPO / "openscad" / "keychains" / "names-and-icons"
PERFILES = {
    "project_settings.json": "Bambu A1 con AMS lite, 3 filamentos",
    "a1_mini.json": "A1 mini, 1 filamento",
}


def carpeta():
    return Path(os.environ.get("BAMBU_PERFILES") or LLAVEROS / "lib")


def faltantes():
    """Perfiles que no están o no son JSON válido: lista de (archivo, motivo)."""
    malos = []
    for archivo in PERFILES:
        ruta = carpeta() / archivo
        if not ruta.is_file():
            malos.append((archivo, "no existe"))
            continue
        try:
            json.loads(ruta.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as e:
            malos.append((archivo, f"no es JSON válido ({e})"))
    return malos


def avisar():
    """Imprime el aviso si falta algún perfil. Devuelve True si están todos."""
    malos = faltantes()
    for archivo, motivo in malos:
        print(f"AVISO 3MF: {carpeta() / archivo} {motivo} ({PERFILES[archivo]}).")
    if malos:
        print("  El .3mf se genera sin perfil de impresora: elige impresora y filamentos en Bambu Studio.\n"
              "  Para recuperarlo:  python maker/mercaderia/comun/bambu.py --help")
    return not malos


def extraer(proyecto, archivo):
    """Saca Metadata/project_settings.config de un .3mf de Bambu Studio y lo guarda como lib/<archivo>."""
    if archivo not in PERFILES:
        raise SystemExit(f"El destino debe ser uno de: {', '.join(PERFILES)}")
    with zipfile.ZipFile(proyecto) as z:
        try:
            datos = json.loads(z.read("Metadata/project_settings.config").decode("utf-8"))
        except KeyError:
            raise SystemExit(f"{proyecto} no trae Metadata/project_settings.config: "
                             "guárdalo como *proyecto* desde Bambu Studio")
    destino = carpeta() / archivo
    if destino.exists():
        respaldo = destino.with_name(destino.name + ".anterior")
        destino.replace(respaldo)
        print(f"Copia del anterior: {respaldo}")
    destino.write_text(json.dumps(datos, indent=4, ensure_ascii=False), encoding="utf-8")
    impresora = datos.get("printer_model") or datos.get("printer_settings_id", "?")
    print(f"OK  {destino}  (impresora: {impresora}, filamentos: {len(datos.get('filament_colour', []))})")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["extraer"] and len(argv) == 3:
        extraer(argv[1], argv[2])
        return 0
    if argv[:1] == ["revisar"] or not argv:
        ok = avisar()
        if ok:
            print(f"Perfiles completos en {carpeta()}")
        return 0 if ok else 1
    print(__doc__)
    return 0 if argv[0] in ("-h", "--help") else 2


if __name__ == "__main__":
    sys.exit(main())
