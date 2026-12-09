"""Diagnóstico: mostra o texto do CARTÃO de um produto na vitrine de um vendedor (s?me=) e o preço da página com smid.
Uso: CARTAO="<asin> <vendedor> <i>" (ex.: "B0HJBBZX16 AYL0JDS9UIFWO electronics")."""
import os
import re
import sys

sys.path.insert(0, "collector")
import amazon  # noqa: E402

asin, vend, cat = os.environ["CARTAO"].split()
for pagina in range(1, 13):
    pg = amazon._via_proxy(f"{amazon.BASE}/s?me={vend}&i={cat}&page={pagina}")
    i = pg.find(f'data-asin="{asin}"')
    if i >= 0:
        blk = pg[i:i + 25000]
        fim = blk.find('data-component-type="s-search-result"', 300)
        blk = blk[:fim] if fim > 0 else blk
        print(f"página {pagina} da vitrine. Texto do cartão:")
        print(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", blk)).replace("| |", "|")[:3000])
        print("\npreços no cartão:", re.findall(r'class="a-price([^"]*)"[^>]*>\s*<span class="a-offscreen">([^<]+)<', blk))
        print("item lido pela coleta:", [x for x in amazon.parse(pg) if x["code"] == asin])
        break
else:
    print("não achei o produto na vitrine")
pg = amazon._via_proxy(amazon.link(asin, vend))
print("página com smid:", re.findall(r'(?:corePrice|apex)[^"]*"[^>]*>[\s\S]{0,300}?a-offscreen">([^<]+)<', pg)[:3],
      re.findall(r"(Prime|exclusiv[oa] (?:para membros )?Prime|Oferta Relâmpago)", pg)[:5])
