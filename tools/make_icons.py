"""タワースタックのアイコン（オリジナルの図形）: python3 tools/make_icons.py"""
from PIL import Image, ImageDraw
import colorsys, os
S = 1024
img = Image.new("RGB", (S, S))
d = ImageDraw.Draw(img)
top, bot = (6, 8, 14), (40, 52, 80)
for y in range(S):
    t = y / S
    d.line([0, y, S, y], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360, l, s)
    return (int(r * 255), int(g * 255), int(b * 255))
h, dx, dy = 78, 44, 34
y = 900
widths = [560, 540, 540, 500, 480, 480, 440]
offs = [0, -12, 6, 0, -16, 4, 0]
for i, bw in enumerate(widths):
    hue = 178 + i * 4
    x0 = S // 2 - bw // 2 + offs[i] - dx // 2
    x1 = x0 + bw
    d.polygon([(x0, y - h), (x0 + dx, y - h - dy), (x1 + dx, y - h - dy), (x1, y - h)], fill=hsl(hue, .5, .70))
    d.polygon([(x1, y - h), (x1 + dx, y - h - dy), (x1 + dx, y - dy), (x1, y)], fill=hsl(hue, .45, .28))
    d.rectangle([x0, y - h, x1, y], fill=hsl(hue, .5, .47))
    y -= h
# 動く金色の ブロック
x0, x1, yy = 520, 900, y - 80
d.polygon([(x0, yy - h), (x0 + dx, yy - h - dy), (x1 + dx, yy - h - dy), (x1, yy - h)], fill=(242, 193, 78))
d.polygon([(x1, yy - h), (x1 + dx, yy - h - dy), (x1 + dx, yy - dy), (x1, yy)], fill=(122, 93, 26))
d.rectangle([x0, yy - h, x1, yy], fill=(201, 154, 46))
d.rectangle([0, 900, S, S], fill=(6, 8, 11))
d.rectangle([0, 900, S, 906], fill=(58, 214, 197))
out = os.path.join(os.path.dirname(__file__), "..", "icons")
os.makedirs(out, exist_ok=True)
for n in (180, 192, 512):
    img.resize((n, n), Image.LANCZOS).save(os.path.join(out, f"icon-{n}.png"), optimize=True)
print("ok")
