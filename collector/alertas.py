"""Confere os alertas "Me avise quando baixar" (banco D1 do Cloudflare) contra os preços do data.js e manda o aviso
"Baixou!" pelo @MuquiranaTechBot. Roda no fim de cada coleta do GitHub (job "salvar" do coletar.yml).

Avisa só quando o preço caiu de verdade: pelo menos 3% E pelo menos R$ 5 abaixo do preço do alerta. Depois do aviso,
o preço do alerta passa a ser o novo preço (o próximo aviso só sai se baixar de novo).
Precisa de: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID e TELEGRAM_BOT_TOKEN. Sem eles, não faz nada.
Uso: python collector/alertas.py [--previa]
"""
import datetime as dt
import html
import os
import sys
import time
import urllib.parse

import requests

import telegram_ofertas as tg

BANCO = "muquirana-alertas"
CAIU_PCT, CAIU_RS = 0.03, 5.0


class D1:
    def __init__(self, conta, token):
        self.base = f"https://api.cloudflare.com/client/v4/accounts/{conta}/d1/database"
        self.h = {"Authorization": f"Bearer {token}"}
        r = requests.get(self.base, headers=self.h, params={"name": BANCO}, timeout=30).json()
        bancos = [b for b in r.get("result") or [] if b.get("name") == BANCO]
        if not bancos:
            raise RuntimeError("banco D1 dos alertas não existe (rode o workflow 'Robô de alertas')")
        self.id = bancos[0]["uuid"]

    def sql(self, sql, params=()):
        r = requests.post(f"{self.base}/{self.id}/query", headers=self.h, json={"sql": sql, "params": list(params)}, timeout=60)
        j = r.json()
        if not j.get("success"):
            raise RuntimeError(f"D1: {j.get('errors')}")
        return j["result"][0].get("results") or []


def mensagem(p, antes, loja):
    e = html.escape
    queda = 1 - p["cur"] / antes
    return (f"🔔 <b>Baixou!</b>\n\n<b>{e(p['n'])}</b>\n\n"
            f"De {tg.reais(antes)} por <b>{tg.reais(p['cur'])}</b> à vista (−{round(queda * 100)}%)\n"
            f"🏪 {e(loja['nome'])}\n\n<i>Preço conferido pelo Muquirana; pode mudar a qualquer momento.</i>")


def botoes(p, loja):
    return {"inline_keyboard": [
        [{"text": f"🛒 Ver na {loja['nome']}", "url": tg.via_contador(tg.link_loja(p, loja).replace("mdasc=telegram", "mdasc=alerta").replace("clickref=telegram", "clickref=alerta"), p, "alerta")}],
        [{"text": "📊 Ver o histórico de preço", "url": tg.SITE + "?o=alerta&p=" + urllib.parse.quote(p["id"], safe=":")}],
        [{"text": "❌ Parar de avisar deste produto", "callback_data": ("del:" + p["id"])[:64]}]]}


def main():
    previa = "--previa" in sys.argv
    conta, token = os.environ.get("CLOUDFLARE_ACCOUNT_ID"), os.environ.get("CLOUDFLARE_API_TOKEN")
    if not (conta and token and (previa or os.environ.get("TELEGRAM_BOT_TOKEN"))):
        print("alertas: sem as chaves do Cloudflare/Telegram, nada a fazer")
        return
    db = D1(conta, token)
    dados, info = tg.carregar_dados(), tg.lojas()
    agora = time.time()
    prods = {p["id"]: p for p in dados["produtos"] if not (p.get("ends") and p["ends"] <= agora)}
    alertas = db.sql("select chat_id, produto, nome, preco from alertas")
    avisos = 0
    for a in alertas:
        p = prods.get(a["produto"])
        if not p:
            continue  # sem preço conferido agora (esgotado ou fora do site): espera a próxima coleta
        if not a.get("nome"):
            db.sql("update alertas set nome = ? where produto = ? and nome is null", (p["n"][:200], p["id"]))
        if not (p["cur"] <= a["preco"] * (1 - CAIU_PCT) and a["preco"] - p["cur"] >= CAIU_RS):
            continue
        loja = info.get(p["st"], {"nome": p["st"], "afil": False})
        if previa:
            print(f"avisaria {a['chat_id']}: {p['n'][:60]} {a['preco']} -> {p['cur']}")
            continue
        try:
            tg._api("sendMessage", chat_id=a["chat_id"], text=mensagem(p, a["preco"], loja), parse_mode="HTML",
                    reply_markup=botoes(p, loja), link_preview_options={"is_disabled": True})
        except RuntimeError as e:
            if "blocked" in str(e) or "not found" in str(e):  # a pessoa bloqueou o robô: apaga os alertas dela
                db.sql("delete from alertas where chat_id = ?", (a["chat_id"],))
            print(f"  ! aviso não enviado: {e}")
            continue
        db.sql("update alertas set preco = ?, avisado = ? where chat_id = ? and produto = ?",
               (p["cur"], dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"), a["chat_id"], a["produto"]))
        avisos += 1
        time.sleep(0.05)
    print(f"alertas: {len(alertas)} vigiados, {avisos} avisos enviados")


if __name__ == "__main__":
    main()
