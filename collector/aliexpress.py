"""AliExpress pela API oficial de afiliados (secrets ALIEXPRESS_APP_KEY, ALIEXPRESS_APP_SECRET, ALIEXPRESS_TRACKING_ID).

Só entra produto que (1) está na lista oficial "enviado do Brasil" do programa de afiliados (`AEB_BR_ShipFromBR_*`,
lida por `aliexpress.affiliate.featuredpromo.products.get`): a página mostra "Produto já no Brasil" e NÃO cobra imposto
de importação, então o preço é comparável ao das lojas brasileiras (conferido em 30/11/2026); e (2) é vendido por LOJA
OFICIAL de marca ("... Official Store"/"Flagship") ou por uma grande loja conhecida (LOJAS_GRANDES). Vendedor comum fica
de fora. Preço = `target_sale_price` em reais; link = `promotion_link` (já com o nosso rastreio de comissão).
"""
import hashlib
import hmac
import os
import re
import time

import requests

import categorias

URL = "https://api-sg.aliexpress.com/sync"
LOJAS_GRANDES = {"Magalu Store"}  # lojas oficiais de varejistas brasileiros dentro do AliExpress
OFICIAL = re.compile(r"official|flagship|oficial", re.I)
# categorias de 1º nível do AliExpress com tecnologia (as outras: casa, roupas, ferramentas, automotivo...)
CATS_TECH = ("Eletrônicos", "Computador e escritório", "Celulares e telecomunicações", "Acessórios para telefones",
             "Eletrodomésticos e Portáteis", "Segurança e proteção")


class Blocked(Exception):
    pass


def _chaves():
    ak, sec, tid = [(os.environ.get(k) or "").strip() for k in
                    ("ALIEXPRESS_APP_KEY", "ALIEXPRESS_APP_SECRET", "ALIEXPRESS_TRACKING_ID")]
    if not (ak and sec and tid):
        raise RuntimeError("faltam os secrets do AliExpress")
    return ak, sec, tid


def chamar(metodo, **p):
    ak, sec, _ = _chaves()
    p = {"method": metodo, "app_key": ak, "sign_method": "sha256", "timestamp": str(int(time.time() * 1000)),
         **{k: str(v) for k, v in p.items()}}
    p["sign"] = hmac.new(sec.encode(), "".join(k + p[k] for k in sorted(p)).encode(), hashlib.sha256).hexdigest().upper()
    r = requests.post(URL, data=p, timeout=60)
    if r.status_code in (403, 429):
        raise Blocked(f"HTTP {r.status_code}")
    j = r.json()
    if "error_response" in j:
        raise RuntimeError(f"AliExpress: {j['error_response'].get('code')} {j['error_response'].get('msg')}")
    return next((v for k, v in j.items() if k.endswith("_response")), {}) or {}


def lista_brasil():
    """Nome atual da lista oficial de produtos enviados do Brasil (muda de data de vez em quando)."""
    r = chamar("aliexpress.affiliate.featuredpromo.get")
    promos = ((((r.get("resp_result") or {}).get("result") or {}).get("promos") or {}).get("promo")) or []
    nomes = sorted((p.get("promo_name") or "") for p in promos if str(p.get("promo_name", "")).startswith("AEB_BR_ShipFromBR"))
    if not nomes:
        raise RuntimeError("lista 'AEB_BR_ShipFromBR' não encontrada")
    return nomes[-1]


def _num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return 0.0


def _item(p):
    loja = str(p.get("shop_name") or "")
    if not (OFICIAL.search(loja) or loja in LOJAS_GRANDES):
        return None
    if not any(str(p.get("first_level_category_name") or "").startswith(c) for c in CATS_TECH):
        return None
    if str(p.get("target_sale_price_currency") or "BRL") != "BRL":
        return None
    preco = _num(p.get("target_sale_price"))
    nome = " ".join(str(p.get("product_title") or "").split())
    # o nome costuma começar pela marca ("UGREEN Hub USB-C..."): tenta também sem as 1-2 primeiras palavras
    palavras = nome.split()
    cat = next((c for c in (categorias.classificar(" ".join(palavras[k:]), None) for k in (0, 1, 2)) if c), None)
    if preco <= 0 or not nome or not cat:
        return None
    return {
        "code": str(p.get("product_id")),
        "name": nome[:200],
        "price": preco,
        "list_price": max(_num(p.get("target_original_price")), preco),
        "seller": loja.replace(" Store", "") if loja in LOJAS_GRANDES else loja,
        "img": p.get("product_main_image_url"),
        "url": p.get("promotion_link") or p.get("product_detail_url"),
        "available": True,
        "offer_ends": None,
        "cat": cat,
    }


# categorias de 1º nível com tecnologia: Computador e escritório, Eletrônicos, Celulares, Acessórios de celular,
# Eletrodomésticos (só o que o classificador reconhece como tecnologia, ex.: robô aspirador) e Segurança
CATEGORIAS = (7, 44, 509, 202192403, 6, 30)


def catalogo(path="enviado-do-brasil", pausa=1.0, max_paginas_por_categoria=150):
    """Os produtos de tecnologia de lojas oficiais da lista "enviado do Brasil", categoria por categoria.
    A API às vezes devolve uma página vazia no meio da lista: ela é pulada (só para depois de 3 seguidas)."""
    import math
    _, _, tid = _chaves()
    promo = lista_brasil()
    out, lidas = {}, 0
    for cid in CATEGORIAS:
        pagina, total_pags, vazias = 1, 1, 0
        while pagina <= min(total_pags, max_paginas_por_categoria) and vazias < 3:
            try:
                r = chamar("aliexpress.affiliate.featuredpromo.products.get", promotion_name=promo, category_id=cid,
                           page_no=pagina, page_size=50, target_currency="BRL", target_language="PT", country="BR",
                           tracking_id=tid)
            except Blocked:
                raise
            except Exception as e:  # noqa: BLE001 — uma página com erro não derruba a categoria
                print(f"  ! AliExpress cat {cid} pág {pagina}: {e}")
                r = {}
            res = ((r.get("resp_result") or {}).get("result") or {})
            if res.get("total_record_count"):
                total_pags = math.ceil(int(res["total_record_count"]) / 50)
            ps = ((res.get("products") or {}).get("product")) or []
            vazias = 0 if ps else vazias + 1
            for p in ps:
                it = _item(p)
                if it:
                    out.setdefault(it["code"], it)
            pagina += 1
            lidas += 1
            time.sleep(pausa)
    print(f"  AliExpress: lista {promo}, {lidas} páginas lidas")
    return list(out.values())
