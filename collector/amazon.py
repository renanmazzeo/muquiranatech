"""Amazon Brasil: página de busca filtrada para "vendido e entregue pela Amazon.com.br".

O filtro rh=p_6:<id do vendedor> deixa só produtos da própria Amazon (nada de marketplace).
Anúncios patrocinados são ignorados: eles nem sempre respeitam o filtro de vendedor.
Devolve itens no mesmo formato do kabum.py, para o resto do coletor tratar as lojas igual.
"""
import html as htmllib
import re
import time

import os
import urllib.parse

import requests

BASE = "https://www.amazon.com.br"
# Robô da Amazon no Cloudflare (amazon/worker.js): no GitHub a Amazon responde 503, pela rede do Cloudflare responde.
# Com AMAZON_PROXY (endereço do Worker) e AMAZON_PROXY_CHAVE, a busca passa por ele; sem eles, vai direto (PC do dono).
PROXY, CHAVE = os.environ.get("AMAZON_PROXY"), os.environ.get("AMAZON_PROXY_CHAVE")
AMAZON_SELLER = "A1ZZFT5FULY4LN"  # Amazon.com.br
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def link(asin, vendedor=AMAZON_SELLER):
    """Página do produto JÁ na oferta da própria Amazon (smid = vendedor Amazon.com.br). Sem o smid, a página abre na
    oferta de outro vendedor quando ele "ganha" a vitrine, com outro preço: em 08/12 o Galaxy Book6 abria na Samsung Loja
    Oficial (R$ 7.789,05) e a RTX 5060 Ti na PCYES (R$ 6.621,66), e o site mostrava o preço da Amazon (R$ 8.199 / R$ 5.499,01)."""
    return f"{BASE}/dp/{asin}?smid={vendedor}"


class Blocked(Exception):
    """A Amazon pediu captcha: parar a loja nesta rodada em vez de insistir."""


def _brl(s):
    s = htmllib.unescape(s or "").replace("\xa0", " ")
    m = re.search(r"([\d.]+,\d{2})", s)
    return float(m.group(1).replace(".", "").replace(",", ".")) if m else None


def parse(page):
    if "captcha" in page[:30000].lower() and "s-search-result" not in page:
        raise Blocked("captcha")
    starts = [m.start() for m in re.finditer(r'data-component-type="s-search-result"', page)]
    out, seen = [], set()
    for i, pos in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(page)
        head = page[max(0, pos - 800):pos]
        blk = page[pos:end]
        asin = re.findall(r'data-asin="(\w{10})"', head)
        if not asin or asin[-1] in seen:
            continue
        if re.fullmatch(r"\d{9}[\dX]", asin[-1]):  # ASIN só de números = ISBN de livro (o site é de tecnologia)
            continue
        if re.search(r"AdHolder|puis-sponsored|Patrocinado", blk[:6000]):
            continue
        t = re.search(r"<h2[^>]*>(.*?)</h2>", blk, re.S)
        name = htmllib.unescape(re.sub(r"<[^>]+>", "", t.group(1))).strip() if t else ""
        # preço atual: primeiro a-price que não é o riscado (a-text-price)
        price = None
        for m in re.finditer(r'<span class="a-price([^"]*)"[^>]*>\s*<span class="a-offscreen">([^<]+)<', blk):
            if "a-text-price" not in m.group(1):
                price = _brl(m.group(2))
                break
        if not name or not price:
            continue
        lp = re.search(r'a-text-price[^"]*"[^>]*>\s*<span class="a-offscreen">([^<]+)<', blk)
        img = re.search(r'class="s-image"[^>]*src="([^"]+)"', blk) or re.search(r'src="([^"]+)"[^>]*class="s-image"', blk)
        seen.add(asin[-1])
        out.append({
            "code": asin[-1],
            "name": re.sub(r"\s+", " ", name),
            "price": round(price, 2),
            "list_price": round(max(price, _brl(lp.group(1)) or 0), 2) if lp else round(price, 2),
            "seller": "Amazon.com.br",
            "img": img.group(1) if img else None,
            "url": link(asin[-1]),
            "available": True,
            "offer_ends": None,
        })
    return out


_session = None


def _get(url, **kw):
    """Uma sessão com cookies (como um navegador) e paciência: a Amazon responde 503 a quem pede rápido demais."""
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers.update(HEADERS)
        try:
            _session.get(BASE, timeout=30)  # pega os cookies da página inicial
        except requests.RequestException:
            pass
    for espera in (0, 60):
        time.sleep(espera)
        r = _session.get(url, timeout=30, **kw)
        if r.status_code != 503:
            r.raise_for_status()
            return r
    raise Blocked("HTTP 503")


def _via_proxy(url):
    """Pela rede do Cloudflare. Às vezes vem uma página curta de desafio ("triggerInterstitialChallenge") no lugar da
    busca: esperar uns segundos e pedir de novo resolve (teste de 08/12: 20 de 20 com até 2 novas tentativas)."""
    for espera in (0, 15, 30):
        time.sleep(espera)
        try:
            r = requests.get(PROXY, params={"k": CHAVE, "u": url}, timeout=60)
        except requests.RequestException:
            continue
        if r.status_code == 200 and "triggerInterstitialChallenge" not in r.text[:20000] and len(r.text) > 20000:
            return r.text
    # erro comum (não Blocked): uma busca que falhou não para a Amazon inteira; 10 erros seguidos param
    raise RuntimeError("desafio da Amazon pela rede do Cloudflare (3 tentativas)")


def catalogo(path, max_paginas=25, pausa=6.0, nome=None):
    """Catálogo de uma loja oficial que vende DENTRO da Amazon (lojas da marca e grandes varejistas, aprovadas pelo
    dono em 08/12). path = "me=<id do vendedor>" (+ "&i=computers" etc. para limitar a categoria nos varejistas).
    A página "s?me=" mostra o preço da oferta DESSE vendedor, e o link vai com smid=<id> para abrir nessa oferta."""
    vend = re.search(r"me=(\w+)", path).group(1)
    itens, pagina = {}, 1
    while pagina <= max_paginas:
        url = f"{BASE}/s?{path}&page={pagina}"
        try:
            pg = _via_proxy(url) if PROXY and CHAVE else _get(url).text
        except Exception:  # noqa: BLE001 — uma página que falhou não derruba o resto do catálogo
            if pagina == 1:
                raise
            break
        novos = 0
        for it in parse(pg):
            if it["code"] not in itens:
                it.update(seller=nome or vend, url=link(it["code"], vend))
                itens[it["code"]] = it
                novos += 1
        if not novos or f"page={pagina + 1}" not in pg:
            break
        pagina += 1
        time.sleep(pausa)
    return list(itens.values())


def search(term):
    params = {"k": term.replace("-", " "), "rh": f"p_6:{AMAZON_SELLER}"}
    if PROXY and CHAVE:
        return parse(_via_proxy(f"{BASE}/s?" + urllib.parse.urlencode(params)))
    r = _get(f"{BASE}/s", params=params)
    return parse(r.text)
