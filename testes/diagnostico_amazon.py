"""Diagnóstico (08/12): o que a BUSCA e a PÁGINA do produto da Amazon mostram de preço, vendedor e Pix para alguns
ASINs. Passa pelo robô do Cloudflare (AMAZON_PROXY). Não salva nada."""
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, "collector")
import amazon  # noqa: E402

CASOS = {"B0HF7D9C2J": "galaxy book6", "B0HRJ385WC": "rtx 5060 ti", "B0FCVNLSGV": "ideapad slim 3i"}


def limpo(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


for asin, termo in CASOS.items():
    print(f"\n===== {asin} ({termo})")
    url = f"{amazon.BASE}/s?" + urllib.parse.urlencode({"k": termo, "rh": f"p_6:{amazon.AMAZON_SELLER}"})
    pg = amazon._via_proxy(url)
    i = pg.find(f'data-asin="{asin}"')
    if i < 0:
        print("  busca: ASIN não apareceu")
    else:
        blk = pg[i:i + 30000]
        blk = blk[:blk.find('data-component-type="s-search-result"', 200)] if 'data-component-type="s-search-result"' in blk[200:] else blk
        print("  busca, preços:", re.findall(r'class="a-price([^"]*)"[^>]*>\s*<span class="a-offscreen">([^<]+)<', blk)[:6])
        for chave in ("Pix", "à vista", "off", "cupom", "Economize"):
            for m in list(re.finditer(chave, blk))[:2]:
                print(f"  busca '{chave}':", limpo(blk[max(0, m.start() - 150):m.start() + 150])[:220])
    time.sleep(8)
    pg = amazon._via_proxy(f"{amazon.BASE}/dp/{asin}")
    print("  página, priceToPay:", re.findall(r'priceToPay[^>]*>\s*<span class="a-offscreen">([^<]+)<', pg)[:3])
    print("  página, apex/core:", re.findall(r'(?:corePrice|apex)[^"]*"[^>]*>[\s\S]{0,300}?a-offscreen">([^<]+)<', pg)[:4])
    for chave in ("Vendido por", "Enviado por", "merchant-info", "sellerProfileTriggerId", "Pix", "total parcelado", "Outros vendedores"):
        m = re.search(chave, pg)
        if m:
            print(f"  página '{chave}':", limpo(pg[max(0, m.start() - 100):m.start() + 250])[:260])
    time.sleep(8)
