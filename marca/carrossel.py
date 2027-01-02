"""Carrossel semanal do feed do Instagram "Top 5 ofertas da semana" (7 imagens 1080x1350: capa, 5 ofertas e convite).

Uso: .venv/Scripts/python marca/carrossel.py <pasta de saída> [--enviar]
Escolhe as 5 melhores ofertas de agora pela mesma regra do canal do Telegram (sem repetir família) e, com --enviar,
o @MuquiranaTechBot manda as imagens (em ordem) e a legenda pronta ao dono. Um carrossel é UM post na grade.
"""
import datetime as dt
import html
import json
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "collector"))
import telegram_ofertas as tg  # noqa: E402
import icones  # noqa: E402  (ícones neon no lugar de emojis)

ARGS = [x for x in sys.argv[1:] if not x.startswith("--")]
SAIDA = pathlib.Path(ARGS[0])
TAG = ('<svg viewBox="-0.5 -3.5 25 25" width="64" height="64" fill="none" stroke-linecap="round" stroke-linejoin="round">'
       '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z" stroke="#00e5ff" stroke-width="2"/>'
       '<path d="M8 8C5.6 6.4 3.4 4.2 2.2 1.8 1.2-.2 2.4-2.2 4.6-2.2 6.6-2.2 8-.8 8.4 1" stroke="#a6ff3b" stroke-width="1.6"/>'
       '<circle cx="8" cy="8" r="1.7" fill="#a6ff3b"/></svg>')
CSS = """<!doctype html><meta charset="utf-8"><style>*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;overflow:hidden;position:relative;background:#06080d;color:#e8eef9;font-family:Inter,Segoe UI,system-ui,sans-serif;
background-image:radial-gradient(900px 600px at 100% 0%,rgba(0,229,255,.18),transparent 60%),radial-gradient(900px 600px at 0% 100%,rgba(166,255,59,.12),transparent 60%)}
.a{position:absolute}.marca{left:70px;top:60px;display:flex;align-items:center;gap:16px;font:800 46px Inter,Segoe UI,system-ui,sans-serif}.marca b{color:#00e5ff}
.pg{right:70px;top:76px;font:700 34px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:#8b98b2}</style>"""


def marca(i=None, total=None):
    return (f'<div class="a marca">{TAG}<span>Muquirana<b>Tech</b></span></div>'
            + (f'<div class="a pg">{i}/{total}</div>' if i else ""))


def capa(n, semana):
    return CSS + marca() + f"""<div class="a" style="left:70px;top:330px;width:940px">
<div style="font:700 42px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:#a6ff3b;letter-spacing:2px">CONFERIDAS PELO MUQUIRANA</div>
<div style="font:900 150px/1 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-5px;margin-top:28px">Top {n}<br><span style="color:#a6ff3b">ofertas</span><br>da semana</div>
<div style="font:500 50px/1.4 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:50px">Preço conferido contra o histórico. Nada de desconto maquiado. {icones.inline('etiqueta')}</div>
<div style="font:800 58px Inter,Segoe UI,system-ui,sans-serif;margin-top:70px">Arrasta para o lado ▶</div></div>"""


def oferta(i, total, p, a, loja):
    e = html.escape
    nome = e(p["n"] if len(p["n"]) <= 80 else p["n"][:78].rsplit(" ", 1)[0] + "…")
    if a.get("tipo") == "jogo":
        selo, linha = ("PROMOÇÃO DE JOGO", "#2aabee"), f"{icones.inline('queda')} {round(-a['vs'] * 100)}% abaixo do preço oficial"
    elif a.get("tipo") == "queda":
        selo, linha = ("BAIXOU DE PREÇO", "#ffb020"), f"{icones.inline('queda')} {round(-a['vs'] * 100)}% abaixo do preço dos últimos dias"
    else:
        selo = ("ATÉ O MUQUIRANA COMPRA", "#a6ff3b") if a["up"] <= 0.02 else ("MUQUIRANA APROVA", "#00e5ff")
        linha = f"{icones.inline('queda')} {round(-a['vs'] * 100)}% abaixo do preço normal"
    pix = "preço cheio · no Pix sai mais barato" if p["st"] == "shopee" else "à vista"
    return CSS + marca(i, total) + f"""
<div class="a" style="left:70px;top:180px;width:940px;height:560px;border-radius:44px;background:#fff;display:grid;place-items:center;overflow:hidden">
<img src="{e(p.get('img') or '')}" style="max-width:82%;max-height:86%;object-fit:contain"></div>
<div class="a" style="left:70px;top:790px;width:940px">
<div style="display:inline-block;font:800 32px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:{selo[1]};border:3px solid {selo[1]};border-radius:999px;padding:8px 24px">{selo[0]}</div>
<div style="font:700 46px/1.22 Inter,Segoe UI,system-ui,sans-serif;margin-top:24px">{nome}</div>
<div style="display:flex;align-items:baseline;gap:20px;margin-top:18px"><div style="font:900 100px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;letter-spacing:-3px">{tg.reais(p['cur'])}</div>
<div style="font:500 34px Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8">{pix}</div></div>
<div style="font:700 42px Inter,Segoe UI,system-ui,sans-serif;color:#a6ff3b;margin-top:14px">{linha} · {e(loja['nome'])}</div></div>
<div class="a" style="left:70px;right:70px;top:1262px;text-align:center;font:700 36px Inter,Segoe UI,system-ui,sans-serif;color:#8b98b2">Link na bio: oferta {i} {icones.inline('link')}</div>"""


def fim():
    return CSS + marca() + f"""<div class="a" style="left:70px;top:330px;width:940px;text-align:center">
<div style="font:900 110px/1.05 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-3px">Quer ofertas assim<br><span style="color:#2aabee">todo dia?</span></div>
<div style="font:500 52px/1.45 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:50px">Entra no nosso canal do Telegram<br>e veja o histórico de qualquer produto no site.</div>
<div style="font:800 60px Inter,Segoe UI,system-ui,sans-serif;margin-top:60px">Link na bio {icones.inline("link")}</div>
<div style="font:700 44px Inter,Segoe UI,system-ui,sans-serif;color:#00e5ff;margin-top:24px">muquiranatech.com.br</div></div>"""


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    dados, info = tg.carregar_dados(), tg.lojas()
    escolha = tg.escolher(dados, 5, {}, so_vitrine=True)  # curadoria do Instagram (12/12)
    hoje = dt.date.today()
    semana = f"{(hoje - dt.timedelta(days=6)):%d/%m} A {hoje:%d/%m}"
    docs = [capa(len(escolha), semana)] + [oferta(i, len(escolha), p, a, info.get(p["st"], {"nome": p["st"]}))
                                           for i, (p, a) in enumerate(escolha, 1)] + [fim()]
    imagens = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1350})
        for i, doc in enumerate(docs, 1):
            arq = SAIDA / "_tmp.html"
            arq.write_text(doc, encoding="utf-8")
            pg.goto(arq.as_uri())
            pg.wait_for_timeout(1500)
            img = SAIDA / f"carrossel-{i}.png"
            pg.screenshot(path=str(img))
            imagens.append(img)
        arq.unlink()
        b.close()
    linhas = [f"{i}. {p['n'][:70]}: {tg.reais(p['cur'])} ({info.get(p['st'], {'nome': p['st']})['nome']})"
              for i, (p, _) in enumerate(escolha, 1)]
    legenda = (f"🏷️ Top {len(escolha)} ofertas da semana, conferidas pelo Muquirana:\n\n" + "\n".join(linhas)
               + "\n\nArrasta para ver cada uma 👉\n🔗 Link de cada oferta: muquiranatech.com.br/insta (link na bio)\n🔔 Ofertas todo dia no nosso Telegram (link na bio)\n"
               "🔎 Histórico de qualquer produto: muquiranatech.com.br\n\n#promocao #tecnologia #ofertas #economia #muquiranatech")
    (SAIDA / "legenda.txt").write_text(legenda, encoding="utf-8")
    print("\n".join(linhas))
    if "--enviar" in sys.argv:
        import requests
        api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
        media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(imagens))]
        media[0]["caption"] = "🗓️ Carrossel da semana para o FEED: poste as imagens juntas, nesta ordem (1 post só). Legenda na próxima mensagem."
        arqs = {f"f{i}": (img.name, img.read_bytes(), "image/png") for i, img in enumerate(imagens)}
        auto = os.environ.get("IG_AUTO") == "1"  # domingo agendado: o robô publica sozinho (02/01/2027)
        if auto:
            media[0]["caption"] = "🗓️ Carrossel da semana: o robô está publicando no Instagram agora (aviso quando sair)."
        r = requests.post(api + "sendMediaGroup", data={"chat_id": os.environ["TELEGRAM_DONO"], "media": json.dumps(media)},
                          files=arqs, timeout=180)
        r.raise_for_status()
        requests.post(api + "sendMessage", json={"chat_id": os.environ["TELEGRAM_DONO"], "text": legenda}, timeout=60).raise_for_status()
        if auto:
            sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
            import telegram_dono
            if telegram_dono.publicar_auto("CARROSSEL", telegram_dono.file_ids_fotos(r), legenda):
                telegram_dono.guardar_links(f"Top {len(escolha)} da semana ({hoje:%d/%m})", escolha, info)
        print("enviado ao dono")


if __name__ == "__main__":
    main()
