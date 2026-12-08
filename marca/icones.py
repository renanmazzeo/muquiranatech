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
}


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


def icone(k, tam=220, brilho=True):
    corpo, detalhes = ICONES[k]
    _n[0] += 1
    g = f"mq{_n[0]}"
    defs = (f'<defs><linearGradient id="{g}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" '
            f'stop-opacity=".32"/><stop offset="1" stop-color="{CY}" stop-opacity=".04"/></linearGradient></defs>')
    partes = [_forma(d, CY, 2.8, f"url(#{g})" if not d.startswith("M") or d.endswith("z") else "none") for d in corpo]
    partes += [_forma(d, LI, 2.8, "none") for d in detalhes]
    sombra = ' style="filter:drop-shadow(0 0 22px rgba(0,229,255,.28))"' if brilho else ""
    return (f'<svg viewBox="0 0 64 64" width="{tam}" height="{tam}" fill="none" stroke-linecap="round" '
            f'stroke-linejoin="round"{sombra}>{defs}{"".join(partes)}</svg>')


def icone_temporada(t, tam=220):
    """t = tg.temporada() (dict com "k") ou None."""
    k = t["k"] if t else "firmeza"
    return icone(k if k in ICONES else "firmeza", tam)
