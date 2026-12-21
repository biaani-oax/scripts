#!/usr/bin/env python3
"""Pruebas: cada producto genera su ejemplo y se revisa lo que sale.

    python pruebas.py            (desde esta carpeta o con la ruta completa; python3 en macOS/Linux)
    python pruebas.py -v         (detalle de cada prueba)

Las pruebas que necesitan Inkscape, OpenSCAD o numpy se saltan (con aviso) si no están.
"""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import mercaderia                                    # noqa: E402
from comun import entradas, parametros, programas   # noqa: E402
from productos import caja                           # noqa: E402

EJEMPLOS = AQUI / "ejemplos"
SVG = "{http://www.w3.org/2000/svg}"


def correr(*argv):
    """Corre mercaderia.main en silencio. Devuelve (código, texto impreso)."""
    buf = StringIO()
    with redirect_stdout(buf):
        codigo = mercaderia.main(list(map(str, argv)))
    return codigo, buf.getvalue()


def mm(valor):
    return float(valor.replace("mm", ""))


try:
    import numpy  # noqa: F401
    import PIL  # noqa: F401
    HAY_NUMPY = True
except ImportError:
    HAY_NUMPY = False


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def generar(self, *argv):
        codigo, texto = correr(*argv, "--salida", self.tmp)
        self.assertEqual(codigo, 0, texto)
        return texto


# ---------------------------------------------------------------------- entradas
class Entradas(unittest.TestCase):
    def test_texto_atajo_y_csv(self):
        errores = []
        p = entradas.leer(["Ana, Luis:cat"], atajo="figura", errores=errores)
        self.assertEqual([(x["nombre"], x.get("figura")) for x in p], [("Ana", None), ("Luis", "cat")])
        p = entradas.leer([str(EJEMPLOS / "pedidos_llaveros.csv")], errores=errores)  # separado por ';'
        self.assertEqual([x["figura"] for x in p], ["heart", "cat", "soccer_ball"])
        p = entradas.leer([str(EJEMPLOS / "nombres.txt")], errores=errores)
        self.assertEqual([x["nombre"] for x in p], ["Ana", "Mateo", "Sofía", "Luis/Octavio"])
        self.assertEqual(errores, [])

    def test_columna_cambia_solo_su_fila(self):
        from productos import termo
        args = type("A", (), {"diametro": "80"})()
        errores = []
        p = entradas.leer([str(EJEMPLOS / "pedidos_termos.csv")], errores=errores)
        r = parametros.resolver(termo.PARAMETROS, args, p, errores)
        self.assertEqual(errores, [])
        self.assertEqual([x["diametro"] for x in r], [75, 70, 88])           # columna > terminal
        self.assertEqual([x["copias"] for x in r], [1, 2, 1])                 # vacía = general
        self.assertEqual([x["alto_grabado"] for x in r], [40, 35, 45])

    def test_errores_juntos(self):
        csv = Path(tempfile.mkdtemp()) / "malo.csv"
        csv.write_text("nombre,diametro,copias\nAna,abc,3\n", encoding="utf-8")
        codigo, texto = correr("termo", csv)
        self.assertEqual(codigo, 2)
        self.assertIn("diametro = 'abc'", texto)
        self.assertIn("copias vale '3'", texto)

    def test_producto_desconocido(self):
        codigo, texto = correr("cajas", "Ana")
        self.assertEqual(codigo, 2)
        self.assertIn("¿Quisiste decir 'caja'?", texto)


# ---------------------------------------------------------------------- caja
def dentro(p, x, y):
    """Punto dentro de un polígono (par-impar)."""
    c = False
    for i in range(len(p)):
        (x0, y0), (x1, y1) = p[i - 1], p[i]
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


class Caja(Base):
    def opciones(self, **cambios):
        o = {p.nombre: p.defecto for p in caja.PARAMETROS}
        o.update(nombre="Prueba", **cambios)
        return o

    def test_uniones_encajan_en_3d(self):
        """Cada punto de las paredes y el fondo pertenece a una sola pieza (sin huecos ni choques)."""
        for medidas in ((120, 80, 60, 3, 10), (97, 61, 43, 3, 8), (150, 150, 90, 6, 15)):
            X, Y, Z, t, f = medidas
            lista, _ = caja.piezas_caja(self.opciones(largo=X, ancho=Y, alto=Z, grosor=t, dedo=f, tapa="ninguna"))
            pz = {n: p for n, p, *_ in lista}
            dueños = [
                ("fondo", lambda x, y, z: z < t and dentro(pz["fondo"], x, y)),
                ("frente", lambda x, y, z: y < t and dentro(pz["frente"], x, Z - z)),
                ("trasera", lambda x, y, z: y > Y - t and dentro(pz["trasera"], x, Z - z)),
                ("costado izq", lambda x, y, z: x < t and dentro(pz["costado"], y, Z - z)),
                ("costado der", lambda x, y, z: x > X - t and dentro(pz["costado"], y, Z - z)),
            ]
            azar = random.Random(1)
            revisados = 0
            while revisados < 6000:
                x, y, z = azar.uniform(0, X), azar.uniform(0, Y), azar.uniform(0, Z)
                en_cascaron = z < t or x < t or x > X - t or y < t or y > Y - t
                quien = [n for n, f_ in dueños if f_(x, y, z)]
                if en_cascaron:
                    revisados += 1
                    self.assertEqual(len(quien), 1, f"{medidas}: punto {x:.2f},{y:.2f},{z:.2f} -> {quien}")
                else:
                    self.assertEqual(quien, [], f"{medidas}: pieza dentro de la caja en {x:.2f},{y:.2f},{z:.2f}")

    def test_kerf_agranda_medio_kerf_por_lado(self):
        lista, _ = caja.piezas_caja(self.opciones())
        for _, p, w, h, _ in lista:
            q = caja.compensar(p, 0.1)
            xs, ys = [a for a, _ in q], [b for _, b in q]
            self.assertAlmostEqual(max(xs) - min(xs), w + 0.2, places=6)
            self.assertAlmostEqual(max(ys) - min(ys), h + 0.2, places=6)

    def test_genera_svg(self):
        self.generar("caja", EJEMPLOS / "pedidos_cajas.csv")
        archivos = sorted(self.tmp.glob("caja/*.svg"))
        self.assertTrue(any("_laser" in a.name for a in archivos))
        editable = ET.parse(self.tmp / "caja" / "caja_Ana_hoja1.svg").getroot()
        self.assertEqual(mm(editable.get("width")), 300)
        cortes = [e for e in editable.iter(f"{SVG}path") if "stroke:#FF0000" in e.get("style", "")]
        textos = list(editable.iter(f"{SVG}text"))
        self.assertTrue(cortes and textos)
        if programas.inkscape():
            laser = ET.parse(self.tmp / "caja" / "caja_Ana_hoja1_laser.svg").getroot()
            self.assertEqual(list(laser.iter(f"{SVG}text")), [], "el SVG para láser no debe llevar texto vivo")

    def test_no_cabe_en_la_hoja(self):
        codigo, texto = correr("caja", "Ana", "--largo", "400", "--salida", self.tmp)
        self.assertEqual(codigo, 1)
        self.assertIn("no cabe", texto)


# ---------------------------------------------------------------------- termo
class Termo(Base):
    def test_vuelta_segun_diametro(self):
        self.generar("termo", EJEMPLOS / "pedidos_termos.csv")
        raiz = ET.parse(self.tmp / "termo" / "termo_Ana_d75.svg").getroot()
        self.assertAlmostEqual(mm(raiz.get("width")), 3.14159265 * 75, places=2)
        self.assertEqual(mm(raiz.get("height")), 40)

    def test_girar(self):
        self.generar("termo", "Ana", "-d", "80", "--girar")
        raiz = ET.parse(self.tmp / "termo" / "termo_Ana_d80.svg").getroot()
        self.assertEqual(mm(raiz.get("width")), 40)
        self.assertAlmostEqual(mm(raiz.get("height")), 3.14159265 * 80, places=2)


# ---------------------------------------------------------------------- sublimación
class Sublimacion(Base):
    def test_taza_y_playera(self):
        self.generar("sublimacion", EJEMPLOS / "pedidos_sublimacion.csv")
        d = self.tmp / "sublimacion"
        normal = ET.parse(d / "taza11_Sofia.svg").getroot()
        self.assertEqual((mm(normal.get("width")), mm(normal.get("height"))), (220, 93))
        self.assertIn("matrix(-1,0,0,1", (d / "taza11_Sofia_imprimir.svg").read_text(encoding="utf-8"))
        self.assertNotIn("matrix(-1,0,0,1", (d / "taza11_Sofia.svg").read_text(encoding="utf-8"))
        self.assertTrue((d / "playera_Ana.svg").is_file())
        if programas.inkscape():
            png = (d / "taza11_Sofia_imprimir.png").read_bytes()
            ancho = int.from_bytes(png[16:20], "big")
            self.assertAlmostEqual(ancho, 220 / 25.4 * 300, delta=3)       # 300 dpi

    def test_color_malo(self):
        codigo, texto = correr("sublimacion", "Ana", "--color", "rojo", "--salida", self.tmp)
        self.assertEqual(codigo, 1)
        self.assertIn("#RRGGBB", texto)


# ---------------------------------------------------------------------- llaveros (OpenSCAD)
@unittest.skipUnless(programas.openscad(), "OpenSCAD no está instalado")
class Llaveros(Base):
    def test_3mf_con_perfil(self):
        self.generar("llaveros", "Ana:star")
        tmf = self.tmp / "llaveros" / "individuals" / "Ana" / "Ana.3mf"
        with zipfile.ZipFile(tmf) as z:
            nombres = z.namelist()
            self.assertIn("3D/Objects/object_1.model", nombres)
            perfil = json.loads(z.read("Metadata/project_settings.config"))
        self.assertEqual(len(perfil["filament_colour"]), 3)
        for pieza in ("base", "letras", "figura"):
            self.assertTrue((tmf.parent / f"{pieza}.stl").is_file())

    def test_3mf_sin_perfiles_avisa(self):
        """Si se pierden lib/*.json el .3mf sale sin perfil y se avisa (otro proceso: el módulo ya está cargado)."""
        vacia = self.tmp / "sin_perfiles"
        vacia.mkdir()
        r = subprocess.run([sys.executable, str(AQUI / "mercaderia.py"), "llaveros", "Ana", "--salida", self.tmp],
                           capture_output=True, text=True, env={**os.environ, "BAMBU_PERFILES": str(vacia)},
                           encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("AVISO 3MF", r.stdout)
        with zipfile.ZipFile(self.tmp / "llaveros" / "individuals" / "Ana" / "Ana.3mf") as z:
            self.assertNotIn("Metadata/project_settings.config", z.namelist())
            self.assertIn("3D/3dmodel.model", z.namelist())


# ---------------------------------------------------------------------- encaje (Inkscape + numpy)
@unittest.skipUnless(programas.inkscape() and HAY_NUMPY, "falta Inkscape o numpy/Pillow")
class Encaje(Base):
    def test_esferas(self):
        self.generar("encaje", "Ana, Mateo")
        svg = self.tmp / "encaje" / "encaje_Encaje_01_esfera_12cm.svg"
        etiquetas = [e.get("{http://www.inkscape.org/namespaces/inkscape}label")
                     for e in ET.parse(svg).getroot().iter(f"{SVG}g")]
        self.assertIn("unido (para cortar)", etiquetas)
        self.assertTrue(svg.with_suffix(".png").is_file())


if __name__ == "__main__":
    print(f"Inkscape: {programas.inkscape() or 'NO'}   OpenSCAD: {programas.openscad() or 'NO'}   "
          f"numpy/Pillow: {'sí' if HAY_NUMPY else 'NO'}\n")
    unittest.main()
