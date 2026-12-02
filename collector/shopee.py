"""Shopee pela API oficial de afiliados (GraphQL, secrets SHOPEE_APP_ID e SHOPEE_SECRET).

Só lojas OFICIAIS de marcas de tecnologia com selo Shopee Mall (lista fechada LOJAS, achadas com
`shopOfferV2(shopType: [1])` em 01/12/2026). Vendedor comum nunca entra. Produto com variações de preço diferentes
(`priceMin` != `priceMax`) fica de fora, porque o preço da página depende da variação escolhida. Link = `offerLink`
(já com o nosso rastreio de comissão). A categoria do site vem do nome (`categorias.classificar`); o que não for
reconhecido como tecnologia fica de fora (ex.: eletroportáteis de cozinha das lojas de eletro).
"""
import hashlib
import json
import os
import time

import requests

import categorias

URL = "https://open-api.affiliate.shopee.com.br/graphql"
LOJAS = {  # shopId: nome
    1242225817: "Logitech", 362895213: "Redragon", 1719323300: "TP-Link", 859766415: "Intelbras",
    1217929826: "Baseus", 279868721: "Baseus", 1182771335: "Edifier", 239168233: "QCY", 1790623928: "QCY",
    250735991: "Haylou", 1219370908: "LG", 811034337: "Philco", 1542149313: "TCL Semp", 688161501: "Positivo",
    885771154: "Positivo Casa Inteligente", 389315825: "Multi", 1779444076: "Honor", 1720958136: "OPPO",
    1937531063: "Philips", 1182069552: "i2GO", 1613155624: "Geonav", 1177836673: "ELG", 527266444: "Motorola (acessórios)",
    811879342: "Britânia", 1921918493: "Elgin", 1515185730: "Wap",
}
CAMPOS = "itemId productName priceMin priceMax shopName shopId shopType imageUrl offerLink productLink"


class Blocked(Exception):
    pass


def gql(query, tentativas=5):
    app, sec = [(os.environ.get(k) or "").strip() for k in ("SHOPEE_APP_ID", "SHOPEE_SECRET")]
    if not (app and sec):
        raise RuntimeError("faltam os secrets da Shopee")
    corpo = json.dumps({"query": query}, separators=(",", ":"))
    for i in range(tentativas):
        ts = str(int(time.time()))
        sig = hashlib.sha256((app + ts + corpo + sec).encode()).hexdigest()
        r = requests.post(URL, data=corpo, timeout=60, headers={
            "Content-Type": "application/json", "Authorization": f"SHA256 Credential={app}, Timestamp={ts}, Signature={sig}"})
        if r.status_code in (403, 429):
            raise Blocked(f"HTTP {r.status_code}")
        j = r.json()
        if not j.get("errors"):
            return j.get("data") or {}
        msg = json.dumps(j["errors"])[:200]
        if "10000" not in msg or i == tentativas - 1:  # 10000 = "System Error" passageiro: tenta de novo
            raise RuntimeError(f"Shopee: {msg}")
        time.sleep(5 * (i + 1))  # 5, 10, 15, 20 s
    return {}


def _item(p, loja):
    try:
        pmin, pmax = round(float(p.get("priceMin")), 2), round(float(p.get("priceMax")), 2)
    except (TypeError, ValueError):
        return None
    if pmin <= 0 or abs(pmax - pmin) > 0.009 or 1 not in (p.get("shopType") or []):
        return None
    nome = " ".join(str(p.get("productName") or "").split())
    palavras = nome.split()
    cat = next((c for c in (categorias.classificar(" ".join(palavras[k:]), None) for k in (0, 1)) if c), None)
    if not cat:
        return None
    return {"code": str(p["itemId"]), "name": nome[:200], "price": pmin, "list_price": pmin,
            "seller": f"{loja} (loja oficial)", "img": p.get("imageUrl"), "url": p.get("offerLink") or p.get("productLink"),
            "available": True, "offer_ends": None, "cat": cat}


def _loja(sid, loja, out, pausa, max_paginas):
    """Lê as páginas de uma loja. Devolve False se a API falhou no meio (para tentar de novo depois)."""
    for pg in range(1, max_paginas + 1):
        try:
            d = gql('{productOfferV2(shopId: %d, limit: 50, page: %d) {nodes {%s} pageInfo {hasNextPage}}}' % (sid, pg, CAMPOS))
        except Blocked:
            raise
        except Exception as e:  # noqa: BLE001
            print(f"  ! Shopee {loja} pág {pg}: {str(e)[:120]}")
            return False
        res = d.get("productOfferV2") or {}
        for p in res.get("nodes") or []:
            it = _item(p, loja)
            if it:
                out.setdefault(it["code"], it)
        time.sleep(pausa)
        if not (res.get("pageInfo") or {}).get("hasNextPage"):
            return True
    return True


def catalogo(path="lojas-oficiais", pausa=1.2, max_paginas=20):
    """As lojas oficiais; as que falharam (erro passageiro "System Error" da API) ganham mais 2 passadas no fim."""
    out, falhas = {}, list(LOJAS.items())
    for passada in range(3):
        if passada:
            print(f"  Shopee: nova tentativa em {len(falhas)} loja(s)")
            time.sleep(30)
        falhas = [(sid, loja) for sid, loja in falhas if not _loja(sid, loja, out, pausa, max_paginas)]
        if not falhas:
            break
    return list(out.values())
