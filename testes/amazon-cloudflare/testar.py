"""Busca 5 termos na Amazon passando pelo Worker de teste e usa o MESMO leitor da coleta (collector/amazon.parse)."""
import os
import sys
import time
import urllib.parse

import requests

sys.path.insert(0, "collector")
import amazon  # noqa: E402

URL, CHAVE = os.environ["WORKER_URL"], os.environ["CHAVE"]
TERMOS = ["ssd 1tb", "monitor 27 polegadas", "mouse gamer", "teclado mecanico", "fone bluetooth"]
ok = 0
for i, termo in enumerate(TERMOS):
    if i:
        time.sleep(20)  # devagar, como a coleta do PC
    alvo = f"{amazon.BASE}/s?" + urllib.parse.urlencode({"k": termo, "rh": f"p_6:{amazon.AMAZON_SELLER}"})
    r = requests.get(URL, params={"k": CHAVE, "u": alvo}, timeout=60)
    info = f"{termo!r}: HTTP {r.status_code}, inicial {r.headers.get('x-casa')}, {len(r.text) // 1024} KB"
    try:
        itens = amazon.parse(r.text) if r.status_code == 200 else []
        ok += bool(itens)
        info += f", {len(itens)} produtos" + (f" (ex.: {itens[0]['name'][:50]} = R$ {itens[0]['price']})" if itens else "")
    except amazon.Blocked as e:
        info += f", BLOQUEADO ({e})"
    print(info, flush=True)
print(f"\nRESULTADO: {ok} de {len(TERMOS)} buscas trouxeram produtos pela rede do Cloudflare")
