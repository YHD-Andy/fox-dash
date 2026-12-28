#!/usr/bin/env python3
"""平台雪帽 v2: 把地面雪-石交界的波浪溢出感应用到雪-平台交界。
只改雪/砖边界像素: 雪滴入砖面 (溢出) + 砖棱顶入雪 (互锁) + 两端雪滴角。
其余像素 (雪帽内部/砖体/冰锥) 原样保留。预览用, 不入游戏。"""
import math
import os
import random
from PIL import Image

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(_ROOT, "game/desktop/assets/platforms", "platform_row_%d.png")
OUT = os.path.join(_ROOT, "game/art", "preview_platform_v2.png")

TONE_MID = (222, 236, 248)
TONE_LOW = (200, 222, 242)
TONE_SH = (166, 200, 234)
BRICK = (142, 86, 68)


def bump(x, cx, wdt, amp):
    t = (x - cx) / wdt
    if t <= -1.0 or t >= 1.0:
        return 0.0
    return amp * 0.5 * (1.0 + math.cos(math.pi * t))


def make_v2(n, seed):
    r = random.Random(seed)
    im = Image.open(SRC % n).convert("RGBA")
    px = im.load()
    W, H = im.size
    # 雪滴入砖面的波瓣 (y_if 下移) + 砖棱顶入雪的波瓣 (y_if 上移)
    dips = [(r.uniform(0, W), r.uniform(6, 14), r.uniform(2, 4))
            for _ in range(max(2, W // 18))]
    peaks = [(r.uniform(16, W - 16), r.uniform(4, 9), r.uniform(2, 3))
             for _ in range(max(2, W // 40))]
    yifs = []
    for x in range(W):
        y = 8
        for cx, wdt, amp in dips:
            y += int(bump(x, cx, wdt, amp))
        for cx, wdt, amp in peaks:
            y -= int(bump(x, cx, wdt, amp))
        yifs.append(max(3, min(12, y)))
    for x in range(W):
        if x < 10 or x >= W - 10:
            yifs[x] = max(yifs[x], 7)   # 角区: 雪帽顶保持老版圆顶, 砖棱不顶出
    for x in range(W):
        yi = yifs[x]
        for y in range(H):
            p = px[x, y]
            if y < yi:
                if y >= 7:      # 原砖面 => 雪溢下覆盖
                    px[x, y] = TONE_SH if y == yi - 1 else TONE_LOW
            else:
                if y <= 6:      # 原雪面 => 砖棱顶出
                    px[x, y] = BRICK
        if yi <= 7:
            px[x, 7] = (162, 106, 80)   # 直暗 trim 改砖 highlight: 凹处不露横线
        # 两端雪滴角 (雪从平台端头垂下)
    for x in range(3):
        drip = (8, 5, 3)[x]
        for y in range(7, 7 + drip + 1):
            if y < H:
                px[x, y] = TONE_SH if y == 7 + drip else TONE_LOW
        for x2 in range(W - 3, W):
            d = (8, 5, 3)[W - 1 - x2]
            for y in range(7, 7 + d + 1):
                if y < H:
                    px[x2, y] = TONE_SH if y == 7 + d else TONE_LOW
    # 雪帽顶: 圆角穹顶 + 每列小台阶起伏 (模拟雪地凹凸不平, 同地面素材手法)
    inset = [6, 3, 2, 1, 0, 0, 0]
    top_tone = [(222, 236, 248), (250, 253, 255), (250, 253, 255),
                (222, 236, 248), (200, 222, 242), (200, 222, 242), (200, 222, 242)]
    n_wav = max(2, round(W / 64))          # 波数随宽度缩放 => 任意长度连续覆盖
    waves = [(r.uniform(0, W), r.uniform(0.6, 0.8) * W / n_wav,
              r.uniform(1.0, 2.0)) for _ in range(n_wav)]

    def toff(xx):   # 连续宽波余弦起伏 (同地面素材手法), 非短疙瘩
        y = 0.0
        for cx, wdt, amp in waves:
            dx = xx - cx
            dx -= W * round(dx / W)
            t = dx / wdt
            if -1.0 <= t <= 1.0:
                y += amp * 0.5 * (1.0 + math.cos(math.pi * t))
        return int(round(y))
    for x in range(W):
        e = 0
        for d in (x, W - 1 - x):        # 左右对称穹顶弧 => 右上顶角不再尖
            for rr in range(7):
                if inset[rr] <= d:
                    e = max(e, rr)
                    break
        te = min(6, e + toff(x))
        for rr in range(te):
            px[x, rr] = (0, 0, 0, 0)
        for rr in range(te, 7):
            if px[x, rr][3] <= 128:
                px[x, rr] = (*top_tone[rr], 255)
            elif rr < te + 3 and r.random() < 0.08:
                px[x, rr] = (*top_tone[min(rr + 1, 6)], 255)   # 表面小凹凸
    # --- 冰锥重排 (第3-6长): 形状不变, 打乱排布打破轴对称 ---
    if n in (4, 6, 8, 10, 12, 14):   # v2.9: 全长度打乱 (用户反馈短台仍对称 => 扩到全排)
        orig = Image.open(SRC % n).convert("RGBA")
        opx = orig.load()
        seen = set()
        comps = []
        for y0 in range(16, H):
            for x0 in range(W):
                if opx[x0, y0][3] > 128 and (x0, y0) not in seen:
                    stack = [(x0, y0)]
                    pix = []
                    while stack:
                        x, y = stack.pop()
                        if not (0 <= x < W and 16 <= y < H):
                            continue
                        if (x, y) in seen or opx[x, y][3] <= 128:
                            continue
                        seen.add((x, y))
                        pix.append((x, y))
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            stack.append((x + dx, y + dy))
                    comps.append(pix)
        for y in range(16, H):          # 清掉原对称排布
            for x in range(W):
                px[x, y] = (0, 0, 0, 0)
        # 小水滴碎片并入大冰锥尖端下方 (避免小碎片占槽 => 半边空虚)
        bigs = [c for c in comps if len(c) >= 6]
        smalls = [c for c in comps if len(c) < 6]
        attach = {id(b): [] for b in bigs}
        for s in smalls:
            if bigs:
                attach[id(bigs[r.randrange(len(bigs))])].append(s)
        for y in range(16, H):          # 清掉原对称排布
            for x in range(W):
                px[x, y] = (0, 0, 0, 0)
        order = list(range(len(bigs)))
        r.shuffle(order)
        k = len(bigs)
        for oi, ci in enumerate(order):
            pix = bigs[ci]
            xs = [p[0] for p in pix]
            ys = [p[1] for p in pix]
            mid = (min(xs) + max(xs)) // 2
            mx = max(ys)
            cx = int(10 + (W - 20) * (oi + 0.5) / k) + r.randint(-4, 4)
            for (x, y) in pix:           # 形状原样, 只换水平位置
                nx = cx + (x - mid)
                if 0 <= nx < W and y < H:
                    px[nx, y] = opx[x, y]
            for s in attach[id(bigs[ci])]:   # 水滴挂尖端下方, 形状原样
                sx2 = [p[0] for p in s]
                sy2 = [p[1] for p in s]
                smid = (min(sx2) + max(sx2)) // 2
                stop = min(sy2)
                dxs = r.randint(-2, 2)
                for (x, y) in s:
                    nx = cx + (x - smid) + dxs
                    ny = mx + 1 + (y - stop)
                    if 0 <= nx < W and ny < H:
                        px[nx, ny] = opx[x, y]
    # v2.10: 清理游离小方块 (与主冰锥非 4-邻接的 <6px 组件 => 去掉, 用户反馈锥尖旁多余块)
    seen2 = set()
    comps2 = []
    for y in range(16, H):
        for x in range(W):
            if px[x, y][3] > 0 and (x, y) not in seen2:
                stack = [(x, y)]
                seen2.add((x, y))
                pix = []
                while stack:
                    cx2, cy2 = stack.pop()
                    pix.append((cx2, cy2))
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nx2, ny2 = cx2 + dx, cy2 + dy
                        if 0 <= nx2 < W and 16 <= ny2 < H and px[nx2, ny2][3] > 0 and (nx2, ny2) not in seen2:
                            seen2.add((nx2, ny2))
                            stack.append((nx2, ny2))
                comps2.append(pix)
    bigset = set()
    for c in comps2:
        if len(c) >= 6:
            bigset.update(c)
    for c in comps2:
        if len(c) >= 6:
            continue
        adj = any((x + dx, y + dy) in bigset
                  for (x, y) in c
                  for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if not adj:
            for (x, y) in c:
                px[x, y] = (0, 0, 0, 0)
    return im


def main():
    ims = [make_v2(n, 7000 + i) for i, n in enumerate([4, 6, 8, 10, 12, 14])]
    Wmax = max(i.width for i in ims)
    sheet = Image.new("RGBA", (Wmax + 8, sum(i.height for i in ims) + 7 * 8 + 4),
                      (18, 19, 38, 255))
    y = 4
    for i in ims:
        sheet.paste(i, (4, y), i)
        y += i.height + 8
    # row_8 v2 的 3x 放大细节条
    z = ims[2].resize((ims[2].width * 3, ims[2].height * 3), Image.NEAREST)
    sheet2 = Image.new("RGBA", (max(sheet.width, z.width), sheet.height + z.height + 8),
                       (18, 19, 38, 255))
    sheet2.paste(sheet, (0, 0), sheet)
    sheet2.paste(z, (4, sheet.height + 8), z)
    sheet2.save(OUT)
    print("saved", OUT, sheet2.size)


if __name__ == "__main__":
    main()