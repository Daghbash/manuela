"""Render a routed board: pads, F.Cu tracks, jumper holes and wires."""
import sys, json, pcbnew
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
from matplotlib.collections import LineCollection

f, out = sys.argv[1], sys.argv[2]
title = sys.argv[3] if len(sys.argv) > 3 else f
b = pcbnew.LoadBoard(f)
OX = OY = 100.0
mm = pcbnew.ToMM
fig, ax = plt.subplots(figsize=(14, 13.2), dpi=110)
ax.set_aspect('equal'); ax.set_facecolor('#1d1d1d')
for fp in b.GetFootprints():
    for p in fp.Pads():
        x, y = mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
            ax.add_patch(Circle((x, y), mm(p.GetDrillSize().x) / 2, fc='#444', ec='w', lw=0.5)); continue
        if p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE:
            ax.add_patch(Circle((x, y), mm(p.GetSize().x) / 2, fc='#d4a017', ec='none'))
        else:
            bb = p.GetBoundingBox()
            ax.add_patch(Rectangle((mm(bb.GetX()) - OX, mm(bb.GetY()) - OY), mm(bb.GetWidth()), mm(bb.GetHeight()), fc='#d4a017', ec='none'))
        if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            ax.add_patch(Circle((x, y), mm(p.GetDrillSize().x) / 2, fc='#1d1d1d', ec='none'))
    c = fp.GetPosition()
    if not fp.GetReference().startswith('H'):
        ax.text(mm(c.x) - OX, mm(c.y) - OY, fp.GetReference(), fontsize=6.5, ha='center', va='center', color='#7fd3ff', zorder=10, clip_on=True)
from matplotlib.patches import Polygon as _Poly
if __import__('os').environ.get('FILL'):
    _zs = pcbnew.ZONES()
    for _i in range(b.GetAreaCount()):
        _zs.append(b.GetArea(_i))
    b.BuildConnectivity(); pcbnew.ZONE_FILLER(b).Fill(_zs)
    for _i in range(b.GetAreaCount()):
        _z = b.GetArea(_i)
        if _z.GetIsRuleArea():
            continue
        _ps = _z.GetFilledPolysList(pcbnew.F_Cu)
        for _k in range(_ps.OutlineCount()):
            _ch = _ps.Outline(_k)
            ax.add_patch(_Poly([(mm(_ch.CPoint(j).x) - OX, mm(_ch.CPoint(j).y) - OY) for j in range(_ch.PointCount())], fc='#2f5d3a', ec='#4f8d5a', lw=0.3, zorder=0.5))
segs, ws, jseg = [], [], []
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA':
        x, y = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
        ax.add_patch(Circle((x, y), mm(t.GetWidth()) / 2, fc='#d4a017', ec='none', zorder=5))
        ax.add_patch(Circle((x, y), mm(t.GetDrillValue()) / 2, fc='#1d1d1d', ec='none', zorder=6))
        continue
    a = (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY); e = (mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY)
    if t.GetLayer() == pcbnew.F_Cu:
        segs.append([a, e]); ws.append(mm(t.GetWidth()))
    else:
        jseg.append([a, e])
# track widths in points: 1 mm = fig scale
ppmm = 16 * 72 / 102.0
ax.add_collection(LineCollection(segs, linewidths=[w * ppmm for w in ws], colors='#d4a017', capstyle='round', joinstyle='round'))
ax.add_collection(LineCollection(jseg, linewidths=1.4, colors='#ff4d6d', linestyles='--', zorder=7))
import math as _m
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        if d.GetShape() == pcbnew.SHAPE_T_ARC:
            c = d.GetCenter(); r = mm(d.GetRadius()); cx, cy = mm(c.x) - OX, mm(c.y) - OY
            a0 = _m.atan2(mm(d.GetStart().y) - OY - cy, mm(d.GetStart().x) - OX - cx)
            a1 = _m.atan2(mm(d.GetEnd().y) - OY - cy, mm(d.GetEnd().x) - OX - cx)
            da = (a1 - a0) % (2 * _m.pi)
            if da > _m.pi: da -= 2 * _m.pi
            pts = [(cx + r * _m.cos(a0 + da * i / 20), cy + r * _m.sin(a0 + da * i / 20)) for i in range(21)]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color='#9be7a0', lw=1)
        else:
            ax.plot([mm(d.GetStart().x) - OX, mm(d.GetEnd().x) - OX], [mm(d.GetStart().y) - OY, mm(d.GetEnd().y) - OY], color='#9be7a0', lw=1)
import os as _os
if _os.environ.get('WIN'):
    x0, x1, y0, y1 = map(float, _os.environ['WIN'].split(','))
    ax.set_xlim(x0, x1); ax.set_ylim(y1, y0)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname():
                x, y = mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY
                if x0 < x < x1 and y0 < y < y1:
                    ax.text(x, y + 0.5, p.GetNetname().split('/')[-1], fontsize=6, ha='center', color='#ff9', zorder=11, clip_on=True)
else:
    ax.set_xlim(-2, 88.4); ax.set_ylim(83.6, -2)
ax.set_title(title, fontsize=11)
plt.savefig(out, bbox_inches='tight', facecolor='white')
