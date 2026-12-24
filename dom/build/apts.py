"""Floor plans of the Ambra house. u runs east, v runs north from the south facade of each unit."""
from lib import *
H = 2.95
P = {}


def wall(u0, v0, u1, v1, t=.14, holes=(), mat='wall', h=H, base=True):
    t += R.uniform(.0005, .004)   # no two walls share a plane
    jit = R.uniform(.002, .008); L = math.hypot(u1 - u0, v1 - v0); a = math.degrees(math.atan2(v1 - v0, u1 - u0))
    with at(u0, v0, 0, a):
        def seg(s0, s1, z0, z1):
            if s1 - s0 > .005 and z1 - z0 > .005:
                e0 = t / 2 - jit if s0 == 0 else 0; e1 = t / 2 - jit if s1 == L else 0
                box((s0 - e0 + s1 + e1) / 2, 0, z0, s1 - s0 + e0 + e1, t, z1 - z0, P[mat])
                if z0 == 0 and base: box((s0 + s1) / 2, 0, 0, s1 - s0, t + .022, .07, P['white'], .002, 1)
                if z1 == h: box((s0 - e0 + s1 + e1) / 2, 0, h, s1 - s0 + e0 + e1, t, .012, P['cap'])
        p = 0
        for s0, s1, z0, z1, k in sorted(holes):
            seg(p, s0, 0, h); seg(s0, s1, 0, z0); seg(s0, s1, z1, h); p = s1; w = s1 - s0; c = (s0 + s1) / 2
            if k == 'g':
                n = max(1, round(w / 1.45)); f = P['bronze']
                for i in range(n + 1): box(s0 + w * i / n + (.025 if i == 0 else -.025 if i == n else 0), 0, z0, .05, .09, z1 - z0, f)
                box(c, 0, z0, w, .09, .045, f); box(c, 0, z1 - .05, w, .09, .05, f); box(c, 0, z0 + .04, w - .04, .012, z1 - z0 - .08, P['glass'], name='GLASS')
            elif k in 'dDe':
                for s in (s0 + .02, s1 - .02): box(s, 0, 0, .04, t + .03, z1, P['walnut'], .003, 1)
                box(c, 0, z1 - .04, w, t + .03, .04, P['walnut'], .003, 1)
                ang = {'d': 84, 'D': 0, 'e': -84}[k]
                if ang: p = s1; continue   # open doorways stay clear for the tour
                with at(s0 + .04, 0, 0, ang):
                    box(w / 2 - .04, 0, .008, w - .085, .042, z1 - .055, P['walnut'], .003, 1, grain=2)
                    for s in (-1, 1): box(w - .16, s * .045, .98, .13, .014, .02, P['brass'], .004); box(w - .1, s * .03, .98, .02, .03, .02, P['brass'])
        seg(p, L, 0, h)


def floor(u0, v0, u1, v1, mat): box((u0 + u1) / 2, (v0 + v1) / 2, -.05 + (0 if mat == 'oak' else R.uniform(.002, .005)), u1 - u0, v1 - v0, .05, P[mat], uv='world', grain=0)


def ceil(u0, v0, u1, v1, i=.3, p=9, step=1.35, cove=True):
    c = _col[0]; coll('CEIL'); w, d = u1 - u0, v1 - v0; cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
    box(cu, cv, H, w, d, .04, P['ceil'])
    z = H
    if cove:
        z = H - .16; box(cu, cv, z, w - 2 * i, d - 2 * i, .05, P['ceil'], .004, 1); q = i + .05
        for s in (-1, 1):
            box(cu + s * (w / 2 - q), cv, z + .05, .014, d - 2 * q, .012, P['led']); box(cu, cv + s * (d / 2 - q), z + .05, w - 2 * q, .014, .012, P['led'])
    nx, ny = max(1, round((w - .7) / step)), max(1, round((d - .7) / step))
    for a in range(nx):
        for b in range(ny):
            x, y = cu + (a - (nx - 1) / 2) * (w - .7) / nx, cv + (b - (ny - 1) / 2) * (d - .7) / ny
            lathe(x, y, z - .004, [(.036, .004), (.036, 0), (.05, 0), (.05, .004)], P['bronze'], 24); down(x, y, z - .002, p)
    _col[0] = c


from lib import _col  # noqa: E402


def drapes(u0, u1, v, off=.17, w=.55, s=1, sh=True):
    """Curtains on a wall lying along u; s=1 means the room is north of the glass."""
    y = v + s * off; z = H - .02
    curtain(u0, u0 + w, y, .01, z, P['drape'], .05, .13); curtain(u1 - w, u1, y, .01, z, P['drape'], .05, .13)
    if sh: curtain(u0 + w * .7, u0 + w + .75, y - s * .07, .01, z, P['sheer'], .03, .1); curtain(u1 - w - .75, u1 - w * .7, y - s * .07, .01, z, P['sheer'], .03, .1)


def vdrapes(v0, v1, u, s=1, **k):
    with at(u, 0, 0, 90): drapes(v0, v1, 0, s=-s, **k)


def aptA():
    floor(0, 0, 8, 7.1, 'oak'); floor(4.6, 4.4, 8, 7.1, 'tile')
    wall(0, 0, 8, 0, .3, [(.35, 4.3, 0, 2.75, 'g'), (4.95, 7.65, 0, 2.75, 'g')]); wall(0, 7.1, 8, 7.1, .2, [(3.2, 4.2, 0, 2.4, 'D')])
    wall(4.6, 0, 4.6, 7.1, .14, [(3.3, 4.15, 0, 2.4, 'e'), (5.6, 6.4, 0, 2.4, 'e')]); wall(4.6, 4.4, 8, 4.4)
    ceil(0, 0, 4.6, 7.1); ceil(4.6, 0, 8, 4.4, p=6); ceil(4.6, 4.4, 8, 7.1, p=8)
    drapes(.1, 4.5, 0); drapes(4.75, 7.85, 0)
    with at(.1, 5.25, 0, 90, mx=True): cabinets(P, 3.3, 'sagef', 1.28, 'marble')
    with at(2.95, 4.75): rug(2.1, 2.1, P['rug'], True); table(P, 1.12, seats=3, ch='sage', rnd=True, top='walnut'); pendant(P, 0, 0, 1.72, H, .19, 0, 12)
    with at(2.15, 1.75): rug(2.5, 2.7, P['rug'])
    with at(.66, 1.75, 0, 90): sofa(P, 2.4, .98, 'cream', ('sage', 'taupe', 'terra'))
    with at(2.1, 1.75, 0, 90): coffee(P)
    with at(4.52, 1.62, 0, -90): tvwall(P, 2.7, tv=1.45)
    with at(.38, 3.22): floorlamp(P)
    with at(4.1, .52): plant(P, 1.7)
    with at(.1, 1.75, 0, 90): frame(P, .8, 1.0, 1, 1.62)
    with at(6.72, 1.95, 0, -90): bed(P, 1.6, 'taupe', 'sage')
    with at(6.1, 1.95): rug(2.3, 2.9, P['rug'])
    for v in (.82, 3.08):
        with at(7.66, v, 0, -90): nightstand(P)
    with at(7.88, 1.95, 0, -90): frame(P, 1.3, .8, 5, 1.78)
    with at(6.75, 4.32): wardrobe(P, 2.35, 2.62, 'sagef')
    with at(5.95, 6.99): vanity(P, 1.3)
    with at(7.92, 6.2, 0, -90): shower(P, 1.5, .95)
    with at(6.1, 4.48, 0, 180): wc(P)


def aptB():
    floor(0, 0, 10, 13, 'oak'); floor(0, 10, 3.9, 13, 'travt'); floor(7.6, 10.6, 10, 13, 'tile'); floor(7.2, 5.6, 10, 7, 'travt')
    wall(0, 0, 10, 0, .3, [(.35, 9.65, 0, 2.75, 'g')]); wall(0, 13, 10, 13, .3, [(1.3, 1.95 + .6, .0, 2.75, 'g'), (4.4, 7.1, 0, 2.75, 'g')])
    wall(0, 0, 0, 13, .3, [(.5, 5.0, 0, 2.75, 'g'), (6.3, 9.1, 0, 2.75, 'g'), (10.6, 12.5, 0, 2.75, 'g')])
    wall(10, 0, 10, 13, .2, [(7.3, 8.3, 0, 2.4, 'D')]); wall(0, 5.6, 3.9, 5.6); wall(7.2, 5.6, 10, 5.6); wall(7.2, 5.6, 7.2, 7); wall(7.2, 7, 10, 7, .14, [(.4, 1.2, 0, 2.4, 'D')])
    wall(3.9, 5.6, 3.9, 13, .14, [(1.75, 2.65, 0, 2.4, 'd')]); wall(3.9, 8.6, 10, 8.6, .14, [(1.1, 2.0, 0, 2.4, 'd'), (4.4, 5.2, 0, 2.4, 'D')])
    wall(7.6, 8.6, 7.6, 13, .14, [(2.5, 3.3, 0, 2.4, 'D')]); wall(7.6, 10.6, 10, 10.6); wall(0, 10, 3.9, 10, .14, [(2.8, 3.6, 0, 2.4, 'd')])
    ceil(0, 0, 10, 5.6, p=10); ceil(3.9, 5.6, 7.2, 7, .2); ceil(3.9, 7, 10, 8.6, .2); ceil(0, 5.6, 3.9, 10, p=6); ceil(0, 10, 3.9, 13, p=8); ceil(3.9, 8.6, 7.6, 13, p=6); ceil(7.6, 10.6, 10, 13); ceil(7.6, 8.6, 10, 10.6, cove=False); ceil(7.2, 5.6, 10, 7, cove=False)
    drapes(.2, 9.3, 0); vdrapes(.4, 5.1, 0); vdrapes(6.2, 9.2, 0); drapes(4.2, 7.3, 13, s=-1)
    with at(9.9, 2.9, 0, -90): cabinets(P, 4.4, 'oakf', 1.9, 'calac')
    with at(7.75, 2.75, 0, -90): island(P, 2.5, 1.0, 'calac', 'walnut', 3, 'leather', H, 1)
    with at(2.0, 2.9): rug(3.5, 3.5, P['rug'])
    with at(2.0, 1.45, 0, 180): sofa(P, 2.9, 1.0, 'cream', ('terra', 'taupe', 'taupe', 'terra'))
    with at(2.0, 3.0): coffee(P); ringlamp(P, 2.15, H - .16, .5)
    with at(.85, 3.75, 0, 60): armchair(P, 'leather', 'terra')
    with at(3.75, 3.6, 0, -72): armchair(P, 'terra')
    with at(2.0, 5.52): tvwall(P, 3.5, tv=1.75)
    with at(3.75, 1.1): floorlamp(P)
    with at(.55, .6): plant(P, 2.1, 'olive', .24)
    with at(5.35, 1.75, 0, 90): table(P, 1.9, .95, 'walnut', 4, 'cream'); [pendant(P, x, 0, 1.7, H, .1, 2) for x in (-.5, 0, .5)]
    with at(6.7, 8.5): frame(P, .9, 1.2, 2)
    with at(5.5, 7.8): rug(2.6, .9, P['rug'])
    with at(7.12, 6.3, 0, -90): box(0, -.17, .72, 1.1, .32, .05, P['walnut'], .006); vase(P, -.3, -.17, .77, .28); tablelamp(P, .3, -.17, .77, .9, 6)
    with at(1.85, 6.98, 0, 180): bed(P, 1.8, 'taupe', 'terra', 2.4)
    with at(1.85, 7.5): rug(3.1, 2.4, P['rug'])
    for u in (.62, 3.08):
        with at(u, 5.95, 0, 180): nightstand(P)
    with at(1.85, 5.69, 0, 180): frame(P, .8, .9, 0, 1.85)
    with at(1.38, 9.92): wardrobe(P, 2.5, 2.62, 'walnut', True)
    with at(.72, 11.55, 0, 90): tub(P)
    with at(3.82, 11.95, 0, -90): vanity(P, 1.75, 'calac', 'walnut', 2)
    with at(2.85, 12.84): pass
    with at(2.95, 12.84, 0, 0): shower(P, .01, .01) if 0 else None
    with at(1.7, 10.09, 0, 180): wc(P)
    with at(2.4, 12.4): plant(P, 1.3, 'palm', .17)
    with at(5.2, 11.15, 0, 90): bed(P, 1.6, 'teal', 'taupe')
    with at(5.9, 11.15): rug(2.4, 2.6, P['rug'])
    for v in (9.98, 12.32):
        with at(4.25, v, 0, 90): nightstand(P)
    with at(7.13, 9.75, 0, -90): desk(P, 1.5)
    with at(7.52, 9.75, 0, -90): frame(P, .6, .8, 3, 1.7)
    with at(3.98, 11.15, 0, 90): frame(P, 1.2, .75, 6, 1.8)
    with at(7.2, 12.5): plant(P, 1.5)
    with at(8.8, 12.84): vanity(P, 1.2)
    with at(9.9, 11.4, 0, -90): shower(P, 1.4, .9)
    with at(7.68, 12.2, 0, 90): wc(P)
    with at(8.8, 10.5): shelves(P, 2.1)
    with at(9.89, 6.3, 0, -90): vanity(P, .9)
    with at(7.29, 6.3, 0, 90): wc(P)


def aptC():
    floor(0, 0, 11.5, 13, 'oak'); floor(9.9, 5, 11.5, 7.6, 'tile'); floor(0, 10.2, 3.6, 13, 'tile'); floor(0, 5.6, 2.6, 7, 'tile')
    wall(0, 0, 11.5, 0, .3, [(.35, 7.9, 0, 2.75, 'g'), (8.5, 11.2, 0, 2.75, 'g')]); wall(0, 13, 11.5, 13, .3, [(1.0, 2.6, .0, 2.75, 'g'), (4.1, 7.8, 0, 2.75, 'g'), (8.6, 11.1, 0, 2.75, 'g')])
    wall(11.5, 0, 11.5, 13, .3, [(8.0, 9.2, 0, 2.75, 'g')]); wall(0, 0, 0, 13, .2, [(7.3, 8.3, 0, 2.4, 'D')])
    wall(8.2, 0, 8.2, 13, .14, [(5.8, 6.7, 0, 2.4, 'd'), (7.72, 8.5, 0, 2.4, 'd')]); wall(8.2, 5, 11.5, 5, .14, [(.3, 1.15, 0, 2.4, 'D')]); wall(8.2, 7.6, 11.5, 7.6); wall(9.9, 5, 9.9, 7.6, .1, [(1.5, 2.3, 0, 2.4, 'D')])
    wall(0, 5.6, 2.6, 5.6); wall(2.6, 5.6, 2.6, 7); wall(0, 7, 2.6, 7, .14, [(1.6, 2.4, 0, 2.4, 'D')]); wall(5.3, 5.6, 8.2, 5.6)
    wall(0, 8.6, 8.2, 8.6, .14, [(1, 1.8, 0, 2.4, 'D'), (4.2, 5.05, 0, 2.4, 'd')]); wall(3.6, 8.6, 3.6, 13, .14, [(3.5, 4.2, 0, 2.4, 'D')]); wall(0, 10.2, 3.6, 10.2)
    ceil(0, 0, 8.2, 5.6, p=10); ceil(2.6, 5.6, 8.2, 7, .2); ceil(0, 7, 8.2, 8.6, .2); ceil(8.2, 0, 11.5, 5, p=6); ceil(8.2, 5, 9.9, 7.6, .2); ceil(9.9, 5, 11.5, 7.6, .2); ceil(8.2, 7.6, 11.5, 13, p=6); ceil(3.6, 8.6, 8.2, 13, p=6); ceil(0, 10.2, 3.6, 13); ceil(0, 8.6, 3.6, 10.2, cove=False); ceil(0, 5.6, 2.6, 7, cove=False)
    drapes(.75, 8.05, 0); drapes(8.35, 11.3, 0); drapes(3.8, 8.05, 13, s=-1); drapes(8.4, 11.3, 13, s=-1)
    with at(.1, 2.9, 0, 90, mx=True): cabinets(P, 4.4, 'greige', 1.9, 'noir')
    with at(2.45, 3.2, 0, 90): island(P, 2.4, .98, 'noir', 'oakf', 3, 'teal', H, 2)
    with at(4.55, 1.45): rug(2.3, 2.3, P['rug'], True); table(P, 1.25, seats=4, ch='cream', rnd=True, top='marble'); pendant(P, 0, 0, 1.75, H, .22, 0, 13)
    with at(6.75, 2.9): rug(2.7, 3.2, P['rug'])
    with at(6.75, 1.4, 0, 180): sofa(P, 2.5, 1.0, 'teal', ('cream', 'taupe', 'cream'))
    with at(6.75, 3.05): coffee(P, 1)
    with at(5.35, 3.85, 0, 55): armchair(P, 'cream', 'teal')
    with at(6.75, 5.52): tvwall(P, 2.75, tv=1.55, stonem='noir')
    with at(7.9, 2.5): floorlamp(P)
    with at(7.75, .5): plant(P, 1.8)
    with at(4.7, 7.8): rug(3.2, .9, P['rug'])
    with at(6.4, 8.52): frame(P, 1.5, 1.0, 7)
    with at(10.17, 2.3, 0, -90): bed(P, 1.8, 'taupe', 'teal', 2.5)
    with at(9.6, 2.3): rug(2.4, 3.1, P['rug'])
    for v in (1.02, 3.58):
        with at(11.13, v, 0, -90): nightstand(P)
    with at(11.35, 2.3, 0, -90): frame(P, 1.3, .8, 3, 1.82)
    with at(10.55, 4.92): wardrobe(P, 1.8, 2.62, 'greige')
    with at(9.82, 5.75, 0, -90): shelves(P, 1.2)
    with at(11.35, 6.9, 0, -90): vanity(P, 1.1)
    with at(10.75, 5.08, 0, 180): shower(P, 1.35, .85)
    with at(10.17, 10.75, 0, -90): bed(P, 1.6, 'wine', 'taupe')
    with at(9.6, 10.75): rug(2.3, 2.6, P['rug'])
    for v in (9.58, 11.92):
        with at(11.13, v, 0, -90): nightstand(P)
    with at(11.35, 10.75, 0, -90): frame(P, 1.0, 1.0, 2, 1.85)
    with at(10.2, 7.68, 0, 180): wardrobe(P, 2.3, 2.62, 'greige')
    with at(8.6, 12.4): plant(P, 1.5, 'olive')
    with at(4.85, 10.95, 0, 90): bed(P, 1.4, 'sage', 'cream')
    with at(5.7, 10.95): rug(2.3, 2.3, P['rug'])
    with at(3.95, 9.85, 0, 90): nightstand(P)
    with at(7.76, 11.2, 0, -90): desk(P, 1.6)
    with at(8.12, 9.75, 0, -90): shelves(P, 1.2)
    with at(8.12, 11.2, 0, -90): frame(P, .9, .7, 5, 1.7)
    with at(3.68, 10.95, 0, 90): frame(P, .9, .9, 4, 1.8)
    with at(6.5, 8.68, 0, 180): wardrobe(P, 1.8, 2.62, 'white')
    with at(2.3, 12.25, 0, 0): tub(P)
    with at(1.8, 10.29, 0, 180): vanity(P, 1.4)
    with at(.1, 12.2, 0, 90): wc(P)
    with at(1.8, 10.12): shelves(P, 2.6)
    with at(.1, 6.3, 0, 90): vanity(P, .9)
    with at(1.4, 5.68, 0, 180): wc(P)


def aptP():
    floor(0, 0, 8, 11, 'oak'); floor(8, 0, 12, 5.1, 'oak'); floor(0, 5.1, 3, 7.6, 'travt'); floor(4.4, 8.4, 8, 11, 'tile')
    wall(0, 0, 12, 0, .3, [(.35, 3.9, 0, 2.75, 'g'), (4.5, 11.3, 0, 2.75, 'g')]); wall(0, 11, 8, 11, .3, [(.5, 3.9, 0, 2.75, 'g'), (5.6, 7.0, .0, 2.75, 'g')])
    wall(0, 0, 0, 11, .3, [(.5, 4.4, 0, 2.75, 'g'), (5.6, 7.1, .0, 2.75, 'g'), (8.2, 10.4, 0, 2.75, 'g')])
    wall(8, 5.1, 8, 11, .2, [(.4, 1.4, 0, 2.4, 'D')]); wall(8, 5.1, 12, 5.1, .2)
    wall(0, 5.1, 8, 5.1, .14, [(.75, 1.6, 0, 2.4, 'D'), (3.2, 4.05, 0, 2.4, 'd'), (6.5, 7.85, 0, 2.75, 'o')]); wall(4.2, 0, 4.2, 5.1)
    wall(3, 5.1, 3, 7.6); wall(0, 7.6, 4.4, 7.6, .14, [(3.3, 4.15, 0, 2.4, 'd')]); wall(4.4, 6.8, 4.4, 11, .14, [(2.0, 2.8, 0, 2.4, 'D')]); wall(4.4, 6.8, 8, 6.8, .14, [(.6, 1.4, 0, 2.4, 'D')]); wall(4.4, 8.4, 8, 8.4)
    ceil(4.2, 0, 12, 5.1, p=10); ceil(0, 0, 4.2, 5.1, p=6); ceil(0, 5.1, 3, 7.6, p=8); ceil(3, 5.1, 8, 6.8, .2); ceil(3, 6.8, 4.4, 7.6, cove=False); ceil(0, 7.6, 4.4, 11, p=6); ceil(4.4, 8.4, 8, 11); ceil(4.4, 6.8, 8, 8.4, cove=False)
    drapes(4.35, 11.3, 0); drapes(.2, 4.05, 0); vdrapes(.35, 4.55, 0); vdrapes(8.0, 10.6, 0); drapes(.35, 4.05, 11, s=-1)
    with at(11.9, 2.75, 0, -90): cabinets(P, 4.4, 'walnut', 1.9, 'noir')
    with at(9.65, 3.1, 0, -90): island(P, 2.5, 1.0, 'noir', 'walnut', 3, 'cream', H, 0)
    with at(7.75, 1.4): rug(2.2, 2.2, P['rug'], True); table(P, 1.25, seats=4, ch='leather', rnd=True, top='noir'); pendant(P, 0, 0, 1.75, H, .2, 1, 14)
    with at(5.6, 2.8): rug(2.7, 3.2, P['rug'])
    with at(5.6, 1.35, 0, 180): sofa(P, 2.5, 1.0, 'cream', ('wine', 'taupe', 'taupe'))
    with at(5.6, 2.9): coffee(P); ringlamp(P, 2.2, H - .16, .45)
    with at(6.75, 3.55, 0, -60): armchair(P, 'leather', 'wine')
    with at(5.35, 5.02): tvwall(P, 2.15, tv=1.45, stonem='noir')
    with at(4.6, .55): plant(P, 1.8)
    with at(4.55, 2.5): floorlamp(P)
    with at(2.87, 2.35, 0, -90): bed(P, 2.0, 'taupe', 'wine', 2.8)
    with at(2.2, 2.35): rug(2.6, 3.3, P['rug'])
    for v in (.95, 3.75):
        with at(3.83, v, 0, -90): nightstand(P)
    with at(4.12, 2.35, 0, -90): frame(P, 1.5, .85, 0, 1.85)
    with at(.72, .75, 0, 135): armchair(P, 'cream', 'wine')
    with at(.6, 4.55): plant(P, 1.7)
    with at(.74, 6.35, 0, 90): tub(P)
    with at(2.0, 7.52): vanity(P, 1.6, 'calac', 'walnut', 2)
    with at(2.93, 5.9, 0, -90): shower(P, 1.35, .8)
    with at(5.6, 5.95): rug(3.4, .9, P['rug'])
    with at(5.9, 6.72): frame(P, 1.3, 1.0, 7)
    with at(1.75, 8.95, 0, 180): bed(P, 1.6, 'teal', 'taupe', 2.2)
    with at(1.75, 9.4): rug(2.9, 2.3, P['rug'])
    for u in (.6, 2.9):
        with at(u, 7.95, 0, 180): nightstand(P)
    with at(1.75, 7.69, 0, 180): frame(P, 1.1, .8, 6, 1.85)
    with at(4.0, 10.3): plant(P, 1.6, 'olive')
    with at(6.2, 8.32): shelves(P, 2.6)
    with at(6.2, 8.49, 0, 180): vanity(P, 1.5)
    with at(7.9, 10.1, 0, -90): shower(P, 1.4, .95)
    with at(5.2, 10.84): wc(P)


def outdoor_sofa():
    """Terrace lounge group facing the sea."""
    with at(0, .75): sofa(P, 2.7, .95, 'cream', ('terra', 'taupe', 'taupe'))
    with at(-1.9, -.6, 0, 80): armchair(P, 'cream', 'terra')
    with at(1.9, -.6, 0, -80): armchair(P, 'cream', 'terra')
    with at(0, -.6): rug(3.6, 2.6, P['rug']); cyl(0, 0, .016, .52, .3, P['trav'], 64, .02); lathe(0, 0, .316, [(.3, 0), (.32, .05), (.26, .05), (.24, .02), (0, .02)], P['black'], 40)
    with at(0, -.6, .35):
        for i in range(16):
            a = i * 2.4; r = .02 * i ** .8; lathe(cos(a) * r, sin(a) * r, 0, [(.03, 0), (.036, .04), (.014, .13 + .05 * R.random()), (0, .2 + .05 * R.random())], P['fire'], 8)
    point(0, -.6 + wpos(0, 0).z * 0, .75, 22, (1, .42, .12), .15)


def lantern(x, y, h=.45):
    b = .1; box(x, y, 0, .24, .24, .02, P['bronze']); box(x, y, h, .24, .24, .02, P['bronze']); [box(x + s * b, y + t * b, .02, .015, .015, h - .02, P['bronze']) for s in (-1, 1) for t in (-1, 1)]
    cyl(x, y, .02, .045, .18, P['shade'], 20); point(x, y, .3, 4, WARM, .05)


def hall(top=False):
    """Lift hall and stair core, x -4..4, y .6..6.5 in building coordinates."""
    floor(-4, .6, 4, 2.3, 'marble'); floor(-4, 2.3, 4, 6.5, 'tile')
    wall(-4, 2.3, 4, 2.3, .2, [(.4, 1.35, 0, 2.4, 'D')], 'wall')
    for x in (.3, 2.5):
        box(x, 2.17, 0, 1.5, .06, 2.55, P['bronze'], .004); [box(x + s * .29, 2.13, .01, .56, .03, 2.3, P['brass'], .003) for s in (-1, 1)]
    for x in (-.8, 1.4, 3.6): wall(x, 2.3, x, 6.5, .15)
    wall(-4, 6.5, 4, 6.5, .3, [(.8, 2.6, 0, 2.75, 'g')])
    for i in range(9): box(-3.2, 3.2 + i * .28, 0, 1.3, .28, .17 * (i + 1), P['trav']); box(-1.7, 5.44 - i * .28, 1.53, 1.3, .28, .17 * (i + 1), P['trav'])
    for x in (.3, 2.5): box(x + .1, 4.2, 0, 1.7, 1.7, .12, P['walnut']); box(x + .1, 5.0, 0, 1.6, .02, 2.4, P['mirror'])
    ceil(-4, .6, 4, 2.3, .2); ceil(-4, 2.3, 4, 6.5, cove=False)
    with at(-1.4, 1.98): box(0, 0, .72, 1.2, .34, .05, P['noir'], .006); vase(P, -.3, 0, .77, .3); tablelamp(P, .35, 0, .77)
    with at(0, 1.4): rug(5.5, .95, P['rug'])


def balcony(x0, x1, d=2.2, top=True):
    """Balcony strip in front of the south facade at y=-6.5."""
    y = -6.5; box((x0 + x1) / 2, y - d / 2 - .08, -.06, x1 - x0, d - .16, .06, P['deck'], uv='world', grain=0)
    box((x0 + x1) / 2, y - d + .04, -.36, x1 - x0 + .1, .1, .34, P['white']); box((x0 + x1) / 2, y - d + .07, 0, x1 - x0, .014, 1.06, P['glass'], name='GLASS'); box((x0 + x1) / 2, y - d + .07, 1.06, x1 - x0, .04, .03, P['bronze'])
    if top:
        c = _col[0]; coll('CEIL'); box((x0 + x1) / 2, y - d / 2, 3.1, x1 - x0, d, .3, P['oakf'], uv='world', grain=0); [down(x0 + 1.2 + i * 1.9, y - d / 2, 3.09, 7) for i in range(int((x1 - x0 - 1) / 1.9))]; _col[0] = c


def prep():
    P.clear(); P.update(std()); P['sagef'] = plain('sagef', '#9aa28c', .5); P['greige'] = plain('greige', '#b7a996', .5); P['deck'] = wood('deck', '#7a5a3e', '#ab8259', .55, planks=(2.4, .14))


def typical():
    with at(-4, -6.5): aptA()
    with at(-14, -6.5): aptB()
    with at(4, -6.5): aptC()
    hall(); balcony(-14, -4); balcony(-4, 4); balcony(4, 15.5)
    for x, m in ((-12, 'taupe'), (-10.2, 'taupe'), (6.5, 'teal'), (8.2, 'teal'), (-2.6, 'sage'), (-.9, 'sage')):
        with at(x, -7.5, 0, 12): armchair(P, m)
    for x in (-11.1, 7.35, -1.75):
        with at(x, -7.7): side(P, False, .45)
    for x in (-5, 3.4, -13.4, 14.8):
        with at(x, -7.0): plant(P, 1.5, 'olive', .22)


def fifth():
    with at(-12, -4.5): aptP()
    with at(12, -4.5, mx=True): aptP()
    hall(); T = P['deck']
    for x0, y0, x1, y1 in ((-14, -8.6, 0, -4.5), (0, -8.6, 15.5, -4.5), (-14, -4.5, -12, 6.5), (12, -4.5, 15.5, 6.5)): box((x0 + x1) / 2, (y0 + y1) / 2, -.06, x1 - x0, y1 - y0, .058, T, uv='world', grain=0)
    for x0, y0, x1, y1 in ((-14, -8.6, 0, -8.6), (0, -8.6, 15.5, -8.6), (-14, -8.6, -14, 6.5), (15.5, -8.6, 15.5, 6.5)):
        L = math.hypot(x1 - x0, y1 - y0)
        with at(x0, y0, 0, 0 if y0 == y1 else 90): box(L / 2, 0, -.36, L, .16, .4, P['white']); box(L / 2, 0, .04, L, .014, 1.04, P['glass'], name='GLASS'); box(L / 2, 0, 1.08, L, .04, .03, P['bronze'])
    c_ = _col[0]; coll('CEIL'); box(0, -5.35, 3.1, 25, 1.7, .3, P['oakf'], uv='world', grain=0); _col[0] = c_
    c = _col[0]; coll('CEIL'); [down(-11.2 + i * 1.9, -5.4, 3.09, 8) for i in range(13)]; _col[0] = c
    for s in (-1, 1):
        with at(s * 6.4, -6.5): outdoor_sofa()
        with at(s * 1.2, -4.55): pass
        with at(s * 2.2, -7.0): lounger(P)
        with at(s * 1.2, -7.0): side(P, False, .4)
        for x, y in ((s * 10.6, -7.9), (s * 12.9, -4), (s * 12.9, 1.5), (s * 3.9, -5.0)):
            with at(x, y): plant(P, 2.0, 'olive', .3)
        for x, y in ((s * 8.9, -8.2), (s * 3.9, -8.2), (s * 12.9, -1.4), (s * 3.2, -5.2)): lantern(x, y)
        with at(s * 11.4, -6.3, 0, 90): table(P, 1.6, .9, 'walnut', 4, 'cream')


def first():
    """Ground floor: lobby in the centre, lounge to the west, fitness and spa to the east."""
    with at(-4, -6.5):
        floor(0, 0, 8, 7.1, 'marble'); wall(0, 0, 8, 0, .3, [(.4, 3.1, 0, 2.75, 'g'), (3.1, 4.9, 0, 2.75, 'g'), (4.9, 7.6, 0, 2.75, 'g')]); ceil(0, 0, 8, 7.1, .5, 12)
        with at(2.1, 6.98): slatwall(P, 4.0, 2.8)
        with at(6.1, 6.98): slatwall(P, 3.7, 2.8)
        with at(4, 5.6): soft(0, 0, 0, 3.0, .75, 1.05, .16, P['trav']); box(0, 0, 1.05, 3.05, .8, .035, P['noir'], .01); box(0, -.36, .04, 2.6, .02, .012, P['led']); vase(P, 1.1, 0, 1.085, .4); tablelamp(P, -1.1, 0, 1.085)
        with at(4, 6.8): lathe(0, -.02, 1.9, [(0, 0), (.0, 0)], P['brass']); [arc(.5 - i * .13, 0, 359.9, 0, .001, .001, P['brass'], 0) for i in ()]
        with at(1.75, 2.7): rug(3.0, 3.4, P['rug']); coffee(P)
        with at(.65, 2.7, 0, 90): sofa(P, 2.4, .95, 'cream', ('terra', 'taupe'))
        with at(2.9, 3.6, 0, -70): armchair(P, 'terra')
        with at(2.9, 1.8, 0, -110): armchair(P, 'terra')
        with at(6.5, 2.7): rug(2.6, 2.6, P['rug'], True); cyl(0, 0, 0, .4, .4, P['noir'], 56, .02); vase(P, 0, 0, .4, .4)
        for a in (0, 90, 180, 270):
            with at(6.5 + cos(radians(a + 45)) * 1.05, 2.7 + sin(radians(a + 45)) * 1.05, 0, a - 45): armchair(P, 'taupe')
        with at(4, 3.4): ringlamp(P, 2.0, H - .16, .75, 40)
        for u in (.5, 7.5):
            with at(u, .6): plant(P, 2.2, 'olive', .3)
    with at(-14, -6.5):
        floor(0, 0, 10, 13, 'oak')
        wall(0, 0, 10, 0, .3, [(.35, 9.65, 0, 2.75, 'g')]); wall(0, 0, 0, 13, .3, [(.5, 6, 0, 2.75, 'g'), (7.4, 12.4, 0, 2.75, 'g')]); wall(0, 13, 10, 13, .3, [(.6, 5, 0, 2.75, 'g')]); wall(10, 0, 10, 13, .2, [(2.2, 4.2, 0, 2.6, 'o')])
        ceil(0, 0, 10, 6.6, .4, 9); ceil(0, 6.6, 10, 13, .4, 9); wall(5.2, 6.6, 10, 6.6, .3, mat='trav')
        drapes(.2, 9.8, 0); vdrapes(.3, 6.2, 0); vdrapes(7.2, 12.6, 0)
        with at(7.6, 6.42): box(0, -.02, .35, 2.2, .06, .75, P['black']); [lathe(-.9 + i * .1, -.07, .37, [(.03, 0), (.036, .05), (.015, .15), (0, .2 + .16 * R.random())], P['fire'], 8) for i in range(19)]; point(0, -.5, .6, 25, (1, .4, .1), .2); frame(P, 1.7, 1.0, 1, 2.0)
        with at(7.6, 3.9): rug(4.2, 3.6, P['rug']); coffee(P)
        with at(7.6, 1.9, 0, 180): sofa(P, 3.0, 1.0, 'cream', ('wine', 'taupe', 'taupe', 'wine'))
        with at(5.75, 4.3, 0, 60): armchair(P, 'leather', 'taupe')
        with at(9.35, 4.4, 0, -60): armchair(P, 'leather', 'taupe')
        with at(2.4, 3.3): rug(3.6, 3.6, P['rug'], True); ringlamp(P, 2.1, H - .16, .6)
        with at(2.4, 1.6, 0, 180): sofa(P, 2.4, .95, 'teal', ('cream', 'taupe'))
        with at(2.4, 4.9): sofa(P, 2.4, .95, 'teal', ('cream', 'taupe'))
        with at(2.4, 3.2): coffee(P, 1)
        with at(6.6, 6.77, 0, 180): shelves(P, 2.7, 2.75, 7)
        with at(9.2, 9.8, 0, -90): pass
        for v in (8.2, 9.75, 11.3):
            with at(9.88, v, 0, -90): shelves(P, 1.5, 2.75, 7)
        with at(4.6, 9.8): rug(5.2, 2.8, P['rug']); table(P, 3.6, 1.1, 'walnut', 8, 'leather'); [pendant(P, x, 0, 1.75, H, .16, 1) for x in (-1.2, 0, 1.2)]
        for u, v in ((.6, 6.7), (.6, 12.3), (4.7, .7), (9.3, 12.4)):
            with at(u, v): plant(P, 2.0, 'ficus', .26)
    with at(4, -6.5):
        floor(0, 0, 11.5, 6.3, 'oak'); floor(0, 6.3, 11.5, 13, 'travt')
        wall(0, 0, 11.5, 0, .3, [(.35, 11.15, 0, 2.75, 'g')]); wall(11.5, 0, 11.5, 13, .3, [(.5, 5.8, 0, 2.75, 'g'), (7, 12.4, 0, 2.75, 'g')]); wall(0, 13, 11.5, 13, .3, [(7, 11, 0, 2.75, 'g')])
        wall(0, 0, 0, 13, .2, [(2.2, 3.6, 0, 2.6, 'o')]); wall(0, 6.3, 11.5, 6.3, .2, [(.9, 1.9, 0, 2.4, 'D')])
        ceil(0, 0, 11.5, 6.3, .4, 13); ceil(0, 6.3, 11.5, 13, .4, 7)
        for u in (3.2, 4.5, 5.8, 7.1):
            with at(u, 1.6, 0, 180): treadmill(P)
        with at(6.6, 6.18): box(0, 0, .25, 8.6, .02, 2.3, P['mirror'])
        with at(5.0, 5.85): dumbbells(P, 3.0)
        with at(8.6, 5.8): dumbbells(P, 1.8)
        for u in (4.2, 6.2):
            with at(u, 4.2, 0, 20): box(0, 0, .02, .32, 1.25, .03, P['black']); [box(0, y, 0, .3, .06, .4, P['chrome'], .01) for y in (-.45, .45)]; soft(0, 0, .4, .32, 1.25, .09, .03, P['leather'])
        with at(9.6, 3.0): [box(0, i * .85 - .85, .002, 1.8, .66, .012, P['sage'], .004) for i in range(3)]
        for i in range(3):
            with at(10.8, 1.0 + i * .75): ball(0, 0, .3, .3, P[('terra', 'taupe', 'sage')[i]])
        with at(.5, .7): plant(P, 2.1, 'ficus', .26)
        # spa: plunge pool, loungers, sauna
        box(7.6, 9.6, .001, 5.4, 3.6, .02, P['trav'], .005); box(7.6, 9.6, .022, 5.0, 3.2, .004, P['poolw'], uv='world')
        for x in (5.3, 6.45, 7.6, 8.75, 9.9): point(x, 9.6, .3, 5, (.35, .85, .8), .3)
        for v in (8.0, 9.4, 10.8):
            with at(3.4, v, 0, 90): lounger(P)
        for v in (8.7, 10.1):
            with at(3.6, v): side(P, True, .42)
        with at(1.2, 12.0): box(0, -.75, 0, 2.2, .05, 2.6, P['shower']); [box(0, .55 - i * .5, 0, 2.1, .5, .9 - i * .45, P['oakf'], .01) for i in range(2)]; box(1.1, .1, 0, .06, 1.75, 2.6, P['oakf']); point(0, .2, 1.4, 12, WARM, .2)
        with at(7.6, 12.86): slatwall(P, 1.0, 2.7)
        for u, v in ((10.9, 6.95), (10.9, 12.4), (4.2, 12.3)):
            with at(u, v): plant(P, 2.1, 'palm', .28)
        for x, y in ((4.7, 11.7), (10.6, 11.7), (4.7, 7.5)): lantern(x, y)
    hall()
    box(.75, -8.6, -.06, 29.5, 4.2, .055, P['travt'], uv='world', grain=0)


def poolwater():
    if 'poolw' in P: return
    m = plain('poolw', '#1c7f86', .03, coat=1, bump=(5, .25, .02)); P['poolw'] = m


# name, unit, x, y (building coords), start yaw (deg from north, clockwise)
TOUR = {
    'A': dict(floor='typ', pts=[('Гостиная', -1.5, -3.15, 205), ('Кухня', -.35, -.55 - .0, 262), ('Спальня', 1.35, -3.45, 110), ('Ванная', 1.6, -.95, 60)]),
    'B': dict(floor='typ', pts=[('Гостиная', -10.75, -2.25, 232), ('Кухня', -7.9, -2.0, 118), ('Главная спальня', -11.0, 2.15, 215), ('Главная ванная', -11.35, 4.75, 290), ('Вторая спальня', -7.95, 3.0, 335)]),
    'C': dict(floor='typ', pts=[('Гостиная', 8.95, -2.35, 150), ('Кухня', 7.75, -1.2, 235), ('Главная спальня', 12.75, -2.55, 118), ('Вторая спальня', 12.85, 2.75, 50), ('Кабинет-детская', 10.05, 3.05, 330)]),
    'P': dict(floor='top', pts=[('Гостиная', -5.0, -.5, 215), ('Кухня', -3.6, -.05, 110), ('Терраса', -3.75, -6.6, 235), ('Главная спальня', -10.9, -.75, 120), ('Ванная', -10.3, 1.7, 270), ('Вторая спальня', -8.45, 5.3, 250)]),
    'LB': dict(floor='gnd', pts=[('Лобби', 0, -3.0, 330)]),
    'LG': dict(floor='gnd', pts=[('Лаунж', -9.35, -2.0, 125), ('Библиотека', -11.9, 2.35, 60)]),
    'FT': dict(floor='gnd', pts=[('Фитнес', 7.0, -3.35, 95)]),
    'SP': dict(floor='gnd', pts=[('Спа', 8.45, .75, 50)]),
}
