"""Vendas pelos nossos links de afiliado: busca os pedidos nas APIs (AliExpress, Shopee e Awin/KaBuM!), guarda no
banco D1 (tabela `vendas`, sem nenhum dado do comprador) e avisa o dono no Telegram quando aparece venda nova.
O relatório fica no robô (`/cliques`). Amazon e Lomadee não entram (sem API de pedidos): ver no painel de cada um.

Uso: python collector/vendas.py   (precisa das chaves de cada programa; o que faltar é só pulado)
"""
import datetime as dt
import hashlib
import hmac
import json
import os
import sys
import time

import requests

sys.path.insert(0, os.path.dirname(__file__))
from alertas import D1  # noqa: E402

DIAS = 30
STATUS = {"pending": "pendente", "approved": "confirmada", "declined": "cancelada", "deleted": "cancelada",
          "Payment Completed": "pendente", "Buyer Confirmed Receipt": "confirmada", "Invalid": "cancelada",
          "COMPLETED": "confirmada", "PENDING": "pendente", "CANCELLED": "cancelada", "UNPAID": "pendente"}


def env(k):
    return (os.environ.get(k) or "").strip()


def aliexpress():
    ak, sec = env("ALIEXPRESS_APP_KEY"), env("ALIEXPRESS_APP_SECRET")
    if not (ak and sec):
        return []
    fim = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=8)  # a API usa o horário da China
    ini = fim - dt.timedelta(days=DIAS)
    out = []
    for status in ("Payment Completed", "Buyer Confirmed Receipt", "Invalid"):
        p = {"method": "aliexpress.affiliate.order.list", "app_key": ak, "sign_method": "sha256",
             "timestamp": str(int(time.time() * 1000)), "status": status, "page_size": "50", "page_no": "1",
             "start_time": ini.strftime("%Y-%m-%d %H:%M:%S"), "end_time": fim.strftime("%Y-%m-%d %H:%M:%S"),
             "fields": "order_id,sub_order_id,order_status,paid_amount,estimated_paid_commission,product_title,paid_time,settled_currency"}
        p["sign"] = hmac.new(sec.encode(), "".join(k + p[k] for k in sorted(p)).encode(), hashlib.sha256).hexdigest().upper()
        j = requests.post("https://api-sg.aliexpress.com/sync", data=p, timeout=60).json()
        res = ((next((v for k, v in j.items() if k.endswith("_response")), {}) or {}).get("resp_result") or {}).get("result") or {}
        for o in ((res.get("orders") or {}).get("order")) or []:
            out.append({"id": f"aliexpress:{o.get('order_id')}:{o.get('sub_order_id')}", "loja": "aliexpress",
                        "dia": str(o.get("paid_time") or o.get("created_time") or "")[:10], "produto": str(o.get("product_title") or "")[:120],
                        "valor": (o.get("paid_amount") or 0) / 100, "comissao": (o.get("estimated_paid_commission") or 0) / 100,
                        "moeda": o.get("settled_currency") or "USD", "status": STATUS.get(o.get("order_status"), str(o.get("order_status")))})
        time.sleep(1.5)
    return out


def shopee():
    app, sec = env("SHOPEE_APP_ID"), env("SHOPEE_SECRET")
    if not (app and sec):
        return []
    fim = int(time.time())
    q = ('{conversionReport(purchaseTimeStart: %d, purchaseTimeEnd: %d, limit: 500) {nodes {purchaseTime totalCommission '
         'conversionStatus orders {orderId orderStatus items {itemId itemName itemPrice qty itemTotalCommission}}}}}'
         % (fim - DIAS * 86400, fim))
    corpo = json.dumps({"query": q}, separators=(",", ":"))
    ts = str(int(time.time()))
    sig = hashlib.sha256((app + ts + corpo + sec).encode()).hexdigest()
    j = requests.post("https://open-api.affiliate.shopee.com.br/graphql", data=corpo, timeout=60, headers={
        "Content-Type": "application/json", "Authorization": f"SHA256 Credential={app}, Timestamp={ts}, Signature={sig}"}).json()
    if j.get("errors"):
        print("  ! Shopee:", json.dumps(j["errors"])[:200])
        return []
    out = []
    for n in (((j.get("data") or {}).get("conversionReport") or {}).get("nodes")) or []:
        dia = dt.datetime.fromtimestamp(int(n.get("purchaseTime") or 0), dt.timezone(dt.timedelta(hours=-3))).date().isoformat()
        for o in n.get("orders") or []:
            for it in o.get("items") or []:
                out.append({"id": f"shopee:{o.get('orderId')}:{it.get('itemId')}", "loja": "shopee", "dia": dia,
                            "produto": str(it.get("itemName") or "")[:120],
                            "valor": float(it.get("itemPrice") or 0) * int(it.get("qty") or 1),
                            "comissao": float(it.get("itemTotalCommission") or 0), "moeda": "BRL",
                            "status": STATUS.get(o.get("orderStatus"), str(o.get("orderStatus") or n.get("conversionStatus")))})
    return out


def awin():
    tok = env("AWIN_API_TOKEN")
    if not tok:
        return []
    fim = dt.datetime.now(dt.timezone.utc)
    ini = fim - dt.timedelta(days=DIAS)
    r = requests.get("https://api.awin.com/publishers/3168752/transactions/", timeout=60,
                     headers={"Authorization": f"Bearer {tok}"},
                     params={"startDate": ini.strftime("%Y-%m-%dT00:00:00"), "endDate": fim.strftime("%Y-%m-%dT%H:%M:%S"),
                             "timezone": "UTC"})
    if r.status_code != 200:
        print(f"  ! Awin: HTTP {r.status_code} {r.text[:150]}")
        return []
    nomes = {17729: "kabum"}
    out = []
    for t in r.json() or []:
        out.append({"id": f"awin:{t.get('id')}", "loja": nomes.get(t.get("advertiserId"), f"awin{t.get('advertiserId')}"),
                    "dia": str(t.get("transactionDate") or "")[:10], "produto": "",
                    "valor": float((t.get("saleAmount") or {}).get("amount") or 0),
                    "comissao": float((t.get("commissionAmount") or {}).get("amount") or 0),
                    "moeda": (t.get("commissionAmount") or {}).get("currency") or "BRL",
                    "status": STATUS.get(t.get("commissionStatus"), str(t.get("commissionStatus")))})
    return out


def avisar(texto):
    tok, dono = env("TELEGRAM_BOT_TOKEN"), env("TELEGRAM_DONO")
    if tok and dono:
        requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", json={"chat_id": dono, "text": texto,
                                                                             "parse_mode": "HTML"}, timeout=30)


def main():
    db = D1(env("CLOUDFLARE_ACCOUNT_ID"), env("CLOUDFLARE_API_TOKEN"))
    vistos = {r["id"]: r["status"] for r in db.sql("select id, status from vendas")}
    agora = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    vendas = []
    for nome, f in (("AliExpress", aliexpress), ("Shopee", shopee), ("Awin", awin)):
        try:
            v = f()
            print(f"  {nome}: {len(v)} pedido(s) nos últimos {DIAS} dias")
            vendas += v
        except Exception as e:  # noqa: BLE001 — um programa com erro não derruba os outros
            print(f"  ! {nome}: {e}")
    novas = []
    for v in vendas:
        if v["id"] not in vistos:
            novas.append(v)
        elif vistos[v["id"]] == v["status"]:
            continue
        db.sql("insert into vendas (id, loja, dia, produto, valor, comissao, moeda, status, visto) values (?,?,?,?,?,?,?,?,?) "
               "on conflict (id) do update set status = excluded.status, comissao = excluded.comissao, valor = excluded.valor",
               (v["id"], v["loja"], v["dia"], v["produto"], v["valor"], v["comissao"], v["moeda"], v["status"], agora))
    for v in novas:
        sim = "US$ " if v["moeda"] == "USD" else "R$ "
        avisar(f"💰 <b>Nova venda pelo seu link!</b>\n\n🏪 {v['loja'].capitalize()}\n🛒 {v['produto'] or '(produto não informado)'}\n"
               f"💵 Compra: {sim}{v['valor']:.2f} · comissão: <b>{sim}{v['comissao']:.2f}</b> ({v['status']})\n\n/cliques mostra o resumo")
    print(f"vendas: {len(vendas)} no período, {len(novas)} nova(s)")


if __name__ == "__main__":
    main()
