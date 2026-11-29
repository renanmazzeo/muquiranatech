import datetime as dt
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "collector"))
import telegram_ofertas as tg  # noqa: E402


def prod(pid, cat, hoje_preco, normal=1000, dias=120):
    hoje = dt.date.today()
    hist = [[(hoje - dt.timedelta(days=d)).isoformat(), normal] for d in range(dias, 0, -10)]
    hist.append([hoje.isoformat(), hoje_preco])
    return {"id": pid, "cat": cat, "st": "kabum", "n": pid, "cur": hoje_preco, "hist": hist, "url": "https://x/" + pid}


class TestTelegram(unittest.TestCase):
    def test_so_oferta_de_verdade_sem_repetir(self):
        dados = {"produtos": [prod("a", "cpu", 800), prod("b", "cpu", 850), prod("c", "gpu", 900),
                              prod("d", "ssd", 990), prod("e", "ram", 700, dias=10)]}
        ids = [p["id"] for p, _ in tg.escolher(dados, 5, {})]
        self.assertEqual(ids, ["a", "c"])  # b: mesma categoria; d: só 1% abaixo; e: histórico curto
        ids = [p["id"] for p, _ in tg.escolher(dados, 5, {"a": dt.date.today().isoformat()})]
        self.assertEqual(ids, ["b", "c"])  # "a" já foi postado nesta semana

    def test_link_de_comissao(self):
        p = prod("xiaomi:1", "celular", 800)
        p["st"] = "xiaomi"
        self.assertIn("lmdee.link/deep/muquirana-tech", tg.link_loja(p, {"afil": True}))
        self.assertEqual(tg.link_loja(p, {"afil": False}), p["url"])


if __name__ == "__main__":
    unittest.main()


class TestQueda(unittest.TestCase):
    def test_baixou_com_historico_curto(self):
        hoje = dt.date.today()
        h = [[(hoje - dt.timedelta(days=d)).isoformat(), 100] for d in (5, 4, 3, 2, 1)] + [[hoje.isoformat(), 85]]
        p = {"id": "kabum:1", "cat": "ssd", "st": "kabum", "n": "SSD", "cur": 85, "hist": h, "url": "u"}
        q = tg.queda(p, hoje.toordinal())
        self.assertEqual(q["tipo"], "queda")
        self.assertIn("desde que o Muquirana começou a acompanhar", tg.texto(p, q, {"nome": "KaBuM!"}))
        p2 = dict(p, cur=95, hist=h[:-1] + [[hoje.isoformat(), 95]])
        self.assertIsNone(tg.queda(p2, hoje.toordinal()))  # só 5% abaixo: não é oferta
