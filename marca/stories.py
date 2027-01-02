"""Gera stories do Instagram (1080x1920) com as ofertas reais de hoje (mesma escolha do robô do Telegram).

Uso: .venv/Scripts/python marca/stories.py <pasta de saída> [quantidade de ofertas, padrão 3]

Sai: 1-capa, 2..N ofertas (uma por story) e um final "entre no canal". As partes de cima (~250 px) e de baixo
(~340 px) ficam livres: é onde o Instagram põe o nome do perfil e a caixa de resposta. Logo abaixo da frase
"Toque no link" fica o espaço para a figurinha de LINK do Instagram.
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
import icones  # noqa: E402  (ícones desenhados no lugar de emojis)

ARGS = [x for x in sys.argv[1:] if not x.startswith("--")]
SAIDA = pathlib.Path(ARGS[0])
SAIDA.mkdir(parents=True, exist_ok=True)
N = int(ARGS[1]) if len(ARGS) > 1 else 8
# tema do lote (collector/telegram_ofertas.TEMAS); "a"/"b" = rodízio pelo dia da semana (ver ROTACAO)
TEMA = next((x.split("=")[1] for x in sys.argv if x.startswith("--tema=")), "destaques")
# 12/12: sem "pechincha" (itens até R$ 50 são quase sempre genéricos); entram upgrade de PC e periféricos de marca
ROTACAO = {"a": ["upgrade", "perifericos", "historia", "descontos", "upgrade", "perifericos", "procurados"],
           "b": ["perifericos", "descontos", "upgrade", "procurados", "historia", "abaixo100", "descontos"]}
if TEMA == "a" and tg.temporada():  # em temporada (Black, Cyber, Natal...) o lote das 14h é o Top Firmeza
    TEMA = "firmeza"
if TEMA in ROTACAO:
    TEMA = ROTACAO[TEMA][(dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).weekday()]
ENVIAR = "--enviar" in sys.argv  # manda as imagens e os links ao dono pelo @MuquiranaTechBot (TELEGRAM_DONO)

TAG = ('<svg viewBox="-0.5 -3.5 25 25" fill="none" stroke-linecap="round" stroke-linejoin="round">'
       '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z" stroke="#00e5ff" stroke-width="2"/>'
       '<path d="M8 8C5.6 6.4 3.4 4.2 2.2 1.8 1.2-.2 2.4-2.2 4.6-2.2 6.6-2.2 8-.8 8.4 1" stroke="#a6ff3b" stroke-width="1.6"/>'
       '<circle cx="8" cy="8" r="1.7" fill="#a6ff3b"/></svg>')
TGI = ('<svg viewBox="0 0 24 24" fill="currentColor"><path d="M21.9 4.3 18.7 19.4c-.2 1.1-.9 1.3-1.8.8l-4.9-3.6-2.4 '
       '2.3c-.3.3-.5.5-1 .5l.3-5 9.1-8.2c.4-.4-.1-.6-.6-.2L6.2 13.1 1.4 11.6c-1-.3-1.1-1 .2-1.5L20.5 2.8c.9-.3 1.7.2 1.4 1.5z"/></svg>')
CSS = """<!doctype html><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;position:relative;background:#06080d;color:#e8eef9;font-family:Inter,Segoe UI,system-ui,sans-serif;
background-image:radial-gradient(900px 700px at 100% 0%,rgba(0,229,255,.18),transparent 60%),radial-gradient(900px 700px at 0% 100%,rgba(166,255,59,.12),transparent 60%)}
.a{position:absolute}.c{color:#00e5ff}.l{color:#a6ff3b}.r{color:#ff4d6d}
.marca{left:80px;top:270px;display:flex;align-items:center;gap:18px;font:800 52px Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-1px}
.marca svg{width:70px;height:70px}
.dica{left:0;right:0;text-align:center;font:600 40px Inter,Segoe UI,system-ui,sans-serif;color:#8b98b2}
</style>"""


def marca():
    return f'<div class="a marca">{TAG}<span>Muquirana<b class="c">Tech</b></span></div>'


def capa(n, hoje, tema="destaques"):
    if tema == "destaques":
        return CSS + marca() + f"""
<div class="a" style="left:80px;top:560px;width:920px">
  <div style="font:700 44px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:#a6ff3b;letter-spacing:2px">OFERTAS CONFERIDAS</div>
  <div style="font:900 150px/1 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-5px;margin-top:30px">{n} preços<br><span class="l">no menor</span><br>valor de verdade</div>
  <div style="font:500 52px/1.4 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:60px">Conferidos contra o histórico pelo Muquirana. Nada de Black Fraude. {icones.inline('etiqueta')}</div>
  <div style="font:800 60px Inter,Segoe UI,system-ui,sans-serif;margin-top:80px">Toca para ver ▶</div>
</div>"""
    titulo, sub = tg.TEMAS[tema]
    emoji, nome = titulo.replace("Top 10", f"Top {n}").split(" ", 1)
    # ícone neon do tema (Top Firmeza: o da temporada); nada de emoji nas imagens (pedido do dono, 08-09/12)
    figura = f'<div style="height:220px">{icones.icone_tema(tema, 220)}</div>'
    return CSS + marca() + f"""
<div class="a" style="left:80px;top:520px;width:920px">
  {figura}
  <div style="font:700 44px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:#a6ff3b;letter-spacing:2px;margin-top:30px">{n} OFERTAS</div>
  <div style="font:900 132px/1 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-5px;margin-top:24px">{html.escape(nome)}</div>
  <div style="font:500 52px/1.4 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:50px">{html.escape(sub)}. Conferido no histórico. {icones.inline('etiqueta')}</div>
  <div style="font:800 60px Inter,Segoe UI,system-ui,sans-serif;margin-top:70px">Toca para ver ▶</div>
</div>"""


def oferta(i, total, p, a, loja, tema="destaques", auto=False):
    e = html.escape
    faixa = ""
    if tema == "pechincha":  # selo grande "ATÉ R$ 20" sobre a foto
        teto = next(t for t in tg.FAIXAS_PECHINCHA if p["cur"] <= t)
        faixa = (f'<div class="a" style="left:110px;top:430px;z-index:2;font:900 64px Inter,Segoe UI,system-ui,sans-serif;background:#a6ff3b;color:#06280a;'
                 f'padding:10px 30px;border-radius:22px;transform:rotate(-4deg)">ATÉ R$ {teto}</div>')
    nome = e(p["n"] if len(p["n"]) <= 70 else p["n"][:68].rsplit(" ", 1)[0] + "…")
    if a.get("tipo") == "jogo":
        selo = ("Promoção de jogo", "#2aabee")
    elif a.get("tipo") == "queda":
        selo = ("Baixou de preço", "#ffb020")
    else:
        selo = ("Até o Muquirana compra", "#a6ff3b") if a["up"] <= 0.02 else ("Muquirana aprova", "#00e5ff")
    parc = ""
    if p.get("parc"):
        c = p["parc"]
        parc = f"ou {c['n']}x de {tg.reais(c['v'])} {'com' if c.get('juros') else 'sem'} juros"
    meses = max(1, round(a["dias"] / 30))
    if a.get("tipo") == "jogo":  # promoção oficial da loja de jogos
        recorde = f"{icones.inline('gamer')} Promoção oficial da loja"
        abaixo = f"{icones.inline('queda')} {round(-a['vs'] * 100)}% abaixo do preço oficial"
    elif a.get("tipo") == "queda":  # histórico ainda curto: só "desde quando acompanhamos"
        desde = dt.date.fromisoformat(a["desde"]).strftime("%d/%m")
        recorde = f"{icones.inline('trofeu')} Menor preço desde {desde}"
        abaixo = f"{icones.inline('queda')} {round(-a['vs'] * 100)}% abaixo do preço desde {desde}"
    else:
        recorde = (f"{icones.inline('trofeu')} Menor preço dos últimos {meses} meses" if meses > 1 else f"{icones.inline('trofeu')} Menor preço do último mês") \
            if p["cur"] <= a["menor"] + 0.005 else f"{icones.inline('trofeu')} Só {max(1, round(a['up'] * 100))}% acima do menor preço já visto"
        abaixo = f"{icones.inline('queda')} {round(-a['vs'] * 100)}% abaixo do preço normal"
    return CSS + marca() + f"""
<div class="a" style="right:80px;top:285px;font:700 38px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:#8b98b2">{i}/{total}</div>{faixa}
<div class="a" style="left:80px;top:400px;width:920px;height:520px;border-radius:48px;background:#fff;display:grid;place-items:center;overflow:hidden">
  <img src="{e(p.get('img') or '')}" style="max-width:82%;max-height:86%;object-fit:contain"></div>
<div class="a" style="left:80px;top:960px;width:920px">
  <div style="display:inline-block;font:800 34px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:{selo[1]};border:3px solid {selo[1]};border-radius:999px;padding:10px 26px">{selo[0].upper()}</div>
  <div style="font:700 48px/1.25 Inter,Segoe UI,system-ui,sans-serif;margin-top:30px">{nome}</div>
  <div style="font:900 110px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;margin-top:24px;letter-spacing:-3px">{tg.reais(p['cur'])}</div>
  <div style="font:500 38px Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8">{'preço cheio · no Pix sai mais barato' if p['st'] == 'shopee' else 'à vista'} {('· ' + parc) if parc else ''}</div>
  <div style="font:700 44px Inter,Segoe UI,system-ui,sans-serif;margin-top:26px" class="l">{abaixo}</div>
  <div style="font:600 40px Inter,Segoe UI,system-ui,sans-serif;margin-top:12px;color:#e8eef9">{recorde} · {e(loja['nome'])}</div>
</div>
<div class="a dica" style="top:1600px">{f"Link na bio: oferta {i} {icones.inline('link')}" if auto else f"Toque no link para ver o histórico {icones.inline('baixo')}"}</div>"""


def final(auto=False):
    return CSS + marca() + f"""
<div class="a" style="left:80px;top:560px;width:920px;text-align:center">
  <div style="width:260px;height:260px;margin:0 auto;border-radius:50%;background:linear-gradient(135deg,#2aabee,#1e88d0);display:grid;place-items:center;
  box-shadow:0 0 120px rgba(42,171,238,.6);color:#fff"><div style="width:140px;height:140px">{TGI}</div></div>
  <div style="font:900 104px/1.05 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-3px;margin-top:70px">Ofertas assim<br><span style="color:#2aabee">todo dia</span></div>
  <div style="font:500 52px/1.4 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:40px">No nosso canal do Telegram, com o histórico de preço de cada uma.</div>
  <div style="font:800 64px Inter,Segoe UI,system-ui,sans-serif;margin-top:50px">t.me/muquiranatech</div>
</div>
<div class="a dica" style="top:1500px">{f"Link na bio {icones.inline('link')}" if auto else f"Toque no link para entrar {icones.inline('baixo')}"}</div>"""


def enviar(imagens, escolha, tema="destaques"):
    """Manda os stories do dia para o dono no Telegram: as imagens em ordem e, depois, os links de cada uma."""
    import json
    import os

    import requests
    token, dono = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_DONO"]
    api = f"https://api.telegram.org/bot{token}/"
    media = [{"type": "photo", "media": f"attach://f{i}"} for i in range(len(imagens))]
    media[0]["caption"] = (f"📲 Stories ({tg.TEMAS[tema][0]}), na ordem. Salve as imagens e poste; "
                           "os links vêm na próxima mensagem.")
    arqs = {f"f{i}": (img.name, img.read_bytes(), "image/png") for i, img in enumerate(imagens)}
    auto = os.environ.get("IG_AUTO") == "1"  # 11h e 17h: o robô publica estes stories sozinho (02/01/2027)
    if auto:
        media[0]["caption"] = (f"📲 Stories ({tg.TEMAS[tema][0]}): o robô está publicando no Instagram agora. "
                               "Se quiser pôr a figurinha de link, os links vêm na próxima mensagem.")
    r = requests.post(api + "sendMediaGroup", data={"chat_id": dono, "media": json.dumps(media)}, files=arqs, timeout=120)
    r.raise_for_status()
    if auto:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import telegram_dono
        if telegram_dono.publicar_auto("STORIES", telegram_dono.file_ids_fotos(r)):
            agora = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)
            telegram_dono.guardar_links(f"Stories das {agora:%H}h ({agora:%d/%m})", escolha, tg.lojas())
    linhas = ["🔗 <b>Links para a figurinha de LINK</b> (toque para copiar):", "", "1 · capa: <code>https://muquiranatech.com.br</code>"]
    for i, (p, _) in enumerate(escolha, 2):
        linhas.append(f"{i} · {html.escape(p['n'][:45])}…\n<code>{tg.SITE}?o=instagram&p={p['id']}</code>")
    linhas.append(f"{len(escolha) + 2} · Telegram: <code>https://t.me/muquiranatech</code>")
    requests.post(api + "sendMessage", json={"chat_id": dono, "text": "\n".join(linhas), "parse_mode": "HTML",
                                              "link_preview_options": {"is_disabled": True}}, timeout=60).raise_for_status()
    print(f"enviado ao dono: {len(imagens)} imagens + links")


def main():
    dados, info = tg.carregar_dados(), tg.lojas()
    # memória do que já foi para os stories (cache do GitHub): mesmas regras do canal (3 dias por produto/nome,
    # família 1 vez por dia), então o 2º lote e os dias seguintes trazem ofertas novas
    estado = RAIZ / ".stories" / "postados.json"
    try:
        postados = json.loads(estado.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        postados = {}
    # curadoria do Instagram (12/12): só produtos que passam em tg.vitrine()
    escolha = (tg.escolher(dados, N, postados, TEMA, so_vitrine=True)
               or tg.escolher(dados, N, postados, so_vitrine=True))  # sem Firmeza nova: destaques
    tema = escolha[0][1].get("tema", "destaques") if escolha else "destaques"
    print(f"tema: {tema}")
    hoje_iso = dt.date.today().isoformat()
    for p, _ in escolha:
        postados[p["id"]] = postados[tg.nome_chave(p)] = postados[tg.familia(p)] = hoje_iso
    estado.parent.mkdir(exist_ok=True)
    estado.write_text(json.dumps(postados), encoding="utf-8")
    hoje = ""  # sem data na capa: o dono às vezes posta no dia seguinte (13/12)
    auto = ENVIAR and os.environ.get("IG_AUTO") == "1"  # publicado sozinho: sem figurinha de link, vai "link na bio"
    docs = [("1-capa", capa(len(escolha), hoje, tema))]
    for i, (p, a) in enumerate(escolha, 1):
        docs.append((f"{i + 1}-oferta", oferta(i, len(escolha), p, a, info.get(p["st"], {"nome": p["st"]}), tema, auto)))
    docs.append((f"{len(escolha) + 2}-telegram", final(auto)))
    links = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        for nome, doc in docs:
            arq = SAIDA / "_tmp.html"
            arq.write_text(doc, encoding="utf-8")
            pg.goto(arq.as_uri())
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(SAIDA / f"story-{nome}.png"))
        arq.unlink()
        b.close()
    for i, (p, a) in enumerate(escolha, 1):
        links.append(f"story-{i + 1}-oferta: {p['n'][:70]}\n   link: {tg.SITE}?o=instagram&p={p['id']}")
    links.append(f"story-{len(escolha) + 2}-telegram: link https://t.me/muquiranatech")
    if ENVIAR:
        enviar([SAIDA / f"story-{nome}.png" for nome, _ in docs], escolha, tema)
    (SAIDA / "LINKS-DOS-STORIES.txt").write_text(
        "Na figurinha de LINK de cada story, cole:\n\n" + "\n".join(links) + "\n\nCapa: sem link (ou o site: https://muquiranatech.com.br)\n",
        encoding="utf-8")
    print("\n".join(links))


if __name__ == "__main__":
    main()
