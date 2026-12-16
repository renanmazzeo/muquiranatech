"""Categoria "Impressão 3D" (16/12): impressoras, filamentos e resinas; peça solta e lâmpada de filamento ficam fora."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collector"))
import categorias  # noqa: E402


class TestImp3D(unittest.TestCase):
    def test_entra(self):
        for n in ["Impressora 3D Bambu Lab A1 Mini - A1M", "Filamento PLA Cinza Claro Velvet 1kg",
                  "Filamento PETG Voolt 1kg", "Resina 3D Elegoo Standard 1kg", "Creality Ender-3 V3 SE Impressora 3D FDM",
                  "ELEGOO PLA Filamento 1.75mm 1kg"]:
            self.assertEqual(categorias.classificar(n), "imp3d", n)

    def test_fica_fora(self):
        for n in ["Lâmpada Smart Filamento Wi-Fi LED", "Impressora Multifuncional HP Smart Tank",
                  "Kit Bico Hotend para impressora 3d", "Creality bico hotend impressora 3d"]:
            self.assertNotEqual(categorias.classificar(n), "imp3d", n)
            self.assertFalse(categorias.eh_imp3d(n), n)


if __name__ == "__main__":
    unittest.main()
