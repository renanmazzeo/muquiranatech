"""Gera dois mosaicos de 6 posts (3 colunas x 2 linhas) para o perfil do Instagram.

Uso: .venv/Scripts/python marca/mosaico.py <pasta de saída>

O post do Instagram tem 1080x1350 (4:5), mas a grade do perfil mostra só o meio dele em 3:4 (cerca de 1012x1350,
cortando 34 px de cada lado). Por isso o desenho é feito numa tela de 3x1012 + 2x34 por 2x1350, e cada post é um
recorte de 1080 de largura centrado no seu pedaço: no perfil os pedaços se encaixam sem emenda.
Mosaico 1: o site aberto (PC + celular). Mosaico 2: logo + como o site funciona.
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import icones  # noqa: E402  (ícones neon no lugar de emojis)

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SAIDA = pathlib.Path(sys.argv[1])
SAIDA.mkdir(parents=True, exist_ok=True)
VIS, BORDA, ALT = 1012, 34, 1350          # pedaço visível na grade, sobra de cada lado, altura do post
W, H = 3 * VIS + 2 * BORDA, 2 * ALT       # 3104 x 2700

TAG = ('<svg viewBox="-0.5 -3.5 25 25" fill="none" stroke-linecap="round" stroke-linejoin="round">'
       '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8z" stroke="#00e5ff" stroke-width="2"/>'
       '<path d="M8 8C5.6 6.4 3.4 4.2 2.2 1.8 1.2-.2 2.4-2.2 4.6-2.2 6.6-2.2 8-.8 8.4 1" stroke="#a6ff3b" stroke-width="1.6"/>'
       '<circle cx="8" cy="8" r="1.7" fill="#a6ff3b"/></svg>')
LINHAS = ("<svg class='bg' viewBox='0 0 3104 2700' preserveAspectRatio='none'><g fill='none' stroke-width='4' stroke-linejoin='round'>"
          "<polyline stroke='#00e5ff' stroke-opacity='.10' points='0,2100 300,2000 600,2060 900,1700 1200,1820 1500,1500 1800,1640 2100,1200 2400,1380 2700,1260 3104,1500'/>"
          "<polyline stroke='#a6ff3b' stroke-opacity='.08' points='0,2500 350,2400 700,2470 1050,2150 1400,2280 1750,2000 2100,2160 2450,1850 2800,2020 3104,1900'/>"
          "<polyline stroke='#00e5ff' stroke-opacity='.06' points='0,700 400,620 800,680 1200,420 1600,520 2000,300 2400,420 2800,260 3104,380'/></g></svg>")
BASE = f"""<!doctype html><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;position:relative;overflow:hidden;background:#06080d;color:#e8eef9;font-family:Inter,Segoe UI,system-ui,sans-serif;
background-image:radial-gradient(1600px 900px at 85% 0%,rgba(0,229,255,.16),transparent 60%),radial-gradient(1400px 900px at 0% 100%,rgba(166,255,59,.10),transparent 60%)}}
.bg{{position:absolute;inset:0;width:100%;height:100%}}
.a{{position:absolute}}
b.c{{color:#00e5ff}}b.l{{color:#a6ff3b}}
</style>{LINHAS}"""


def x(col):  # começo do pedaço visível da coluna (0, 1, 2)
    return BORDA + col * VIS


def mosaico_site(shot_pc, shot_cel):
    return BASE + f"""<style>
.win{{left:150px;top:330px;width:2330px;border-radius:34px;overflow:hidden;border:3px solid #26314a;background:#0b1019;
box-shadow:0 60px 160px -30px rgba(0,229,255,.45)}}
.bar{{height:92px;display:flex;align-items:center;gap:20px;padding:0 34px;background:#0d1320;border-bottom:3px solid #1c2538}}
.bar i{{width:26px;height:26px;border-radius:50%;display:block}}
.url{{margin-left:30px;flex:1;height:56px;border-radius:28px;background:#06080d;color:#8b98b2;font:500 30px Inter,Segoe UI,system-ui,sans-serif;display:flex;align-items:center;padding:0 30px;gap:14px}}
.win img{{display:block;width:100%}}
.cel{{left:2330px;top:760px;width:660px;border-radius:84px;padding:22px;background:#111a2b;border:4px solid #38466a;
box-shadow:0 60px 140px -20px rgba(166,255,59,.35)}}
.cel img{{display:block;width:100%;border-radius:62px}}
.t{{left:{x(0) + 120}px;top:110px;font:800 92px Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-2px}}
.s{{left:{x(2) + 60}px;top:2420px;font:600 54px Inter,Segoe UI,system-ui,sans-serif;color:#8b98b2}}
</style>
<div class="a t">Muquirana<b class="c">Tech</b></div>
<div class="a win"><div class="bar"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i>
<div class="url">🔒 muquiranatech.com.br</div></div><img src="{shot_pc}"></div>
<div class="a cel"><img src="{shot_cel}"></div>
<div class="a s">muquiranatech.com.br</div>"""


def mosaico_logo():
    def card(col, num, titulo, texto, cor):
        return (f'<div class="a card" style="left:{x(col) + 70}px;--c:{cor}"><div class="n">{num}</div>'
                f'<h3>{titulo}</h3><p>{texto}</p></div>')
    return BASE + f"""<style>
.tag{{left:{x(0) + 170}px;top:200px;width:760px;height:760px;transform:rotate(-12deg);filter:drop-shadow(0 0 60px rgba(0,229,255,.45))}}
.tag svg{{width:100%;height:100%}}
.nome{{left:{x(1) + 40}px;top:330px;font:900 250px Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-8px;line-height:1}}
.lema{{left:{x(1) + 50}px;top:700px;font:600 74px Inter,Segoe UI,system-ui,sans-serif;color:#8b98b2}}
.lema b{{color:#e8eef9}}
.selo{{left:{x(1) + 50}px;top:960px;font:600 46px Inter,Segoe UI,system-ui,sans-serif;color:#a6ff3b;border:3px solid rgba(166,255,59,.35);background:rgba(166,255,59,.07);
padding:18px 34px;border-radius:999px}}
.card{{top:{ALT + 120}px;width:872px;height:1100px;border-radius:48px;padding:80px 70px;background:rgba(13,19,32,.92);border:3px solid #26314a;
box-shadow:inset 0 10px 0 var(--c)}}
.card .n{{font:800 120px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:var(--c);opacity:.9}}
.card h3{{font:800 86px Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-1.5px;margin:30px 0 40px;line-height:1.05}}
.card p{{font:500 52px/1.4 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8}}
.card p b{{color:#e8eef9}}
</style>
<div class="a tag">{TAG}</div>
<div class="a nome">Muquirana<b class="c">Tech</b></div>
<div class="a lema">Antes de gastar, <b>pergunta pro Muquirana.</b></div>
<div class="a selo">{icones.inline("selo")} Só lojas e vendedores verificados</div>
{card(0, "01", "Histórico de preço", "Comparamos o preço de hoje com <b>tudo o que o produto já custou</b>. Se já esteve mais barato, o Muquirana avisa.", "#00e5ff")}
{card(1, "02", "Muquirômetro", "Diz na hora se vale: <b style='color:#a6ff3b'>Até o Muquirana compra</b>, <b style='color:#00e5ff'>Muquirana aprova</b>, <b style='color:#ffb020'>Segura a carteira</b> ou <b style='color:#ff4d6d'>Cilada!</b>", "#a6ff3b")}
{card(2, "03", "Fraude × Firmeza", "Desmascara desconto maquiado nas datas de promoção. E <b>ofertas de verdade todo dia</b> no nosso Telegram.", "#ff4d6d")}
"""


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        site = (RAIZ / "index.html").as_uri()
        pg = b.new_page(viewport={"width": 1440, "height": 1240}, device_scale_factor=2)
        pg.goto(site)
        pg.wait_for_timeout(2500)
        pg.screenshot(path=str(SAIDA / "_site-pc.png"))
        pg = b.new_page(viewport={"width": 390, "height": 800}, device_scale_factor=3)
        pg.goto(site)
        pg.wait_for_timeout(2500)
        pg.screenshot(path=str(SAIDA / "_site-cel.png"))
        for nome, doc in (("1-site", mosaico_site((SAIDA / "_site-pc.png").as_uri(), (SAIDA / "_site-cel.png").as_uri())),
                          ("2-logo", mosaico_logo())):
            arq = SAIDA / f"_{nome}.html"
            arq.write_text(doc, encoding="utf-8")
            pg = b.new_page(viewport={"width": W, "height": H})
            pg.goto(arq.as_uri())
            pg.wait_for_timeout(800)
            pg.screenshot(path=str(SAIDA / f"{nome}-completo.png"))
            for lin in range(2):
                for col in range(3):
                    n = lin * 3 + col + 1
                    pg.screenshot(path=str(SAIDA / f"{nome}-{n}.png"),
                                  clip={"x": col * VIS, "y": lin * ALT, "width": VIS + 2 * BORDA, "height": ALT})
            arq.unlink()
        b.close()


if __name__ == "__main__":
    main()
