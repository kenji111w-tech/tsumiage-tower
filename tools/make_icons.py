"""① 積み上げタワーのアイコン（オリジナルの図形）: python3 tools/make_icons.py"""
from PIL import Image, ImageDraw
import colorsys, os
S = 2048
img = Image.new("RGB", (S, S))
d = ImageDraw.Draw(img)
top, bot = (40, 30, 90), (255, 150, 90)
for y in range(S):  # 宇宙→夕焼け
    t = y / S
    d.line([0, y, S, y], fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
for x, y, r in [(300, 260, 16), (620, 420, 12), (1700, 300, 18), (1500, 560, 10), (360, 700, 10), (1820, 820, 12)]:
    d.ellipse([x - r, y - r, x + r, y + r], fill="#fff7d0")
ol = "#1a1a2a"
d.rectangle([0, 1850, S, S], fill="#3a7d44")
h = 150; y = 1850
widths = [1100, 1000, 980, 900, 900, 820, 760, 700, 640, 600]
offs = [0, -30, 10, 0, -40, 0, 20, -10, 0, 0]
for i, bw in enumerate(widths):
    r, g, b = colorsys.hls_to_rgb((0.55 + i * 0.045) % 1, 0.62, 0.65)
    cx = S // 2 + offs[i]
    d.rounded_rectangle([cx - bw // 2, y - h, cx + bw // 2, y], radius=20, fill=(int(r * 255), int(g * 255), int(b * 255)), outline=ol, width=28)
    y -= h
# 上で 動いている ブロック
d.rounded_rectangle([1250, y - h - 120, 1850, y - 120], radius=20, fill="#ffe08a", outline=ol, width=28)
d.polygon([(1180, y - 195), (1100, y - 140), (1180, y - 85)], fill="#fff7d0")
out = os.path.join(os.path.dirname(__file__), "..", "icons")
os.makedirs(out, exist_ok=True)
for n in (180, 192, 512):
    img.resize((n, n), Image.LANCZOS).save(os.path.join(out, f"icon-{n}.png"), optimize=True)
print("ok")
