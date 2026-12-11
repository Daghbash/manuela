"""Join the GND islands of the real KiCad copper fill with short straight wire jumpers.
python3 gnd_fix.py board.kicad_pcb [--strip]
--strip first removes every GND track, via and jumper the router made (the fill does the GND)."""
import sys, re, math, numpy as np, pcbnew
from scipy import ndimage
from scipy.spatial import cKDTree
from matplotlib.path import Path

f = sys.argv[1]
G = 0.1; OX = OY = 100.0
VIA_D, VIA_DR, JW, CLR = 2.1, 0.95, 0.5, 0.4
NOCOURT = {'J4'}

if '--strip' in sys.argv:
    txt = open(f).read()
    gnd = re.search(r'\(net (\d+) "GND"\)', txt).group(1)
    out = [l for l in txt.split('\n') if not re.match(r'\s*\((segment|via|arc) .*\(net %s\)' % gnd, l)]
    open(f, 'w').write('\n'.join(out))


def load_filled(path):
    b = pcbnew.LoadBoard(path)
    zones = pcbnew.ZONES()
    for i in range(b.GetAreaCount()):
        zones.append(b.GetArea(i))
    b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(zones); b.BuildConnectivity()
    return b


b = load_filled(f)
bb = b.GetBoardEdgesBoundingBox()
BW, BH = pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY
W, H = int(BW / G) + 2, int(BH / G) + 2
XS, YS = np.arange(W) * G, np.arange(H) * G
X, Y = np.meshgrid(XS, YS)
mm = pcbnew.ToMM


def raster_poly(pts):
    pts = np.array(pts)
    m = np.zeros((H, W), bool)
    x0, y0 = max(0, int(pts[:, 0].min() / G) - 1), max(0, int(pts[:, 1].min() / G) - 1)
    x1, y1 = min(W, int(pts[:, 0].max() / G) + 2), min(H, int(pts[:, 1].max() / G) + 2)
    sub = np.stack([X[y0:y1, x0:x1].ravel(), Y[y0:y1, x0:x1].ravel()], 1)
    m[y0:y1, x0:x1] = Path(pts).contains_points(sub).reshape(y1 - y0, x1 - x0)
    return m


def chain_pts(ch):
    return [(mm(ch.CPoint(k).x) - OX, mm(ch.CPoint(k).y) - OY) for k in range(ch.PointCount())]


def disk(cx, cy, r, m=None):
    m = np.zeros((H, W), bool) if m is None else m
    i0, i1 = max(0, int((cx - r) / G) - 1), min(W, int((cx + r) / G) + 2)
    j0, j1 = max(0, int((cy - r) / G) - 1), min(H, int((cy + r) / G) + 2)
    m[j0:j1, i0:i1] |= (X[j0:j1, i0:i1] - cx) ** 2 + (Y[j0:j1, i0:i1] - cy) ** 2 <= r * r
    return m


def seg(ax, ay, bx, by, r, m=None):
    m = np.zeros((H, W), bool) if m is None else m
    i0, i1 = max(0, int((min(ax, bx) - r) / G) - 1), min(W, int((max(ax, bx) + r) / G) + 2)
    j0, j1 = max(0, int((min(ay, by) - r) / G) - 1), min(H, int((max(ay, by) + r) / G) + 2)
    xx, yy = X[j0:j1, i0:i1], Y[j0:j1, i0:i1]
    vx, vy = bx - ax, by - ay; L2 = vx * vx + vy * vy
    t = np.zeros_like(xx) if L2 == 0 else np.clip(((xx - ax) * vx + (yy - ay) * vy) / L2, 0, 1)
    m[j0:j1, i0:i1] |= (xx - ax - t * vx) ** 2 + (yy - ay - t * vy) ** 2 <= r * r
    return m


def pad_mask(p, grow=0.0):
    poly = p.GetEffectivePolygon()
    m = np.zeros((H, W), bool)
    for i in range(poly.OutlineCount()):
        m |= raster_poly(chain_pts(poly.Outline(i)))
    return ndimage.binary_dilation(m, iterations=max(1, int(round(grow / G))))


def build_masks(b):
    fill = np.zeros((H, W), bool)
    for i in range(b.GetAreaCount()):
        z = b.GetArea(i)
        if z.GetNetname() != 'GND' or z.GetIsRuleArea():
            continue
        ps = z.GetFilledPolysList(pcbnew.F_Cu)
        for k in range(ps.OutlineCount()):
            m = raster_poly(chain_pts(ps.Outline(k)))
            for h in range(ps.HoleCount(k)):
                m &= ~raster_poly(chain_pts(ps.Hole(k, h)))
            fill |= m
    gcu = fill.copy(); gpads = []
    Bobs = np.zeros((H, W), bool)                  # component side: other copper of THT pads/vias, wires, bodies, holes
    wires = []
    for fp in b.GetFootprints():
        tht = False
        for p in fp.Pads():
            c = p.GetPosition(); cx, cy = mm(c.x) - OX, mm(c.y) - OY
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                disk(cx, cy, mm(p.GetDrillSize().x) / 2 + 0.5, Bobs); continue
            if p.GetNetname() == 'GND':
                pm = pad_mask(p, 0.1); gcu |= pm; gpads.append((fp.GetReference() + '-' + p.GetNumber(), cx, cy))
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                tht = True
                disk(cx, cy, mm(p.GetSize().x) / 2 + CLR + JW / 2, Bobs)
        if tht and fp.GetReference() not in NOCOURT:
            cy_ = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
            x0, y0, x1, y1 = mm(cy_.GetX()) - OX, mm(cy_.GetY()) - OY, mm(cy_.GetRight()) - OX, mm(cy_.GetBottom()) - OY
            Bobs[max(0, int(y0 / G)):int(y1 / G) + 1, max(0, int(x0 / G)):int(x1 / G) + 1] = True
    vias = []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            cx, cy = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
            vias.append((cx, cy, t.GetNetname()))
            disk(cx, cy, VIA_D / 2 + CLR + JW / 2, Bobs)
            if t.GetNetname() == 'GND':
                disk(cx, cy, VIA_D / 2, gcu)
        elif t.GetLayer() == pcbnew.B_Cu:
            a = (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY); e = (mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY)
            wires.append((a, e, t.GetNetname()))
            seg(*a, *e, JW + CLR, Bobs)
        elif t.GetNetname() == 'GND':
            seg(mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY, mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY, mm(t.GetWidth()) / 2, gcu)
    return fill, gcu, gpads, Bobs, wires, vias


added = []
for it in range(40):
    fill, gcu, gpads, Bobs, wires, vias = build_masks(b)
    lab, n = ndimage.label(gcu)
    par = list(range(n + 1))

    def F(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for a, e, net in wires:                       # existing GND jumpers join their two ends
        if net == 'GND':
            la, le = lab[int(round(a[1] / G)), int(round(a[0] / G))], lab[int(round(e[1] / G)), int(round(e[0] / G))]
            if la and le:
                par[F(la)] = F(le)
    padc = {}
    for name, cx, cy in gpads:
        l = lab[int(round(cy / G)), int(round(cx / G))]
        padc[name] = F(l) if l else None
    comps = {}
    for name, c in padc.items():
        comps.setdefault(c, []).append(name)
    if None in comps:
        print('GND pads with no copper found under their centre:', comps[None])
    real = {c: v for c, v in comps.items() if c is not None}
    if len(real) <= 1:
        break
    main = max(real, key=lambda c: len(real[c]))
    # spots where a jumper hole fits inside the fill (and the component side is free)
    roots = np.vectorize(F)(np.arange(n + 1))
    comp_of_cell = roots[lab]
    ok = (ndimage.distance_transform_edt(fill) * G >= VIA_D / 2 + 0.05) & ~ndimage.binary_dilation(Bobs, iterations=int((VIA_D / 2) / G))
    best = None
    others = [c for c in real if c != main]
    for c in sorted(others, key=lambda c: -len(real[c])):
        src = np.argwhere(ok & (comp_of_cell == c))
        dst = np.argwhere(ok & (comp_of_cell != c) & (comp_of_cell != 0) & np.isin(comp_of_cell, list(real)))
        if len(src) == 0 or len(dst) == 0:
            print('island without room for a jumper hole:', real[c]); continue
        src, dst = src[::3], dst[::3]
        tree = cKDTree(dst)
        d, k = tree.query(src, k=12, distance_upper_bound=40 / G)
        cand = sorted((d[i, j], i, k[i, j]) for i in range(len(src)) for j in range(d.shape[1]) if np.isfinite(d[i, j]) and d[i, j] * G >= 3.0)
        for dist, i, kk in cand[:4000]:
            (sy, sx), (ty, tx) = src[i], dst[kk]
            line = seg(sx * G, sy * G, tx * G, ty * G, JW / 2)
            if (line & Bobs).any():
                continue
            best = (c, (sx * G, sy * G), (tx * G, ty * G), dist * G)
            break
        if best:
            break
    if not best:
        print('no jumper found for', [real[c] for c in others]); break
    c, a, e, L = best
    V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(float(round(x, 2)) + OX), pcbnew.FromMM(float(round(y, 2)) + OY))
    ni = b.FindNet('GND')
    for p in (a, e):
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(*p)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetWidth(pcbnew.FromMM(VIA_D)); v.SetDrill(pcbnew.FromMM(VIA_DR)); v.SetNet(ni); b.Add(v)
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*e)); t.SetWidth(pcbnew.FromMM(JW)); t.SetLayer(pcbnew.B_Cu); t.SetNet(ni); b.Add(t)
    added.append((real[c][:3], [round(v, 1) for v in a], [round(v, 1) for v in e], round(L, 1)))
    print('jumper', added[-1], flush=True)
    zones = pcbnew.ZONES()
    for i in range(b.GetAreaCount()):
        zones.append(b.GetArea(i))
    b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(zones); b.BuildConnectivity()
pcbnew.SaveBoard(f, b)
b.BuildConnectivity()
print('GND jumpers added', len(added), '| KiCad unconnected items:', b.GetConnectivity().GetUnconnectedCount(True))
