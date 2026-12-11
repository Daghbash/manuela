"""Read a KiCad 9 .kicad_pcb (s-expression) without pcbnew: footprints, pads + nets, outline, tracks.
import k9read; B = k9read.load(path)"""
import re


def parse(s):
    tok = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+')
    stack, cur = [], []
    for m in tok.finditer(s):
        t = m.group(0)
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t[1:-1].replace('\\"', '"') if t.startswith('"') else t)
    return cur[0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def one(node, key):
    r = find(node, key)
    return r[0] if r else None


def load(path):
    root = parse(open(path, encoding='utf-8').read())
    out = {'version': one(root, 'version')[1], 'footprints': {}, 'edges': [], 'segments': 0, 'vias': 0, 'zones': [], 'texts': []}
    for fp in find(root, 'footprint'):
        lib = fp[1]
        layer = one(fp, 'layer')[1]
        at = one(fp, 'at'); x, y = float(at[1]), float(at[2]); rot = float(at[3]) if len(at) > 3 else 0.0
        ref = None
        for p in find(fp, 'property'):
            if p[1] == 'Reference': ref = p[2]
        if ref is None:
            for t in find(fp, 'fp_text'):
                if t[1] == 'reference': ref = t[2]
        path = one(fp, 'path'); path = path[1] if path else None
        val = None
        for p in find(fp, 'property'):
            if p[1] == 'Value': val = p[2]
        pads = {}
        for pd in find(fp, 'pad'):
            net = one(pd, 'net')
            pads.setdefault(pd[1], net[-1] if net else '')
        out['footprints'][ref] = dict(lib=lib, layer=layer, x=x, y=y, rot=rot, path=path, value=val, pads=pads)
    for k in ('gr_line', 'gr_rect', 'gr_arc', 'gr_poly', 'gr_circle'):
        for g in find(root, k):
            ly = one(g, 'layer')
            if ly and ly[1] == 'Edge.Cuts':
                pts = {c[0]: (float(c[1]), float(c[2])) for c in g if isinstance(c, list) and c and c[0] in ('start', 'end', 'mid', 'center')}
                out['edges'].append((k, pts))
    out['segments'] = len(find(root, 'segment')) + len(find(root, 'arc'))
    out['vias'] = len(find(root, 'via'))
    for z in find(root, 'zone'):
        out['zones'].append((one(z, 'net_name')[1] if one(z, 'net_name') else None, [l[1] for l in find(z, 'layer')] or one(z, 'layers')[1:]))
    for t in find(root, 'gr_text'):
        ly = one(t, 'layer'); at = one(t, 'at')
        out['texts'].append((t[1], ly[1] if ly else None, float(at[1]), float(at[2])))
    return out
