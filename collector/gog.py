"""GOG (www.gog.com): loja oficial de jogos para PC, sem DRM.

Usa a API pública do catálogo que a própria loja usa (`catalog.gog.com/v1/catalog`, permitida no robots.txt), com
preço em reais para o Brasil (`countryCode=BR`, `currencyCode=BRL`): `price.finalMoney` é o preço de hoje e
`price.baseMoney` o "de". Mais vendidos primeiro, 48 por página. Só jogos (sem DLC) já lançados e à venda.
Conferido em 29/11/2026 contra a API de preço da ficha (`api.gog.com/products/<id>/prices?countryCode=BR`).
"""
import time

import requests

API = "https://catalog.gog.com/v1/catalog"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept": "application/json",
}


class Blocked(Exception):
    pass


def _num(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return 0.0


def _item(p):
    pr = p.get("price") or {}
    final = _num((pr.get("finalMoney") or {}).get("amount"))
    if p.get("productType") != "game" or p.get("productState") != "default" or final <= 0:
        return None
    if ((pr.get("finalMoney") or {}).get("currency")) != "BRL":
        return None
    return {
        "code": str(p["id"]),
        "name": " ".join(str(p.get("title") or "").replace("®", "").replace("™", "").split()),
        "price": final,
        "list_price": max(_num((pr.get("baseMoney") or {}).get("amount")), final),
        "seller": "GOG",
        "img": p.get("coverHorizontal"),
        "url": p.get("storeLink") or f"https://www.gog.com/en/game/{p.get('slug')}",
        "available": True,
        "offer_ends": None,
        "cat": "game",
    }


def parse(dados):
    return [x for x in (_item(p) for p in (dados or {}).get("products") or []) if x], (dados or {}).get("pages") or 1


def _get(pagina):
    r = requests.get(API, headers=HEADERS, timeout=40, params={
        "limit": 48, "order": "desc:bestselling", "productType": "in:game", "page": pagina,
        "countryCode": "BR", "locale": "en-US", "currencyCode": "BRL"})
    if r.status_code in (403, 429):
        raise Blocked(f"HTTP {r.status_code}")
    r.raise_for_status()
    return r.json()


def catalogo(path="maisvendidos", pausa=2.0, max_paginas=15):
    """Os jogos mais vendidos (até max_paginas x 48), sem repetir."""
    out, pagina, total = {}, 1, 1
    while pagina <= min(total, max_paginas):
        itens, total = parse(_get(pagina))
        for it in itens:
            out.setdefault(it["code"], it)
        pagina += 1
        time.sleep(pausa)
    return list(out.values())
