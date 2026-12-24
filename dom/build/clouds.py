"""Four ray-marched cumulus sprites lit by the low sun, packed 2x2 with alpha."""
import numpy as np, cv2, sys
from scipy.ndimage import zoom, gaussian_filter
S = 224; A = np.zeros((S * 2, S * 2 * 2, 4), np.float32); g = np.linspace(-1, 1, S); X = np.linspace(-1, 1, S * 2)
y, x, z = np.meshgrid(-g, X, np.linspace(-1, 1, 72), indexing='ij'); x, y, z = x.astype('f4'), y.astype('f4'), z.astype('f4')
for k in range(4):
    r = np.random.RandomState(k + 3); n = 0
    for o, a in ((5, .5), (11, .27), (24, .16), (50, .09)): q = r.rand(o + 2, 2 * o + 2, max(4, o // 2)).astype('f4'); n = n + a * zoom(q, (S / q.shape[0], 2 * S / q.shape[1], 72 / q.shape[2]), order=1)[:S, :2 * S, :72]
    b = np.full_like(x, -9)
    for _ in range(13):
        cx = r.uniform(-.62, .62); rad = r.uniform(.2, .42) * (1 - .5 * abs(cx)); cy = r.uniform(-.38, .12) * (1 - abs(cx)); b = np.maximum(b, 1 - np.sqrt(((x - cx) / 1.15) ** 2 + ((y - cy)) ** 2 + ((z - r.uniform(-.35, .35)) / 1.2) ** 2) / rad)
    d = np.clip(b * 1.25 + (n - .5) * 2.7, 0, 1) * np.clip((y + .62) * 5, 0, 1) * np.clip((1 - np.abs(x)) * 6, 0, 1) * np.clip((1 - np.abs(y)) * 6, 0, 1); d = d ** .8 * .16
    sh = d + .6 * np.roll(d, 3, 1); L = np.exp(-.55 * np.cumsum(sh, 1)); up = np.exp(-.42 * np.cumsum(d, 0))   # sun from the left, sky from above
    T = np.concatenate([np.ones((S, 2 * S, 1), 'f4'), np.exp(-np.cumsum(d, 2))[:, :, :-1]], 2); w = T * (1 - np.exp(-d))
    col = L[..., None] * np.array([1.5, .70, .38]) + up[..., None] * np.array([.30, .31, .52]) + np.array([.12, .09, .16]); c = (w[..., None] * col).sum(2); a = w.sum(2); c = c / np.maximum(a, 1e-3)[..., None]
    A[(k // 2) * S:(k // 2 + 1) * S, (k % 2) * 2 * S:(k % 2 + 1) * 2 * S] = np.dstack([c, a])
c = np.clip(A[..., :3] / 1.9, 0, 1) ** (1 / 2.2); im = np.dstack([c[..., ::-1], A[..., 3]]); cv2.imwrite(sys.argv[1] + '/clouds.webp', (im * 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90])
bg = np.array([.42, .27, .30]); t = A[..., 3:]; cv2.imwrite(sys.argv[1] + '/clouds_t.jpg', (255 * (np.clip(A[..., :3], 0, 1) ** (1 / 2.2) * t + bg * (1 - t)))[..., ::-1])
