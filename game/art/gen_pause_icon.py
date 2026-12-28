#!/usr/bin/env python3
"""手机暂停按钮像素图标: 18x18 (比金币图标 14x14 大一点), 纯灰 (128,128,128)。
pause_icon.png = ⏸️ 双竖线; play_icon.png = ▶️ 三角形 (暂停中显示, 点按恢复)。
v3: emoji ⏸️ 风 - 圆角方框灰填充 + 黑边框/黑字形 (双竖线/三角)。写双端 assets/ui/。"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
N = 24
GRAY = (170, 170, 170, 255)   # v4: emoji 式浅灰填充
BLACK = (0, 0, 0, 255)        # v4: 黑边框(2px) + 黑字形

# v4: emoji ⏸️ 风 - 圆角方框 (黑边 2px, 角切 3px 更圆润) + 灰填充 + 黑双竖线 (4px 宽)
im = Image.new("RGBA", (N, N), (0, 0, 0, 0))
px = im.load()
for x in range(N):
    for y in range(N):
        cut = (x + y < 3) or ((N - 1 - x) + y < 3) or \
            (x + (N - 1 - y) < 3) or ((N - 1 - x) + (N - 1 - y) < 3)
        if cut:
            continue
        if x < 2 or y < 2 or x >= N - 2 or y >= N - 2:
            px[x, y] = BLACK          # 黑边框 (2px 粗)
        elif (x - 2) + (y - 2) <= 1 or (x - 2) + (N - 3 - y) <= 1 or \
                (N - 3 - x) + (y - 2) <= 1 or (N - 3 - x) + (N - 3 - y) <= 1:
            px[x, y] = BLACK          # v4.1: 灰内角圆润 (边框随圆角走, 不打洞)
        else:
            px[x, y] = GRAY           # 灰填充
for x in range(6, 10):
    for y in range(5, N - 5):
        px[x, y] = BLACK
for x in range(14, 18):
    for y in range(5, N - 5):
        px[x, y] = BLACK
im.save(os.path.join(HERE, "..", "godot", "assets", "ui", "pause_icon.png"))
im.save(os.path.join(HERE, "..", "..", "pixel-runner-mobile", "godot", "assets", "ui", "pause_icon.png"))

# ▶️ 右向三角: 左缘 x=3, 右缘随行收敛 => 顶点在右中
im2 = Image.new("RGBA", (N, N), (0, 0, 0, 0))
px2 = im2.load()
for x in range(N):
    for y in range(N):
        cut = (x + y < 3) or ((N - 1 - x) + y < 3) or \
            (x + (N - 1 - y) < 3) or ((N - 1 - x) + (N - 1 - y) < 3)
        if cut:
            continue
        if x < 2 or y < 2 or x >= N - 2 or y >= N - 2:
            px2[x, y] = BLACK
        elif (x - 2) + (y - 2) <= 1 or (x - 2) + (N - 3 - y) <= 1 or \
                (N - 3 - x) + (y - 2) <= 1 or (N - 3 - x) + (N - 3 - y) <= 1:
            px2[x, y] = BLACK         # v4.1: 灰内角圆润
        else:
            px2[x, y] = GRAY
mid = (5 + (N - 6)) / 2.0
for y in range(5, N - 5):
    t = 1.0 - abs(y - mid) / (mid - 5)
    xr = int(7 + (17 - 7) * t)
    for x in range(7, xr + 1):
        px2[x, y] = BLACK
im2.save(os.path.join(HERE, "..", "godot", "assets", "ui", "play_icon.png"))
im2.save(os.path.join(HERE, "..", "..", "pixel-runner-mobile", "godot", "assets", "ui", "play_icon.png"))
print("saved pause_icon.png + play_icon.png (18x18 pure gray) both branches")