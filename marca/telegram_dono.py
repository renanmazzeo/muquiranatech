"""Manda um vídeo pronto ao dono no Telegram, com as legendas de Instagram e TikTok (20/12/2026).

A legenda do Instagram vai como RESPOSTA ao vídeo e com o botão "📸 Publicar no Instagram": ao tocar, o robô
(alertas/worker.js) publica o Reel pela API oficial e troca o botão por "✅ Publicado". A do TikTok é só para copiar.
"""
import hashlib
import json
import os

import requests

WORKER = os.environ.get("IG_WORKER", "https://muquirana-alertas.renanmazzeo.workers.dev")


def publicar_auto(tipo, arquivos, legenda=""):
    """Publica sozinho no Instagram (02/01/2027): REELS (1 vídeo), STORIES (várias imagens) ou CARROSSEL (até 10).
    `arquivos` são os file_id do Telegram (o Worker repassa os arquivos ao Instagram). Nunca derruba o robô: se der
    erro, o Worker avisa o dono e o conteúdo continua no Telegram para postar à mão."""
    chave = _chave()
    try:
        r = requests.post(WORKER + "/ig/auto", headers={"x-chave": chave}, timeout=120,
                          json={"tipo": tipo, "arquivos": list(arquivos), "legenda": legenda})
        j = r.json()
        print(f"Instagram automático ({tipo}): {'ok' if j.get('ok') else 'não: ' + str(j.get('erro'))}")
        return bool(j.get("ok"))
    except Exception as e:  # noqa: BLE001
        print(f"Instagram automático ({tipo}) falhou: {e}")
        return False


def _chave():
    return hashlib.sha256((os.environ["TELEGRAM_BOT_TOKEN"] + "|ig|auto").encode()).digest()[:16].hex()


def guardar_links(titulo, escolha, info):
    """Guarda no robô (alertas/worker.js) os links das ofertas de uma publicação automática (02/01/2027): a API do
    Instagram não põe figurinha de link no story nem link clicável no carrossel, então a bio aponta para
    muquiranatech.com.br/insta, que mostra estas ofertas na mesma ordem das imagens. Nunca derruba o robô."""
    import telegram_ofertas as tg
    itens = []
    for p, _ in escolha:
        loja = info.get(p["st"], {"nome": p["st"]})
        itens.append({"n": p["n"][:120], "preco": tg.reais(p["cur"]), "loja": loja["nome"], "img": p.get("img") or "",
                      "ir": tg.via_contador(tg.link_loja(p, loja, "instagram"), p, "instagram"),
                      "hist": tg.SITE + "?o=instagram&p=" + p["id"]})
    try:
        r = requests.post(WORKER + "/ig/links", headers={"x-chave": _chave()}, json={"titulo": titulo, "itens": itens}, timeout=60)
        print(f"links da página /insta ({titulo}): {'ok' if r.ok else r.status_code}")
    except Exception as e:  # noqa: BLE001
        print(f"links da página /insta falharam: {e}")


def file_ids_fotos(resposta):
    """file_id da maior versão de cada foto de um sendMediaGroup."""
    return [m["photo"][-1]["file_id"] for m in resposta.json()["result"] if m.get("photo")]


def legenda_tiktok(txt):
    """No TikTok o link da legenda não é clicável: tira as linhas com link e manda para a bio."""
    linhas = [x for x in txt.split("\n") if "http" not in x]
    txt = "\n".join(linhas).replace("Histórico de qualquer produto: muquiranatech.com.br", "Histórico de qualquer produto: link na bio")
    txt = txt.replace("no nosso Telegram (link na bio)", "no nosso Telegram").replace("#muquiranatech", "#muquiranatech #fyp")
    while "\n\n\n" in txt:
        txt = txt.replace("\n\n\n", "\n\n")
    return txt


def enviar_video(arquivo, rotulo, insta, tiktok=None, antes=(), duracao=None):
    """Vídeo + (textos extras, ex. roteiro) + legenda do Instagram com o botão + legenda do TikTok."""
    api = f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/"
    dono = os.environ["TELEGRAM_DONO"]
    dados = {"chat_id": dono, "supports_streaming": "true", "width": 1080, "height": 1920,
             "caption": f"🎬 {rotulo}\nToque em \"Publicar no Instagram\" na legenda abaixo, ou poste à mão com uma música em alta."}
    if duracao:
        dados["duration"] = int(duracao)
    with open(arquivo, "rb") as f:
        r = requests.post(api + "sendVideo", data=dados, files={"video": (os.path.basename(arquivo), f, "video/mp4")}, timeout=180)
    r.raise_for_status()
    msg = r.json()["result"]["message_id"]
    if os.environ.get("IG_ENVIADOS"):  # o reels.yml escolhe 1 destes para publicar sozinho no fim do cardápio
        with open(os.environ["IG_ENVIADOS"], "a", encoding="utf-8") as f:
            f.write(json.dumps({"rotulo": rotulo, "file_id": r.json()["result"]["video"]["file_id"], "legenda": insta},
                               ensure_ascii=False) + "\n")
    for t in antes:
        requests.post(api + "sendMessage", json={"chat_id": dono, "text": t, "link_preview_options": {"is_disabled": True}},
                      timeout=60).raise_for_status()
    requests.post(api + "sendMessage", json={
        "chat_id": dono, "text": "📸 INSTAGRAM\n\n" + insta, "link_preview_options": {"is_disabled": True},
        "reply_parameters": {"message_id": msg, "allow_sending_without_reply": True},
        "reply_markup": {"inline_keyboard": [[{"text": "📸 Publicar no Instagram", "callback_data": "ig"}]]}},
        timeout=60).raise_for_status()
    requests.post(api + "sendMessage", json={"chat_id": dono, "text": "🎵 TIKTOK\n\n" + (tiktok or legenda_tiktok(insta)),
                  "link_preview_options": {"is_disabled": True}}, timeout=60).raise_for_status()
