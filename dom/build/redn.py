"""Stronger clean-up of a baked lightmap: python redn.py SITE  (reads lm_<G>.npy, writes lm_<G>.webp)."""
import os, sys, cv2, numpy as np
OUT = os.environ['OUT']; G = sys.argv[1]; RNG = 6
a = np.load(f'{OUT}/lm_{G}.npy').astype(np.float32)
l = np.log2(np.maximum(a, 2e-3)); m = cv2.medianBlur(l, 5)
for r, s in ((9, .9), (9, .5), (5, .3)): m = cv2.bilateralFilter(m, r, s, r / 2)
a = 2 ** m
cv2.imwrite(f'{OUT}/lm_{G}.webp', (np.clip(a / RNG, 0, 1) ** (1 / 2.2) * 255 + .5)[..., ::-1].astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 90]); print('DONE', G)
