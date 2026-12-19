import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from avisos_clientes.core import (  # noqa: E402
    Cliente,
    cargar_clientes,
    normalizar_telefono,
    renderizar,
)

EJEMPLO = Path(__file__).resolve().parents[1] / "examples" / "clientes.csv"


class TestTelefonos(unittest.TestCase):
    def test_mexico_10_digitos(self):
        self.assertEqual(normalizar_telefono("55 1234 5678"), "+525512345678")

    def test_ya_con_codigo_de_pais(self):
        self.assertEqual(normalizar_telefono("+52 55 1234 5678"), "+525512345678")

    def test_invalido(self):
        with self.assertRaises(ValueError):
            normalizar_telefono("123")


class TestConsentimiento(unittest.TestCase):
    def test_solo_con_permiso_y_sin_baja(self):
        clientes = cargar_clientes(EJEMPLO)
        sms = [c.nombre for c in clientes if c.puede_recibir("sms")]
        email = [c.nombre for c in clientes if c.puede_recibir("email")]
        self.assertEqual(sms, ["Cliente Ejemplo"])
        self.assertEqual(email, ["Cliente Ejemplo", "Sin Permiso SMS"])


class TestPlantillas(unittest.TestCase):
    def test_nombre(self):
        cliente = Cliente(nombre="Ana")
        self.assertEqual(renderizar("Hola {nombre}", cliente), "Hola Ana")

    def test_marcador_desconocido(self):
        with self.assertRaises(ValueError):
            renderizar("Hola {apellido}", Cliente(nombre="Ana"))


if __name__ == "__main__":
    unittest.main()
