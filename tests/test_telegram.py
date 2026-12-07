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
        # b: mesma categoria, só entra depois das outras; d: só 1% abaixo; e: histórico curto
        self.assertEqual(ids, ["a", "c", "b"])
        ids = [p["id"] for p, _ in tg.escolher(dados, 2, {})]
        self.assertEqual(ids, ["a", "c"])  # com pouco espaço, varia a categoria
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


class TestTemas(unittest.TestCase):
    def test_pechincha_uma_por_faixa_e_volta_para_destaques(self):
        dados = {"produtos": [prod("p8", "audio", 8, normal=12), prod("p18", "perif", 18, normal=25),
                              prod("p45", "ssd", 45, normal=60), prod("p300", "monitor", 300, normal=400)]}
        e = tg.escolher(dados, 5, {}, "pechincha")
        self.assertEqual([p["id"] for p, _ in e], ["p8", "p18", "p45"])  # por preço, sem o de R$ 300
        self.assertTrue(all(a["tema"] == "pechincha" for _, a in e))
        e = tg.escolher(dados, 5, {}, "historia")  # ninguém no menor preço da história? volta para destaques
        self.assertTrue(e and all(a.get("tema", "destaques") == "destaques" for _, a in e) or
                        all(a["tema"] == "historia" for _, a in e))

    def test_nota_marca_e_acessorio(self):
        a = {"vs": -0.2, "menor": 50, "dias": 60, "tipo": "veredito"}
        jbl = {"id": "x:1", "n": "Fone JBL Tune 520", "cat": "audio", "cur": 100}
        cabo = {"id": "x:2", "n": "Cabo USB-C genérico", "cat": "audio", "cur": 100}
        self.assertGreater(tg.nota(jbl, a), tg.nota(cabo, a))


class TestFirmeza(unittest.TestCase):
    def test_nome_da_temporada(self):
        self.assertEqual(tg.nome_firmeza(dt.date(2026, 11, 27)), "Black Firmeza")
        self.assertEqual(tg.nome_firmeza(dt.date(2026, 12, 7)), "Cyber Firmeza")
        self.assertEqual(tg.nome_firmeza(dt.date(2026, 12, 8)), "Natal Firmeza")
        self.assertEqual(tg.nome_firmeza(dt.date(2027, 1, 5)), "Firmeza do Muquirana")

    def test_so_firmeza_e_sem_voltar_para_destaques(self):
        dados = {"produtos": [prod("a", "cpu", 800), prod("b", "gpu", 900), prod("c", "ssd", 850), prod("d", "ram", 940)]}
        e = tg.escolher(dados, 10, {}, "firmeza")
        self.assertEqual(sorted(p["id"] for p, _ in e), ["a", "b", "c"])  # d: só 6% abaixo do normal
        self.assertEqual(tg.escolher(dados, 10, {k: dt.date.today().isoformat() for k in "abc"}, "firmeza"), [])
