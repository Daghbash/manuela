"""Placement check for main board v3. python3 place3.py board.kicad_pcb out.png"""
import sys, math, pcbnew
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Arc
import body3_design as D

b = pcbnew.LoadBoard(sys.argv[1]); O = 100.0; mm = pcbnew.ToMM


def court(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_CrtYd:
            bb = g.GetBoundingBox(); xs += [mm(bb.GetX()) - O, mm(bb.GetRight()) - O]; ys += [mm(bb.GetY()) - O, mm(bb.GetBottom()) - O]
    if not xs:
        bb = fp.GetBoundingBox(False, False); return mm(bb.GetX()) - O, mm(bb.GetY()) - O, mm(bb.GetRight()) - O, mm(bb.GetBottom()) - O
    return min(xs), min(ys), max(xs), max(ys)


fig, ax = plt.subplots(figsize=(13, 12.3), dpi=100); ax.set_aspect('equal'); ax.set_facecolor('#1d1d1d')
W, H, r = D.BOARD_W, D.BOARD_H, D.CORNER_R
for kind, a, bb, *c in D.OUTLINE:
    if kind == 'line': ax.plot([a[0], bb[0]], [a[1], bb[1]], color='#7c7', lw=1.2)
for (cx, cy), (t1, t2) in zip(D.HOLES, [(180, 270), (270, 360), (90, 180), (0, 90)]):
    ax.add_patch(Arc((cx, cy), 2 * r, 2 * r, theta1=t1, theta2=t2, color='#7c7', lw=1.2))
m = D.MODULE; a_ = D.ANTENNA
ax.add_patch(Rectangle((m[0], m[1]), m[2] - m[0], m[3] - m[1], fc='none', ec='#6af', lw=1, ls='--'))
ax.add_patch(Rectangle((a_[0], a_[1]), a_[2] - a_[0], a_[3] - a_[1], fc='#3060ff22', ec='none'))
ax.text(a_[0] + 0.5, a_[1] + 1.2, 'RC522 antenna: no GND fill', color='#8bf', fontsize=8)
for x in range(0, int(W) + 1, 5): ax.axvline(x, color='#333', lw=0.4)
for y in range(0, int(H) + 1, 5): ax.axhline(y, color='#333', lw=0.4)
boxes = {}
for fp in b.GetFootprints():
    ref = fp.GetReference(); tht = any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())
    c = court(fp); boxes[ref] = (c, tht, ref.startswith('H'))
    if ref != 'J4':
        ax.add_patch(Rectangle((c[0], c[1]), c[2] - c[0], c[3] - c[1], fc='none', ec='#f90' if tht else '#0cc', lw=0.7))
    for p in fp.Pads():
        x, y = mm(p.GetPosition().x) - O, mm(p.GetPosition().y) - O
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            ax.add_patch(Circle((x, y), mm(p.GetDrillSize().x) / 2, fc='#444', ec='w', lw=0.5)); continue
        if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
            ax.add_patch(Circle((x, y), mm(p.GetSize().x) / 2, fc='#d4a017'))
        else:
            q = p.GetBoundingBox(); ax.add_patch(Rectangle((mm(q.GetX()) - O, mm(q.GetY()) - O), mm(q.GetWidth()), mm(q.GetHeight()), fc='#d4a017'))
        n = p.GetNetname().lstrip('/')
        if n and (ref.startswith('J') or ref.startswith('U') or ref.startswith('Q')):
            ax.text(x, y + 0.25, n.replace('unconnected-', 'nc')[:9], fontsize=4.2, color='#111', ha='center', va='center', rotation=0)
    ax.text((c[0] + c[2]) / 2, c[1] - 0.3, ref, fontsize=7, color='#7fd3ff', ha='center')
ax.set_xlim(-1, W + 1); ax.set_ylim(H + 1, -1); ax.set_title(sys.argv[1] + '  (copper side view, mm)')
fig.savefig(sys.argv[2], bbox_inches='tight')


def ov(p, q): return p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]


bad = []
refs = sorted(boxes)
for i, a in enumerate(refs):
    for c in refs[i + 1:]:
        (ba, ta, ha), (bc, tc, hc) = boxes[a], boxes[c]
        if 'J4' in (a, c): continue
        if ov(ba, bc) and (ta == tc or ha or hc): bad.append((a, c))
for ref, (bx, t, h) in boxes.items():          # THT bodies must stay out of the RC522 module outline
    if t and not h and ref not in ('J4', 'J5', 'J9', 'J10') and ov(bx, D.MODULE): bad.append((ref, 'RC522 outline'))
    if not t and not h and ov(bx, D.ANTENNA): bad.append((ref, 'antenna area (allowed, keep few)'))
    for (cx, cy), sx, sy in zip(D.HOLES, (-1, 1, -1, 1), (-1, -1, 1, 1)):    # rounded corners
        px = bx[0] if sx < 0 else bx[2]; py = bx[1] if sy < 0 else bx[3]
        if (px - cx) * sx > 0 and (py - cy) * sy > 0 and math.hypot(px - cx, py - cy) > D.CORNER_R - 0.6:
            bad.append((ref, 'outside rounded corner'))
print('overlaps:', bad)
