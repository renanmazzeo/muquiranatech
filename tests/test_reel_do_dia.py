import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "marca"))
import reel_do_dia as r  # noqa: E402

V = [{"rotulo": "Fraude ou firmeza?"}, {"rotulo": "Lista: upgrade"}, {"rotulo": "Explicativo"}]


class TestReelDoDia(unittest.TestCase):
    def test_segunda_explicativo(self):
        self.assertEqual(r.escolher(V, dt.date(2027, 1, 4))["rotulo"], "Explicativo")

    def test_terca_fraude(self):
        self.assertEqual(r.escolher(V, dt.date(2027, 1, 5))["rotulo"], "Fraude ou firmeza?")

    def test_sem_o_preferido_vai_o_proximo(self):
        self.assertEqual(r.escolher(V[:2], dt.date(2027, 1, 4))["rotulo"], "Fraude ou firmeza?")


if __name__ == "__main__":
    unittest.main()
