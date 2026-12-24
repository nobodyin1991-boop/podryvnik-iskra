"""Dusk sky painted with numpy. The same image lights the Blender renders and fills the web scene."""
import numpy as np, cv2, sys
def fbm(x, y, oct=6, seed=1):
    rs = np.random.RandomState(seed); out = 0; a = .5; t = 0
    for o in range(oct):
        g = rs.rand(256, 256).astype(np.float32); fx, fy = np.floor(x), np.floor(y); u, v = x - fx, y - fy
        u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); i, j = fx.astype(int) & 255, fy.astype(int) & 255; i1, j1 = (i + 1) & 255, (j + 1) & 255
        out = out + a * ((g[j, i] * (1 - u) + g[j, i1] * u) * (1 - v) + (g[j1, i] * (1 - u) + g[j1, i1] * u) * v); t += a; a *= .5; x, y = x * 2.03 + 7.1, y * 2.03 + 3.3
    return out / t
def sky(W=4096):
    H = W // 2; u = (np.arange(W) + .5) / W; v = 1 - (np.arange(H) + .5) / H
    az = -(u - .5) * 2 * np.pi; el = (v - .5) * np.pi
    az, el = np.meshgrid(az.astype(np.float32), el.astype(np.float32)); X, Y, Z = np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)
    s = np.radians(212); sd = X * np.cos(s) + Y * np.sin(s); near = np.clip(sd * .5 + .5, 0, 1) ** 2.2   # the sun has set over the sea, west-southwest
    e = np.clip(Z, 0, 1)
    def g(stops):
        p = [q[0] for q in stops]; return np.stack([np.interp(e, p, [q[1][c] for q in stops]) for c in range(3)], -1)
    warm = g([(0, (1.55, .62, .20)), (.05, (1.30, .52, .22)), (.13, (.78, .40, .32)), (.27, (.36, .28, .40)), (.5, (.12, .16, .33)), (1, (.045, .085, .22))])
    cool = g([(0, (.36, .27, .33)), (.06, (.34, .26, .36)), (.16, (.19, .20, .36)), (.35, (.09, .13, .29)), (.6, (.055, .095, .24)), (1, (.045, .085, .22))])
    c = cool + (warm - cool) * near[..., None]
    k = 1 / (e + .07); cx, cy = X * k, Y * k
    d = fbm(cx * .85 + 20, cy * 2.1 + 9, 7, 3) + .35 * (fbm(cx * 3 + 5, cy * 7, 4, 5) - .5); m = np.clip((d - .5) * 3.6, 0, 1) * np.clip(e * 14, 0, 1) * (1 - .55 * e); m = m * m * (3 - 2 * m)
    lit = np.array([1.35, .50, .26]) * (near ** 1.3)[..., None] + np.array([.24, .17, .26]) * (1 - near)[..., None]
    thick = np.clip((d - .62) * 4, 0, 1)[..., None]; cl = lit * (1 - .62 * thick) + np.array([.10, .085, .16]) * .8 * thick
    c = c * (1 - .78 * m[..., None]) + cl * .78 * m[..., None]
    b = Z < 0; gr = np.array([.05, .05, .075]) + np.array([.55, .22, .10]) * (near * np.clip(1 + Z * 9, 0, 1))[..., None]; c[b] = gr[b]
    return c.astype(np.float32)
if __name__ == '__main__':
    o = sys.argv[1]; c = sky(); cv2.imwrite(o + '/sky.hdr', c[..., ::-1])
    print(c.max(), c[:1024].mean((0, 1)))
