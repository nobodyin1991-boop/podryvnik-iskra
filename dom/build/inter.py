"""Interior renders: python inter.py plan|pano|persp <floor> ... Output goes to $OUT."""
import sys, os, json, time
import numpy as np
from lib import *; import lib, apts
from apts import P, TOUR
OUT = os.environ.get('OUT', '.'); Z = {'gnd': .3, 'typ': 7.8, 'top': 14.8}


def scene(fl, env=True):
    reset(); apts.prep(); apts.poolwater(); coll('MAIN'); {'gnd': apts.first, 'typ': apts.typical, 'top': apts.fifth}[fl]()
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
    c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.sample_clamp_direct = 0; c.blur_glossy = 1
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
    bg = next(x for x in n if x.type == 'BACKGROUND'); t = n.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(os.path.join(OUT, 'sky.hdr')); l.new(t.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
    if env:
        coll('ENV'); z = -Z[fl]
        m = plain('sea', '#06121c', .09, bump=(.35, .55, .5)); box(0, -2060, z - 5.2, 6000, 4000, .2, m, uv='world')
        g = plain('ground', '#22271c', .9); box(0, 200, z - .3, 1200, 520, .2, g); box(0, -22, z - .28, 60, 30, .25, P['travt'], uv='world', grain=0)
        box(1, -21, z + .02, 22, 7, .02, P['poolw'], uv='world'); [point(x, -21, z + .5, 60, (.3, .85, .85), .6) for x in (-7, -1, 5, 10)]
        for i in range(260):
            a = R.uniform(-.45, 3.6); d = R.uniform(300, 900); x, y = cos(a) * d, sin(a) * d
            if y < -40: continue
            box(x, y, z + R.uniform(0, 26), 2, 2, 1.3, P['shade'])
        for i in range(120): x = R.uniform(-1500, -500); box(x, -900 - R.random() * 60 + (x + 500) * .3, z + R.uniform(2, 24), 3, 3, 2, P['shade'])
        coll('MAIN')
    return s


def save(s, name, w, h, spp, q=88):
    s.render.resolution_x = w; s.render.resolution_y = h; s.cycles.samples = spp; f = s.render.image_settings
    f.media_type = 'IMAGE'
    if s.render.film_transparent: f.file_format = 'WEBP'; f.color_mode = 'RGBA'; ext = '.webp'
    else: f.file_format = 'JPEG'; f.color_mode = 'RGB'; ext = '.jpg'
    f.quality = q; s.render.filepath = os.path.join(OUT, name + ext); t = time.time(); bpy.ops.render.render(write_still=True); print('DONE', name, round(time.time() - t), 's', flush=True)


RECT = {'A': (-4, -6.5, 4, .6), 'B': (-14, -6.5, -4, 6.5), 'C': (4, -6.5, 15.5, 6.5), 'P': (-12, -4.5, 0, 6.5), 'LB': (-14, -6.5, 15.5, 6.5), 'LG': (-14, -6.5, 4, 6.5), 'FT': (4, -6.5, 15.5, 6.5), 'SP': (4, -6.5, 15.5, 6.5)}


def isolate(u, strict=False):
    """Hide everything indoors that belongs to the other units: fewer lights to sample, less noise."""
    a = RECT[u]; b = (-12, -4.5, 12, 6.5) if u == 'P' else (-14, -6.5, 15.5, 6.5)
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'LIGHT') or o.name == 'sun': continue
        if o.type == 'MESH':
            v = o.data.vertices; n = len(v)
            if not n: continue
            xs = [q.co.x for q in v]; ys = [q.co.y for q in v]; x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        else: x0 = x1 = o.location.x; y0 = y1 = o.location.y
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if strict:
            o.hide_render = not (a[0] - .25 < cx < a[2] + .25 and a[1] - .25 < cy < a[3] + .25) or (x1 - x0) > (a[2] - a[0]) + 1.5; continue
        inside = b[0] < cx < b[2] and b[1] < cy < b[3]
        o.hide_render = inside and (x1 < a[0] - .12 or x0 > a[2] + .12 or y1 < a[1] - .12 or y0 > a[3] + .12)


def cam(s, loc, rot, **k):
    d = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', d); s.collection.objects.link(o); o.location = loc; o.rotation_euler = [radians(r) for r in rot]; s.camera = o; d.clip_start = .02; d.clip_end = 9000
    for a, b in k.items(): setattr(d, a, b)
    return o


if __name__ == '__main__':
    mode, fl = sys.argv[1:3]
    if mode == 'persp':
        s = scene(fl); s.view_settings.exposure = float(os.environ.get('EV', .75))
        for a in sys.argv[3:]:
            n, x, y, yaw = a.split(','); cam(s, (float(x), float(y), 1.5), (88, 0, -float(yaw)), lens=17); save(s, n, 960, 600, 48)
    if mode == 'pano':
        s = scene(fl); s.view_settings.exposure = float(os.environ.get('EV', .75)); W = int(os.environ.get('W', 3072)); only = sys.argv[3:]
        for u, d in TOUR.items():
            if d['floor'] != fl: continue
            for i, (nm, x, y, yaw) in enumerate(d['pts']):
                k = f'{u}{i}'
                if only and k not in only: continue
                isolate(u); cam(s, (x, y, 1.55), (90, 0, 0), type='PANO', panorama_type='EQUIRECTANGULAR'); save(s, 'p_' + k, W, W // 2, int(os.environ.get('SPP', 64)), 86)

    if mode in ('plan', 'doll'):
        from bpy_extras.object_utils import world_to_camera_view as proj
        s = scene(fl, False); bpy.data.collections['CEIL'].hide_render = True; s.render.film_transparent = True; s.view_settings.exposure = .1; s.view_settings.look = 'AgX - Medium High Contrast'
        w = s.world.node_tree; bg = next(x for x in w.nodes if x.type == 'BACKGROUND'); w.links.remove(bg.inputs[0].links[0]); bg.inputs[0].default_value = (1, .93, .85, 1); bg.inputs[1].default_value = .75
        d = bpy.data.lights.new('sun', 'SUN'); d.energy = 2.4; d.angle = .35; d.color = (1, .86, .68); o = bpy.data.objects.new('sun', d); o.rotation_euler = (radians(34), radians(-24), 0); s.collection.objects.link(o)
        for l in bpy.data.lights:
            if l.type == 'POINT': l.energy *= .55
        if mode == 'plan':
            W, Hh, h = 33.4, 19.4, 80; cam(s, (.75, -1.05, h), (0, 0, 0), sensor_width=36, lens=36 * h / W); save(s, 'plan_' + fl, 3072, round(3072 * Hh / W), 20, 88)
        else:
            f = os.path.join(OUT, 'doll_' + fl + '.json'); J = {}
            for u, d in TOUR.items():
                if d['floor'] != fl or (sys.argv[3:] and u not in sys.argv[3:]): continue
                a = list({'LB': (-4, -6.5, 4, .6), 'LG': (-14, -6.5, -4, 6.5), 'FT': (4, -6.5, 15.5, -.2), 'SP': (4, -.2, 15.5, 6.5)}.get(u, RECT[u]))
                if fl == 'typ': a[1] -= 2.4
                if fl == 'top': a[1] -= 4.3; a[0] -= 2.1
                RECT[u] = a; isolate(u, True); cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2; el = radians(60); D = 60; ln = 150
                o = cam(s, (cx, cy - cos(el) * D, 1 + sin(el) * D), (30, 0, 0), sensor_width=36, lens=ln); s.render.resolution_x = 2000; s.render.resolution_y = 1500
                bpy.context.view_layer.update(); q = [proj(s, o, Vector((x, y, z))) for x in (a[0] - .2, a[2] + .2) for y in (a[1] - .2, a[3] + .2) for z in (0, 3)]
                x0, x1, y0, y1 = min(v.x for v in q), max(v.x for v in q), min(v.y for v in q), max(v.y for v in q); k = 1.03
                pw, ph = (x1 - x0) * 2000 * k, (y1 - y0) * 1500 * k; sc = 1900 / max(pw, ph * 1.2); rw, rh = int(pw * sc), int(ph * sc)
                r = s.render; r.use_border = r.use_crop_to_border = False; o.data.lens = ln * 1  # frame exactly by shifting and widening the sensor
                o.data.sensor_fit = 'HORIZONTAL'; o.data.sensor_width = 36 * (x1 - x0) * k; o.data.shift_x = ((x0 + x1) / 2 - .5) / ((x1 - x0) * k); o.data.shift_y = ((y0 + y1) / 2 - .5) * .75 / ((x1 - x0) * k); r.resolution_x, r.resolution_y = rw, rh
                bpy.context.view_layer.update(); J[u] = dict(w=rw, h=rh, pts=[[round(v.x, 4), round(1 - v.y, 4)] for v in (proj(s, o, Vector((x, y, .02))) for _, x, y, _ in d['pts'])]); print(u, J[u], flush=True)
                if not os.environ.get('DRY'): save(s, 'doll_' + u, rw, rh, 20, 88)
                json.dump(J, open(f, 'w'))
    if mode == 'elev':
        s = scene(fl); s.view_settings.exposure = .3
        x0, y0, x1, y1 = (-12, -4.5, 12, 6.5) if fl == 'top' else (-14, -6.5, 15.5, 6.5); e = .06
        for k, loc, yaw, w in (('S', ((x0 + x1) / 2, y0 + e, 1.475), 0, x1 - x0), ('N', ((x0 + x1) / 2, y1 - e, 1.475), 180, x1 - x0), ('W', (x0 + e, (y0 + y1) / 2, 1.475), -90, y1 - y0), ('E', (x1 - e, (y0 + y1) / 2, 1.475), 90, y1 - y0)):
            if fl == 'top' and k == 'E': continue
            c = cam(s, loc, (90, 0, yaw), type='ORTHO', ortho_scale=w); c.data.clip_start = .001; save(s, 'el_' + fl + k, int(w * 72), int(2.95 * 72), 24, 84)

    if mode == 'depth':
        # distance to the first solid surface in every direction: lets the viewer really move between two panoramas
        s = scene(fl); dg = bpy.context.evaluated_depsgraph_get(); W, Hh = 192, 96
        for u, d in TOUR.items():
            if d['floor'] != fl: continue
            for i, (nm, x, y, yaw) in enumerate(d['pts']):
                D = np.zeros((Hh + 1, W), np.uint16); O = Vector((x, y, 1.55))
                for j in range(Hh + 1):
                    el = pi / 2 - pi * j / Hh
                    for k in range(W):
                        a = 2 * pi * (k / W - .5); v = Vector((sin(a) * cos(el), cos(a) * cos(el), sin(el))); p = O.copy(); dist = 60
                        for _ in range(8):
                            ok, loc, n, fi, ob, mx = s.ray_cast(dg, p, v)
                            if not ok: break
                            if ob.data.materials and ob.data.materials[0].name in ('glass', 'sheer', 'shower'): p = loc + v * .004; continue
                            dist = min(60, (loc - O).length); break
                        D[j, k] = round(dist * 1000)
                D.astype('<u2').tofile(f'{OUT}/d_{u}{i}.bin')
        print('DONE depth', fl)
