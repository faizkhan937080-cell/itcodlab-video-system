"""Derived logo: crop artwork of brand/integrity-logo-v2.png (x63-183,y84-124), 4x Lanczos, white -> alpha (colour-to-alpha), colours kept. Original untouched."""
from PIL import Image
import numpy as np
im = Image.open("remotion/public/brand/integrity-logo-v2.png").convert("RGB").crop((63, 84, 183, 124))
im = im.resize((im.width * 4, im.height * 4), Image.LANCZOS)
a = np.asarray(im).astype(np.float32)
alpha = np.clip((255 - a).max(axis=2) / 255, 0, 1)
alpha = np.clip((alpha - 0.04) / 0.96, 0, 1)
rgb = np.where(alpha[..., None] > 0.01, (a - 255 * (1 - alpha[..., None])) / np.maximum(alpha[..., None], 0.01), 0)
out = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
Image.fromarray(out, "RGBA").save("remotion/public/brand/integrity-logo-v2-clear.png")
print(out.shape)
