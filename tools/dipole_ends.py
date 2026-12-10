#!/usr/bin/env python3
"""Draw how to tie the dipole wire to the end and centre insulators (wrap with a tail, no knots).

Valid for any wire dipole (20.1 MHz here, 40 m on the WTS beacon).

    python3 tools/dipole_ends.py docs/dipole-ends.svg
"""
import sys

W, H = 1400, 1180
o = []
A = o.append
A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
  'font-family="Arial, Helvetica, sans-serif" font-size="14">')
A('<title>Fixação do fio nos isoladores</title>')
A(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')

WIRE, ROPE, INS = "#1d2430", "#b5651d", "#f3efe6"
RED, BLUE, GREY = "#d62728", "#1f5fa8", "#55606e"


def text(x, y, s, size=12.5, anchor="start", bold=False, color="#1d2430"):
    fw = ' font-weight="bold"' if bold else ''
    A(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}"{fw} '
      f'stroke="#ffffff" stroke-width="4" paint-order="stroke">{s}</text>')


def panel(x, y, w, h, title, sub=""):
    A(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#fafbfc" stroke="#c9ced6" stroke-width="1.5"/>')
    text(x + w / 2, y + 26, title, 15, "middle", True)
    if sub:
        text(x + w / 2, y + 44, sub, 12, "middle", False, GREY)


def insulator(cx, cy, w=90, h=34, holes=(-30, 30)):
    A(f'<rect x="{cx-w/2}" y="{cy-h/2}" width="{w}" height="{h}" rx="{h/2}" fill="{INS}" stroke="#8a7f6a" stroke-width="2"/>')
    for dx in holes:
        A(f'<circle cx="{cx+dx}" cy="{cy}" r="7" fill="#ffffff" stroke="#8a7f6a" stroke-width="2"/>')


def wrap(x1, x2, y, turns, color=WIRE):
    """Tail wrapped around the wire between x1 and x2 (x1 < x2)."""
    step = (x2 - x1) / turns
    for i in range(turns):
        a = x1 + i * step
        A(f'<path d="M{a} {y-9} L{a+step*0.6} {y+9}" stroke="{color}" stroke-width="3.5" stroke-linecap="round"/>')


def tape(x, y, w=22):
    A(f'<rect x="{x-w/2}" y="{y-10}" width="{w}" height="20" rx="3" fill="#222"/>')


A(f'<text x="{W/2}" y="40" text-anchor="middle" font-size="21" font-weight="bold">Como prender o fio do dipolo nos isoladores (sem nó no fio)</text>')
A(f'<text x="{W/2}" y="64" text-anchor="middle" font-size="13" fill="{GREY}">Vale para o dipolo de 20,1 MHz do radio-shams e para o de 40 m do WTS.  '
  'O fio dá a volta no isolador e o rabicho é enrolado nele mesmo; a corda é que leva a força.</text>')

# ===================== overview =====================
panel(30, 80, W - 60, 300, "Visão geral")
y = 200
A(f'<path d="M60 {y-40} L150 {y}" stroke="{ROPE}" stroke-width="4" stroke-dasharray="10 4"/>')
A(f'<path d="M1340 {y-40} L1250 {y}" stroke="{ROPE}" stroke-width="4" stroke-dasharray="10 4"/>')
text(70, y - 50, "corda até o suporte", 12, "start", False, ROPE)
text(1330, y - 50, "corda até o suporte", 12, "end", False, ROPE)
insulator(190, y)
insulator(1210, y)
insulator(700, y, 110, 40, (-40, 40))
A(f'<path d="M220 {y} H655 M745 {y} H1180" stroke="{WIRE}" stroke-width="4"/>')
wrap(232, 290, y, 6)
wrap(1110, 1168, y, 6)
wrap(600, 650, y, 5)
wrap(750, 800, y, 5)
text(190, y + 40, "isolador da ponta", 12, "middle", True)
text(1210, y + 40, "isolador da ponta", 12, "middle", True)
text(700, y - 30, "isolador central", 12, "middle", True)
A(f'<path d="M700 {y+20} V{y+140}" stroke="#111" stroke-width="7"/>')
for i in range(3):
    A(f'<rect x="{688}" y="{y+40+i*22}" width="24" height="16" rx="4" fill="#555"/>')
text(714, y + 118, "coaxial preso ao isolador", 12)
text(714, y + 134, "+ choke logo abaixo", 12)
# measurement
for x1, x2 in ((220, 660), (740, 1180)):
    A(f'<path d="M{x1} {y+60} H{x2} M{x1} {y+52} V{y+68} M{x2} {y+52} V{y+68}" stroke="{BLUE}" stroke-width="1.5"/>')
text(440, y + 54, "comprimento do braço", 13, "middle", True, BLUE)
text(440, y + 86, "medido do furo do isolador central até o furo do isolador da ponta", 12, "middle", False, BLUE)
text(960, y + 54, "comprimento do braço", 13, "middle", True, BLUE)
text(960, y + 86, "20,1 MHz: corte 3,70 m (ajuste ~3,55)  |  40 m: corte ~10,5 m", 12, "middle", False, BLUE)
text(W / 2, 360, "Os dois braços iguais.  O rabicho dobrado não conta no comprimento.", 12, "middle", False, GREY)

# ===================== detail: end =====================
px, py, pw, ph = 30, 400, 440, 440
panel(px, py, pw, ph, "1. Ponta do fio no isolador", "vista de cima, ampliada")
cy = py + 170
insulator(px + 130, cy, 130, 48, (-42, 42))
# rope with bowline loop on the left hole
A(f'<path d="M{px+88} {cy} C{px+60} {cy-40} {px+40} {cy-40} {px+40} {cy} C{px+40} {cy+30} {px+70} {cy+30} {px+88} {cy}" '
  f'stroke="{ROPE}" stroke-width="5" fill="none"/>')
A(f'<path d="M{px+40} {cy-10} L{px+16} {cy-70}" stroke="{ROPE}" stroke-width="5" stroke-dasharray="10 4"/>')
text(px + 26, cy + 60, "corda com nó", 12, "start", True, ROPE)
text(px + 26, cy + 75, "lais de guia", 12, "start", False, ROPE)
# wire through the right hole and folded back
hx = px + 172
A(f'<path d="M{px+420} {cy} H{hx+8}" stroke="{WIRE}" stroke-width="5"/>')
A(f'<path d="M{hx+8} {cy} C{hx-12} {cy} {hx-12} {cy-22} {hx+10} {cy-22} H{hx+60}" stroke="{WIRE}" stroke-width="5" fill="none"/>')
A(f'<path d="M{hx+60} {cy-22} C{hx+75} {cy-22} {hx+78} {cy-6} {hx+84} {cy}" stroke="{WIRE}" stroke-width="5" fill="none"/>')
wrap(hx + 80, hx + 170, cy, 7)
tape(hx + 182, cy)
text(hx + 125, cy - 34, "5-8 voltas firmes", 12.5, "middle", True)
text(hx + 170, cy + 34, "fita isolante ou", 12, "middle")
text(hx + 170, cy + 49, "abraçadeira preta", 12, "middle")
text(px + 418, cy - 10, "braço", 12, "end", True)
# measure mark
A(f'<path d="M{hx} {cy+16} V{cy+105}" stroke="{RED}" stroke-width="1.5" stroke-dasharray="4 3"/>')
text(hx - 120, cy + 100, "a medida termina aqui (no furo)", 12, "start", True, RED)
A(f'<path d="M{hx+10} {cy-60} H{hx+182}" stroke="{GREY}" stroke-width="1.2"/>')
A(f'<path d="M{hx+10} {cy-66} V{cy-54} M{hx+182} {cy-66} V{cy-54}" stroke="{GREY}" stroke-width="1.2"/>')
text(hx + 96, cy - 68, "rabicho de 10-15 cm", 12, "middle", False, GREY)
steps = ["1) Marque a medida do braço no fio.",
         "2) Passe pelo furo até a marca e dobre de volta.",
         "3) Enrole o rabicho no próprio fio (5-8 voltas).",
         "4) Trave a ponta com fita ou abraçadeira.",
         "Não precisa descascar: na ponta não passa corrente.",
         "Nunca dê nó no fio: ele quebra na dobra com o vento."]
for i, s in enumerate(steps):
    text(px + 20, py + 310 + i * 21, s, 12.5, "start", i == 5, RED if i == 5 else "#1d2430")

# ===================== detail: centre =====================
px, py, pw, ph = 485, 400, 440, 440
panel(px, py, pw, ph, "2. Centro: força na volta, não na solda", "isolador central visto de frente")
cx, cy = px + 220, py + 150
A(f'<rect x="{cx-110}" y="{cy-40}" width="220" height="80" rx="10" fill="{INS}" stroke="#8a7f6a" stroke-width="2"/>')
for dx in (-85, 85):
    A(f'<circle cx="{cx+dx}" cy="{cy-15}" r="7" fill="#ffffff" stroke="#8a7f6a" stroke-width="2"/>')
for dx in (-14, 14):
    A(f'<circle cx="{cx+dx}" cy="{cy+24}" r="4" fill="#ffffff" stroke="#8a7f6a" stroke-width="1.5"/>')
for sgn in (-1, 1):
    hx = cx + sgn * 85
    A(f'<path d="M{cx+sgn*205} {cy-15} H{hx}" stroke="{WIRE}" stroke-width="5"/>')
    A(f'<path d="M{hx} {cy-15} C{hx-sgn*14} {cy-15} {hx-sgn*14} {cy+2} {hx} {cy+2} H{hx+sgn*30}" stroke="{WIRE}" stroke-width="4" fill="none"/>')
    a, b = sorted((hx + sgn * 30, hx + sgn * 90))
    wrap(a, b, cy - 8, 5)
    # stripped lead to the coax
    A(f'<path d="M{hx-sgn*2} {cy+2} C{hx-sgn*20} {cy+30} {cx+sgn*30} {cy+50} {cx+sgn*8} {cy+70}" stroke="#c8792a" stroke-width="3" fill="none"/>')
text(cx - 205, cy - 26, "braço", 12, "start", True)
text(cx + 205, cy - 26, "braço", 12, "end", True)
# coax
A(f'<rect x="{cx-12}" y="{cy+70}" width="24" height="16" fill="#9aa0a6"/>')
A(f'<path d="M{cx} {cy+86} V{cy+230}" stroke="#111" stroke-width="10"/>')
A(f'<path d="M{cx-14} {cy+110} H{cx+14}" stroke="#111" stroke-width="4"/>')
text(cx + 22, cy + 114, "abraçadeira prende o coaxial", 12)
text(cx + 22, cy + 129, "nos 2 furinhos do isolador", 12)
text(cx - 30, cy + 66, "vivo", 11.5, "end", True, "#c8792a")
text(cx + 30, cy + 66, "malha", 11.5, "start", True, GREY)
text(cx + 22, cy + 160, "soldas cobertas com", 12)
text(cx + 22, cy + 175, "fita autofusão + fita isolante", 12)
for i in range(3):
    A(f'<rect x="{cx-15}" y="{cy+190+i*14}" width="30" height="11" rx="3" fill="#555"/>')
text(cx - 24, cy + 210, "choke", 12, "end", True)
text(px + 20, py + ph - 52, "Cada braço dá a volta no furo e é enrolado como na ponta;", 12.5)
text(px + 20, py + ph - 34, "só a sobra descascada vai à solda, com folga (sem esticar).", 12.5)
text(px + 20, py + ph - 16, "Assim o vento e o peso do coaxial não puxam a solda.", 12.5)

# ===================== detail: adjust + insulators =====================
px, py, pw, ph = 940, 400, 430, 440
panel(px, py, pw, ph, "3. Ajuste pelo rabicho e isoladores", "sem cortar o fio")
cy = py + 110
for k, (lbl, extra) in enumerate((("antes", 0), ("ROE mínima abaixo da frequência:", 40))):
    yy = cy + k * 95
    insulator(px + 70, yy, 90, 30, (-28, 28))
    A(f'<path d="M{px+410} {yy} H{px+98}" stroke="{WIRE}" stroke-width="4"/>')
    A(f'<path d="M{px+98} {yy} C{px+84} {yy} {px+84} {yy-16} {px+100} {yy-16} H{px+130+extra}" stroke="{WIRE}" stroke-width="4" fill="none"/>')
    wrap(px + 132 + extra, px + 200 + extra, yy, 5)
    tape(px + 212 + extra, yy, 18)
    text(px + 30, yy - 26, lbl, 12, "start", True)
text(px + 30, cy + 95 + 34, "braço comprido: desenrole, puxe mais fio pelo furo", 12)
text(px + 30, cy + 95 + 50, "(o rabicho fica maior) e enrole de novo.", 12)
text(px + 30, cy + 95 + 66, "Só corte a sobra quando a ROE estiver certa.", 12, "start", True)
iy = py + 300
text(px + 20, iy, "Isoladores baratos:", 13, "start", True)
for i, s in enumerate(["porcelana tipo ovo ou plástico para antena (R$ 5-10);",
                       "caseiro: tábua de corte de polipropileno ou um",
                       "pedaço de cano de PVC de ~8 cm com um furo em cada",
                       "ponta (lixe as bordas do furo para não cortar o fio).",
                       "Fio: cabo flexível de cobre 1,5-2,5 mm², capa preta."]):
    text(px + 20, iy + 22 + i * 20, s, 12.5)

# ===================== bowline =====================
A(f'<rect x="30" y="860" width="{W-60}" height="300" rx="8" fill="#fbf7ef" stroke="#d8c7a3" stroke-width="1.5"/>')
text(W / 2, 888, "Nó lais de guia (bowline) na corda: não corre, não aperta e desata fácil", 15, "middle", True)
bx = [110, 430, 750, 1070]
captions = [("1. Faça uma volta pequena", "(o \"buraco\") na parte fixa da corda."),
            ("2. Passe a ponta por dentro", "da volta, de baixo para cima."),
            ("3. Contorne a parte fixa", "por trás."),
            ("4. Volte pelo mesmo buraco", "e puxe: a alça fica no isolador.")]
for i, x in enumerate(bx):
    by = 1000
    # standing part (fixed) going up
    A(f'<path d="M{x} {by+120} V{by-70}" stroke="{ROPE}" stroke-width="7" stroke-linecap="round"/>')
    text(x - 8, by - 80, "parte fixa", 11, "end", False, GREY)
    # small loop
    A(f'<ellipse cx="{x+14}" cy="{by}" rx="16" ry="20" fill="none" stroke="{ROPE}" stroke-width="7"/>')
    if i >= 1:
        A(f'<path d="M{x+70} {by+110} C{x+70} {by+60} {x+20} {by+40} {x+14} {by+5}" stroke="#d9a35b" stroke-width="7" fill="none" stroke-linecap="round"/>')
    if i >= 2:
        A(f'<path d="M{x+14} {by+5} C{x+10} {by-40} {x-20} {by-55} {x-30} {by-30} C{x-40} {by-10} {x-10} {by-30} {x+4} {by-14}" '
          f'stroke="#d9a35b" stroke-width="7" fill="none" stroke-linecap="round"/>')
    if i >= 3:
        A(f'<path d="M{x+4} {by-14} C{x+10} {by+20} {x+30} {by+50} {x+40} {by+110}" stroke="#d9a35b" stroke-width="7" fill="none" stroke-linecap="round"/>')
        A(f'<path d="M{x+70} {by+110} C{x+75} {by+140} {x+35} {by+140} {x+40} {by+110}" stroke="#d9a35b" stroke-width="7" fill="none"/>')
        text(x + 55, by + 155, "alça (no furo do isolador)", 11, "middle", True, ROPE)
    text(x + 90, by - 40, captions[i][0], 12.5, "start", True)
    text(x + 90, by - 22, captions[i][1], 12, "start")
text(W / 2, 1150, "Parte fixa = a corda que vai até o suporte.  Ponta = a sobra que passa pelo furo do isolador e forma a alça.",
     12, "middle", False, GREY)
A('</svg>')
open(sys.argv[1], "w", encoding="utf-8").write("\n".join(o) + "\n")
