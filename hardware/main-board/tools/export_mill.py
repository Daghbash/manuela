"""Milling images (1000 dpi, for mods / Fab Academy workflow) + preview + jumper list from a routed board.
python3 export_mill.py board.kicad_pcb outdir"""
import sys, os, math, json
import pcbnew
from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
b = pcbnew.LoadBoard(src)
DPI = 1000
PX = DPI / 25.4                      # pixels per mm
MARGIN = 2.0                         # mm of black frame around the board
bb = b.GetBoardEdgesBoundingBox()
X0, Y0 = pcbnew.ToMM(bb.GetX()) - MARGIN, pcbnew.ToMM(bb.GetY()) - MARGIN
WMM, HMM = pcbnew.ToMM(bb.GetWidth()) + 2 * MARGIN, pcbnew.ToMM(bb.GetHeight()) + 2 * MARGIN
W, H = int(round(WMM * PX)), int(round(HMM * PX))


def P(x, y):    # KiCad internal units -> pixel
    return ((pcbnew.ToMM(x) - X0) * PX, (pcbnew.ToMM(y) - Y0) * PX)


def draw_polyset(dr, ps, fill_out=255, fill_hole=0):
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i)
        dr.polygon([P(o.CPoint(k).x, o.CPoint(k).y) for k in range(o.PointCount())], fill=fill_out)
        for h in range(ps.HoleCount(i)):
            hl = ps.Hole(i, h)
            dr.polygon([P(hl.CPoint(k).x, hl.CPoint(k).y) for k in range(hl.PointCount())], fill=fill_hole)


# ---- copper of F.Cu: pads, tracks, jumper-hole pads, GND fill, copper text
cu = pcbnew.SHAPE_POLY_SET()
b.ConvertBrdLayerToPolygonalContours(pcbnew.F_Cu, cu)
img = Image.new('L', (W, H), 0)
draw_polyset(ImageDraw.Draw(img), cu)

# ---- holes
holes = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
            holes.append((p.GetPosition(), pcbnew.ToMM(p.GetDrillSize().x), fp.GetReference()))
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        holes.append((t.GetPosition(), pcbnew.ToMM(t.GetDrillValue()), 'jumper'))

# ---- board outline (interior)
edge = pcbnew.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(edge)
interior = Image.new('L', (W, H), 0)
draw_polyset(ImageDraw.Draw(interior), edge)

hole_img = interior.copy()
dh = ImageDraw.Draw(hole_img)
for pos, d, _ in holes:
    cx, cy = P(pos.x, pos.y); r = d / 2 * PX
    dh.ellipse([cx - r, cy - r, cx + r, cy + r], fill=0)

for name, im in (('manuela_body_traces.png', img), ('manuela_body_holes.png', hole_img), ('manuela_body_interior.png', interior)):
    im.convert('1').save(os.path.join(out, name), dpi=(DPI, DPI))

# ---- jumper list (B.Cu segments = insulated wires on the component side)
jumpers = []
for t in b.GetTracks():
    if t.GetClass() != 'PCB_VIA' and t.GetLayer() == pcbnew.B_Cu:
        a, e = t.GetStart(), t.GetEnd()
        ax, ay, ex, ey = pcbnew.ToMM(a.x) - X0 - MARGIN, pcbnew.ToMM(a.y) - Y0 - MARGIN, pcbnew.ToMM(e.x) - X0 - MARGIN, pcbnew.ToMM(e.y) - Y0 - MARGIN
        jumpers.append(dict(net=t.GetNetname().lstrip('/'), x1=round(ax, 1), y1=round(ay, 1), x2=round(ex, 1), y2=round(ey, 1),
                            length=round(math.dist((ax, ay), (ex, ey)), 1)))
jumpers.sort(key=lambda j: (j['y1'] + j['y2'], j['x1'] + j['x2']))
for i, j in enumerate(jumpers):
    j['id'] = f'W{i+1}'
json.dump(jumpers, open(os.path.join(out, 'jumpers.json'), 'w'), indent=1)

# ---- colour preview: copper, holes, jumper wires numbered
S = 12                                   # px per mm for the preview
pw, ph = int(WMM * S), int(HMM * S)
prev = Image.new('RGB', (pw, ph), (24, 24, 24))
dp = ImageDraw.Draw(prev)
sc = S / PX
board_poly = interior.resize((pw, ph))
prev.paste((52, 40, 30), mask=board_poly)                   # FR1 colour
cu_small = img.resize((pw, ph))
prev.paste((214, 160, 60), mask=cu_small)                   # copper
for pos, d, _ in holes:
    cx, cy = P(pos.x, pos.y); r = d / 2 * PX
    dp.ellipse([cx * sc - r * sc, cy * sc - r * sc, cx * sc + r * sc, cy * sc + r * sc], fill=(24, 24, 24))
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 13)
    font_s = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
except Exception:
    font = font_s = ImageFont.load_default()
for fp in b.GetFootprints():
    ref = fp.GetReference()
    if ref.startswith('H'):
        continue
    c = fp.GetPosition(); cx, cy = P(c.x, c.y)
    dp.text((cx * sc, cy * sc), ref, fill=(120, 210, 255), font=font_s, anchor='mm')
for j in jumpers:
    a = ((j['x1'] + MARGIN) * S, (j['y1'] + MARGIN) * S); e = ((j['x2'] + MARGIN) * S, (j['y2'] + MARGIN) * S)
    dp.line([a, e], fill=(235, 60, 90), width=3)
    m = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
    dp.rectangle([m[0] - 15, m[1] - 9, m[0] + 15, m[1] + 9], fill=(235, 60, 90))
    dp.text(m, j['id'], fill='white', font=font, anchor='mm')
prev.save(os.path.join(out, 'manuela_body_preview.png'))
print('image', W, 'x', H, 'px;', len(holes), 'holes;', len(jumpers), 'jumpers')
