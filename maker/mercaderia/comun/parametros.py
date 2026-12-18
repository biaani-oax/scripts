"""Opciones de un producto: se declaran una vez y sirven para la terminal y para el CSV.

    PARAMETROS = [
        Param("diametro", float, 75, "diámetro del termo (mm)", minimo=20),
        Param("copias", int, 1, "veces que se repite el nombre", opciones=(1, 2)),
        Param("girar", bool, False, "girar 90° para el rotativo"),
    ]

En la terminal: --diametro 80 --copias 2 --girar
En el CSV: columnas 'diametro', 'copias', 'girar' (si/no) que cambian solo esa fila.
"""
import argparse
from dataclasses import dataclass, field

VERDADERO = {"si", "sí", "s", "true", "1", "x", "yes", "y"}
FALSO = {"no", "n", "false", "0", "", "-"}


@dataclass
class Param:
    nombre: str                     # identificador: diametro, alto_texto...
    tipo: type                      # float, int, str o bool
    defecto: object
    ayuda: str
    opciones: tuple = ()            # valores permitidos (vacío = cualquiera)
    minimo: float = None
    corto: str = None               # alias de una letra: -d
    meta: dict = field(default_factory=dict)

    @property
    def bandera(self):
        return "--" + self.nombre.replace("_", "-")

    def convertir(self, valor):
        """Texto (de la terminal o del CSV) -> valor del tipo correcto. ValueError si no se puede."""
        if not isinstance(valor, str):
            return valor
        texto = valor.strip()
        if self.tipo is bool:
            if texto.lower() in VERDADERO:
                return True
            if texto.lower() in FALSO:
                return False
            raise ValueError("usa si/no")
        if self.tipo in (int, float):
            texto = texto.replace(",", ".") if self.tipo is float else texto
            return self.tipo(texto)
        return texto

    def revisar(self, valor):
        """Mensaje de error, o None si el valor está bien."""
        if self.opciones and valor not in self.opciones:
            return f"vale '{valor}', debe ser uno de: {', '.join(map(str, self.opciones))}"
        if self.minimo is not None and valor is not None and valor < self.minimo:
            return f"vale {valor}, debe ser al menos {self.minimo}"
        return None


def agregar(ap, parametros):
    """Agrega las opciones del producto a un argparse. Por defecto quedan en None
    para distinguir 'no lo escribió' de 'escribió el valor por defecto'."""
    grupo = ap.add_argument_group("opciones del producto (también como columnas del CSV)")
    for p in parametros:
        banderas = [p.bandera] + ([p.corto] if p.corto else [])
        if p.tipo is bool:
            grupo.add_argument(*banderas, dest=p.nombre, action="store_const", const=True, default=None,
                               help=f"{p.ayuda} (columna CSV: si/no)")
        else:
            extra = f" [{'|'.join(map(str, p.opciones))}]" if p.opciones else ""
            grupo.add_argument(*banderas, dest=p.nombre, default=None, metavar=p.tipo.__name__.upper(),
                               help=f"{p.ayuda}{extra} (por defecto: {p.defecto})")


def resolver(parametros, args, pedidos, errores):
    """Completa cada pedido: valor de la fila > valor de la terminal > defecto.

    Agrega a 'errores' todo lo que no se pueda convertir o esté fuera de rango."""
    conocidos = {p.nombre: p for p in parametros}
    generales = {}
    for p in parametros:
        crudo = getattr(args, p.nombre, None)
        try:
            generales[p.nombre] = p.defecto if crudo is None else p.convertir(crudo)
        except ValueError as e:
            errores.append(f"{p.bandera}: '{crudo}' no es válido ({e})")
            continue
        problema = p.revisar(generales[p.nombre])
        if problema:
            errores.append(f"{p.bandera} {problema}")
    avisados = set()
    resueltos = []
    for pedido in pedidos:
        final = {"nombre": pedido["nombre"], **generales}
        origen = pedido.get("_origen", "")
        for columna, valor in pedido.items():
            if columna in ("nombre", "_origen"):
                continue
            p = conocidos.get(columna)
            if not p:
                if columna not in avisados:
                    avisados.add(columna)
                    print(f"aviso: la columna '{columna}' no es una opción de este producto; se ignora")
                continue
            try:
                final[columna] = p.convertir(valor)
            except ValueError as e:
                errores.append(f"{origen}{columna} = '{valor}' no es válido ({e})")
                continue
            problema = p.revisar(final[columna])
            if problema:
                errores.append(f"{origen}{columna} {problema}")
        resueltos.append(final)
    return resueltos


def mostrar_errores(errores):
    print("\nNo se generó nada. Corrige:\n")
    for e in errores:
        print(f"  x {e}")
    return 2


class Parser(argparse.ArgumentParser):
    """argparse que junta su error con los demás en vez de salir de inmediato."""

    def error(self, message):
        raise SystemExit(mostrar_errores([message]))
