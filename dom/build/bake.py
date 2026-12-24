"""Bake dusk light with Cycles and write the exterior for the web page.
python bake.py lm BLD|SITE   -> lm_<group>.webp      python bake.py vc PROP|LEAF|OUT  -> geometry with light per vertex"""
import sys, os, json, time, struct
import numpy as np, cv2
import exter; from exter import *
RNG = 6.0


def join(objs, name):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in objs:
        for md in o.modifiers: o.modifiers.remove(md)
        o.select_set(True)
        for l in o.data.uv_layers: l.name = 'UVMap'
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = name; return o


def matinfo(m):
    d = dict(name=m.name); n = m.node_tree.nodes; b = next((x for x in n if x.type == 'BSDF_PRINCIPLED'), None); e = next((x for x in n if x.type == 'EMISSION'), None)
    avg = {'oakf': '#a47c56', 'walnut': '#543624', 'canvas': '#e9dfcd', 'bark': '#5d4a38', 'pot': '#cdbfa9'}
    if m.get('elev'): d['elev'] = m['elev']
    elif e: d['emit'] = [round(c * e.inputs[1].default_value, 3) for c in e.inputs[0].default_value[:3]]
    elif b:
        d['color'] = [round(c, 4) for c in (lib._hex(avg[m.name]) if m.name in avg else b.inputs['Base Color'].default_value)[:3]]; d['rough'] = round(b.inputs['Roughness'].default_value, 2); d['metal'] = round(b.inputs['Metallic'].default_value, 2)
        if m.get('tex'): d['tex'] = m['tex']; d['size'] = [m['sx'], m['sy']]
    return d


def write(o, name, vc=False, lm=False):
    me = o.data; me.calc_loop_triangles(); nl = len(me.loops)
    def get(col, attr, k, dt=np.float32): a = np.empty(len(col) * k, dt); col.foreach_get(attr, a); return a.reshape(-1, k) if k > 1 else a
    vi = get(me.loops, 'vertex_index', 1, np.int32); co = get(me.vertices, 'co', 3)[vi]; no = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', no); no = no.reshape(-1, 3)
    uv = np.empty(nl * 2, np.float32); me.uv_layers['UVMap'].uv.foreach_get('vector', uv); uv = uv.reshape(-1, 2)
    l2 = np.zeros((nl, 2), np.float32)
    if lm: a = np.empty(nl * 2, np.float32); me.uv_layers['LM'].uv.foreach_get('vector', a); l2 = a.reshape(-1, 2)
    cl = np.zeros((nl, 3), np.float32)
    if vc: a = np.empty(nl * 4, np.float32); me.color_attributes['VC'].data.foreach_get('color', a); cl = a.reshape(-1, 4)[:, :3]
    if vc and name == 'PROP':   # per-vertex light is noisy on dense soft furniture: average it over ~20 cm of similarly facing surface
        from scipy.spatial import cKDTree
        k_ = np.concatenate([np.round(co / .05), np.round(no * 1.5)], 1).astype(np.int32); _, r_, v_ = np.unique(k_, axis=0, return_index=True, return_inverse=True); v_ = v_.ravel(); n_ = len(r_); ct = np.bincount(v_, minlength=n_)
        P_ = np.stack([np.bincount(v_, co[:, i], n_) / ct for i in range(3)], 1); N_ = no[r_]; C_ = np.stack([np.bincount(v_, cl[:, i], n_) / ct for i in range(3)], 1)
        d_, j_ = cKDTree(P_).query(P_, k=24, distance_upper_bound=.22); ok = j_ < n_; j_ = np.where(ok, j_, 0); lum = C_[j_].mean(-1)
        w_ = ok * np.exp(-(np.where(ok, d_, 0) / .12) ** 2) * np.clip((N_[j_] * N_[:, None]).sum(-1), .02, 1) ** 2 * (lum + .01) ** .7
        cl = ((C_[j_] * w_[..., None]).sum(1) / w_.sum(1, keepdims=True))[v_]
    tr = get(me.loop_triangles, 'loops', 3, np.int32); mi = get(me.loop_triangles, 'material_index', 1, np.int32); out = []; blob = b''
    for k, slot in enumerate(o.material_slots):
        t = tr[mi == k]
        if not len(t): continue
        L = t.ravel(); m = matinfo(slot.material); u = uv[L].copy()
        if m.get('tex'): u /= np.array(m['size'], np.float32)
        c0 = co[L]; lo, hi = c0.min(0), c0.max(0); sc = np.maximum(hi - lo, 1e-4); uo = np.floor(u.min(0)); us = max(1e-4, float((u - uo).max()))
        rec = np.zeros(len(L), dtype=[('p', '<u2', 4), ('n', 'i1', 4), ('u', '<u2', 2), ('x', '<u2', 4)])
        rec['p'][:, :3] = np.round((c0 - lo) / sc * 65535); rec['n'][:, :3] = np.round(np.clip(no[L], -1, 1) * 127); rec['u'] = np.round((u - uo) / us * 65535)
        if vc:   # one colour per position and rough facing: corners keep their contrast, smooth surfaces share vertices
            if not m.get('tex'): rec['u'] = 0
            rec['n'] = np.round(rec['n'] / 127 * 1.2)
            if name == 'LEAF': rec['n'] = 0
            q, inv = np.unique(rec, return_inverse=True); inv = inv.ravel(); ct = np.bincount(inv, minlength=len(q)); q['n'] = 0
            for k_ in range(3): q['x'][:, k_] = np.round(np.clip(np.bincount(inv, cl[L][:, k_], len(q)) / ct / RNG, 0, 1) * 65535)
        else: rec['x'][:, :2] = np.round(np.clip(l2[L], 0, 1) * 65535); q, inv = np.unique(rec, return_inverse=True); inv = inv.ravel()
        inv = inv.astype('<u4'); it = '<u2' if len(q) < 65536 else '<u4'; ib = inv.astype(it).tobytes(); ib += b'\0' * (-len(ib) % 4)
        m.update(group=name, vc=vc, n=len(q), i=len(inv), i32=it == '<u4', off=len(blob), ioff=len(blob) + q.nbytes, lo=[round(float(x), 4) for x in lo], sc=[round(float(x), 4) for x in sc], uo=[float(x) for x in uo], us=round(us, 5)); blob += q.tobytes() + ib; out.append(m)
    open(f'{OUT}/g_{name}.bin', 'wb').write(blob); json.dump(out, open(f'{OUT}/g_{name}.json', 'w')); print('WROTE', name, len(blob) // 1024, 'KB', sum(m['n'] for m in out), 'verts', sum(m['i'] for m in out) // 3, 'tris', flush=True)


def denoise(a):
    """Edge-aware smoothing in log space (the bake has no denoiser of its own)."""
    l = np.log2(np.maximum(a, 1e-4)).astype(np.float32)
    for r, s in ((7, .45), (5, .25)): l = cv2.bilateralFilter(l, r, s, r / 2)
    return 2 ** l


if __name__ == '__main__':
    mode, G = sys.argv[1:3]; t0 = time.time(); s = build(); cols = bpy.data.collections
    s.cycles.samples = int(os.environ.get('SPP', 32)); s.cycles.use_denoising = False; s.cycles.use_adaptive_sampling = False; bk = s.render.bake; bk.use_pass_direct = bk.use_pass_indirect = True; bk.use_pass_color = False; bk.margin = 6
    c = cols[G]; spec = [o for o in c.objects if o.type == 'MESH' and (o.name.startswith('GLASS') or o.name.startswith('ELEV'))]; em = [o for o in c.objects if o.type == 'MESH' and o not in spec and o.data.materials[0].name in ('ledx', 'bulbx', 'fire', 'shade', 'bulb', 'led')]; ob = [o for o in c.objects if o.type == 'MESH' and o not in spec and o not in em]
    for nm, L in (('glass', [o for o in spec if o.name.startswith('GLASS')]), ('elev', [o for o in spec if o.name.startswith('ELEV')]), ('emit', em)):
        if L and mode != 'skip':
            dup = []
            for o in L: q = o.copy(); q.data = o.data.copy(); c.objects.link(q); dup.append(q)
            d = join(dup, nm); write(d, f'{G}_{nm}'); bpy.data.objects.remove(d)
    o = join(ob, G)
    if G == 'SITE':   # undersides are never seen
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z < -.9], context='FACES'); bm.to_mesh(o.data); bm.free()
    if mode == 'lm':
        N = int(os.environ.get('N', 3072)); me = o.data; me.uv_layers.new(name='LM'); me.uv_layers.active = me.uv_layers['LM']
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=radians(60), island_margin=.0012, margin_method='FRACTION'); bpy.ops.object.mode_set(mode='OBJECT')
        write(o, G, lm=True); im = bpy.data.images.new('LM', N, N, float_buffer=True, alpha=False)
        for sl in o.material_slots: n = sl.material.node_tree.nodes; t = n.new('ShaderNodeTexImage'); t.image = im; n.active = t; [setattr(x, 'select', x == t) for x in n]
        if os.environ.get('DRY'): sys.exit()
        bpy.ops.object.bake(type='DIFFUSE'); a = np.empty(N * N * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(N, N, 4)[::-1, :, :3]; np.save(f'{OUT}/lm_{G}.npy', a.astype(np.float16)); a = denoise(a)
        cv2.imwrite(f'{OUT}/lm_{G}.webp', (np.clip(a / RNG, 0, 1) ** (1 / 2.2) * 255 + .5)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); print('MEAN', a.mean((0, 1)), a.max())
    else:
        o.data.color_attributes.new('VC', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = o.data.color_attributes['VC']; bk.target = 'VERTEX_COLORS'
        bpy.ops.object.bake(type='DIFFUSE', target='VERTEX_COLORS'); write(o, G, vc=True)
    json.dump(dict(glow=GLOWS, box=BOX, lv=LV, roof=ROOF, rng=RNG), open(f'{OUT}/ext.json', 'w')); print('DONE bake', G, round(time.time() - t0), 's', flush=True)
