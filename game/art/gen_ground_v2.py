#!/usr/bin/env python3
"""雪地 v2 mockup: 雪盖石 + 雪溢出效果, 4 个候选变体对比图.

结构 (参照用户参考图):
  rows 0..~50   后雪场 (脚底线 y=300 = 资产 row 50 之上), 起伏顶边+rim+颗粒
  rows ~62-80   溢出边界: scalloped 雪唇垂挂到石头上 + 接触阴影 + 冰柱滴
  rows ~72-110  石头层: 暗紫蓝裂石块 (facet 高光 + 裂缝)
变体: V1 标准溢出 / V2 重溢出+大石块 / V3 轻溢出+细节丰富 / V4 参考还原(加 reddish 植物)
顶边/裂缝波长整除 640 => 水平无缝平铺.
"""
import math, random
from PIL import Image

W, H = 640, 110
RAMP = [(240, 246, 255), (214, 226, 246), (186, 200, 232),
        (156, 172, 212), (128, 146, 190)]
STONE = (74, 80, 116)
STONE_HI = (96, 104, 144)
STONE_CRK = (50, 54, 82)
STONE_DK = (42, 46, 70)
GRAIN_LO, GRAIN_HI = (172, 187, 222), (198, 210, 238)
SPARK = (252, 254, 255)
ROCK_BODY, ROCK_RIM = (108, 124, 166), (196, 208, 236)
TWIG, TWIG_DK = (126, 76, 66), (98, 56, 48)
BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def _sines(seed, wl_pool, amp_pool):
    r = random.Random(seed)
    return [(r.uniform(*amp), wl, r.uniform(0, 6.283)) for wl in wl_pool
            for amp in [r.uniform(*amp_pool)]]


def contour_fn(seed):
    sines = [(random.Random(seed).uniform(2.0, 4.5), wl,
              random.Random(seed + 1).uniform(0, 6.283))
             for wl in (64, 128, 160)]
    sines += [(random.Random(seed + 2).uniform(1.0, 2.0), 80,
               random.Random(seed + 3).uniform(0, 6.283))]

    def f(x):
        return round(5.0 + sum(a * math.sin(2 * math.pi * x / wl + p)
                               for a, wl, p in sines))
    return f


def make_lobes(seed, n, dmin, dmax):
    r = random.Random(seed)
    lobes = []
    for _ in range(n):
        lobes.append((r.uniform(0, W), r.uniform(28, 70), r.uniform(dmin, dmax)))
    return lobes


def lobe_depth(x, lobes):
    d = 0.0
    for cx, wdt, dep in lobes:
        dx = abs((x - cx + W / 2) % W - W / 2)
        if dx < wdt:
            d += dep * 0.5 * (1 + math.cos(math.pi * dx / wdt))
    return d


def render(opts):
    seed = opts["seed"]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = im.load()
    topf = contour_fn(seed)
    tops = [topf(x) for x in range(W)]
    lobes = make_lobes(seed + 10, opts["n_lobe"], opts["d_lobe"][0],
                       opts["d_lobe"][1])
    lips = [opts["stone_y"] + int(lobe_depth(x, lobes)) for x in range(W)]
    r = random.Random(seed + 20)

    # --- 石头层 + 溢出唇 + 接触阴影 ---
    for x in range(W):
        lip = lips[x]
        for y in range(lip + 1, H):
            px[x, y] = STONE + (255,)
    # 石块 facet: 水平亮顶边 + 其下暗线 (大石块变体块更大)
    bsize = opts["block"]
    for y0 in range(opts["stone_y"] + 8, H - 6, bsize):
        yy = y0 + r.randint(-3, 3)
        x0 = r.uniform(0, W)
        ln = r.uniform(bsize * 0.7, bsize * 1.6)
        for xx in range(int(x0), int(x0 + ln)):
            wx = xx % W
            if px[wx, yy][3]:
                px[wx, yy] = STONE_HI + (255,)
                if yy + 1 < H:
                    px[wx, yy + 1] = STONE_CRK + (255,)
    # 裂缝: 随机游走折线
    for _ in range(opts["n_crack"]):
        cx, cy = r.uniform(0, W), r.uniform(opts["stone_y"] + 6, H - 8)
        for _st in range(r.randint(14, 34)):
            wx = int(cx) % W
            if 0 <= cy < H and px[wx, int(cy)][3]:
                px[wx, int(cy)] = STONE_CRK + (255,)
            cx += r.uniform(0.4, 1.4)
            cy += r.uniform(-1.0, 1.2)
            if cy > H - 4:
                cy = H - 4
    # --- 雪层 (顶边到唇底): 色阶+抖动+近唇影调 ---
    for x in range(W):
        top, lip = tops[x], min(lips[x], H - 1)
        for y in range(max(0, top), lip + 1):
            t = y - top
            d = lip - y
            if d <= 4:
                col = RAMP[3]          # 唇底缘影调 (溢出厚度感)
            else:
                b = 0 if t <= 1 else 1 if t <= 7 else 2 if t <= 34 else 3
                col = RAMP[b]
                for edge in (2, 8, 35):
                    if t == edge or t == edge + 1:
                        nb = b + 1 if b < 3 else b
                        mix = 0.5 if t == edge else 0.25
                        if BAYER4[y % 4][x % 4] / 16.0 < mix:
                            col = RAMP[nb]
            px[x, y] = col + (255,)
            if d <= 2 and y + 1 < H and y + 1 > lip:
                pass
    # 接触阴影: 唇底缘之下石头一行暗
    for x in range(W):
        lip = lips[x]
        for dy in (1, 2):
            yy = lip + dy
            if yy < H:
                px[x, yy] = STONE_DK + (255,)
    # 冰柱滴: 最深唇处 1px 垂滴
    drips = sorted(range(W), key=lambda x: -lips[x])[:opts["n_drip"]]
    for x in drips:
        lip = lips[x]
        ln = r.randint(3, 7)
        for dy in range(1, ln + 1):
            yy = lip + dy
            if yy < H:
                px[x, yy] = RAMP[1] + (255,) if dy <= 2 else RAMP[2] + (255,)

    # --- 顶面细节 ---
    if opts.get("grain", True):
        for _ in range(opts.get("n_grain", 40)):
            cx = r.randint(4, W - 5)
            cy = tops[cx] + r.randint(6, 40)
            rad = r.randint(2, 4)
            tone = GRAIN_LO if r.random() < 0.5 else GRAIN_HI
            for dx in range(-rad, rad + 1):
                for dy in range(-rad, rad + 1):
                    xx, yy = (cx + dx) % W, cy + dy
                    if 0 <= yy < H and tops[xx % W] <= yy < lips[xx] \
                            and dx * dx + dy * dy <= rad * rad and r.random() < 0.55:
                        px[xx, yy] = tone + (255,)
    if opts.get("spark", True):
        for _ in range(opts.get("n_spark", 22)):
            x = r.randint(2, W - 3)
            y = tops[x] + r.randint(2, 30)
            if 0 <= y < lips[x]:
                px[x, y] = SPARK + (255,)
    if opts.get("pebbles"):
        for cx in opts["pebbles"]:
            cx += r.randint(-15, 15)
            top = tops[cx % W]
            for dx in range(-4, 5):
                xx = (cx + dx) % W
                dome = int(math.sqrt(max(0.0, 16 - dx * dx)) * 0.6)
                for dy in range(0, dome + 1):
                    if 0 <= top + 1 + dy < lips[xx]:
                        px[xx, top + 1 + dy] = (ROCK_RIM if dy == 0 else ROCK_BODY) + (255,)
    if opts.get("twigs"):
        for cx in opts["twigs"]:
            cx += r.randint(-15, 15)
            top = tops[cx % W]
            hgt = r.randint(4, 8)
            for dy in range(0, hgt):
                xx = (cx + (dy // 3)) % W
                if 0 <= top + dy < lips[xx]:
                    px[xx, top + dy] = TWIG + (255,)
                    px[(xx + 1) % W, top + dy] = TWIG_DK + (255,)
            if top - 1 >= 0:
                px[cx % W, top - 1] = RAMP[0] + (255,)   # 雪帽
    return im


VARIANTS = {
    "V1": dict(seed=11, n_lobe=7, d_lobe=(6, 14), stone_y=70, block=46,
               n_crack=9, n_drip=1, pebbles=(150, 420), twigs=None),
    "V2": dict(seed=22, n_lobe=9, d_lobe=(12, 24), stone_y=72, block=78,
               n_crack=12, n_drip=3, pebbles=(300,), twigs=None),
    "V3": dict(seed=33, n_lobe=6, d_lobe=(3, 8), stone_y=74, block=34,
               n_crack=7, n_drip=0, pebbles=(120, 300, 480),
               twigs=(200, 520), n_grain=52, n_spark=28),
    "V4": dict(seed=44, n_lobe=9, d_lobe=(12, 22), stone_y=70, block=72,
               n_crack=12, n_drip=3, pebbles=(90, 380),
               twigs=(160, 260, 450, 560), n_grain=44, n_spark=24),
}


def main():
    imgs = []
    for k in ("V1", "V2", "V3", "V4"):
        imgs.append(render(VARIANTS[k]))
    sep = Image.new("RGBA", (W, 4), (12, 13, 26, 255))
    out = Image.new("RGBA", (W, (H + 4) * 4 - 4), (12, 13, 26, 255))
    y = 0
    for i, img in enumerate(imgs):
        out.paste(img, (0, y), img)
        y += H
        if i < 3:
            out.paste(sep, (0, y))
            y += 4
    out = out.resize((W * 2, out.height * 2), Image.NEAREST)
    import os as _os
    path = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)),
                         "preview_ground_v2.png")
    out.save(path)
    print("saved", path, out.size)


if __name__ == "__main__":
    main()