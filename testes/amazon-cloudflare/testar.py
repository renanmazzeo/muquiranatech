"""Teste 2: 20 buscas REAIS da watchlist, no ritmo da coleta do PC (pausa de 6 s), passando pelo Worker de teste e
usando o MESMO leitor da coleta (collector/amazon.parse). Quando vem a página curta de bloqueio, tenta de novo até 2x."""
import json
import os
import re
import sys
import time
import urllib.parse

import requests

sys.path.insert(0, "collector")
import amazon  # noqa: E402

URL, CHAVE = os.environ["WORKER_URL"], os.environ["CHAVE"]
w = json.load(open("collector/watchlist.json", encoding="utf-8"))
TERMOS = [b["q"].replace("-", " ") for b in w["buscas"] if not (b.get("amazon") or {}).get("skip")][:20]
ok = tentativas = 0
mostrou = False
for termo in TERMOS:
    alvo = f"{amazon.BASE}/s?" + urllib.parse.urlencode({"k": termo, "rh": f"p_6:{amazon.AMAZON_SELLER}"})
    res = "falhou"
    for t in range(3):
        tentativas += 1
        if t:
            time.sleep(15)
        r = requests.get(URL, params={"k": CHAVE, "u": alvo}, timeout=60)
        try:
            itens = amazon.parse(r.text) if r.status_code == 200 else []
        except amazon.Blocked:
            itens = []
        if itens:
            ok += 1
            res = f"{len(itens)} produtos na tentativa {t + 1} (ex.: {itens[0]['name'][:40]} = R$ {itens[0]['price']})"
            break
        if not mostrou and len(r.text) < 20000:
            mostrou = True
            tit = re.search(r"<title>(.*?)</title>", r.text, re.S)
            print(f"   [página curta: HTTP {r.status_code}, título {tit.group(1).strip()[:80] if tit else '-'!r}, "
                  f"trecho {re.sub(r'<[^>]+>|\\s+', ' ', r.text)[:160]!r}]", flush=True)
    print(f"{termo!r}: {res}", flush=True)
    time.sleep(6)
print(f"\nRESULTADO: {ok} de {len(TERMOS)} buscas com produtos ({tentativas} pedidos à Amazon no total)")
