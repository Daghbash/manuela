"""Final clean-up of a routed board: join track ends to pad centres, 0.5 mm copper labels, refill GND."""
import sys, pcbnew
f = sys.argv[1]
b = pcbnew.LoadBoard(f)
pads = [p for fp in b.GetFootprints() for p in fp.Pads() if p.GetNetname() and p.IsOnLayer(pcbnew.F_Cu)]
added = set(); n = 0
for t in [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.F_Cu]:
    for pt in (t.GetStart(), t.GetEnd()):
        for p in pads:
            if p.GetNetCode() == t.GetNetCode() and p.GetBoundingBox().Contains(pt):
                c = p.GetPosition()
                key = (pt.x, pt.y, c.x, c.y)
                if (c.x - pt.x) ** 2 + (c.y - pt.y) ** 2 > pcbnew.FromMM(0.05) ** 2 and key not in added:
                    s = pcbnew.PCB_TRACK(b); s.SetStart(pt); s.SetEnd(c); s.SetWidth(t.GetWidth())
                    s.SetLayer(pcbnew.F_Cu); s.SetNet(t.GetNet()); b.Add(s); added.add(key); n += 1
                break
for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.F_Cu and len(d.GetText()) <= 8:
        d.SetTextThickness(pcbnew.FromMM(0.5)); d.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.8), pcbnew.FromMM(1.8)))
zones = pcbnew.ZONES()
for i in range(b.GetAreaCount()):
    zones.append(b.GetArea(i))
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(zones)
pcbnew.SaveBoard(f, b)
print('pad joints added', n)
