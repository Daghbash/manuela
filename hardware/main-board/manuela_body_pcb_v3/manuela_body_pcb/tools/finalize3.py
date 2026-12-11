"""Finish main board v3: pad joints + copper labels (finish.py), move to Mariam's KiCad 9 coordinates,
refill GND, DRC summary and a pad-by-pad net check against the schematic.
python3 finalize3.py routed.kicad_pcb outdir"""
import sys, os, re, shutil, subprocess, collections, pcbnew
import body3_design as D
src, outdir = sys.argv[1], sys.argv[2]
os.makedirs(outdir, exist_ok=True)
pcb = os.path.join(outdir, 'manuela_body.kicad_pcb')
shutil.copy(src, pcb)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'b14.kicad_pro'), os.path.join(outdir, 'manuela_body.kicad_pro'))
subprocess.run(['python3', os.path.join(D.K, 'route', 'finish.py'), pcb], check=True)

b = pcbnew.LoadBoard(pcb)
v = pcbnew.VECTOR2I(pcbnew.FromMM(D.DX - 100.0), pcbnew.FromMM(D.DY - 100.0))
for fp in b.GetFootprints():
    fp.Move(v)
for t in b.GetTracks():
    t.Move(v)
for d in b.GetDrawings():
    d.Move(v)
for i in range(b.GetAreaCount()):
    b.GetArea(i).Move(v)
for txt, x, y, size in (('MANUELA v3', 73.0, 64.2, 2.0), ('FAB LAB ARMENIA', 73.5, 67.6, 1.5)):   # copper name, empty corner
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(pcbnew.F_Cu)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size))); t.SetTextThickness(pcbnew.FromMM(0.5))
    t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x + D.DX), pcbnew.FromMM(y + D.DY))); b.Add(t)
zones = pcbnew.ZONES()
for i in range(b.GetAreaCount()):
    z = b.GetArea(i)
    if not z.GetIsRuleArea():
        z.SetMinThickness(pcbnew.FromMM(float(os.environ.get('ZMIN', '0.6'))))
    zones.append(z)
b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(zones); b.BuildConnectivity()
pcbnew.SaveBoard(pcb, b)

# ---- checks
b = pcbnew.LoadBoard(pcb); b.BuildConnectivity()
bad = []
npads = 0
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r.startswith('H'):
        continue
    for p in fp.Pads():
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            continue
        npads += 1
        want = D.NETS.get(r, {}).get(p.GetNumber())
        got = p.GetNetname().lstrip('/')
        if (want or '') != got and not (want is None and got.startswith('unconnected')):
            bad.append((r, p.GetNumber(), want, got))
print('parts', len([f for f in b.GetFootprints() if not f.GetReference().startswith('H')]), 'pads', npads, 'pad/net errors', bad)
pcbnew.WriteDRCReport(b, '/tmp/final_drc.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True)
txt = open('/tmp/final_drc.rpt').read()
print('DRC', dict(collections.Counter(re.findall(r'^\[(\w+)\]', txt, re.M))))
print('unconnected', b.GetConnectivity().GetUnconnectedCount(True))
bb = b.GetBoardEdgesBoundingBox()
print('outline bbox', round(pcbnew.ToMM(bb.GetX()), 2), round(pcbnew.ToMM(bb.GetY()), 2), round(pcbnew.ToMM(bb.GetRight()), 2), round(pcbnew.ToMM(bb.GetBottom()), 2))
print('jumpers', sum(1 for t in b.GetTracks() if t.GetLayer() == pcbnew.B_Cu and t.GetClass() == 'PCB_TRACK'))
