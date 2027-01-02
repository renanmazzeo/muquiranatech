"""Páginas para o Google: uma por produto e uma por categoria, geradas a partir do data.js NA PUBLICAÇÃO do site
(comando de build do Cloudflare Pages), sem ir para o repositório e sem gastar publicação extra.

  python3 collector/paginas.py            gera produto/<slug>/index.html, categoria/<cat>/index.html,
                                          api/n/<xx>.json (nomes para o robô de alertas) e sitemap.xml
  python3 collector/paginas.py --amostra  gera só 3 produtos e 1 categoria (para conferir o visual)

As contas são as mesmas do site (Muquirômetro pelo menor preço já visto; menos de 30 dias de histórico = "de olho").
O link da loja é o mesmo do "Ver na loja" (comissão nas parceiras). Cada página aponta para a versão interativa
(`/?p=loja:código`) e o Google entende o preço pelo JSON-LD (schema.org/Product).

Google (02/01/2027, depois da queda de 08/12: páginas guardadas, mas quase nunca mostradas):
- `indexar(p)`: o Google só é convidado a guardar produto com 30+ dias de histórico, sem acessório genérico e de
  R$ 30+ (jogos de qualquer preço). O resto tem página, mas com "noindex" e fora do sitemap.
- Produto que saiu do site (sem preço conferido há 36 h) continua com página por 90 dias, "fora de venda", com o
  último preço e o histórico (`fora_de_venda()`, lido do banco na publicação). Antes, o endereço abria a página
  inicial com status 200 e o Google via ~1.800 cópias dela. Sem histórico (menos de 7 dias) ou mais velho que
  90 dias: erro 404 de verdade (o `404.html` da raiz desliga o "modo SPA" do Cloudflare Pages).
"""
import datetime as dt
import hashlib
import html
import json
import os
import re
import sqlite3
import statistics
import sys
import unicodedata
import urllib.parse
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "collector"))
import telegram_ofertas as tg  # noqa: E402

SITE = "https://muquiranatech.com.br"
CATS = {"console": "Consoles", "game": "Jogos", "celular": "Celulares", "tv": "TVs", "audio": "Áudio",
        "monitor": "Monitores", "perif": "Periféricos", "notebook": "Notebooks e PCs", "gpu": "Placas de vídeo",
        "cpu": "Processadores", "mobo": "Placas-mãe", "ram": "Memória RAM", "ssd": "Armazenamento", "fonte": "Fontes",
        "gab": "Gabinetes e coolers", "tablet": "Tablets e e-readers", "wear": "Smartwatches", "rede": "Redes e energia",
        "imp3d": "Impressão 3D", "casa": "Casa inteligente"}
FAIXAS = [(0.02, "Até o Muquirana compra", "#a6ff3b", "Está no menor preço já visto (ou a até 2% dele)."),
          (0.10, "Muquirana aprova", "#00e5ff", "Está a até 10% do menor preço já visto."),
          (0.30, "Segura a carteira", "#ffb020", "Já esteve bem mais barato: se puder, espere."),
          (9e9, "Cilada!", "#ff4d6d", "Está mais de 30% acima do menor preço já visto.")]
e = html.escape
FORA_DIAS = 90       # produto que saiu do site mantém a página por este tempo
FORA_MIN_HIST = 7    # ...se tiver pelo menos este tanto de dias de preço para mostrar
MAX_PAGINAS = 18000  # o Cloudflare grátis aceita 20 mil arquivos por publicação


def slug(t):
    """Igual ao slug() do index.html (o botão Compartilhar monta o mesmo endereço): tira acentos e troca o resto por "-"."""
    t = "".join(c for c in unicodedata.normalize("NFD", t) if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")[:80].strip("-")


def url_produto(p):
    st, cod = p["id"].split(":", 1)
    return f"/produto/{slug(p['n'])}-{st}-{slug(cod)}/"


def reais(v):
    return tg.reais(v)


def dbr(d):
    return dt.date.fromisoformat(d[:10]).strftime("%d/%m/%Y")


def veredito(p):
    h = p["hist"]
    menor_v, menor_d = min(((v, d) for d, v in h), key=lambda x: (x[0], x[1]))
    dias = (dt.date.today() - dt.date.fromisoformat(h[0][0])).days
    up = p["cur"] / menor_v - 1
    if dias < 30:
        return {"nome": "Muquirana de olho", "cor": "#8b98b2", "txt": f"Acompanhamos este preço há {dias} dias: o veredito sai com 30 dias de histórico.",
                "menor": menor_v, "menor_d": menor_d, "up": up, "dias": dias}
    for teto, nome, cor, txt in FAIXAS:
        if up <= teto:
            return {"nome": nome, "cor": cor, "txt": txt, "menor": menor_v, "menor_d": menor_d, "up": up, "dias": dias}


def indexar(p):
    """O Google deve guardar esta página? Só as que têm valor de verdade para quem busca: 30+ dias de histórico (o
    veredito já sai), sem acessório genérico (cabo, capa, pen drive...) e de R$ 30 ou mais (jogos de qualquer preço)."""
    fim = dt.date.fromisoformat(p["hist"][-1][0]) if p.get("fora") else dt.date.today()  # fora de venda: até o último preço
    dias = (fim - dt.date.fromisoformat(p["hist"][0][0])).days
    if dias < 30 or p["cat"] not in CATS:
        return False
    if tg.ACESSORIO.search(tg._norm(p["n"])[:60]):
        return False
    return p["cat"] == "game" or p["cur"] >= 30


def fora_de_venda(vivos, banco=None):
    """Produtos que saíram do site nos últimos FORA_DIAS dias e têm histórico para mostrar (lidos do banco)."""
    banco = Path(banco or os.environ.get("MUQ_DB") or RAIZ / "data" / "muquirana.db")
    if not banco.exists():
        print("  (sem o banco: nenhuma página de produto fora de venda)")
        return []
    limite = (dt.date.today() - dt.timedelta(days=FORA_DIAS)).isoformat()
    c = sqlite3.connect(f"file:{banco.as_posix()}?mode=ro", uri=True)
    prods = {r[0]: {"id": r[0], "st": r[1], "n": r[2], "cat": r[3], "url": r[4], "img": r[5], "at": r[6] or r[7],
                    "visto": r[7], "fora": True}
             for r in c.execute("select id,store,name,cat,url,img,checked_at,last_seen from products where last_seen>=?",
                                (limite,)) if r[0] not in vivos}
    dias = {}
    for pid, day, price in c.execute("select product_id, day, price from prices where source='live' order by day"):
        if pid in prods:
            d = dias.setdefault(pid, {})
            d[day] = min(price, d.get(day, price))
    c.close()
    out = []
    for pid, p in prods.items():
        h = sorted(dias.get(pid, {}).items())
        if len(h) < 2 or (dt.date.fromisoformat(h[-1][0]) - dt.date.fromisoformat(h[0][0])).days < FORA_MIN_HIST:
            continue
        p["hist"], p["cur"] = [[d, v] for d, v in h], h[-1][1]
        out.append(p)
    return sorted(out, key=lambda p: p["visto"], reverse=True)  # os mais recentes primeiro (se passar do limite)


def grafico(h):
    """SVG simples do histórico (um ponto por dia)."""
    pts = [(dt.date.fromisoformat(d).toordinal(), v) for d, v in h]
    if len(pts) < 2:
        return ""
    x0, x1 = pts[0][0], pts[-1][0]
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    lo, hi = lo * 0.97, hi * 1.03 if hi > lo else lo * 1.1
    W, H = 720, 220
    X = lambda x: 40 + (x - x0) / max(1, x1 - x0) * (W - 50)  # noqa: E731
    Y = lambda v: H - 25 - (v - lo) / (hi - lo) * (H - 45)  # noqa: E731
    d = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f} {Y(v):.1f}" for i, (x, v) in enumerate(pts))
    ultimo = pts[-1]
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Gráfico do histórico de preço">'
            f'<text x="4" y="{Y(hi / 1.03) + 4:.0f}" class="ax">{reais(hi / 1.03)}</text>'
            f'<text x="4" y="{Y(lo / 0.97) + 4:.0f}" class="ax">{reais(lo / 0.97)}</text>'
            f'<path d="{d}" fill="none" stroke="#00e5ff" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<circle cx="{X(ultimo[0]):.1f}" cy="{Y(ultimo[1]):.1f}" r="5" fill="#a6ff3b"/>'
            f'<text x="40" y="{H - 4}" class="ax">{dbr(h[0][0])}</text><text x="{W - 10}" y="{H - 4}" class="ax" text-anchor="end">hoje</text></svg>')


def meses(h):
    """Menor preço de cada mês (do mais recente para o mais antigo), até 12 meses."""
    por = {}
    for d, v in h:
        k = d[:7]
        por[k] = min(por.get(k, v), v)
    nomes = "jan fev mar abr mai jun jul ago set out nov dez".split()
    return [(f"{nomes[int(k[5:]) - 1]}/{k[:4]}", v) for k, v in sorted(por.items(), reverse=True)[:12]]


CSS = """@font-face{font-family:Inter;font-style:normal;font-weight:100 900;font-display:swap;src:url(/fontes/inter.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}@font-face{font-family:'JetBrains Mono';font-style:normal;font-weight:100 800;font-display:swap;src:url(/fontes/jetbrains-mono.woff2) format('woff2');unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
*{box-sizing:border-box;margin:0;padding:0}body{background:#06080d;color:#e8eef9;font:16px/1.5 Inter,Segoe UI,system-ui,sans-serif}
a{color:#00e5ff}.w{max-width:880px;margin:0 auto;padding:0 18px}header{border-bottom:1px solid #1c2538;padding:14px 0;margin-bottom:22px}
.lg{color:#e8eef9;text-decoration:none;font-weight:800;font-size:21px}.lg b{color:#00e5ff}nav.bc{font-size:13px;color:#8b98b2;margin-bottom:10px}
nav.bc a{color:#8b98b2}h1{font-size:26px;line-height:1.25;margin-bottom:14px}.box{background:#0d1320;border:1px solid #1c2538;border-radius:16px;padding:18px;margin:14px 0}
.pr{display:flex;flex-wrap:wrap;gap:16px;align-items:center;justify-content:space-between}.v{font:800 36px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace}
.de{color:#5d6a85;text-decoration:line-through;font-size:14px}.sm{color:#8b98b2;font-size:13.5px}.bt{display:block;text-align:center;text-decoration:none;font-weight:800;border-radius:12px;padding:13px 18px}
.go{background:linear-gradient(90deg,#a6ff3b,#4dffb8);color:#04140a}.tg{background:linear-gradient(90deg,#2aabee,#1e88d0);color:#fff;margin-top:8px}
.sel{display:inline-block;font:800 13px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace;border:2px solid var(--c);color:var(--c);border-radius:999px;padding:5px 14px}
svg{width:100%;height:auto}.ax{fill:#5d6a85;font:11px JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace}table{width:100%;border-collapse:collapse;font-size:14.5px}
td{padding:7px 4px;border-top:1px solid #1c2538}td:last-child{text-align:right;font-family:JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace}
.lst a{display:flex;gap:12px;align-items:center;text-decoration:none;color:#e8eef9;padding:10px 0;border-top:1px solid #1c2538}
.lst img{width:56px;height:56px;object-fit:contain;background:#fff;border-radius:10px;flex:none}.lst b{font-family:JetBrains Mono,ui-monospace,Cascadia Code,Consolas,monospace}
footer{color:#5d6a85;font-size:12.5px;padding:30px 0}h2{font-size:18px;margin:22px 0 8px}"""


def pagina(titulo, desc, canonico, corpo, extra_head="", imagem=None, guardar=True):
    robo = "" if guardar else '<meta name="robots" content="noindex,follow">'
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">{robo}
<title>{e(titulo)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{SITE}{canonico}">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(desc)}"><meta property="og:image" content="{e(imagem or SITE + '/og.png')}"><meta property="og:url" content="{SITE}{canonico}">
<link rel="icon" type="image/svg+xml" href="/favicon.svg"><style>{CSS}</style>{extra_head}</head><body>
<header><div class="w"><a class="lg" href="/">Muquirana<b>Tech</b></a></div></header><main class="w">{corpo}</main>
<footer class="w">Preços conferidos pelo MuquiranaTech nas páginas das lojas; podem mudar a qualquer momento. Alguns links são de
afiliado: a loja paga uma pequena comissão, sem custo extra para você. Como Associado da Amazon, o MuquiranaTech ganha com
compras qualificadas. <a href="/como-funciona">Como funciona</a> · <a href="/privacidade">Privacidade</a></footer></body></html>"""


def preco_curto(v):
    """R$ 2.199 (sem centavos acima de R$ 100) para caber no título do Google."""
    return reais(v).replace(",00", "") if v >= 100 else reais(v)


def textos_google(p, loja, v):
    """Título e descrição do resultado no Google: o formato ANTIGO, estável (voltou em 13/12).
    O teste de 08/12 ("<nome curto> por R$ X: já foi R$ Y") derrubou as impressões ~90% em 3 dias: o nome cortado em
    ~32 letras perdia as palavras e códigos de modelo que as pessoas buscam, e o preço trocava o título a cada coleta.
    Regra: título sem preço (não muda a cada coleta) e com o nome até ~48 letras; o preço fica só na descrição."""
    nome = re.sub(r"^\[[^\]]*\]\s*", "", p["n"])  # tira "[Produto no Brasil]" do AliExpress
    if len(nome) > 48:
        pal = nome[:48].rsplit(" ", 1)[0].split()
        while len(pal) > 2 and pal[-1].lower() in {"para", "de", "da", "do", "com", "e", "em", "-", "–", "|", "/"}:
            pal.pop()
        nome = " ".join(pal).rstrip(",-–")
    titulo = f"{nome}: menor preço e histórico na {loja['nome']} | MuquiranaTech"
    desc = (f"Hoje {reais(p['cur'])} na {loja['nome']}. Menor preço já visto: {reais(v['menor'])} ({dbr(v['menor_d'])}). "
            f"Veja o gráfico do histórico e se vale comprar agora.")
    return titulo, desc


def pagina_produto(p, lojas, irmaos):
    loja = lojas.get(p["st"], {"nome": p["st"], "afil": False})
    v = veredito(p)
    link = tg.via_contador(tg.link_loja(p, loja).replace("mdasc=telegram", "mdasc=google").replace("clickref=telegram", "clickref=google"), p, "google")
    cat = CATS.get(p["cat"], "")
    titulo, desc = textos_google(p, loja, v)
    parc = ""
    if p.get("parc"):
        c = p["parc"]
        parc = f"<div class='sm'>ou {c['n']}x de {reais(c['v'])} {'com' if c.get('juros') else 'sem'} juros no cartão</div>"
    fim = ""
    if p.get("ends"):
        fim = f"<div class='sm' style='color:#ffb020'>⏱ oferta até {dt.datetime.fromtimestamp(p['ends'], dt.timezone(dt.timedelta(hours=-3))):%d/%m às %Hh%M}</div>"
    de = f"<div class='de'>{reais(p['full'])}</div>" if p.get("full") and p["full"] > p["cur"] * 1.005 else ""
    st, cod = p["id"].split(":", 1)
    alerta = f"https://t.me/MuquiranaTechBot?start=a_{st}_{cod}_{round(p['cur'] * 100)}"
    tabela = "".join(f"<tr><td>{m}</td><td>{reais(val)}</td></tr>" for m, val in meses(p["hist"]))
    outros = "".join(f"<a href='{url_produto(o)}'><img src='{e(o.get('img') or '')}' alt='' loading='lazy'>"
                     f"<span>{e(o['n'][:80])}<br><b>{reais(o['cur'])}</b></span></a>" for o in irmaos)
    if p.get("fora"):
        return pagina_fora(p, loja, link, cat, tabela, outros)
    ld = {"@context": "https://schema.org", "@type": "Product", "name": p["n"], "image": p.get("img"),
          "offers": {"@type": "Offer", "price": f"{p['cur']:.2f}", "priceCurrency": "BRL", "availability": "https://schema.org/InStock",
                     "url": p["url"], "seller": {"@type": "Organization", "name": loja["nome"]}}}
    corpo = f"""<nav class="bc"><a href="/">Início</a> › <a href="/categoria/{p['cat']}/">{e(cat)}</a></nav>
<h1>{e(p['n'])}</h1>
<div class="box pr"><div><div class="v">{reais(p['cur'])}</div>{de}{parc}{fim}<div class="sm">{'preço cheio (no Pix pode sair mais barato)' if p['st'] == 'shopee' else 'à vista'} na <b>{e(loja['nome'])}</b> ·
conferido em {dbr(p['at'])}</div></div><div style="min-width:240px;flex:1;max-width:330px">
<a class="bt go" href="{e(link)}" rel="nofollow sponsored noopener" target="_blank">Ver na {e(loja['nome'])} →</a>
<a class="bt tg" href="{alerta}" rel="nofollow noopener" target="_blank">✈ Me avise quando baixar</a></div></div>
<div class="box"><span class="sel" style="--c:{v['cor']}">{e(v['nome']).upper()}</span>
<p style="margin-top:10px">{e(v['txt'])} Menor preço já visto: <b>{reais(v['menor'])}</b> em {dbr(v['menor_d'])}{'' if v['up'] <= 0.005 else f" (hoje está {round(v['up'] * 100)}% acima)"}.</p></div>
<h2>Histórico de preço</h2><div class="box">{grafico(p['hist'])}
<p class="sm" style="margin-top:8px"><a rel="nofollow" href="/?p={urllib.parse.quote(p['id'], safe=':')}">Ver o gráfico interativo e comparar com outras lojas →</a></p></div>
<h2>Menor preço de cada mês</h2><div class="box"><table>{tabela}</table></div>
{f'<h2>Mais {e(cat.lower())} no MuquiranaTech</h2><div class="box lst">{outros}</div>' if outros else ''}"""
    return pagina(titulo, desc, url_produto(p), corpo,
                  f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>', p.get("img"),
                  guardar=indexar(p))


def pagina_fora(p, loja, link, cat, tabela, outros):
    """Produto que saiu do site: sem preço de hoje e sem veredito, só o último preço visto, a data e o histórico."""
    menor_v, menor_d = min(((v, d) for d, v in p["hist"]), key=lambda x: (x[0], x[1]))
    nome = re.sub(r"^\[[^\]]*\]\s*", "", p["n"])
    if len(nome) > 48:
        nome = nome[:48].rsplit(" ", 1)[0].rstrip(",-–")
    titulo = f"{nome}: histórico de preço na {loja['nome']} | MuquiranaTech"
    desc = (f"Fora de venda desde {dbr(p['visto'])}. Último preço visto: {reais(p['cur'])}. Menor preço já visto: "
            f"{reais(menor_v)} ({dbr(menor_d)}). Veja o histórico e opções parecidas à venda hoje.")
    corpo = f"""<nav class="bc"><a href="/">Início</a> › <a href="/categoria/{p['cat']}/">{e(cat or 'Produtos')}</a></nav>
<h1>{e(p['n'])}</h1>
<div class="box"><span class="sel" style="--c:#8b98b2">FORA DE VENDA NO MUQUIRANATECH</span>
<p style="margin-top:10px">Não encontramos este produto à venda na <b>{e(loja['nome'])}</b> desde {dbr(p['visto'])}
(esgotado ou fora da loja). Por isso ele saiu da nossa lista: só mostramos preço que acabamos de conferir.</p>
<p class="sm" style="margin-top:8px">Último preço visto: <b>{reais(p['cur'])}</b> · menor preço já visto: <b>{reais(menor_v)}</b> em {dbr(menor_d)}</p>
<div style="max-width:330px;margin-top:12px"><a class="bt go" href="{e(link)}" rel="nofollow sponsored noopener" target="_blank">Ver se voltou na {e(loja['nome'])} →</a></div></div>
{f'<h2>{e(cat)} à venda hoje</h2><div class="box lst">{outros}</div>' if outros else ''}
<h2>Histórico de preço</h2><div class="box">{grafico(p['hist']).replace('>hoje<', '>' + dbr(p['hist'][-1][0]) + '<')}</div>
<h2>Menor preço de cada mês</h2><div class="box"><table>{tabela}</table></div>"""
    return pagina(titulo, desc, url_produto(p), corpo, imagem=p.get("img"), guardar=indexar(p))


def nota(p):
    """Para ordenar a categoria: melhor veredito primeiro, depois o maior desconto sobre a mediana."""
    v = veredito(p)
    med = statistics.median(x for _, x in p["hist"])
    return (0 if v["nome"] == "Até o Muquirana compra" else 1 if v["nome"] == "Muquirana aprova" else 2, p["cur"] / med)


def pagina_categoria(cat, prods):
    nome = CATS[cat]
    melhores = sorted(prods, key=nota)[:60]
    itens = "".join(f"<a href='{url_produto(p)}'><img src='{e(p.get('img') or '')}' alt='' loading='lazy'>"
                    f"<span>{e(p['n'][:90])}<br><b>{reais(p['cur'])}</b> <small style='color:{veredito(p)['cor']}'>"
                    f"{e(veredito(p)['nome'])}</small></span></a>" for p in melhores)
    titulo = f"{nome} em oferta hoje: menor preço e histórico | MuquiranaTech"
    desc = f"{len(prods)} {nome.lower()} monitorados em lojas confiáveis. Veja quais estão no menor preço de verdade hoje."
    corpo = (f'<nav class="bc"><a href="/">Início</a> › {e(nome)}</nav><h1>{e(nome)} em oferta hoje</h1>'
             f'<p class="sm">{len(prods)} produtos monitorados. Primeiro os que o Muquirana aprova; toque para ver o histórico.</p>'
             f'<div class="box lst">{itens}</div><p class="sm"><a href="/">Ver todos no MuquiranaTech →</a></p>')
    return pagina(titulo, desc, f"/categoria/{cat}/", corpo)


def gravar(caminho, texto):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8", newline="\n")


def main():
    amostra = "--amostra" in sys.argv
    saida = RAIZ
    dados, lojas = tg.carregar_dados(), tg.lojas()
    prods = [p for p in dados["produtos"] if p.get("hist")]
    por_cat = {}
    for p in prods:
        por_cat.setdefault(p["cat"], []).append(p)
    vivos = {url_produto(p) for p in prods}
    fora = [p for p in fora_de_venda({p["id"] for p in prods}) if url_produto(p) not in vivos]
    fora = fora[:max(0, MAX_PAGINAS - len(prods))]
    escolhidos = prods + fora if not amostra else [max(prods, key=lambda p: len(p["hist"]))] + prods[:2] + fora[:1]
    urls, feitas, guardadas = [], set(), 0
    for p in escolhidos:
        u = url_produto(p)
        if u in feitas:  # dois produtos com o mesmo endereço: fica o primeiro (o que está à venda)
            continue
        feitas.add(u)
        irmaos = sorted((o for o in por_cat.get(p["cat"], []) if o is not p), key=nota)[:6]
        gravar(saida / u.strip("/") / "index.html", pagina_produto(p, lojas, irmaos))
        if indexar(p):  # o sitemap só lista o que o Google deve guardar
            urls.append(u)
            guardadas += 1
    for cat, lista in por_cat.items():
        if cat in CATS and (not amostra or cat == escolhidos[0]["cat"]):
            gravar(saida / "categoria" / cat / "index.html", pagina_categoria(cat, lista))
            urls.append(f"/categoria/{cat}/")
    # nomes para o robô de alertas: 256 arquivos pequenos (o Worker lê só o do produto)
    grupos = {}
    for p in prods:
        k = hashlib.md5(p["id"].encode()).hexdigest()[:2]
        grupos.setdefault(k, {})[p["id"]] = p["n"][:120]
    for k, g in grupos.items():
        gravar(saida / "api" / "n" / f"{k}.json", json.dumps(g, ensure_ascii=False, separators=(",", ":")))
    if not amostra:
        hoje = dt.date.today().isoformat()
        linhas = [f"<url><loc>{SITE}{u}</loc><lastmod>{hoje}</lastmod></url>" for u in ["/", "/como-funciona", "/privacidade"] + urls]
        gravar(saida / "sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               + "\n".join(linhas) + "\n</urlset>\n")
    if os.environ.get("CF_PAGES") and not amostra:
        # Só na publicação do Cloudflare Pages: o banco não vai para o site. O Cloudflare grátis recusa arquivo com mais
        # de 25 MB, e o .db passou disso em 24/12/2026: TODAS as publicações falharam até 02/01/2027 (site preso nos
        # preços de 24/12). O site só usa o data.js; o banco já foi lido acima para as páginas fora de venda.
        for grande in (RAIZ / "data" / "muquirana.db",):
            if grande.exists():
                grande.unlink()
                print(f"  {grande.name} fora da publicação (limite de 25 MB por arquivo do Cloudflare)")
    print(f"páginas: {len(feitas)} produtos ({len(fora) if not amostra else 1} fora de venda; {guardadas} para o Google guardar), {sum(1 for u in urls if u.startswith('/categoria'))} categorias, {len(grupos)} arquivos de nomes")
    return urls


if __name__ == "__main__":
    main()
