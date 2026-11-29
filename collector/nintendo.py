"""Nintendo eShop Brasil (www.nintendo.com/pt-br/store), jogos digitais de Nintendo Switch e Switch 2.

Lista: as páginas públicas da loja brasileira (mais vendidos, lançamentos e promoções; o robots.txt permite tudo)
trazem os jogos no `__NEXT_DATA__` (nome, nsuid, edição, foto, link). Preço: a API pública de preços do eShop
(`api.ec.nintendo.com/v1/price?country=BR`, até 50 jogos por vez), que dá o preço normal e o promocional com a data
de fim da promoção. Sem resposta da API, usa o preço da própria página. Pacotes de DLC ficam de fora.
"""
import datetime as dt
import html
import json
import re
import time

import requests

BASE = "https://www.nintendo.com"
PAGINAS = ("/pt-br/store/games/best-sellers/", "/pt-br/store/games/new-releases/", "/pt-br/store/sales-and-deals/")
PRECOS = "https://api.ec.nintendo.com/v1/price"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9",
}


class Blocked(Exception):
    pass


def _get(url, **kw):
    r = requests.get(url, headers=HEADERS, timeout=40, **kw)
    if r.status_code in (403, 429):
        raise Blocked(f"HTTP {r.status_code}")
    r.raise_for_status()
    return r


def produtos_da_pagina(page_html):
    """Jogos (sem DLC) achados no __NEXT_DATA__ de uma página da loja: {nsuid: produto}."""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page_html or "", re.S)
    if not m:
        return {}
    achados = {}

    def andar(o):
        if isinstance(o, dict):
            if (o.get("nsuid") and o.get("name") and o.get("urlKey") and isinstance(o.get("prices"), dict)
                    and not o.get("dlcType") and ((o.get("topLevelCategory") or {}).get("code") == "GAMES")):
                achados[str(o["nsuid"])] = o
            for v in o.values():
                andar(v)
        elif isinstance(o, list):
            for v in o:
                andar(v)
    andar(json.loads(m.group(1)))
    return achados


def _imagem(o):
    sq = (o.get("productImageSquare") or {}).get("publicId") or ""
    if sq.startswith("http"):
        return sq
    pid = (o.get("productImage") or {}).get("publicId")
    return f"https://assets.nintendo.com/image/upload/c_fill,w_400/{pid}" if pid else None


def _nome(o):
    nome = " ".join(html.unescape(str(o["name"])).replace("\xa0", " ").replace("™", "").replace("®", "").split())
    ed = o.get("edition")
    if ed and ed not in ("Standard Edition", "Edição padrão") and ed.lower() not in nome.lower():
        nome += f" ({ed})"
    if "switch" not in nome.lower():
        dois = str(o.get("urlKey", "")).endswith("-switch-2") or "SWITCH_2" in str(o.get("platformCode"))
        nome += " - Nintendo Switch 2" if dois else " - Nintendo Switch"
    return nome


def precos(nsuids, agora=None):
    """{nsuid: (preço de hoje, preço normal, fim da promoção em segundos Unix ou None)} pela API do eShop."""
    agora = agora or dt.datetime.now(dt.timezone.utc)
    out = {}
    for i in range(0, len(nsuids), 50):
        lote = nsuids[i:i + 50]
        j = _get(PRECOS, params={"country": "BR", "lang": "pt", "ids": ",".join(lote)}).json()
        for p in j.get("prices") or []:
            if p.get("sales_status") != "onsale" or not p.get("regular_price"):
                continue
            normal = float(p["regular_price"]["raw_value"])
            hoje, fim = normal, None
            d = p.get("discount_price")
            if d and d.get("raw_value"):
                ini = dt.datetime.fromisoformat(d["start_datetime"].replace("Z", "+00:00")) if d.get("start_datetime") else None
                ate = dt.datetime.fromisoformat(d["end_datetime"].replace("Z", "+00:00")) if d.get("end_datetime") else None
                if (not ini or ini <= agora) and (not ate or agora < ate):
                    hoje, fim = float(d["raw_value"]), (int(ate.timestamp()) if ate else None)
            out[str(p["title_id"])] = (round(hoje, 2), round(normal, 2), fim)
        time.sleep(1)
    return out


def catalogo(path="paginas", pausa=3.0):
    jogos = {}
    for pg in PAGINAS:
        try:
            jogos.update(produtos_da_pagina(_get(BASE + pg).text))
        except Blocked:
            raise
        except Exception as e:  # noqa: BLE001 — uma página com erro não derruba as outras
            print(f"  ! Nintendo {pg}: {e}")
        time.sleep(pausa)
    try:
        tabela = precos(list(jogos))
    except Exception as e:  # noqa: BLE001
        print(f"  ! API de preços da Nintendo: {e} (usando o preço das páginas)")
        tabela = {}
    out = []
    for nsuid, o in jogos.items():
        if nsuid in tabela:
            hoje, normal, fim = tabela[nsuid]
        else:
            pr = o.get("prices") or {}
            hoje, normal, fim = pr.get("finalPrice"), pr.get("regularPrice"), None
        if not hoje or float(hoje) <= 0:
            continue
        out.append({
            "code": nsuid, "name": _nome(o), "price": float(hoje), "list_price": max(float(normal or 0), float(hoje)),
            "seller": "Nintendo", "img": _imagem(o), "url": f"{BASE}/pt-br/store/products/{o['urlKey']}/",
            "available": True, "offer_ends": fim, "cat": "game",
        })
    return out
