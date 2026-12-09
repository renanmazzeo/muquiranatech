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
    for sufixo in ("", "?smid=" + amazon.AMAZON_SELLER):
        pg = amazon._via_proxy(f"{amazon.BASE}/dp/{asin}{sufixo}")
        vend = re.search(r"id='sellerProfileTriggerId'[^>]*>([^<]+)<", pg)
        vend2 = re.search(r'offer-display-feature-name="desktop-merchant-info"[\s\S]{0,1500}?<span[^>]*>\s*([^<]{3,60}?)\s*</span>', pg)
        apex = re.findall(r'(?:corePrice|apex)[^"]*"[^>]*>[\s\S]{0,300}?a-offscreen">([^<]+)<', pg)[:2]
        avista = re.search(r"([0-9]+% off à vista)", pg)
        parc = re.search(r"total parcelado R\$ ?([\d.,]+)", pg)
        print(f"{asin} {termo:16} {sufixo or '(sem smid)':26} vendedor={(vend or vend2).group(1).strip() if (vend or vend2) else '?'} | preço={apex} | {avista.group(1) if avista else 'sem desconto à vista'} | parcelado={parc.group(1) if parc else '-'}", flush=True)
        time.sleep(8)
