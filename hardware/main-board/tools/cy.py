import sys, re, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.WriteDRCReport(b, '/tmp/cy.rpt', pcbnew.EDA_UNITS_MILLIMETRES, False)
t = open('/tmp/cy.rpt').read()
out = []
for bl in t.split('\n['):
    if bl.startswith('courtyards_overlap'):
        r = re.findall(r'Footprint (\w+)', bl)
        if 'J4' not in r: out.append(tuple(r))
    if bl.startswith(('hole_clearance', 'clearance', 'copper_edge', 'annular')):
        out.append(bl[:160].replace('\n', ' | '))
print(out)
