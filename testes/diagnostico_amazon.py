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

TERMOS = ["notebook", "smartphone", "monitor", "fone de ouvido bluetooth", "mouse gamer", "ssd", "placa de video",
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
print("\nVENDEDORES (vezes que apareceram, id, nome, buscas):")
for sid, n in cont.most_common(120):
    print(f"{n:3} {sid} {nomes.get(sid, '?')[:45]:45} {', '.join(termos_de[sid][:6])}")
