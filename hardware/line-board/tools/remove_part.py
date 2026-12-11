"""Remove one footprint from a routed board and prune only the copper that served it.
python3 remove_part.py board.kicad_pcb REF
- deletes the footprint block (text edit, so pcbnew never has to Remove() anything)
- repeatedly deletes track segments / vias of the part's nets whose end touches nothing
  (no other segment end, no pad, no via); junctions stay, so every other connection is untouched
- deletes copper pin marks (gr_text on F.Cu) within 4 mm of the part's pads
- then refills the zones with pcbnew"""
import sys, re, math, pcbnew

f, REF = sys.argv[1], sys.argv[2]
src = open(f).read()


def blocks(s):
    """top-level child blocks of (kicad_pcb ...): list of (start, end) char spans"""
    out, i, depth, start = [], 0, 0, None
    while i < len(s):
        c = s[i]
        if c == '"':
            i += 1
            while s[i] != '"':
                i += 2 if s[i] == '\\' else 1
        elif c == '(':
            depth += 1
            if depth == 2: start = i
        elif c == ')':
            if depth == 2: out.append((start, i + 1))
            depth -= 1
        i += 1
    return out


B = blocks(src)
text = lambda sp: src[sp[0]:sp[1]]

# pads of every footprint, read with pcbnew (read-only)
board = pcbnew.LoadBoard(f)
mm = pcbnew.ToMM
pads, target_pads, part_nets = [], [], set()
for fp in board.GetFootprints():
    for p in fp.Pads():
        sh = p.GetEffectiveShape()
        item = (fp.GetReference(), p, p.GetNetname())
        if fp.GetReference() == REF:
            target_pads.append(item); part_nets.add(p.GetNetname())
        else:
            pads.append(item)
assert target_pads, f'{REF} not found'
print(REF, 'nets:', sorted(n for n in part_nets if n))

segs, vias, texts, fpblock = {}, {}, [], None
for k, sp in enumerate(B):
    t = text(sp)
    if t.startswith('(footprint') and (re.search(r'\(property "Reference" "%s"' % re.escape(REF), t)
                                       or re.search(r'\(fp_text reference "%s"' % re.escape(REF), t)):
        fpblock = k
    elif t.startswith('(segment'):
        m = re.search(r'\(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\) \(width ([-\d.]+)\) \(layer "([^"]+)"\) \(net (\d+)\)', t)
        segs[k] = (float(m[1]), float(m[2]), float(m[3]), float(m[4]), float(m[5]), m[6], int(m[7]))
    elif t.startswith('(via'):
        m = re.search(r'\(at ([-\d.]+) ([-\d.]+)\).*\(net (\d+)\)', t)
        vias[k] = (float(m[1]), float(m[2]), int(m[3]))
    elif t.startswith('(gr_text'):
        m = re.search(r'\(gr_text "([^"]*)" \(at ([-\d.]+) ([-\d.]+)', t)
        if m and '"F.Cu"' in t:
            texts.append((k, m[1], float(m[2]), float(m[3])))
assert fpblock is not None

netcode = {board.GetNetInfo().GetNetItem(n).GetNetname(): n for n in [board.GetNetInfo().GetNetItem(i).GetNetCode() for i in range(board.GetNetCount())]}
prune_codes = {netcode[n] for n in part_nets if n}
pad_shapes = [(p.GetNetCode(), p) for _, p, _ in pads]
EPS = 0.02


def on_pad(x, y, layer, net):
    v = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    for code, p in pad_shapes:
        if code == net and p.IsOnLayer(board.GetLayerID(layer)) and p.HitTest(v):
            return True
    return False


def point_seg_dist(px, py, x1, y1, x2, y2):
    dx, dy = x2 - x1, y2 - y1
    L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / L))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


removed_s, removed_v = set(), set()
tpos = [(mm(p.GetPosition().x), mm(p.GetPosition().y), p) for _, p, _ in target_pads]
loose = []          # points that lost their copper: the removed pads, then the ends of removed tracks/vias


def is_loose(x, y):
    v = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    return any(p.HitTest(v) for _, _, p in tpos) or any(math.hypot(x - a, y - b) < EPS for a, b in loose)


while True:
    changed = False
    for k, (x1, y1, x2, y2, w, L, n) in segs.items():
        if k in removed_s or n not in prune_codes:
            continue
        for (x, y) in ((x1, y1), (x2, y2)):
            if not is_loose(x, y):
                continue
            touch = on_pad(x, y, L, n)
            if not touch:
                for j, (a1, b1, a2, b2, w2, L2, n2) in segs.items():
                    if j == k or j in removed_s or L2 != L or n2 != n: continue
                    if point_seg_dist(x, y, a1, b1, a2, b2) < EPS: touch = True; break
            if not touch:
                for j, (vx, vy, vn) in vias.items():
                    if j not in removed_v and vn == n and math.hypot(vx - x, vy - y) < EPS: touch = True; break
            if not touch:
                removed_s.add(k); loose.extend([(x1, y1), (x2, y2)]); changed = True; break
    for j, (vx, vy, vn) in vias.items():
        if j in removed_v or vn not in prune_codes or not any(math.hypot(vx - a, vy - b) < EPS for a, b in loose): continue
        lay = {segs[k][5] for k in segs if k not in removed_s and segs[k][6] == vn and
               (math.hypot(segs[k][0] - vx, segs[k][1] - vy) < EPS or math.hypot(segs[k][2] - vx, segs[k][3] - vy) < EPS)}
        if 'B.Cu' not in lay:                  # its jumper wire is gone: the via has no job left
            removed_v.add(j); loose.append((vx, vy)); changed = True
    if not changed:
        break

# copper pin marks next to the removed part
tp = [(mm(p.GetPosition().x), mm(p.GetPosition().y)) for _, p, _ in target_pads]
drop_t = {k for (k, s, x, y) in texts if len(s) <= 3 and min(math.hypot(x - a, y - b) for a, b in tp) < 4.0}

drop = {fpblock} | removed_s | removed_v | drop_t
print('removed: footprint', REF, '| segments', len(removed_s), '| vias', len(removed_v), '| copper marks',
      [texts[[t[0] for t in texts].index(k)][1] for k in drop_t])
out, last = [], 0
for k, sp in enumerate(B):
    if k in drop:
        a = src.rfind('\n', 0, sp[0]); out.append(src[last:a]); last = sp[1]
out.append(src[last:])
open(f, 'w').write(''.join(out))

b2 = pcbnew.LoadBoard(f)
zs = pcbnew.ZONES()
for i in range(b2.GetAreaCount()):
    zs.append(b2.GetArea(i))
b2.BuildConnectivity(); pcbnew.ZONE_FILLER(b2).Fill(zs)
pcbnew.SaveBoard(f, b2)
print('zones refilled')
