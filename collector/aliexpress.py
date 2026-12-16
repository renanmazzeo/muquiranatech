"""AliExpress pela API oficial de afiliados (secrets ALIEXPRESS_APP_KEY, ALIEXPRESS_APP_SECRET, ALIEXPRESS_TRACKING_ID).

Só entra produto que (1) está na lista oficial "enviado do Brasil" do programa de afiliados (`AEB_BR_ShipFromBR_*`,
lida por `aliexpress.affiliate.featuredpromo.products.get`): a página mostra "Produto já no Brasil" e NÃO cobra imposto
de importação, então o preço é comparável ao das lojas brasileiras (conferido em 30/11/2026); e (2) é vendido por LOJA
OFICIAL de marca ("... Official Store"/"Flagship") ou por uma grande loja conhecida (LOJAS_GRANDES). Vendedor comum fica
de fora. Preço = `target_sale_price` em reais; link = `promotion_link` (já com o nosso rastreio de comissão).
Cupons: alguns produtos vêm com o cupom da loja (`promo_code_info`, liberado para afiliados). O catálogo grava esses
cupons em `cupons-aliexpress.json` (ao lado do banco da coleta) e o `exportar` mostra cada um só no produto dele.
"""
import datetime as dt
import hashlib
import hmac
import json
import os
import pathlib
import re
import time

import requests

import categorias

URL = "https://api-sg.aliexpress.com/sync"
LOJAS_GRANDES = {"Magalu Store"}  # lojas oficiais de varejistas brasileiros dentro do AliExpress
OFICIAL = re.compile(r"official|flagship|oficial", re.I)
# categoria de 2º nível do AliExpress (second_level_category_id) -> categoria do site. "?" = decide pelo nome do
# produto (categorias.classificar); o que não está aqui (capas, películas, câmeras, cozinha...) fica de fora; impressão 3D entra pelo nome (16/12).
CATS = {
    701: "notebook", 702: "notebook", 70803003: "notebook", 200048142: "notebook",  # desktops, notebooks, mini PC
    200154144: "ssd", 200001074: "ssd",                                            # armazenamento
    200001081: "perif", 200001083: "?", 200001076: "?",                            # periféricos, peças de PC
    200001086: "tablet", 200001077: "rede",
    100000310: "console", 100000306: "audio", 100000308: "?", 200003803: "?", 629: "?",  # games, áudio, TV/vídeo
    5090301: "celular", 100001205: "?",                                            # celulares, acessórios de celular
    3011: "casa",                                                                  # câmeras de segurança
    100000038: "?",                                                                # limpeza (só robô aspirador)
}
PADRAO = {200001083: None, 200001076: "gab", 100000308: "tv", 200003803: None, 629: None, 100001205: None,
          100000038: None}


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
    sub = int(p.get("second_level_category_id") or 0)
    nome0 = " ".join(str(p.get("product_title") or "").split())
    if sub not in CATS and not categorias.eh_imp3d(nome0):  # 16/12: impressão 3D entra pelo nome
        return None
    if str(p.get("target_sale_price_currency") or "BRL") != "BRL":
        return None
    preco = _num(p.get("target_sale_price"))
    nome = " ".join(str(p.get("product_title") or "").split())
    cat = "imp3d" if categorias.eh_imp3d(nome) else CATS[sub]
    if cat == "?":  # o nome costuma começar pela marca ("UGREEN Hub USB-C..."): tenta também sem a 1ª palavra
        palavras = nome.split()
        cat = next((c for c in (categorias.classificar(" ".join(palavras[k:]), None) for k in (0, 1)) if c),
                   PADRAO.get(sub))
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
        "cupom": _cupom(p.get("promo_code_info"), preco),
    }


def _cupom(pc, preco):
    """Cupom da loja que a API manda junto com o produto: só em reais, ainda válido e com a compra mínima atingida."""
    if not isinstance(pc, dict) or not pc.get("promo_code"):
        return None
    txt = str(pc.get("code_value") or "")
    m = re.search(r"BRL\s*([\d.]+)\s*off", txt, re.I)
    pct = re.search(r"(\d+(?:\.\d+)?)\s*%\s*off", txt, re.I)
    if not (m or pct):
        return None
    minimo = _num(pc.get("code_mini_spend"))
    if minimo and preco < minimo:
        return None
    try:  # o AliExpress usa o horário da China (UTC+8): assim o cupom some do site antes de vencer, nunca depois
        ate = dt.datetime.strptime(str(pc.get("code_availabletime_end")), "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=dt.timezone(dt.timedelta(hours=8)))
    except ValueError:
        return None
    if ate <= dt.datetime.now(dt.timezone.utc):
        return None
    c = {"codigo": str(pc["promo_code"]).strip(), "ate": ate.isoformat(), "minimo": minimo or None}
    if m:
        c["valor"] = _num(m.group(1))
    else:
        c["pct"] = _num(pct.group(1))
    return c


def _reais(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def gravar_cupons(itens, arq):
    """Agrupa os cupons por código e regra e grava no formato de collector/cupons.py, com a lista de produtos."""
    grupos = {}
    for it in itens:
        c = it.get("cupom")
        if not c:
            continue
        k = (c["codigo"], c.get("valor"), c.get("pct"), c.get("minimo"), c["ate"])
        grupos.setdefault(k, {**c, "produtos": []})["produtos"].append(it["code"])
    out = []
    for c in grupos.values():
        desc = f"{_reais(c['valor'])} de desconto" if c.get("valor") else f"{c['pct']:g}% de desconto"
        if c.get("minimo"):
            desc += f" em compras acima de {_reais(c['minimo'])}"
        out.append({"loja": "aliexpress", "codigo": c["codigo"], "titulo": desc + " (cupom da loja, pode acabar antes)",
                    "ate": c["ate"], "minimo": c.get("minimo"), "valor": c.get("valor"), "pct": c.get("pct"),
                    "produtos": sorted(c["produtos"]), "fonte": "aliexpress"})
    out.sort(key=lambda c: (c["codigo"], c["produtos"][0]))
    pathlib.Path(arq).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"  AliExpress: {len(out)} cupons em {sum(len(c['produtos']) for c in out)} produtos -> {arq}")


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
    itens = list(out.values())
    if itens:  # coleta que não trouxe nada não apaga os cupons de antes
        base = os.environ.get("MUQ_DB")
        arq = pathlib.Path(base).resolve().parent / "cupons-aliexpress.json" if base else             pathlib.Path(__file__).resolve().parents[1] / "data" / "cupons-aliexpress.json"
        gravar_cupons(itens, arq)
    return itens
