#!/usr/bin/env python3
"""Draw the 20.1 MHz dipole (side view, centre detail, top view, notes) as SVG.

    python3 tools/dipole.py docs/dipole-20m.svg
"""
import sys

F_MHZ = 20.1
HALF = 142.5 / F_MHZ / 2          # each arm, m (0.95 end effect)
HEIGHT = 300 / F_MHZ / 4          # lambda/4 above ground, m

W, H = 1400, 1090
S = 105                           # px per metre in the side view
o = []
A = o.append
A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
  'font-family="Arial, Helvetica, sans-serif" font-size="14">')
A('<title>Dipolo de 20,1 MHz</title>')
A(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
HALO = 'stroke="#ffffff" stroke-width="5" paint-order="stroke"'


def text(x, y, s, size=13, anchor="start", bold=False, color="#1d2430", halo=True):
    fw = ' font-weight="bold"' if bold else ''
    h = ' ' + HALO if halo else ''
    A(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}"{fw}{h}>{s}</text>')


def dim_h(x1, x2, y, label, sub=None, color="#1f5fa8"):
    A(f'<path d="M{x1} {y} H{x2} M{x1} {y-7} V{y+7} M{x2} {y-7} V{y+7}" stroke="{color}" stroke-width="1.5"/>')
    text((x1 + x2) / 2, y - 8, label, 15, "middle", True, color)
    if sub:
        text((x1 + x2) / 2, y + 20, sub, 12, "middle", False, color)


fmt = lambda v, d=2: f"{v:.{d}f}".replace(".", ",")

text(W / 2, 40, f"Dipolo de 1/2 onda para {fmt(F_MHZ, 1)} MHz (Júpiter e Sol) - vista lateral", 21, "middle", True)
text(W / 2, 64, "Só recepção. Fio horizontal no sentido leste-oeste, a 1/4 de onda do chão: "
     "máximo de recepção para cima, onde Júpiter passa em Cedro.", 13, "middle", False, "#55606e")

# ---- side view ------------------------------------------------------------
gy = 240 + HEIGHT * S              # ground line
wy = gy - HEIGHT * S              # wire height
cx = 640
xl, xr = cx - HALF * S, cx + HALF * S
rope = 0.7 * S
ml, mr = xl - rope, xr + rope

A(f'<rect x="40" y="{gy}" width="{W-80}" height="14" fill="#cdb894"/>')
text(60, gy + 34, "chão", 12, color="#7a6a4a", halo=False)
for mx in (ml, mr):
    A(f'<rect x="{mx-7}" y="{wy-25}" width="14" height="{gy-wy+25}" fill="#b98f5a" stroke="#7a5a32"/>')
    A(f'<path d="M{mx} {wy-20} L{mx + (90 if mx < cx else -90)} {gy}" stroke="#9aa3ab" stroke-width="1.5" stroke-dasharray="6 4"/>')
text(ml - 14, gy - 130, "mastro de", 12, "end")
text(ml - 14, gy - 114, "madeira, PVC", 12, "end")
text(ml - 14, gy - 98, "ou bambu", 12, "end")
text(ml + 70, gy - 20, "estai", 11, color="#7d868e")

# ropes and end insulators
for x0, x1 in ((ml, xl - 10), (xr + 10, mr)):
    A(f'<path d="M{x0} {wy} H{x1}" stroke="#d08a2a" stroke-width="2" stroke-dasharray="3 3"/>')
for x in (xl - 10, xr + 10):
    A(f'<rect x="{x-9}" y="{wy-8}" width="18" height="16" rx="4" fill="#ffffff" stroke="#55606e" stroke-width="2"/>')
text(ml + 12, wy - 22, "corda de nylon", 11, color="#a0641a")
text(xl - 10, wy + 30, "isolador", 11, "middle")
text(xr + 10, wy + 30, "isolador", 11, "middle")

# arms
A(f'<path d="M{xl} {wy} H{cx-12} M{cx+12} {wy} H{xr}" stroke="#b06a1a" stroke-width="4"/>')
A(f'<rect x="{cx-14}" y="{wy-10}" width="28" height="20" rx="3" fill="#eef1f4" stroke="#55606e" stroke-width="2"/>')
dim_h(xl, cx - 14, wy - 60, f"{fmt(HALF)} m", "corte em 3,70 m e apare")
dim_h(cx + 14, xr, wy - 60, f"{fmt(HALF)} m", "corte em 3,70 m e apare")
dim_h(xl, xr, wy - 120, f"total {fmt(2*HALF, 1)} m (1/2 onda)")

# coax and choke
A(f'<path d="M{cx} {wy+10} V{gy-60} Q{cx} {gy-30} {cx+30} {gy-30} H{W-60}" fill="none" stroke="#222" stroke-width="5"/>')
A(f'<rect x="{cx-22}" y="{wy+48}" width="44" height="40" rx="6" fill="#4b4f55"/>')
text(cx + 32, wy + 66, "choke 1:1: 8 voltas do coaxial", 12)
text(cx + 32, wy + 82, "num toroide FT-240-43 (ou 5-6 ferrites de clipe)", 12)
text(cx + 32, wy + 150, "coaxial RG-6 (75 ohms) descendo na vertical", 12)
text(cx + 32, wy + 166, "pelo menos 2-3 m antes de dobrar", 12)
text(W - 60, gy + 36, "→ para a casa: SpyVerter → RTL-SDR → Pi", 13, "end", True)
text(W - 60, gy + 54, "longe de fios de energia; antena a 15 m ou mais da casa", 12, "end", color="#55606e")

# height dimension
hx = mr + 70
A(f'<path d="M{hx} {wy} V{gy} M{hx-7} {wy} H{hx+7} M{hx-7} {gy} H{hx+7}" stroke="#1f5fa8" stroke-width="1.5"/>')
text(hx + 10, (wy + gy) / 2 - 8, f"{fmt(HEIGHT, 1)} m", 15, bold=True, color="#1f5fa8")
text(hx + 10, (wy + gy) / 2 + 10, "(1/4 de onda)", 12, color="#1f5fa8")
text(hx + 10, (wy + gy) / 2 + 26, "3 a 4 m serve", 12, color="#1f5fa8")

# ---- centre detail --------------------------------------------------------
bx, by, bw, bh = 40, gy + 80, 560, 360
A(f'<rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="8" fill="#fafbfc" stroke="#c9ced6" stroke-width="1.5"/>')
text(bx + 20, by + 30, "Detalhe: ligação do cabo no centro", 15, bold=True, halo=False)
ccx, ccy = bx + bw / 2, by + 120
A(f'<rect x="{ccx-80}" y="{ccy-30}" width="160" height="60" rx="6" fill="#eef1f4" stroke="#55606e" stroke-width="2"/>')
text(ccx, ccy - 8, "isolador central", 12, "middle", halo=False)
text(ccx, ccy + 8, "(placa de PVC/acrílico)", 11, "middle", color="#55606e", halo=False)
for sgn in (-1, 1):
    hxp = ccx + sgn * 60
    A(f'<circle cx="{hxp}" cy="{ccy+18}" r="5" fill="#ffffff" stroke="#55606e" stroke-width="2"/>')
    A(f'<path d="M{hxp} {ccy+18} L{hxp+sgn*40} {ccy-20} H{ccx+sgn*260}" fill="none" stroke="#b06a1a" stroke-width="4"/>')
text(ccx - 250, ccy - 30, "braço esquerdo", 12)
text(ccx + 250, ccy - 30, "braço direito", 12, "end")
# coax end
A(f'<path d="M{ccx} {by+bh-30} V{ccy+110}" stroke="#222" stroke-width="10"/>')
A(f'<path d="M{ccx} {ccy+110} C{ccx} {ccy+80} {ccx-60} {ccy+60} {ccx-60} {ccy+18}" fill="none" stroke="#c48a2a" stroke-width="3"/>')
A(f'<path d="M{ccx} {ccy+110} C{ccx} {ccy+80} {ccx+60} {ccy+60} {ccx+60} {ccy+18}" fill="none" stroke="#7d868e" stroke-width="4" stroke-dasharray="2 2"/>')
text(ccx - 70, ccy + 90, "vivo (centro)", 12, "end")
text(ccx - 70, ccy + 106, "→ braço esquerdo", 12, "end")
text(ccx + 70, ccy + 90, "malha", 12)
text(ccx + 70, ccy + 106, "→ braço direito", 12)
text(ccx + 14, by + bh - 40, "coaxial preso ao isolador com abraçadeira", 11)
text(ccx + 14, by + bh - 24, "(o peso não pode puxar as soldas)", 11)
text(bx + 20, by + bh - 66, "Solde ou use terminal + parafuso inox;", 11)
text(bx + 20, by + bh - 50, "cubra tudo com fita autofusão", 11)
text(bx + 20, by + bh - 34, "e depois fita isolante.", 11)

# ---- top view -------------------------------------------------------------
tx, ty, tw, th = 620, gy + 80, 300, 360
A(f'<rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="8" fill="#fafbfc" stroke="#c9ced6" stroke-width="1.5"/>')
text(tx + 20, ty + 30, "Vista de cima", 15, bold=True, halo=False)
tcx, tcy = tx + tw / 2, ty + 172
A(f'<ellipse cx="{tcx}" cy="{tcy}" rx="66" ry="96" fill="#e6f0fa" stroke="#1f5fa8" stroke-width="1.5" stroke-dasharray="5 4"/>')
A(f'<path d="M{tcx-110} {tcy} H{tcx+110}" stroke="#b06a1a" stroke-width="4"/>')
A(f'<rect x="{tcx-6}" y="{tcy-6}" width="12" height="12" fill="#eef1f4" stroke="#55606e"/>')
text(tcx - 118, tcy + 5, "O", 15, "end", True)
text(tcx + 118, tcy + 5, "L", 15, bold=True)
text(tcx, tcy - 106, "N", 15, "middle", True)
text(tcx, tcy + 120, "S", 15, "middle", True)
text(tcx, ty + th - 30, "fio leste-oeste: recebe melhor de cima", 11.5, "middle", halo=False)
text(tcx, ty + th - 13, "e dos lados norte e sul (área azul)", 11.5, "middle", color="#1f5fa8", halo=False)

# ---- notes ----------------------------------------------------------------
nx, ny, nw, nh = 940, gy + 80, 420, 360
A(f'<rect x="{nx}" y="{ny}" width="{nw}" height="{nh}" rx="8" fill="#fafbfc" stroke="#c9ced6" stroke-width="1.5"/>')
items = [
    ("b", "Material"),
    ("", "• 8 m de fio de cobre 1,5-2,5 mm² (fio de instalação)"),
    ("", "• 3 isoladores (centro + 2 pontas), PVC ou acrílico"),
    ("", "• corda de nylon, 2 mastros de 4 m, estais"),
    ("", "• RG-6 com conectores F + adaptador F → SMA"),
    ("", "• toroide FT-240-43 ou ferrites de clipe"),
    ("b", "Por que essas medidas"),
    ("", f"• 1/2 onda: 142,5 / {fmt(F_MHZ, 1)} = {fmt(2*HALF, 1)} m no total"),
    ("", f"• 1/4 de onda de altura (~{fmt(HEIGHT, 1)} m): o dipolo tem ~70 ohms,"),
    ("", "   bom casamento com o RG-6 de 75 ohms"),
    ("", "• só recepção: ±10 cm no comprimento não importam"),
    ("b", "Depois"),
    ("", "• um segundo dipolo igual a 6 m do primeiro"),
    ("", "   forma a antena dupla do Radio JOVE"),
]
yy = ny + 28
for k, t in items:
    fw = ' font-weight="bold"' if k == "b" else ''
    A(f'<text x="{nx+18}" y="{yy}" font-size="12.5"{fw}>{t}</text>')
    yy += 24

A('</svg>')
open(sys.argv[1] if len(sys.argv) > 1 else "dipole-20m.svg", "w", encoding="utf-8").write("\n".join(o))
