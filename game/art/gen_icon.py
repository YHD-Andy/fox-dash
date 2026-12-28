"""
gen_icon.py v11 — 《雪狐快跑》像素游戏图标 (128x128) — 原图直接换色版

v11 (用户: "完全照着参考图的外轮廓, 不要自己臆想"):
- 彻底放弃手画形状: 对参考图逐像素换色 (材质映射), 轮廓/五官/阴影 100% 原图
- flood-fill 提取角色 (封闭浅色=角色一部分), 腐蚀1px去AA毛边
- 材质映射: 橙毛(亮)->雪狐白, 橙毛(暗)->蓝灰阴影白, 黑(描边/眼/鼻/嘴)->深navy,
  封闭白(口鼻/脸颊/眼高光)->奶油白, 耳部浅灰(内耳高光)->粉, 颌下灰->冷灰阴影
- 原生分辨率换色 -> LANCZOS 缩到 112x112 (平滑高保真) -> 合成到星空
- 无围巾/无腮红等臆想添加物 (纯参考图)
输出: art/out/icon.png + 审阅图 + 换色原图调试
"""
import os, sys
import numpy as np
from collections import deque
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(__file__))
from common import PAL

S = 128
REF = os.environ.get("FOX_REF_ICON",
                     os.path.expanduser("~/.hermes/profiles/game/cache/"
                                        "documents/native-inputs/"
                                        "b61a9939b7759c1f474fae11f8cfa901dba272f2b9436593a50176ee526c11cf/"
                                        "dashboard_20261218_113308_0b743101_2026-12-18_2.23.15.png"))
OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)

BORDER = (20, 16, 40)
DARK   = PAL["fox_outline"]    # (34,27,58)  描边/眼/鼻/嘴
WHITE  = PAL["fox_white"]      # (244,246,252) 亮部皮毛
SHADE  = PAL["fox_light"]      # (216,224,242) 暗部皮毛阴影
CREAM  = (250, 246, 234)       # 口鼻/脸颊/眼高光 (暖白)
PINK   = PAL["fox_pink"]       # (240,186,202) 内耳
GRAYSH = (208, 215, 236)       # 颌下灰面 -> 冷灰阴影 (调柔, 避免显杂线)

# ===========================================================================
# 1) 提取角色剪影 (flood-fill: 边缘可达浅色=背景; 封闭浅色=角色)
# ===========================================================================
ref = Image.open(REF).convert("RGB")
ra = np.array(ref).astype(int)
RH, RW, _ = ra.shape
mx = ra.max(2); mn = ra.min(2)
bglike = (mn > 222) & ((mx - mn) < 20)

reach = np.zeros((RH, RW), bool)
dq = deque()
for x in range(RW):
    for y in (0, RH - 1):
        if bglike[y, x]:
            reach[y, x] = True; dq.append((y, x))
for y in range(RH):
    for x in (0, RW - 1):
        if bglike[y, x] and not reach[y, x]:
            reach[y, x] = True; dq.append((y, x))
while dq:
    y, x = dq.popleft()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ny, nx = y + dy, x + dx
        if 0 <= ny < RH and 0 <= nx < RW and bglike[ny, nx] and not reach[ny, nx]:
            reach[ny, nx] = True; dq.append((ny, nx))

char = ~reach
# 去主连通域之外的噪点 + 腐蚀1px去AA毛边
char_img = Image.fromarray((char * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
char = np.array(char_img) > 127
# 只留最大连通域
seen = np.zeros_like(char)
best, best_n = None, 0
for y in range(RH):
    for x in range(RW):
        if char[y, x] and not seen[y, x]:
            pts = []; dq2 = deque([(y, x)]); seen[y, x] = True
            while dq2:
                cy, cx = dq2.popleft(); pts.append((cy, cx))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < RH and 0 <= nx < RW and char[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True; dq2.append((ny, nx))
            if len(pts) > best_n:
                best_n, best = len(pts), np.array(pts)
char2 = np.zeros_like(char)
char2[best[:, 0], best[:, 1]] = True
char = char2
print("char px:", best_n)

_pts = np.argwhere(char)
y0, x0 = _pts.min(0); y1, x1 = _pts.max(0)
print(f"char bbox x{x0}-{x1} y{y0}-{y1}")

# ===========================================================================
# 2) 材质分类 + 逐像素换色 (形状 100% 原图)
# ===========================================================================
R, G, B = ra[:, :, 0], ra[:, :, 1], ra[:, :, 2]
sat = mx - mn
dark_m   = (mx < 120) & char
orange_m = (R > 140) & ((R - B) > 60) & char & ~dark_m
light_m  = (mn > 200) & (sat < 45) & char & ~dark_m & ~orange_m
gray_m   = char & ~dark_m & ~orange_m & ~light_m     # 蓝灰 (内耳高光/颌下灰面)

yy = np.arange(RH)[:, None]
ear_zone = yy < (y0 + 0.30 * (y1 - y0))              # 耳部区域

out = np.zeros((RH, RW, 4), np.uint8)
orange_bright = orange_m & (R > 200)
out[orange_bright] = (*WHITE, 255)                   # 亮橙毛 -> 雪狐白
out[orange_m & ~orange_bright] = (*SHADE, 255)      # 暗橙毛 -> 冷灰阴影白
out[dark_m] = (*DARK, 255)                          # 黑 => 深navy (描边/眼/鼻/嘴)
out[light_m & ear_zone] = (*PINK, 255)              # 耳内封闭白 -> 粉内耳
out[light_m & ~ear_zone] = (*CREAM, 255)            # 口鼻/脸颊/眼高光 -> 奶油白
out[gray_m & ear_zone] = (*PINK, 255)               # 耳部浅灰高光 -> 粉
out[gray_m & ~ear_zone] = (*GRAYSH, 255)            # 颌下灰面 -> 冷灰阴影
out[char & ~orange_m & ~dark_m & ~light_m & ~gray_m] = (*WHITE, 255)  # 兜底

recolor = Image.fromarray(out)
recolor.crop((x0 - 2, y0 - 2, x1 + 3, y1 + 3)).save(
    os.path.join(OUT, "recolor_native_dbg.png"))

# 缩放到图标头部尺寸 (平滑高保真)
TW = 112
head = recolor.crop((x0 - 2, y0 - 2, x1 + 3, y1 + 3)).resize((TW, TW), Image.LANCZOS)
OX, OY = (S - TW) // 2, (S - TW) // 2               # 8, 8

# ===========================================================================
# 3) 星空背景 + 合成
# ===========================================================================
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
px = img.load()
import random
rng = random.Random(20261218)

SKY_BANDS = [PAL["sky_top"], PAL["sky_mid"], PAL["sky_low"], PAL["sky_horizon"]]
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
def sky_color(t):
    f = t * (len(SKY_BANDS) - 1)
    i = min(int(f), len(SKY_BANDS) - 2)
    return SKY_BANDS[i], SKY_BANDS[i + 1], f - i
for y in range(S):
    c0, c1, frac = sky_color(min(1.0, y / (S - 1)))
    for x in range(S):
        b = (BAYER[y % 4][x % 4] + 0.5) / 16.0
        px[x, y] = (c0[0] if frac > b else c1[0],
                    c0[1] if frac > b else c1[1],
                    c0[2] if frac > b else c1[2], 255)
for _ in range(110):
    t = rng.random()
    x = int(118 - t * 100 + rng.randint(-7, 7))
    y = int(8 + t * 96 + rng.randint(-5, 5))
    c = PAL["galaxy"] if rng.random() < 0.6 else PAL["galaxy_hi"]
    if 0 <= x < S and 0 <= y < S:
        r0, g0, b0, a0 = px[x, y]
        px[x, y] = (c[0], c[1], c[2], 120)
for _ in range(90):
    x = rng.randint(5, S - 6)
    y = rng.randint(5, S - 6)
    if rng.random() < 0.45:
        continue
    c = PAL["star_hi"] if rng.random() < 0.22 else PAL["star"]
    px[x, y] = (*c, 255)
for (sx, sy) in [(16, 20), (110, 34), (24, 104), (104, 102)]:
    for (dx, dy) in [(0, 0), (-2, 0), (2, 0), (0, -2), (0, 2)]:
        c = PAL["fx_white"] if (dx == 0 and dy == 0) else PAL["star"]
        px[sx + dx, sy + dy] = (*c, 255)

# 合成头部 (LANCZOS 平滑缩放, 保留 AA)
img.alpha_composite(head, (OX, OY))

# ===========================================================================
# 4) 圆角遮罩 + 描边
# ===========================================================================
RADIUS = 26
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=RADIUS, fill=255)
img.putalpha(mask)

def rounded_ring(color, inset, width):
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for w in range(width):
        ld.rounded_rectangle([inset + w, inset + w, S - 1 - inset - w, S - 1 - inset - w],
                             radius=max(4, RADIUS - inset - w), outline=color)
    img.alpha_composite(layer)

rounded_ring(BORDER, 0, 2)
img.putalpha(mask)

path = os.path.join(OUT, "icon.png")
img.save(path)
print("icon saved:", path, img.size)

big = img.resize((S * 6, S * 6), Image.NEAREST)
big.save(os.path.join(OUT, "icon_preview_6x.png"))
test = Image.new("RGBA", (150, 62), (40, 40, 46, 255))
for i, sz in enumerate((48, 32, 24, 16)):
    small = img.resize((sz, sz), Image.LANCZOS)
    test.alpha_composite(small, (6 + i * 36, 7))
test.resize((150 * 4, 62 * 4), Image.NEAREST).save(os.path.join(OUT, "icon_size_test.png"))
print("previews saved")