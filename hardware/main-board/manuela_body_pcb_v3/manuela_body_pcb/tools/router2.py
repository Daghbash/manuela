"""Route all nets except GND with tracks, then make GND a copper fill and join the GND islands with wire jumpers.
Usage: python3 router2.py in.kicad_pcb out.kicad_pcb seconds seed"""
import sys, math, random, time, json
import numpy as np
import pcbnew
from scipy import ndimage
import router as R
from router import G, W, H, N, OX, OY, BW, BH, VIA_D, VIA_DRILL, JUMP_W, CLR, MARG, PWR_W, SIG_W

GND = 'GND'
PARAMS = R.PARAMS


def load(path):
    b, pads, holes, statics, courts, title = R.load(path)
    for i in reversed(range(b.GetAreaCount())):
        if not b.GetArea(i).GetIsRuleArea():       # keep-out rule areas stay (the GND fill must respect them)
            b.Remove(b.GetArea(i))
    labels = []
    for d in list(b.GetDrawings()):
        if isinstance(d, pcbnew.PCB_TEXT) and (d.GetLayer() == pcbnew.F_Cu or (d.GetLayer() == pcbnew.Cmts_User and d.GetText() == title)):
            p = d.GetPosition()
            labels.append(dict(obj=d, text=d.GetText(), x=pcbnew.ToMM(p.x) - OX, y=pcbnew.ToMM(p.y) - OY,
                               size=pcbnew.ToMM(d.GetTextSize().y), th=pcbnew.ToMM(d.GetTextThickness())))
            d.SetLayer(pcbnew.Cmts_User)
    for lb in labels:
        if lb['text'] == title:
            lb['x'], lb['y'] = BW / 2, BH / 2
    return b, pads, holes, courts, labels


def connect(M, net, k, src, tree, freeF, costF, maxexp=3_000_000):
    out = np.zeros(200000, np.int32)
    dst = tree & freeF
    if not dst.any():
        dst = tree
    ys, xs = np.nonzero(dst)
    viaok = (M.free('via', net) & PADVIA_OK & (M.B == 0) & R.EDGE_OK['via']).astype(np.uint8).ravel()
    fB = ((M.B == 0) & R.EDGE_B).astype(np.uint8).ravel()
    n = R.lib.route(W, H, freeF.astype(np.uint8).ravel(), fB, viaok, costF, src.astype(np.uint8).ravel(),
                    dst.astype(np.uint8).ravel(), int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()),
                    PARAMS['b45'], PARAMS['b90'], PARAMS['via'], PARAMS['bmult'], maxexp, out, len(out))
    if n < 0:
        return None
    return [(int(v) // N, int(v) % N % W, int(v) % N // W) for v in out[:n]][::-1]


def commit(M, net, w, path, geo, tree):
    polys, vias, bsegs = R.path_to_geom(path)
    for pl in polys:
        for a, b in zip(pl, pl[1:]):
            M.stamp(('seg', a[0], a[1], b[0], b[1], w / 2), net)
    for v in vias:
        M.stamp(('circle', v[0], v[1], VIA_D / 2), net)
        M.stampB(('circle', v[0], v[1], 0.0), VIA_D / 2 + JUMP_W / 2 + CLR + MARG)
    for a, b in bsegs:
        M.stampB(('seg', a[0], a[1], b[0], b[1], JUMP_W / 2), JUMP_W / 2 + CLR + MARG)
    geo['tracks'] += [(w, pl) for pl in polys]; geo['vias'] += vias; geo['bsegs'] += bsegs
    for (l, x, y) in path:
        if l == 0:
            tree[y, x] = True


def route_signals(order, pads, base, costF):
    M = base.copy()
    bynet = {}
    for p in pads:
        if p['net'] and not p['net'].startswith('unconnected'):
            bynet.setdefault(p['net'], []).append(p)
    res, fails = {}, 0
    for net in order:
        pl = bynet[net]
        k = R.cls(net)
        w = PWR_W if k == 'pow' else SIG_W
        geo = dict(tracks=[], vias=[], bsegs=[], failed=[])
        tree = R.inside_cells(pl[0]['s'])
        done, todo = [pl[0]], pl[1:]
        while todo:
            p = min(todo, key=lambda q: min(math.dist(q['c'], d['c']) for d in done))
            todo.remove(p)
            src = R.inside_cells(p['s'])
            path, ww = None, w
            for kk, ww in ((k, w),) + ((('sig', SIG_W),) if k == 'pow' else ()):   # power nets may neck to 0.5 mm
                freeF = M.free(kk, net) & R.EDGE_OK[kk]
                path = connect(M, net, kk, src, tree, freeF, costF)
                if path:
                    break
            if path is None:
                fails += 1; geo['failed'].append((p['ref'], p['num']))
            else:
                commit(M, net, ww, path, geo, tree)
            tree |= src
            done.append(p)
        res[net] = geo
    return M, res, fails


def gnd_fill(M, pads, costF):
    """GND = copper fill on all free area (0.5 mm min width); join its islands with jumpers."""
    geo = dict(tracks=[], vias=[], bsegs=[], failed=[])
    gpads = [p for p in pads if p['net'] == GND]
    freeT = M.free('sig', GND) & R.EDGE_OK['sig']          # where a GND track may run
    fill = freeT.copy()                                      # where the GND pour really exists
    import os as _os
    if _os.environ.get('NOPOUR'):                           # rule area without copper pour (RC522 antenna): tracks only
        x0, y0, x1, y1 = map(float, _os.environ['NOPOUR'].split(','))
        fill[max(0, int(y0 / G)):int(y1 / G) + 1, max(0, int(x0 / G)):int(x1 / G) + 1] = False
    lab, nlab = ndimage.label(fill, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    padcomp = {}
    for p in gpads:
        ids = set(np.unique(lab[R.inside_cells(p['s']) & fill])) - {0}
        padcomp[(p['ref'], p['num'])] = ids
    comps = set().union(*padcomp.values())
    # pads that touch no fill area at all must be reached by a track
    lonely = [p for p in gpads if not padcomp[(p['ref'], p['num'])]]
    if not comps:
        return geo, 0, len(gpads)
    sizes = {c: int((lab == c).sum()) for c in comps}
    main = max(comps, key=lambda c: sizes[c])
    tree = (lab == main)
    joined = {main}
    njump = 0
    fails = 0
    pending = sorted(comps - joined, key=lambda c: -sizes[c])
    while pending:
        # nearest pending island to the joined area
        c = pending.pop(0)
        if c in joined:
            continue
        src = (lab == c)
        path = connect(M, GND, 'sig', src, tree, freeT, costF)
        if path is None:
            fails += 1; geo['failed'].append(('island', int(c))); continue
        before = len(geo['bsegs'])
        commit(M, GND, SIG_W, path, geo, tree)
        njump += len(geo['bsegs']) - before
        # everything the path touched on F joins the tree
        touched = {int(lab[y, x]) for (l, x, y) in path if l == 0} - {0}
        for t in touched | {c}:
            tree |= (lab == t); joined.add(t)
    for p in lonely:
        src = R.inside_cells(p['s'])
        path = connect(M, GND, 'sig', src, tree, freeT | src, costF)
        if path is None:
            fails += 1; geo['failed'].append((p['ref'], p['num']))
        else:
            commit(M, GND, SIG_W, path, geo, tree)
    # GND tracks inside the fill are not needed: the fill covers them. Keep only the jumper parts.
    geo['tracks'] = [(w, pl) for (w, pl) in geo['tracks'] if not all(fill[int(round(y / G)), int(round(x / G))] for x, y in pl)]
    return geo, njump, fails


def place_text(M, obj, text, x, y, size, th, board, maxr=6.0):
    """put copper text at the free spot nearest (x, y) (it may sit inside the GND fill)."""
    w_ = 0.95 * size * len(text) + 0.6
    h_ = size + 0.6
    occ = M.tot['sig'] > 0
    best = None
    for r in np.arange(0, maxr, 0.25):
        for a in np.linspace(0, 2 * math.pi, max(1, int(8 * r) + 1), endpoint=False):
            cx, cy = x + r * math.cos(a), y + r * math.sin(a)
            i0, i1 = int((cx - w_ / 2) / G) - 1, int((cx + w_ / 2) / G) + 1
            j0, j1 = int((cy - h_ / 2) / G) - 1, int((cy + h_ / 2) / G) + 1
            if i0 < 3 or j0 < 3 or i1 > W - 4 or j1 > H - 4:
                continue
            if not occ[j0:j1 + 1, i0:i1 + 1].any():
                best = (float(cx), float(cy)); break
        if best:
            break
    if best is None:
        return None
    t = obj
    t.SetLayer(pcbnew.F_Cu)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size))); t.SetTextThickness(pcbnew.FromMM(th))
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(best[0] + OX), pcbnew.FromMM(best[1] + OY)))
    M.stamp(('rect', best[0] - w_ / 2, best[1] - h_ / 2, best[0] + w_ / 2, best[1] + h_ / 2), '__text__')
    return best


if __name__ == '__main__':
    src_pcb, dst_pcb = sys.argv[1], sys.argv[2]
    budget = float(sys.argv[3]) if len(sys.argv) > 3 else 120
    random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
    board, pads, holes, courts, labels = load(src_pcb)
    base, PADVIA_OK = R.base_maps(pads, holes, [], courts)
    R.PADVIA_OK = PADVIA_OK
    # small extra cost close to GND pads keeps a way open for the GND fill
    costF2 = np.zeros((H, W), np.float32)
    for p in pads:
        if p['net'] == GND:
            r = R.cells(p['s'], 1.6)
            costF2[r[0]] += 0.6 * r[1]
    costs = [np.zeros(N, np.float32), costF2.ravel().copy()]
    nets = sorted({p['net'] for p in pads if p['net'] and not p['net'].startswith('unconnected') and p['net'] != GND})

    def span(n):
        c = [p['c'] for p in pads if p['net'] == n]
        return (max(q[0] for q in c) - min(q[0] for q in c)) + (max(q[1] for q in c) - min(q[1] for q in c))
    base_orders = [sorted(nets, key=span),
                   [n for n in sorted(nets, key=span) if n in R.POWER] + [n for n in sorted(nets, key=span) if n not in R.POWER],
                   sorted(nets, key=span, reverse=True)]
    best = None; t0 = time.time(); it = 0
    while True:
        ci = it % 2
        if it < 2 * len(base_orders):
            order = list(base_orders[it // 2])
        else:
            order = list(best['order']); ci = best['ci']
            bad = [n for n, g in best['res'].items() if g['bsegs'] or g['failed']]
            for n in bad:
                if random.random() < 0.7:
                    i0 = order.index(n); order.remove(n); order.insert(random.randint(0, i0), n)
            for _ in range(random.randint(0, 3)):
                i, j = random.randrange(len(order)), random.randrange(len(order))
                order[i], order[j] = order[j], order[i]
        M, res, fails = route_signals(order, pads, base, costs[ci])
        sj = sum(len(g['bsegs']) for g in res.values())
        gg, gj, gf = gnd_fill(M, pads, costs[0])
        L = sum(math.dist(a, b) for g in res.values() for (w, pl) in g['tracks'] for a, b in zip(pl, pl[1:]))
        sc = (fails + gf) * 10000 + (sj + gj) * 100 + L / 10
        it += 1
        tag = ''
        if best is None or sc < best['sc']:
            best = dict(sc=sc, order=order, ci=ci, res=res, gnd=gg, M=M, fails=fails + gf, sj=sj, gj=gj, L=L)
            tag = '  <- best'
        print(f'try {it}: fails {fails}+{gf} jumpers signal {sj} gnd {gj} length {L:.0f}  ({time.time()-t0:.0f}s){tag}', flush=True)
        if time.time() - t0 > budget:
            break

    res = dict(best['res']); res[GND] = best['gnd']; M = best['M']

    def V(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(float(x) + OX), pcbnew.FromMM(float(y) + OY))
    for net, g in res.items():
        ni = board.FindNet(net)
        for (w, pl) in g['tracks']:
            for a, b in zip(pl, pl[1:]):
                t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(pcbnew.FromMM(w))
                t.SetLayer(pcbnew.F_Cu); t.SetNet(ni); board.Add(t)
        for v in g['vias']:
            via = pcbnew.PCB_VIA(board); via.SetPosition(V(*v)); via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetWidth(pcbnew.FromMM(VIA_D)); via.SetDrill(pcbnew.FromMM(VIA_DRILL)); via.SetNet(ni); board.Add(via)
        for a, b in g['bsegs']:
            t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(pcbnew.FromMM(JUMP_W))
            t.SetLayer(pcbnew.B_Cu); t.SetNet(ni); board.Add(t)
    # labels back, as close as possible to where they were
    placed = []
    for lb in labels:
        if len(lb['text']) > 8:
            continue
        p = place_text(M, lb['obj'], lb['text'], lb['x'], lb['y'], lb['size'], lb['th'], board, maxr=4.0)
        if p is None:
            lb['obj'].SetLayer(pcbnew.F_SilkS)
        placed.append((lb['text'], lb['x'], lb['y'], p))
    title = [lb for lb in labels if len(lb['text']) > 8]
    for lb in title:
        p = None
        for size in (1.5, 1.2, 1.0):
            p = place_text(M, lb['obj'], lb['text'], BW / 2, BH / 2, size, 0.3 if size > 1 else 0.25, board, maxr=40)
            if p:
                break
        if p is None:
            lb['obj'].SetLayer(pcbnew.F_SilkS)
        placed.append((lb['text'], lb['x'], lb['y'], p))
    # GND copper fill
    z = pcbnew.ZONE(board); z.SetLayer(pcbnew.F_Cu); z.SetNet(board.FindNet(GND))
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((0, 0), (BW, 0), (BW, BH), (0, BH)):
        ol.Append(pcbnew.FromMM(x + OX), pcbnew.FromMM(y + OY))
    z.SetLocalClearance(pcbnew.FromMM(CLR)); z.SetMinThickness(pcbnew.FromMM(0.5))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName('GND fill')
    board.Add(z)
    zones = pcbnew.ZONES(); zones.append(z)
    board.BuildConnectivity()
    pcbnew.ZONE_FILLER(board).Fill(zones)
    pcbnew.SaveBoard(dst_pcb, board)
    summary = dict(fails=best['fails'], signal_jumpers=best['sj'], gnd_jumpers=best['gj'], length=round(best['L'], 1),
                   failed={n: g['failed'] for n, g in res.items() if g['failed']},
                   jumpers=[(n, [round(v, 2) for v in a], [round(v, 2) for v in b]) for n, g in res.items() for a, b in g['bsegs']],
                   labels=[(t, x, y, p) for t, x, y, p in placed], order=best['order'], costs=best['ci'])
    json.dump(summary, open(dst_pcb + '.route.json', 'w'), indent=1)
    print('BEST: fails', best['fails'], 'signal jumpers', best['sj'], 'gnd jumpers', best['gj'], 'length', round(best['L']))
    print('labels', [(t, p is not None) for t, x, y, p in placed])
