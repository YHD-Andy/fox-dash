"""
gen_heart.py — HUD 像素爱心 v3 (14×14, 与金币同尺寸) + 金币 HUD 图标修边

v3 (照用户参考图重做, 颜色换红):
- 参考图结构: 粗深色描边 + 三层渐变 (上浅下深) + 双耳白色高光 + 圆润底尖
- 轮廓算法化: 双圆叶 (圆心 (3.8,4.5)/(9.2,4.5) r=3.9) + 底三角 => 饱满心形
- 14×14 满幅 (左右零边距 => 与金币图标左缘像素级对齐)
- 配色: 深navy黑描边 / 浅红(上) / 中红 / 深红(下+侧缘) / 纯白高光 x2
- 金币: coin.png (21x21, 四周 1px 透明边) 裁边 => coin_hud.png (19x19 零边距)
输出: godot/assets/ui/heart_full.png (14x14)
      godot/assets/fx/coin_hud.png (19x19)
      out/heart_preview_8x.png (8x 审阅: 爱心+金币同屏对比)
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_HEART = os.path.join(HERE, "..", "godot", "assets", "ui", "heart_full.png")
OUT_COIN = os.path.join(HERE, "..", "godot", "assets", "fx", "coin_hud.png")
COIN_SRC = os.path.join(HERE, "..", "godot", "assets", "fx", "coin.png")
PREVIEW = os.path.join(HERE, "out", "heart_preview_8x.png")

S = 19  # 画布 19x19 (v5: 与金币图标实际渲染尺寸 19x19 一致)

OUTLINE = (26, 12, 28)        # 深navy黑描边 (参考图粗描边 -> 游戏夜色兼容)
RED_HI = (255, 96, 112)       # 浅红 (上部)
RED_MID = (236, 44, 68)       # 中红 (中部)
RED_DK = (180, 24, 52)        # 深红 (底部+侧缘阴影)
WHITE = (255, 255, 255)       # 高光

# 双耳白色高光 (row, col) — 左右耳各一块, 严格镜像 (中心 x=9)
GLOSS = {(3, 4), (4, 4), (14, 4), (15, 4)}


def _heart_inside(x: float, y: float) -> bool:
    """心形剪影: 双圆叶 + 底三角 (像素中心坐标) — v5: 19x19 满幅"""
    if (x - 5.0) ** 2 + (y - 5.0) ** 2 <= 5.6 ** 2:
        return True
    if (x - 13.0) ** 2 + (y - 5.0) ** 2 <= 5.6 ** 2:
        return True
    # 底三角 (1.0,9.0)-(17.0,9.0)-(9.5,18.6): 重心符号判定 => 底尖达 y18
    ax, ay, bx, by, cx, cy = 1.0, 9.0, 17.0, 9.0, 9.5, 18.6
    d1 = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
    d2 = (cx - bx) * (y - by) - (cy - by) * (x - bx)
    d3 = (ax - cx) * (y - cy) - (ay - cy) * (x - cx)
    has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (has_neg and has_pos)


def build_heart():
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    px = img.load()
    inside = [[_heart_inside(x, y) for x in range(S)] for y in range(S)]

    def nb(x, y):  # 4邻域是否在剪影内
        return 0 <= x < S and 0 <= y < S and inside[y][x]

    for y in range(S):
        for x in range(S):
            if not inside[y][x]:
                continue
            border = not (nb(x + 1, y) and nb(x - 1, y) and nb(x, y + 1) and nb(x, y - 1))
            if border:
                c = OUTLINE
            elif (y, x) in GLOSS:
                c = WHITE
            else:
                # 三层渐变: 上浅 / 中 / 下深
                if y <= 7:
                    c = RED_HI
                elif y <= 11:
                    c = RED_MID
                else:
                    c = RED_DK
                # 侧缘阴影 (左右邻居在外 => 圆弧侧面暗部, 参考图 D 色边)
                if not (nb(x + 1, y) and nb(x - 1, y)):
                    c = RED_DK
            px[x, y] = c + (255,)
    return img


def trim_coin():
    """coin.png (21x21, 可视 x[1,19] y[1,19]) => 裁掉透明边 => 19x19"""
    coin = Image.open(COIN_SRC).convert("RGBA")
    cp = coin.load()
    w, h = coin.size
    xs = [x for x in range(w) for y in range(h) if cp[x, y][3] > 40]
    ys = [y for y in range(h) for x in range(w) if cp[x, y][3] > 40]
    box = (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
    trimmed = coin.crop(box)
    trimmed.save(OUT_COIN, "PNG")
    print("coin trimmed:", coin.size, "->", trimmed.size, "box", box)
    return trimmed


def main():
    os.makedirs(os.path.dirname(OUT_HEART), exist_ok=True)
    os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)
    heart = build_heart()
    heart.save(OUT_HEART, "PNG")
    print("wrote", OUT_HEART, heart.size)
    coin = trim_coin()
    # 审阅图: 深色夜空底, 爱心(14x14) + 金币HUD(裁边后缩到14x14同尺寸) 8x 并排
    from common import upscale
    coin_hud = coin.resize((14, 14), Image.NEAREST)
    canvas = Image.new("RGBA", (14 * 2 + 6, 14), (16, 14, 42, 255))
    canvas.paste(heart, (0, 0), heart)
    canvas.paste(coin_hud, (14 + 6, 0), coin_hud)
    up = upscale(canvas, 8)
    up.save(PREVIEW)
    print("wrote", PREVIEW)


if __name__ == "__main__":
    main()