"""Remove GND jumpers that the GND fill makes unnecessary (text-level edits; checked by refilling)."""
import sys, re, pcbnew
f = sys.argv[1]


def unconnected(text):
    open('/tmp/prune.kicad_pcb', 'w').write(text)
    b = pcbnew.LoadBoard('/tmp/prune.kicad_pcb')
    zones = pcbnew.ZONES()
    for i in range(b.GetAreaCount()):
        zones.append(b.GetArea(i))
    b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(zones); b.BuildConnectivity()
    return b.GetConnectivity().GetUnconnectedCount(True)


txt = open(f).read()
gnd = re.search(r'\(net (\d+) "GND"\)', txt).group(1)
base = unconnected(txt)
lines = txt.split('\n')
seg_re = re.compile(r'\s*\(segment \(start ([\d.\-]+) ([\d.\-]+)\) \(end ([\d.\-]+) ([\d.\-]+)\) .*\(layer "B\.Cu"\) \(net %s\)' % gnd)
via_re = re.compile(r'\s*\(via \(at ([\d.\-]+) ([\d.\-]+)\) .*\(net %s\)' % gnd)
removed = 0
for i in range(len(lines)):
    m = seg_re.match(lines[i])
    if not m:
        continue
    a, b_ = (m.group(1), m.group(2)), (m.group(3), m.group(4))
    drop = {i}
    for j, l in enumerate(lines):
        v = via_re.match(l)
        if v and (v.group(1), v.group(2)) in (a, b_):
            others = [k for k, l2 in enumerate(lines) if k != i and seg_re.match(l2) and
                      ((seg_re.match(l2).group(1), seg_re.match(l2).group(2)) == (v.group(1), v.group(2)) or
                       (seg_re.match(l2).group(3), seg_re.match(l2).group(4)) == (v.group(1), v.group(2)))]
            if not others:
                drop.add(j)
    trial = [l for k, l in enumerate(lines) if k not in drop and l != '__DROP__']
    if unconnected('\n'.join(trial)) <= base:
        for k in drop:
            lines[k] = '__DROP__'
        removed += 1
lines = [l for l in lines if l != '__DROP__']
open(f, 'w').write('\n'.join(lines))
print('GND jumpers removed:', removed, 'unconnected', base)
