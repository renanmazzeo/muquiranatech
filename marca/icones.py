"""Ícones desenhados do MuquiranaTech (no lugar de emojis nas imagens do Instagram).

Estilo da marca, igual ao logo: traço arredondado ciano (#00e5ff) com um degradê leve por dentro e detalhes em
verde-limão (#a6ff3b). Grade de 64x64. Uso: icone("natal", 220) devolve o <svg> pronto para colocar no HTML.
Ícone das temporadas: icone_temporada(tg.temporada()) ("firmeza" fora de temporada).
"""
CY, LI = "#00e5ff", "#a6ff3b"
_n = [0]  # cada ícone precisa de um id de degradê próprio (vários na mesma página)

# corpo (traço ciano com degradê por dentro) e detalhes (verde-limão), por ícone
ICONES = {
    "natal": (  # árvore de Natal com estrela e bolinhas
        ['M32 17 20 31.5h6.5L15 45h9.5L10.5 57.5h43L39.5 45H49L37.5 31.5H44z', 'M28.5 57.5v5h7v-5'],
        ['F:M32 3.2l2.7 5.4 6 .9-4.35 4.2 1 5.9L32 16.8l-5.35 2.8 1-5.9-4.35-4.2 6-.9z',
         'F:C27 39.5 2.6', 'F:C38 37 2.6', 'F:C30.5 50.5 2.6', 'F:C42 52 2.6']),
    "black": (  # sacola de compras com %
        ['M13 22h38l-3.2 35H16.2z', 'M24 22v-4.5a8 8 0 0 1 16 0V22'],
        ['C25.5 33.5 3.2', 'C38.5 46.5 3.2', 'M39.5 31 24.5 49']),
    "cyber": (  # notebook com raio
        ['M13 14h38a3 3 0 0 1 3 3v26H10V17a3 3 0 0 1 3-3z', 'M5 47h54l-3 6H8z'],
        ['F:M35 18.5 26 31h6.5l-2 9 9-12.5H33z']),
    "maes": (  # tulipa
        ['M19 13c4 3.5 8.5 5 13 1 4.5 4 9 2.5 13-1v12.5a13 13 0 0 1-26 0z'],
        ['M32 38.5V60', 'M32 52c-6.5 0-11.5-4-12.5-10.5 6.5 0 11.5 4 12.5 10.5z',
         'M32 48c6.5 0 11.5-4 12.5-10.5-6.5 0-11.5 4-12.5 10.5z']),
    "pais": (  # gravata
        ['M27 11h10l-2.2 7h-5.6z', 'M29.2 18 23 48l9 9.5 9-9.5-6.2-30z'],
        ['M19 5l8 6', 'M45 5l-8 6', 'M26.5 33.5l10-7', 'M25 42l13.5-9.5']),
    "namorados": (  # coração com brilho
        ['M32 55C17.5 45 9 36.5 9 26.5a11.5 11.5 0 0 1 23-5.5 11.5 11.5 0 0 1 23 5.5C55 36.5 46.5 45 32 55z'],
        ['M52 4v9', 'M47.5 8.5h9']),
    "gamer": (  # controle de videogame
        ['M19 19h26c7 0 11.2 6 12.4 14l2 12.5c.9 6.2-5.4 9.2-9.6 5L44 44H20l-5.8 6.5c-4.2 4.2-10.5 1.2-9.6-5L6.6 33C7.8 25 12 19 19 19z'],
        ['M20 28v9.5', 'M15.25 32.75h9.5', 'F:C42.5 29.5 2.6', 'F:C48.5 35 2.6']),
    "criancas": (  # ursinho de pelúcia
        ['C18.5 18 6.5', 'C45.5 18 6.5', 'H:C32 35 19'],
        ['C32 42 6.5', 'F:C25 31 2.3', 'F:C39 31 2.3', 'F:C32 39.5 2']),
    "brasil": (  # bandeira
        ['M12 13h40a4 4 0 0 1 4 4v30a4 4 0 0 1-4 4H12a4 4 0 0 1-4-4V17a4 4 0 0 1 4-4z', 'C32 32 7'],
        ['M32 17.5 50 32 32 46.5 14 32z', 'M25.3 30.2c4.5-1.6 9.4-1.2 13.4 1.4']),
    "aulas": (  # mochila
        ['M15 25a11 11 0 0 1 11-11h12a11 11 0 0 1 11 11v29a4 4 0 0 1-4 4H19a4 4 0 0 1-4-4z',
         'M26 14v-3.5a6 6 0 0 1 12 0V14'],
        ['M22 39h20v13H22z', 'M22 45h20', 'M29.5 45v3']),
    "consumidor": (  # carrinho de compras
        ['M5 11h7.5l6.5 31h30l5.5-20H16.6'],
        ['C24 51.5 4', 'C44.5 51.5 4', 'M27 31.5l4.5 4.5 9-9']),
    "firmeza": (  # selo com ✓ (fora de temporada: "Firmeza do Muquirana")
        ['C32 27 19.5'],
        ['M23 31.5 29 37.5 41.5 24', 'M23.5 44.5 19 58l7.5-3 4 6.5 3.5-14', 'M40.5 44.5 45 58l-7.5-3-4 6.5-3.5-14']),
    # temas das ofertas (capas dos stories, Reels e carrossel)
    "destaques": (  # estrela com brilho
        ['M32 7l7.4 15 16.6 2.4-12 11.7 2.8 16.5L32 44.8l-14.8 7.8 2.8-16.5-12-11.7 16.6-2.4z'],
        ['M54 4v8', 'M50 8h8', 'M9 46v6', 'M6 49h6']),
    "pechincha": (  # moeda com cifrão
        ['C32 32 24'],
        ['C32 32 18', 'M39 24.5c-1.6-2.4-4.3-3.8-7.3-3.8-4.2 0-7.2 2.3-7.2 5.5 0 7.6 15 4.6 15 11.8 0 3.3-3.2 5.6-7.6 5.6-3.4 0-6.3-1.4-8-3.9',
         'M32 15.5v33']),
    "abaixo100": (  # etiqueta de preço com seta para baixo
        ['M35 7h17a5 5 0 0 1 5 5v17L30.5 55.5a3 3 0 0 1-4.2 0L8.5 37.7a3 3 0 0 1 0-4.2z'],
        ['C46 18 3.6', 'M31 27v17', 'M24.5 37.5 31 44l6.5-6.5']),
    "historia": (  # gráfico caindo até o menor preço
        ['M9 8v47h47'],
        ['M15 17l10 10 8-5 13 19', 'F:C46 41 3.6']),
    "descontos": (  # selo de % (desconto)
        ['M32 5l6.2 4.6 7.6-.9 3 7.1 7.1 3-.9 7.6L59.6 32 55 38.2l.9 7.6-7.1 3-3 7.1-7.6-.9L32 59.6 25.8 55l-7.6.9-3-7.1-7.1-3 .9-7.6L4.4 32 9 25.8l-.9-7.6 7.1-3 3-7.1 7.6.9z'],
        ['C25 25 4', 'C39 39 4', 'M41 23 23 41']),
    "procurados": (  # lupa com tendência subindo
        ['C27 27 17', 'M39.5 39.5 56 56'],
        ['M18 32l6-6 5 5 8-9', 'M31 22h6v6']),
    "jogos": None,  # = "gamer"
    "fraude": (  # lupa de detetive com "!"
        ['C27 27 17', 'M39.5 39.5 56 56'],
        ['M27 17v13', 'F:C27 36.5 2.6']),
    # ícones pequenos, no meio do texto (no lugar de 🏷️ 📉 🏆 👇 🔗 ✅)
    "etiqueta": (['M35 7h17a5 5 0 0 1 5 5v17L30.5 55.5a3 3 0 0 1-4.2 0L8.5 37.7a3 3 0 0 1 0-4.2z'], ['C46 18 4']),
    "queda": (['M6 14l18 19 10-9 22 22'], ['M42 46h14V32']),
    "trofeu": (['M20 9h24v15a12 12 0 0 1-24 0z', 'M20 13h-6.5a7 7 0 0 0 7 11', 'M44 13h6.5a7 7 0 0 1-7 11'],
               ['M32 36v10', 'M23 55h18', 'M26 46h12v9H26z']),
    "baixo": (['C32 32 25'], ['M32 18v27', 'M21.5 34.5 32 45l10.5-10.5']),
    "link": (['M27.5 36.5l9-9', 'M30 20.5l4.5-4.5a9 9 0 0 1 13 13L43 33.5', 'M34 43.5 29.5 48a9 9 0 0 1-13-13L21 30.5'], []),
    "ok": (['C32 32 25'], ['M21 32.5l7.5 7.5 14.5-16']),
}
ICONES["jogos"] = ICONES["gamer"]
ICONES["selo"] = ICONES["firmeza"]
ICONES["upgrade"] = (  # placa de vídeo com 2 ventoinhas (12/12)
    ['M8 17h46a3 3 0 0 1 3 3v24a3 3 0 0 1-3 3H8z', 'M8 12v42', 'M17 47v6h24v-6'],
    ['C23 32 8.5', 'C43 32 8.5', 'M23 32V26.5M23 32l4.8 2.8M23 32l-4.8 2.8', 'M43 32V26.5M43 32l4.8 2.8M43 32l-4.8 2.8'])
ICONES["imp3d"] = (  # impressora 3D imprimindo uma peça (16/12)
    ['M10 9h44v6H10z', 'M14 15v39', 'M50 15v39', 'M7 54h50v4H7z', 'M19 45h26v4H19z', 'M25 20h14v9H25z', 'M29.5 29h5l-2.5 4z'],
    ['M24 45l4.5-8h7l4.5 8', 'M39 24c6 0 7-7 13-7', 'M28 41h8'])
ICONES["perifericos"] = (  # headset gamer com microfone (12/12)
    ['M12 36v-5a20 20 0 0 1 40 0v5', 'M9 35h7a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H9a3 3 0 0 1-3-3V38a3 3 0 0 1 3-3z',
     'M55 35h-7a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h7a3 3 0 0 0 3-3V38a3 3 0 0 0-3-3z'],
    ['M14 52c2 6 8 8 15 7.5', 'F:C31.5 59.4 2.6', 'M10 40v6', 'M54 40v6'])


def _forma(d, cor, sw, fill, preenche=False):
    """'C x y r' = círculo, 'F:' = preenchido com a cor, 'H:' = tapa o que está atrás (cabeça do ursinho)."""
    tapa = d.startswith("H:")
    cheio = d.startswith("F:") or preenche
    d = d.split(":", 1)[1] if d[:2] in ("F:", "H:") else d
    f = cor if cheio else fill
    st = f' stroke="{cor}" stroke-width="{sw}"' if not cheio else f' stroke="{cor}" stroke-width="1.2"'
    if tapa:
        f = "#0a1018"
    if d.startswith("C"):
        x, y, r = d[1:].split()
        el = f'<circle cx="{x}" cy="{y}" r="{r}" fill="{f}"{st}/>'
        if tapa:  # fundo escuro + o degradê por cima
            el = f'<circle cx="{x}" cy="{y}" r="{r}" fill="#0a1018"/>' + f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"{st}/>'
        return el
    return f'<path d="{d}" fill="{f}"{st}/>'


def icone(k, tam=220, brilho=True, traco=2.8):
    corpo, detalhes = ICONES[k]
    _n[0] += 1
    g = f"mq{_n[0]}"
    defs = (f'<defs><linearGradient id="{g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" '
            f'stop-opacity=".32"/><stop offset="1" stop-color="{CY}" stop-opacity=".04"/></linearGradient></defs>')
    partes = [_forma(d, CY, traco, f"url(#{g})" if not d.startswith("M") or d.endswith("z") else "none") for d in corpo]
    partes += [_forma(d, LI, traco, "none") for d in detalhes]
    sombra = ' style="filter:drop-shadow(0 0 22px rgba(0,229,255,.28))"' if brilho else ""
    return (f'<svg viewBox="0 0 64 64" width="{tam}" height="{tam}" fill="none" stroke-linecap="round" '
            f'stroke-linejoin="round"{sombra}>{defs}{"".join(partes)}</svg>')


def inline(k, cor_brilho=".35"):
    """Ícone do tamanho da letra, para ficar no meio de uma frase (no lugar de um emoji)."""
    s = icone(k, 64, brilho=False, traco=4.6)
    return s.replace('width="64" height="64"', f'width="1.05em" height="1.05em" style="vertical-align:-0.16em;'
                     f'filter:drop-shadow(0 0 6px rgba(0,229,255,{cor_brilho}))"', 1)


def icone_tema(tema, tam=220):
    """Ícone grande da capa de um tema (stories, Reels, carrossel). "firmeza" usa o da temporada."""
    if tema == "firmeza":
        import telegram_ofertas as tg  # noqa: PLC0415
        return icone_temporada(tg.temporada(), tam)
    return icone(tema if tema in ICONES else "destaques", tam)


def icone_temporada(t, tam=220):
    """t = tg.temporada() (dict com "k") ou None."""
    k = t["k"] if t else "firmeza"
    return icone(k if k in ICONES else "firmeza", tam)
