import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "collector"))
import gog  # noqa: E402


def jogo(tipo="game", estado="default", final="9.09", base="13.99", moeda="BRL"):
    return {"id": "1", "slug": "x", "title": "Jogo™ Teste®", "productType": tipo, "productState": estado,
            "coverHorizontal": "https://img/x.png", "storeLink": "https://www.gog.com/en/game/x",
            "price": {"finalMoney": {"amount": final, "currency": moeda}, "baseMoney": {"amount": base, "currency": moeda}}}


class TestGog(unittest.TestCase):
    def test_preco_em_reais(self):
        it = gog.parse({"products": [jogo()], "pages": 3})[0][0]
        self.assertEqual((it["price"], it["list_price"], it["name"], it["cat"]), (9.09, 13.99, "Jogo Teste", "game"))

    def test_fora(self):
        for p in (jogo(tipo="dlc"), jogo(estado="coming-soon"), jogo(final="0"), jogo(moeda="USD")):
            self.assertEqual(gog.parse({"products": [p]})[0], [])


if __name__ == "__main__":
    unittest.main()
