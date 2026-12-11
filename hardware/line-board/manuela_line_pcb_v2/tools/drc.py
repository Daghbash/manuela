import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.WriteDRCReport(b, '/tmp/drc.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True)
import re, collections
t = open('/tmp/drc.rpt').read()
c = collections.Counter(re.findall(r'^\[([a-z_]+)\]', t, re.M))
print(dict(c), re.search(r'Found (\d+) unconnected', t).group(0))
