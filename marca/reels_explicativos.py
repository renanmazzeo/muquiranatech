"""Reels explicativos com o mascote (1080x1920, 30 fps, sem som), feitos em 12/12/2026 a pedido do dono (o Reel que
explica o Muquirana foi o de mais views). Entram no "cardápio" diário dos Reels em rodízio (reels.yml).

Uso: python marca/reels_explicativos.py <pasta de saída> <1-5> [--enviar] [--rotulo=...]
1) o preço "de" é mentira?  2) o truque de subir o preço antes  3) 3 sinais de promoção falsa
4) Me avise quando baixar   5) como o Muquirana confere os preços (números reais do data.js)
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "collector"), str(RAIZ / "marca")]
import telegram_ofertas as tg  # noqa: E402
import icones as I  # noqa: E402
from mascote import BONECO, CY, LI, RD  # noqa: E402

_s = (RAIZ / "marca" / "stories.py").read_text(encoding="utf-8")
TAG = eval(re.search(r"^TAG = (\(.*?\))\n", _s, re.S | re.M).group(1))  # o logo (mesmo dos stories)
AM = "#ffb020"
MONO = "'JetBrains Mono',monospace"


def E(a, b, html, style="", an="up", cls=""):
    return f'<div class="e {cls}" data-a="{a}" data-b="{b}" data-an="{an}" style="position:absolute;opacity:0;{style}">{html}</div>'


def T(a, b, top, html, size=100, extra=""):  # título grande
    return E(a, b, f'<div style="font:900 {size}px/1.04 Inter;letter-spacing:-3px">{html}</div>', f"left:80px;right:80px;top:{top}px;{extra}")


def P(a, b, top, html, size=50, cor="#b7c2d8", an="up"):
    return E(a, b, f'<div style="font:600 {size}px/1.3 Inter;color:{cor}">{html}</div>', f"left:80px;right:80px;top:{top}px", an)


def grafico(pts, a, d, cor, w=920, h=440, extra=""):
    """pts em (0..1, 0..1) = (tempo, altura). Linha que se desenha de a até a+d, com ponta brilhando."""
    P_ = [(x * w, h - y * h) for x, y in pts]
    path = "M" + " L".join(f"{x:.0f} {y:.0f}" for x, y in P_)
    return (f'<svg width="{w}" height="{h + 80}" viewBox="0 -40 {w} {h + 80}" style="overflow:visible">{extra}'
            f'<path class="draw" data-a="{a}" data-d="{d}" d="{path}" fill="none" stroke="{cor}" stroke-width="10" '
            f'stroke-linejoin="round" stroke-linecap="round" style="filter:drop-shadow(0 0 12px {cor})"/></svg>')


def tracejada(y, w, txt, cor="#8b98b2", h=440):
    yy = h - y * h
    return (f'<line x1="0" x2="{w}" y1="{yy:.0f}" y2="{yy:.0f}" stroke="{cor}" stroke-width="4" stroke-dasharray="14 12"/>'
            f'<text x="8" y="{yy - 16:.0f}" fill="{cor}" font-family="Inter" font-weight="700" font-size="36">{txt}</text>')


def selo(txt, cor, fundo=False, tam=54):
    st = f"background:{cor};color:#06080d" if fundo else f"border:4px solid {cor};color:{cor};box-shadow:0 0 30px {cor}55"
    return f'<span style="display:inline-block;font:900 {tam}px {MONO};padding:12px 30px;border-radius:20px;{st}">{txt}</span>'


def cta(a, b):
    return (T(a, b, 420, f'Antes de comprar,<br><span class="l">confere no<br>Muquirana.</span>', 104) +
            E(a + .5, b, f'<div style="display:flex;gap:22px;flex-wrap:wrap">'
              f'<span class="bt" style="border:3px solid {CY};color:{CY}">@muquiranatech</span>'
              f'<span class="bt" style="background:{LI};color:#06280a">muquiranatech.com.br</span></div>',
              "left:80px;right:80px;top:880px", "pop"))


L_, C_, R_, A_ = (f'<span style="color:{c}">' for c in (LI, CY, RD, AM))

_dados = tg.carregar_dados()
N_PROD = len(_dados["produtos"]) // 1000 * 1000
N_LOJAS = len({p["st"] for p in _dados["produtos"]})
VIDEOS = {}

# ---------------------------------------------------------------- 1. preço "de"
v1 = (
    T(.3, 5.4, 380, f'Esse desconto<br>é {R_}mentira</span>?', 108) +
    E(1.0, 5.4, f'''<div style="border:4px solid {CY};border-radius:44px;padding:40px 46px;background:rgba(0,229,255,.06);box-shadow:0 0 50px rgba(0,229,255,.25)">
      <div style="font:700 50px Inter">Fone Bluetooth</div>
      <div style="position:relative;display:inline-block;font:700 54px {MONO};color:#8b98b2;margin-top:18px">De R$ 299,90<div class="risca" data-a="2.2" style="position:absolute;left:-6px;top:52%;height:7px;background:{RD};width:0;border-radius:4px"></div></div>
      <div style="font:900 120px {MONO};letter-spacing:-4px">R$ 199,90</div>
      <div style="margin-top:10px">{selo("−33% OFF", AM, True)}</div></div>''', "left:80px;right:80px;top:640px", "left") +
    T(5.6, 14.0, 380, 'Olha o histórico:', 80) +
    E(6.0, 14.0, grafico([(0, .32), (.12, .3), (.25, .33), (.4, .31), (.55, .32), (.7, .3), (.85, .33), (1, .32)], 6.3, 2.8, CY,
                          extra=tracejada(.86, 920, 'o “de”: R$ 299,90', RD) + tracejada(.32, 920, '')) +
      '<div style="font:600 32px JetBrains Mono;color:#5d6a85">exemplo · últimos 3 meses</div>', "left:80px;top:540px") +
    P(9.4, 14.0, 1120, f'Custou {C_}R$ 199,90</span> o tempo todo.<br>O “de” <b style="color:#fff">nunca existiu</b>.', 50) +
    T(14.2, 21.4, 380, f'O Muquirana compara<br>com o {C_}preço normal</span>', 86) +
    P(15.0, 21.4, 610, 'que é o meio-termo dos preços dos últimos 3 meses. Não com o “de” da loja.', 48) +
    E(16.6, 21.4, f'<div style="font:700 46px Inter;margin-bottom:22px">Desconto de verdade:</div>{selo("0%", RD, tam=120)}'
      f'<div style="margin-top:34px">{selo("DESCONTO MAQUIADO", AM, tam=44)}</div>', "left:80px;top:830px", "pop") +
    cta(21.6, 27)
)
VIDEOS[1] = dict(nome="Reel explicativo 1 - O preco de e mentira", dur=27, html=v1, cortes=[5.5, 14.1, 21.5],
    masc=[dict(t=0, x=-500, o="apresenta"), dict(t=0.01, x=-40, o="desconfiado", b="desconfiado", lupa=1, bd=-20),
          dict(t=5.5, x=-40, o="apresenta", b="apresenta", lupa=0, bd=-35), dict(t=10.5, o="bravo", b="bravo", bd=-45),
          dict(t=14.1, x=620, o="surpreso", b="surpreso", bd=20), dict(t=17.0, o="bravo", b="bravo"),
          dict(t=21.5, x=-40, o="apresenta", b="apresenta", bd=-45)],
    falas=[(1.6, 5.0, "Será que é?"), (10.6, 13.6, "Nunca custou<br>R$ 299!"), (17.2, 21.0, "Pegadinha!"), (23.0, 27, "Me segue!")])

# ---------------------------------------------------------------- 2. sobe antes
v2 = (
    T(.3, 5.0, 400, f'O truque mais<br>velho das<br>{R_}promoções</span>', 112) +
    T(5.2, 15.0, 380, 'Funciona assim:', 80) +
    E(5.6, 15.0, grafico([(0, .3), (.18, .31), (.32, .3), (.42, .75), (.62, .77), (.72, .3), (1, .3)], 6.0, 4.2, RD,
                          extra=tracejada(.3, 920, 'preço de sempre: R$ 1.000')) +
      '<div style="font:600 32px JetBrains Mono;color:#5d6a85">exemplo</div>', "left:80px;top:560px") +
    E(7.6, 15.0, f'<div style="font:800 46px Inter;color:{RD}">1. Semanas antes:<br>sobe para R$ 1.300</div>', "left:470px;top:470px", "pop") +
    E(9.8, 15.0, f'{selo("BLACK: −23%!", AM, True, 48)}', "left:560px;top:1010px", "pop") +
    P(11.0, 15.0, 1130, f'2. Depois “baixa”… {A_}para R$ 1.000</span>,<br>o preço de sempre.', 50) +
    T(15.2, 21.0, 420, f'Desconto de<br>verdade: {R_}0%</span>', 120) +
    P(16.2, 21.0, 720, 'Você pagou o mesmo de sempre, achando que economizou.', 52) +
    T(21.2, 28.4, 380, 'No site, a gente<br>marca para você:', 84) +
    E(22.2, 28.4, f'{selo("FRAUDE", RD, True, 64)}<div style="font:600 42px Inter;color:#b7c2d8;margin:18px 0 50px">subiu antes para “dar desconto”</div>'
      f'{selo("FIRMEZA", LI, True, 64)}<div style="font:600 42px Inter;color:#b7c2d8;margin-top:18px">8% ou mais abaixo do preço normal</div>',
      "left:80px;top:640px", "pop") +
    cta(28.6, 34)
)
VIDEOS[2] = dict(nome="Reel explicativo 2 - O truque de subir o preco antes", dur=34, html=v2, cortes=[5.1, 15.1, 21.1, 28.5],
    masc=[dict(t=0, x=-500), dict(t=0.01, x=-40, o="apresenta", b="apresenta", bd=-45),
          dict(t=5.1, x=-40, o="desconfiado", b="desconfiado", lupa=1, bd=-20), dict(t=8.0, o="surpreso", b="surpreso"),
          dict(t=10.2, o="bravo", b="bravo", lupa=0, bd=-45), dict(t=15.1, x=600, o="bravo", b="bravo", bd=20),
          dict(t=21.1, x=640, o="apresenta", b="apresenta", bd=-30), dict(t=28.5, x=-40, o="comemora", b="comemora", bd=-45)],
    falas=[(1.4, 4.8, "Presta atenção!"), (8.2, 10.0, "Subiu?!"), (16.8, 20.6, "FRAUDE!"), (30.0, 34, "Me segue!")])

# ---------------------------------------------------------------- 3. três sinais
def sinal(n, a, b, titulo, sub, vis=""):
    return (E(a, b, f'<div style="font:900 300px/1 {MONO};color:{CY};text-shadow:0 0 60px rgba(0,229,255,.6)">{n}</div>', "left:80px;top:360px", "drop") +
            T(a + .4, b, 690, titulo, 78) + P(a + .9, b, 900, sub, 46) + vis)


v3 = (
    T(.3, 4.8, 420, f'3 sinais de<br>promoção<br>{R_}falsa</span>', 130) +
    sinal(1, 5.0, 11.4, f'Descontão, mas<br>{A_}preço de sempre</span>', 'O “−60%” chama atenção, mas o valor final é o mesmo de outros meses.',
          E(6.4, 11.4, selo("−60% OFF!!", AM, True, 60), "left:480px;top:470px", "pop")) +
    sinal(2, 11.6, 18.0, f'O preço {R_}subiu</span><br>nas semanas antes', 'Subiu para depois “baixar”. Truque clássico de Black Friday.',
          E(12.2, 18.0, grafico([(0, .25), (.35, .27), (.5, .8), (.75, .82), (.9, .3), (1, .28)], 12.6, 2.4, RD, 420, 220), "left:520px;top:390px")) +
    sinal(3, 18.2, 24.6, f'Cronômetro para<br>te {R_}apressar</span>', 'Pressa é inimiga do bolso: com pressa, você não compara.',
          E(18.8, 24.6, f'<div class="relogio" data-a="18.8" style="font:900 96px {MONO};color:{RD};border:5px solid {RD};border-radius:28px;padding:10px 30px;box-shadow:0 0 40px {RD}88">00:09:59</div>',
            "left:470px;top:440px", "pop")) +
    T(24.8, 30.0, 420, f'O Muquirana<br>confere os 3<br>{L_}por você.</span>', 120) +
    cta(30.2, 35.5)
)
VIDEOS[3] = dict(nome="Reel explicativo 3 - 3 sinais de promocao falsa", dur=35.5, html=v3, cortes=[4.9, 11.5, 18.1, 24.7, 30.1],
    masc=[dict(t=0, x=-500), dict(t=0.01, x=-40, o="desconfiado", b="desconfiado", lupa=1, bd=-20),
          dict(t=4.9, x=560, o="desconfiado", b="desconfiado", lupa=1, bd=-20), dict(t=11.5, o="surpreso", b="surpreso", lupa=0, bd=-40),
          dict(t=18.1, o="bravo", b="bravo", bd=-45), dict(t=24.7, x=-40, o="comemora", b="comemora", bd=-50, pulo=1),
          dict(t=27.0, pulo=0, o="apresenta", b="apresenta"), dict(t=30.1, x=-40)],
    falas=[(1.2, 4.6, "Anota aí!"), (7.0, 10.8, "Faz a conta!"), (13.4, 17.4, "Desconfia!"), (19.6, 23.8, "Calma!"), (32.0, 35.5, "Me segue!")],
    confete=[24.9])

# ---------------------------------------------------------------- 4. me avise
fone = lambda a, b, dentro: E(a, b, f'''<div style="width:520px;height:900px;border:8px solid {CY};border-radius:70px;background:#0a1018;box-shadow:0 0 60px rgba(0,229,255,.3);position:relative;overflow:hidden">
  <div style="position:absolute;left:190px;top:22px;width:140px;height:30px;border-radius:20px;background:#06080d"></div>{dentro}</div>''', "left:480px;top:420px", "left")
v4 = (
    T(.3, 5.2, 420, f'Quer um produto,<br>mas está {A_}caro</span>?', 104) +
    P(1.6, 5.2, 700, 'O Muquirana fica de olho por você. De graça.', 54) +
    E(5.4, 13.6, f'<div style="font:900 74px/1.05 Inter;letter-spacing:-2px">1. Toca em<br>{C_}“Me avise”</span></div>', "left:80px;top:400px;width:380px") +
    fone(5.6, 13.6, f'''<div style="position:absolute;left:36px;right:36px;top:110px">
      <div style="height:190px;border-radius:30px;background:repeating-linear-gradient(45deg,#f3f5f8 0 18px,#eceff3 18px 36px)"></div>
      <div style="font:700 36px Inter;margin-top:24px">Fone JBL Tune 520BT</div>
      <div style="font:900 64px {MONO};margin-top:6px">R$ 249,90</div>
      <div class="toque" data-a="8.4" style="margin-top:40px;font:800 34px Inter;text-align:center;padding:24px;border-radius:24px;border:4px solid {LI};color:{LI}">Me avise quando baixar</div>
      <div class="e" data-a="9.6" data-b="13.6" data-an="pop" style="opacity:0;margin-top:30px;font:600 30px/1.3 Inter;background:#13202b;border-radius:24px;padding:22px">
        <b style="color:{CY}">@MuquiranaTechBot</b><br>Pronto! Te aviso no Telegram quando o preço baixar.</div></div>''') +
    E(13.8, 21.0, f'<div style="font:900 74px/1.05 Inter;letter-spacing:-2px">2. Baixou?<br>{L_}Chega no seu<br>Telegram.</span></div>', "left:80px;top:400px;width:380px") +
    fone(14.0, 21.0, f'''<div class="e" data-a="15.2" data-b="21" data-an="drop" style="opacity:0;position:absolute;left:24px;right:24px;top:80px;background:#13202b;border:3px solid {LI};border-radius:30px;padding:26px;box-shadow:0 0 40px rgba(166,255,59,.4)">
      <div style="font:800 32px Inter;color:{LI}">{I.inline("baixo")} Baixou!</div>
      <div style="font:600 30px/1.35 Inter;margin-top:10px">Fone JBL Tune 520BT<br><span style="color:#8b98b2;text-decoration:line-through">R$ 249,90</span> → <b style="color:{LI}">R$ 199,90</b></div></div>''') +
    T(21.2, 27.6, 420, f'{L_}Grátis.</span><br>Sem cadastro.<br>Até 20 produtos.', 112) +
    cta(27.8, 33)
)
VIDEOS[4] = dict(nome="Reel explicativo 4 - Me avise quando baixar", dur=33, html=v4, cortes=[5.3, 13.7, 21.1, 27.7],
    masc=[dict(t=0, x=-500), dict(t=0.01, x=-40, o="apresenta", b="apresenta", bd=-45),
          dict(t=5.3, x=-80, s=.85, o="apresenta", b="apresenta", bd=-30), dict(t=15.4, o="comemora", b="comemora", bd=-55, pulo=1),
          dict(t=18.5, pulo=0), dict(t=21.1, x=520, s=1.0, o="comemora", b="comemora", bd=-45), dict(t=27.7, x=-40, o="apresenta", b="apresenta")],
    falas=[(2.6, 5.0, "Eu te aviso!"), (16.0, 20.0, "Baixou!"), (29.0, 33, "Me segue!")], confete=[15.4])

# ---------------------------------------------------------------- 5. como confere
lojas = ["KaBuM!", "Amazon", "Samsung", "Lenovo", "Motorola", "Xiaomi", "AliExpress", "Shopee", "Nintendo", "GOG", "Xbox", "Steam"]
chips = "".join(f'<span class="e" data-a="{13.4 + i * .18:.2f}" data-b="20.6" data-an="pop" style="opacity:0;display:inline-block;margin:0 16px 18px 0;font:800 40px Inter;border:3px solid {CY};color:#e8eef9;border-radius:999px;padding:12px 28px">{n}</span>' for i, n in enumerate(lojas))
v5 = (
    T(.3, 5.2, 420, f'Como a gente sabe<br>o {L_}menor preço</span>?', 104) +
    T(5.4, 12.8, 380, f'Um robô confere<br>os preços {C_}a cada<br>6 horas</span>', 92) +
    E(7.0, 12.8, f'<div class="num" data-a="7.2" data-d="1.8" data-ate="{N_PROD}" style="font:900 140px {MONO};color:{LI};text-shadow:0 0 40px rgba(166,255,59,.5)">0</div>'
      f'<div style="font:700 46px Inter;margin-top:-6px">produtos acompanhados</div>', "left:80px;top:760px", "pop") +
    E(8.6, 12.8, f'<div class="num" data-a="8.8" data-d="1.0" data-ate="{N_LOJAS}" style="font:900 140px {MONO};color:{CY}">0</div>'
      f'<div style="font:700 46px Inter;margin-top:-6px">lojas</div>', "left:80px;top:1000px", "pop") +
    T(13.0, 20.6, 380, f'Só lojas e vendedores<br>{C_}confiáveis</span>', 84) +
    E(13.2, 20.6, chips, "left:80px;right:80px;top:640px", "up") +
    P(15.8, 20.6, 1060, 'Nada de vendedor desconhecido de marketplace.', 46) +
    T(20.8, 27.6, 380, f'E guarda o histórico<br>de cada {L_}produto</span>', 86) +
    E(21.2, 27.6, grafico([(0, .6), (.15, .55), (.3, .7), (.45, .5), (.6, .62), (.75, .4), (.9, .45), (1, .22)], 21.6, 3.0, CY) +
      f'<div style="font:600 32px JetBrains Mono;color:#5d6a85">exemplo</div>', "left:80px;top:700px") +
    E(24.6, 27.6, selo("MENOR PREÇO DA HISTÓRIA", LI, True, 40), "left:80px;top:575px", "pop") +
    cta(27.8, 33)
)
VIDEOS[5] = dict(nome="Reel explicativo 5 - Como o Muquirana confere os precos", dur=33, html=v5, cortes=[5.3, 12.9, 20.7, 27.7],
    masc=[dict(t=0, x=-500), dict(t=0.01, x=-40, o="desconfiado", b="desconfiado", bd=-20),
          dict(t=5.3, x=-40, o="apresenta", b="apresenta", lupa=1, bd=-20), dict(t=12.9, x=620, o="apresenta", b="apresenta", lupa=0, bd=-45),
          dict(t=20.7, x=620, o="surpreso", b="surpreso", bd=-30), dict(t=24.6, o="comemora", b="comemora", bd=-55, pulo=1),
          dict(t=27.0, pulo=0), dict(t=27.7, x=-40, o="apresenta", b="apresenta", bd=-45)],
    falas=[(1.4, 5.0, "Eu te conto!"), (7.4, 12.4, "Dia e noite!"), (25.0, 27.4, "Achei!"), (29.0, 33, "Me segue!")], confete=[24.7])

import json
def pagina(v):
    js_masc = json.dumps(v["masc"]); js_falas = json.dumps(v["falas"]); js_cortes = json.dumps(v["cortes"]); js_conf = json.dumps(v.get("confete", []))
    parts = "".join(f'<div class="pt" id="pt{i}" style="background:{LI if i % 2 else CY}"></div>' for i in range(36))
    return f'''<!doctype html><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;overflow:hidden;background:#06080d;color:#e8eef9;font-family:Inter,sans-serif}}
#bg{{position:absolute;inset:-200px}} .l{{color:{LI}}} .c{{color:{CY}}}
#cam{{position:absolute;inset:0;transform-origin:50% 50%}}
#masc{{position:absolute;left:0;top:0;width:520px;height:520px;transform-origin:50% 90%}}
#bal{{position:absolute;max-width:460px;border:4px solid {CY};background:rgba(6,8,13,.94);border-radius:40px;padding:26px 36px;font:800 52px/1.15 Inter;box-shadow:0 0 40px rgba(0,229,255,.35);transform-origin:20% 100%;opacity:0}}
#bal:after{{content:"";position:absolute;left:-34px;top:40px;border:16px solid transparent;border-right:20px solid {CY}}}
#bal.dir:after{{left:auto;right:-34px;border-right-color:transparent;border-left:20px solid {CY}}}
.pt{{position:absolute;width:16px;height:16px;border-radius:4px;opacity:0;left:0;top:0}}
.bt{{font:800 42px {MONO};border-radius:999px;padding:16px 32px}}
</style><div id="bg"></div><div id="cam">
<div style="position:absolute;left:80px;top:230px;display:flex;align-items:center;gap:18px;font:800 46px Inter"><div style="width:60px;height:60px">{TAG}</div><span>Muquirana<b class="c">Tech</b></span></div>
{v["html"]}{parts}<div id="bal"></div><div id="masc">{BONECO}</div></div>
<script>
const $=i=>document.getElementById(i),cl=x=>Math.max(0,Math.min(1,x)),ease=x=>1-Math.pow(1-cl(x),3),PI=Math.PI;
const spring=x=>{{x=cl(x);return 1-Math.cos(x*PI*2.5)*Math.exp(-x*5.5)}},lerp=(a,b,k)=>a+(b-a)*k;
const MASC={js_masc},FALAS={js_falas},CORTES={js_cortes},CONF={js_conf};
// estado do boneco em cada keyframe (herda do anterior)
const KF=[];let st={{x:-40,s:1,o:'apresenta',b:'apresenta',bd:20,be:20,lupa:0,pulo:0}};
for(const k of MASC){{const prev=Object.assign({{}},st);st=Object.assign({{}},st,k);st.px=prev.x;st.ps=prev.s;KF.push(st)}}
const draws=[...document.querySelectorAll('.draw')].map(e=>{{const L=e.getTotalLength();e.style.strokeDasharray=L;return [e,L]}});
const PT=[...Array(36)].map((_,i)=>({{a:(i/36)*PI*2+((i*7)%5)*.1,v:480+((i*37)%9)*60,r:(i*53)%360}}));
function cara(o,b){{for(const k of ['apresenta','desconfiado','comemora','bravo','surpreso'])$('o_'+k).setAttribute('opacity',k===o?1:0);
  for(const k of ['apresenta','desconfiado','comemora','bravo','fala','surpreso'])$('b_'+k).setAttribute('opacity',k===b?1:0)}}
window.quadro=t=>{{
  $('bg').style.background=`radial-gradient(800px 700px at ${{70+10*Math.sin(t*.4)}}% ${{10+6*Math.cos(t*.5)}}%,rgba(0,229,255,.20),transparent 60%),radial-gradient(800px 700px at ${{15+8*Math.cos(t*.35)}}% ${{90-6*Math.sin(t*.45)}}%,rgba(166,255,59,.14),transparent 60%),#06080d`;
  $('cam').style.transform=`scale(${{1+.012*Math.sin(t*.7)}})`;
  document.querySelectorAll('.e').forEach(e=>{{const a=+e.dataset.a,b=+e.dataset.b,an=e.dataset.an,ki=spring((t-a)/.7),ko=ease((t-(b-.4))/.4);
    e.style.opacity=t<a?0:Math.min(cl((t-a)/.2),1-ko);
    const tr=an==='pop'?`scale(${{ki}})`:an==='left'?`translateX(${{(1-ki)*700}}px)`:an==='drop'?`translateY(${{(1-ki)*-300}}px)`:`translateY(${{(1-ki)*60}}px)`;
    e.style.transform=tr+` translateY(${{-ko*100}}px)`}});
  draws.forEach(([e,L])=>{{const f=cl((t-e.dataset.a)/e.dataset.d);e.style.strokeDashoffset=L*(1-ease(f)*1)}});
  document.querySelectorAll('.risca').forEach(e=>e.style.width=(ease((t-e.dataset.a)/.4)*112)+'%');
  document.querySelectorAll('.num').forEach(e=>{{const k=ease((t-e.dataset.a)/e.dataset.d),v=Math.round(k*(+e.dataset.ate));e.textContent=(v>=1000?v.toLocaleString('pt-BR'):v)+(k>=1&&+e.dataset.ate>=1000?'+':'')}});
  document.querySelectorAll('.relogio').forEach(e=>{{const s=Math.max(0,599-Math.floor((t-e.dataset.a)*1));e.textContent='00:'+String(Math.floor(s/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0');e.style.transform=`scale(${{1+.04*Math.sin(t*12)}})`}});
  document.querySelectorAll('.toque').forEach(e=>{{const q=t-e.dataset.a;e.style.background=q>0?'rgba(166,255,59,'+(.25*Math.max(0,1-q/1.2)+.12)+')':'transparent';e.style.transform=`scale(${{q>0&&q<.25?.94:1}})`}});
  // boneco
  let k=KF[0];for(const q of KF)if(t>=q.t)k=q;
  const km=ease((t-k.t)/.9),x=lerp(k.px,k.x,km),s=lerp(k.ps,k.s,km),anda=(k.px!==k.x&&km<1)?1:0;
  let o=k.o,b=k.b,bd=k.bd,be=k.be;
  const pulo=k.pulo?Math.abs(Math.sin((t-k.t)*5.5))*90:0; if(k.pulo){{be=-55+Math.sin(t*14)*12;bd=-55-Math.sin(t*14)*12}}
  let fala='';for(const [a,bb,txt] of FALAS)if(t>=a&&t<bb){{fala=txt;const n=Math.floor((t-a)*26);const pl=txt.replace('<br>','\\n');$('bal').innerHTML=pl.slice(0,n).replace('\\n','<br>');if(n<pl.length&&Math.floor(t*12)%2)b='fala'}}
  if(fala&&!k.pulo&&k.bd<0)bd=k.bd+Math.sin(t*9)*10;
  const passo=anda?Math.sin(t*14):0,bob=anda?Math.abs(Math.sin(t*14))*-16:Math.sin(t*4)*-6,resp=1+.025*Math.sin(t*4);
  const pisca=(t%3.1)<.12&&o!=='comemora';cara(pisca?'':o,b);
  const lim=a=>Math.max(-62,Math.min(45,a));
  $('pe_e').style.transform=`rotate(${{passo*28}}deg)`;$('pe_d').style.transform=`rotate(${{-passo*28}}deg)`;
  $('br_e').style.transform=`rotate(${{-lim(be+passo*20)}}deg)`;$('br_d').style.transform=`rotate(${{lim(bd-passo*20)}}deg)`;
  $('fio').style.transform=`rotate(${{Math.sin(t*5)*10+passo*12}}deg)`;$('lupa').setAttribute('opacity',k.lupa?1:0);
  const topo=1690-463*s;$('masc').style.transform=`translate(${{x}}px,${{topo+bob-pulo}}px) scale(${{s*resp}},${{s/resp}}) rotate(${{passo*3}}deg)`;
  let br=1;for(const g of [0.4,...CORTES]){{const q=t-g;if(q>=0&&q<.3)br=[.15,1.3,.4,1.2,.7,1][Math.floor(q/.05)]}}
  $('cara').style.opacity=Math.min(br,1);$('cara').style.filter=br>1?'brightness(1.6)':'none';
  const B=$('bal');B.style.opacity=fala?1:0;const fa=FALAS.find(z=>t>=z[0]&&t<z[1]);
  const dir=x<400;B.style.left=dir?Math.min(x+330*s,1080-480)+'px':'auto';B.style.right=dir?'auto':(1080-(x+120*s))+'px';B.style.top=(topo+40*s+bob-pulo-20)+'px';B.style.transformOrigin=dir?'0% 100%':'100% 100%';B.className=dir?'':'dir';B.style.transform=`scale(${{fa?spring((t-fa[0])/.5):0}})`;
  PT.forEach((q,i)=>{{const e=$('pt'+i);let on=null;for(const c of CONF)if(t-c>=0&&t-c<2.6)on=t-c;if(on===null){{e.style.opacity=0;return}}
    e.style.opacity=1-on/2.6;e.style.transform=`translate(${{x+260+Math.cos(q.a)*q.v*on}}px,${{topo+200+Math.sin(q.a)*q.v*on+500*on*on}}px) rotate(${{q.r+on*400}}deg)`}});
}};
</script>'''



LEGENDAS = {
    1: ("🤡 Esse desconto é mentira?\n\nO preço “de” que a loja mostra muitas vezes nunca existiu. O Muquirana compara com o "
        "preço normal dos últimos 3 meses, não com o “de”.", "#promoção #blackfriday #dicas #compras #tecnologia"),
    2: ("🚩 O truque mais velho das promoções: subir o preço semanas antes e depois “baixar” para o preço de sempre.\n\n"
        "No Muquirana, isso ganha o selo FRAUDE. Desconto de verdade ganha FIRMEZA.", "#blackfraude #promoção #dicas #tecnologia"),
    3: ("3 sinais de que a promoção é falsa 🚩 Salva pra não cair na próxima!", "#promoção #blackfriday #dicas #compras"),
    4: ("🔔 Quer um produto, mas tá caro? O Muquirana te avisa no Telegram quando o preço baixar. Grátis e sem cadastro.",
        "#promoção #tecnologia #dicas #economia"),
    5: ("🔍 Como a gente sabe o menor preço?\n\n🤖 Um robô confere os preços a cada 6 horas.\n✅ Só lojas e vendedores "
        "confiáveis.\n📉 E guarda o histórico de cada produto.", "#promoção #tecnologia #pcgamer #economia"),
}


def legendas(n):
    txt, tags = LEGENDAS[n]
    insta = f"{txt}\n\n🔎 Histórico de qualquer produto: muquiranatech.com.br\n🔔 Ofertas todo dia no Telegram (link na bio)\n\n{tags} #muquiranatech"
    tiktok = f"{txt}\n\n🔗 Link na bio\n\n{tags} #muquiranatech #fyp"
    return insta, tiktok


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    saida_dir = pathlib.Path(args[0]).resolve()
    n = int(args[1])
    saida_dir.mkdir(parents=True, exist_ok=True)
    v = VIDEOS[n]
    html_p = saida_dir / f"_explica{n}.html"
    html_p.write_text(pagina(v), encoding="utf-8")
    from playwright.sync_api import sync_playwright
    FPS = 30
    q = saida_dir / f"_q{n}"
    shutil.rmtree(q, ignore_errors=True)
    q.mkdir()
    with sync_playwright() as pw:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") and not os.environ.get("CI") else None
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(html_p.as_uri())
        pg.wait_for_timeout(800)
        for i in range(int(v["dur"] * FPS)):
            pg.evaluate(f"quadro({i / FPS})")
            pg.screenshot(path=str(q / f"q{i:04d}.jpg"), type="jpeg", quality=88)
        b.close()
    try:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        ff = "ffmpeg"
    saida = saida_dir / f"{v['nome']}.mp4"
    subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(q / "q%04d.jpg"), "-vf", "setsar=1",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(saida)], check=True)
    shutil.rmtree(q)
    html_p.unlink()
    insta, tiktok = legendas(n)
    print(saida)
    if "--enviar" in sys.argv:
        import requests
        api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
        rot = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--rotulo=")), "Explicativo")
        with open(saida, "rb") as f:
            requests.post(api + "sendVideo", data={"chat_id": os.environ["TELEGRAM_DONO"], "supports_streaming": "true",
                          "width": 1080, "height": 1920, "duration": int(v["dur"]),
                          "caption": f"🎬 {rot}\nInstagram e TikTok: escolha uma música em alta no app. As legendas vêm a seguir."},
                          files={"video": (saida.name, f, "video/mp4")}, timeout=180).raise_for_status()
        for t in ("📸 INSTAGRAM\n\n" + insta, "🎵 TIKTOK\n\n" + tiktok):
            requests.post(api + "sendMessage", json={"chat_id": os.environ["TELEGRAM_DONO"], "text": t}, timeout=60).raise_for_status()
        print("enviado ao dono")


if __name__ == "__main__":
    main()
