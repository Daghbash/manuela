"""1:1 A4 print of a board: page 1 = placement drawing, page 2 = cut-out components.
python3 print_parts.py board.kicad_pcb out.pdf "Title" """
import sys, math
import pcbnew
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch

src, out, title = sys.argv[1], sys.argv[2], sys.argv[3]
b = pcbnew.LoadBoard(src)
mm = pcbnew.ToMM
PT = 1 / 0.3528                 # points per mm (for line widths and font sizes)
FPLIB = '/usr/share/kicad/footprints/'
bb = b.GetBoardEdgesBoundingBox()
BX, BY, BW, BH = mm(bb.GetX()), mm(bb.GetY()), mm(bb.GetWidth()), mm(bb.GetHeight())

PADLBL = {  # short pin names for polarised parts
    'Q': {'1': 'G', '2': 'S', '3': 'D'},
    'U': {'1': 'IN', '2': 'GND', '3': 'OUT'},
    'D': {'1': 'K', '2': 'A'},
}


def page():
    fig = plt.figure(figsize=(297 / 25.4, 210 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 297); ax.set_ylim(210, 0); ax.set_aspect('equal'); ax.axis('off')
    return fig, ax


def short(n):
    n = n.lstrip('/')
    return '' if n.startswith('unconnected') else n


def draw_fp(ax, fp, ox, oy, rel, net_of=None, labels='conn', refsize=4.6):
    """draw footprint fp; rel(x, y) maps KiCad coords to page mm"""
    ref = fp.GetReference()
    for g in fp.GraphicalItems():
        if g.GetClass() != 'MGRAPHIC':
            continue
        ly = g.GetLayer()
        if ly not in (pcbnew.F_Fab, pcbnew.F_CrtYd):
            continue
        style = dict(color='#222222', lw=0.18 * PT) if ly == pcbnew.F_Fab else dict(color='#9a9a9a', lw=0.12 * PT, ls=(0, (3, 2)))
        if g.GetShape() == pcbnew.SHAPE_T_SEGMENT:
            a, e = rel(g.GetStart()), rel(g.GetEnd())
            ax.plot([a[0], e[0]], [a[1], e[1]], **style)
        elif g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
            c = rel(g.GetCenter())
            ax.add_patch(Circle(c, mm(g.GetRadius()), fill=False, ec=style['color'], lw=style['lw'], ls=style.get('ls', '-')))
    pads = list(fp.Pads())
    c0 = rel(fp.GetPosition())
    for p in pads:
        c = rel(p.GetPosition())
        bbp = p.GetBoundingBox(); w, h = mm(bbp.GetWidth()), mm(bbp.GetHeight())
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            ax.add_patch(Circle(c, mm(p.GetDrillSize().x) / 2, fc='white', ec='#555555', lw=0.2 * PT))
            continue
        if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
            ax.add_patch(Circle(c, w / 2, fc='#f2b968', ec='#7a4a10', lw=0.12 * PT))
        else:
            ax.add_patch(Rectangle((c[0] - w / 2, c[1] - h / 2), w, h, fc='#f2b968', ec='#7a4a10', lw=0.12 * PT))
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            ax.add_patch(Circle(c, mm(p.GetDrillSize().x) / 2, fc='white', ec='none'))
        num = p.GetNumber()
        kind = ref.rstrip('0123456789')
        txt = None
        if kind in PADLBL and num in PADLBL[kind]:
            txt = PADLBL[kind][num]
            if ref.startswith('D') and fp.GetValue().startswith(('Power', 'Status')) is False and ref == 'D1' and 'SS34' not in fp.GetValue():
                pass
        if labels == 'all' or (labels == 'conn' and kind in ('J', 'SW')):
            n = short(net_of(p) if net_of else p.GetNetname())
            if n:
                txt = n if txt is None else f'{txt} {n}'
        if kind in ('C',) and num == '1' and 'µF' in fp.GetValue() and fp.GetValue().startswith('100µF'):
            txt = '+'
        if txt:
            dx, dy = c[0] - c0[0], c[1] - c0[1]
            if kind in ('J', 'SW'):            # connectors: names beside the row
                vert = h_of(pads, rel) >= w_of(pads, rel)
                if vert:
                    ax.text(c[0] + 1.5, c[1], txt, fontsize=3.0, color='#0b3a8a', va='center', ha='left')
                else:
                    ax.text(c[0], c[1] + 1.5, txt, fontsize=3.0, color='#0b3a8a', va='top', ha='center', rotation=90)
            else:                               # 2/3-pin parts: label outside the pad, away from the part centre
                if abs(dx) >= 0.5 * abs(dy):
                    ax.text(c[0] + (w / 2 + 0.35) * (1 if dx > 0 else -1), c[1], txt, fontsize=3.0, color='#0b3a8a',
                            ha='left' if dx > 0 else 'right', va='center')
                else:
                    ax.text(c[0], c[1] + (h / 2 + 0.35) * (1 if dy > 0 else -1), txt, fontsize=3.0, color='#0b3a8a',
                            ha='center', va='top' if dy > 0 else 'bottom')
        if num == '1' and kind in ('J', 'SW') and len(pads) > 1:
            ax.add_patch(Rectangle((c[0] - 1.3, c[1] - 1.3), 2.6, 2.6, fill=False, ec='#c0392b', lw=0.25 * PT))
    pts = []
    for g in fp.GraphicalItems():
        if g.GetClass() == 'MGRAPHIC' and g.GetLayer() == pcbnew.F_CrtYd:
            if g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                cc, rr = g.GetCenter(), g.GetRadius()
                pts += [rel(pcbnew.VECTOR2I(cc.x - rr, cc.y - rr)), rel(pcbnew.VECTOR2I(cc.x + rr, cc.y + rr))]
            else:
                pts += [rel(g.GetStart()), rel(g.GetEnd())]
    if not pts:
        pts = [c0]
    tl = (min(p[0] for p in pts), min(p[1] for p in pts)); br = (max(p[0] for p in pts), max(p[1] for p in pts))
    if ref.startswith('H'):
        ax.text(c0[0], c0[1], ref, fontsize=refsize, weight='bold', color='#145a32', ha='center', va='center')
    else:                                        # name just above the part outline, so the part stays visible
        ax.text((tl[0] + br[0]) / 2, min(tl[1], br[1]) - 0.2, ref, fontsize=refsize, weight='bold', color='#145a32',
                ha='center', va='bottom')


def h_of(pads, rel):
    ys = [rel(p.GetPosition())[1] for p in pads]
    return max(ys) - min(ys)


def w_of(pads, rel):
    xs = [rel(p.GetPosition())[0] for p in pads]
    return max(xs) - min(xs)


def scalebar(ax, x, y):
    ax.add_patch(Rectangle((x, y), 50, 2.2, fc='white', ec='black', lw=0.25 * PT))
    for i in range(0, 50, 10):
        ax.add_patch(Rectangle((x + i, y), 5, 2.2, fc='black', ec='none'))
    ax.text(x, y + 4.6, '0', fontsize=5.5); ax.text(x + 50, y + 4.6, '50 mm', fontsize=5.5, ha='right')
    ax.text(x, y + 8.6, 'Print at 100 % ("Actual size", no scaling). This bar must measure exactly 50 mm.',
            fontsize=5.5, color='#c0392b', weight='bold')


with PdfPages(out) as pdf:
    # ================= page 1: the board at 1:1 =================
    fig, ax = page()
    PX, PY = 14.0, 40.0
    rel = lambda v: (mm(v.x) - BX + PX, mm(v.y) - BY + PY)
    ax.text(14, 14, title, fontsize=13, weight='bold')
    ax.text(14, 21, 'Page 1 / 2 · whole board at real size (1:1) · copper side up · tracks shown light grey',
            fontsize=7, color='#444444')
    ax.add_patch(FancyBboxPatch((PX, PY), BW, BH, boxstyle='round,pad=0,rounding_size=2', fc='#fbf3e6', ec='black', lw=0.35 * PT, zorder=-1))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            c = rel(t.GetPosition())
            ax.add_patch(Circle(c, mm(t.GetWidth()) / 2, fc='#e6e6e6', ec='#c0392b', lw=0.15 * PT))
            ax.add_patch(Circle(c, mm(t.GetDrillValue()) / 2, fc='white', ec='none'))
            continue
        a, e = rel(t.GetStart()), rel(t.GetEnd())
        if t.GetLayer() == pcbnew.F_Cu:
            ax.plot([a[0], e[0]], [a[1], e[1]], color='#d9d9d9', lw=mm(t.GetWidth()) * PT, solid_capstyle='round', zorder=0)
        else:
            ax.plot([a[0], e[0]], [a[1], e[1]], color='#c0392b', lw=0.25 * PT, ls=(0, (4, 2)), zorder=5)
    for fp in b.GetFootprints():
        draw_fp(ax, fp, 0, 0, rel, labels='conn')
    scalebar(ax, 14, PY + BH + 8)
    # side notes
    nx = PX + BW + 14
    notes = [
        ('How to use this page', True),
        ('1. Print at 100 % and check the 50 mm bar with a ruler.', False),
        ('2. Lay the real parts on top: the ESP32-C6 on J9 + J10, the RC522 on J4,', False),
        ('    the battery cable on J1, the motors on J2 / J3.', False),
        ('3. Check that cables, screen and NFC antenna point the way you want.', False),
        ('4. Mark changes with a pen and send me a photo.', False),
        ('', False),
        ('Legend', True),
        ('Orange = copper pads (round = through-hole, square = SMD).', False),
        ('Red square = pin 1 of a connector.  Blue text = signal on that pin.', False),
        ('Black line = part body.  Dashed grey = part outline (space it needs).', False),
        ('Red dashed line + red ring = wire jumper (W1–W19).', False),
        ('Q: G gate, S source, D drain.  U1: IN, GND, OUT.  D: K cathode, A anode.', False),
        ('', False),
        ('Connectors', True),
        ('J9 / J10  ESP32-C6-LCD-1.47 sockets (pins 1–9 / 10–18)', False),
        ('J1  battery 2S + BMS (power switch in the battery cable)', False),
        ('J2 / J3  left / right N20 motor', False),
        ('J4  RC522 NFC module (pin 1 = SDA, square pad, right end)', False),
        ('J5  line sensor board', False),
        ('J7  head power (+VBAT)      J8  head UART', False),
        ('', False),
        ('Through-hole parts go in from the side WITHOUT copper.', False),
        ('This page shows the copper side, so seen from the other', False),
        ('side everything is mirrored left-right.', False),
    ]
    y = PY
    for t, bold in notes:
        ax.text(nx, y, t, fontsize=7 if bold else 6.2, weight='bold' if bold else 'normal')
        y += 5.2 if bold else 4.3
    pdf.savefig(fig); plt.savefig(out.replace('.pdf', '_p1.png'), dpi=110); plt.close(fig)

    # ================= page 2: cut-out parts =================
    fig, ax = page()
    ax.text(14, 14, title + ' · parts to cut out (1:1)', fontsize=13, weight='bold')
    ax.text(14, 21, 'Page 2 / 2 · every part at real size, seen from the copper side · cut along the dashed grey line'
            ' · blue = signal on each pin', fontsize=7, color='#444444')
    groups = [('Connectors (J4 = RC522 module: see page 1)', lambda r: r.startswith(('J', 'SW'))),
              ('Power: regulator, diode, big capacitors, LED', lambda r: r in ('U1', 'D1', 'D2', 'C1', 'C4')),
              ('MOSFETs (SOT-23)', lambda r: r.startswith('Q')),
              ('Resistors (1206)', lambda r: r.startswith('R')),
              ('Capacitors (1206)', lambda r: r.startswith('C') and r not in ('C1', 'C4'))]
    fps = {fp.GetReference(): fp for fp in b.GetFootprints() if not fp.GetReference().startswith('H')}
    key = lambda r: (r.rstrip('0123456789'), int(''.join(ch for ch in r if ch.isdigit()) or 0))
    x0, x1 = 14.0, 283.0
    y = 30.0
    for gname, sel in groups:
        refs = sorted([r for r in fps if sel(r)], key=key)
        ax.text(x0, y + 2.5, gname, fontsize=7.5, weight='bold', color='#145a32')
        y += 5.0
        x = x0; rowh = 0
        for r in refs:
            bfp = fps[r]
            lib = bfp.GetFPID()
            f = pcbnew.FootprintLoad(FPLIB + str(lib.GetLibNickname()) + '.pretty', str(lib.GetLibItemName()))
            if f is None:                # custom footprint (RC522 module): shown on page 1 only
                continue
            f.SetReference(r); f.SetValue(bfp.GetValue())
            for p in f.Pads():
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                    p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(pcbnew.VECTOR2I(pcbnew.FromMM(2.1), pcbnew.FromMM(2.1)))
                    p.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.95), pcbnew.FromMM(0.95)))
            netmap = {p.GetNumber(): p.GetNetname() for p in bfp.Pads()}
            xs, ys = [], []
            for g in f.GraphicalItems():
                if g.GetClass() == 'MGRAPHIC' and g.GetLayer() == pcbnew.F_CrtYd:
                    if g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                        cc, rr = g.GetCenter(), mm(g.GetRadius())
                        xs += [mm(cc.x) - rr, mm(cc.x) + rr]; ys += [mm(cc.y) - rr, mm(cc.y) + rr]
                    else:
                        for v in (g.GetStart(), g.GetEnd()):
                            xs.append(mm(v.x)); ys.append(mm(v.y))
            cx0, cy0, cw, ch = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
            kind = r.rstrip('0123456789')
            side = 0.0 if kind in ('J', 'SW') else 9.0           # room for pin names left/right of the part
            lab_w = 15.0 if kind in ('J', 'SW') else 2 * side
            val = f.GetValue()
            iw = max(cw + lab_w, len(val) * 0.75, len(r) * 2.2) + 5.0
            ih = ch + 8.0
            if x + iw > x1:
                x = x0; y += rowh; rowh = 0
            ox = x + 1.0 - cx0 + side
            oy = y + 3.2 - cy0
            relp = lambda v, ox=ox, oy=oy: (mm(v.x) + ox, mm(v.y) + oy)
            draw_fp(ax, f, 0, 0, relp, net_of=lambda p, nm=netmap: nm.get(p.GetNumber(), ''),
                    labels='all' if kind in ('R', 'C', 'Q', 'D', 'U') else 'conn', refsize=4.6)
            ax.text(ox + cx0 + cw / 2, oy + cy0 + ch + 0.6, val, fontsize=3.6, ha='center', va='top', color='#333333')
            x += iw; rowh = max(rowh, ih)
        y += rowh + 2.0
    scalebar(ax, 220, 188)
    pdf.savefig(fig); plt.savefig(out.replace('.pdf', '_p2.png'), dpi=110); plt.close(fig)
print('ok', out)
