"""Diagnóstico: confere o preço de produtos de LOJAS OFICIAIS dentro da Amazon (coletados hoje) com a página do
produto aberta na oferta do vendedor (link com smid). Passa pelo robô do Cloudflare. Não salva nada.
Uso: workflow "Diagnóstico Amazon" (manual)."""
import re
import sqlite3
import sys
import time

sys.path.insert(0, "collector")
import amazon  # noqa: E402

c = sqlite3.connect("data/muquirana.db")
dia = c.execute("select max(day) from prices p join products x on x.id=p.product_id where x.store='amazon'").fetchone()[0]
amostra = c.execute("""select x.name, x.seller, x.url, p.price, x.cat from products x
    join prices p on p.product_id=x.id and p.day=? and p.source='live'
    where x.store='amazon' and x.seller not like 'Amazon%' and x.url like '%smid=%' order by random() limit 10""", (dia,)).fetchall()
print(f"dia {dia}; produtos de lojas oficiais hoje:",
      c.execute("select count(*) from products x join prices p on p.product_id=x.id and p.day=? "
                "where x.store='amazon' and x.seller not like 'Amazon%'", (dia,)).fetchone()[0])
ok = 0
for nome, vend, url, preco, cat in amostra:
    pg = amazon._via_proxy(url)
    pag = re.findall(r'(?:corePrice|apex)[^"]*"[^>]*>[\s\S]{0,300}?a-offscreen">([^<]+)<', pg)
    pv = amazon._brl(pag[0]) if pag else None
    vende = re.search(r"id='sellerProfileTriggerId'[^>]*>([^<]+)<", pg)
    igual = pv is not None and abs(pv - preco) < 0.02
    ok += igual
    print(f"{'OK ' if igual else 'DIF'} {cat:8} {vend[:20]:20} site R$ {preco:>9.2f} | página R$ {pv if pv else '?':>9} "
          f"| vendedor na página: {vende.group(1).strip()[:25] if vende else 'Amazon?'} | {nome[:45]} {url}", flush=True)
    time.sleep(8)
print(f"\nRESULTADO: {ok} de {len(amostra)} com o preço igual ao da página")
