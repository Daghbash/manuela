"""Single-sided router for the Manuela main board.
F.Cu = milled copper. Where a track cannot pass, it uses a wire jumper:
two holes (2.1 mm pad, 0.95 mm drill = via) joined by a straight B.Cu segment = insulated wire on the component side.
Usage: python3 router.py in.kicad_pcb out.kicad_pcb [seconds]"""
import sys, math, random, time, ctypes, json
import numpy as np
import pcbnew

G = 0.2                      # routing grid (mm)
OX, OY = 100.0, 100.0        # board origin in KiCad coordinates
import os as _os
BW, BH = float(_os.environ.get('BW', '96')), float(_os.environ.get('BH', '78'))
W, H = int(round(BW / G)) + 1, int(round(BH / G)) + 1
N = W * H
CLR, MARG, EDGE, HOLECLR = 0.4, 0.15, 0.5, 0.25
VIA_D, VIA_DRILL = 2.1, 0.95
SIG_W, PWR_W, JUMP_W = 0.5, 1.0, 0.5
POWER = {'+VBAT', 'GND', '+5V', '/BAT_IN', '/5V_C6', '/ML_A', '/ML_B', '/MR_A', '/MR_B', '/5V_REG', '/5V_XIAO', '/5V_SERVO'}
HW = {'sig': SIG_W / 2, 'pow': PWR_W / 2, 'via': VIA_D / 2}
RAD = {k: v + CLR + MARG for k, v in HW.items()}
XS = np.arange(W) * G
YS = np.arange(H) * G

lib = ctypes.CDLL(__file__.rsplit('/', 1)[0] + '/libastar.so')
P8 = np.ctypeslib.ndpointer(dtype=np.uint8, flags='C_CONTIGUOUS')
PF = np.ctypeslib.ndpointer(dtype=np.float32, flags='C_CONTIGUOUS')
PI = np.ctypeslib.ndpointer(dtype=np.int32, flags='C_CONTIGUOUS')
lib.route.argtypes = [ctypes.c_int, ctypes.c_int, P8, P8, P8, PF, P8, P8,
                      ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                      ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_int, PI, ctypes.c_int]
lib.route.restype = ctypes.c_int


def cls(net):
    return 'pow' if net in POWER else 'sig'


# ---------------- geometry ----------------
def sbbox(s):
    t = s[0]
    if t == 'rect':
        return s[1], s[2], s[3], s[4]
    if t == 'circle':
        return s[1] - s[3], s[2] - s[3], s[1] + s[3], s[2] + s[3]
    if t == 'seg':
        return min(s[1], s[3]) - s[5], min(s[2], s[4]) - s[5], max(s[1], s[3]) + s[5], max(s[2], s[4]) + s[5]


def sdist(s, X, Y):
    t = s[0]
    if t == 'rect':
        dx = np.maximum(np.maximum(s[1] - X, X - s[3]), 0)
        dy = np.maximum(np.maximum(s[2] - Y, Y - s[4]), 0)
        inside = (X >= s[1]) & (X <= s[3]) & (Y >= s[2]) & (Y <= s[4])
        d = np.hypot(dx, dy)
        return np.where(inside, -np.minimum(np.minimum(X - s[1], s[3] - X), np.minimum(Y - s[2], s[4] - Y)), d)
    if t == 'circle':
        return np.hypot(X - s[1], Y - s[2]) - s[3]
    if t == 'seg':
        ax, ay, bx, by, hw = s[1:6]
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        tt = np.zeros_like(X) if L2 == 0 else np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1)
        return np.hypot(X - (ax + tt * vx), Y - (ay + tt * vy)) - hw


def cells(s, R):
    x0, y0, x1, y1 = sbbox(s)
    i0, i1 = max(0, int(math.floor((x0 - R) / G))), min(W - 1, int(math.ceil((x1 + R) / G)))
    j0, j1 = max(0, int(math.floor((y0 - R) / G))), min(H - 1, int(math.ceil((y1 + R) / G)))
    if i1 < i0 or j1 < j0:
        return None
    X, Y = np.meshgrid(XS[i0:i1 + 1], YS[j0:j1 + 1])
    return (slice(j0, j1 + 1), slice(i0, i1 + 1)), sdist(s, X, Y) < R


# ---------------- read board ----------------
def load(path):
    b = pcbnew.LoadBoard(path)
    for t in list(b.GetTracks()):
        b.Remove(t)
    pads, holes, statics, courts = [], [], [], []
    for fp in b.GetFootprints():
        tht = False
        for p in fp.Pads():
            c = p.GetPosition(); cx, cy = pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY
            a = p.GetAttribute()
            if a == pcbnew.PAD_ATTRIB_NPTH:
                holes.append((cx, cy, pcbnew.ToMM(p.GetDrillSize().x) / 2, True))
                continue
            if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
                s = ('circle', cx, cy, pcbnew.ToMM(p.GetSize().x) / 2)
            else:
                bb = p.GetBoundingBox()
                s = ('rect', pcbnew.ToMM(bb.GetX()) - OX, pcbnew.ToMM(bb.GetY()) - OY,
                     pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY)
            net = p.GetNetname()
            pads.append(dict(ref=fp.GetReference(), num=p.GetNumber(), net=net, s=s, c=(cx, cy),
                             tht=(a == pcbnew.PAD_ATTRIB_PTH)))
            if a == pcbnew.PAD_ATTRIB_PTH:
                tht = True
                holes.append((cx, cy, pcbnew.ToMM(p.GetDrillSize().x) / 2, False))
        if tht:
            cy_ = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
            courts.append(('rect', pcbnew.ToMM(cy_.GetX()) - OX, pcbnew.ToMM(cy_.GetY()) - OY,
                           pcbnew.ToMM(cy_.GetRight()) - OX, pcbnew.ToMM(cy_.GetBottom()) - OY))
    title = None
    for d in list(b.GetDrawings()):
        if d.GetLayer() == pcbnew.F_Cu and isinstance(d, pcbnew.PCB_TEXT):
            if len(d.GetText()) > 8:            # the long title: placed again after routing
                title = d.GetText(); d.SetLayer(pcbnew.Cmts_User); continue   # (Remove() breaks KiCad 7 SWIG types)
            bb = d.GetBoundingBox()
            statics.append(('rect', pcbnew.ToMM(bb.GetX()) - OX, pcbnew.ToMM(bb.GetY()) - OY,
                            pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY))
    return b, pads, holes, statics, courts, title


# ---------------- obstacle maps ----------------
class Maps:
    def __init__(self):
        self.tot = {k: np.zeros((H, W), np.int16) for k in RAD}
        self.per = {k: {} for k in RAD}
        self.B = np.zeros((H, W), np.int16)       # component side: holes, part bodies, other jumper wires

    def copy(self):
        m = Maps.__new__(Maps)
        m.tot = {k: v.copy() for k, v in self.tot.items()}
        m.per = {k: {n: a.copy() for n, a in d.items()} for k, d in self.per.items()}
        m.B = self.B.copy()
        return m

    def stamp(self, s, net, sign=1):
        for k, R in RAD.items():
            r = cells(s, R)
            if r is None:
                continue
            sl, m = r
            self.tot[k][sl] += sign * m
            if net is not None:
                if net not in self.per[k]:
                    self.per[k][net] = np.zeros((H, W), np.int16)
                self.per[k][net][sl] += sign * m

    def stampB(self, s, R, sign=1):
        r = cells(s, R)
        if r is not None:
            self.B[r[0]] += sign * r[1]

    def free(self, k, net):
        o = self.tot[k] - (self.per[k][net] if net in self.per[k] else 0)
        return o == 0


def edge_mask(margin):
    X, Y = np.meshgrid(XS, YS)
    d = np.minimum(np.minimum(X, BW - X), np.minimum(Y, BH - Y))
    return d >= margin


EDGE_OK = {'sig': edge_mask(HW['sig'] + EDGE + MARG), 'pow': edge_mask(HW['pow'] + EDGE + MARG),
           'via': edge_mask(HW['via'] + EDGE + MARG)}
EDGE_B = edge_mask(1.5)


WINDOWS = [tuple(float(v) for v in w.split(',')) for w in _os.environ.get('WINDOW', '').split(';') if w.strip()]


def base_maps(pads, holes, statics, courts):
    M = Maps()
    for (wx0, wy0, wx1, wy1) in WINDOWS:     # interior cut-out: copper keeps EDGE from it, no jumper wire over it
        g = EDGE - CLR + 0.05
        M.stamp(('rect', wx0 - g, wy0 - g, wx1 + g, wy1 + g), '__static__')
        M.stampB(('rect', wx0, wy0, wx1, wy1), 1.0)
    for p in pads:
        M.stamp(p['s'], p['net'])
    for s in statics:
        M.stamp(s, '__static__')
    for (cx, cy, r, npth) in holes:
        if npth:   # mounting hole: copper must stay HOLECLR from the hole edge
            M.stamp(('circle', cx, cy, r + HOLECLR - CLR), '__static__')
            M.stampB(('circle', cx, cy, r), 0.6)
        else:
            M.stampB(('circle', cx, cy, 0.0), VIA_D / 2 + JUMP_W / 2 + CLR + MARG)
    for s in courts:
        M.stampB(s, 0.3)
    # holes for jumpers may not sit inside or near any pad (any net)
    padvia = np.zeros((H, W), np.int16)
    for p in pads:
        r = cells(p['s'], RAD['via'])
        padvia[r[0]] += r[1]
    return M, padvia == 0


def inside_cells(s):
    r = cells(s, 0.0)
    m = np.zeros((H, W), bool)
    if r is not None:
        sl, mm_ = r
        m[sl] = sdist(s, *np.meshgrid(XS[sl[1]], YS[sl[0]])) <= -0.02
    if not m.any():   # tiny pad: nearest grid point to its centre
        x0, y0, x1, y1 = sbbox(s)
        m[int(round((y0 + y1) / 2 / G)), int(round((x0 + x1) / 2 / G))] = True
    return m


# ---------------- routing ----------------
def path_to_geom(path):
    """path: list of (layer, x, y) from src to dst -> F polylines, vias, B segments"""
    polys, vias, bsegs = [], [], []
    run = [path[0]]
    for q in path[1:]:
        if q[0] != run[-1][0]:          # layer change at the same cell = jumper hole
            if run[-1][0] == 0:
                if len(run) > 1:
                    polys.append([(x, y) for _, x, y in run])
            else:
                bsegs.append(((run[0][1], run[0][2]), (run[-1][1], run[-1][2])))
            vias.append((q[1], q[2]))
            run = [q]
        else:
            run.append(q)
    if run[0][0] == 0 and len(run) > 1:
        polys.append([(x, y) for _, x, y in run])
    out = []
    for pl in polys:                    # merge collinear steps
        pts = [pl[0]]
        for i in range(1, len(pl) - 1):
            a, b, c = pts[-1], pl[i], pl[i + 1]
            d1 = (b[0] - a[0], b[1] - a[1]); d2 = (c[0] - b[0], c[1] - b[1])
            if d1[0] * d2[1] - d1[1] * d2[0] != 0:
                pts.append(b)
        pts.append(pl[-1])
        out.append([(x * G, y * G) for x, y in pts])
    vias = [(x * G, y * G) for x, y in vias]
    bsegs = [((a[0] * G, a[1] * G), (b[0] * G, b[1] * G)) for a, b in bsegs]
    return out, vias, bsegs


PARAMS = dict(b45=2.0, b90=8.0, via=70.0, bmult=1.2)


def route_all(order, pads, base, padvia_ok, costF, maxexp=3_000_000):
    M = base.copy()
    bynet = {}
    for p in pads:
        if p['net'] and not p['net'].startswith('unconnected'):
            bynet.setdefault(p['net'], []).append(p)
    result = {}
    fails = 0
    out = np.zeros(200000, np.int32)
    for net in order:
        pl = bynet[net]
        if len(pl) < 2:
            continue
        k = cls(net)
        freeF = (M.free(k, net) & EDGE_OK[k])
        fF = freeF.astype(np.uint8).ravel()
        tree = inside_cells(pl[0]['s'])
        done = [pl[0]]
        todo = pl[1:]
        geo = dict(tracks=[], vias=[], bsegs=[], w=PWR_W if k == 'pow' else SIG_W)
        while todo:
            p = min(todo, key=lambda q: min(math.dist(q['c'], d['c']) for d in done))
            todo.remove(p)
            src = inside_cells(p['s'])
            dst = tree & freeF
            if not dst.any():
                dst = tree
            ys, xs = np.nonzero(dst)
            viaok = (M.free('via', net) & padvia_ok & (M.B == 0) & EDGE_OK['via']).astype(np.uint8).ravel()
            fB = ((M.B == 0) & EDGE_B).astype(np.uint8).ravel()
            n = lib.route(W, H, fF, fB, viaok, costF, src.astype(np.uint8).ravel(), dst.astype(np.uint8).ravel(),
                          int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()),
                          PARAMS['b45'], PARAMS['b90'], PARAMS['via'], PARAMS['bmult'], maxexp, out, len(out))
            if n < 0:
                fails += 1
                geo.setdefault('failed', []).append((p['ref'], p['num']))
                done.append(p); tree |= src
                continue
            path = [(int(v) // N, int(v) % N % W, int(v) % N // W) for v in out[:n]][::-1]
            polys, vias, bsegs = path_to_geom(path)
            for pl_ in polys:
                for a, b in zip(pl_, pl_[1:]):
                    M.stamp(('seg', a[0], a[1], b[0], b[1], geo['w'] / 2), net)
            for v in vias:
                M.stamp(('circle', v[0], v[1], VIA_D / 2), net)
                M.stampB(('circle', v[0], v[1], 0.0), VIA_D / 2 + JUMP_W / 2 + CLR + MARG)
            for a, b in bsegs:
                M.stampB(('seg', a[0], a[1], b[0], b[1], JUMP_W / 2), JUMP_W / 2 + CLR + MARG)
            geo['tracks'] += polys; geo['vias'] += vias; geo['bsegs'] += bsegs
            for (l, x, y) in path:
                if l == 0:
                    tree[y, x] = True
            tree |= src
            done.append(p)
            freeF = (M.free(k, net) & EDGE_OK[k]); fF = freeF.astype(np.uint8).ravel()
        result[net] = geo
    njump = sum(len(g['bsegs']) for g in result.values())
    length = sum(math.dist(a, b) for g in result.values() for pl_ in g['tracks'] for a, b in zip(pl_, pl_[1:]))
    return dict(result=result, fails=fails, jumpers=njump, length=length, maps=M)


def score(r):
    return r['fails'] * 10000 + r['jumpers'] * 100 + r['length'] / 10


if __name__ == '__main__':
    src_pcb, dst_pcb = sys.argv[1], sys.argv[2]
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 300
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    board, pads, holes, statics, courts, title = load(src_pcb)
    base, padvia_ok = base_maps(pads, holes, statics, courts)
    costF = np.zeros(N, np.float32)
    nets = sorted({p['net'] for p in pads if p['net'] and not p['net'].startswith('unconnected')})

    def span(n):
        c = [p['c'] for p in pads if p['net'] == n]
        xs, ys = [q[0] for q in c], [q[1] for q in c]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))

    orders = [
        sorted(nets, key=span),
        [n for n in sorted(nets, key=span) if n not in POWER] + [n for n in sorted(nets, key=span) if n in POWER],
        [n for n in sorted(nets, key=span) if n in POWER] + [n for n in sorted(nets, key=span) if n not in POWER],
    ]
    random.seed(seed)
    best = None
    t0 = time.time(); it = 0
    while True:
        if it < len(orders):
            order = orders[it]
        else:   # perturb the best order: move nets that needed jumpers earlier
            order = list(best['order'])
            bad = [n for n, g in best['result'].items() if g['bsegs'] or g.get('failed')]
            for n in bad:
                if random.random() < 0.7:
                    i0 = order.index(n); order.remove(n); order.insert(random.randint(0, i0), n)
            for _ in range(random.randint(0, 3)):
                i, j = random.randrange(len(order)), random.randrange(len(order))
                order[i], order[j] = order[j], order[i]
        r = route_all(order, pads, base, padvia_ok, costF)
        r['order'] = order
        it += 1
        tag = ''
        if best is None or score(r) < score(best):
            best = r; tag = '  <- best'
        print(f'try {it}: fails {r["fails"]} jumpers {r["jumpers"]} length {r["length"]:.0f} mm  ({time.time()-t0:.0f}s){tag}', flush=True)
        if time.time() - t0 > budget:
            break

    # ---------------- write tracks into the board ----------------
    def V(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))
    for net, g in best['result'].items():
        ni = board.FindNet(net)
        for pl in g['tracks']:
            for a, b in zip(pl, pl[1:]):
                t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(pcbnew.FromMM(g['w']))
                t.SetLayer(pcbnew.F_Cu); t.SetNet(ni); board.Add(t)
        for v in g['vias']:
            via = pcbnew.PCB_VIA(board); via.SetPosition(V(*v)); via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetWidth(pcbnew.FromMM(VIA_D)); via.SetDrill(pcbnew.FromMM(VIA_DRILL)); via.SetNet(ni); board.Add(via)
        for a, b in g['bsegs']:
            t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(pcbnew.FromMM(JUMP_W))
            t.SetLayer(pcbnew.B_Cu); t.SetNet(ni); board.Add(t)
    # title text: find a free spot for it on F.Cu
    if title:
        M = best['maps']
        txt = pcbnew.PCB_TEXT(board); txt.SetText(title); txt.SetLayer(pcbnew.F_Cu)
        txt.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.5), pcbnew.FromMM(1.5))); txt.SetTextThickness(pcbnew.FromMM(0.3))
        tw, th = 0.95 * 1.5 * len(title) + 1.0, 1.5 + 1.0     # stroke font: ~0.95 x height per character, plus 0.5 mm margin
        occ = M.tot['sig'] > 0
        placed = False
        for size in (1.5, 1.2, 1.0):
            scale = size / 1.5
            w_, h_ = tw * scale, th * scale
            cand = []
            for cy in np.arange(4, BH - 4, 0.5):
                for cx in np.arange(w_ / 2 + 2, BW - w_ / 2 - 2, 0.5):
                    i0, i1 = int((cx - w_ / 2) / G), int((cx + w_ / 2) / G)
                    j0, j1 = int((cy - h_ / 2) / G), int((cy + h_ / 2) / G)
                    if not occ[j0:j1 + 1, i0:i1 + 1].any():
                        cand.append((abs(cx - BW / 2) + abs(cy - BH / 2), cx, cy))
            if cand:
                _, cx, cy = min(cand)
                txt.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
                txt.SetTextThickness(pcbnew.FromMM(0.3 if size >= 1.2 else 0.25))
                txt.SetPosition(V(cx, cy)); board.Add(txt); placed = True
                print('title placed at', round(cx, 1), round(cy, 1), 'size', size)
                break
        if not placed:
            txt.SetLayer(pcbnew.F_SilkS); txt.SetPosition(V(BW / 2, BH / 2)); board.Add(txt)
            print('title moved to silkscreen')
    pcbnew.SaveBoard(dst_pcb, board)
    summary = dict(fails=best['fails'], jumpers=best['jumpers'], length=round(best['length'], 1),
                   failed={n: g['failed'] for n, g in best['result'].items() if g.get('failed')},
                   jumper_list=[(n, a, b) for n, g in best['result'].items() for a, b in g['bsegs']],
                   order=best['order'])
    json.dump(summary, open(dst_pcb + '.route.json', 'w'), indent=1)
    print('BEST: fails', best['fails'], 'jumpers', best['jumpers'], 'length', round(best['length']))
