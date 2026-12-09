"""Reel explicativo (1080x1920, ~30 s, sem som): como funciona o Muquirômetro e como o Muquirana descobre Fraude × Firmeza.

Uso: .venv/Scripts/python marca/reel_explica.py <pasta de saída> [--enviar]
Gráficos ilustrativos (marcados como "exemplo"); as regras são as do site (CLAUDE.md / como-funciona.html).
"""
import os
import pathlib
import shutil
import subprocess
import sys

from playwright.sync_api import sync_playwright
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import icones  # noqa: E402  (ícones neon no lugar de emojis)

SAIDA = pathlib.Path([x for x in sys.argv[1:] if not x.startswith("--")][0])
FPS, DUR = 24, 30.0

PAG = """<!doctype html><meta charset="utf-8"><style>
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1920px;overflow:hidden;background:#06080d;color:#e8eef9;font-family:Inter,Segoe UI,system-ui,sans-serif;
background-image:radial-gradient(900px 700px at 100% 0%,rgba(0,229,255,.18),transparent 60%),radial-gradient(900px 700px at 0% 100%,rgba(166,255,59,.10),transparent 60%)}
.marca{position:absolute;left:80px;top:250px;font:800 48px Inter,Segoe UI,system-ui,sans-serif}.marca b{color:#00e5ff}
.c{position:absolute;left:80px;right:80px;opacity:0}
h1{font:900 118px/1.02 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-3px}h2{font:900 86px/1.05 Inter,Segoe UI,system-ui,sans-serif;letter-spacing:-2px}
p{font:600 52px/1.35 Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8}.ex{font:600 34px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;color:#5d6a85}
.faixa{display:flex;align-items:center;gap:30px;font:800 50px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;margin:26px 0;opacity:.35;transition:none}
.faixa i{width:44px;height:44px;border-radius:12px;display:block}.faixa small{font:600 36px Inter,Segoe UI,system-ui,sans-serif;color:#b7c2d8}
svg text{font-family:Inter,Segoe UI,system-ui,sans-serif}
</style>
<div class="marca">Muquirana<b>Tech</b></div>

<div class="c" id="s1" style="top:600px"><h1 style="font-size:100px">Essa promoção é<br><span style="color:#a6ff3b">de verdade</span>?<br>@@FRAUDE@@</h1>
<p style="margin-top:50px">Veja como o Muquirana descobre em segundos.</p></div>

<div class="c" id="s2" style="top:450px"><h2>1. O <span style="color:#00e5ff">Muquirômetro</span></h2>
<p style="margin:20px 0 40px">Compara o preço de hoje com o <b style="color:#fff">menor preço que o produto já teve</b>:</p>
<div class="faixa" id="f0"><i style="background:#a6ff3b"></i><span style="color:#a6ff3b">ATÉ O MUQUIRANA COMPRA</span></div><div class="ex" style="margin:-18px 0 0 74px">até 2% acima do menor preço</div>
<div class="faixa" id="f1"><i style="background:#00e5ff"></i><span style="color:#00e5ff">MUQUIRANA APROVA</span></div><div class="ex" style="margin:-18px 0 0 74px">até 10% acima</div>
<div class="faixa" id="f2"><i style="background:#ffb020"></i><span style="color:#ffb020">SEGURA A CARTEIRA</span></div><div class="ex" style="margin:-18px 0 0 74px">até 30% acima</div>
<div class="faixa" id="f3"><i style="background:#ff4d6d"></i><span style="color:#ff4d6d">CILADA!</span></div><div class="ex" style="margin:-18px 0 0 74px">mais de 30% acima</div></div>

<div class="c" id="s3" style="top:430px"><h2>2. A <span style="color:#ff4d6d">Fraude</span></h2>
<p style="margin:20px 0 30px">A loja <b style="color:#fff">sobe o preço antes</b> e depois “baixa” com um descontão.</p>
<svg width="920" height="520" viewBox="0 0 920 520">
 <line x1="0" x2="920" y1="330" y2="330" stroke="#8b98b2" stroke-width="4" stroke-dasharray="14 12"/><text x="10" y="315" fill="#8b98b2" font-size="34">preço normal</text>
 <path id="lf" d="M20 330 L260 330 L360 120 L560 110 L660 330 L900 330" fill="none" stroke="#ff4d6d" stroke-width="12" stroke-linejoin="round" stroke-linecap="round"/>
 <text id="tf1" x="400" y="80" fill="#ff4d6d" font-size="40" font-weight="800" opacity="0">sobe antes…</text>
 <text id="tf2" x="905" y="410" text-anchor="end" fill="#ff4d6d" font-size="44" font-weight="900" opacity="0">“−30% OFF!”</text></svg>
<div class="ex">exemplo</div>
<h2 id="vf" style="color:#ff4d6d;margin-top:30px;opacity:0;text-shadow:0 0 60px #ff4d6d">= FRAUDE: é só o preço normal</h2></div>

<div class="c" id="s4" style="top:430px"><h2>3. A <span style="color:#a6ff3b">Firmeza</span></h2>
<p style="margin:20px 0 30px">O preço estava estável e caiu <b style="color:#fff">8% ou mais abaixo do normal</b>.</p>
<svg width="920" height="520" viewBox="0 0 920 520">
 <line x1="0" x2="920" y1="200" y2="200" stroke="#8b98b2" stroke-width="4" stroke-dasharray="14 12"/><text x="10" y="185" fill="#8b98b2" font-size="34">preço normal</text>
 <path id="lg" d="M20 205 L200 195 L380 210 L560 198 L660 400 L900 400" fill="none" stroke="#a6ff3b" stroke-width="12" stroke-linejoin="round" stroke-linecap="round"/>
 <text id="tg1" x="905" y="470" text-anchor="end" fill="#a6ff3b" font-size="44" font-weight="900" opacity="0">desconto real ✓</text></svg>
<div class="ex">exemplo</div>
<h2 id="vg" style="color:#a6ff3b;margin-top:30px;opacity:0;text-shadow:0 0 60px #a6ff3b">= FIRMEZA: pode comprar!</h2></div>

<div class="c" id="s5" style="top:560px;text-align:center"><h1>Antes de gastar,<br>pergunta pro<br><span style="color:#00e5ff">Muquirana</span> @@ETIQUETA@@</h1>
<p style="margin-top:50px">Histórico de qualquer produto em<br><b style="color:#fff">muquiranatech.com.br</b></p>
<p style="margin-top:30px">Ofertas todo dia no <b style="color:#2aabee">Telegram</b><br>(link na bio)</p></div>
<script>
const cenas=[['s1',0,3.5],['s2',3.5,12],['s3',12,19.5],['s4',19.5,26],['s5',26,30]];
const prep=id=>{const l=document.getElementById(id),T=l.getTotalLength();l.style.strokeDasharray=T;return[l,T]};
const [LF,TF]=prep('lf'),[LG,TG]=prep('lg');
const lim=(x)=>Math.max(0,Math.min(1,x)),op=(id,v)=>document.getElementById(id).style.opacity=v;
window.quadro=t=>{
  for(const[id,a,b] of cenas){const k=Math.min(1,(t-a)/.4,(b-t)/.4);const el=document.getElementById(id);
    el.style.opacity=Math.max(0,k);el.style.transform=`translateY(${(1-lim((t-a)/.4))*40}px)`}
  // faixas do termômetro acendem uma por uma
  for(let i=0;i<4;i++){const ok=t>=4.5+i*1.6;const f=document.getElementById('f'+i);f.style.opacity=ok?1:.3;f.style.transform=`scale(${ok&&t<5.3+i*1.6?1.06:1})`;f.style.transformOrigin='left'}
  const f=lim((t-13)/3.2);LF.style.strokeDashoffset=TF*(1-f);op('tf1',t>14.2?1:0);op('tf2',t>15.8?1:0);op('vf',t>16.8?1:0);
  const g=lim((t-20.5)/3);LG.style.strokeDashoffset=TG*(1-g);op('tg1',t>23.2?1:0);op('vg',t>23.8?1:0);
};
</script>"""
PAG = PAG.replace("@@FRAUDE@@", icones.inline("fraude")).replace("@@ETIQUETA@@", icones.inline("etiqueta"))

LEGENDA = ("🤔 Como saber se a promoção é de verdade?\n\n"
           "🌡️ O Muquirômetro compara o preço de hoje com o menor preço que o produto já teve: "
           "Até o Muquirana compra, Muquirana aprova, Segura a carteira ou Cilada!\n"
           "🔴 FRAUDE: a loja sobe o preço antes e depois \"baixa\" com um descontão que é só o preço normal.\n"
           "🟢 FIRMEZA: o preço estava estável e caiu 8% ou mais abaixo do normal. Desconto real!\n\n"
           "🔎 Veja o histórico de qualquer produto: muquiranatech.com.br\n🔔 Ofertas conferidas todo dia no Telegram (link na bio)\n\n"
           "#promocao #blackfraude #tecnologia #economia #muquiranatech")


def ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def main():
    SAIDA.mkdir(parents=True, exist_ok=True)
    q = SAIDA / "_quadros"
    shutil.rmtree(q, ignore_errors=True)
    q.mkdir()
    arq = SAIDA / "_explica.html"
    arq.write_text(PAG, encoding="utf-8")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(arq.as_uri())
        pg.wait_for_timeout(1500)
        for i in range(int(DUR * FPS)):
            pg.evaluate(f"quadro({i / FPS})")
            pg.screenshot(path=str(q / f"q{i:04d}.png"))
        b.close()
    saida = SAIDA / "reel-como-funciona.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(q / "q%04d.png"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", str(saida)], check=True)
    shutil.rmtree(q, ignore_errors=True)
    arq.unlink()
    (SAIDA / "reel-como-funciona-legenda.txt").write_text(LEGENDA, encoding="utf-8")
    print(saida)
    if "--enviar" in sys.argv:
        import requests
        api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
        with open(saida, "rb") as f:
            requests.post(api + "sendVideo", data={"chat_id": os.environ["TELEGRAM_DONO"], "supports_streaming": "true",
                                                   "caption": "🎬 Reel explicativo (serve para Reel e Story). Legenda na próxima mensagem."},
                          files={"video": (saida.name, f, "video/mp4")}, timeout=180).raise_for_status()
        requests.post(api + "sendMessage", json={"chat_id": os.environ["TELEGRAM_DONO"], "text": LEGENDA}, timeout=60).raise_for_status()


if __name__ == "__main__":
    main()
