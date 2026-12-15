"""Reel "olha no site" (1080x1920, ~31 s, sem som): navega no site de verdade (busca, janela do produto, histórico)
misturado com o mascote e o Muquirômetro gigante (sobe, explode, cai e solta moedas). Feito para o dono gravar a voz
por cima (13/12/2026), por isso quase sem texto na tela.

Uso: python marca/reel_site.py <pasta de saída> [--produto loja:código] [--enviar]
Sem --produto: o 1º "menor preço da história" da curadoria do Instagram (tg.vitrine) com 20+ dias de histórico.
O site é o index.html + data.js deste repositório, aberto como um celular (390x844). As fotos dos produtos vêm das
lojas: rode no GitHub (no computador sem internet para as lojas elas ficam em branco).
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import unicodedata

from playwright.sync_api import sync_playwright

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "collector"), str(RAIZ / "marca")]
import telegram_ofertas as tg  # noqa: E402
import mascote  # noqa: E402
import icones  # noqa: E402

ARGS = [x for x in sys.argv[1:] if not x.startswith("--")]
SAIDA = pathlib.Path(ARGS[0] if ARGS else "saida-reel-site").resolve()
FPS, DUR = 30, 31.0
CY, LI, RD, AM = "#00e5ff", "#a6ff3b", "#ff4d6d", "#ffb020"
SITE_W, SITE_H, DPR = 390, 844, 2
# o celular na tela do vídeo
FX, FY, FW = 400, 430, 620
ESC = FW / SITE_W  # px do vídeo por px do site
FH = round(SITE_H * ESC)


def opcao(nome):
    for a in sys.argv[1:]:
        if a.startswith(f"--{nome}="):
            return a.split("=", 1)[1]
    if f"--{nome}" in sys.argv:
        i = sys.argv.index(f"--{nome}")
        if i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("--"):
            return sys.argv[i + 1]
    return None


def norm(s):
    return unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()


def escolher_produto(dados):
    pid = opcao("produto")
    analises = {p["id"]: (p, a) for p, a in tg.boas(dados) + tg.jogos_nota(dados)}
    if pid:
        if pid in analises:
            return analises[pid]
        p = next(x for x in dados["produtos"] if x["id"] == pid)
        return p, None
    for tema in ("historia", "upgrade", "perifericos", "descontos"):
        for p, a in tg.escolher(dados, 8, {}, tema, so_vitrine=True):
            if p.get("img") and len(p["hist"]) >= 20 and p["cat"] != "game":
                return p, a
    raise SystemExit("nenhum produto bom para o Reel do site")


def capturar(p, pasta):
    """Fotos do site como um celular: início, a busca sendo digitada, os resultados e a janela do produto inteira."""
    site = (RAIZ / "index.html").as_uri()
    pos = {}
    with sync_playwright() as pw:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") and not os.environ.get("CI") else None
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        c = b.new_context(viewport={"width": SITE_W, "height": SITE_H}, device_scale_factor=DPR, is_mobile=True, has_touch=True)
        pg = c.new_page()
        pg.goto(site)
        pg.wait_for_timeout(3500)
        pg.screenshot(path=str(pasta / "inicio.png"))
        q = pg.locator("#q").bounding_box()
        pos["busca"] = [q["x"] + 40, q["y"] + q["height"] / 2]
        # termo de busca curto que traga o produto entre os 3 primeiros do painel
        palavras = [w for w in re.findall(r"[a-z0-9]+", norm(p["n"].split(",")[0])) if len(w) >= 3]
        termos = [" ".join(palavras[i:i + k]) for k in (1, 2, 3) for i in range(len(palavras) - k + 1)]
        termo, alvo = None, None
        for t in sorted(termos, key=len)[:25]:
            if len(t) < 5:
                continue
            pg.fill("#q", t)
            pg.wait_for_timeout(350)
            nomes = pg.eval_on_selector_all("#sug .it .nm", "e=>e.map(x=>x.textContent)")
            if p["n"] in nomes[:3]:
                termo, alvo = t, nomes.index(p["n"])
                break
        if termo is None:
            termo = " ".join(palavras[:3])
        pg.fill("#q", "")
        pg.wait_for_timeout(300)
        pos["termo"] = termo
        for k in range(1, len(termo) + 1):
            pg.fill("#q", termo[:k])
            pg.wait_for_timeout(260)
            pg.screenshot(path=str(pasta / f"busca{k:02d}.png"))
        pg.wait_for_timeout(1200)  # fotos do painel
        pg.screenshot(path=str(pasta / f"busca{len(termo):02d}.png"))
        it = pg.locator("#sug .it").nth(alvo or 0).bounding_box()
        pos["item"] = [it["x"] + it["width"] / 2, it["y"] + it["height"] / 2]
        # janela do produto, inteira (sem a rolagem interna)
        cod = p["id"]
        pg.goto(site + "?p=" + cod)
        pg.wait_for_timeout(3500)
        pg.screenshot(path=str(pasta / "janela.png"))
        pg.add_style_tag(content="#modal{max-height:none!important;height:auto!important;overflow:visible!important}"
                                 "#ov{position:absolute!important;overflow:visible!important;height:auto!important}")
        pg.wait_for_timeout(500)
        pos["janela"] = pg.evaluate("""()=>{const m=document.getElementById('modal'),r=m.getBoundingClientRect(),
          rel=e=>{const q=e.getBoundingClientRect();return [q.left-r.left,q.top-r.top,q.width,q.height]};
          const svgs=[...m.querySelectorAll('svg')].filter(s=>s.getBoundingClientRect().height>120&&/R\$/.test(s.textContent));
          const bt=[...m.querySelectorAll('a,button')].find(e=>/^Ver na/.test(e.textContent.trim()));
          const th=[...m.querySelectorAll('div')].find(e=>/MUQUIRANA APROVA/i.test(e.textContent)&&e.getBoundingClientRect().height<200&&e.getBoundingClientRect().height>40);
          return {top:r.top,h:r.height,grafico:svgs.length?rel(svgs[0]):null,botao:bt?rel(bt):null,termo:th?rel(th):null}}""")
        pg.locator("#modal").screenshot(path=str(pasta / "janela-inteira.png"))
        b.close()
    return pos


def pagina(p, a, pos, pasta):
    J = pos["janela"]
    menor = min(h[1] for h in p["hist"])
    de = p.get("full") or max(h[1] for h in p["hist"])
    de_txt = tg.reais(de)
    n_busca = len(pos["termo"])
    sx = lambda x: FX + x * ESC  # noqa: E731  (site → vídeo)
    sy = lambda y: FY + y * ESC  # noqa: E731
    jtop = J["top"]
    g = J["grafico"] or [0, 900, 390, 300]
    th = J["termo"] or [0, 700, 390, 120]
    bt = J["botao"] or [20, 200, 350, 56]
    # rolagens da janela (em px do site): mostrar o termômetro e depois o gráfico no meio da tela
    rol_th = max(0, th[1] - 330)
    rol_g = max(0, g[1] - 300)
    alvo_g = [g[0] + g[2] * .9, g[1] + g[3] * .55 - rol_g + jtop]  # ponto do gráfico para o zoom
    parts = "".join(f'<div class="pt" id="pt{i}" style="background:{LI if i % 2 else CY}"></div>' for i in range(36))
    ex = "".join(f'<div class="pt ex" id="ex{i}" style="background:{RD if i % 3 else AM};width:22px;height:22px"></div>' for i in range(28))
    moedas = "".join(f'<div class="moeda" id="mo{i}">$</div>' for i in range(16))
    marcas = "".join(f'<line x1="196" x2="226" y1="{60 + i * 700 / 12:.0f}" y2="{60 + i * 700 / 12:.0f}" stroke="{CY}" stroke-opacity=".5" stroke-width="4"/>' for i in range(13))
    letras = "".join(f'<span class="letra">{c}</span>' for c in "FIRMEZA!")
    return f'''<!doctype html><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1080px;height:1920px;overflow:hidden;background:#06080d;color:#e8eef9;font-family:Inter,Segoe UI,system-ui,sans-serif}}
#bg{{position:absolute;inset:-200px}} .l{{color:{LI}}} .c{{color:{CY}}} .r{{color:{RD}}}
#cam{{position:absolute;inset:0;transform-origin:50% 50%}}
#fone{{position:absolute;left:{FX - 18}px;top:{FY - 18}px;width:{FW + 36}px;height:{FH + 36}px;border-radius:84px;border:6px solid {CY};background:#000;
  box-shadow:0 0 70px rgba(0,229,255,.35);padding:12px;transform-origin:50% 50%}}
#tela{{position:relative;width:{FW}px;height:{FH}px;border-radius:70px;overflow:hidden;background:#06080d}}
#tela img{{position:absolute;left:0;top:0;width:{FW}px}}
#jan{{position:absolute;left:0;width:{FW}px}}
#dedo{{position:absolute;width:110px;height:110px;margin:-55px 0 0 -55px;border-radius:50%;border:6px solid #fff;background:rgba(255,255,255,.25);opacity:0;box-shadow:0 0 30px rgba(255,255,255,.6)}}
.leg{{position:absolute;left:60px;right:60px;top:120px;font:900 88px/1.05 Inter;letter-spacing:-3px;opacity:0;text-shadow:0 6px 30px #000}}
#masc{{position:absolute;left:0;top:0;width:520px;height:520px;transform-origin:50% 90%}}
.pt{{position:absolute;width:16px;height:16px;border-radius:4px;opacity:0;left:0;top:0}}
.moeda{{position:absolute;left:0;top:0;width:100px;height:100px;border-radius:50%;border:6px solid {LI};background:radial-gradient(circle at 35% 30%,rgba(166,255,59,.45),rgba(166,255,59,.08));
  color:{LI};font:900 56px/88px 'JetBrains Mono',monospace;text-align:center;box-shadow:0 0 22px rgba(166,255,59,.8);opacity:0}}
#termo{{position:absolute;left:0;top:0;width:1080px;height:1920px;opacity:0}}
#flash{{position:absolute;inset:0;background:radial-gradient(circle at 520px 560px,rgba(255,77,109,.9),rgba(255,77,109,0) 60%);opacity:0}}
.letra{{display:inline-block}}
#ver{{position:absolute;left:0;right:0;top:150px;text-align:center;opacity:0;font:900 170px 'JetBrains Mono',monospace;color:{LI};text-shadow:0 0 60px rgba(166,255,59,.7)}}
#fim{{position:absolute;left:80px;right:80px;top:420px;opacity:0}}
.bt{{font:800 42px 'JetBrains Mono',monospace;border-radius:999px;padding:16px 32px;display:inline-block;margin:0 18px 18px 0}}
.call{{position:absolute;opacity:0;font:900 64px 'JetBrains Mono',monospace;padding:14px 28px;border-radius:24px;white-space:nowrap}}
</style><div id="bg"></div><div id="cam">
<div class="leg" id="l1">Essa promoção<br>é <span class="l">de verdade</span>?</div>
<div class="leg" id="l2">Busca no<br><span class="c">Muquirana</span></div>
<div class="leg" id="l3">O preço de <span class="c">hoje</span>…</div>
<div class="leg" id="l4">…contra o <span class="l">histórico</span></div>
<div id="fone"><div id="tela">
  <img id="i_inicio" src="inicio.png">
  {"".join(f'<img id="i_b{k}" src="busca{k:02d}.png" style="opacity:0">' for k in range(1, n_busca + 1))}
  <img id="i_fundo" src="janela.png" style="opacity:0">
  <img id="jan" src="janela-inteira.png" style="opacity:0;top:{jtop * ESC}px">
  <div id="anel" style="position:absolute;border:6px solid {LI};border-radius:24px;opacity:0;box-shadow:0 0 30px {LI}"></div>
  <div id="dedo"></div>
</div></div>
<div class="call" id="c_hoje" style="left:40px;top:560px;background:{LI};color:#06280a">hoje {tg.reais(p["cur"])}</div>
<div class="call" id="c_menor" style="left:40px;top:560px;border:5px solid {LI};color:{LI};background:rgba(6,8,13,.9);font-size:48px">MENOR PREÇO<br>DA HISTÓRIA</div>
<div id="termo">
 <div style="position:absolute;left:80px;top:150px;font:900 92px Inter;letter-spacing:-3px">Muquir<span class="c">ômetro</span></div>
 <div id="tbox" style="position:absolute;left:300px;top:420px;width:600px;height:900px">
 <svg width="600" height="900" viewBox="0 0 600 900" style="overflow:visible">
 <defs><clipPath id="tub"><rect x="112" y="42" width="76" height="720" rx="38"/><circle cx="150" cy="800" r="72"/></clipPath>
 <linearGradient id="liq" gradientUnits="userSpaceOnUse" x1="0" y1="872" x2="0" y2="42"><stop offset="0" stop-color="{LI}"/><stop offset=".35" stop-color="{CY}"/><stop offset=".65" stop-color="{AM}"/><stop offset="1" stop-color="{RD}"/></linearGradient></defs>
 <g clip-path="url(#tub)"><rect x="0" y="0" width="300" height="900" fill="#02161b"/><rect id="liqr" x="0" y="700" width="300" height="300" fill="url(#liq)"/><path id="onda" fill="url(#liq)"/></g>
 <rect x="112" y="42" width="76" height="720" rx="38" fill="none" stroke="{CY}" stroke-width="8" style="filter:drop-shadow(0 0 12px {CY})"/>
 <circle cx="150" cy="800" r="72" fill="none" stroke="{CY}" stroke-width="8" style="filter:drop-shadow(0 0 12px {CY})"/>{marcas}</svg>
 <div id="tlab" style="position:absolute;left:250px;font:900 60px 'JetBrains Mono',monospace;white-space:nowrap"></div>
 <div id="tpre" style="position:absolute;left:250px;font:800 44px 'JetBrains Mono',monospace;white-space:nowrap"></div></div>
 <div id="flash"></div>{ex}{moedas}
</div>
<div id="ver">{letras}</div>
<div id="fim"><div style="font:900 110px/1.04 Inter;letter-spacing:-3px">Antes de comprar,<br><span class="l">confere no<br>Muquirana.</span></div>
 <div style="margin-top:60px"><span class="bt" id="bt1" style="border:3px solid {CY};color:{CY}">@muquiranatech</span><span class="bt" id="bt2" style="background:{LI};color:#06280a">muquiranatech.com.br</span></div></div>
{parts}<div id="masc">{mascote.BONECO}</div></div>
<script>
const $=i=>document.getElementById(i),cl=x=>Math.max(0,Math.min(1,x)),ease=x=>1-Math.pow(1-cl(x),3),PI=Math.PI;
const spring=x=>{{x=cl(x);return 1-Math.cos(x*PI*2.5)*Math.exp(-x*5.5)}},lerp=(a,b,k)=>a+(b-a)*k;
const ESC={ESC},FX={FX},FY={FY},NB={n_busca},JTOP={jtop},ROLTH={rol_th},ROLG={rol_g};
const BUSCA={json.dumps(pos["busca"])},ITEM={json.dumps(pos["item"])},ALVO={json.dumps(alvo_g)},TH={json.dumps(th)},BT={json.dumps(bt)};
const PT=[...Array(36)].map((_,i)=>({{a:(i/36)*PI*2+((i*7)%5)*.1,v:480+((i*37)%9)*60,r:(i*53)%360}}));
function cara(o,b){{for(const k of ['apresenta','desconfiado','comemora','bravo','surpreso'])$('o_'+k).setAttribute('opacity',k===o?1:0);
  for(const k of ['apresenta','desconfiado','comemora','bravo','fala','surpreso'])$('b_'+k).setAttribute('opacity',k===b?1:0)}}
function leg(id,t,a,b){{const e=$(id),ki=spring((t-a)/.6),ko=ease((t-(b-.35))/.35);e.style.opacity=t<a?0:Math.min(cl((t-a)/.2),1-ko);e.style.transform=`translateY(${{(1-ki)*50-ko*60}}px)`}}
function toque(t,a,x,y){{const d=$('dedo'),q=t-a;if(q<-.5||q>.7){{d.style.opacity=0;return}}
  d.style.left=(x*ESC)+'px';d.style.top=(y*ESC)+'px';d.style.opacity=q<0?cl((q+.5)/.3):1-cl(q/.7);d.style.transform=`scale(${{q<0?1.3-.3*cl((q+.5)/.5):1+q*1.2}})`}}
window.quadro=t=>{{
  $('bg').style.background=`radial-gradient(800px 700px at ${{70+10*Math.sin(t*.4)}}% ${{10+6*Math.cos(t*.5)}}%,rgba(0,229,255,.20),transparent 60%),radial-gradient(800px 700px at ${{15+8*Math.cos(t*.35)}}% ${{90-6*Math.sin(t*.45)}}%,rgba(166,255,59,.14),transparent 60%),#06080d`;
  let cam=`scale(${{1+.01*Math.sin(t*.7)}})`;
  leg('l1',t,.3,3.6);leg('l2',t,3.7,7.8);leg('l3',t,8.4,11.0);leg('l4',t,11.2,15.4);
  // ---- celular: entra, busca, abre o produto, rola até o termômetro e o gráfico ----
  const F=$('fone');let fy=(1-spring((t-.4)/.9))*1500, fop=1, fz=1, fox=50, foy=50, fblur=0;
  if(t>25.6)fy=ease((t-25.6)/.6)*1700;
  if(t>15.6&&t<21.6){{fop=1-.8*cl((t-15.6)/.4)+.8*cl((t-21.2)/.4);fblur=8*(1-cl((t-21.2)/.4))*cl((t-15.6)/.4)}}
  // zoom no gráfico
  const kz=ease((t-13.4)/1.0)*(1-ease((t-15.4)/.4));fz=1+.55*kz;
  fox=(FX+ALVO[0]*ESC-(FX-18))/({FW}+36)*100;foy=(FY+ALVO[1]*ESC-(FY-18))/({FH}+36)*100;
  F.style.transformOrigin=`${{fox}}% ${{foy}}%`;F.style.transform=`translateY(${{fy}}px) scale(${{fz}})`;F.style.opacity=fop;F.style.filter=fblur?`blur(${{fblur}}px)`:'none';
  // telas
  const kb=Math.min(NB,Math.max(0,Math.floor((t-4.4)/(2.2/NB))+1));
  for(let k=1;k<=NB;k++)$('i_b'+k).style.opacity=(t>=4.4&&t<8.2&&k===kb)?1:0;
  const kj=ease((t-7.8)/.6);$('i_fundo').style.opacity=t>7.8?cl((t-7.8)/.3):0;
  let rol=0;if(t>11)rol=lerp(0,ROLTH,ease((t-11)/1.1));if(t>12.6)rol=lerp(ROLTH,ROLG,ease((t-12.6)/1.0));if(t>21.4)rol=lerp(ROLG,0,ease((t-21.4)/.9));
  const J=$('jan');J.style.opacity=t>7.8?1:0;J.style.top=((JTOP+(1-kj)*900-rol)*ESC)+'px';
  toque(t,4.0,BUSCA[0],BUSCA[1]);toque(t,7.5,ITEM[0],ITEM[1]);toque(t,23.6,BT[0]+BT[2]/2,JTOP+BT[1]+BT[3]/2);
  // anel no termômetro do site (12.2-13) e no botão da loja (22.4-25)
  const A=$('anel');let an=0,box=null;
  if(t>12.0&&t<13.2){{an=cl((t-12)/.25)*(1-cl((t-12.9)/.3));box=[TH[0],JTOP+TH[1]-ROLTH,TH[2],TH[3]]}}
  if(t>22.4&&t<25.4){{an=cl((t-22.4)/.25)*(1-cl((t-25.1)/.3));box=[BT[0],JTOP+BT[1]-rol,BT[2],BT[3]]}}
  A.style.opacity=an;if(box){{const pu=6+4*Math.sin(t*10);A.style.left=(box[0]*ESC-pu)+'px';A.style.top=(box[1]*ESC-pu)+'px';A.style.width=(box[2]*ESC+2*pu)+'px';A.style.height=(box[3]*ESC+2*pu)+'px'}}
  // etiquetas fora do celular
  const ch=$('c_hoje');ch.style.opacity=(t>8.8&&t<11.2)?1:0;ch.style.transform=`scale(${{spring((t-8.8)/.6)}}) rotate(-4deg)`;ch.style.top='640px';
  const cm=$('c_menor');cm.style.opacity=(t>14.0&&t<15.5)?1:0;cm.style.transform=`scale(${{spring((t-14)/.6)}}) rotate(-4deg)`;cm.style.top='300px';
  // ---- MUQUIRÔMETRO gigante (15.6-21.6): sobe até "Cilada" com o preço "de", explode, cai e solta moedas ----
  const tt=t-15.6,on=tt>=0&&tt<6;$('termo').style.opacity=on?Math.min(cl(tt/.3),1-cl((tt-5.6)/.4)):0;
  let amp=0;
  if(on){{let nv;if(tt<.5)nv=.1;else if(tt<1.6)nv=lerp(.1,1,ease((tt-.5)/1.1));else if(tt<1.9)nv=1;else nv=Math.max(.03,1-.88*spring((tt-1.9)/1.0));
    const yt=42+720*(1-nv);$('liqr').setAttribute('y',yt);$('liqr').setAttribute('height',900-yt);
    let w='M0 '+yt;for(let X=0;X<=300;X+=10)w+=` L${{X}} ${{yt+Math.sin(X/22+t*9)*6-6}}`;$('onda').setAttribute('d',w+` L300 ${{yt+10}} L0 ${{yt+10}}Z`);
    const fx=nv>.75?['Cilada!','{RD}']:nv>.5?['Segura a carteira','{AM}']:nv>.25?['Aprova','{CY}']:['Compra!','{LI}'];
    const L2=$('tlab');L2.textContent=fx[0];L2.style.color=fx[1];L2.style.textShadow=`0 0 30px ${{fx[1]}}`;L2.style.top=(yt-40)+'px';L2.style.fontSize=fx[0].length>10?'44px':'60px';
    const pr=Math.max({p["cur"]},{p["cur"]}+({de}-{p["cur"]})*((nv-.12)/.88));
    $('tpre').textContent=nv>.97?'"de" {de_txt}':'R$ '+pr.toFixed(2).replace('.',',');$('tpre').style.top=(yt+34)+'px';$('tpre').style.color=nv>.97?'{RD}':'#e8eef9';
    amp=nv>.6&&tt<1.9?(nv-.6)*40:0;
    $('tbox').style.transform=`translateY(${{(1-spring(tt/.7))*300}}px) translate(${{Math.sin(t*70)*amp}}px,${{Math.cos(t*55)*amp*.4}}px) rotate(${{Math.sin(t*60)*amp*.08}}deg)`;
    const tb=tt-1.8;$('flash').style.opacity=tb>0?Math.max(0,1-tb/.5):0;
    if(tb>0&&tb<.5){{const q=Math.sin(t*90)*22*(.5-tb)*2;cam=`translate(${{q}}px,${{-q*.6}}px)`}}
    document.querySelectorAll('.ex').forEach((e,i)=>{{if(tb<0||tb>1.3){{e.style.opacity=0;return}}
      const a=-PI/2+(i/28-.5)*PI*1.5,vv=700+(i*41%7)*110;e.style.opacity=1-tb/1.3;e.style.transform=`translate(${{440+Math.cos(a)*vv*tb}}px,${{460+Math.sin(a)*vv*tb+1400*tb*tb}}px) rotate(${{tb*700+i*30}}deg)`}});
    document.querySelectorAll('.moeda').forEach((e,i)=>{{const tm=tt-2.6-i*.07;if(tm<0||tm>1.6){{e.style.opacity=0;return}}
      const vx=(i%2?1:-1)*(120+(i*37%5)*70),vy=-1500-(i*53%4)*130;e.style.opacity=Math.min(1,(1.6-tm)/.3);
      e.style.transform=`translate(${{400+vx*tm}}px,${{1165+vy*tm+2300*tm*tm}}px) scaleX(${{Math.cos(tm*14+i)}})`}});
  }}
  // ---- FIRMEZA! (21.8-25.4) ----
  const V=$('ver');V.style.opacity=Math.min(cl((t-21.8)/.1),1-ease((t-25.2)/.3));
  document.querySelectorAll('.letra').forEach((s,i)=>{{const k=spring((t-21.85-i*.06)/.6);s.style.transform=`translateY(${{(1-k)*-260}}px) rotate(${{(1-k)*(i%2?20:-20)}}deg)`;s.style.opacity=cl((t-21.85-i*.06)/.1)}});
  // ---- final ----
  const fi=$('fim');fi.style.opacity=cl((t-26.2)/.3);fi.style.transform=`translateY(${{(1-spring((t-26.2)/.7))*80}}px)`;
  ['bt1','bt2'].forEach((id,i)=>$(id).style.transform=`scale(${{spring((t-26.9-i*.15)/.6)}})`);
  // ---- mascote: no canto, reagindo ----
  let x=-60,s=.9,o='desconfiado',b='desconfiado',bd=-20,be=20,lupa=1,pulo=0,anda=0;
  if(t<1.2){{x=lerp(-500,-60,ease(t/1.2));anda=1}}
  if(t>=3.7){{o='apresenta';b='apresenta';lupa=0;bd=-40+Math.sin(t*3)*8}}
  if(t>=8.4){{o='desconfiado';b='desconfiado';lupa=1;bd=-20}}
  if(t>=14.0){{o='surpreso';b='surpreso';lupa=0;bd=-45}}
  if(t>=15.6&&t<17.5){{o='bravo';b='bravo';bd=-40+Math.sin(t*18)*18}}
  if(t>=17.5){{o='comemora';b='comemora';be=-55+Math.sin(t*14)*12;bd=-55-Math.sin(t*14)*12;pulo=Math.abs(Math.sin((t-17.5)*5.5))*80*(t<25.6?1:0)}}
  if(t>=25.6){{const k=ease((t-25.6)/.8);x=lerp(-60,-40,k);s=lerp(.9,1.15,k);o='apresenta';b='apresenta';be=20;bd=-45+Math.sin(t*12)*20;pulo=0}}
  const passo=anda?Math.sin(t*14):0,bob=anda?Math.abs(Math.sin(t*14))*-16:Math.sin(t*4)*-6,resp=1+.025*Math.sin(t*4);
  const tre=amp?Math.sin(t*60)*amp*.3:0;
  cara((t%3.1)<.12&&o!=='comemora'?'':o,b);
  const lim=a=>Math.max(-62,Math.min(45,a));
  $('pe_e').style.transform=`rotate(${{passo*28}}deg)`;$('pe_d').style.transform=`rotate(${{-passo*28}}deg)`;
  $('br_e').style.transform=`rotate(${{-lim(be+passo*20)}}deg)`;$('br_d').style.transform=`rotate(${{lim(bd-passo*20)}}deg)`;
  $('fio').style.transform=`rotate(${{Math.sin(t*5)*10+passo*12}}deg)`;$('lupa').setAttribute('opacity',lupa);
  const topo=1700-463*s;$('masc').style.transform=`translate(${{x+tre}}px,${{topo+bob-pulo}}px) scale(${{s*resp}},${{s/resp}})`;
  let br=1;for(const gq of [.6,3.7,7.8,15.6,21.8,25.6]){{const q=t-gq;if(q>=0&&q<.3)br=[.15,1.3,.4,1.2,.7,1][Math.floor(q/.05)]}}
  $('cara').style.opacity=Math.min(br,1);$('cara').style.filter=br>1?'brightness(1.6)':'none';
  PT.forEach((q,i)=>{{const e=$('pt'+i),on2=t-21.9;if(on2<0||on2>2.6){{e.style.opacity=0;return}}
    e.style.opacity=1-on2/2.6;e.style.transform=`translate(${{540+Math.cos(q.a)*q.v*on2}}px,${{400+Math.sin(q.a)*q.v*on2+500*on2*on2}}px) rotate(${{q.r+on2*400}}deg)`}});
  $('cam').style.transform=cam;
}};
</script>'''


def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    dados = tg.carregar_dados()
    p, a = escolher_produto(dados)
    pasta = SAIDA / "site"
    shutil.rmtree(pasta, ignore_errors=True)
    pasta.mkdir()
    pos = capturar(p, pasta)
    arq = pasta / "reel.html"
    arq.write_text(pagina(p, a, pos, pasta), encoding="utf-8")
    so = [float(x) for x in (opcao("quadros") or "").split(",") if x]
    quadros = pasta / "q"
    quadros.mkdir()
    with sync_playwright() as pw:
        exe = "/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") and not os.environ.get("CI") else None
        b = pw.chromium.launch(executable_path=exe) if exe else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        erros = []
        pg.on("pageerror", lambda e: erros.append(str(e)))
        pg.goto(arq.as_uri())
        pg.wait_for_timeout(1500)
        tempos = so or [i / FPS for i in range(int(DUR * FPS))]
        for i, t in enumerate(tempos):
            pg.evaluate(f"quadro({t})")
            pg.screenshot(path=str(quadros / (f"s-{t}.jpg" if so else f"q{i:04d}.jpg")), type="jpeg", quality=90)
        b.close()
    if erros:
        print("erros na página:", erros[:3])
    if so:
        print("quadros de teste em", quadros)
        return
    saida = SAIDA / "Reel do site - para narrar.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(quadros / "q%04d.jpg"),
                    "-vf", "scale=1080:1920,setsar=1", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-crf", "20",
                    "-movflags", "+faststart", str(saida)], check=True)
    shutil.rmtree(quadros, ignore_errors=True)
    link = f"https://muquiranatech.com.br/?p={p['id']}&o=instagram"
    roteiro = roteiro_voz(p, a, de=p.get("full"), termo=pos["termo"])
    (SAIDA / "roteiro.txt").write_text(roteiro, encoding="utf-8")
    print(saida, "|", p["n"][:60], "|", link)
    if "--enviar" in sys.argv:
        import requests
        api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
        with open(saida, "rb") as f:
            requests.post(api + "sendVideo", data={"chat_id": os.environ["TELEGRAM_DONO"], "supports_streaming": "true",
                          "width": 1080, "height": 1920, "duration": int(DUR),  # sem isso o Telegram mostrou achatado (13/12)
                          "caption": "🎬 " + next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--rotulo=")), "Reel do site")
                          + "\nNarre por cima (roteiro abaixo) ou use uma música em alta. As legendas vêm a seguir."},
                          files={"video": (saida.name, f, "video/mp4")}, timeout=180).raise_for_status()
        nome = p["n"].split(",")[0][:70]
        base = (f"🔍 Essa promoção é de verdade? Conferi no Muquirana: {nome} por {tg.reais(p['cur'])}"
                f" na {LOJA.get(p['st'], p['st'].title())}.")
        insta = (base + f"\n\nVeja o histórico: https://muquiranatech.com.br/?p={p['id']}&o=instagram\n🔔 Ofertas todo dia no Telegram "
                 "(link na bio)\n\n#promocao #tecnologia #ofertas #muquiranatech")
        tiktok = base + "\n\n🔗 Link na bio\n\n#promoção #tecnologia #ofertas #muquiranatech #fyp"
        for t in (roteiro, "📸 INSTAGRAM\n\n" + insta, "🎵 TIKTOK\n\n" + tiktok):
            requests.post(api + "sendMessage", json={"chat_id": os.environ["TELEGRAM_DONO"], "text": t,
                          "link_preview_options": {"is_disabled": True}}, timeout=60).raise_for_status()
        print("enviado ao dono")


LOJA = {"kabum": "KaBuM!", "amazon": "Amazon", "aliexpress": "AliExpress", "shopee": "Shopee", "samsung": "Samsung",
        "lenovo": "Lenovo", "motorola": "Motorola", "xiaomi": "Xiaomi", "kalunga": "Kalunga", "pcyes": "PCYes", "concordia": "Concórdia"}


def roteiro_voz(p, a, de, termo):
    nome = p["n"].split(",")[0]
    de_txt = f"o preço de “de {tg.reais(de)}”" if de else "o preço antigo"
    return (f"🎙️ ROTEIRO (fale no seu jeito, é só um guia)\n\n"
            f"0s – “Essa promoção é de verdade? Bora conferir.”\n"
            f"4s – “Eu jogo no Muquirana… {termo}…”\n"
            f"8s – “Tá {tg.reais(p['cur'])} hoje na {LOJA.get(p['st'], p['st'].title())}.”\n"
            f"11s – “Mas o que importa é o histórico…”\n"
            f"14s – “Olha: é o menor preço que ele já teve.”\n"
            f"16s – “Se fosse pelo {de_txt}, era cilada…”\n"
            f"18s – “…mas pelo histórico, é compra!”\n"
            f"22s – “Firmeza! Promoção de verdade.”\n"
            f"26s – “Antes de comprar, confere no Muquirana. Link na bio.”\n\n"
            f"Produto: {nome}\nLink: https://muquiranatech.com.br/?p={p['id']}&o=instagram")


if __name__ == "__main__":
    main()
