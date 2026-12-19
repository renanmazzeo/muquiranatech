import pathlib
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "collector"))
import dell  # noqa: E402

CONFIG = '''<div class="card-deck-item x" data-product-id={cod} data-y=[]><div data-bind="html: marketPrice-{cod}">{de}</div>
<span class="h3 sale-price" translate=no>R$ 5.998,70</span>
<div>R$ 5.698,66 &#xE0; vista no PIX</div><div>Ou R$ 5.998,70 em 12x s/ juros de R$ 499,89</div>
<div>Processador</div><div>Intel&#xAE; Core&#x2122; i5-1334U, 10 n&#xFA;cleos</div><div>Sistema operacional</div><div>Windows 11 Home</div>
<div>Mem&#xF3;ria</div><div>8 GB, DDR5</div><div>Armazenamento</div><div>512 GB, SSD</div>
<div>Tela</div><div>FHD de 15,6" (1920 x 1080)</div><a>Especifica&#xE7;&#xF5;es Completas</a><b>{extra}</b></div>'''
PAGINA = "<p>Modelo: DC15250</p>" + CONFIG.format(cod="dc_1", de="<s>R$ 6.500,00</s>", extra="Adicionar ao carrinho") + \
    CONFIG.format(cod="dc_2", de="", extra="Esgotado").replace("8 GB, DDR5", "16 GB, DDR5") + \
    CONFIG.format(cod="dc_1_promo", de="", extra="")
MONITOR = '''<article id="se1"><div data-product-id="se1"></div><h3 class="t">
 <a href="https://www.dell.com/pt-br/shop/monitors/apd/x/se1/-" target="_self">Monitor Dell 24 - SE1</a></h3>
<span class="ps-dell-price-amount">R$ 1.338,99</span></article>'''


class TestDell(unittest.TestCase):
    def test_configuracao_usa_preco_do_pix_e_link_direto(self):
        with mock.patch.object(dell, "_get", return_value=PAGINA):
            a, b = dell._familia("https://www.dell.com/pt-br/shop/laptop-computers/spd/dc", "Notebook Dell 15", "img")
        self.assertEqual((a["code"], a["price"], a["list_price"]), ("dc_1", 5698.66, 6500.0))
        self.assertTrue(a["url"].endswith("/spd/dc/dc_1"))
        self.assertEqual(a["name"], 'Notebook Dell 15 DC15250 - Intel Core i5-1334U, 8 GB DDR5, SSD 512 GB, Tela 15,6", Windows 11 Home')
        self.assertTrue(a["available"])
        self.assertFalse(b["available"])  # esgotado fica fora do site

    def test_nome_com_placa_de_video(self):
        n = dell._nome_config("PC Gamer Alienware", "ACT1250", {"Processador": "Intel® Core™ Ultra 9 285K, 24 núcleos",
                              "Placa grafica": "NVIDIA® GeForce RTX™ 5080, 16 GB GDDR7", "Memória": "32 GB, DDR5"})
        self.assertEqual(n, "PC Gamer Alienware ACT1250 - Intel Core Ultra 9 285K, RTX 5080, 32 GB DDR5")

    def test_limpa_nome(self):
        self.assertEqual(dell._limpa("Novo Notebook Gamer Alienware™ 15"), "Notebook Gamer Alienware 15")
        self.assertEqual(dell._limpa("Monitor Dell Pro 20 \u00ad- E2026H"), "Monitor Dell Pro 20 - E2026H")

    def test_monitor(self):
        it = dell._simples(dell._cartoes(MONITOR)[0])
        self.assertEqual((it["code"], it["name"], it["price"]), ("se1", "Monitor Dell 24 - SE1", 1338.99))


if __name__ == "__main__":
    unittest.main()
