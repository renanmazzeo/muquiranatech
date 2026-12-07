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
       "perif": "Periféricos"}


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


def link_loja(p, loja):
    """O mesmo do "Ver na loja" do site: link de comissão da Lomadee nas lojas parceiras."""
    if p["st"] == "amazon":  # Programa de Associados da Amazon: tag no link do próprio produto
        return p["url"] + ("&" if "?" in p["url"] else "?") + "tag=" + AMAZON_TAG
    if loja.get("awin"):  # Awin (KaBuM!): o link abre a página do produto; clickref = de onde veio
        return (f"https://www.awin1.com/cread.php?awinmid={loja['awin']}&awinaffid={AWIN_AFILIADO}&clickref=telegram&ued="
                + urllib.parse.quote(p["url"], safe=""))
    if loja.get("afil"):
        if p["st"] == "lenovo":  # o link da Lenovo pela Lomadee só abre a página inicial
            return ("https://lmdee.link/deep/muquirana-tech?url=" + urllib.parse.quote("https://www.lenovo.com/br/pt/", safe="")
                    + "&mdasc=telegram")
        return "https://lmdee.link/deep/muquirana-tech?url=" + urllib.parse.quote(p["url"], safe="") + "&mdasc=telegram"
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


def escolher(dados, n, postados):
    """Mistura num mesmo horário: primeiro as ofertas com veredito (FAIXAS), depois as que baixaram com histórico
    curto (quedas) e as promoções oficiais de jogos (até metade do horário). Não repete categoria no horário
    (jogos: não repete a loja)."""
    hoje = dt.date.today().toordinal()
    limite = hoje - REPETIR_DIAS
    recentes = {k for k, d in postados.items() if _dia(d) > limite and not k.startswith("fam:")}
    familias_hoje = {k for k, d in postados.items() if k.startswith("fam:") and _dia(d) >= hoje}
    escolhidos, chaves = [], set()
    chave = lambda p: f"game:{p['st']}" if p["cat"] == "game" else p["cat"]  # noqa: E731
    outros = [x for teto, minimo in FAIXAS for x in candidatos(dados, teto, minimo)] + quedas(dados)
    reserva_jogos = max(1, (n * 2) // 5)  # ~40% do horário para promoções de jogos (se houver)

    def pegar(lista, ate):
        for p, a in lista:
            if len(escolhidos) >= ate:
                return
            if (p["id"] in recentes or nome_chave(p) in recentes or familia(p) in familias_hoje or chave(p) in chaves
                    or any(p["id"] == e[0]["id"] or familia(p) == familia(e[0]) or nome_chave(p) == nome_chave(e[0])
                           for e in escolhidos)):
                continue
            escolhidos.append((p, a))
            chaves.add(chave(p))
    pegar(outros, n - reserva_jogos)
    pegar(jogos(dados), n)
    pegar(outros, n)  # faltaram jogos: completa com o resto
    return escolhidos


def texto(p, a, loja):
    e = html.escape
    if a.get("tipo") == "jogo":
        selo = "🎮 <b>Promoção de jogo</b>"
    elif a.get("tipo") == "queda":
        selo = "📉 <b>Baixou de preço</b>"
    else:
        selo = ("🟢 <b>Até o Muquirana compra</b>" if a["up"] <= 0.02 else "🔵 <b>Muquirana aprova</b>") +             (" · Black Firmeza" if a["vs"] <= -0.08 else "")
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
    escolha = escolher(dados, a.n, postados)
    if not escolha:
        print("Nenhuma oferta boa de verdade agora: nada a postar.")
        return
    canal = os.environ.get("TELEGRAM_CANAL", "")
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
        print(f"postado: {p['n'][:70]}")
    if a.cmd == "postar":
        ESTADO.parent.mkdir(exist_ok=True)
        ESTADO.write_text(json.dumps(postados, ensure_ascii=False, indent=0), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
