#!/usr/bin/env python3
"""夜空拆分两层 (B 档参数与现版完全一致):
 静态层 layer_sky_static.png: 渐变+银河尘带+亮核+点状星 => 钉死不滚动 (平铺断裂消失);
 滚动层 layer_sky_scroll.png: 十字星+月牙+光晕 => 0.05x 慢滚, 透明底,
 光晕取同渐变底色 => 与静态星空无违和; 960 宽 > 最宽屏 => 单月。
 修复: 银河带尾端延出屏幕 (-120,-70) + 雾/尘 ramp => 左上角无纯色三角。
"""
import math
import random
import sys

import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_bg as G
from PIL import Image

W, H = 960, 360
HORIZON = G.HORIZON
PAL = G.PAL
N = 8
# B 档 (用户选定) = gen_sky_galaxy VARIANTS["b"]
SEED = 9002
SIGMA, HAZE_T, N_DUST, N_CORE = 24, 0.38, 1900, 110
CORE_SEGS = (0.42, 0.68)
CROSSES = [(180, 78), (453, 48), (645, 128), (309, 158),
           (786, 92), (123, 178), (552, 182), (840, 160)]
MOON = (820, 60, 17)


def grad_row(pal, y):
    t = (y / HORIZON) * (N - 1)
    i = min(int(t), N - 2)
    return pal[i], pal[i + 1], t - i


def make():
    pal = G._sky_pal(N)
    static = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = static.load()
    for y in range(HORIZON):
        c0, c1, frac = grad_row(pal, y)
        for x in range(W):
            th = G.BAYER4[y % 4][x % 4] / 16.0
            px[x, y] = (c0 if frac <= th else c1) + (255,)
    # 银河带: 尾端出屏 => 左上角被尘带自然覆盖
    ax0, ay0, ax1, ay1 = -120, -70, 920, 205
    dx, dy = ax1 - ax0, ay1 - ay0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    # 软雾辉光 (尾端 ramp => 去纯色三角)
    for y in range(HORIZON - 6):
        c0, c1, frac = grad_row(pal, y)
        for x in range(W):
            d = abs((x - ax0) * nx + (y - ay0) * ny)
            if d > SIGMA * 2.4:
                continue
            along = (x - ax0) * ux + (y - ay0) * uy
            if along < 0 or along > L:
                continue
            ramp = min(1.0, along / 300.0)
            tt = (1.0 - d / (SIGMA * 2.4)) * ramp
            th = G.BAYER4[y % 4][x % 4] / 16.0
            if th < tt * HAZE_T:
                px[x, y] = G.lerp(c0 if frac <= th else c1, PAL["galaxy"], 0.30) + (255,)
    random.seed(SEED)
    # 星尘 (尾端 ramp 密度)
    for _ in range(N_DUST):
        along = random.uniform(-10, L + 10)
        ramp = min(1.0, max(0.0, along / 300.0))
        if random.random() > 0.3 + 0.7 * ramp:
            continue
        off = random.gauss(0, SIGMA)
        gx = int(ax0 + ux * along + nx * off) % W
        gy = int(ay0 + uy * along + ny * off)
        if 0 <= gy < HORIZON - 8 and 0 <= gx < W:
            r = random.random()
            c = (PAL["galaxy"] if r < 0.62 else
                 (PAL["galaxy_hi"] if r < 0.9 else PAL["star"]))
            px[gx, gy] = c + (255,)
    # 亮核结
    for cs in CORE_SEGS:
        along = L * cs
        for _ in range(N_CORE):
            off = random.gauss(0, SIGMA * 0.3)
            along2 = along + random.gauss(0, 26)
            gx = int(ax0 + ux * along2 + nx * off) % W
            gy = int(ay0 + uy * along2 + ny * off)
            if 0 <= gy < HORIZON - 8 and 0 <= gx < W:
                r = random.random()
                c = (PAL["star_hi"] if r < 0.5 else
                     (PAL["star"] if r < 0.8 else PAL["galaxy_hi"]))
                px[gx, gy] = c + (255,)
    # 点状星
    for _ in range(255):
        x = random.randint(2, W - 3)
        y = random.randint(2, HORIZON - 30)
        px[x, y] = (PAL["star"] if random.random() < 0.82 else PAL["star_hi"]) + (255,)
    # ---- 滚动层: 十字星 + 月牙 (透明底) ----
    scroll = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sp = scroll.load()
    random.seed(4242)
    for (cx, cy) in CROSSES:
        s = random.choice([3, 4, 5])
        c = PAL["star_hi"] + (255,)
        for k in range(-s, s + 1):
            if 0 <= cx + k < W and 0 <= cy < HORIZON:
                sp[cx + k, cy] = c
            if 0 <= cx < W and 0 <= cy + k < HORIZON:
                sp[cx, cy + k] = c
        sp[cx, cy] = (255, 255, 255, 255)
    mx, my, mr = MOON
    R = mr + 13
    HALO_INT = (0.0, 0.14, 0.26, 0.40)
    # ---- 月亮 sprite (游戏内独立节点): 64x64 中心 (32,32); 滚动层不再含月亮 ----
    # 底色取静态天空 38+gy 行 => 光晕颜色与放置处天空一致, 叠上去无色差
    moonimg = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    mp = moonimg.load()
    cx0 = cy0 = 32
    for gy in range(cy0 - R, cy0 + R + 1):
        for gx in range(cx0 - R, cx0 + R + 1):
            if not (0 <= gx < 64 and 0 <= gy < 64):
                continue
            dist = math.hypot(gx - cx0, gy - cy0)
            if dist > R:
                continue
            t = 1.0 - dist / R
            th = G.BAYER4[gy % 4][gx % 4] / 16.0
            idx = min(3, int(t * 3 + th))
            if idx == 0:
                continue                      # 最外环透明 => 抖动边
            c0, c1, frac = grad_row(pal, 38 + gy)
            base = c0 if frac <= th else c1
            mp[gx, gy] = G.lerp(base, PAL["moon"], HALO_INT[idx]) + (255,)
    for gy in range(cy0 - mr - 1, cy0 + mr + 1):
        for gx in range(cx0 - mr - 1, cx0 + mr + 1):
            if not (0 <= gx < 64 and 0 <= gy < 64):
                continue
            in_moon = math.hypot(gx - cx0, gy - cy0) <= mr
            in_cut = math.hypot(gx - (cx0 + 7), gy - (cy0 - 4)) <= mr - 2
            if in_moon and not in_cut:
                mp[gx, gy] = PAL["moon"] + (255,)
    return static, scroll, moonimg


_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
for root in (os.path.join(_ROOT, "game/desktop"),
             os.path.join(_ROOT, "game/mobile")):
    s, sc, mi = make()
    s.save(root + "/assets/bg/layer_sky_static.png")
    sc.save(root + "/assets/bg/layer_sky_scroll.png")
    mi.save(root + "/assets/bg/moon_sprite.png")
    print("saved split sky + moon sprite ->", root)