"""Escolhe 1 dos Reels do cardápio de hoje e publica sozinho no Instagram (02/01/2027, pedido do dono: sem tempo de postar).

O reels.yml anota cada vídeo enviado ao dono (IG_ENVIADOS, uma linha JSON por vídeo: rótulo, file_id, legenda).
Preferência pelo dia da semana; o explicativo (o formato que mais deu certo: 400 views) entra 2 vezes por semana.
O Reel do site fica de fora (foi feito para narrar por cima). Se o preferido não saiu hoje, vai o próximo da lista.
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import telegram_dono  # noqa: E402

ORDEM = ["Explicativo", "Fraude", "Lista", "Top 5", "Promoção"]
# segunda ... domingo: o que vai primeiro
DIA = ["Explicativo", "Fraude", "Lista", "Explicativo", "Top 5", "Lista", "Fraude"]


def escolher(videos, hoje):
    preferido = DIA[hoje.weekday()]
    fila = [preferido] + [x for x in ORDEM if x != preferido]
    for chave in fila:
        for v in videos:
            if v["rotulo"].startswith(chave) or (chave == "Top 5" and v["rotulo"].startswith("Promoção")):
                return v
    return None


def main():
    arq = Path(os.environ.get("IG_ENVIADOS", ""))
    if not arq.is_file():
        print("nenhum vídeo enviado hoje")
        return
    videos = [json.loads(x) for x in arq.read_text(encoding="utf-8").splitlines() if x.strip()]
    videos = [v for v in videos if not v["rotulo"].startswith("Oferta do dia no site")]
    hoje = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).date()
    v = escolher(videos, hoje) or (videos[0] if videos else None)
    if not v:
        print("nenhum vídeo para publicar")
        return
    print(f"Reel do dia: {v['rotulo']}")
    telegram_dono.publicar_auto("REELS", [v["file_id"]], v["legenda"])


if __name__ == "__main__":
    main()
