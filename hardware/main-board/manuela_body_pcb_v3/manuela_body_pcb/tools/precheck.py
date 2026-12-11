"""Put the hand-planned preroutes on a copy of the placed board and DRC them (clearance / shorts only)."""
import sys, json, re, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); spec = json.load(open(sys.argv[2]))
V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + 100), pcbnew.FromMM(y + 100))
for net, sp in spec.items():
    ni = b.FindNet(net)
    for w, pts in [(sp.get('w', 0.5), p) for p in sp.get('lines', [])] + [tuple(x) for x in sp.get('wlines', [])]:
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(ni); b.Add(t)
    for x0, y0, x1, y1 in sp.get('jumps', []):
        for p in ((x0, y0), (x1, y1)):
            v = pcbnew.PCB_VIA(b); v.SetPosition(V(*p)); v.SetWidth(pcbnew.FromMM(2.1)); v.SetDrill(pcbnew.FromMM(0.95)); v.SetNet(ni); b.Add(v)
pcbnew.SaveBoard('/tmp/pre.kicad_pcb', b)
pcbnew.WriteDRCReport(b, '/tmp/pre.rpt', pcbnew.EDA_UNITS_MILLIMETRES, False)
t = open('/tmp/pre.rpt').read()
for bl in t.split('\n['):
    if bl.startswith(('clearance', 'shorting', 'tracks_crossing', 'hole_clearance', 'copper_edge', 'hole_near_hole')):
        print('[' + ' | '.join(l.strip() for l in bl.split('\n')[:4]))
