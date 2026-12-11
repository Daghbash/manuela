"""Place copper pin-1 marks ("1") next to pin 1 of the chosen connectors, after routing.
python3 marks.py board.kicad_pcb J1 J4 J6 ...
A spot is accepted only if:
  - the text keeps >= 0.45 mm from every track, pad and via (zone fill is refilled after),
  - it stays 0.8 mm inside the board edge and 0.8 mm from the mounting holes,
  - it is clearly nearer to pin 1 than to any other connector pin (ratio <= 0.6), so it cannot be read as the mark of a neighbour.
The closest accepted spot wins. Prints where each mark went."""
import sys, math, pcbnew
import line_design as D

f, refs = sys.argv[1], sys.argv[2:]
b = pcbnew.LoadBoard(f)
OX, OY = 100.0, 100.0
mm, MM = pcbnew.FromMM, pcbnew.ToMM
SIZE, TH, CLR = 1.8, 0.5, 0.45

# remove old pin-1 marks on copper
for d in list(b.GetDrawings()):
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetText() == '1':
        b.Remove(d)

copper = []
gnd_tracks = []          # GND tracks lie under the GND fill: a mark may replace one if the fill still joins everything (checked by DRC after)
for t in b.GetTracks():
    if t.IsOnLayer(pcbnew.F_Cu):
        if t.GetNetname() == 'GND' and t.GetClass() == 'PCB_TRACK':
            gnd_tracks.append(t)
        else:
            copper.append(t.GetEffectiveShape(pcbnew.F_Cu))
conn_pads = []          # (ref, number, x, y) of every connector pad
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.IsOnLayer(pcbnew.F_Cu):
            copper.append(p.GetEffectiveShape(pcbnew.F_Cu))
        if fp.GetReference().startswith('J'):
            c = p.GetPosition()
            conn_pads.append((fp.GetReference(), p.GetNumber(), MM(c.x) - OX, MM(c.y) - OY))

placed_shapes = []
result = {}


def refill():
    zs = pcbnew.ZONES()
    for k in range(b.GetAreaCount()):
        zs.append(b.GetArea(k))
    b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(zs); b.BuildConnectivity()
    return b.GetConnectivity().GetUnconnectedCount(False)


base_unconnected = refill()
for ref in refs:
    p1 = [(x, y) for r, n, x, y in conn_pads if r == ref and n == '1'][0]
    others = [(x, y) for r, n, x, y in conn_pads if not (r == ref and n == '1')]
    cands = []
    for i in range(-20, 21):
        for j in range(-20, 21):
            x, y = p1[0] + i * 0.25, p1[1] + j * 0.25
            d1 = math.hypot(x - p1[0], y - p1[1])
            if d1 < 1.9 or d1 > 5.0:
                continue
            if not (0.8 + SIZE / 2 <= x <= D.BOARD_W - 0.8 - SIZE / 2 and 0.8 + SIZE / 2 <= y <= D.BOARD_H - 0.8 - SIZE / 2):
                continue
            if any(math.hypot(x - hx, y - hy) < 1.6 + 0.6 + SIZE / 2 for hx, hy in D.HOLES):
                continue
            dmin = min(math.hypot(x - ox, y - oy) for ox, oy in others)
            if d1 > 0.6 * dmin:
                continue
            cands.append((d1, x, y))
    cands.sort()
    done = None
    tried = 0
    for d1, x, y in cands:
        t = pcbnew.PCB_TEXT(b); t.SetText('1'); t.SetLayer(pcbnew.F_Cu)
        t.SetTextSize(pcbnew.VECTOR2I(mm(SIZE), mm(SIZE))); t.SetTextThickness(mm(TH))
        t.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y)))
        sh = t.GetEffectiveShape(pcbnew.F_Cu)
        if any(sh.Collide(c, mm(CLR)) for c in copper + placed_shapes):
            continue
        hit = [g for g in gnd_tracks if sh.Collide(g.GetEffectiveShape(pcbnew.F_Cu), mm(CLR))]
        b.Add(t)
        if hit:
            if tried >= 12:
                b.Remove(t); continue
            tried += 1
            saved = [(g.GetStart(), g.GetEnd(), g.GetWidth()) for g in hit]
            for g in hit:
                b.Remove(g)
            if refill() > base_unconnected:       # the fill does not replace that GND track: put it back, try the next spot
                b.Remove(t)
                for (s0, e0, w0) in saved:
                    g = pcbnew.PCB_TRACK(b); g.SetStart(s0); g.SetEnd(e0); g.SetWidth(w0); g.SetLayer(pcbnew.F_Cu)
                    g.SetNet(b.FindNet('GND')); b.Add(g); gnd_tracks.append(g)
                for g in hit:
                    gnd_tracks.remove(g)
                refill()
                continue
            for g in hit:
                gnd_tracks.remove(g)
        placed_shapes.append(sh)
        done = (round(x, 2), round(y, 2), round(d1, 2), len(hit))
        break
    result[ref] = done

zones = pcbnew.ZONES()
for i in range(b.GetAreaCount()):
    zones.append(b.GetArea(i))
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(zones)
pcbnew.SaveBoard(f, b)
for k, v in result.items():
    print(k, 'pin-1 mark at (x, y, distance mm):' if v else 'NO SPOT FOUND', v or '')
