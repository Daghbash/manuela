"""Negotiated-congestion (PathFinder) single-sided router + GND fill.
python3 router3.py in.kicad_pcb out.kicad_pcb [iterations] [seed]"""
import sys, math, random, time, json
import numpy as np
from scipy import ndimage
import pcbnew
import router as R
import router2 as R2
from router import G, W, H, N, OX, OY, BW, BH, VIA_D, VIA_DRILL, JUMP_W, CLR, MARG, PWR_W, SIG_W

GND = 'GND'
R.POWER.discard(GND)          # GND routed as 0.5 mm tracks, then thickened by the fill

GROW = float(__import__('os').environ.get('GROW', '1.3'))
import os
P = dict(b45=2.0, b90=8.0, via=float(os.environ.get('VIA', '300')), bmult=float(os.environ.get('BMULT', '3')))
NOJUMP = {'+VBAT', '+5V', '/BAT_IN', '/5V_C6', '/ML_A', '/ML_B', '/MR_A', '/MR_B'}
if os.environ.get('NOJUMPNETS') is not None:
    NOJUMP = set(n for n in os.environ['NOJUMPNETS'].split(',') if n)
if os.environ.get('ALLSIG'):
    R.POWER.clear(); NOJUMP.clear()
GND_MODE = os.environ.get('GNDMODE', 'net')   # net | fill | pour (GND pads only need to reach the pour area)
NOPOUR_MASK = np.zeros((H, W), bool)
if os.environ.get('NOPOUR'):
    _x0, _y0, _x1, _y1 = map(float, os.environ['NOPOUR'].split(','))
    NOPOUR_MASK[max(0, int(_y0 / G)):int(_y1 / G) + 1, max(0, int(_x0 / G)):int(_x1 / G) + 1] = True   # 'net' = route GND as tracks, 'fill' = fill + island jumpers
OUT = np.zeros(400000, np.int32)
PRE_TRACKS, PRE_JUMPS = [], []


GUIDE = json.load(open(os.environ['GUIDE'])) if os.environ.get('GUIDE') else {}


def guide_pen(spec):
    X, Y = np.meshgrid(R.XS, R.YS)
    d = np.full((H, W), 1e9, np.float32)
    for pts in spec['lines']:
        for a, b in zip(pts, pts[1:]):
            d = np.minimum(d, R.sdist(('seg', a[0], a[1], b[0], b[1], 0.0), X, Y))
    return np.where(d > spec.get('w', 2.0), spec.get('pen', 4.0), 0.0).astype(np.float32)


JUMPCOST = {n: float(c) for n, c in (x.rsplit(':', 1) for x in os.environ.get('JUMPCOST', '').split(';') if x)}


def astar(fF, fB, viaok, cost, src, dst, via=None):
    ys, xs = np.nonzero(dst)
    n = R.lib.route(W, H, fF, fB, viaok, cost, src.astype(np.uint8).ravel(), dst.astype(np.uint8).ravel(),
                    int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()),
                    P['b45'], P['b90'], P['via'] if via is None else via, P['bmult'], 4_000_000, OUT, len(OUT))
    if n < 0:
        return None
    return [(int(v) // N, int(v) % N % W, int(v) % N // W) for v in OUT[:n]][::-1]


class Router:
    def __init__(self, pads, holes, courts, statics=()):
        self.pads = pads
        self.hard, self.padvia_ok = R.base_maps(pads, holes, list(statics), courts)
        self.soft = R.Maps()                         # tracks + jumper holes of every net
        self.Bs = np.zeros((H, W), np.int16)         # jumper holes / wires (all nets)
        self.Bper = {}
        self.bynet = {}
        for p in pads:
            if p['net'] and not p['net'].startswith('unconnected'):
                self.bynet.setdefault(p['net'], []).append(p)
        self.geo = {}
        self.stamps = {}
        self.nojump_extra = set()
        self.gndcost = np.zeros((H, W), np.float32)
        self.gpen = {n: guide_pen(sp) for n, sp in GUIDE.items()}
        # pads of one net that already touch (hand-planned tracks, jumper pairs) count as one connected group
        self.group = {}
        for net, pl in self.bynet.items():
            if not any(p['ref'] in ('PRE', 'PREJ') for p in pl):
                continue
            par = list(range(len(pl)))
            def f(i):
                while par[i] != i:
                    par[i] = par[par[i]]; i = par[i]
                return i
            masks = [R.inside_cells(p['s']) | R.inside_cells((p['s'][0],) + p['s'][1:-1] + (p['s'][-1] + 0.05,)) for p in pl]
            for i in range(len(pl)):
                q = pl[i].get('partner')
                if q is not None:
                    j = next(k for k, x in enumerate(pl) if x is q); par[f(i)] = f(j)
                for j in range(i + 1, len(pl)):
                    if (masks[i] & masks[j]).any():
                        par[f(i)] = f(j)
            groups = {}
            for i in range(len(pl)):
                groups.setdefault(f(i), []).append(pl[i])
            for g in groups.values():
                for p in g:
                    self.group[id(p)] = g
        for p in pads:
            if p['net'] == GND:
                r = R.cells(p['s'], 1.6)
                self.gndcost[r[0]] += 0.5 * r[1]

    # ---- bookkeeping
    def add(self, net, kind, shape, sign=1):
        if kind == 'F':
            self.soft.stamp(shape, net, sign)
        else:      # B: jumper hole or wire, radius in shape[-1]
            s, rad = shape
            r = R.cells(s, rad)
            if r is None:
                return
            self.Bs[r[0]] += sign * r[1]
            if net not in self.Bper:
                self.Bper[net] = np.zeros((H, W), np.int16)
            self.Bper[net][r[0]] += sign * r[1]

    def ripup(self, net):
        for kind, shape in self.stamps.get(net, []):
            self.add(net, kind, shape, -1)
        self.stamps[net] = []
        self.geo[net] = dict(tracks=[], vias=[], bsegs=[], failed=[], cells=[])

    def commit(self, net, w, path, tree):
        g = self.geo[net]
        polys, vias, bsegs = R.path_to_geom(path)
        for pl in polys:
            for a, b in zip(pl, pl[1:]):
                sh = ('seg', a[0], a[1], b[0], b[1], w / 2)
                self.add(net, 'F', sh); self.stamps[net].append(('F', sh))
            g['tracks'].append((w, pl))
        for v in vias:
            sh = ('circle', v[0], v[1], VIA_D / 2)
            self.add(net, 'F', sh); self.stamps[net].append(('F', sh))
            bsh = (('circle', v[0], v[1], 0.0), VIA_D / 2 + JUMP_W / 2 + CLR + MARG)
            self.add(net, 'B', bsh); self.stamps[net].append(('B', bsh))
            g['vias'].append(v)
        for a, b in bsegs:
            bsh = (('seg', a[0], a[1], b[0], b[1], JUMP_W / 2), JUMP_W / 2 + CLR + MARG)
            self.add(net, 'B', bsh); self.stamps[net].append(('B', bsh))
            g['bsegs'].append((a, b))
        for (l, x, y) in path:
            if l == 0:
                tree[y, x] = True
                g['cells'].append((y, x))

    def others(self, k, net):
        return self.soft.tot[k] - (self.soft.per[k][net] if net in self.soft.per[k] else 0)

    # ---- route one net with soft obstacles (pres = congestion penalty)
    def route_net(self, net, pres, hist, hard_soft=False):
        self.ripup(net)
        pl = self.bynet[net]
        k = R.cls(net)
        w = PWR_W if k == 'pow' else SIG_W
        Bo = self.Bs - (self.Bper[net] if net in self.Bper else 0)
        fB = ((self.hard.B == 0) & (Bo == 0) & R.EDGE_B)
        viaok = (self.hard.free('via', net) & self.padvia_ok & fB & R.EDGE_OK['via'] & (self.others('via', net) == 0))
        if net in NOJUMP or net in self.nojump_extra:
            viaok = np.zeros_like(viaok)
        fB8, via8 = fB.astype(np.uint8).ravel(), viaok.astype(np.uint8).ravel()
        if net == GND and GND_MODE == 'pour':
            if not hasattr(self, 'padcells'):
                self.padcells = np.zeros((H, W), bool)
                for q in self.pads:
                    if q['ref'] not in ('PRE', 'PREJ'):
                        self.padcells |= R.cells(q['s'], 0.25) is not None and R.inside_cells(q['s'])
            pour = self.hard.free('sig', net) & (self.others('sig', net) == 0) & R.EDGE_OK['sig'] & ~NOPOUR_MASK & ~self.padcells
            pour = ndimage.binary_opening(pour, iterations=2)          # the pour has a minimum width
            lab_, n_ = ndimage.label(pour)
            if n_ > 1:                                                  # only the main pour area counts as GND
                sizes = ndimage.sum(pour, lab_, range(1, n_ + 1))
                pour = lab_ == (int(np.argmax(sizes)) + 1)
            tree = pour.copy()
            done, todo = [], []
            for p in pl:
                (done if (ndimage.binary_dilation(R.inside_cells(p['s']), iterations=3) & pour).sum() >= 6 else todo).append(p)
            for p in done:
                tree |= R.inside_cells(p['s'])
            if not done:
                done, todo = [pl[0]], list(pl[1:]); tree |= R.inside_cells(pl[0]['s'])
        else:
            tree = R.inside_cells(pl[0]['s'])
            done, todo = [pl[0]], list(pl[1:])

        def absorb(p):                      # pads already joined by hand-planned copper / jumpers are connected too
            for q in self.group.get(id(p), ()):
                if any(x is q for x in todo):
                    todo[:] = [x for x in todo if x is not q]
                    done.append(q)
                    tree[:] |= R.inside_cells(q['s'])
        for p0 in list(done):
            absorb(p0)
        while todo:
            p = min(todo, key=lambda q: min(math.dist(q['c'], d['c']) for d in done)) if done else todo[0]
            todo.remove(p)
            src = R.inside_cells(p['s'])
            path = None
            for kk, ww in ((k, w),) + ((('sig', SIG_W),) if k == 'pow' else ()):
                hardfree = self.hard.free(kk, net) & R.EDGE_OK[kk]
                occ = self.others(kk, net) > 0
                if hard_soft:
                    hardfree = hardfree & ~occ
                    cost = hist + self.gndcost
                else:
                    cost = hist + self.gndcost + pres * occ
                if net in self.gpen:
                    cost = cost + self.gpen[net]
                dst = tree & hardfree
                if not dst.any():
                    dst = tree
                path = astar(hardfree.astype(np.uint8).ravel(), fB8, via8, cost.astype(np.float32).ravel(), src, dst, JUMPCOST.get(net))
                if path:
                    break
            if path is None:
                self.geo[net]['failed'].append((p['ref'], p['num']))
            else:
                self.commit(net, ww, path, tree)
            tree |= src
            done.append(p)
            absorb(p)

    def conflicts(self):
        """cells where a net's track centre lies inside another net's clearance zone"""
        bad = {}
        for net, g in self.geo.items():
            if not g['cells']:
                continue
            k = R.cls(net)
            occ = self.others(k, net) > 0
            ys = np.array([c[0] for c in g['cells']]); xs = np.array([c[1] for c in g['cells']])
            m = occ[ys, xs]
            if m.any():
                bad[net] = (ys[m], xs[m])
        return bad


def run(pads, holes, courts, order, iters, seed, log=True, statics=()):
    random.seed(seed)
    rt = Router(pads, holes, courts, statics)
    hist = np.zeros((H, W), np.float32)
    pres = 0.5
    best = None
    for it in range(iters):
        for net in order:
            rt.route_net(net, pres, hist)
        bad = rt.conflicts()
        nconf = sum(len(v[0]) for v in bad.values())
        nj = sum(len(g['bsegs']) for g in rt.geo.values())
        if log:
            print(f'  iter {it+1}: conflict cells {nconf} in {len(bad)} nets, jumpers {nj}, pres {pres:.1f}', flush=True)
        for net, (ys, xs) in bad.items():
            hist[ys, xs] += 1.0
        if not bad:
            break
        pres *= GROW
        # nets in conflict are routed first next time
        order = [n for n in order if n in bad] + [n for n in order if n not in bad]
    # legalise: reroute conflicting nets with other nets as hard obstacles
    bad = rt.conflicts()
    tries = 0
    while bad and tries < 4:
        for net in list(bad):
            rt.route_net(net, pres, hist, hard_soft=True)
        bad = rt.conflicts(); tries += 1
    if not bad:
        improve(rt, hist, log=log)
        bad = rt.conflicts()
    return rt, bad


def njumps(rt):
    return sum(len(g['bsegs']) for g in rt.geo.values())


def improve(rt, hist, rounds=3, log=True):
    """Rip up each net that uses jumpers and try to route it again with fewer (others stay fixed)."""
    import copy
    for rnd in range(rounds):
        changed = False
        for net in sorted(rt.geo, key=lambda n: -len(rt.geo[n]['bsegs'])):
            old_n = len(rt.geo[net]['bsegs']); old_f = len(rt.geo[net]['failed'])
            if old_n == 0 and old_f == 0:
                continue
            saved_geo, saved_st = copy.deepcopy(rt.geo[net]), list(rt.stamps[net])
            for forbid in (True, False):
                if forbid:
                    rt.nojump_extra.add(net)
                rt.route_net(net, 1.0, hist, hard_soft=True)
                rt.nojump_extra.discard(net)
                new_n = len(rt.geo[net]['bsegs']); new_f = len(rt.geo[net]['failed'])
                if (new_f, new_n) < (old_f, old_n):
                    changed = True
                    if log:
                        print(f'    improve {net}: jumpers {old_n}->{new_n}, fails {old_f}->{new_f}', flush=True)
                    break
                # put the old routing back
                rt.ripup(net)
                for kind, shape in saved_st:
                    rt.add(net, kind, shape)
                rt.stamps[net] = list(saved_st); rt.geo[net] = copy.deepcopy(saved_geo)
        if not changed:
            break


def write(board, rt, gnd_geo, labels, M_for_text, dst_pcb):
    def V(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(float(x) + OX), pcbnew.FromMM(float(y) + OY))
    allgeo = dict(rt.geo)
    if gnd_geo['tracks'] or gnd_geo['vias'] or gnd_geo['bsegs'] or GND not in allgeo:
        allgeo[GND] = gnd_geo
    for net, g in allgeo.items():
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
    for net, w, a, b_ in PRE_TRACKS:
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b_)); t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(pcbnew.F_Cu); t.SetNet(board.FindNet(net)); board.Add(t)
    for net, a, b_ in PRE_JUMPS:
        for p in (a, b_):
            via = pcbnew.PCB_VIA(board); via.SetPosition(V(*p)); via.SetViaType(pcbnew.VIATYPE_THROUGH)
            via.SetWidth(pcbnew.FromMM(VIA_D)); via.SetDrill(pcbnew.FromMM(VIA_DRILL)); via.SetNet(board.FindNet(net)); board.Add(via)
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b_)); t.SetWidth(pcbnew.FromMM(JUMP_W))
        t.SetLayer(pcbnew.B_Cu); t.SetNet(board.FindNet(net)); board.Add(t)
    placed = []
    for lb in labels:
        if len(lb['text']) > 8:
            continue
        p = R2.place_text(M_for_text, lb['obj'], lb['text'], lb['x'], lb['y'], lb['size'], lb['th'], board, maxr=4.0)
        if p is None:
            lb['obj'].SetLayer(pcbnew.F_SilkS)
        placed.append((lb['text'], p is not None))
    for lb in labels:
        if len(lb['text']) > 8:
            p = None
            for size in (1.5, 1.2, 1.0):
                p = R2.place_text(M_for_text, lb['obj'], lb['text'], BW / 2, BH / 2, size, 0.3 if size > 1 else 0.25, board, maxr=40)
                if p:
                    break
            if p is None:
                lb['obj'].SetLayer(pcbnew.F_SilkS)
            placed.append((lb['text'], p is not None))
    z = pcbnew.ZONE(board); z.SetLayer(pcbnew.F_Cu); z.SetNet(board.FindNet(GND))
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((0, 0), (BW, 0), (BW, BH), (0, BH)):  # board size from router.py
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
    return placed


if __name__ == '__main__':
    src_pcb, dst_pcb = sys.argv[1], sys.argv[2]
    iters = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    seeds = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    board, pads, holes, courts, labels = R2.load(src_pcb)
    statics = []
    if os.environ.get('PREROUTE'):       # fixed hand-planned tracks / jumpers: virtual pads of their net
        for net, sp in json.load(open(os.environ['PREROUTE'])).items():
            w0 = sp.get('w', 0.5)
            for li, (w, pts) in enumerate([(w0, p) for p in sp.get('lines', [])] + [tuple(x) for x in sp.get('wlines', [])]):
                for k, (a, b_) in enumerate(zip(pts, pts[1:])):
                    pads.append(dict(ref='PRE', num=f'{li}.{k}', net=net, s=('seg', a[0], a[1], b_[0], b_[1], w / 2),
                                     c=((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2), tht=False))
                    PRE_TRACKS.append((net, w, a, b_))
            for ji, (x0, y0, x1, y1) in enumerate(sp.get('jumps', [])):
                ends = []
                for k, (x, y) in enumerate(((x0, y0), (x1, y1))):
                    ends.append(dict(ref='PREJ', num=f'{ji}.{k}', net=net, s=('circle', x, y, VIA_D / 2), c=(x, y), tht=True))
                    holes.append((x, y, VIA_DRILL / 2, False))
                ends[0]['partner'], ends[1]['partner'] = ends[1], ends[0]
                pads += ends
                courts.append(('seg', x0, y0, x1, y1, JUMP_W / 2 + CLR))      # the wire on the component side
                PRE_JUMPS.append((net, (x0, y0), (x1, y1)))
    if os.environ.get('KEEPOUT'):        # extra copper keep-outs, e.g. rounded board corners: JSON list of [x0, y0, x1, y1]
        statics += [('rect', *r) for r in json.load(open(os.environ['KEEPOUT']))]
    if os.environ.get('RESERVE'):        # keep the copper pin marks where they are: routing goes around them
        for lb in labels:
            if len(lb['text']) <= 8:
                w_ = 0.95 * lb['size'] * len(lb['text']) + 0.6 + 2 * G + 0.6   # the box R2.place_text needs free + track clearance spill
                h_ = lb['size'] + 0.6 + 2 * G + 0.6
                statics.append(('rect', lb['x'] - w_ / 2, lb['y'] - h_ / 2, lb['x'] + w_ / 2, lb['y'] + h_ / 2))
    nets = sorted({p['net'] for p in pads if p['net'] and not p['net'].startswith('unconnected') and (GND_MODE in ('net', 'pour') or p['net'] != GND)})

    def span(n):
        c = [p['c'] for p in pads if p['net'] == n]
        return (max(q[0] for q in c) - min(q[0] for q in c)) + (max(q[1] for q in c) - min(q[1] for q in c))
    best = None
    t0 = time.time()
    shift = int(os.environ.get('SEED', '0'))
    for s in range(shift, shift + seeds):
        order = sorted(nets, key=span)
        if s:
            random.seed(s); random.shuffle(order)
        rt, bad = run(pads, holes, courts, order, iters, s, statics=statics)
        # GND fill on the result
        M = R.Maps(); M.tot = {k: rt.hard.tot[k] + rt.soft.tot[k] for k in R.RAD}
        M.per = {k: {} for k in R.RAD}
        for k in R.RAD:
            for n in set(rt.hard.per[k]) | set(rt.soft.per[k]):
                a = rt.hard.per[k].get(n); b_ = rt.soft.per[k].get(n)
                M.per[k][n] = (a if a is not None else 0) + (b_ if b_ is not None else 0)
        M.B = rt.hard.B + rt.Bs
        for k in R.RAD:                  # reserved label spots are free again for the labels themselves
            st = M.per[k].pop('__static__', None)
            if st is not None:
                M.tot[k] = M.tot[k] - st
        R2.PADVIA_OK = rt.padvia_ok
        if GND_MODE in ('net', 'pour'):
            gg, gj, gf = dict(tracks=[], vias=[], bsegs=[], failed=[]), 0, 0
        else:
            R2.PARAMS.update(P)
            gg, gj, gf = R2.gnd_fill(M, pads, np.zeros(N, np.float32))
        sj = sum(len(g['bsegs']) for g in rt.geo.values())
        sf = sum(len(g['failed']) for g in rt.geo.values())
        L = sum(math.dist(a, b) for g in rt.geo.values() for (w, pl) in g['tracks'] for a, b in zip(pl, pl[1:]))
        sc = (sf + gf + len(bad)) * 10000 + (sj + gj) * 100 + L / 10
        print(f'seed {s}: conflicts {len(bad)} fails {sf}+{gf} jumpers signal {sj} gnd {gj} length {L:.0f}  ({time.time()-t0:.0f}s)', flush=True)
        if best is None or sc < best[0]:
            best = (sc, rt, gg, M, bad, sj, gj, sf + gf, L)
    sc, rt, gg, M, bad, sj, gj, nf, L = best
    placed = write(board, rt, gg, labels, M, dst_pcb)
    summary = dict(conflicts=list(bad), fails=nf, signal_jumpers=sj, gnd_jumpers=gj, length=round(L, 1),
                   failed={n: g['failed'] for n, g in list(rt.geo.items()) + [(GND, gg)] if g['failed']},
                   jumpers=[(n, [round(v, 2) for v in a], [round(v, 2) for v in b]) for n, g in list(rt.geo.items()) + [(GND, gg)] for a, b in g['bsegs']],
                   labels=placed)
    json.dump(summary, open(dst_pcb + '.route.json', 'w'), indent=1)
    print('BEST: conflicts', len(bad), 'fails', nf, 'signal jumpers', sj, 'gnd jumpers', gj, 'length', round(L))
    print('labels', placed)
