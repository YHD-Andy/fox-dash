#!/usr/bin/env python3
"""雪球 v-REF: 按参考图风格重画 - 斑驳雪粒雪球 (风格对, 像素粒度降到游戏 1px)。
28x28; 无描边 (参考图无 outline, 用内缘青绿阴影带勾形);
雪粒 = 冰蓝/白 抖动小团块随机分布 (随滚动旋转); 内缘阴影环固定 (光源左上); 8 滚动帧。
输出: art/snowball_ref/{snowball.png, snowball_roll_0..7.png} + preview_snowball_ref.png"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_fx import rgb
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
SIZE = 28
CX = CY = 14
R = 12   # v-REF2: 缩球留 1px 描边空间 (28x28 内含描边环)
BASE = (236, 243, 248)      # 雪体基色 (近白)
PALE = (214, 231, 240)      # 浅冰蓝雪粒
MOTT = (196, 216, 230)      # 中冰蓝雪粒
CYAN = (218, 238, 242)      # 青白雪粒
TEAL = (158, 184, 192)      # 内缘阴影
TEAL_D = (132, 160, 172)    # 外缘深阴影


def inside(x, y, r):
    return (x - CX) ** 2 + (y - CY) ** 2 <= r * r


def make_frame(a0):
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    px = img.load()
    inner = []
    spans = {dy: max(int(math.sqrt(R * R - dy * dy) + 0.5),
                     2 if abs(dy) >= R - 1 else 0)   # 极行抹平 => 去尖顶 (参考图平顶台阶)
             for dy in range(-R, R + 1)}
    for dy in range(-R, R + 1):
        for x in range(CX - spans[dy], CX + spans[dy] + 1):
            y = CY + dy
            d = math.hypot(x - CX, y - CY)
            # 球面 5 阶有序抖动渐变 (光源左上 => 圆润球体感, 替代硬阴影环)
            s = ((x - CX) + (y - CY)) / (R * 1.4142)
            v = 0.375 * (1.0 - s) + 0.25 * (1.0 - d / R) + 0.125
            idx = min(int(v * 4), 4)   # v-REF3: 硬色阶 (去 1px 抖动 => 颗粒粒度对齐其他素材)
            c = (TEAL_D, TEAL, MOTT, PALE, (246, 250, 253))[min(idx, 4)]
            px[x, y] = c + (255,)
            inner.append((x, y))
    # 斑驳雪粒团块 (随滚动旋转)
    feats = [(0.4, 0.5, 2, PALE), (1.3, 0.62, 3, MOTT), (2.2, 0.45, 2, CYAN),
             (3.1, 0.6, 2, PALE), (4.0, 0.5, 3, MOTT), (4.9, 0.65, 2, CYAN),
             (5.7, 0.4, 2, PALE)]
    for ang, fr, s, tone in feats:
        a = ang + a0
        bx, by = CX + math.cos(a) * fr * R, CY + math.sin(a) * fr * R
        for y in range(int(by) - s, int(by) + s + 1):
            for x in range(int(bx) - s, int(bx) + s + 1):
                if 0 <= x < SIZE and 0 <= y < SIZE and inside(x, y, R - 1):
                    dd = math.hypot(x - bx, y - by)
                    if dd <= s * 0.8:
                        px[x, y] = tone + (255,)   # v-REF3: 实色团块 (粗颗粒)
    for (qx, qy) in ((CX - 8, CY + 7), (CX + 8, CY + 7)):   # 参考图底部两团深绿斑 (R=12 适配)
        for y in range(qy - 1, qy + 2):
            for x in range(qx - 1, qx + 2):
                if inside(x, y, R - 1):
                    px[x, y] = TEAL_D + (255,)   # v-REF3: 实色深绿斑
    # 稀疏亮雪点
    for ang, fr in ((0.9, 0.7), (3.6, 0.72), (5.2, 0.55)):
        a = ang + a0
        x = int(CX + math.cos(a) * fr * R)
        y = int(CY + math.sin(a) * fr * R)
        if inside(x, y, R - 1):
            px[x, y] = (255, 255, 255, 255)
    # v-REF2: 1px 深色描边 (fox_outline, 与其他障碍物 make_sprite 描边同色)
    inner_set = set(inner)
    OUT = rgb("fox_outline")
    for (x, y) in inner:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < SIZE and 0 <= ny < SIZE and (nx, ny) not in inner_set:
                px[nx, ny] = OUT + (255,)
    return img


frames = [make_frame(-2 * math.pi * i / 8) for i in range(8)]   # v-REF3: 倒放 (修顺时针翻滚)
vdir = os.path.join(HERE, "snowball_ref")
os.makedirs(vdir, exist_ok=True)
frames[0].save(os.path.join(vdir, "snowball.png"))
for i, fr in enumerate(frames):
    fr.save(os.path.join(vdir, "snowball_roll_%d.png" % i))
prev = Image.new("RGBA", (240 + 8 * 120, 240), (21, 19, 52, 255))
prev.paste(frames[0].resize((224, 224), Image.NEAREST), (8, 8))
for i, fr in enumerate(frames):
    prev.paste(fr.resize((112, 112), Image.NEAREST), (240 + i * 120, 8))
prev.save(os.path.join(HERE, "preview_snowball_ref.png"))
print("saved preview_snowball_ref.png + snowball_ref/ (static + 8 roll frames)")