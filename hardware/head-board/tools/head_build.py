"""Build the head PCB from head_design.py (single-sided FR1, same rules as the main board).
OUT=path.kicad_pcb python3 head_build.py"""
import json, os, copy, pcbnew
import head_design as D

OX, OY = 100.0, 100.0
FPLIB = '/usr/share/kicad/footprints/'
W, H = D.BOARD_W, D.BOARD_H
syms = json.load(open('manuela_head_symbols.json')) if os.path.exists('manuela_head_symbols.json') else {}
board = pcbnew.BOARD()
nets = {}


def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
    return nets[name]


def mm(v):
    return pcbnew.FromMM(v)


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


for ref, (lib, sym, value, fpname, pins) in D.PARTS.items():
    flib, name = fpname.split(':')
    fp = pcbnew.FootprintLoad(('' if flib == 'PCM_fab' else FPLIB) + flib + '.pretty', name)
    fp.SetFPID(pcbnew.LIB_ID(flib, name))
    fp.SetReference(ref); fp.SetValue(value)
    fp.Value().SetLayer(pcbnew.F_Fab)
    if ref in syms:
        fp.SetPath(pcbnew.KIID_PATH('/' + syms[ref]['uuid']))
        fp.SetProperty('Sheetfile', 'manuela_head.kicad_sch')
    x, y, r = D.P[ref]
    board.Add(fp); fp.SetPosition(V(x, y)); fp.SetOrientationDegrees(r)
    for pad in fp.Pads():
        if pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetSize(pcbnew.VECTOR2I(mm(2.1), mm(2.1)))
            pad.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_CIRCLE)
            pad.SetDrillSize(pcbnew.VECTOR2I(mm(0.95), mm(0.95)))
        n = pins.get(pad.GetNumber())
        if n:
            pad.SetNet(net(n if n.startswith(('+', 'GND')) else '/' + n))

for i, (x, y) in enumerate(D.HOLES):
    fp = pcbnew.FootprintLoad(FPLIB + 'MountingHole.pretty', 'MountingHole_3.2mm_M3')
    fp.SetFPID(pcbnew.LIB_ID('MountingHole', 'MountingHole_3.2mm_M3'))
    fp.SetReference(f'H{i+1}'); fp.SetValue('M3')
    fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    board.Add(fp); fp.SetPosition(V(x, y))

R = 2.0
for a, b in [((R, 0), (W - R, 0)), ((W, R), (W, H - R)), ((W - R, H), (R, H)), ((0, H - R), (0, R))]:
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*b))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
for cx, cy, sx, sy in [(R, R, 0, R), (W - R, R, W - R, 0), (W - R, H - R, W, H - R), (R, H - R, R, H)]:
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(cx, cy)); s.SetStart(V(sx, sy))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)

# camera window: a rectangular cut-out between the XIAO sockets (v1 only)
wx0, wy0, wx1, wy1 = D.WINDOW or (0, 0, 0, 0)
rr = 0.5
for a, b_ in [] if not D.WINDOW else [((wx0 + rr, wy0), (wx1 - rr, wy0)), ((wx1, wy0 + rr), (wx1, wy1 - rr)), ((wx1 - rr, wy1), (wx0 + rr, wy1)), ((wx0, wy1 - rr), (wx0, wy0 + rr))]:
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(*a)); s.SetEnd(V(*b_))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
for cx, cy, sx, sy in [] if not D.WINDOW else [(wx0 + rr, wy0 + rr, wx0, wy0 + rr), (wx1 - rr, wy0 + rr, wx1 - rr, wy0), (wx1 - rr, wy1 - rr, wx1, wy1 - rr), (wx0 + rr, wy1 - rr, wx0 + rr, wy1)]:
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(cx, cy)); s.SetStart(V(sx, sy))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)

# copper labels (re-placed next to their pin by the router): pin 1 marks + title
for txt, x, y, size in D.LABELS if hasattr(D, 'LABELS') else []:
    t = pcbnew.PCB_TEXT(board); t.SetText(txt); t.SetPosition(V(x, y)); t.SetLayer(pcbnew.F_Cu)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(0.5 if len(txt) <= 8 else 0.3))
    board.Add(t)

if hasattr(D, 'TITLE'):
    tt = pcbnew.PCB_TEXT(board); tt.SetText(D.TITLE[0]); tt.SetPosition(V(D.TITLE[1], D.TITLE[2])); tt.SetLayer(pcbnew.F_SilkS)
    tt.SetTextSize(pcbnew.VECTOR2I(mm(1.2), mm(1.2))); tt.SetTextThickness(mm(0.2)); board.Add(tt)
board.SetCopperLayerCount(2)
OUT = os.environ.get('OUT', 'manuela_head.kicad_pcb')
pcbnew.SaveBoard(OUT, board)
PRO = OUT.replace('.kicad_pcb', '.kicad_pro')
d = json.load(open(PRO))
dsj = d['board']['design_settings']
dsj['rules'].update({'min_clearance': 0.4, 'min_track_width': 0.5, 'min_connection': 0.5,
                     'min_hole_clearance': 0.25, 'min_copper_edge_clearance': 0.5,
                     'min_through_hole_diameter': 0.95, 'min_via_diameter': 2.1, 'min_via_annular_width': 0.5})
dsj['defaults']['pads'] = {'drill': 0.95, 'height': 2.1, 'width': 2.1}
dsj['track_widths'] = [0.0, 0.5, 0.8, 1.0]
dsj['via_dimensions'] = [{'diameter': 0.0, 'drill': 0.0}, {'diameter': 2.1, 'drill': 0.95}]
ns = d['net_settings']
ns['classes'][0].update({'clearance': 0.4, 'track_width': 0.5, 'via_diameter': 2.1, 'via_drill': 0.95})
ns['classes'] = ns['classes'][:1]
json.dump(d, open(PRO, 'w'), indent=2)

items = [(fp.GetReference(), fp.GetBoundingBox(False, False)) for fp in board.GetFootprints()]
bad = [(a, b) for i, (a, ba) in enumerate(items) for (b, bb) in items[i + 1:] if ba.Intersects(bb)]
print('footprints', len(items), 'nets', board.GetNetCount(), 'overlaps', bad)
