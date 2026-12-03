import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "collector"))
import aliexpress  # noqa: E402
import cupons  # noqa: E402

PC = {"code_campaigntype": "1", "code_availabletime_end": "2099-12-30 23:59:59", "code_quantity": "60",
      "code_availabletime_start": "2026-11-01 03:20:00", "code_value": "On order over BRL 187.4 , get BRL 18.74 off",
      "promo_code": "FFBR110", "code_mini_spend": "187.4"}


class CupomAliExpress(unittest.TestCase):
    def test_cupom_em_reais(self):
        c = aliexpress._cupom(PC, 189.27)
        self.assertEqual(c["codigo"], "FFBR110")
        self.assertEqual(c["valor"], 18.74)
        self.assertEqual(c["minimo"], 187.4)
        self.assertTrue(c["ate"].startswith("2099-12-30T23:59:59+08:00"))

    def test_preco_abaixo_do_minimo_fica_fora(self):
        self.assertIsNone(aliexpress._cupom(PC, 150.0))

    def test_vencido_ou_sem_codigo_fica_fora(self):
        self.assertIsNone(aliexpress._cupom({**PC, "code_availabletime_end": "2020-01-01 00:00:00"}, 200))
        self.assertIsNone(aliexpress._cupom({**PC, "promo_code": ""}, 200))
        self.assertIsNone(aliexpress._cupom(None, 200))

    def test_outra_moeda_fica_fora(self):
        self.assertIsNone(aliexpress._cupom({**PC, "code_value": "On order over USD 30 , get USD 3 off"}, 200))

    def test_grava_por_produto_e_site_le(self):
        itens = [{"code": "1", "cupom": aliexpress._cupom(PC, 190)}, {"code": "2", "cupom": aliexpress._cupom(PC, 300)},
                 {"code": "3", "cupom": None}]
        with tempfile.TemporaryDirectory() as d:
            arq = Path(d) / "c.json"
            aliexpress.gravar_cupons(itens, arq)
            dados = json.loads(arq.read_text(encoding="utf-8"))
            self.assertEqual(len(dados), 1)
            self.assertEqual(dados[0]["produtos"], ["1", "2"])
            self.assertIn("R$ 18,74 de desconto em compras acima de R$ 187,40", dados[0]["titulo"])
            vazio = Path(d) / "vazio.json"
            vazio.write_text("[]", encoding="utf-8")
            with mock.patch.object(cupons, "ALIEXPRESS", arq), mock.patch.object(cupons, "MANUAL", vazio), \
                    mock.patch.object(cupons, "AUTO", vazio):
                v = cupons.validos()
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["produtos"], ["1", "2"])
        self.assertNotIn("pct", v[0])  # campos vazios não vão para o data.js


if __name__ == "__main__":
    unittest.main()
