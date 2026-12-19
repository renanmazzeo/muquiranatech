"""Loja oficial da Dell (www.dell.com/pt-br), pelas páginas públicas de categoria e de produto (HTML do servidor).

`catalogo(path)` lê uma lista de categoria (ex.: "notebooks/scr/laptop", "pc-accessories/ar/computer-monitors"),
12 por página (`?page=N`). Dois tipos de cartão:
- produto simples (monitores): nome, preço Dell e link vêm no próprio cartão;
- família configurável (notebooks e desktops, "variant-stack"): abre a página do modelo (/spd/), que lista TODAS as
  configurações à venda, cada uma com código, especificações e "R$ X à vista no PIX". Cada configuração vira um
  produto, com link direto para ela (/spd/<modelo>/<código>, que abre já com a configuração e o preço certos).
Preço = "à vista no PIX" (igual ao "Preço da Dell" nos testes de 19/12/2026); "de" = preço riscado, quando existe.
robots.txt: /search e /pdr/ proibidos, e filtros com vírgula em /ar/; as listas e as páginas /spd/ e /apd/ são
permitidas. A Dell usa a Akamai: em nov/2026 o GitHub recebeu "Access Denied"; em 19/12/2026 passou (128 produtos).
Página bloqueada = `Blocked`: a loja para por ali e nunca tentamos contornar. Navegador automático leva 403: só requests.
"""
import html
import re
import time

import requests

BASE = "https://www.dell.com/pt-br/shop/"
HEADERS = {"User-Agent": "MuquiranaTech/1.0 (+https://muquiranatech.com.br)", "Accept-Language": "pt-BR,pt;q=0.9"}
MAX_PAGINAS = 6


class Blocked(Exception):
    pass


def _get(url):
    r = requests.get(url, headers=HEADERS, timeout=40)
    if r.status_code in (403, 429) or "Access Denied" in r.text[:3000]:
        raise Blocked(f"HTTP {r.status_code}")
    r.raise_for_status()
    return r.text


def _reais(s):
    """'R$ 5.698,66' -> 5698.66"""
    m = re.search(r"R\$\s?([\d.]+,\d\d)", s or "")
    return round(float(m.group(1).replace(".", "").replace(",", ".")), 2) if m else 0.0


def _texto(h):
    h = re.sub(r"<(script|style)\b.*?</\1>", " ", h, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def _limpa(s):
    s = re.sub(r"[®™©\u00ad]|\((?:R|TM)\)", "", s or "")  # \u00ad = hífen invisível
    s = re.sub(r"^\s*Novo\s+", "", s)
    return re.sub(r"\s+", " ", s).strip(" ,")


def _parcelas(trecho, preco):
    m = re.search(r"em (\d+)x s/ juros de (R\$\s?[\d.]+,\d\d)", trecho)
    if not m:
        return None
    n, v = int(m.group(1)), _reais(m.group(2))
    return {"n": n, "v": v, "total": round(n * v, 2), "juros": False} if n > 1 and v > 0 else None


def _cartoes(pagina):
    return re.split(r"<article ", pagina)[1:]


def _simples(c):
    """Cartão de produto simples (ex.: monitor)."""
    code = re.search(r'data-product-id="([^"]+)"', c)
    titulo = re.search(r"<h3[^>]*>\s*<a href=\"([^\"]+)\"[^>]*>([^<]+)</a>", c)
    preco = re.search(r'ps-dell-price-amount">\s*(R\$\s?[\d.]+,\d\d)', c)
    if not (code and titulo and preco):
        return None
    img = re.search(r'<img[^>]+(?:data-src|src)="(https://i\.dell\.com/[^"]+)"', c)
    de = re.search(r'ps-(?:orig|market|list)[a-z-]*price[^"]*"[^>]*>\s*(?:<[^>]+>\s*)*(R\$\s?[\d.]+,\d\d)', c)
    p = _reais(preco.group(1))
    esgotado = re.search(r"esgotado|indispon[ií]vel", _texto(c), re.I)
    return {"code": code.group(1), "name": _limpa(html.unescape(titulo.group(2))), "price": p,
            "list_price": max(_reais(de.group(1)) if de else 0.0, p), "seller": "Dell",
            "img": html.unescape(img.group(1)) if img else None, "url": html.unescape(titulo.group(1)),
            "available": not esgotado, "offer_ends": None}


SPEC = re.compile(r"(Processador|Sistema operacional|Placa gr[aá]fica|Mem[oó]ria|Armazenamento|Telas?)\s+(.*?)"
                  r"(?=\s(?:Processador|Sistema operacional|Placa gr[aá]fica|Mem[oó]ria|Armazenamento|Telas?|"
                  r"Especifica[cç][oõ]es Completas|Compre j[aá])\b|$)")


def _nome_config(familia, modelo, specs):
    cpu = re.match(r"[^,]*(?:,\s*(?=\d{4,5}[A-Z]*\b)[^,]*)?", specs.get("Processador", "")).group(0)  # "Core i7, 14700" também
    mem = specs.get("Memória") or specs.get("Memoria") or ""
    mem = re.sub(r"(\d+)\s*GB,?\s*", r"\1 GB ", mem).strip()
    arm = specs.get("Armazenamento", "")
    m = re.match(r"([\d.]+\s*[GT]B),?\s*(.*)", arm)
    arm = f"{m.group(2) or 'SSD'} {m.group(1)}".strip() if m else arm.replace("SSD de ", "SSD ")
    gpu = re.search(r"(?:RTX|GTX|Radeon RX)\s?(?:PRO\s)?\w+(?:\sTi)?", _limpa(specs.get("Placa grafica", "")))  # só placa dedicada
    tela = re.search(r'(\d+(?:,\d+)?)"', specs.get("Tela", ""))
    so = specs.get("Sistema operacional", "")
    so = "Linux" if "Linux" in so else so
    partes = [p for p in (cpu, gpu.group(0) if gpu else "", mem, arm, f'Tela {tela.group(1)}"' if tela else "", so) if p]
    return _limpa(f"{familia} {modelo} - " + ", ".join(partes))


def _familia(url, familia, img):
    """Todas as configurações à venda de um modelo configurável (página /spd/)."""
    pagina = _get(url)
    t = _texto(pagina)
    modelo = re.search(r"Modelo:\s*([A-Za-z0-9]{4,})", t)
    modelo = re.sub(r"2in1$", "", modelo.group(1)) if modelo else ""
    base = url.split("?")[0].rstrip("/")
    out = {}
    for bloco in re.split(r'class="card-deck-item ', pagina)[1:]:
        code = re.search(r"data-product-id=\"?([a-z0-9_]+)", bloco)
        if not code or code.group(1) in out:
            continue
        code = code.group(1)
        txt = _texto(bloco[:20000])
        venda = re.search(r"sale-price[^>]*>\s*(R\$\s?[\d.]+,\d\d)", bloco)
        pix = re.search(r"(R\$\s?[\d.]+,\d\d) à vista no PIX", txt)
        if not (venda or pix):
            continue
        preco = _reais((pix or venda).group(1))
        de = re.search(r"marketPrice-" + re.escape(code) + r"\"[^>]*>(.*?)</div>", bloco, re.S)
        lista = _reais(de.group(1)) if de else 0.0
        specs = {"Tela" if k == "Telas" else k.replace("á", "a") if k.startswith("Placa") else k: v.strip()
                 for k, v in SPEC.findall(txt.split("Especificações Completas")[0])}
        if not specs.get("Processador"):
            continue
        esgotado = re.search(r"esgotado|indispon[ií]vel", txt, re.I)
        out[code] = {"code": code, "name": _nome_config(familia, modelo, specs), "price": preco,
                     "list_price": max(lista, preco), "seller": "Dell", "img": img, "url": f"{base}/{code}",
                     "available": not esgotado, "offer_ends": None, "parc": _parcelas(txt, preco)}
    unicos = {}  # a Dell repete a mesma configuração com outro código ("..._promo"): fica a mais barata
    for it in out.values():
        if it["name"] not in unicos or it["price"] < unicos[it["name"]]["price"]:
            unicos[it["name"]] = it
    return list(unicos.values())


def catalogo(path, pausa=3.0, max_paginas=MAX_PAGINAS):
    """Todos os produtos de uma lista de categoria da Dell (path relativo a /pt-br/shop/)."""
    out, vistos = {}, set()
    for pagina in range(1, max_paginas + 1):
        url = BASE + path + (f"?page={pagina}" if pagina > 1 else "")
        try:
            cartoes = _cartoes(_get(url))
        except requests.RequestException as e:
            if not out:
                raise
            print(f"  ! Dell {path} página {pagina}: {e}")  # fica com o que já leu (a página 2 dos desktops deu erro 500)
            break
        novos = 0
        for c in cartoes:
            ident = re.search(r'id="([^"]+)"', c)
            ident = ident.group(1) if ident else c[:80]
            if ident in vistos:
                continue
            vistos.add(ident)
            novos += 1
            det = re.search(r"data-product-detail='([^']+)'", c)
            if 'data-stack-type="variant-stack"' in c and det:  # família configurável: lê a página do modelo
                info = html.unescape(det.group(1))
                pd = re.search(r'"pdUrl":"([^"]+)"', info)
                tit = re.search(r'"title":"([^"]+)"', info)
                img = re.search(r'"image":"([^"]+)"', info)
                if not pd:
                    continue
                time.sleep(pausa)
                try:
                    for it in _familia(pd.group(1), _limpa(tit.group(1) if tit else ""), img.group(1) if img else None):
                        out.setdefault(it["code"], it)
                except Blocked:
                    raise
                except Exception as e:  # noqa: BLE001 — um modelo com erro não derruba a lista
                    print(f"  ! Dell {pd.group(1)}: {e}")
            else:
                it = _simples(c)
                if it:
                    out.setdefault(it["code"], it)
        if novos == 0 or len(cartoes) < 12:
            break
        time.sleep(pausa)
    return list(out.values())
