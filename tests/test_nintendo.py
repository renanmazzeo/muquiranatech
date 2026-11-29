import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "collector"))
import nintendo  # noqa: E402


def pagina(*prods):
    d = {"props": {"pageProps": {"page": {"content": {"merchandisedGrid": list(prods)}}}}}
    return '<script id="__NEXT_DATA__" type="application/json">' + json.dumps(d) + "</script>"


def prod(nsuid="70010000000185", nome="Metroid™ Dread", dlc=None, url="metroid-dread-switch"):
    return {"nsuid": nsuid, "name": nome, "urlKey": url, "prices": {"finalPrice": 230.93, "regularPrice": 329.9},
            "dlcType": dlc, "topLevelCategory": {"code": "GAMES"}, "edition": "Standard Edition"}


class TestNintendo(unittest.TestCase):
    def test_lista_sem_dlc(self):
        achados = nintendo.produtos_da_pagina(pagina(prod(), prod("2", dlc={"code": "ROM_BUNDLE"})))
        self.assertEqual(list(achados), ["70010000000185"])
        self.assertEqual(nintendo._nome(achados["70010000000185"]), "Metroid Dread - Nintendo Switch")
        self.assertTrue(nintendo._nome(prod(url="x-switch-2")).endswith("Nintendo Switch 2"))


if __name__ == "__main__":
    unittest.main()
