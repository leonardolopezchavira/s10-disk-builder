"""Makes the Mac app icon (desktop/build/icon.png, 1024 x 1024, transparent corners)
from the artwork in desktop/build/icon-source.jpg.

The source shows the icon body on a light background. This script cuts the body out
along its rounded edge, scales it to the macOS icon grid (824 px body, 100 px margin)
and adds a soft shadow. Edit BODY / RADIUS if the artwork changes."""
import sys
import numpy as np
import cv2

SRC = sys.argv[1] if len(sys.argv) > 1 else "desktop/build/icon-source.jpg"
OUT = sys.argv[2] if len(sys.argv) > 2 else "desktop/build/icon.png"
BODY = (146, 147, 878, 878)      # left, top, right, bottom of the icon body in the source
RADIUS = 150                     # corner radius in the source
SS = 4                           # supersampling for a smooth mask edge

def rounded_mask(w, h, r):
    m = np.zeros((h * SS, w * SS), np.uint8)
    R = r * SS
    cv2.rectangle(m, (R, 0), (w * SS - R, h * SS), 255, -1)
    cv2.rectangle(m, (0, R), (w * SS, h * SS - R), 255, -1)
    for cx, cy in [(R, R), (w * SS - R, R), (R, h * SS - R), (w * SS - R, h * SS - R)]:
        cv2.circle(m, (cx, cy), R, 255, -1, lineType=cv2.LINE_AA)
    return cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA)

src = cv2.imread(SRC, cv2.IMREAD_COLOR)
l, t, r, b = BODY
body = src[t:b, l:r]
size, margin = 824, 100
scale = size / body.shape[1]
body = cv2.resize(body, (size, size), interpolation=cv2.INTER_LANCZOS4)
mask = rounded_mask(size, size, round(RADIUS * scale))

S = 1024
out = np.zeros((S, S, 4), np.uint8)
# soft shadow under the body
sh = np.zeros((S, S), np.uint8)
sh[margin + 12:margin + 12 + size, margin:margin + size] = mask
sh = cv2.GaussianBlur(sh, (0, 0), 14)
out[..., 3] = (sh.astype(np.float32) * 0.35).astype(np.uint8)
# body over the shadow
a = mask.astype(np.float32)[..., None] / 255
region = out[margin:margin + size, margin:margin + size]
bgr = body.astype(np.float32)
base_a = region[..., 3:4].astype(np.float32) / 255
new_a = a + base_a * (1 - a)
col = (bgr * a) / np.maximum(new_a, 1e-6)
region[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
region[..., 3] = np.clip(new_a[..., 0] * 255, 0, 255).astype(np.uint8)
cv2.imwrite(OUT, out)
print("wrote", OUT)
