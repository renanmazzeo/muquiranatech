"""Mascote do MuquiranaTech: etiqueta neon com visor de pixels (aprovado pelo dono em 10-11/12/2026).

BONECO = <svg> articulado para animar por JS: grupos fio, pe_e, pe_d, br_e, br_d (braço direito segura a lupa: #lupa),
cara (tela) com olhos o_<pose> e bocas b_<pose> (apresenta, desconfiado, comemora, bravo, surpreso; boca extra "fala").
Coordenadas da etiqueta: 0..220 x 0..310 (viewBox -80 -40 380 380). Use em um div quadrado (ex.: 520x520).
"""
CY, LI, RD = "#00e5ff", "#a6ff3b", "#ff4d6d"
G = 'filter="url(#gl)"'

# ---------- boneco articulado (coordenadas da etiqueta: 0..220 x 0..310) ----------
def pix(mapa,x0,y0,cor,p=6.5,g=1.9):
    o=""
    for j,lin in enumerate(mapa):
        for i,ch in enumerate(lin):
            if ch=="#": o+=f'<rect x="{x0+i*(p+g):.1f}" y="{y0+j*(p+g):.1f}" width="{p}" height="{p}" rx="1.6" fill="{cor}"/>'
    return o
def lg(m): return len(m[0])*8.4-1.9
TX,TY,TW,TH=57,120,106,100; CX=TX+TW/2
OLHOS={"apresenta":(["#","#","#","#"],["#","#","#","#"]),"desconfiado":(["...","...","###"],["#","#","#","#"]),
       "comemora":([".#.","#.#"],[".#.","#.#"]),"bravo":(["#..",".#.","..#"],["..#",".#.","#.."]),"surpreso":(["###","#.#","###"],["###","#.#","###"])}
BOCAS={"apresenta":["#......#",".######."],"desconfiado":["...##...","###..###"],"comemora":["########",".######."],
       "bravo":[".######.","#......#"],"fala":[".######.","#......#",".######."],"surpreso":["..##..","#....#","..##.."]}
def olhos(k,cor):
    e,d=OLHOS[k]; return pix(e,CX-22-lg(e)/2,TY+20,cor)+pix(d,CX+22-lg(d)/2,TY+20,cor)
def boca(k,cor):
    b=BOCAS[k]; return pix(b,CX-lg(b)/2,TY+TH-34,cor)
def tela():
    lin="".join(f'<line x1="{TX+6}" x2="{TX+TW-6}" y1="{TY+4+i*5}" y2="{TY+4+i*5}" stroke="{CY}" stroke-opacity=".08" stroke-width="1.6"/>' for i in range(TH//5))
    return f'<rect x="{TX}" y="{TY}" width="{TW}" height="{TH}" rx="18" fill="#02161b" stroke="{CY}" stroke-opacity=".55" stroke-width="3"/>{lin}'
def membro(id_,d,cx,cy,extra=""):
    return f'<g id="{id_}" style="transform-origin:{cx}px {cy}px"><path d="{d}" stroke="{CY}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round" fill="none" {G}/>{extra}</g>'
LUPA=f'<g id="lupa" opacity="0"><path d="M0 0 L22 -22" stroke="{LI}" stroke-width="10" stroke-linecap="round" {G}/><circle cx="40" cy="-40" r="22" fill="rgba(0,229,255,.18)" stroke="{CY}" stroke-width="8" {G}/></g><circle r="7" fill="{CY}"/>'
caras="".join(f'<g id="o_{k}" opacity="0">{olhos(k,RD if k=="bravo" else LI)}</g>' for k in OLHOS)+\
      "".join(f'<g id="b_{k}" opacity="0">{boca(k,RD if k=="bravo" else LI)}</g>' for k in BOCAS)
BONECO=f'''<svg viewBox="-80 -40 380 380" width="100%" height="100%" style="overflow:visible">
<defs><linearGradient id="gb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CY}" stop-opacity=".30"/><stop offset="1" stop-color="{CY}" stop-opacity=".06"/></linearGradient>
<filter id="gl" filterUnits="userSpaceOnUse" x="-200" y="-200" width="700" height="700"><feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<g id="fio" style="transform-origin:110px 80px"><path d="M110 77 C 104 35, 140 18, 150 45 C 156 62, 140 70, 133 58" stroke="{LI}" stroke-width="7" fill="none" stroke-linecap="round" {G}/></g>
{membro("pe_e","M85 262 v38 h-18",85,262)}{membro("pe_d","M135 262 v38 h18",135,262)}
{membro("br_e","M48 172 L-4 172",48,172)}{membro("br_d","M172 172 L224 172",172,172,'<g transform="translate(224 172)">'+LUPA+'</g>')}
<path d="M45 100 L110 38 L175 100 V245 a22 22 0 0 1 -22 22 H67 a22 22 0 0 1 -22 -22 Z" fill="#06080d"/><path d="M45 100 L110 38 L175 100 V245 a22 22 0 0 1 -22 22 H67 a22 22 0 0 1 -22 -22 Z" fill="url(#gb)" stroke="{CY}" stroke-width="9" stroke-linejoin="round" {G}/>
<circle cx="110" cy="88" r="11" fill="#06080d" stroke="{LI}" stroke-width="7"/>
<g id="cara">{tela()}<g {G}>{caras}</g></g></svg>'''
