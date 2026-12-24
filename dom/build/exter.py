"""Exterior of the Ambra house: build, light bake and export for the web scene.
python exter.py preview | bake <GROUP> | export"""
import sys, os, json, time
import numpy as np, cv2
from lib import *; import lib, apts
from apts import P, wall
from sky import fbm
OUT = os.environ.get('OUT', '.')
LV = [.3, 4.3, 7.8, 11.3, 14.8]; ROOF = 18.25
GLOWS = []; WATER = []

# ------------------------------------------------------------------ tile textures (shared with the web page)


def tex_all():
    N = 1024; g = np.arange(N) / N; X, Y = np.meshgrid(g, g)
    def per(x, y, fx, fy, o, s):   # periodic fbm by blending
        a = fbm(x * fx, y * fy, o, s); b = fbm((x - 1) * fx, y * fy, o, s); c = fbm(x * fx, (y - 1) * fy, o, s); d = fbm((x - 1) * fx, (y - 1) * fy, o, s)
        w = np.clip((x - .75) * 4, 0, 1); v = np.clip((y - .75) * 4, 0, 1); return (a * (1 - w) + b * w) * (1 - v) + (c * (1 - w) + d * w) * v
    def mix(t, *cs):
        cs = [np.array(lib._hex(c)[:3]) for c in cs]; t = np.clip(t, 0, 1)[..., None] * (len(cs) - 1); i = np.minimum(t.astype(int), len(cs) - 2); cs = np.array(cs); return cs[i[..., 0]] * (1 - (t - i)) + cs[i[..., 0] + 1] * (t - i)
    def out(n, c): cv2.imwrite(f'{OUT}/tx_{n}.jpg', (np.clip(np.where(c < .0031, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055), 0, 1) * 255)[..., ::-1], [1, 86])
    b = per(X, Y, 5, 46, 6, 3); f = per(X, Y, 40, 150, 4, 5); pit = (per(X, Y, 60, 170, 3, 8) > .68) * .3
    t = np.clip((b - .5) * 1.5 + .55 + (f - .5) * .35, 0, 1); c = mix(t, '#b89c78', '#d8c5a7', '#e6d8c0') * (1 - pit)[..., None]
    j = ((Y * 4 % 1) < .008) | (((X * 2 + (np.floor(Y * 4) % 2) * .5) % 1) < .004); c[j] *= .55; out('trav', c)
    c = mix(np.clip((per(X, Y, 9, 9, 6, 11) - .5) * 1.3 + .5, 0, 1), '#b7ab99', '#cfc4b2', '#ddd3c3') * (1 - .1 * np.random.RandomState(1).rand(N, N))[..., None]
    j = ((Y * 3 % 1) < .012) | (((X * 1.5 + (np.floor(Y * 3) % 2) * .5) % 1) < .006); c[j] *= .5; out('pave', c)
    r = np.floor(Y * 12); q = np.random.RandomState(4).rand(12)[r.astype(int) % 12]; gr = per(X, Y + q, 3, 90, 5, 6)
    c = mix(np.clip((gr - .5) * 1.5 + .35 + q * .35, 0, 1), '#5b3f29', '#8d6643', '#b18a60'); c[(Y * 12 % 1) < .06] *= .2; out('deck', c)
    a = per(X, Y, 90, 90, 4, 7); d = per(X, Y, 5, 5, 4, 9); out('grass', mix(np.clip(a * .9 + (d - .5) * .7, 0, 1), '#1d2a12', '#3c5222', '#5d7433'))
    a = per(X, Y, 14, 30, 6, 12); out('sand', mix(np.clip((a - .5) * 1.4 + .5, 0, 1), '#a88b68', '#c9ae88', '#dbc4a0'))
    c = mix(per(X, Y, 6, 6, 3, 2), '#0f6f7d', '#2b9aa0', '#58bcb8'); j = ((X * 32 % 1) < .08) | ((Y * 32 % 1) < .08); c[j] = c[j] * .6 + .16; out('mosaic', c)
    h = cv2.GaussianBlur(np.tile(per(X, Y, 7, 7, 3, 21) + .35 * per(X, Y, 19, 19, 2, 22), (3, 3)), (0, 0), 5)[N:2 * N, N:2 * N]; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 60; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 60; n = np.stack([-gx, gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); cv2.imwrite(f'{OUT}/tx_waves.jpg', ((n * .5 + .5) * 255)[..., ::-1], [1, 88])


def xm(name, img, size, rough=.6, tint=(1, 1, 1)):
    """Image material; UVs are metres, one tile covers `size` metres."""
    m, n, l, b = lib._new(name); t = n.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{OUT}/tx_{img}.jpg', check_existing=True)
    l.new(lib._uv(n, l, 1 / size[0], 1 / size[1]), t.inputs[0]); l.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    m['tex'] = img; m['sx'], m['sy'] = size; m['rough'] = rough; P[name] = m; lib._m[name] = m; return m


def rrect(x0, y0, x1, y1, r, n=10):
    """Rounded rectangle, counter-clockwise from the front-left; r = (front, rear) radii."""
    p = []
    for cx, cy, a, q in ((x1 - r[0], y0 + r[0], -90, r[0]), (x1 - r[1], y1 - r[1], 0, r[1]), (x0 + r[1], y1 - r[1], 90, r[1]), (x0 + r[0], y0 + r[0], 180, r[0])):
        p += [(cx + cos(radians(a + 90 * i / n)) * q, cy + sin(radians(a + 90 * i / n)) * q) for i in range(n + 1)]
    return p


def slab(pts, z, h, top, edge=None, under=None, ch=.03):
    n = len(pts)
    for mat, kind in ((top, 't'), (edge or top, 'e'), (under or top, 'u')):
        bm = bmesh.new()
        if kind == 'e':
            c = Vector((sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n)); R0 = []
            for zz, k in ((z, .02), (z + .02, 0), (z + h - ch, 0), (z + h, ch)): R0.append([bm.verts.new((p[0] + (-k if p[0] > c.x else k), p[1] + (-k if p[1] > c.y else k), zz)) for p in pts])
            for a, b in zip(R0, R0[1:]):
                for i in range(n): bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
        else:
            f = bm.faces.new([bm.verts.new((p[0], p[1], z + (h if kind == 't' else 0))) for p in pts])
            if kind == 'u': f.normal_flip()
        emit(bm, P[mat], kind == 'e', 0, 'slab', 35, 'world')


def ribbon(path, z0, z1, t, mat, name='o'):
    bm = bmesh.new(); L = 0; lay = bm.loops.layers.uv.new('UVMap'); V = []; pl = [Vector((p[0], p[1], 0)) for p in path]
    for i, p in enumerate(pl):
        d = (pl[min(i + 1, len(pl) - 1)] - pl[max(0, i - 1)]).normalized(); q = Vector((-d.y, d.x, 0)) * t / 2; L += (p - pl[i - 1]).length if i else 0
        V.append(([bm.verts.new((p + s * q) + Vector((0, 0, z))) for s, z in ((-1, z0), (1, z0), (1, z1), (-1, z1))], L))
    for (a, la), (b, lb) in zip(V, V[1:]):
        for k in range(4):
            f = bm.faces.new([a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]])
            for lp, u, w in zip(f.loops, (la, lb, lb, la), (0, 0, 1, 1)): lp[lay].uv = (u, w)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return emit(bm, P[mat], True, 0, name, 40, False)


def spot(x, y, z, p, c=WARM, tilt=0, az=0, size=70, blend=.9, r=.05):
    d = bpy.data.lights.new('s', 'SPOT'); d.energy = p; d.color = c; d.spot_size = radians(size); d.spot_blend = blend; d.shadow_soft_size = r
    o = bpy.data.objects.new('s', d); o.location = wpos(x, y, z); o.rotation_euler = (radians(tilt), 0, radians(az)); lib._col[0].objects.link(o)


def g(x, y, z, s=1.0, k=0): q = wpos(x, y, z); GLOWS.append([round(q.x, 2), round(q.y, 2), round(q.z, 2), s, k])


def elev(name, a, b, z, mirror=False):
    """Emissive plane with a rendered view into the rooms, standing just behind the glass."""
    key = 'el_' + name
    if key not in P:
        m, n, l, bs = lib._new(key); n.remove(bs); e = n.new('ShaderNodeEmission'); t = n.new('ShaderNodeTexImage'); f = f'{OUT}/{key}.jpg'
        if os.path.exists(f): t.image = bpy.data.images.load(f); l.new(t.outputs[0], e.inputs[0])
        else: e.inputs[0].default_value = (1, .55, .25, 1)
        e.inputs[1].default_value = 5.5; l.new(e.outputs[0], next(x for x in n if x.type == 'OUTPUT_MATERIAL').inputs[0]); m['elev'] = name; P[key] = m
    bm = bmesh.new(); lay = bm.loops.layers.uv.new('UVMap'); f = bm.faces.new([bm.verts.new(v) for v in ((*a, z), (*b, z), (*b, z + 2.95), (*a, z + 2.95))])
    for lp, uv in zip(f.loops, (((1, 0), (0, 0), (0, 1), (1, 1)) if mirror else ((0, 0), (1, 0), (1, 1), (0, 1)))): lp[lay].uv = uv
    emit(bm, P[key], False, 0, 'ELEV', None, False)


def palm(x, y, h=8, s=0):
    rs = random.Random(s); lean = (rs.uniform(-.6, .6), rs.uniform(-.6, .6)); pts = [(x + lean[0] * t * t, y + lean[1] * t * t, h * t) for t in [i / 9 for i in range(10)]]
    tube(pts, [.2 - .06 * (i / 9) + (.05 if i == 0 else 0) for i in range(10)], P['bark'], 9); top = Vector(pts[-1]); bm = bmesh.new()
    for i in range(20):
        a = i * 2.4 + s; el = 1.15 - 1.5 * (i / 20); L = rs.uniform(2.5, 3.2); d = Vector((cos(a) * cos(el), sin(a) * cos(el), sin(el))); sd = Vector((-sin(a), cos(a), 0)); pv = None
        for k in range(20):
            t = k / 19; c = top + d * L * t + Vector((0, 0, -1.5 * t * t * (1.1 - .3 * el))); tg = (d * L + Vector((0, 0, -3 * t))).normalized()
            if k > 2:
                l_ = .75 * sin(pi * min(1, t * .86 + .12)) ** .7
                for sg in (-1, 1):
                    q = (sd * sg * .9 + tg * .75 + Vector((0, 0, -.35 - .5 * t))).normalized() * l_; w = tg * .046
                    bm.faces.new([bm.verts.new(v) for v in (c - w, c + w, c + q + w * .2, c + q - w * .2)][:4])
    emit(bm, P['leaf'], False)


def tree(x, y, h=4.5, s=0, mat='olive', dens=1100, lf=.17):
    rs = random.Random(s + 50); fork = Vector((x + rs.uniform(-.2, .2), y + rs.uniform(-.2, .2), h * .34)); tube([(x, y, 0), (x + .06, y, h * .16), fork], [.17, .13, .11], P['bark'], 8); bm = bmesh.new(); C = []
    for i in range(9):
        a = i * 2.4 + s; e = rs.uniform(.35, 1.3); d = Vector((cos(a) * cos(e), sin(a) * cos(e), sin(e))) * h * rs.uniform(.36, .56); tube([fork, fork + d * .5 + Vector((0, 0, .1)), fork + d], [.075, .045, .015], P['bark'], 5); C.append((fork + d, h * rs.uniform(.15, .21))); C.append((fork + d * .6, h * .13))
    for i in range(dens):
        c, r = C[i % len(C)]; q = Vector((rs.gauss(0, 1), rs.gauss(0, 1), rs.gauss(0, 1))).normalized(); o = c + q * r * rs.uniform(.55, 1.12); d = Vector((rs.gauss(0, 1), rs.gauss(0, 1), rs.gauss(0, .6))).normalized() + q * .6; d = d.normalized() * lf * rs.uniform(.7, 1.3); w = d.cross(q).normalized() * lf * .26
        bm.faces.new([bm.verts.new(v) for v in (o, o + d * .5 + w, o + d, o + d * .5 - w)])
    emit(bm, P[mat], False)


def bush(x, y, z=0, r=.5, n=130, mat='leaf', s=0, flat=1):
    rs = random.Random(s + 9); bm = bmesh.new()
    for i in range(n):
        q = Vector((rs.gauss(0, 1), rs.gauss(0, 1), abs(rs.gauss(0, 1)))).normalized(); o = Vector((x, y, z)) + Vector((q.x * r, q.y * r, q.z * r * flat)) * rs.uniform(.55, 1); d = (q + Vector((rs.uniform(-.6, .6), rs.uniform(-.6, .6), rs.uniform(-.2, .7)))).normalized() * .16; w = d.cross(q); w = (w.normalized() if w.length > .001 else Vector((1, 0, 0))) * .045
        bm.faces.new([bm.verts.new(v) for v in (o, o + d * .5 + w, o + d, o + d * .5 - w)])
    emit(bm, P[mat], False)


def hedge(x0, y0, x1, y1, h=.9, w=.7, s=0):
    L = math.hypot(x1 - x0, y1 - y0); n = int(L / .55)
    for i in range(n + 1): t = i / max(1, n); bush(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h * .28, w * .72, 64, 'leaf', s + i, h / w * .82)


def parasol(x, y):
    tube([(x, y, 0), (x, y, 2.5)], .03, P['bronze'], 8); lathe(x, y, 2.15, [(1.55, 0), (.8, .27), (.05, .46), (0, .46)], P['canvas'], 8); cyl(x, y, 0, .3, .07, P['whitex'], 24)


def slounger(x, y):
    with at(x, y):
        box(0, -.25, .16, .72, 1.95, .1, P['oakf'], .015, 1, grain=1); [box(s * .28, t, 0, .06, .06, .16, P['bronze']) for s in (-1, 1) for t in (-1.0, .5)]
        soft(0, -.45, .26, .68, 1.35, .12, .05, P['canvas'], 0, 1)
        with at(0, .2, .28): lib._stack[-1] = lib._stack[-1] @ Matrix.Rotation(radians(38), 4, 'X'); soft(0, .36, 0, .68, .78, .12, .05, P['canvas'], 0, 2); soft(0, .55, .11, .5, .22, .09, .04, P['terracl'], 0, 3)


def bollard(x, y): box(x, y, 0, .09, .09, .55, P['bronze']); box(x, y, .47, .095, .095, .05, P['bulbx']); point(x, y, .72, 42, WARM, .08); g(x, y, .5, .55)


def pot(x, y, z, r=.3, h=.6, s=0, kind='olive', th=1.7):
    lathe(x, y, z, [(0, 0), (r * .75, 0), (r, .05), (r * 1.05, h), (r * .92, h), (r * .9, h - .06), (0, h - .06)], P['whitex'], 20)
    if kind == 'olive':
        with at(x, y, z + h - .06): tree(0, 0, th, s, 'olive', 700, .17)
    else: bush(x, y, z + h - .1, r * 1.7, 150, 'leaf', s)


def setup():
    reset(); apts.prep(); P['deck2'] = None; tex = xm
    tex('travx', 'trav', (4, 4), .55); tex('pavex', 'pave', (4, 4), .5); tex('deckx', 'deck', (3, 1.7), .5); tex('grassx', 'grass', (5, 5), .95); tex('sandx', 'sand', (14, 14), .95); tex('mosx', 'mosaic', (1.6, 1.6), .2); tex('soffx', 'deck', (3, 1.7), .5)
    for n, c, r, m in (('whitex', '#e8dfd1', .6, 0), ('bronzex', '#4a3626', .4, .85), ('canvas', '#e9dfcd', .9, 0), ('terracl', '#a9552f', .9, 0), ('road', '#24231f', .9, 0), ('roofx', '#8f877b', .9, 0), ('darkx', '#15130f', .9, 0)): P[n] = plain(n, c, r, m)
    P['bronze'] = P['bronzex']; P['bulbx'] = glow('bulbx', (1, .66, .34), 14); P['ledx'] = glow('ledx', (1, .64, .34), 9); P['fire'] = glow('fire', (1, .36, .08), 14)


def facade(z, x0, y0, x1, y1, S, N, W, E, top=3.0, head=2.75, mat='travx'):
    """Four outer walls with the same openings as the rooms behind them."""
    apts_H = apts.H; apts.H = top; kw = dict(t=.36, mat=mat, h=top, base=False); P['cap'] = P['whitex']
    with at(0, 0, z):
        g_ = lambda L: [(a, b, 0, head, 'g') for a, b in L]
        wall(x0, y0, x1, y0, holes=g_(S), **kw); wall(x0, y1, x1, y1, holes=g_(N), **kw); wall(x0, y0, x0, y1, holes=g_(W), **kw); wall(x1, y0, x1, y1, holes=g_(E), **kw)
    apts.H = apts_H


def building():
    coll('BLD')
    S = [(.35, 9.65), (10.35, 14.3), (14.95, 17.65), (18.35, 25.9), (26.5, 29.2)]; N = [(1.3, 2.55), (4.4, 7.1), (10.8, 12.6), (19, 20.6), (22.1, 25.8), (26.6, 29.1)]; W = [(.5, 5), (6.3, 9.1), (10.6, 12.5)]; E = [(8, 9.2)]
    slab(rrect(-15.4, -9.6, 16.9, 7.6, (2.4, .6)), 0, .3, 'pavex', 'whitex', None)
    for i in range(3): slab(rrect(-3 - i * .4, -10.4 - i * .4, 3 + i * .4, -9, (.3, .05), 3), 0, .3 - .1 * (i + 1) + .001 * i, 'pavex', 'whitex')
    facade(LV[0], -14, -6.5, 15.5, 6.5, [(.35, 9.65), (10.4, 17.6), (18.35, 29.15)], [(.6, 5), (10.8, 12.6), (25, 29)], [(.5, 6), (7.4, 12.4)], [(.5, 5.8), (7, 12.4)], 3.6)
    for z in LV[1:4]:
        facade(z, -14, -6.5, 15.5, 6.5, S, N, W, E, 3.1)
        o = rrect(-15.0, -8.7, 16.5, 7.05, (2.3, .5)); slab(o, z - .44, .43, 'deckx', 'whitex', 'soffx')
        arc_ = rrect(-14.9, -8.6, 16.4, 7.0, (2.2, .5)); pth = [(-14.9, -6.0)] + arc_[33:44] + arc_[:11] + [(16.4, -6.0)]
        ribbon(pth, z + .02, z + 1.05, .016, 'glass', 'GLASS'); ribbon(pth, z + 1.05, z + 1.085, .045, 'bronzex')
    z = LV[4]; slab(rrect(-15.0, -9.1, 16.5, 7.05, (2.3, .5)), z - .44, .43, 'deckx', 'whitex', 'soffx')
    pth = [(-14.8, 6.8)] + rrect(-14.8, -8.9, 16.3, 7.0, (2.2, .5))[33:44] + rrect(-14.8, -8.9, 16.3, 7.0, (2.2, .5))[:11] + [(16.3, 6.8)]
    ribbon(pth, z + .02, z + 1.05, .016, 'glass', 'GLASS'); ribbon(pth, z + 1.05, z + 1.085, .045, 'bronzex')
    s5 = [(.35, 3.9), (4.5, 11.3)]; facade(z, -12, -4.5, 12, 6.5, s5 + [(24 - b, 24 - a) for a, b in s5], [(.5, 3.9), (5.6, 7), (8.8, 10.6), (17, 18.4), (20.1, 23.5)], [(.5, 4.4), (5.6, 7.1), (8.2, 10.4)], [(.5, 4.4), (5.6, 7.1), (8.2, 10.4)], 3.1)
    slab(rrect(-13.4, -7.2, 13.4, 7.3, (2.6, .8)), ROOF - .36, .34, 'roofx', 'whitex', 'soffx')
    box(0, 4, ROOF, 6, 3.4, 1.5, P['whitex'], .02); box(-7, 2.5, ROOF, 5, 4.5, .25, P['darkx']); box(7, 2.5, ROOF, 5, 4.5, .25, P['darkx'])
    # bronze fins on the flanks and between the balconies
    for z in LV[1:4]:
        for v in [2.6, 2.95, 3.3, 3.65, 4.0, 4.35, 4.7, 5.05, -6.2, -5.85, -5.5, -.4, -.05, .3, .65]: box(15.86, v - 1.0, z, .28, .06, 3.05, P['bronzex'])
        for v in (-1.2, -.85, -.5, 2.95, 3.3, 3.65): box(-14.36, v, z, .28, .06, 3.05, P['bronzex'])
        for x in (-4.05, 4.05): box(x, -7.6, z, .14, 1.9, 3.05, P['travx'])
        for x in (-10, -7.5, -5, -2, 1.5, 6, 8.5, 11, 13): lathe(x, -7.6, z + 3.04, [(.05, .02), (.05, 0), (.08, 0), (.08, .02)], P['bronzex'], 12); down(x, -7.6, z + 3.03, 17, WARM, .04, 120); g(x, -7.6, z + 3.02, .5)
    for x in (-11.5, -8.5, -5.5, -2, 2, 5.5, 8.5, 11.5, 14): down(x, -7.6, LV[1] - .46, 60, WARM, .05, 120); g(x, -7.6, LV[1] - .47, .6)
    for x in range(-11, 12, 2): down(x, -5.9, ROOF - .38, 17, WARM, .04, 120); g(x, -5.9, ROOF - .39, .5)
    for z in LV[1:]: box(.75, -8.72 if z < 14 else -9.12, z - .455, 26, .02, .012, P['ledx'])
    # stone uplights on the flanks
    for y in (-5.4, -1, 2.7, 5.6):
        spot(-14.75, y, .35, 380, WARM, 176, 90, 50); spot(16.35, y, .35, 380, WARM, 176, -90, 50); g(-14.75, y, .35, .5); g(16.35, y, .35, .5)
    for i, z in enumerate(LV):
        t = ('gnd', 'typ', 'typ', 'typ', 'top')[i]; d = .75
        if t != 'top': elev(t + 'S', (-14, -6.5 + d), (15.5, -6.5 + d), z); elev(t + 'N', (15.5, 6.5 - d), (-14, 6.5 - d), z); elev(t + 'W', (-14 + d, 6.5), (-14 + d, -6.5), z); elev(t + 'E', (15.5 - d, -6.5), (15.5 - d, 6.5), z)
        else: elev('topS', (-12, -4.5 + d), (12, -4.5 + d), z); elev('topN', (12, 6.5 - d), (-12, 6.5 - d), z); elev('topW', (-12 + d, 6.5), (-12 + d, -4.5), z); elev('topW', (12 - d, -4.5), (12 - d, 6.5), z, True)
        x0, x1, y0, y1 = (-14, 15.5, -6.5, 6.5) if t != 'top' else (-12, 12, -4.5, 6.5)
        for zz, m in ((z + .004, 'fl_in'), (z + 2.93, 'cl_in')):
            P.setdefault(m, plain(m, '#b08a5e' if m == 'fl_in' else '#d9c7ab', .8)); [box(cx, cy, zz, sx, sy, .01, P[m]) for cx, cy, sx, sy in (((x0 + x1) / 2, y0 + .45, x1 - x0 - .4, .7), ((x0 + x1) / 2, y1 - .45, x1 - x0 - .4, .7), (x0 + .45, (y0 + y1) / 2, .7, y1 - y0 - .4), (x1 - .45, (y0 + y1) / 2, .7, y1 - y0 - .4))]


def props():
    coll('PROP')
    for i in range(7): slounger(-8.2 + i * 2.9 + (0 if i % 2 else -.55), -14.9)
    for i in range(4): parasol(-6.95 + i * 5.8 - .28, -14.2)
    P['cream'] = P['taupe'] = P['sage'] = P['teal'] = P['canvas']; P['terra'] = P['wine'] = P['terracl']; P['walnut'] = P['oakf']; P['trav'] = P['whitex']; P['rug'] = P['canvas']; P['black'] = P['darkx']
    for z in LV[1:4]:
        for x in (-12, -10.2, 6.5, 8.2, -2.6, -.9):
            with at(x, -7.5, z, 12): apts.armchair(P, 'cream')
        for x in (-11.1, 7.35, -1.75):
            with at(x, -7.7, z): side(P, False, .45)
        for k, x in enumerate((-5, 3.3, -13.2, 14.6)): pot(x, -7.4, z, .24, .5, k + int(z), 'olive', 1.5)
    with at(0, 0, LV[4]):
        for s in (-1, 1):
            with at(s * 6.4, -6.9): sofa(P, 2.7, .95, 'cream', ('terra', 'taupe')); cyl(0, -1.2, 0, .5, .3, P['whitex'], 32, .02); [lathe(cos(i * 2.4) * .02 * i ** .8, -1.2 + sin(i * 2.4) * .02 * i ** .8, .32, [(.03, 0), (.036, .04), (0, .22)], P['fire'], 6) for i in range(12)]; point(0, -1.2, .7, 26, (1, .42, .12), .15); g(0, -1.2, .5, 1.3, 1)
            for k, (x, y) in enumerate(((s * 10.6, -8.0), (s * 13.6, -4), (s * 13.6, 1.5), (s * 3.4, -5.4), (s * 13.6, 5.2))): pot(x, y, 0, .34, .6, k + 20, 'olive', 2.0)
        box(.75, -8.55, 0, 6, .4, .45, P['whitex'], .02); [bush(-2 + i * .55, -8.55, .4, .3, 70, 'leaf', i) for i in range(11)]


def site():
    coll('SITE')
    def quad(x0, y0, x1, y1, z, m): box((x0 + x1) / 2, (y0 + y1) / 2, z - .3, x1 - x0, y1 - y0, .3, P[m], uv='world', grain=0)
    px0, px1, py0, py1 = -10, 12, -25, -18
    quad(-15.4, -13, 16.9, -9.0, .0, 'pavex'); quad(-15.4, py1 + .2, 16.9, -13, .02, 'deckx'); quad(-15.4, -27, px0, py1, .02, 'deckx'); quad(px1, -27, 16.9, py1, .02, 'deckx'); quad(-10, -27, 12, py0 - .35, .02, 'deckx')
    quad(-15.4, -9.0, 16.9, 9.4, -.002, 'pavex')
    quad(-34, -27, -15.4, 16, .06, 'grassx'); quad(16.9, -27, 36, 16, .06, 'grassx'); quad(-15.4, 9.4, 16.9, 16, .05, 'grassx'); quad(-34, 16, 36, 18.4, .03, 'pavex'); quad(-3, 7.4, 3.5, 18.4, .055, 'pavex')
    # pool shell with a shallow shelf, water is drawn by the page
    box(1, -21.5, -1.6, 22, 7, .1, P['mosx'], uv='world'); [box(x, -21.5, -1.5, .3, 7.6, 1.5, P['mosx'], uv='world') for x in (px0 - .15, px1 + .15)]; [box(1, y, -1.5, 22, .3, 1.5 - (.0 if y > -20 else .06), P['mosx'], uv='world') for y in (py1 + .15, py0 - .15)]
    box(-8.6, -21.5, -1.5, 2.6, 7, 1.2, P['mosx'], uv='world'); [box(1, s, -.02, 22.7, .36, .05, P['whitex'], .01) for s in (py1 + .18,)]
    for i in range(6): spot(-6.5 + i * 3.4, py1 - .1, -.55, 900, (.42, .92, 1), 78, 180, 130, 1, .15)
    for i in range(6): spot(-6.5 + i * 3.4, py0 + .1, -.55, 520, (.42, .92, 1), 78, 0, 130, 1, .15)
    # retaining wall, beach, surroundings
    box(1, -27.3, -5, 70, .6, 5.35, P['travx'], uv='world', grain=0); box(1, -27.3, .35, 70.2, .75, .08, P['whitex'], .01); [box(x, -5.5, -5, .5, 43, 5.4 if x < 0 else 5.4, P['travx'], uv='world', grain=1) for x in (-34.2, 36.2)]
    ribbon([(-31.5 + i * 2.6, -27.6) for i in range(1)] + [(33, -27.6)], .3, .32, .03, 'ledx')
    coll('OUT')
    def cells(x0, y0, x1, y1, z, m, q=12):
        bm = bmesh.new(); nx, ny = max(1, round((x1 - x0) / q)), max(1, round((y1 - y0) / q)); G = [[bm.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, z)) for j in range(ny + 1)] for i in range(nx + 1)]
        [bm.faces.new([G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]]) for i in range(nx) for j in range(ny)]; emit(bm, P[m], False, 0, 'o', None, 'world')
    cells(-160, 18.4, 180, 26, -.02, 'road', 6)
    bm = bmesh.new(); V = [[bm.verts.new((x, y, zz + noise.noise(Vector((x * .06, y * .06, 0))) * .7)) for x in range(-160, 181, 10)] for y, zz in ((-27, -2.6), (-33, -3.6), (-42, -4.4), (-52, -5.2), (-64, -6.4))]
    for a, b in zip(V, V[1:]):
        for i in range(len(a) - 1): bm.faces.new([b[i], b[i + 1], a[i + 1], a[i]])
    emit(bm, P['sandx'], True, 0, 'o', None, 'world')
    for s in (-1, 1): cells(*((-160, -27, -34.4, 18.4) if s < 0 else (36.4, -27, 180, 18.4)), -.1, 'grassx', 9)
    cells(-160, 26, 180, 130, -.02, 'grassx'); coll('SITE')
    for x in (-13, -5, 6.5, 14.5): bollard(x, -11.2)
    for x in (-14.2, 15.8):
        for y in (-17, -21, -25): bollard(x, y)
    for x in (-3.6, 4.1):
        for y in (9.6, 12.4, 15.2): bollard(x, y)
    for i in range(4): point(-6.95 + i * 5.8 - .28, -14.2, 1.95, 32, WARM, .1); g(-6.95 + i * 5.8 - .28, -14.2, 2.1, .6)
    for s_ in (-1, 1):
        for x_, y_ in ((17.5, -14), (21, -9), (18.5, -2), (23, 3), (19, 9), (27, -8), (29, 1), (24, 12), (22, -23), (30, -20)): x_ = x_ if s_ > 0 else -x_ + 1.5; bollard(x_, y_)
    coll('LEAF')
    k = 0
    for x, y, h in ((-18, -25, 8.5), (-20.5, -21, 7.2), (-17.8, -16.5, 9), (-22.5, -14, 8), (18.8, -25, 9), (21.5, -20.5, 7.6), (19.2, -16, 8.4), (24, -13.5, 8.8), (-27, -24, 7.5), (28.5, -23.5, 8.2), (-30, -17, 8.6), (31.5, -16, 7.7), (-6.5, 13, 8.5), (7.5, 13, 9)):
        palm(x, y, h, k); k += 1; spot(x + .7, y - .9, .1, 620, WARM, 170, 30, 60); g(x + .7, y - .9, .12, .45)
    for x, y, h in ((-19.5, -6, 5.5), (-23.5, -1, 6), (-18.5, 4.5, 5.2), (21, -6.5, 5.6), (25, -.5, 6.2), (20.5, 5, 5.3), (-28, 7, 6.5), (30, 7, 6.4), (-12, 12.8, 5), (13, 12.8, 5.2)):
        tree(x, y, h, k, 'olive', 1800, .33); k += 1; spot(x + .9, y - 1.2, .1, 520, WARM, 168, 35, 70); g(x + .9, y - 1.2, .12, .45)
    hedge(-16.2, -11, -16.2, 8, 1.0, .8, 0); hedge(17.7, -11, 17.7, 8, 1.0, .8, 40); hedge(-33, -26.3, -16.5, -26.3, .7, .7, 90); hedge(18, -26.3, 35, -26.3, .7, .7, 120); hedge(-33, 15.4, -4, 15.4, 1.3, .9, 150); hedge(4.6, 15.4, 35, 15.4, 1.3, .9, 210)
    for i in range(26):
        s = -1 if i % 2 else 1; bush((-18 if s < 0 else 19.5) + s * R.uniform(0, 13), R.uniform(-24, 13), 0, R.uniform(.35, .8), 130, R.choice(['leaf', 'olive']), 300 + i, .8)
    coll('FAR')
    rs = random.Random(5); P['winx'] = None
    for i in range(150):
        a = rs.uniform(-.12, pi + .12); d = rs.uniform(85, 460); x, y = cos(a) * d, sin(a) * d * .9 + 12
        if y < -22 or (abs(x) < 42 and y < 45): continue
        w, dd, h = rs.uniform(9, 20), rs.uniform(9, 16), rs.choice([4, 4, 7, 7, 10] if d < 220 else [4, 7, 10, 13]); zz = max(0, (d - 150) * .11)
        BOX.append([round(x, 1), round(y, 1), round(zz, 1), round(w, 1), round(dd, 1), round(h, 1), round(rs.random(), 3)]); m = plain('farx', '#2b2723', .9); box(x, y, zz - 20, w, dd, h + 20, m)


BOX = []


def world(s):
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
    bg = next(x for x in n if x.type == 'BACKGROUND'); t = n.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(OUT + '/sky.hdr'); l.new(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.7
    s.render.engine = 'CYCLES'; c = s.cycles; c.max_bounces = 5; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8; c.use_denoising = True; c.adaptive_threshold = .03
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'


def build():
    setup(); building(); props(); site(); s = bpy.context.scene; world(s); return s


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'tex': tex_all(); sys.exit()
    s = build(); print('objects', len(bpy.data.objects), 'polys', sum(len(m.polygons) for m in bpy.data.meshes), {c.name: sum(len(o.data.polygons) for o in c.objects if o.type == 'MESH') for c in bpy.data.collections}, flush=True)
    if mode == 'preview':
        import inter
        coll('X'); w = plain('waterx', '#0b3f4a', .03, coat=1, bump=(1.6, .25, .05)); m = glass('poolg', (.75, .95, .95)); box(1, -21.5, -.09, 22, 7, .004, m); box(0, -2060, -5.7, 6000, 4000, .2, plain('sea', '#06121c', .09, bump=(.35, .55, .5)), uv='world')
        s.view_settings.exposure = float(os.environ.get('EV', .8)); cs = {'a': ((-20, -46, 9), (0, -4, 7.5), 28), 'b': ((26, -30, 3.5), (0, -5, 8), 24), 'c': ((-6, -13, 2.2), (4, -6, 6), 20)}
        for k in sys.argv[2:]:
            p, t, f = cs[k]; d = Vector(t) - Vector(p); o = inter.cam(s, p, (0, 0, 0), lens=f); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); inter.save(s, 'x_' + k, 960, 600, int(os.environ.get('SPP', 24)))
