"""Geometry, material and furniture library for the Ambra house (Blender / bpy).
Local furniture convention: origin on the floor, centred, front faces -Y. Units are metres."""
import bpy, bmesh, math, random
from math import pi, sin, cos, radians
from mathutils import Matrix, Vector, noise

R = random.Random(7)
_stack = [Matrix.Identity(4)]
_col = [None]
WARM = (1.0, .62, .33); SOFT = (1.0, .77, .55); NEUT = (1.0, .84, .68)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _m.clear(); _stack[:] = [Matrix.Identity(4)]; _col[0] = bpy.context.scene.collection


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    _col[0] = c
    return c


class at:
    """with at(x, y, z, rot_degrees): ... places everything inside in a local frame."""
    def __init__(s, x=0, y=0, z=0, r=0, mx=False, sc=1):
        s.m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(radians(r), 4, 'Z') @ Matrix.Scale(sc, 4)
        if mx: s.m = s.m @ Matrix.Scale(-1, 4, (1, 0, 0))
    def __enter__(s): _stack.append(_stack[-1] @ s.m)
    def __exit__(s, *a): _stack.pop()


def M(): return _stack[-1]
def wpos(x, y, z=0): return M() @ Vector((x, y, z))

# ------------------------------------------------------------------ materials
_m = {}


def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    b = next(x for x in n if x.type == 'BSDF_PRINCIPLED')
    return m, n, l, b


def _hex(c):
    if isinstance(c, str):
        v = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return tuple(x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in v) + (1,)
    return tuple(c[:3]) + (1,)


def _uv(n, l, sx=1, sy=1, rot=0):
    t = n.new('ShaderNodeTexCoord'); p = n.new('ShaderNodeMapping')
    p.inputs['Scale'].default_value = (sx, sy, 1); p.inputs['Rotation'].default_value = (0, 0, rot)
    l.new(t.outputs['UV'], p.inputs['Vector']); return p.outputs['Vector']


def _noise(n, l, vec, scale, detail=4, rough=.5, dist=0):
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale
    t.inputs['Detail'].default_value = detail; t.inputs['Roughness'].default_value = rough
    t.inputs['Distortion'].default_value = dist; l.new(vec, t.inputs['Vector']); return t.outputs[0]


def _ramp(n, l, fac, stops):
    r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for i, (p, c) in enumerate(stops): e[i].position = p; e[i].color = _hex(c)
    l.new(fac, r.inputs[0]); return r.outputs[0]


def _bump(n, l, b, h, strength, dist=.002):
    u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = strength; u.inputs['Distance'].default_value = dist
    l.new(h, u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])


def plain(name, c, rough=.5, metal=0, coat=0, sheen=0, bump=None, spec=.5):
    if name in _m: return _m[name]
    m, n, l, b = _new(name)
    b.inputs['Base Color'].default_value = _hex(c); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = coat
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Specular IOR Level'].default_value = spec
    if bump: _bump(n, l, b, _noise(n, l, _uv(n, l), bump[0], 5, .6), bump[1], bump[2] if len(bump) > 2 else .002)
    m.diffuse_color = _hex(c); _m[name] = m; return m


def fabric(name, c, kind='linen'):
    if name in _m: return _m[name]
    m, n, l, b = _new(name); v = _uv(n, l)
    c0 = _hex(c); c1 = tuple(x * .72 for x in c0[:3])
    if kind == 'boucle':
        h = _noise(n, l, v, 170, 3, .7, .6); st, d = .9, .006
    elif kind == 'velvet':
        h = _noise(n, l, v, 9, 4, .5); st, d = .12, .01
    else:
        h = _noise(n, l, _uv(n, l, 60, 700), 1, 2, .6); st, d = .35, .0015
    l.new(_ramp(n, l, h, [(.25, c1), (.7, c0)]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .62 if kind == 'velvet' else .92
    b.inputs['Sheen Weight'].default_value = .8 if kind == 'velvet' else .3
    b.inputs['Specular IOR Level'].default_value = .2
    _bump(n, l, b, h, st, d); _m[name] = m; return m


def wood(name, dark, light, rough=.42, planks=None, coat=0):
    if name in _m: return _m[name]
    m, n, l, b = _new(name)
    g = _noise(n, l, _uv(n, l, .9, 14), 1.6, 9, .62, 1.1)
    col = _ramp(n, l, g, [(.28, dark), (.5, light), (.75, tuple(x * 1.12 for x in _hex(light)[:3]))])
    if planks:
        br = n.new('ShaderNodeTexBrick'); br.offset = .37
        for k, v in dict(Scale=1, **{'Mortar Size': .0012, 'Mortar Smooth': .1, 'Bias': 0, 'Brick Width': planks[0], 'Row Height': planks[1]}).items():
            br.inputs[k].default_value = v
        br.inputs['Color1'].default_value = (.72, .72, .72, 1); br.inputs['Color2'].default_value = (1.08, 1.04, 1, 1); br.inputs['Mortar'].default_value = (.22, .2, .18, 1)
        l.new(_uv(n, l), br.inputs['Vector'])
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        l.new(col, mx.inputs[6]); l.new(br.outputs[0], mx.inputs[7]); col = mx.outputs[2]
    l.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat
    _bump(n, l, b, g, .12, .001); _m[name] = m; return m


def stone(name, base, vein, rough=.18, kind='marble', tile=None):
    if name in _m: return _m[name]
    m, n, l, b = _new(name)
    if kind == 'marble':
        a = _noise(n, l, _uv(n, l, .9, .55, .6), 1.5, 11, .62, 1.6)
        s = n.new('ShaderNodeMath'); s.operation = 'SUBTRACT'; s.inputs[1].default_value = .5; l.new(a, s.inputs[0])
        q = n.new('ShaderNodeMath'); q.operation = 'ABSOLUTE'; l.new(s.outputs[0], q.inputs[0])
        b0 = _hex(base); v0 = _hex(vein); mid = tuple(b0[i] * .8 + v0[i] * .2 for i in range(3))
        col = _ramp(n, l, q.outputs[0], [(0, vein), (.018, mid), (.09, base), (.4, tuple(min(1, x * 1.06) for x in b0[:3]))])
    else:
        a = _noise(n, l, _uv(n, l, .7, 7), 1.7, 10, .66, .5)
        col = _ramp(n, l, a, [(.25, vein), (.55, base), (.8, tuple(min(1, x * 1.08) for x in _hex(base)[:3]))])
        _bump(n, l, b, _noise(n, l, _uv(n, l, 14, 70), 1, 4, .7), .25, .002)
    if tile:
        br = n.new('ShaderNodeTexBrick'); br.offset = tile[2] if len(tile) > 2 else 0
        for k, v in {'Scale': 1, 'Mortar Size': .0015, 'Mortar Smooth': .1, 'Brick Width': tile[0], 'Row Height': tile[1]}.items(): br.inputs[k].default_value = v
        br.inputs['Color1'].default_value = (.93, .93, .93, 1); br.inputs['Color2'].default_value = (1, 1, 1, 1); br.inputs['Mortar'].default_value = (.5, .47, .43, 1)
        l.new(_uv(n, l), br.inputs['Vector'])
        mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1
        l.new(col, mx.inputs[6]); l.new(br.outputs[0], mx.inputs[7]); col = mx.outputs[2]
    l.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough; _m[name] = m; return m


def glow(name, c, s):
    if name in _m: return _m[name]
    m, n, l, b = _new(name); n.remove(b); e = n.new('ShaderNodeEmission')
    e.inputs[0].default_value = _hex(c); e.inputs[1].default_value = s
    l.new(e.outputs[0], next(x for x in n if x.type == 'OUTPUT_MATERIAL').inputs[0]); _m[name] = m; return m


def glass(name='glass', tint=(.96, .98, .97), refl=1.0):
    """Architectural glass: straight transparency plus a fresnel reflection, no refraction noise."""
    if name in _m: return _m[name]
    m, n, l, b = _new(name); n.remove(b)
    t = n.new('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = tint + (1,)
    g = n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .004
    f = n.new('ShaderNodeFresnel'); f.inputs[0].default_value = 1.45
    k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; l.new(f.outputs[0], k.inputs[0])
    ge = n.new('ShaderNodeNewGeometry'); iv = n.new('ShaderNodeMath'); iv.operation = 'MULTIPLY_ADD'; iv.inputs[1].default_value = -refl; iv.inputs[2].default_value = refl   # only the front face reflects
    l.new(ge.outputs['Backfacing'], iv.inputs[0]); l.new(iv.outputs[0], k.inputs[1])
    x = n.new('ShaderNodeMixShader'); l.new(k.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2])
    l.new(x.outputs[0], next(q for q in n if q.type == 'OUTPUT_MATERIAL').inputs[0]); _m[name] = m; return m


def sheer(name='sheer', c='#f3ece0', alpha=.35):
    if name in _m: return _m[name]
    m, n, l, b = _new(name); n.remove(b)
    d = n.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = _hex(c)
    t = n.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = _hex(c)
    a = n.new('ShaderNodeMixShader'); a.inputs[0].default_value = .5; l.new(d.outputs[0], a.inputs[1]); l.new(t.outputs[0], a.inputs[2])
    p = n.new('ShaderNodeBsdfTransparent'); x = n.new('ShaderNodeMixShader'); x.inputs[0].default_value = alpha
    l.new(a.outputs[0], x.inputs[1]); l.new(p.outputs[0], x.inputs[2])
    l.new(x.outputs[0], next(q for q in n if q.type == 'OUTPUT_MATERIAL').inputs[0]); _m[name] = m; return m


def art(i):
    name = f'art{i}'
    if name in _m: return _m[name]
    pal = [['#efe6d6', '#c98f5f', '#5b3a29', '#e9d9bf'], ['#f1ece2', '#8d9a80', '#2f3b34', '#d8c7a4'], ['#ece4da', '#b5563a', '#26313d', '#e6b98a'], ['#eee8df', '#31505a', '#c8a26a', '#f4efe6']][i % 4]
    m, n, l, b = _new(name); v = _uv(n, l); mp = v.node; mp.inputs['Location'].default_value = (i * 3.7, i * 1.9, 0)
    a = _noise(n, l, v, 1.5, 1.2, .3, .9)
    r = _ramp(n, l, a, [(.0, pal[0]), (.42, pal[1]), (.5, pal[2]), (.58, pal[3])]); r.node.color_ramp.interpolation = 'CONSTANT'
    l.new(r, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85
    _bump(n, l, b, _noise(n, l, _uv(n, l, 400, 400), 1, 2), .3, .001); _m[name] = m; return m


def std():
    """Shared palette."""
    P = {}
    P['wall'] = plain('wall', '#e9e1d5', .85, bump=(38, .06, .004)); P['white'] = plain('white', '#f1ece4', .55)
    P['ceil'] = plain('ceil', '#f3efe8', .9); P['cap'] = plain('cap', '#3a322b', .8)
    P['oak'] = wood('oak', '#8f6b48', '#c19a6e', .38, planks=(1.9, .19), coat=.08)
    P['walnut'] = wood('walnut', '#3a2418', '#6d4830', .4); P['oakf'] = wood('oakf', '#8a6543', '#bd9468', .42)
    P['marble'] = stone('marble', '#ece7df', '#8b7c6c', .12); P['noir'] = stone('noir', '#1c1a19', '#b99a72', .1)
    P['calac'] = stone('calac', '#efe9e0', '#a5835a', .1)
    P['trav'] = stone('trav', '#d9c6a8', '#b0936c', .38, 'trav'); P['travt'] = stone('travt', '#d8c8ae', '#b89e7a', .3, 'trav', (1.2, .6, .5))
    P['tile'] = stone('tile', '#cfc5b6', '#a69a88', .28, 'marble', (1.2, 1.2))
    P['brass'] = plain('brass', '#c79a5b', .24, 1); P['bronze'] = plain('bronze', '#4a3626', .36, .9); P['black'] = plain('black', '#17161a', .4, .2)
    P['chrome'] = plain('chrome', '#d8d6d2', .1, 1); P['ceramic'] = plain('ceramic', '#f5f2ec', .08, coat=.6)
    P['mirror'] = plain('mirror', '#e8e8e8', .01, 1); P['cream'] = fabric('cream', '#e8dcc8', 'boucle'); P['bed'] = fabric('bed', '#f3ede3')
    P['rug'] = fabric('rug', '#d9cbb5', 'boucle'); P['taupe'] = fabric('taupe', '#a8937a'); P['leather'] = plain('leather', '#8a4f2a', .42, coat=.1, bump=(120, .12, .001))
    P['sage'] = fabric('sage', '#8e9a80', 'velvet'); P['terra'] = fabric('terra', '#b5623c', 'velvet'); P['teal'] = fabric('teal', '#2f5a5c', 'velvet'); P['wine'] = fabric('wine', '#6b2f33', 'velvet')
    P['leaf'] = plain('leaf', '#3f5a2a', .4, sheen=.1); P['olive'] = plain('olive', '#6f7d55', .5); P['bark'] = plain('bark', '#5d4a38', .9, bump=(30, .8, .01)); P['pot'] = plain('pot', '#cdbfa9', .7, bump=(60, .3))
    P['glass'] = glass(); P['shower'] = glass('shower', (.93, .96, .95)); P['sheer'] = sheer(); P['drape'] = fabric('drape', '#c4b195')
    P['shade'] = glow('shade', (1, .66, .36), 5.0); P['led'] = glow('led', SOFT, 14); P['screen'] = plain('screen', '#08090b', .12, coat=.5)
    P['bulb'] = glow('bulb', (1, .72, .45), 26); P['fire'] = glow('fire', (1, .36, .08), 14)
    return P

# ------------------------------------------------------------------ primitives


def emit(bm, mat, smooth=False, grain=0, name='o', angle=None, uv=True):
    if uv:
        lay = bm.loops.layers.uv.new('UVMap'); ox, oy = R.random() * 9, R.random() * 9
        if uv == 'world': ox = oy = 0
        bm.normal_update()
        for f in bm.faces:
            nn = f.normal; a = max(range(3), key=lambda i: abs(nn[i])); o = [i for i in range(3) if i != a]
            if o[1] == grain: o.reverse()
            for lp in f.loops: c = lp.vert.co; lp[lay].uv = (c[o[0]] + ox, c[o[1]] + oy)
    me = bpy.data.meshes.new(name); bm.transform(M())
    if M().determinant() < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free(); me.materials.append(mat)
    if smooth:
        me.shade_smooth()
        if angle: me.set_sharp_from_angle(angle=radians(angle))
    ob = bpy.data.objects.new(name, me); _col[0].objects.link(ob); return ob


def box(x, y, z, sx, sy, sz, mat, bev=0, seg=2, grain=None, name='o', uv=True):
    """z is the bottom."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((x + v.co.x * sx, y + v.co.y * sy, z + sz / 2 + v.co.z * sz))
    if bev:
        bev = min(bev, .49 * min(sx, sy, sz))
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=seg, profile=.5, affect='EDGES')
    if grain is None: grain = max(range(3), key=lambda i: (sx, sy, sz)[i])
    return emit(bm, mat, bool(bev), grain, name, 40, uv)


def soft(x, y, z, sx, sy, sz, r, mat, crown=.0, seed=None):
    """Upholstered block: big rounded bevel, slight crown and unevenness."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, .48 * min(sx, sy, sz)), segments=5, profile=.5, affect='EDGES')
    big = [e for e in bm.edges if e.calc_length() > .16]
    bmesh.ops.subdivide_edges(bm, edges=big, cuts=5, use_grid_fill=True)
    s = R.random() * 50 if seed is None else seed
    for v in bm.verts:
        u, w = v.co.x / sx * 2, v.co.y / sy * 2
        if v.co.z > 0: v.co.z += crown * (1 - u * u) * (1 - w * w)
        v.co += v.co.normalized() * noise.noise(Vector((v.co.x * 3 + s, v.co.y * 3, v.co.z * 3))) * .008
        v.co += Vector((x, y, z + sz / 2))
    return emit(bm, mat, True)


def pillow(w, h, t, mat, seg=16):
    """Scatter cushion lying in XY."""
    bm = bmesh.new(); s = R.random() * 99; g = {}
    for side in (1, -1):
        for i in range(seg + 1):
            for j in range(seg + 1):
                u, v = i / seg * 2 - 1, j / seg * 2 - 1
                if side < 0 and (abs(u) == 1 or abs(v) == 1): g[side, i, j] = g[1, i, j]; continue
                e = max(0, (1 - abs(u) ** 2.6) * (1 - abs(v) ** 2.6)) ** .5
                p = 1 - .07 * (1 - abs(v) ** 2) * abs(u) ** 4; q = 1 - .07 * (1 - abs(u) ** 2) * abs(v) ** 4
                wr = noise.noise(Vector((u * 2.2 + s, v * 2.2, side))) * .13 * e
                g[side, i, j] = bm.verts.new((u * w / 2 * p, v * h / 2 * q, side * t / 2 * (e + wr)))
        for i in range(seg):
            for j in range(seg):
                f = [g[side, i, j], g[side, i + 1, j], g[side, i + 1, j + 1], g[side, i, j + 1]]
                try: bm.faces.new(f if side > 0 else f[::-1])
                except ValueError: pass
    return emit(bm, mat, True)


def lathe(x, y, z, prof, mat, seg=40, sx=1, sy=1):
    bm = bmesh.new(); rings = []
    for r, h in prof:
        rings.append([bm.verts.new((x + cos(2 * pi * i / seg) * r * sx, y + sin(2 * pi * i / seg) * r * sy, z + h)) for i in range(seg)] if r > 1e-5 else [bm.verts.new((x, y, z + h))])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg; f = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            f = list(dict.fromkeys(f))
            if len(f) > 2:
                try: bm.faces.new(f)
                except ValueError: pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return emit(bm, mat, True, angle=35)


def cyl(x, y, z, r, h, mat, seg=32, bev=.0):
    b = min(bev, r * .5, h * .5)
    pr = [(0, 0), (r - b, 0)] + ([(r, b), (r, h - b)] if b else [(r, 0), (r, h)][0 if not b else 0:]) + [(r - b, h), (0, h)]
    if b: pr = [(0, 0), (r - b, 0), (r - b * .3, b * .3), (r, b), (r, h - b), (r - b * .3, h - b * .3), (r - b, h), (0, h)]
    else: pr = [(0, 0), (r, 0), (r, h), (0, h)]
    return lathe(x, y, z, pr, mat, seg)


def tube(pts, r, mat, seg=10):
    bm = bmesh.new(); pts = [Vector(p) for p in pts]; rings = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.orthogonal().normalized() if i == 0 else (a - d * a.dot(d)).normalized(); b = d.cross(a)
        rr = r[i] if isinstance(r, (list, tuple)) else r
        rings.append([bm.verts.new(p + (a * cos(2 * pi * k / seg) + b * sin(2 * pi * k / seg)) * rr) for k in range(seg)])
    for a_, b_ in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new([a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]])
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    return emit(bm, mat, True, angle=50)


def ball(x, y, z, r, mat, sz=1): return lathe(x, y, z, [(max(0, sin(pi * i / 14)) * r if 0 < i < 14 else 0, -cos(pi * i / 14) * r * sz) for i in range(15)], mat, 28)


def arc(r, a0, a1, z, h, t, mat, bev=.02, seg=24, lean=0):
    """Curved slab (chair backs, curved desks); angles in degrees, centre at the origin."""
    bm = bmesh.new(); V = []
    for i in range(seg + 1):
        a = radians(a0 + (a1 - a0) * i / seg)
        V.append([bm.verts.new((cos(a) * (rr + lean * k), sin(a) * (rr + lean * k), z + h * k)) for rr, k in ((r, 0), (r + t, 0), (r + t, 1), (r, 1))])
    for p, q in zip(V, V[1:]):
        for k in range(4): bm.faces.new([p[k], q[k], q[(k + 1) % 4], p[(k + 1) % 4]])
    bm.faces.new(V[0]); bm.faces.new(V[-1][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev:
        ed = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > radians(40)]
        bmesh.ops.bevel(bm, geom=ed, offset=min(bev, t * .48), segments=4, profile=.5, affect='EDGES')
    return emit(bm, mat, True, angle=45)


def cloth(w, l, drop, mat, fold=.012, nx=46, ny=46, ends=(0, 1), seed=0, thick=.03, rr=.07):
    """Blanket over a block of width w and length l (centred); hangs over the sides by drop."""
    bm = bmesh.new(); g = []
    def bend(s, half):
        a = abs(s); sg = 1 if s > 0 else -1; q = rr * pi / 2
        if a < half: return s, 0
        if a < half + q: th = (a - half) / rr; return sg * (half + sin(th) * rr), -(1 - cos(th)) * rr
        return sg * (half + rr), -rr - (a - half - q)
    for i in range(nx + 1):
        row = []
        for j in range(ny + 1):
            s = (i / nx * 2 - 1) * (w / 2 + drop); y0 = -l / 2 - (drop if ends[0] else 0); y1 = l / 2 + (drop if ends[1] else 0); t = y0 + (y1 - y0) * j / ny
            x, za = bend(s, w / 2 - rr); y, zb = bend(t, l / 2 - rr) if (t < 0 and ends[0]) or (t > 0 and ends[1]) else (t, 0)
            z = za + zb; k = min(1, -z / .2)
            f = noise.noise(Vector((s * 2.3 + seed, t * 1.7, seed))) * fold * 1.6 + noise.noise(Vector((s * 6 + seed, t * 4, 3))) * fold * .6
            if abs(za) > abs(zb): x += (1 if x > 0 else -1) * k * (sin(t * 17 + seed) * .014 + f)
            elif zb < 0: y += (1 if y > 0 else -1) * k * (sin(s * 17 + seed) * .014 + f)
            row.append(bm.verts.new((x, y, z + (f + abs(f)) * (1 - k))))
        g.append(row)
    for i in range(nx):
        for j in range(ny): bm.faces.new([g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]])
    ob = emit(bm, mat, True); md = ob.modifiers.new('s', 'SOLIDIFY'); md.thickness = thick; md.offset = 1; return ob


def curtain(x0, x1, y, z0, z1, mat, amp=.045, wave=.16, n=None):
    L = abs(x1 - x0); n = n or max(12, int(L / .016)); bm = bmesh.new(); s = R.random() * 9; rows = []
    for k in range(5):
        t = k / 4; a = amp * (.75 + .35 * (1 - t))
        rows.append([bm.verts.new((x0 + (x1 - x0) * i / n, y + a * sin(2 * pi * i / n * L / wave + noise.noise(Vector((i / n * L * 3 + s, 0, 0))) * 1.4 + (1 - t) * .3), z0 + (z1 - z0) * t)) for i in range(n + 1)])
    for a_, b_ in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new([a_[i], a_[i + 1], b_[i + 1], b_[i]])
    return emit(bm, mat, True, 2)


def leaves(items, mat, L=.2, W=.09, bend=.25, seg=4):
    """items: (origin, direction, scale). One mesh of bent leaf blades."""
    bm = bmesh.new()
    for o, d, k in items:
        o = Vector(o); d = Vector(d).normalized(); sd = d.cross(Vector((0, 0, 1)))
        sd = sd.normalized() if sd.length > .01 else Vector((1, 0, 0)); sd = (sd + Vector((0, 0, R.uniform(-.5, .5)))).normalized(); up = sd.cross(d)
        pv = None
        for i in range(seg + 1):
            t = i / seg; w = W * k * max(.02, sin(pi * min(1, t * .93 + .05)) ** .8) / 2; c = o + d * L * k * t - Vector((0, 0, 1)) * bend * L * k * t * t
            v = [bm.verts.new(c - sd * w + up * w * .35), bm.verts.new(c), bm.verts.new(c + sd * w + up * w * .35)]
            if pv: bm.faces.new([pv[0], pv[1], v[1], v[0]]); bm.faces.new([pv[1], pv[2], v[2], v[1]])
            pv = v
    return emit(bm, mat, True)

# ------------------------------------------------------------------ lights
LIGHTS = []


def point(x, y, z, p, c=WARM, r=.05):
    d = bpy.data.lights.new('p', 'POINT'); d.energy = p; d.color = c; d.shadow_soft_size = r
    o = bpy.data.objects.new('p', d); o.visible_glossy = o.visible_camera = False; o.location = wpos(x, y, z); _col[0].objects.link(o); return o


def down(x, y, z, p=9, c=SOFT, r=.035, spread=100):
    d = bpy.data.lights.new('d', 'AREA'); d.shape = 'DISK'; d.size = r * 2; d.energy = p; d.color = c; d.spread = radians(spread)
    o = bpy.data.objects.new('d', d); o.location = wpos(x, y, z); _col[0].objects.link(o); return o


# ------------------------------------------------------------------ furniture
def rug(w, d, mat, rnd=False):
    if rnd: return cyl(0, 0, .002, w / 2, .014, mat, 72, .006)
    return box(0, 0, .002, w, d, .014, mat, .006)


def sofa(P, w=2.6, d=1.0, mat='cream', acc=('terra', 'taupe'), chaise=0, low=False):
    m = P[mat]; n = max(2, round(w / .95)); a = .2; iw = (w - 2 * a) / n
    box(0, .02, .03, w - .12, d - .12, .09, P['walnut'], .01)
    soft(0, 0, .1, w, d, .2, .05, m)
    for i in range(n): soft(-w / 2 + a + iw * (i + .5), -.1, .285, iw - .012, d - .3, .17, .06, m, .02)
    for i in range(n):
        with at(-w / 2 + a + iw * (i + .5), d / 2 - .26, .62):
            _stack[-1] = _stack[-1] @ Matrix.Rotation(radians(78), 4, 'X'); pillow(iw - .02, .5, .23, m)
    soft(0, d / 2 - .09, .2, w, .19, .46, .07, m)
    for s in (-1, 1): soft(s * (w / 2 - a / 2), 0, .2, a, d, .36, .07, m)
    if chaise:
        s = 1 if chaise > 0 else -1; q = abs(chaise)
        soft(s * (w / 2 - .5), -d / 2 - q / 2 + .1, .1, 1.0, q + .1, .2, .05, m); soft(s * (w / 2 - .5), -d / 2 - q / 2 + .12, .285, .96, q + .12, .17, .06, m, .02)
    for i, c in enumerate(acc):
        s = -1 if i % 2 == 0 else 1
        with at(s * (w / 2 - a - .24 - .1 * (i // 2)), d / 2 - .43 - .05 * (i // 2), .66, s * -14):
            _stack[-1] = _stack[-1] @ Matrix.Rotation(radians(70), 4, 'X'); pillow(.46, .46, .17, P[c])


def armchair(P, mat='cream', acc=None):
    m = P[mat]; soft(0, -.03, .2, .66, .66, .2, .08, m, .025)
    arc(.33, -25, 205, .16, .5, .13, m, .06, 28, .04)
    cyl(0, 0, .015, .27, .02, P['bronze'], 40, .005); cyl(0, 0, .03, .04, .17, P['bronze'], 20)
    if acc:
        with at(0, .17, .56):
            _stack[-1] = _stack[-1] @ Matrix.Rotation(radians(72), 4, 'X'); pillow(.42, .34, .14, P[acc])


def chair(P, mat='taupe', leg='walnut'):
    m = P[mat]; soft(0, 0, .4, .48, .48, .09, .04, m, .015); arc(.22, -10, 190, .5, .3, .045, m, .022, 24, .03)
    for x in (-1, 1):
        for y in (-1, 1): tube([(x * .17, y * .17, .42), (x * .21, y * .21, 0)], [.017, .011], P[leg])


def stool(P, mat='taupe'):
    soft(0, 0, .62, .42, .4, .08, .035, P[mat], .01); arc(.19, 10, 170, .7, .16, .035, P[mat], .017, 20)
    for x in (-1, 1):
        for y in (-1, 1): tube([(x * .14, y * .14, .63), (x * .19, y * .19, 0)], .011, P['bronze'])
    for a, b in (((-.175, -.175), (.175, -.175)), ((-.175, .175), (.175, .175))): tube([(*a, .24), (*b, .24)], .008, P['bronze'])


def vase(P, x, y, z, h=.3, mat='pot', branch=True):
    lathe(x, y, z, [(0, 0), (.32 * h, 0), (.42 * h, .3 * h), (.36 * h, .62 * h), (.14 * h, .86 * h), (.17 * h, h), (.13 * h, h), (.1 * h, .85 * h)], P[mat], 32)
    if branch:
        it = []
        for i in range(6):
            a = i * 1.05 + R.random(); e = Vector((cos(a) * R.uniform(.12, .3), sin(a) * R.uniform(.12, .3), R.uniform(.35, .6))) * (h / .3)
            p0 = Vector((x, y, z + h * .8)); pts = [p0 + e * t + Vector((0, 0, -.12 * t * t)) for t in (0, .33, .66, 1)]; tube(pts, [.005, .004, .003, .002], P['bark'], 6)
            for t in [k / 12 for k in range(4, 13)]:
                q = p0 + e * t + Vector((0, 0, -.12 * t * t))
                for s in (-1, 1): it.append((q, Vector((cos(a + s * 1.2), sin(a + s * 1.2), .5)), R.uniform(.7, 1.1)))
        leaves(it, P['olive'], .085 * h / .3, .028 * h / .3, .2, 3)


def books(P, x, y, z, n=3):
    c = ['#d8cbb6', '#7a4a34', '#2f3b3a', '#e9e2d4', '#a58a5e']; h = z
    for i in range(n):
        t = R.uniform(.018, .034); w = .3 - i * .025
        with at(x, y, h, R.uniform(-9, 9)): box(0, 0, 0, w, w * .74, t, plain(f'bk{R.randrange(5)}', c[R.randrange(5)], .6), .002)
        h += t
    return h


def coffee(P, kind=0):
    if kind == 0:
        cyl(-.18, 0, .0, .46, .3, P['trav'], 64, .02); cyl(.42, -.22, 0, .3, .42, P['walnut'], 56, .02)
        h = books(P, -.24, .05, .3, 3); vase(P, .45, -.2, .42, .2); lathe(-.02, -.2, .3, [(0, .01), (.09, .01), (.13, .06), (.12, .06), (.085, .02), (0, .02)], P['brass'])
    else:
        box(0, 0, .28, 1.3, .7, .05, P['noir'], .008); [box(s * .42, 0, 0, .09, .5, .28, P['bronze'], .01) for s in (-1, 1)]
        books(P, -.32, .05, .33, 4); vase(P, .3, .05, .33, .24, 'ceramic'); ball(0, -.12, .37, .04, P['brass'])


def side(P, lamp=True, z=.5, mat='walnut'):
    cyl(0, 0, z - .03, .22, .03, P[mat], 48, .008); cyl(0, 0, .02, .025, z - .05, P['bronze'], 16); cyl(0, 0, 0, .15, .02, P['bronze'], 40, .005)
    if lamp: tablelamp(P, 0, 0, z)


def tablelamp(P, x, y, z, s=1, p=9):
    lathe(x, y, z, [(0, 0), (.07 * s, 0), (.09 * s, .06 * s), (.07 * s, .17 * s), (.018 * s, .22 * s), (.012 * s, .27 * s)], P['pot'], 32)
    lathe(x, y, z + .25 * s, [(.15 * s, 0), (.11 * s, .19 * s)], P['shade'], 40); point(x, y, z + .3 * s, p, WARM, .04)


def floorlamp(P, h=1.62, p=16):
    cyl(0, 0, 0, .15, .02, P['bronze'], 40, .005); tube([(0, 0, .02), (0, 0, h - .2)], .011, P['bronze'])
    lathe(0, 0, h - .28, [(.21, 0), (.17, .28)], P['shade'], 48); point(0, 0, h - .14, p, WARM, .06)


def arclamp(P, reach=1.5, h=2.1, p=18):
    box(0, 0, 0, .32, .32, .07, P['marble'], .01)
    tube([(0, 0, .06), (0, 0, 1.2)] + [(0 + reach * (1 - cos(t)), 0, 1.2 + (h - 1.2) * sin(t) * 1.0) for t in [k * pi / 2.6 / 8 for k in range(1, 9)]], .013, P['brass'])
    x = reach * (1 - cos(pi / 2.6)); z = 1.2 + (h - 1.2) * sin(pi / 2.6); lathe(x, 0, z - .2, [(.2, 0), (.17, .1), (.08, .19), (.02, .21)], P['brass'], 40); ball(x, 0, z - .14, .06, P['bulb']); point(x, 0, z - .23, p, WARM, .06)


def pendant(P, x, y, z, top, r=.13, kind=0, p=9):
    tube([(x, y, z + .1), (x, y, top)], .004, P['bronze'], 6)
    if kind == 0: ball(x, y, z, r, P['shade'])
    elif kind == 1: lathe(x, y, z - .1, [(r * 1.5, 0), (r * 1.3, .1), (r * .5, .2), (.02, .24)], P['brass'], 40); ball(x, y, z - .03, .045, P['bulb'])
    else: cyl(x, y, z - .16, .035, .32, P['brass'], 24, .004); cyl(x, y, z - .17, .028, .012, P['bulb'], 20)
    point(x, y, z - (r + .06 if kind == 0 else .16), p, WARM, .05)


def ringlamp(P, z, top, r=.55, p=26):
    for i, (q, dz) in enumerate(((r, 0), (r * .66, .22))):
        lathe(0, 0, z + dz, [(q, 0), (q + .025, 0), (q + .025, .05), (q, .05), (q, 0)], P['brass'], 80); lathe(0, 0, z + dz - .004, [(q + .002, 0), (q + .023, 0)], P['bulb'], 80)
        for a in (0, 2.1, 4.2): tube([(cos(a) * q, sin(a) * q, z + dz + .05), (cos(a) * .03, sin(a) * .03, top)], .003, P['bronze'], 5)
    point(0, 0, z - .1, p, SOFT, .3)


def table(P, L=2.2, W=1.0, top='walnut', seats=6, ch='taupe', rnd=False):
    if rnd:
        cyl(0, 0, .71, L / 2, .035, P[top], 80, .012); lathe(0, 0, 0, [(0, 0), (.36, 0), (.33, .04), (.12, .3), (.12, .5), (.3, .71)], P['trav'], 48); n = seats
        for i in range(n):
            a = 360 / n * i
            with at(cos(radians(a)) * (L / 2 + .12), sin(radians(a)) * (L / 2 + .12), 0, a - 90): chair(P, ch)
    else:
        box(0, 0, .71, L, W, .045, P[top], .012); [box(s * (L / 2 - .5), 0, 0, .12, W * .62, .71, P['bronze'], .02) for s in (-1, 1)]
        n = seats // 2
        for i in range(n):
            x = (i - (n - 1) / 2) * (L / n)
            with at(x, -W / 2 - .14, 0, 180): chair(P, ch)
            with at(x, W / 2 + .14, 0, 0): chair(P, ch)
    vase(P, 0, 0, .755, .28)


def cabinets(P, L=3.6, front='oakf', tall=1.3, top='calac', H=2.6, uppers=True):
    """Kitchen run along a wall: tall units on the left, base units and shelf on the right. Back plane at y=0."""
    f = P[front]; x0 = -L / 2; n = max(1, round(tall / .62)); w = tall / n if tall else 0
    if tall:
        box(x0 + tall / 2, -.29, 0, tall, .58, H, P['bronze'])
        for i in range(n):
            cx = x0 + w * (i + .5)
            if i == n - 1:
                for z, h in ((.1, .52), (1.72, H - 1.74)): box(cx, -.6, z, w - .006, .022, h, f, .002, grain=2)
                for z, h in ((.64, .56), (1.22, .48)):
                    box(cx, -.6, z, w - .008, .024, h, P['screen'], .004); box(cx, -.625, z + h - .07, w - .12, .02, .012, P['bronze'], .004)
            else: box(cx, -.6, .1, w - .006, .022, H - .12, f, .002, grain=2)
    b = L - tall; xb = x0 + tall + b / 2; k = max(1, round(b / .6)); w = b / k
    box(xb, -.28, 0, b, .56, .1, P['black']); box(xb, -.29, .1, b, .56, .76, P['bronze'])
    for i in range(k):
        cx = x0 + tall + w * (i + .5)
        box(cx, -.585, .1, w - .005, .022, .37, f, .002, grain=0); box(cx, -.585, .48, w - .005, .022, .34, f, .002, grain=0)
    box(xb, -.305, .87, b, .63, .03, P[top], .004); box(xb, -.012, .9, b, .02, .62, P[top])
    if uppers:
        box(xb, -.17, 1.52, b, .34, .035, f, .003); box(xb, -.17, 1.512, b - .1, .02, .008, P['led']); box(xb, -.18, 1.95, b, .36, H - 1.95, f, .003)
        for i in range(k - 1): box(x0 + tall + w * (i + 1), -.362, 1.95, .004, .004, H - 1.95, P['bronze'])
        for i in range(max(2, int(b / .32))):
            x = x0 + tall + .2 + i * .3
            if x > L / 2 - .15: break
            q = R.random()
            if q < .4: lathe(x, -.17, 1.555, [(0, 0), (.035, 0), (.045, .06), (.04, .13), (.037, .13), (.04, .06), (.03, .01), (0, .01)], P[R.choice(['ceramic', 'pot', 'trav'])], 24)
            elif q < .7: vase(P, x, -.17, 1.555, .16, 'ceramic', False)
            else: books(P, x, -.17, 1.555, 2)
    box(xb + b * .22, -.32, .902, .58, .5, .006, P['screen'], .002)
    sx = xb - b * .22; box(sx, -.32, .895, .5, .4, .008, P['bronze'], .002); tube([(sx, -.08, .9), (sx, -.08, 1.2), (sx, -.1, 1.27), (sx, -.17, 1.3), (sx, -.25, 1.27), (sx, -.27, 1.18)], .012, P['brass'])


def island(P, L=2.6, W=1.0, top='calac', body='walnut', stools=3, seat='taupe', hang=2.95, pk=0):
    box(0, .1, 0, L - .12, W - .32, .87, P[body], .003, grain=2); t = P[top]
    box(0, 0, .87, L, W, .04, t, .005); [box(s * (L / 2 - .02), 0, 0, .04, W, .87, t, .003) for s in (-1, 1)]
    box(0, -.055, .855, L - .14, .015, .01, P['led'])
    for i in range(stools):
        with at((i - (stools - 1) / 2) * .68, -W / 2 - .1, 0, 180): stool(P, seat)
    lathe(-L * .22, .08, .91, [(0, .02), (.1, .02), (.17, .09), (.16, .09), (.09, .03), (0, .03)], P['walnut'])
    for i in range(5): ball(-L * .22 + cos(i * 1.26) * .07, .08 + sin(i * 1.26) * .07, .985, .038, plain('fruit', '#c9762b', .45))
    vase(P, L * .3, .1, .91, .26, 'ceramic')
    if hang:
        n = max(2, stools)
        for i in range(n): pendant(P, (i - (n - 1) / 2) * L / (n + .4), 0, 1.78, hang, .11, pk, 8)


def bed(P, w=1.8, head='taupe', acc='terra', hw=None, panel=None):
    l = 2.1; hw = hw or w + .3
    soft(0, 0, .08, w + .1, l + .06, .22, .05, P[head]); box(0, 0, 0, w - .2, l - .2, .09, P['black']); soft(0, 0, .28, w, l, .24, .07, P['bed'], .01)
    with at(0, -.28, .545): cloth(w + .06, l - .56, .26, P['bed'], .014, ends=(1, 0), seed=R.random() * 9, thick=.035)
    with at(0, -.66, .604): cloth(w + .13, .62, .3, P[acc], .012, 46, 20, (0, 0), R.random() * 9, .016)
    with at(0, .5, .57): cloth(w + .08, .3, .2, P['bed'], .008, 40, 10, (0, 0), 3, .05)
    for s in (-1, 1):
        for i in (0, 1):
            with at(s * w * .245, .86 - i * .2, .72 - i * .02, 0):
                _stack[-1] = _stack[-1] @ Matrix.Rotation(radians(52 - 6 * i), 4, 'X'); pillow(w * .42, .5, .18, P['bed'])
    for s, c in ((-1, acc), (1, head)):
        with at(s * .24, .47, .72, s * 5):
            _stack[-1] = _stack[-1] @ Matrix.Rotation(radians(56), 4, 'X'); pillow(.46, .44, .15, P[c])
    n = round(hw / .22)
    for i in range(n): soft(-hw / 2 + hw / n * (i + .5), l / 2 + .08, .1, hw / n - .004, .1, 1.1, .035, P[head])


def nightstand(P, lamp=True):
    box(0, 0, .14, .5, .4, .34, P['walnut'], .008, grain=0); box(0, -.203, .305, .46, .004, .004, P['brass']); box(0, 0, 0, .4, .3, .14, P['bronze'])
    if lamp: tablelamp(P, .06, .03, .48)
    books(P, -.13, -.02, .48, 2)


def wardrobe(P, w=2.4, h=2.6, front='oakf', openm=False, d=.6):
    n = max(2, round(w / .6)); k = w / n
    box(0, -d / 2 + .01, 0, w, d - .03, h, P['bronze'])
    for i in range(n):
        cx = -w / 2 + k * (i + .5); glassd = openm and i in (n // 2, n // 2 - 1)
        if glassd:
            box(cx, -d, .06, k - .01, .02, h - .08, P['mirror'])
        else: box(cx, -d, .06, k - .006, .022, h - .08, P[front], .002, grain=2)
        box(cx + (k / 2 - .05) * (1 if i % 2 == 0 else -1), -d - .02, .95, .012, .02, .5, P['brass'], .003)


def tvwall(P, w=3.4, h=2.75, tv=1.7, mat='walnut', stonem='trav'):
    k = int(w / .06); bm = bmesh.new()
    box(0, -.012, 0, w, .024, h, P[mat], grain=2)
    for i in range(k):
        x = -w / 2 + w / k * (i + .5)
        if abs(x) > tv / 2 + .22: box(x, -.04, 0, .032, .034, h, P[mat], .003, 1, grain=2)
    bm.free(); box(0, -.045, 0, tv + .4, .06, h, P[stonem], .004)
    box(0, -.092, 1.0, tv, .035, tv * .565, P['screen'], .006); box(0, -.26, .3, w * .94, .4, .22, P[mat], .006, grain=0); box(0, -.24, .29, w * .9, .02, .008, P['led'])
    vase(P, w * .36, -.26, .52, .26, 'pot'); books(P, -w * .34, -.26, .52, 4); [box(s * (tv / 2 + .2), -.03, 0, .012, .03, h, P['led']) for s in (-1, 1)]


def shelves(P, w=1.6, h=2.6, n=6, mat='walnut', d=.32):
    for s in (-1, 1): box(s * w / 2, -d / 2, 0, .03, d, h, P[mat], .002, grain=2)
    box(0, -.01, 0, w, .02, h, P[mat], grain=2)
    for i in range(n + 1):
        z = i * (h - .03) / n; box(0, -d / 2, z, w, d, .028, P[mat], .002)
        if i < n:
            box(0, -.035, z + (h - .03) / n - .012, w - .06, .012, .008, P['led']); x = -w / 2 + .1
            while x < w / 2 - .14:
                q = R.random()
                if q < .55:
                    for _ in range(R.randrange(4, 9)):
                        t = R.uniform(.018, .036); hh = R.uniform(.19, .28)
                        if x + t > w / 2 - .05: break
                        box(x + t / 2, -.15, z + .028, t, .18, hh, plain(f'bk{R.randrange(5)}', '#777777', .6), .001, 1); x += t + .001
                    x += .05
                elif q < .75: vase(P, x + .06, -.16, z + .028, .2, R.choice(['pot', 'ceramic', 'brass']), False); x += .2
                else: x += .16


def frame(P, w, h, i=0, z=1.55):
    box(0, -.02, z - h / 2, w, .035, h, P['walnut'], .003); box(0, -.039, z - h / 2 + .02, w - .04, .004, h - .04, P['white']); box(0, -.042, z - h / 2 + .09, w - .18, .004, h - .18, art(i))


def plant(P, h=1.6, kind='ficus', pot=.2):
    lathe(0, 0, 0, [(0, 0), (pot * .78, 0), (pot, .04), (pot * 1.05, pot * 1.9), (pot * .95, pot * 1.9), (pot * .92, pot * 1.7), (0, pot * 1.7)], P['pot'], 40)
    it = []; b = pot * 1.7
    if kind == 'ficus':
        for s in range(3):
            a = s * 2.1 + .4; tp = Vector((cos(a) * .22, sin(a) * .22, h * (1 - s * .13))); q = [Vector((cos(a) * .03, sin(a) * .03, b)), Vector((cos(a) * .09, sin(a) * .09, h * .5)), tp]; tube(q, [.014, .011, .006], P['bark'], 8)
            for i in range(20):
                t = i / 19; o = q[1].lerp(q[2], t); an = i * 2.4 + s; it.append((o, (cos(an), sin(an), .55 - .3 * (1 - t)), R.uniform(.8, 1.15) * (1.1 - .4 * t)))
        leaves(it, P['leaf'], .27, .17, .32, 6)
    elif kind == 'olive':
        tube([(0, 0, b), (.03, .02, h * .4), (-.02, .01, h * .62)], [.026, .022, .016], P['bark'], 10)
        for i in range(16):
            a = i * 2.4; e = R.uniform(.35, 1.1); o = Vector((-.02, .01, h * (.5 + .12 * R.random()))); d = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e))) * h * .4; tube([o, o + d * .5 + Vector((0, 0, .03)), o + d], [.009, .006, .003], P['bark'], 6)
            for k in range(60):
                t = R.uniform(.25, 1.03); an = R.random() * 6.3; it.append((o + d * t, (cos(an), sin(an), R.uniform(-.1, .8)), R.uniform(.7, 1.2)))
        leaves(it, P['olive'], .1, .03, .1, 2)
    else:
        for i in range(24):
            a = i * 2.4; it.append(((cos(a) * .03, sin(a) * .03, b), (cos(a) * R.uniform(.2, .75), sin(a) * R.uniform(.2, .75), 1.4), R.uniform(.7, 1.1)))
        leaves(it, P['leaf'], h - b, .07, .35, 8)


def vanity(P, w=1.4, top='calac', body='walnut', sinks=1, mh=1.05):
    box(0, -.25, .42, w, .48, .4, P[body], .005, grain=0); box(0, -.494, .62, w - .01, .004, .005, P['bronze']); box(0, -.255, .82, w + .01, .51, .035, P[top], .004)
    for i in range(sinks):
        x = (i - (sinks - 1) / 2) * w / sinks
        lathe(x, -.27, .855, [(0, .012), (.14, .02), (.19, .07), (.2, .125), (.192, .125), (.175, .06), (.13, .012), (0, .004)][::-1], P['ceramic'], 48); tube([(x, -.06, .855), (x, -.06, 1.12), (x, -.1, 1.15), (x, -.2, 1.13)], .011, P['brass'])
    box(0, -.012, 1.1, w - .06, .012, mh + .06, P['led']); box(0, -.028, 1.12, w - .1, .02, mh + .02, P['mirror'], .003); lathe(w / 2 - .14, -.2, .855, [(0, 0), (.032, 0), (.032, .13), (.012, .15), (.012, .18)], P['bronze'], 20)
    for s in (-1, 1): box(s * (w / 2 + .1), -.05, 1.4, .05, .06, .42, P['shade'], .02)
    point(0, -.35, 1.9, 7, SOFT, .12)
    for i in range(3): cyl(-w * .2, -.25, .22 + i * .055, .12, .05, P['bed'], 24, .022)


def tub(P):
    lathe(0, 0, 0, [(0, 0), (.5, 0), (.56, .06), (.62, .35), (.66, .58), (.64, .595), (.61, .58), (.57, .3), (.46, .1), (0, .08)], P['ceramic'], 72, 1.32, .62)
    lathe(0, 0, .47, [(0, 0), (.595, 0)], plain('bathw', '#a9c2c0', .03, coat=1), 60, 1.3, .6)
    tube([(-.0, .52, 0), (0, .52, .95), (0, .48, 1.0), (0, .28, .98)], .014, P['brass'])


def wc(P):
    soft(0, -.32, .12, .36, .52, .28, .13, P['ceramic']); soft(0, -.32, .4, .37, .54, .035, .016, P['ceramic']); box(0, -.05, 0, .62, .1, 1.15, P['trav'], .004); box(0, -.103, .98, .24, .006, .15, P['brass'], .002)


def shower(P, w=1.2, d=1.0):
    """Back wall at y=0, glass on the front and the left."""
    box(0, -d / 2, .003, w, d, .012, P['trav']); box(0, -.06, .013, w * .7, .06, .004, P['bronze'])
    box(-w / 2, -d / 2, .015, .01, d, 2.1, P['shower']); box(-w / 2 + .012 + w * .26, -d, .015, w * .5, .01, 2.1, P['shower']); box(0, -d, 2.115, w, .016, .02, P['bronze'])
    tube([(0, -.02, 1.0), (0, -.06, 1.0), (0, -.06, 2.2), (0, -.32, 2.22)], .01, P['brass']); cyl(0, -.32, 2.18, .13, .012, P['brass'], 40, .003); box(0, -.03, 1.0, .3, .05, .05, P['brass'], .01)


def desk(P, w=1.5):
    box(0, 0, .72, w, .62, .035, P['walnut'], .006); [box(s * (w / 2 - .05), 0, 0, .04, .56, .72, P['bronze'], .004) for s in (-1, 1)]
    box(.05, .08, .757, .34, .24, .012, P['chrome'], .004)
    with at(.05, .2, .765): _stack[-1] = _stack[-1] @ Matrix.Rotation(radians(-14), 4, 'X'); box(0, 0, 0, .34, .008, .23, P['screen'], .003)
    tablelamp(P, -w / 2 + .2, .12, .755, .9, 7)
    with at(.05, -.42, 0, 180): chair(P, 'leather')


def slatwall(P, w, h, mat='walnut', pitch=.06):
    box(0, -.01, 0, w, .02, h, P['black']); n = int(w / pitch)
    for i in range(n): box(-w / 2 + w / n * (i + .5), -.035, 0, .034, .034, h, P[mat], .003, 1, grain=2)


def lounger(P, mat='cream'):
    for s in (-1, 1): box(s * .32, 0, .24, .05, 1.95, .05, P['walnut'], .008)
    for s in (-1, 1):
        for y in (-.85, .85): box(s * .32, y, 0, .05, .05, .24, P['walnut'], .006)
    soft(0, -.32, .29, .66, 1.28, .1, .04, P[mat])
    with at(0, .32, .33): _stack[-1] = _stack[-1] @ Matrix.Rotation(radians(34), 4, 'X'); soft(0, .36, 0, .66, .74, .1, .04, P[mat]); pillow(.1, .1, .02, P[mat]); soft(0, .56, .09, .5, .22, .09, .04, P['taupe'])


def treadmill(P):
    box(0, 0, .02, .8, 1.8, .16, P['black'], .03); box(0, -.05, .181, .52, 1.55, .006, plain('belt', '#262629', .8))
    for s in (-1, 1): tube([(s * .37, .7, .15), (s * .37, .84, 1.2), (s * .34, .4, 1.12)], .025, P['chrome'])
    box(0, .8, 1.2, .78, .06, .42, P['screen'], .02); box(0, .765, 1.24, .6, .004, .32, glow('ui', (.35, .7, .9), 1.6))


def dumbbells(P, w=2):
    for z in (.3, .62, .94):
        box(0, 0, z, w, .34, .03, P['black'], .004)
        for i in range(int(w / .27)):
            x = -w / 2 + .16 + i * .27; r = .055 + z * .02
            tube([(x, -.09, z + .09), (x, .09, z + .09)], .014, P['chrome'])
            for s in (-1, 1): tube([(x, s * .07, z + .09), (x, s * .16, z + .09)], r, P['black'], 14)
    [box(s * w / 2, 0, 0, .05, .36, 1.05, P['bronze'], .006) for s in (-1, 1)]
