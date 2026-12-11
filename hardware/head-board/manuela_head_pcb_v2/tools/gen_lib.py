import uuid, math, copy
from kiutils.symbol import SymbolLib
BASE='/usr/share/kicad/symbols/'
_cache={}
def libsym(lib, name):
    if lib=='manuela' and name=='+VBAT':
        s=libsym('power','+BATT'); s.entryName='+VBAT'; s.libraryNickname='manuela'
        for pr in s.properties:
            if pr.key=='Value': pr.value='+VBAT'
            if pr.key=='Description': pr.value='Battery after the power switch (2S, 6.0–8.4 V)'
        for u in s.units:
            u.entryName=u.entryName.replace('+BATT','+VBAT')
            for pn in u.pins: pn.name='+VBAT'
        return s
    if lib not in _cache:
        _cache[lib]=SymbolLib.from_file(BASE+lib+'.kicad_sym')
    d={s.entryName:s for s in _cache[lib].symbols}
    s=copy.deepcopy(d[name])
    if s.extends:                       # flatten a derived symbol (e.g. ATtiny3216-S extends ATtiny406-S)
        base=libsym(lib, s.extends); old=base.entryName
        base.entryName=name
        for u in base.units: u.entryName=u.entryName.replace(old, name)
        keep={pr.key:pr for pr in s.properties}
        for pr in base.properties:
            if pr.key in keep and pr.key!='Reference': pr.value=keep[pr.key].value
        base.libraryNickname=lib
        return base
    s.libraryNickname=lib
    return s
def U(): return str(uuid.uuid4())
import os as _os, json as _json
KEEP = _json.load(open(_os.environ['KEEP_UUIDS'])) if _os.environ.get('KEEP_UUIDS') else {}   # keep PCB links when a part is removed
def pins_of(s):
    out={}
    for u in s.units:
        for p in u.pins:
            out[p.number]=(p.position.X,p.position.Y,p.position.angle or 0)
    return out
class Sch:
    def __init__(self, title, paper='A2'):
        self.root=_os.environ.get('KEEP_ROOT') or U(); self.items=[]; self.libs={}; self.paper=paper; self.title=title; self.syms=[]; self.project='manuela_body'
    def use(self, lib, name):
        key=f'{lib}:{name}'
        if key not in self.libs: self.libs[key]=libsym(lib,name)
        return self.libs[key]
    @staticmethod
    def rot(px,py,a):
        # lib coords (y up) rotated CCW by a, then to screen (y down)
        r=math.radians(a); x=px*math.cos(r)-py*math.sin(r); y=px*math.sin(r)+py*math.cos(r)
        return round(x,3), round(-y,3)
    def place(self, lib, name, ref, value, fp, x, y, a=0, hide_ref=False, mirror_x=False):
        s=self.use(lib,name); pins=pins_of(s)
        fields={}
        for pr in s.properties:
            if pr.key in ('Reference','Value'):
                px,py,pa=pr.position.X,pr.position.Y,(pr.position.angle or 0)
                if mirror_x: py=-py
                dx,dy=self.rot(px,py,a)
                ang=pa
                j=pr.effects.justify.horizontally if pr.effects and pr.effects.justify else None
                fields[pr.key]=(round(x+dx,2),round(y+dy,2),ang,j)
        self.syms.append(dict(lib=f'{lib}:{name}',ref=ref,value=value,fp=fp,x=x,y=y,a=a,pins=list(pins.keys()),hide=hide_ref,mx=mirror_x,fields=fields,uuid=(KEEP.get(ref) or {}).get('uuid') or U()))
        ends={}
        for n,(px,py,pa) in pins.items():
            if mirror_x:
                py=-py; pa=(360-pa)%360
            dx,dy=self.rot(px,py,a); ex,ey=round(x+dx,2),round(y+dy,2)
            oa=(pa+180+a)%360
            ends[n]=(ex,ey,oa)
        return ends
    def wire(self,x1,y1,x2,y2):
        self.items.append(f'  (wire (pts (xy {x1} {y1}) (xy {x2} {y2})) (stroke (width 0) (type default)) (uuid {U()}))')
    def label(self,name,x,y,oa):
        just='left' if oa in (0,90) else 'right'
        self.items.append(f'  (label "{name}" (at {x} {y} {oa}) (fields_autoplaced) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {U()}))')
    def nc(self,x,y):
        self.items.append(f'  (no_connect (at {x} {y}) (uuid {U()}))')
    def text(self,t,x,y,size=1.27,bold=False):
        b=' bold' if bold else ''
        t=t.replace('"','\\"')
        self.items.append(f'  (text "{t}" (at {x} {y} 0) (effects (font (size {size} {size}){b}) (justify left bottom)) (uuid {U()}))')
    def rect(self,x1,y1,x2,y2):
        self.items.append(f'  (rectangle (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid {U()}))')
    def stub(self, end, net, L=2.54):
        ex,ey,oa=end
        dx={0:L,90:0,180:-L,270:0}[oa]; dy={0:0,90:-L,180:0,270:L}[oa]
        sx,sy=round(ex+dx,2),round(ey+dy,2)
        self.wire(ex,ey,sx,sy)
        if net is None: return
        if net in POWER and oa in (90, 270) and ((oa == 270) == (net == 'GND')):
            lib,name,val=POWER[net]
            # power symbol body direction: GND down (270), others up (90). rotate so body points along oa
            body=270 if name=='GND' else 90
            a=(oa-body)%360
            self.pwr_n=getattr(self,'pwr_n',0)+1
            self.place(lib,name,f'#PWR{self.pwr_n:03d}',val,'',sx,sy,a,hide_ref=True)
        else:
            self.label(net,sx,sy,oa)
    def save(self,path, rev, date, comments=()):
        def prop(k,v,x,y,hide=False,size=1.27,ang=0,j=None):
            v=v.replace('"','\\"'); h=' hide' if hide else ''
            js=f' (justify {j})' if j else ''
            return f'    (property "{k}" "{v}" (at {x} {y} {ang}) (effects (font (size {size} {size})){js}{h}))'
        out=['(kicad_sch (version 20230121) (generator eeschema)',f'  (uuid {self.root})',f'  (paper "{self.paper}")',
             '  (title_block', f'    (title "{self.title}")', f'    (date "{date}")', f'    (rev "{rev}")',
             '    (company "Fab Lab Armenia")']
        for i,c in enumerate(comments): out.append(f'    (comment {i+1} "{c}")')
        out.append('  )'); out.append('  (lib_symbols')
        for k,s in self.libs.items():
            out.append('    '+s.to_sexpr(indent=4,newline=True).strip())
        out.append('  )')
        out+=self.items
        for s in self.syms:
            mx=' (mirror x)' if s.get('mx') else ''
            out.append(f'  (symbol (lib_id "{s["lib"]}") (at {s["x"]} {s["y"]} {s["a"]}){mx} (unit 1)')
            out.append('    (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced)')
            out.append(f'    (uuid {s["uuid"]})')
            pw=s['ref'].startswith('#')
            fr=s['fields'].get('Reference',(s['x'],s['y'],0,None)); fv=s['fields'].get('Value',(s['x'],s['y'],0,None))
            out.append(prop('Reference',s['ref'],fr[0],fr[1],hide=pw or s['hide'],ang=fr[2],j=fr[3]))
            out.append(prop('Value',s['value'],fv[0],fv[1],ang=fv[2],j=fv[3]))
            out.append(prop('Footprint',s['fp'],s['x'],s['y'],hide=True))
            out.append(prop('Datasheet','~',s['x'],s['y'],hide=True))
            for n in s['pins']: out.append(f'    (pin "{n}" (uuid {U()}))')
            out.append(f'    (instances (project "{self.project}" (path "/{self.root}" (reference "{s["ref"]}") (unit 1))))')
            out.append('  )')
        out.append('  (sheet_instances (path "/" (page "1")))')
        import json
        json.dump({s['ref']:{'uuid':s['uuid'],'fp':s['fp'],'value':s['value']} for s in self.syms if not s['ref'].startswith('#')}, open(path.replace('.kicad_sch','_symbols.json'),'w'), indent=1)
        out.append(')')
        open(path,'w').write('\n'.join(out)+'\n')
POWER={'GND':('power','GND','GND'),'+5V':('power','+5V','+5V'),'+3V3':('power','+3V3','+3V3'),'+VBAT':('manuela','+VBAT','+VBAT')}
