"""Manda um vídeo pronto ao dono no Telegram, com as legendas de Instagram e TikTok (20/12/2026).

A legenda do Instagram vai como RESPOSTA ao vídeo e com o botão "📸 Publicar no Instagram": ao tocar, o robô
(alertas/worker.js) publica o Reel pela API oficial e troca o botão por "✅ Publicado". A do TikTok é só para copiar.
"""
import os

import requests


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
