#!/usr/bin/env python3
"""gen_snow_puff.py — 雪球滚动扬雪粒子 (3 种小雪云变体)。

风格与项目一致: 纯白 (244,246,252) 主体 + 底部淡蓝阴影 (190,216,238),
无描边 (小尺寸下描边会吃掉主体)。确定性种子 => 每次生成完全一致。
输出: godot/assets/fx/snow_puff_{0,1,2}.png
"""
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "godot" / "assets" / "fx"
WHITE = (244, 246, 252, 255)   # 雪白色 (与 dust/jumpburst 一致)
SHADE = (190, 216, 238, 255)   # 底部淡蓝阴影


def _blob(px, w, h, cx, cy, r):
    """实心圆斑 (含边缘 0.3 容差 => 圆润小团)。"""
    for y in range(max(0, cy - r - 1), min(h, cy + r + 2)):
        for x in range(max(0, cx - r - 1), min(w, cx + r + 2)):
            dx, dy = x - cx, y - cy
            if dx * dx + dy * dy <= r * r + 0.3:
                px[x, y] = WHITE


def make_puff(size, seed):
    """小雪云: 2-3 个重叠圆 => 不规则团块, 重心偏下 (坐在接触面上)。"""
    rng = random.Random(seed)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    px = img.load()
    n = 2 if size <= 5 else 3
    for _ in range(n):
        r = rng.randint(max(1, size // 4), max(2, size // 3 + 1))
        r = min(r, max(1, (size - 1) // 2))      # 保证 cx/cy 区间非空
        cx = rng.randint(r, size - 1 - r)
        cy = rng.randint(size // 2 - 1, size - 1 - r)   # 偏下
        _blob(px, size, size, cx, cy, r)
    # 底缘阴影: 每列最底一行 => 淡蓝 (体积感)
    for x in range(size):
        col_ys = [y for y in range(size) if px[x, y][3] > 0]
        if col_ys:
            px[x, max(col_ys)] = SHADE
    return img


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for i, (sz, sd) in enumerate(((7, 11), (9, 23), (8, 37))):   # v3: 加大40% => 浓密
        img = make_puff(sz, sd)
        img.save(OUT / f"snow_puff_{i}.png")
        print(f"snow_puff_{i}.png {img.size}")


if __name__ == "__main__":
    main()