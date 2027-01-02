"""Páginas do Google (02/01/2027): quais o Google deve guardar e a página de produto fora de venda."""
import datetime as dt
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "collector"))
import paginas  # noqa: E402

HOJE = dt.date.today()


def dia(n):
    return (HOJE - dt.timedelta(days=n)).isoformat()


def prod(nome="Placa de Vídeo RTX 5060 8GB", cat="gpu", cur=1999.0, primeiro=40, **kw):
    p = {"id": "kabum:123", "n": nome, "cat": cat, "st": "kabum", "url": "https://www.kabum.com.br/produto/123",
         "img": None, "cur": cur, "hist": [[dia(primeiro), cur * 1.1], [dia(0), cur]], "at": dia(0) + "T10:00+00:00"}
    p.update(kw)
    return p


class TestIndexar(unittest.TestCase):
    def test_produto_bom_com_historico(self):
        self.assertTrue(paginas.indexar(prod()))

    def test_historico_curto_nao(self):
        self.assertFalse(paginas.indexar(prod(primeiro=10)))

    def test_acessorio_generico_nao(self):
        self.assertFalse(paginas.indexar(prod(nome="Cabo HDMI 2.0 de 2 metros", cat="perif", cur=49.9)))

    def test_barato_nao_mas_jogo_sim(self):
        self.assertFalse(paginas.indexar(prod(nome="Mouse simples", cat="perif", cur=19.9)))
        self.assertTrue(paginas.indexar(prod(nome="Hollow Knight", cat="game", cur=9.9)))

    def test_fora_de_venda_conta_ate_o_ultimo_preco(self):
        p = prod(primeiro=40, fora=True, visto=dia(25))
        p["hist"] = [[dia(40), 2100.0], [dia(25), 1999.0]]  # só 15 dias de preço
        self.assertFalse(paginas.indexar(p))
        p["hist"] = [[dia(80), 2100.0], [dia(25), 1999.0]]
        self.assertTrue(paginas.indexar(p))


class TestForaDeVenda(unittest.TestCase):
    def banco(self):
        d = tempfile.mkdtemp()
        b = Path(d) / "x.db"
        c = sqlite3.connect(b)
        c.execute("create table products(id,store,name,cat,url,img,checked_at,last_seen)")
        c.execute("create table prices(day,product_id,price,source)")
        linhas = [("kabum:1", "vivo", 40, 0), ("kabum:2", "saiu com historico", 40, 5),
                  ("kabum:3", "saiu sem historico", 6, 5), ("kabum:4", "saiu ha muito tempo", 200, 120)]
        for pid, nome, ini, fim in linhas:
            c.execute("insert into products values(?,?,?,?,?,?,?,?)",
                      (pid, "kabum", nome, "gpu", "https://x", None, dia(fim) + "T10:00+00:00", dia(fim)))
            c.execute("insert into prices values(?,?,?,?)", (dia(ini), pid, 100.0, "live"))
            c.execute("insert into prices values(?,?,?,?)", (dia(fim), pid, 90.0, "live"))
        c.commit()
        c.close()
        return b

    def test_so_quem_saiu_ha_pouco_e_tem_historico(self):
        fora = paginas.fora_de_venda({"kabum:1"}, self.banco())
        self.assertEqual([p["id"] for p in fora], ["kabum:2"])
        self.assertEqual(fora[0]["cur"], 90.0)

    def test_pagina_diz_fora_de_venda_sem_preco_de_hoje(self):
        p = paginas.fora_de_venda({"kabum:1"}, self.banco())[0]
        h = paginas.pagina_produto(p, {"kabum": {"nome": "KaBuM!", "afil": False}}, [])
        self.assertIn("FORA DE VENDA", h)
        self.assertIn("Último preço visto: <b>R$ 90,00</b>", h)
        self.assertNotIn("application/ld+json", h)  # sem oferta para o Google (não está à venda)
        self.assertNotIn("noindex", h)  # 35 dias de preço de uma placa de vídeo: o Google pode guardar

    def test_sem_banco_nao_quebra(self):
        self.assertEqual(paginas.fora_de_venda(set(), "/nao/existe.db"), [])


if __name__ == "__main__":
    unittest.main()
