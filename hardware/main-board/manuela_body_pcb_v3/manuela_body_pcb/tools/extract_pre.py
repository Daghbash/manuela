"""Turn every track / wire jumper of a routed board into a PREROUTE json (so only missing links get routed).
python3 extract_pre.py routed.kicad_pcb out.json"""
import sys, json, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
mm = lambda v: round(pcbnew.ToMM(v) - 100.0, 4)
out = {}
for t in b.GetTracks():
    net = t.GetNetname()
    if not net:
        continue
    d = out.setdefault(net, {"wlines": [], "jumps": []})
    if t.GetClass() == 'PCB_VIA':
        continue
    a, e = [mm(t.GetStart().x), mm(t.GetStart().y)], [mm(t.GetEnd().x), mm(t.GetEnd().y)]
    if t.GetLayer() == pcbnew.B_Cu:
        d["jumps"].append(a + e)
    elif a != e:
        d["wlines"].append([round(pcbnew.ToMM(t.GetWidth()), 3), [a, e]])
json.dump(out, open(sys.argv[2], 'w'))
print({n: (len(v["wlines"]), len(v["jumps"])) for n, v in out.items() if v["jumps"]})
