"""Gera um Reel (vídeo vertical 1080x1920, ~18 s, sem som) "Essa promoção é fraude?" com um produto real do site.

Uso: .venv/Scripts/python marca/reels.py <pasta de saída> [fraude|firmeza] [--enviar]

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
        if a and a["tipo"] == tipo and p["id"] not in ja and p.get("img"):
            vals = [v for _, v in p["hist"]]
            # vídeo acusando "fraude" só com histórico limpo: sem saltos absurdos (erro de leitura ou outro produto)
            if max(vals) / min(vals) > 1.8 or any(max(x, y) / min(x, y) > 1.45 for x, y in zip(vals, vals[1:])):
                continue
            if len(p["hist"]) < 15:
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
            f'<text x="24" y="{Y(a["normal"]) - 16:.1f}" fill="#8b98b2" font-size="34" font-family="Segoe UI">preço normal {tg.reais(a["normal"])}</text>'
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
body{{width:1080px;height:1920px;overflow:hidden;background:#06080d;color:#e8eef9;font-family:'Segoe UI',system-ui,sans-serif;--c:{cor};
background-image:radial-gradient(900px 700px at 100% 0%,rgba(0,229,255,.18),transparent 60%),radial-gradient(900px 700px at 0% 100%,rgba(166,255,59,.10),transparent 60%)}}
.c{{position:absolute;left:80px;right:80px;opacity:0}}
.marca{{position:absolute;left:80px;top:250px;font:800 46px 'Segoe UI'}}.marca b{{color:#00e5ff}}
h1{{font:900 150px/1 'Segoe UI';letter-spacing:-4px}} h1 em{{font-style:normal;color:#ff4d6d}}
.foto{{width:920px;height:600px;background:#fff;border-radius:48px;display:grid;place-items:center;overflow:hidden}}
.foto img{{max-width:82%;max-height:86%;object-fit:contain}}
.nome{{font:700 52px/1.2 'Segoe UI';margin-top:34px}}.preco{{font:900 120px ui-monospace,Consolas,monospace;letter-spacing:-3px;margin-top:20px}}
.tag{{display:inline-block;font:900 64px 'Segoe UI';background:#ffb020;color:#1a1000;padding:10px 28px;border-radius:18px;margin-top:12px}}
.fato{{font:800 68px/1.15 'Segoe UI';color:var(--c);margin-top:40px}}
.ver{{text-align:center}}.ver .v{{font:900 210px/1 'Segoe UI';color:var(--c);letter-spacing:-6px;text-shadow:0 0 80px var(--c)}}
.ver p{{font:700 58px/1.25 'Segoe UI';margin-top:40px}}
.fim{{text-align:center}}.fim h2{{font:900 96px/1.05 'Segoe UI'}}.fim p{{font:600 52px/1.4 'Segoe UI';color:#b7c2d8;margin-top:40px}}
</style>
<div class="marca">Muquirana<b>Tech</b></div>
<div class="c" id="s1" style="top:620px"><h1>Essa promoção é <em>FRAUDE?</em> 🕵️</h1></div>
<div class="c" id="s2" style="top:420px"><div class="foto"><img src="{e(p['img'])}"></div>
  <div class="nome">{nome}</div><div class="preco">{tg.reais(p['cur'])}</div><span class="tag">{anuncio}</span></div>
<div class="c" id="s3" style="top:420px"><div style="font:800 60px 'Segoe UI'">O histórico de preço:</div>
  <div style="margin-top:40px">{grafico_svg(a)}</div><div class="fato">{e(fato)}</div></div>
<div class="c ver" id="s4" style="top:640px"><div class="v">{veredito}</div><p>{e(sub)}</p>
  <p style="color:#8b98b2;font-size:44px">{e(loja['nome'])} · {tg.reais(p['cur'])}</p></div>
<div class="c fim" id="s5" style="top:560px"><h2>Antes de gastar,<br>pergunta pro <span style="color:#00e5ff">Muquirana</span> 🏷️</h2>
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


def legenda(p, a, loja):
    if a["tipo"] == "fraude":
        txt = (f"🕵️ Essa promoção é FRAUDE?\n\n{p['n'][:90]} aparece por {tg.reais(p['cur'])} na {loja['nome']}, "
               f"mas o preço normal dele é {tg.reais(a['normal'])}. O Muquirana confere o histórico antes de você gastar.")
    else:
        txt = (f"✅ Promoção de VERDADE!\n\n{p['n'][:90]} está {round(-a['vs'] * 100)}% abaixo do preço normal na "
               f"{loja['nome']}: {tg.reais(p['cur'])}.")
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
        feitos = []
    p, a = escolher(dados, TIPO, set(feitos))
    if not p:
        print(f"nenhum produto com {TIPO} agora")
        sys.exit(1)  # o workflow tenta o outro tipo
    loja = info.get(p["st"], {"nome": p["st"]})
    quadros = SAIDA / "_quadros"
    shutil.rmtree(quadros, ignore_errors=True)
    quadros.mkdir()
    arq = SAIDA / "_reel.html"
    arq.write_text(pagina(p, a, loja), encoding="utf-8")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(arq.as_uri())
        pg.wait_for_timeout(2500)
        for i in range(int(DUR * FPS)):
            pg.evaluate(f"quadro({i / FPS})")
            pg.screenshot(path=str(quadros / f"q{i:04d}.png"))
        b.close()
    saida = SAIDA / f"reel-{TIPO}-{dt.date.today():%Y-%m-%d}.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(quadros / "q%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(saida)], check=True)
    shutil.rmtree(quadros, ignore_errors=True)
    arq.unlink()
    texto = legenda(p, a, loja)
    (SAIDA / f"{saida.stem}-legenda.txt").write_text(texto, encoding="utf-8")
    estado.parent.mkdir(exist_ok=True)
    estado.write_text(json.dumps((feitos + [p["id"]])[-200:]), encoding="utf-8")
    print(f"{saida} | {p['n'][:60]} | {a['tipo']}")
    if "--enviar" in sys.argv:
        import requests
        api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
        with open(saida, "rb") as f:
            requests.post(api + "sendVideo", data={"chat_id": os.environ["TELEGRAM_DONO"], "caption": "🎬 Reel do dia: poste como Reel e escolha uma música em alta no Instagram. A legenda vem na próxima mensagem.",
                                                   "supports_streaming": "true"}, files={"video": (saida.name, f, "video/mp4")}, timeout=180).raise_for_status()
        requests.post(api + "sendMessage", json={"chat_id": os.environ["TELEGRAM_DONO"], "text": texto}, timeout=60).raise_for_status()
        print("enviado ao dono")


if __name__ == "__main__":
    main()
