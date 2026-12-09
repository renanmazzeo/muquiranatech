"""Diagnóstico (08/12): quais VENDEDORES aparecem no filtro "Vendedor" das buscas da Amazon (id p_6 + nome), para
escolher as lojas oficiais das marcas. Passa pelo robô do Cloudflare (AMAZON_PROXY). Não salva nada."""
import collections
import html
import re
import sys
import time
import urllib.parse

sys.path.insert(0, "collector")
import amazon  # noqa: E402

TERMOS = ["xiaomi", "motorola", "jbl", "logitech", "dell notebook", "acer notebook", "apple", "multilaser", "intelbras",
          "philips", "sony", "hp", "positivo", "redragon", "hyperx", "kingston", "pcyes", "tcl", "lg", "edifier", "baseus",
          "anker", "asus", "lenovo", "samsung", "huawei", "realme", "elgin", "epson", "canon", "corsair", "razer", "gigabyte",
          "msi", "western digital", "seagate", "sandisk", "aoc", "philco", "britania", "mondial", "c3tech", "tp-link",
          "mercusys", "xbox", "playstation", "nintendo"]
_ANTIGOS = ["notebook", "smartphone", "monitor", "fone de ouvido bluetooth", "mouse gamer", "ssd", "placa de video",
          "smartwatch", "tablet", "teclado mecanico", "headset gamer", "roteador wifi", "smart tv", "caixa de som bluetooth",
          "memoria ram", "impressora", "webcam", "controle", "carregador", "processador"]
cont, nomes, termos_de = collections.Counter(), {}, collections.defaultdict(list)
for t in TERMOS:
    try:
        pg = amazon._via_proxy(f"{amazon.BASE}/s?" + urllib.parse.urlencode({"k": t}))
    except Exception as e:  # noqa: BLE001
        print(f"{t}: falhou ({e})", flush=True)
        continue
    achados = 0
    for m in re.finditer(r'p_6(?:%3A|:)([A-Z0-9]{10,16})[^"]*"[\s\S]{0,600}?<span class="a-size-base a-color-base"[^>]*>([^<]{2,80})</span>', pg):
        sid, nome = m.group(1), html.unescape(m.group(2)).strip()
        if sid not in nomes or len(nome) > 2:
            nomes[sid] = nome
        cont[sid] += 1
        termos_de[sid].append(t)
        achados += 1
    print(f"{t}: {achados} vendedores no filtro", flush=True)
    time.sleep(7)
# catálogo de uma loja (s?me=): quantos produtos e se o preço vem da oferta dela
for sid in ("AYL0JDS9UIFWO", "A1AW10I9BFRUK8"):
    pg = amazon._via_proxy(f"{amazon.BASE}/s?me={sid}")
    tot = re.search(r"(\d[\d.]*) resultados|de mais de ([\d.]+)|de ([\d.]+) resultados", pg)
    itens = amazon.parse(pg)
    print(f"catálogo {sid}: {len(itens)} na 1ª página, total: {tot.group(0) if tot else '?'}; ex.: {[(i['code'], i['price']) for i in itens[:3]]}", flush=True)
    time.sleep(7)
print("\nVENDEDORES (vezes que apareceram, id, nome, buscas):")
for sid, n in cont.most_common(300):
    print(f"{n:3} {sid} {nomes.get(sid, '?')[:45]:45} {', '.join(termos_de[sid][:6])}")
