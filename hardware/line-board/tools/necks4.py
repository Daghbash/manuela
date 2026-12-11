import sys, numpy as np, pcbnew
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from scipy.spatial import cKDTree
b=pcbnew.LoadBoard(sys.argv[1]); MINW=0.5
T=lambda v: pcbnew.ToMM(v)-100
polys=[]
def add(ps):
    for i in range(ps.OutlineCount()):
        o=ps.Outline(i); ext=[(T(o.CPoint(k).x),T(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes=[[(T(ps.Hole(i,h).CPoint(k).x),T(ps.Hole(i,h).CPoint(k).y)) for k in range(ps.Hole(i,h).PointCount())] for h in range(ps.HoleCount(i))]
        polys.append(Polygon(ext,holes))
add(b.GetArea(0).GetFilledPolysList(pcbnew.F_Cu))
for fp in b.GetFootprints():
    for p in fp.Pads():
        if p.GetNetname()=='GND':
            ps=pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, pcbnew.F_Cu, 0, pcbnew.FromMM(0.005)); add(ps)
for t in b.GetTracks():
    if t.GetNetname()=='GND' and t.GetLayer()==pcbnew.F_Cu and t.GetClass()=='PCB_TRACK':
        polys.append(LineString([(T(t.GetStart().x),T(t.GetStart().y)),(T(t.GetEnd().x),T(t.GetEnd().y))]).buffer(pcbnew.ToMM(t.GetWidth())/2, 16))
U=unary_union(polys)
U=U if U.geom_type=='Polygon' else max(U.geoms, key=lambda g:g.area)
pts=[]; arc=[]; ringid=[]
for ri,ring in enumerate([U.exterior]+list(U.interiors)):
    L=ring.length; n=int(L/0.02)
    for k in range(n):
        p=ring.interpolate(k*0.02); pts.append((p.x,p.y)); arc.append(k*0.02); ringid.append((ri,L))
pts=np.array(pts); tree=cKDTree(pts)
hits=[]
for i,j in tree.query_pairs(MINW-0.01):
    ri,L=ringid[i]; rj,_=ringid[j]
    if ri==rj:
        d=abs(arc[i]-arc[j]); d=min(d,L-d)
        if d<1.2: continue
    mid=Point((pts[i]+pts[j])/2)
    if not U.buffer(0.001).contains(mid): continue
    hits.append((np.linalg.norm(pts[i]-pts[j]), tuple(np.round((pts[i]+pts[j])/2,2))))
hits.sort()
seen=[]
for w,c in hits:
    if all(np.hypot(c[0]-s[0],c[1]-s[1])>1.0 for s in seen):
        seen.append(c); print(f'narrow {w:.3f} mm at x={c[0]} y={c[1]}')
