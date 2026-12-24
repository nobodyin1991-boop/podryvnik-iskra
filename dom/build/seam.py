"""Hide the seam behind the viewer: spread the left/right edge difference of each panorama over a wide ramp."""
import glob, os, cv2, numpy as np
OUT = os.environ['OUT']; os.makedirs(OUT + '/web', exist_ok=True)
for f in sorted(glob.glob(OUT + '/p_*.jpg')):
    o = OUT + '/web/' + os.path.basename(f)
    if os.path.exists(o) and os.path.getmtime(o) > os.path.getmtime(f): continue
    a = cv2.imread(f).astype(np.float32); h, w = a.shape[:2]; k = w // 24
    d = (a[:, :3].mean(1) - a[:, -3:].mean(1))[:, None]; d = cv2.GaussianBlur(d, (1, 2 * (h // 60) + 1), h / 150).reshape(h, 1, 3)
    r = (.5 * (1 - np.arange(k) / k) ** 2)[None, :, None]; a[:, :k] -= d * r; a[:, -k:] += d * r[:, ::-1]
    cv2.imwrite(o, np.clip(a + .5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 88, cv2.IMWRITE_JPEG_PROGRESSIVE, 1, cv2.IMWRITE_JPEG_OPTIMIZE, 1]); print(os.path.basename(f), a.shape)
