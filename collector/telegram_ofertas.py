"""Robô do canal do Telegram "MuquiranaTech Ofertas".

Escolhe as melhores ofertas de verdade do `data.js`, com as MESMAS regras do site:
- histórico de 30 dias ou mais (produto novo não tem veredito honesto);
- Muquirômetro "Até o Muquirana compra" ou "Muquirana aprova" e preço abaixo do normal (mediana de 31 a 90 dias
  atrás), nas FAIXAS abaixo, da melhor para a mais fraca.
Nunca posta oferta relâmpago que já acabou, nem o mesmo produto de novo em menos de 3 dias, e não repete categoria
no mesmo horário. O link da loja é o mesmo do "Ver na loja" do site (link de comissão nas lojas parceiras).

Comandos:
  python collector/telegram_ofertas.py previa [--n 2]   mostra o que postaria (não posta nada)
  python collector/telegram_ofertas.py postar [--n 2]   posta (precisa de TELEGRAM_BOT_TOKEN e TELEGRAM_CANAL)
  python collector/telegram_ofertas.py chats            mostra o robô e os canais/grupos em que ele foi colocado
O que já foi postado fica em `.telegram/postados.json` (o workflow guarda esse arquivo no cache do GitHub, sem commit).
"""
import argparse
import datetime as dt
import html
import json
import os
import statistics
import sys
import time
import re
import unicodedata
import urllib.parse
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
ESTADO = RAIZ / ".telegram" / "postados.json"
SITE = "https://muquiranatech.com.br/"
AMAZON_TAG = "muquiranatech-20"
AWIN_AFILIADO = 3168752
API = "https://api.telegram.org/bot{token}/{metodo}"
CAT = {"game": "Jogos", "console": "Consoles", "notebook": "Notebooks e PCs", "monitor": "Monitores",
       "gpu": "Placa de vídeo", "cpu": "Processador", "mobo": "Placa-mãe", "ram": "Memória", "ssd": "SSD e HD",
       "fonte": "Fonte", "gab": "Gabinete e cooler", "celular": "Celulares", "tablet": "Tablets",
       "wear": "Relógios", "tv": "TVs", "rede": "Redes", "casa": "Casa inteligente", "audio": "Áudio",
       "perif": "Periféricos", "imp3d": "Impressão 3D"}


def _dia(d):
    return dt.date.fromisoformat(d[:10]).toordinal()


def reais(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def carregar_dados():
    s = (RAIZ / "data.js").read_text(encoding="utf-8")
    return json.loads(s[s.index("{"):s.rindex("}") + 1])


def lojas():
    w = json.loads((RAIZ / "collector" / "watchlist.json").read_text(encoding="utf-8"))["lojas"]
    return {k: {"nome": v.get("nome", k), "afil": bool(v.get("lomadee")), "awin": v.get("awin")} for k, v in w.items()}


def link_loja(p, loja, origem="telegram"):
    """O mesmo do "Ver na loja" do site: link de comissão da Lomadee nas lojas parceiras."""
    if p["st"] == "amazon":  # Programa de Associados da Amazon: tag no link do próprio produto
        return p["url"] + ("&" if "?" in p["url"] else "?") + "tag=" + AMAZON_TAG
    if loja.get("awin"):  # Awin (KaBuM!): o link abre a página do produto; clickref = de onde veio
        return (f"https://www.awin1.com/cread.php?awinmid={loja['awin']}&awinaffid={AWIN_AFILIADO}&clickref={origem}&ued="
                + urllib.parse.quote(p["url"], safe=""))
    if loja.get("afil"):
        if p["st"] == "lenovo":  # o link da Lenovo pela Lomadee só abre a página inicial
            return ("https://lmdee.link/deep/muquirana-tech?url=" + urllib.parse.quote("https://www.lenovo.com/br/pt/", safe="")
                    + "&mdasc=" + origem)
        return "https://lmdee.link/deep/muquirana-tech?url=" + urllib.parse.quote(p["url"], safe="") + "&mdasc=" + origem
    return p["url"]


def analisar(p, hoje):
    """Mesmas contas do site (stats() e blackCheck() do index.html). None = sem veredito."""
    h = p.get("hist") or []
    if not h or hoje - _dia(h[0][0]) < 30:
        return None
    cur = p["cur"]
    menor = min(v for _, v in h)
    t = _dia(h[-1][0])
    base = [v for d, v in h if 31 <= t - _dia(d) <= 90]
    if len(base) < 2:
        return None
    normal = statistics.median(base)
    dias = hoje - _dia(h[0][0])
    return {"up": cur / menor - 1, "vs": cur / normal - 1, "normal": normal, "menor": menor, "dias": dias, "tipo": "veredito"}


def queda(p, hoje):
    """Produto ainda SEM veredito (menos de 30 dias de histórico) que baixou de verdade desde que começamos a
    acompanhar: hoje é o menor preço visto e está 8%+ abaixo da mediana dos dias anteriores. O post diz que o
    histórico ainda é curto (nunca chama de "menor preço dos últimos meses")."""
    h = p.get("hist") or []
    if len(h) < 3 or analisar(p, hoje):
        return None
    cur = p["cur"]
    menor = min(v for _, v in h)
    med = statistics.median(v for _, v in h[:-1])
    if cur > menor + 0.005 or cur > 0.92 * med:
        return None
    return {"up": 0.0, "vs": cur / med - 1, "normal": med, "menor": cur, "dias": hoje - _dia(h[0][0]),
            "desde": h[0][0], "tipo": "queda"}


# faixas, da melhor para a mais fraca: (no máximo X acima do menor preço já visto, pelo menos Y abaixo do normal)
FAIXAS = [(0.02, 0.08), (0.02, 0.05), (0.10, 0.10), (0.10, 0.05)]
REPETIR_DIAS = 3  # o mesmo produto só volta ao canal depois de 3 dias


def candidatos(dados, teto, minimo):
    hoje = dt.date.today().toordinal()
    agora = dt.datetime.now(dt.timezone.utc).timestamp()
    out = []
    for p in dados["produtos"]:
        if p.get("ends") and p["ends"] <= agora:  # "ends" = fim da oferta relâmpago (segundos Unix)
            continue
        a = analisar(p, hoje)
        if a and a["up"] <= teto and a["vs"] <= -minimo:
            out.append((p, a))
    out.sort(key=lambda x: x[1]["vs"])  # maior desconto real primeiro
    return out


def quedas(dados):
    hoje = dt.date.today().toordinal()
    agora = dt.datetime.now(dt.timezone.utc).timestamp()
    out = [(p, q) for p in dados["produtos"] if not (p.get("ends") and p["ends"] <= agora)
           for q in [queda(p, hoje)] if q]
    out.sort(key=lambda x: x[1]["vs"])
    return out


LOJAS_JOGOS = ("steam", "gog", "nintendo", "xbox")


def jogos(dados, minimo=0.30):
    """Promoção oficial de loja de jogos: 30%+ abaixo do preço oficial do jogo (nessas lojas o "de" é o preço de
    tabela da própria loja, não um preço inflado). Maior desconto primeiro."""
    hoje = dt.date.today().toordinal()
    agora = dt.datetime.now(dt.timezone.utc).timestamp()
    out = []
    for p in dados["produtos"]:
        full = p.get("full") or 0
        if p["st"] not in LOJAS_JOGOS or not full or p["cur"] > (1 - minimo) * full:
            continue
        if p.get("ends") and p["ends"] <= agora:
            continue
        h = p.get("hist") or []
        out.append((p, {"up": 0.0, "vs": p["cur"] / full - 1, "normal": full, "menor": min((v for _, v in h), default=p["cur"]),
                        "dias": hoje - _dia(h[0][0]) if h else 0, "tipo": "jogo"}))
    out.sort(key=lambda x: x[1]["vs"])
    return out


GENERICAS = {"jogo", "game", "de", "da", "do", "para", "com", "the", "a", "o", "e", "of", "placa", "video", "kit",
             "gamer", "sem", "fio", "edition", "edicao", "digital", "midia", "fisica", "nintendo", "switch", "ps4", "ps5",
             "xbox", "pc", "novo", "nova", "original", "oficial",
             # tipo de produto: a família é a marca + linha (ex.: "attack shark", "asus tuf"), não "mouse"
             "mouse", "teclado", "mecanico", "fonte", "notebook", "monitor", "headset", "fone", "ouvido", "cadeira",
             "gabinete", "controle", "mousepad", "mae", "processador", "memoria", "ssd", "smartphone", "celular",
             "tablet", "caixa", "som", "cabo", "carregador", "suporte", "smart", "tv", "bluetooth", "usb", "rgb"}


def _palavras(nome):
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", unicodedata.normalize("NFD", nome.lower()).encode("ascii", "ignore").decode()).split()
            if w not in GENERICAS]


def nome_chave(p):
    """O "mesmo produto" em qualquer loja (ex.: Battlefield 1 na Steam e no Xbox)."""
    return "nome:" + " ".join(_palavras(p["n"]))[:80]


def familia(p):
    """Série ou linha do produto (ex.: Battlefield 1/3/4/V; Suporte Ergofirst; MSI RTX): 1 vez por dia."""
    ws = [w for w in _palavras(p["n"]) if not w.isdigit() and len(w) > 1]
    if not ws:
        return "fam:" + p["id"]
    return "fam:" + " ".join(ws[:1] if p.get("cat") == "game" else ws[:2])  # jogos: a série pela 1ª palavra


# ---------- nota de cada oferta (07/12): não só o preço, mas o quanto a oferta chama atenção ----------
# categorias mais procuradas (pontos extras) e marcas conhecidas: cabo genérico com 10% off perde para fone JBL com 10% off
POP = {"celular": 7, "gpu": 7, "console": 7, "notebook": 6, "audio": 6, "monitor": 6, "ssd": 6, "tv": 6, "perif": 5,
       "wear": 5, "tablet": 5, "cpu": 5, "ram": 4, "game": 4, "rede": 3, "fonte": 3, "gab": 3, "mobo": 3, "casa": 3}
MARCAS = {"samsung", "galaxy", "xiaomi", "redmi", "poco", "apple", "iphone", "ipad", "macbook", "airpods", "jbl", "logitech",
          "kingston", "sandisk", "lenovo", "legion", "ideapad", "thinkpad", "motorola", "moto", "sony", "playstation",
          "dualsense", "ps5", "xbox", "nintendo", "switch", "hyperx", "redragon", "razer", "corsair", "asus", "rog", "tuf",
          "acer", "nitro", "dell", "alienware", "lg", "philips", "edifier", "anker", "soundcore", "baseus", "ugreen",
          "tp-link", "tplink", "intelbras", "wd", "western", "seagate", "crucial", "amd", "ryzen", "radeon", "intel",
          "nvidia", "geforce", "rtx", "msi", "gigabyte", "aorus", "adata", "xpg", "havit", "qcy", "haylou", "amazfit",
          "fifine", "steelseries", "hp", "epson", "canon", "echo", "alexa", "kindle", "fire", "tcl", "aoc", "positivo",
          "multilaser", "attack", "machenike", "8bitdo", "gamesir", "dji", "insta360", "garmin", "huawei", "honor", "realme",
          "oneplus", "nothing", "skullcandy", "beats", "bose", "marshall", "pcyes", "husky", "rise", "mancer", "pichau",
          "thermaltake", "cooler", "noctua", "lian", "nzxt", "kabum", "elgato", "hikvision", "eufy", "tapo", "mercusys"}
# acessório genérico chama menos atenção (continua podendo entrar, só perde pontos)
ACESSORIO = re.compile(r"\b(cabo|adaptador|conversor|suporte|capa|pelicula|fonte de alimentacao|extensor|hub|organizador|"
                       r"limpeza|bateria para|refil|parafuso|filtro|ventoinha|mousepad|carregador|power ?bank|pen ?drive|"
                       r"cartao de memoria|micro ?sd|keycaps?|base de teclado|lampada|tomada|pilhas?|controle remoto|"
                       r"protetor|cooler para notebook|carregamento)\b")
# jogo de console antigo (PS4, Xbox One, PS3): menos interesse
ANTIGO = re.compile(r"\b(ps4|ps3|xbox one|xbox 360|wii u|3ds)\b")

# ---------- curadoria do Instagram (12/12): só o que chama atenção de verdade ----------
# O canal do Telegram mostra de tudo (só ordenado pela nota). Stories, Reels e carrossel usam esta "vitrine":
# categoria que o público procura + marca relevante + preço que vale a pena + desconto de verdade.
VITRINE_CATS = {"imp3d", "gpu", "cpu", "ram", "ssd", "mobo", "fonte", "monitor", "notebook", "console", "perif", "audio",
                "celular", "tablet", "wear", "tv", "game"}
# marcas que o público reconhece (sem as genéricas de MARCAS, que valem para o canal)
VITRINE_MARCAS = MARCAS - {"multilaser", "baseus", "ugreen", "cooler", "fire", "echo", "rise", "husky", "kabum",
                           "positivo", "intelbras", "tapo", "mercusys", "hikvision", "eufy", "tp-link", "tplink",
                           "pichau", "mancer", "pcyes", "havit", "qcy", "haylou", "fifine", "moto", "nothing", "honor",
                           "switch", "alexa"}  # "switch" pegava "Switch Blue" de teclado genérico
VITRINE_MINIMO = {"imp3d": 60, "perif": 80, "audio": 80, "celular": 400, "wear": 150, "tv": 300, "game": 15, "console": 60,
                  "ssd": 150, "ram": 120}
_CLIQ = None


def cliques():
    """Cliques nas lojas dos últimos 7 dias por produto (banco D1 do robô de alertas). Sem as chaves: vazio."""
    global _CLIQ
    if _CLIQ is None:
        _CLIQ = {}
        conta, token = os.environ.get("CLOUDFLARE_ACCOUNT_ID"), os.environ.get("CLOUDFLARE_API_TOKEN")
        if conta and token:
            try:
                from alertas import D1
                desde = (dt.date.today() - dt.timedelta(days=7)).isoformat()
                for r in D1(conta, token).sql("select produto, sum(n) n from cliques where dia >= ? group by produto", (desde,)):
                    _CLIQ[r["produto"]] = int(r["n"] or 0)
            except Exception as e:  # noqa: BLE001 — sem cliques, a nota segue sem esse ponto
                print(f"  (cliques indisponíveis: {e})")
    return _CLIQ


def marca_conhecida(p):
    nome = unicodedata.normalize("NFD", p["n"].lower()).encode("ascii", "ignore").decode()
    return bool(set(re.findall(r"[a-z0-9][a-z0-9-]*", nome)) & MARCAS)


def _norm(nome):
    return unicodedata.normalize("NFD", nome.lower()).encode("ascii", "ignore").decode()


def vitrine(p, a=None, desconto=True):
    """Produto bom para o Instagram? Categoria procurada, marca relevante, sem acessório genérico, preço mínimo e
    (com desconto=True) desconto de verdade: 10%+ abaixo do normal, ou menor preço da história com 5%+.
    desconto=False serve para o Reel "fraude" (o produto é interessante, a promoção é que é falsa)."""
    if p["cat"] not in VITRINE_CATS or p["cur"] < VITRINE_MINIMO.get(p["cat"], 100) or p["cur"] > 6000:  # 15/12: nada de iPhone de R$ 11 mil
        return False
    nome = _norm(p["n"])
    if ACESSORIO.search(nome[:60]) or ANTIGO.search(nome):
        return False
    if p["cat"] != "game" and not set(re.findall(r"[a-z0-9][a-z0-9-]*", nome)) & VITRINE_MARCAS:
        return False
    if not desconto or a is None:
        return True
    if a.get("tipo") == "jogo":
        return a["vs"] <= -0.50
    historia = p["cur"] <= a["menor"] + 0.005 and a["dias"] >= 30
    return a["vs"] <= -0.10 or (historia and a["vs"] <= -0.05)


def tipo_vitrine(p):
    """Tipo do produto para variar a vitrine: em periféricos e áudio, a 1ª palavra (teclado, mouse, headset...)."""
    if p["cat"] in ("perif", "audio"):
        return "perif:" + (_norm(p["n"]).split() or [""])[0]
    return p["cat"]


def nota(p, a):
    """Quanto a oferta chama atenção: desconto de verdade, menor preço da história, categoria procurada, marca
    conhecida e cliques no site. Só ordena ofertas que JÁ passaram nas regras (nunca transforma oferta ruim em boa)."""
    desc = -a["vs"] * 100 * (0.5 if a.get("tipo") == "jogo" else 1)  # jogos têm descontos enormes o ano todo
    n = min(desc, 40)
    if p["cur"] <= a["menor"] + 0.005 and a["dias"] >= 7:
        n += 8
    if a.get("tipo") == "queda":
        n -= 3
    n += POP.get(p["cat"], 2) + (5 if marca_conhecida(p) else 0)
    nome = unicodedata.normalize("NFD", p["n"].lower()).encode("ascii", "ignore").decode()
    if ACESSORIO.search(nome[:40]):  # o tipo do produto vem no começo do nome
        n -= 12
    if ANTIGO.search(nome):
        n -= 5
    if p["cat"] != "game" and not marca_conhecida(p):
        n -= 6
    n += min(10, 2 * cliques().get(p["id"], 0))
    return round(n, 1)


def boas(dados):
    """Todas as ofertas que podem ir ao canal (veredito bom, quedas e jogos), cada uma com a nota em a["nota"]."""
    teto, minimo = FAIXAS[-1]  # a faixa mais larga contém as outras
    out = candidatos(dados, teto, minimo) + quedas(dados)
    for p, a in out:
        a["nota"] = nota(p, a)
    return sorted(out, key=lambda x: -x[1]["nota"])


def jogos_nota(dados, minimo=0.30):
    out = jogos(dados, minimo)
    for p, a in out:
        a["nota"] = nota(p, a)
    return sorted(out, key=lambda x: -x[1]["nota"])


def temporada(hoje=None):
    """A mesma agenda de temporadas do site (temporada() em index.html). None = fora de temporada."""
    hoje = hoje or (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).date()
    y, D, mais = hoje.year, (lambda m, d: dt.date(hoje.year, m, d)), (lambda d, n: d + dt.timedelta(days=n))

    def ndom(m, n):  # n-ésimo domingo do mês
        d = D(m, 1)
        return mais(d, (6 - d.weekday()) % 7 + 7 * (n - 1))
    qui = D(11, 1)
    bf = mais(qui, (3 - qui.weekday()) % 7 + 22)  # sexta depois da 4ª quinta de novembro
    cm = mais(bf, 3)
    L = [("aulas", "Volta às Aulas", D(1, 15), D(2, 15), None), ("consumidor", "Dia do Consumidor", D(3, 10), D(3, 20), None),
         ("maes", "Dia das Mães", mais(ndom(5, 2), -12), mais(ndom(5, 2), 1), None),
         ("namorados", "Dia dos Namorados", D(6, 1), D(6, 12), None),
         ("pais", "Dia dos Pais", mais(ndom(8, 2), -12), mais(ndom(8, 2), 1), None),
         ("brasil", "Semana do Brasil", D(9, 1), D(9, 15), None), ("gamer", "Dia do Gamer", D(8, 22), D(8, 31), None),
         ("criancas", "Dia das Crianças", D(10, 1), D(10, 12), None),
         ("black", "Black Friday", D(11, 1), mais(cm, -1), "Black"), ("cyber", "Cyber Monday", cm, mais(cm, 7), "Cyber"),
         ("natal", "Natal", mais(cm, 8), D(12, 25), "Natal")]
    for k, nome, de, ate, marca in L:
        if de <= hoje <= ate:
            return {"k": k, "nome": nome, "marca": marca, "emoji": EMOJI_TEMPORADA.get(k, "💪")}
    return None


# emoji da capa e do título do Top Firmeza em cada temporada (fora de temporada: 💪, de "firmeza")
EMOJI_TEMPORADA = {"aulas": "🎒", "consumidor": "🛍️", "maes": "💐", "namorados": "❤️", "pais": "👔",
                   "brasil": "🇧🇷", "gamer": "🎮", "criancas": "🧸", "black": "🖤", "cyber": "💻", "natal": "🎄"}


def emoji_firmeza(hoje=None):
    t = temporada(hoje)
    return t["emoji"] if t else "💪"


def nome_firmeza(hoje=None):
    """Black Firmeza, Cyber Firmeza, Natal Firmeza, Firmeza do Dia das Mães... ou Firmeza do Muquirana."""
    t = temporada(hoje)
    if not t:
        return "Firmeza do Muquirana"
    return f"{t['marca']} Firmeza" if t["marca"] else f"Firmeza: {t['nome']}"


# temas (canal, stories e Reels): título, frase da capa
TEMAS = {
    "destaques": ("Ofertas do dia", "As melhores ofertas de verdade agora"),
    "pechincha": ("🪙 Pechincha do Muquirana", "Achados de verdade até R$ 10, 20, 30, 40 e 50"),
    "abaixo100": ("💯 Top Muquirana abaixo de R$ 100", "As melhores ofertas de verdade por menos de R$ 100"),
    "historia": ("📉 Menor preço da história", "Hoje no menor preço que o Muquirana já viu"),
    "descontos": ("🔥 Maiores descontos reais", "Os maiores descontos contra o preço normal, sem desconto maquiado"),
    "procurados": ("👀 Os mais procurados", "Os mais clicados no MuquiranaTech na semana, com preço bom"),
    "jogos": ("🎮 Jogos em promoção", "Promoções oficiais de 50% ou mais"),
    "upgrade": ("🖥️ Upgrade no PC", "Placa de vídeo, processador, memória e SSD com desconto de verdade"),
    "perifericos": ("🎮 Setup gamer", "Teclado, mouse e headset com preço bom de verdade"),  # 15/12: "de marca" soava brega
    # muda com a temporada do site; o Top 10 sai depois de cada coleta (o painel do site acabou de mudar)
    "firmeza": (f"{emoji_firmeza()} Top 10 {nome_firmeza()}", "8% ou mais abaixo do preço normal dos últimos 3 meses, com o "
                "maior desconto e os mais procurados primeiro"),
}
FAIXAS_PECHINCHA = (10, 20, 30, 40, 50)


def lista_tema(dados, tema):
    """As ofertas do tema, da melhor para a pior (sem olhar repetição)."""
    if tema == "jogos":
        return jogos_nota(dados, 0.50)
    base = [x for x in boas(dados) if x[0]["cat"] != "game"]  # jogos têm o tema deles
    if tema == "pechincha":
        return [x for x in base if x[0]["cur"] <= FAIXAS_PECHINCHA[-1]]
    if tema == "abaixo100":
        return [x for x in base if x[0]["cur"] < 100]
    if tema == "upgrade":
        return [x for x in base if x[0]["cat"] in ("gpu", "cpu", "ram", "ssd", "mobo", "fonte", "monitor")]
    if tema == "perifericos":
        return [x for x in base if x[0]["cat"] in ("perif", "audio")]
    if tema == "historia":
        return [x for x in base if x[1].get("tipo") == "veredito" and x[0]["cur"] <= x[1]["menor"] + 0.005]
    if tema == "descontos":
        return sorted(base, key=lambda x: x[1]["vs"])
    if tema == "firmeza":  # a mesma regra do selo Firmeza do site: 8%+ abaixo do normal e Muquirana aprova
        c = cliques()
        return sorted([x for x in base if x[1].get("tipo") == "veredito" and x[1]["vs"] <= -0.08 and x[1]["up"] <= 0.10],
                      key=lambda x: -(x[1]["nota"] + min(10, 2 * c.get(x[0]["id"], 0))))
    if tema == "procurados":
        c = cliques()
        return sorted([x for x in base if c.get(x[0]["id"])], key=lambda x: (-c[x[0]["id"]], -x[1]["nota"]))
    return base


def escolher(dados, n, postados, tema="destaques", so_vitrine=False):
    """Escolhe n ofertas sem repetir produto (3 dias), o mesmo nome em outra loja, nem a mesma família no dia.
    destaques: mistura as de nota mais alta, sem repetir categoria no horário, com ~40% de jogos (se houver).
    pechincha: a melhor de cada faixa (até R$ 10, 20, 30, 40, 50), depois as melhores até R$ 50.
    Outros temas: as melhores do tema. Tema com menos de 3 ofertas novas volta para destaques.
    so_vitrine=True (stories, Reels, carrossel): só produtos que passam em vitrine()."""
    hoje = dt.date.today().toordinal()
    limite = hoje - (1 if tema == "firmeza" else REPETIR_DIAS)  # o Top Firmeza é um ranking: só não repete no mesmo dia
    recentes = {k for k, d in postados.items() if _dia(d) > limite and not k.startswith("fam:")}
    familias_hoje = {k for k, d in postados.items() if k.startswith("fam:") and _dia(d) >= hoje}
    escolhidos, chaves = [], set()
    chave = lambda p: f"game:{p['st']}" if p["cat"] == "game" else p["cat"]  # noqa: E731

    def pegar(lista, ate, variar=True):
        for p, a in lista:
            if so_vitrine and not vitrine(p, a):  # Instagram: só a curadoria (12/12)
                continue
            if so_vitrine and p["cat"] != "game" and sum(tipo_vitrine(e[0]) == tipo_vitrine(p) for e in escolhidos) >= 2:
                continue  # no máximo 2 do mesmo tipo (nada de 4 monitores seguidos)
            if len(escolhidos) >= ate:
                return
            if (p["id"] in recentes or nome_chave(p) in recentes or familia(p) in familias_hoje
                    or (variar and chave(p) in chaves)
                    or any(p["id"] == e[0]["id"] or familia(p) == familia(e[0]) or nome_chave(p) == nome_chave(e[0])
                           for e in escolhidos)):
                continue
            escolhidos.append((p, a))
            chaves.add(chave(p))

    if tema != "destaques":
        lista = lista_tema(dados, tema)
        if tema == "pechincha":
            ant = 0
            for teto in FAIXAS_PECHINCHA:
                pegar([x for x in lista if ant < x[0]["cur"] <= teto], len(escolhidos) + 1, variar=False)
                ant = teto
        pegar(lista, n, variar=False)
        if len(escolhidos) >= min(3, n):
            if tema == "pechincha":
                escolhidos.sort(key=lambda x: x[0]["cur"])
            for _, a in escolhidos:
                a["tema"] = tema
            return escolhidos
        if tema == "firmeza":  # o Top Firmeza nunca vira "ofertas do dia": sem ofertas novas, não posta
            return []
        escolhidos.clear()
        chaves.clear()
    outros = boas(dados)
    reserva_jogos = max(1, (n * 2) // 5)  # ~40% do horário para promoções de jogos (se houver)
    if so_vitrine:  # Instagram: jogos têm o tema deles; nos destaques o foco é hardware e periférico
        reserva_jogos = max(1, n // 4)
    pegar(outros, n - reserva_jogos)
    pegar(jogos_nota(dados), n)
    pegar(outros, n)  # faltaram jogos: completa com o resto
    pegar(outros, n, variar=False)  # muitas ofertas por horário: libera repetir categoria
    return escolhidos


def texto(p, a, loja):
    e = html.escape
    if a.get("tipo") == "jogo":
        selo = "🎮 <b>Promoção de jogo</b>"
    elif a.get("tipo") == "queda":
        selo = "📉 <b>Baixou de preço</b>"
    else:
        selo = ("🟢 <b>Até o Muquirana compra</b>" if a["up"] <= 0.02 else "🔵 <b>Muquirana aprova</b>") +             (f" · {nome_firmeza() if temporada() else 'Desconto real'}" if a["vs"] <= -0.08 else "")
    linhas = [selo, "",
              f"<b>{e(p['n'])}</b>", ""]
    preco = f"💰 <b>{reais(p['cur'])}</b> " + ("(preço cheio; no Pix sai mais barato)" if p["st"] == "shopee" else "à vista")
    if p.get("parc"):
        c = p["parc"]
        preco += f"\nou {c['n']}x de {reais(c['v'])} {'com' if c.get('juros') else 'sem'} juros"
    linhas.append(preco)
    meses = max(1, round(a["dias"] / 30))
    if a.get("tipo") == "jogo":
        linhas.append(f"📉 {round(-a['vs'] * 100)}% abaixo do preço oficial ({reais(a['normal'])})")
        if p["cur"] <= a["menor"] + 0.005 and a["dias"] >= 7:
            linhas.append("🏆 Menor preço desde que o Muquirana começou a acompanhar")
    elif a.get("tipo") == "queda":
        desde = dt.date.fromisoformat(a["desde"]).strftime("%d/%m")
        linhas.append(f"📉 {round(-a['vs'] * 100)}% abaixo do preço que vimos desde {desde} ({reais(a['normal'])})")
        linhas.append(f"🏆 Menor preço desde que o Muquirana começou a acompanhar ({desde})")
        linhas.append("ℹ️ Histórico ainda curto: o veredito do Muquirômetro sai com 30 dias")
    else:
        linhas.append(f"📉 {round(-a['vs'] * 100)}% abaixo do preço normal ({reais(a['normal'])})")
    if a.get("tipo") in ("queda", "jogo"):
        pass
    elif p["cur"] <= a["menor"] + 0.005:
        linhas.append("🏆 Menor preço " + (f"dos últimos {meses} meses" if meses > 1 else "do último mês"))
    else:
        linhas.append(f"🏆 Só {max(1, round(a['up'] * 100))}% acima do menor preço já visto ({reais(a['menor'])})")
    if p.get("ends"):
        fim = dt.datetime.fromtimestamp(p["ends"], dt.timezone(dt.timedelta(hours=-3)))
        linhas.append(f"⏱ Oferta até {fim:%d/%m às %Hh%M}")
    linhas.append(f"🏪 {e(loja['nome'])} · {e(CAT.get(p['cat'], ''))}")
    if p["st"] == "lenovo":
        linhas.append(f"🔎 Na Lenovo, busque o código <code>{e(p['id'].split(':', 1)[1])}</code>")
    linhas += ["", "<i>Preço conferido pelo Muquirana; pode mudar a qualquer momento.</i>"]
    return "\n".join(linhas)[:1024]


def via_contador(url, p, origem):
    """Link que passa pelo muquiranatech.com.br/ir (functions/ir.js): conta o clique e manda para a loja."""
    return SITE + "ir?o=" + origem + "&p=" + urllib.parse.quote(p["id"], safe=":") + "&u=" + urllib.parse.quote(url, safe="")


def botoes(p, loja):
    return {"inline_keyboard": [[{"text": f"🛒 Ver na {loja['nome']}", "url": via_contador(link_loja(p, loja), p, "telegram")}],
                                [{"text": "📊 Ver o histórico de preço", "url": SITE + "?o=telegram&p=" + urllib.parse.quote(p["id"], safe=":")}]]}


def _api(metodo, **dados):
    import requests  # só aqui: as páginas do Google (collector/paginas.py) usam este módulo sem precisar de requests
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    for tentativa in range(3):  # queda de conexão passageira (07/12) não derruba o horário inteiro
        try:
            r = requests.post(API.format(token=token, metodo=metodo), json=dados, timeout=40)
            break
        except (requests.ConnectionError, requests.Timeout):
            if tentativa == 2:
                raise
            time.sleep(10 * (tentativa + 1))
    j = r.json()
    if not j.get("ok"):
        raise RuntimeError(f"Telegram {metodo}: {j.get('description')}")
    return j["result"]


def ler_estado():
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["previa", "postar", "chats"])
    ap.add_argument("--n", type=int, default=2)
    ap.add_argument("--tema", default="destaques", choices=sorted(TEMAS))
    a = ap.parse_args()
    if a.cmd == "chats":
        eu = _api("getMe")
        print(f"Robô: @{eu['username']} ({eu['first_name']})")
        vistos, privados = {}, {}
        try:
            atualizacoes = _api("getUpdates", allowed_updates=["my_chat_member", "channel_post", "message"])
        except RuntimeError as e:  # com o robô de alertas ligado (webhook), as mensagens vão para o Worker
            print(f"As mensagens do robô vão para o Worker de alertas ({e}).")
            atualizacoes = []
        for u in atualizacoes:
            ch = (u.get("my_chat_member") or u.get("channel_post") or u.get("message") or {}).get("chat") or {}
            if ch.get("type") == "private":
                privados[ch["id"]] = ch
            elif ch:
                vistos[ch["id"]] = f"{ch.get('type')} · {ch.get('title')} · @{ch.get('username')} · id {ch['id']}"
        print("\n".join(vistos.values()) or "Nenhum canal visto ainda (coloque o robô como administrador do canal).")
        # o ID de quem mandou /start vai só para a própria pessoa, no Telegram (o log do GitHub é público)
        comando = r'&amp; "C:\Program Files\GitHub CLI\gh.exe" secret set TELEGRAM_DONO -R renanmazzeo/muquiranatech'
        for cid in privados:
            _api("sendMessage", chat_id=cid, parse_mode="HTML", text=(
                f"Oi! Seu ID no Telegram é <code>{cid}</code>.\n"
                "Para receber os stories do Instagram aqui, guarde-o no GitHub (PowerShell):\n"
                f"<code>{comando}</code>\ne cole o número quando pedir."))
        print(f"Mensagem com o ID enviada a {len(privados)} conversa(s) privada(s) (o número não aparece aqui).")
        return
    dados, info = carregar_dados(), lojas()
    postados = ler_estado()
    escolha = escolher(dados, a.n, postados, a.tema)
    if not escolha:
        print("Nenhuma oferta boa de verdade agora: nada a postar.")
        return
    canal = os.environ.get("TELEGRAM_CANAL", "")
    if escolha[0][1].get("tema", "destaques") != "destaques":  # abertura do tema (ex.: "Pechincha do Muquirana")
        titulo, sub = TEMAS[a.tema]
        titulo = titulo.replace("Top 10", f"Top {len(escolha)}")
        abertura = f"<b>{html.escape(titulo.upper())}</b>\n{html.escape(sub)} 👇"
        print(abertura)
        if a.cmd == "postar":
            _api("sendMessage", chat_id=canal, text=abertura, parse_mode="HTML")
    for p, an in escolha:
        loja = info.get(p["st"], {"nome": p["st"], "afil": False})
        msg, kb = texto(p, an, loja), botoes(p, loja)
        if a.cmd == "previa":
            print("=" * 60)
            print(msg)
            print("[botões]", " | ".join(b[0]["text"] + " → " + b[0]["url"] for b in kb["inline_keyboard"]))
            continue
        try:
            if not p.get("img"):
                raise RuntimeError("sem foto")
            _api("sendPhoto", chat_id=canal, photo=p["img"], caption=msg, parse_mode="HTML", reply_markup=kb)
        except RuntimeError as e:
            print(f"  foto falhou ({e}); mando só o texto")
            _api("sendMessage", chat_id=canal, text=msg, parse_mode="HTML", reply_markup=kb,
                 link_preview_options={"is_disabled": True})
        hoje_iso = dt.date.today().isoformat()
        postados[p["id"]] = postados[nome_chave(p)] = postados[familia(p)] = hoje_iso
        print(f"postado: {p['n'][:70]} (nota {an.get('nota')})")
    if a.cmd == "postar":
        ESTADO.parent.mkdir(exist_ok=True)
        ESTADO.write_text(json.dumps(postados, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
