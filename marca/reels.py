"""Gera um Reel (vídeo vertical 1080x1920, ~18 s, sem som) com produtos reais do site.

Uso: .venv/Scripts/python marca/reels.py <pasta de saída> [tipo] [--enviar]
Tipos: fraude, firmeza ("Essa promoção é fraude?", 1 produto com o gráfico) e as LISTAS dos temas do canal
(collector/telegram_ofertas.TEMAS): pechincha (até R$ 10/20/30/40/50), abaixo100, historia, descontos, jogos,
procurados. Lista = capa (3 s) + 5 ofertas (4,5 s cada) + final (3 s), ~28 s.

Escolhe o produto pelas mesmas contas do site (Black Fraude × Black Firmeza: preço normal = mediana de 31 a 90 dias
atrás), monta as cenas em HTML, tira um quadro por vez (24 por segundo) com o navegador e junta com o ffmpeg.
A música o dono escolhe no próprio Instagram (biblioteca liberada). --enviar manda vídeo + legenda ao dono no Telegram.
"""
import datetime as dt
import html
import json
import os
import pathlib
import shutil
import statistics
import subprocess
import sys

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "collector"))
import telegram_ofertas as tg  # noqa: E402
import icones  # noqa: E402  (ícones neon no lugar de emojis)

ARGS = [x for x in sys.argv[1:] if not x.startswith("--")]
SAIDA = pathlib.Path(ARGS[0])
TIPO = ARGS[1] if len(ARGS) > 1 else "fraude"
FPS, DUR = 24, 18.0


def _d(d):
    return dt.date.fromisoformat(d).toordinal()


def analisar(p):
    """Mesmas contas do blackCheck() do site. Devolve None se não há histórico suficiente."""
    h = p.get("hist") or []
    if len(h) < 5:
        return None
    t = _d(h[-1][0])
    base = [v for d, v in h if 31 <= t - _d(d) <= 90]
    if len(base) < 2:
        return None
    normal = statistics.median(base)
    cur = p["cur"]
    menor = min(v for _, v in h)
    recentes = [(d, v) for d, v in h if 0 < t - _d(d) <= 30]
    pico = max(recentes, key=lambda x: x[1]) if recentes else None
    vs, up = cur / normal - 1, cur / menor - 1
    subida = (pico[1] / normal - 1) if pico and pico[1] > normal else 0
    claim = 1 - cur / p["full"] if p.get("full") and p["full"] > cur else 0
    tipo = None
    if vs <= -0.08 and up <= 0.10:
        tipo = "firmeza"
    elif vs > -0.03 and (subida >= 0.08 or claim >= 0.25) and up > 0.10:
        tipo = "fraude"
    return {"tipo": tipo, "normal": normal, "vs": vs, "up": up, "menor": menor, "subida": subida, "claim": claim,
            "pico": pico, "hist": [(d, v) for d, v in h if t - _d(d) <= 120]}


def escolher(dados, tipo, ja=()):
    cands = []
    for p in dados["produtos"]:
        a = analisar(p)
        # curadoria do Instagram (12/12): produto que interessa (marca, categoria, preço); na fraude o desconto é falso
        if (a and a["tipo"] == tipo and p["id"] not in ja and p.get("img")
                and tg.vitrine(p, None if tipo == "fraude" else {"vs": a["vs"], "menor": a["menor"], "dias": 30})):
            vals = [v for _, v in p["hist"]]
            # vídeo acusando "fraude" só com histórico limpo: sem saltos absurdos (erro de leitura ou outro produto)
            if max(vals) / min(vals) > 1.8 or any(max(x, y) / min(x, y) > 1.45 for x, y in zip(vals, vals[1:])):
                continue
            if len(p["hist"]) < 15:
                continue
            if not 80 <= p["cur"] <= 5000:  # 15/12: um iPhone de R$ 11 mil não faz sentido no Reel
                continue
            nota = (a["claim"] + a["subida"]) if tipo == "fraude" else -a["vs"]
            cands.append((nota, p, a))
    cands.sort(key=lambda x: -x[0])
    return cands[0][1:] if cands else (None, None)


def grafico_svg(a, w=920, h=560):
    pts = [(_d(d), v) for d, v in a["hist"]]
    x0, x1 = pts[0][0], pts[-1][0]
    vals = [v for _, v in pts] + [a["normal"]]
    lo, hi = min(vals) * 0.95, max(vals) * 1.05
    X = lambda x: 20 + (x - x0) / max(1, x1 - x0) * (w - 40)  # noqa: E731
    Y = lambda v: h - 20 - (v - lo) / (hi - lo) * (h - 40)  # noqa: E731
    d = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f} {Y(v):.1f}" for i, (x, v) in enumerate(pts))
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
            f'<line x1="0" x2="{w}" y1="{Y(a["normal"]):.1f}" y2="{Y(a["normal"]):.1f}" stroke="#8b98b2" stroke-width="4" stroke-dasharray="14 12"/>'
            f'<text x="24" y="{Y(a["normal"]) - 16:.1f}" fill="#8b98b2" font-size="34" font-family="Inter,Inter,Segoe UI,system-ui,sans-serif">preço normal {tg.reais(a["normal"])}</text>'
            f'<path id="linha" d="{d}" fill="none" stroke="var(--c)" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<circle id="ponto" cx="{X(pts[-1][0]):.1f}" cy="{Y(pts[-1][1]):.1f}" r="18" fill="var(--c)"/></svg>')


def pagina(p, a, loja):
    e = html.escape
    fraude = a["tipo"] == "fraude"
    cor = "#ff4d6d" if fraude else "#a6ff3b"
    nome = e(p["n"] if len(p["n"]) <= 64 else p["n"][:62].rsplit(" ", 1)[0] + "…")
    anuncio = (f"−{round(a['claim'] * 100)}% OFF!" if a["claim"] >= 0.05 else "Em promoção!")
    if fraude:
        fato = (f"Subiu {round(a['subida'] * 100)}% nas semanas antes…" if a["subida"] >= 0.08
                else f"O “de” é inflado: o preço normal é {tg.reais(a['normal'])}")
        veredito, sub = "FRAUDE", f"Hoje está {round(a['up'] * 100)}% acima do menor preço já visto"
    else:
        fato = f"{round(-a['vs'] * 100)}% abaixo do preço normal"
        veredito, sub = "FIRMEZA", "Desconto de verdade: pode comprar!"
    return f"""<!doctype html><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;overflow:hidden;background:#06080d;color:#e8eef9;font-family:Inter,Segoe UI,system-ui,sans-serif;--c:{cor};
background-image:radial-gradient(900px 700px at 100% 0%,rgba(0,229,255,.18),transparent 60%),radial-gradient(900px 700px at 0% 100%,rgba(166,255,59,.10),transparent 60%)}}
.c{{position:absolute;left:80px;right:80px;opacity:0}}
.marca{{position:absolute;left:80px;top:250px;font:800 46px Inter,Segoe UI,system-ui,sans-serif}}.marca b{{color:#00e5ff}}
h1{{font:900 150px/1 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-4px}} h1 em{{font-style:normal;color:#ff4d6d}}
.foto{{width:920px;height:600px;background:#fff;border-radius:48px;display:grid;place-items:center;overflow:hidden}}
.foto img{{max-width:82%;max-height:86%;object-fit:contain}}
.nome{{font:700 52px/1.2 Inter,Segoe UI,system-ui,sans-serif;margin-top:34px}}.preco{{font:900 120px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;letter-spacing:-3px;margin-top:20px}}
.tag{{display:inline-block;font:900 64px Inter,Segoe UI,system-ui,sans-serif;background:#ffb020;color:#1a1000;padding:10px 28px;border-radius:18px;margin-top:12px}}
.fato{{font:800 68px/1.15 Inter,Segoe UI,system-ui,sans-serif;color:var(--c);margin-top:40px}}
.ver{{text-align:center}}.ver .v{{font:900 210px/1 Inter,Segoe UI,system-ui,sans-serif;color:var(--c);letter-spacing:-6px;text-shadow:0 0 80px var(--c)}}
.ver p{{font:700 58px/1.25 Inter,Segoe UI,system-ui,sans-serif;margin-top:40px}}
.fim{{text-align:center}}.fim h2{{font:900 96px/1.05 Inter,Segoe UI,system-ui,sans-serif}}.fim p{{font:600 52px/1.4 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:40px}}
</style>
<div class="marca">Muquirana<b>Tech</b></div>
<div class="c" id="s1" style="top:620px"><h1>Essa promoção é <em>FRAUDE?</em> {icones.inline('fraude')}</h1></div>
<div class="c" id="s2" style="top:420px"><div class="foto"><img src="{e(p['img'])}"></div>
  <div class="nome">{nome}</div><div class="preco">{tg.reais(p['cur'])}</div><span class="tag">{anuncio}</span></div>
<div class="c" id="s3" style="top:420px"><div style="font:800 60px Inter,Segoe UI,system-ui,sans-serif">O histórico de preço:</div>
  <div style="margin-top:40px">{grafico_svg(a)}</div><div class="fato">{e(fato)}</div></div>
<div class="c ver" id="s4" style="top:640px"><div class="v">{veredito}</div><p>{e(sub)}</p>
  <p style="color:#8b98b2;font-size:44px">{e(loja['nome'])} · {tg.reais(p['cur'])}</p></div>
<div class="c fim" id="s5" style="top:560px"><h2>Antes de gastar,<br>pergunta pro <span style="color:#00e5ff">Muquirana</span> {icones.inline('etiqueta')}</h2>
  <p>Siga <b>@muquiranatech</b><br>Ofertas de verdade todo dia no Telegram<br>(link na bio)</p></div>
<script>
const L=document.getElementById('linha'),T=L.getTotalLength();L.style.strokeDasharray=T;
const cenas=[['s1',0,3],['s2',3,7.5],['s3',7.5,13],['s4',13,16],['s5',16,18]];
window.quadro=t=>{{
  for(const[id,a,b] of cenas){{const el=document.getElementById(id);const k=Math.min(1,(t-a)/.35,(b-t)/.35);
    el.style.opacity=Math.max(0,k);el.style.transform=`translateY(${{(1-Math.max(0,Math.min(1,(t-a)/.35)))*40}}px) scale(${{id==='s4'?1+Math.max(0,.15-(t-a)*.3):1}})`}}
  const f=Math.max(0,Math.min(1,(t-8)/3.5));L.style.strokeDashoffset=T*(1-f);
  document.getElementById('ponto').style.opacity=f>=1?1:0;
}};
</script>"""


LISTAS = {"pechincha", "abaixo100", "historia", "descontos", "jogos", "procurados", "upgrade", "perifericos", "topfirmeza"}
TEMA_TG = {"topfirmeza": "firmeza"}  # "topfirmeza" = Top 5 da temporada (Natal Firmeza...), tema "firmeza" do canal
CAPA = {  # (linha de cima, título grande, frase)
    "pechincha": ("ACHADOS ATÉ R$ 50", "Pechincha do<br><em>Muquirana</em> " + icones.inline("pechincha"), "Preço conferido no histórico. Nada de desconto maquiado."),
    "abaixo100": ("TOP 5", "Abaixo de<br><em>R$ 100</em> " + icones.inline("abaixo100"), "As melhores ofertas de verdade de hoje."),
    "historia": ("HOJE", "Menor preço<br>da <em>história</em> " + icones.inline("historia"), "O menor preço que o Muquirana já viu."),
    "descontos": ("SEM MAQUIAGEM", "Descontos<br><em>de verdade</em> " + icones.inline("descontos"), "Contra o preço normal dos últimos meses."),
    "jogos": ("PROMOÇÃO OFICIAL", "Jogos com<br><em>50% OFF</em> ou mais " + icones.inline("jogos"), "Steam, GOG, Nintendo e Xbox."),
    "upgrade": ("TOP 5", "Upgrade<br>no <em>PC</em> " + icones.inline("upgrade"), "Peças de PC com desconto de verdade."),
    "perifericos": ("TOP 5", "Setup<br><em>gamer</em> " + icones.inline("perifericos"), "Teclado, mouse e headset com preço bom de verdade."),
    "topfirmeza": ("TOP 5", (tg.nome_firmeza().rsplit(" ", 1)[0] + "<br>" if " " in tg.nome_firmeza() else "") + "<em>Firmeza</em> "
                   + icones.inline("firmeza"), "Desconto de verdade: 8% ou mais abaixo do preço normal."),
    "procurados": ("NA SEMANA", "Os mais<br><em>procurados</em> " + icones.inline("procurados"), "Os mais clicados no MuquiranaTech, com preço bom."),
}


def linha_lista(p, a, tema):
    if a.get("tipo") == "jogo":
        return f"{round(-a['vs'] * 100)}% OFF no preço oficial"
    if tema == "historia" or p["cur"] <= a["menor"] + 0.005:
        return f"Menor preço já visto · {round(-a['vs'] * 100)}% abaixo do normal"
    return f"{round(-a['vs'] * 100)}% abaixo do preço normal"


def pagina_lista(itens, tema, info):
    e = html.escape
    cima, titulo, frase = CAPA[tema]
    n = len(itens)
    cards = []
    for i, (p, a) in enumerate(itens):
        loja = info.get(p["st"], {"nome": p["st"]})["nome"]
        nome = e(p["n"] if len(p["n"]) <= 60 else p["n"][:58].rsplit(" ", 1)[0] + "…")
        if tema == "pechincha":
            selo = f"ATÉ R$ {next(t for t in tg.FAIXAS_PECHINCHA if p['cur'] <= t)}"
        else:
            selo = f"#{n - i}"
        cards.append(f"""<div class="c it" id="i{i}" style="top:400px"><div class="foto"><img src="{e(p['img'])}"><span class="selo">{selo}</span></div>
  <div class="nome">{nome}</div><div class="preco">{tg.reais(p['cur'])}</div>
  <div class="lin">{e(linha_lista(p, a, tema))}</div><div class="loja">{e(loja)}</div></div>""")
    T0, PASSO, FIM = 3.0, 4.5, 3.0  # o dono pediu mais tempo em cada produto (07/12)
    fim = T0 + n * PASSO
    cenas = [["s1", 0, T0]] + [[f"i{i}", T0 + i * PASSO, T0 + (i + 1) * PASSO] for i in range(n)] + [["s5", fim, fim + FIM]]
    return f"""<!doctype html><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;overflow:hidden;background:#06080d;color:#e8eef9;font-family:Inter,Segoe UI,system-ui,sans-serif;
background-image:radial-gradient(900px 700px at 100% 0%,rgba(0,229,255,.18),transparent 60%),radial-gradient(900px 700px at 0% 100%,rgba(166,255,59,.12),transparent 60%)}}
.c{{position:absolute;left:80px;right:80px;opacity:0}}
.marca{{position:absolute;left:80px;top:250px;font:800 46px Inter,Segoe UI,system-ui,sans-serif}}.marca b{{color:#00e5ff}}
.cima{{font:700 50px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:#a6ff3b;letter-spacing:3px}}
h1{{font:900 150px/1.02 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-5px;margin-top:30px}} h1 em{{font-style:normal;color:#a6ff3b}}
.frase{{font:600 54px/1.35 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:50px}}
.foto{{position:relative;width:920px;height:640px;background:#fff;border-radius:48px;display:grid;place-items:center}}
.foto img{{max-width:80%;max-height:84%;object-fit:contain}}
.selo{{position:absolute;left:-14px;top:-30px;font:900 76px Inter,Segoe UI,system-ui,sans-serif;background:#a6ff3b;color:#06280a;padding:8px 32px;border-radius:24px;transform:rotate(-5deg)}}
.nome{{font:700 50px/1.2 Inter,Segoe UI,system-ui,sans-serif;margin-top:40px}}
.preco{{font:900 140px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;letter-spacing:-4px;margin-top:16px;color:#fff}}
.lin{{font:800 54px/1.2 Inter,Segoe UI,system-ui,sans-serif;color:#a6ff3b;margin-top:10px}}.loja{{font:600 46px Inter,Segoe UI,system-ui,sans-serif;color:#8b98b2;margin-top:14px}}
.fim{{text-align:center}}.fim h2{{font:900 96px/1.05 Inter,Segoe UI,system-ui,sans-serif}}.fim p{{font:600 52px/1.4 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8;margin-top:40px}}
</style>
<div class="marca">Muquirana<b>Tech</b></div>
<div class="c" id="s1" style="top:560px"><div class="cima">{cima}</div><h1>{titulo}</h1><div class="frase">{frase}</div></div>
{"".join(cards)}
<div class="c fim" id="s5" style="top:560px"><h2>Quer mais<br>achados assim? {icones.inline('etiqueta')}</h2>
  <p>Siga <b>@muquiranatech</b><br>Ofertas conferidas todo dia<br>no Telegram (link na bio)</p></div>
<script>
const cenas={json.dumps(cenas)};
window.quadro=t=>{{
  for(const[id,a,b] of cenas){{const el=document.getElementById(id);const k=Math.min(1,(t-a)/.3,(b-t)/.3);
    el.style.opacity=Math.max(0,k);const x=Math.max(0,Math.min(1,(t-a)/.3));
    el.style.transform=`translateX(${{(1-x)*80}}px)`;
    const pr=el.querySelector('.preco');if(pr){{const z=Math.max(0,Math.min(1,(t-a-.35)/.25));pr.style.transform=`scale(${{1+.25*(1-z)}})`;pr.style.transformOrigin='left';pr.style.opacity=z}}}}
}};
window.DUR={fim + FIM};
</script>"""


def legenda_tiktok(txt):
    """No TikTok o link da legenda não é clicável: tira as linhas com link e manda para a bio."""
    linhas = [x for x in txt.split("\n") if "http" not in x]
    txt = "\n".join(linhas).replace("Histórico de qualquer produto: muquiranatech.com.br", "Histórico de qualquer produto: link na bio")
    txt = txt.replace("no nosso Telegram (link na bio)", "no nosso Telegram").replace("#muquiranatech", "#muquiranatech #fyp")
    while "\n\n\n" in txt:
        txt = txt.replace("\n\n\n", "\n\n")
    return txt


def legenda_lista(itens, tema, info):
    titulo, sub = tg.TEMAS[TEMA_TG.get(tema, tema)]
    titulo = titulo.replace("Top 10", f"Top {len(itens)}")
    linhas = [f"{i}. {p['n'][:60]}: {tg.reais(p['cur'])} ({info.get(p['st'], {'nome': p['st']})['nome']})\n"
              f"🔗 {tg.SITE}?o=instagram&p={p['id']}" for i, (p, _) in enumerate(itens, 1)]
    return (f"{titulo}\n{sub}.\n\n" + "\n".join(linhas) + "\n\nPreços conferidos pelo Muquirana no histórico; podem mudar "
            "a qualquer momento.\n🔔 Ofertas todo dia no nosso Telegram (link na bio)\n🔎 Histórico de qualquer produto: "
            "muquiranatech.com.br\n\n#promocao #ofertas #achados #tecnologia #muquiranatech")


def legenda(p, a, loja):
    if a["tipo"] == "fraude":
        txt = (f"🕵️ Essa promoção é FRAUDE?\n\n{p['n'][:90]} aparece por {tg.reais(p['cur'])} na {loja['nome']}, "
               f"mas o preço normal dele é {tg.reais(a['normal'])}. O Muquirana confere o histórico antes de você gastar.")
    else:
        txt = (f"✅ Promoção de VERDADE!\n\n{p['n'][:90]} está {round(-a['vs'] * 100)}% abaixo do preço normal na "
               f"{loja['nome']}: {tg.reais(p['cur'])}.")
    txt += f"\n\nVeja o histórico de preço: {tg.SITE}?o=instagram&p={p['id']}"
    return (txt + "\n\n🔔 Ofertas conferidas todo dia no nosso Telegram (link na bio)\n🔎 Histórico de qualquer produto: "
            "muquiranatech.com.br\n\n#promocao #tecnologia #blackfriday #ofertas #muquiranatech")


def ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    dados, info = tg.carregar_dados(), tg.lojas()
    estado = RAIZ / ".reels" / "feitos.json"  # produtos que já viraram Reel (cache do GitHub): não repete
    try:
        feitos = json.loads(estado.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        feitos = {}
    hoje = dt.date.today()
    if isinstance(feitos, list):  # formato antigo (lista sem data, bloqueava 500 produtos para sempre)
        feitos = {k: (hoje - dt.timedelta(days=2)).isoformat() for k in feitos[-150:]}
    # 15/12: não repete o mesmo produto por 3 dias (o Top da temporada só no mesmo dia)
    dias = 1 if TIPO == "topfirmeza" else 3
    recentes = {k for k, d in feitos.items() if (hoje - dt.date.fromisoformat(d)).days < dias}
    if TIPO in LISTAS:
        ja = {k: hoje.isoformat() for k in recentes}
        tema_tg = TEMA_TG.get(TIPO, TIPO)
        itens = [x for x in tg.escolher(dados, 5, ja, tema_tg, so_vitrine=True) if x[0].get("img")]
        if len(itens) < 3 or itens[0][1].get("tema") != tema_tg:
            print(f"poucas ofertas para {TIPO} agora")
            sys.exit(1)  # o workflow tenta outro tipo
        if TIPO == "pechincha":
            itens.sort(key=lambda x: x[0]["cur"])
        else:
            itens.reverse()  # contagem regressiva: a melhor fica por último (#1)
        doc, dur, texto = pagina_lista(itens, TIPO, info), None, legenda_lista(itens, TIPO, info)
        usados = [p["id"] for p, _ in itens]
        nome_tipo = TIPO
    else:
        p, a = escolher(dados, TIPO, recentes)
        if not p:
            print(f"nenhum produto com {TIPO} agora")
            sys.exit(1)  # o workflow tenta o outro tipo
        loja = info.get(p["st"], {"nome": p["st"]})
        doc, dur, texto = pagina(p, a, loja), DUR, legenda(p, a, loja)
        usados, nome_tipo = [p["id"]], a["tipo"]
    quadros = SAIDA / "_quadros"
    shutil.rmtree(quadros, ignore_errors=True)
    quadros.mkdir()
    arq = SAIDA / "_reel.html"
    arq.write_text(doc, encoding="utf-8")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(arq.as_uri())
        pg.wait_for_timeout(3500)
        dur = dur or pg.evaluate("DUR")
        for i in range(int(dur * FPS)):
            pg.evaluate(f"quadro({i / FPS})")
            pg.screenshot(path=str(quadros / f"q{i:04d}.png"))
        b.close()
    saida = SAIDA / f"reel-{TIPO}-{dt.date.today():%Y-%m-%d}.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(quadros / "q%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(saida)], check=True)
    shutil.rmtree(quadros, ignore_errors=True)
    arq.unlink()
    (SAIDA / f"{saida.stem}-legenda.txt").write_text(texto, encoding="utf-8")
    estado.parent.mkdir(exist_ok=True)
    feitos.update({k: hoje.isoformat() for k in usados})
    feitos = {k: d for k, d in feitos.items() if (hoje - dt.date.fromisoformat(d)).days < 30}
    estado.write_text(json.dumps(feitos), encoding="utf-8")
    print(f"{saida} | {nome_tipo} | {len(usados)} produto(s)")
    if "--enviar" in sys.argv:
        import requests
        api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
        with open(saida, "rb") as f:
            rotulo = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--rotulo=")), f"Reel ({nome_tipo})")
            requests.post(api + "sendVideo", data={"chat_id": os.environ["TELEGRAM_DONO"], "caption": f"🎬 {rotulo}\nInstagram e TikTok: escolha uma música em alta no app. As legendas vêm a seguir.",
                                                   "supports_streaming": "true", "width": 1080, "height": 1920}, files={"video": (saida.name, f, "video/mp4")}, timeout=180).raise_for_status()
        for t in ("📸 INSTAGRAM\n\n" + texto, "🎵 TIKTOK\n\n" + legenda_tiktok(texto)):
            requests.post(api + "sendMessage", json={"chat_id": os.environ["TELEGRAM_DONO"], "text": t,
                          "link_preview_options": {"is_disabled": True}}, timeout=60).raise_for_status()
        print("enviado ao dono")


if __name__ == "__main__":
    main()
