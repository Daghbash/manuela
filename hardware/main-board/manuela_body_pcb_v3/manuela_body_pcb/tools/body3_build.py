"""Build the main board v3 from body3_design.py (single-sided FR1, Mariam's rules).
OUT=path.kicad_pcb python3 body3_build.py      (only parts with a position in D.P are placed)"""
import json, os, pcbnew
import body3_design as D

OX, OY = 100.0, 100.0
FPLIB = '/usr/share/kicad/footprints/'
board = pcbnew.BOARD()
nets = {}
mm = pcbnew.FromMM


def net(name):
    name = name if name.startswith(('+', 'GND')) else '/' + name
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def seg(layer, a, b, w):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(a); s.SetEnd(b)
    s.SetLayer(layer); s.SetWidth(mm(w)); return s


def make_j4():
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID('Mariam_RFID_RC522', 'MODULE_CEG006900'))
    for num, shape, x, y, w, h in D.J4_PADS:
        p = pcbnew.PAD(fp); p.SetNumber(num); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_RECT if shape == 'rect' else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(mm(w), mm(h))); p.SetDrillSize(pcbnew.VECTOR2I(mm(0.95), mm(0.95)))
        p.SetLayerSet(pcbnew.PAD.PTHMask()); p.SetPos0(pcbnew.VECTOR2I(mm(x), mm(y))); p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); fp.Add(p)
    for x, y in D.J4_NPTH:
        p = pcbnew.PAD(fp); p.SetNumber(''); p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(mm(3), mm(3))); p.SetDrillSize(pcbnew.VECTOR2I(mm(3), mm(3)))
        p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask()); p.SetPos0(pcbnew.VECTOR2I(mm(x), mm(y))); p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); fp.Add(p)
    x0, y0, x1, y1 = D.J4_BOX
    for layer, g, w in ((pcbnew.F_SilkS, 0, 0.12), (pcbnew.F_Fab, 0, 0.1), (pcbnew.F_CrtYd, 0.25, 0.05)):
        c = [(x0 - g, y0 - g), (x1 + g, y0 - g), (x1 + g, y1 + g), (x0 - g, y1 + g)]
        for i in range(4):
            s = pcbnew.FP_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer); s.SetWidth(mm(w))
            s.SetStart0(pcbnew.VECTOR2I(mm(c[i][0]), mm(c[i][1]))); s.SetEnd0(pcbnew.VECTOR2I(mm(c[(i + 1) % 4][0]), mm(c[(i + 1) % 4][1])))
            fp.Add(s)
    return fp


for ref in sorted(D.P):
    if ref == 'J4':
        fp = make_j4()
    else:
        flib, name = D.FP[ref].split(':')
        fp = pcbnew.FootprintLoad(FPLIB + flib + '.pretty', name)
        fp.SetFPID(pcbnew.LIB_ID(flib, name))
    fp.SetReference(ref); fp.SetValue(D.VAL[ref]); fp.Value().SetLayer(pcbnew.F_Fab)
    fp.SetPath(pcbnew.KIID_PATH('/' + D.UUID[ref])); fp.SetProperty('Sheetfile', 'manuela_body.kicad_sch')
    x, y, r = D.P[ref]
    board.Add(fp); fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(r)
    for pad in fp.Pads():
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and ref != 'J4':
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE); pad.SetSize(pcbnew.VECTOR2I(mm(2.1), mm(2.1)))
            pad.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_CIRCLE); pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.95), mm(0.95)))
        n = D.NETS[ref].get(pad.GetNumber())
        if n:
            pad.SetNet(net(n))

for i, (x, y) in enumerate(D.HOLES):
    fp = pcbnew.FootprintLoad(FPLIB + 'MountingHole.pretty', 'MountingHole_3mm')
    fp.SetFPID(pcbnew.LIB_ID('MountingHole', 'MountingHole_3mm'))
    fp.SetReference(f'H{i+1}'); fp.SetValue('3 mm')
    fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    board.Add(fp); fp.SetPosition(V(x, y))

for kind, a, b, *c in D.OUTLINE:
    if kind == 'line':
        board.Add(seg(pcbnew.Edge_Cuts, V(*a), V(*b), 0.1))
    else:
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(V(*a), V(*b), V(*c[0]))
        s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)

# no GND fill under the RC522 antenna (tracks may cross it)
z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetLayer(pcbnew.F_Cu)
z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False)
z.SetDoNotAllowFootprints(False); z.SetZoneName('RC522 antenna: no copper fill')
x0, y0, x1, y1 = D.ANTENNA
ol = z.Outline(); ol.NewOutline()
for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
    ol.Append(V(x, y))
board.Add(z)

for txt, x, y, size in getattr(D, 'LABELS', []):
    t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetPosition(V(x, y)); t.SetLayer(pcbnew.F_Cu)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(0.5)); board.Add(t)
if hasattr(D, 'TITLE'):
    tt = pcbnew.PCB_TEXT(board); tt.SetText(D.TITLE[0]); tt.SetPosition(V(D.TITLE[1], D.TITLE[2])); tt.SetLayer(pcbnew.F_SilkS)
    tt.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2))); tt.SetTextThickness(mm(0.2)); board.Add(tt)

board.SetCopperLayerCount(2)
OUT = os.environ.get('OUT', 'manuela_body.kicad_pcb')
pcbnew.SaveBoard(OUT, board)
PRO = OUT.replace('.kicad_pcb', '.kicad_pro')
d = json.load(open(PRO))
dsj = d['board']['design_settings']
dsj['rules'].update({'min_clearance': 0.4, 'min_track_width': 0.5, 'min_connection': 0.5,
                     'min_hole_clearance': 0.25, 'min_copper_edge_clearance': 0.5,
                     'min_through_hole_diameter': 0.95, 'min_via_diameter': 2.1, 'min_via_annular_width': 0.5})
dsj['defaults']['pads'] = {'drill': 0.95, 'height': 2.1, 'width': 2.1}
dsj['track_widths'] = [0.0, 0.5, 1.0]
dsj['via_dimensions'] = [{'diameter': 0.0, 'drill': 0.0}, {'diameter': 2.1, 'drill': 0.95}]
ns = d['net_settings']
ns['classes'][0].update({'clearance': 0.4, 'track_width': 0.5, 'via_diameter': 2.1, 'via_drill': 0.95})
ns['classes'] = ns['classes'][:1]
json.dump(d, open(PRO, 'w'), indent=2)
print('footprints', len(board.GetFootprints()), 'nets', board.GetNetCount())
