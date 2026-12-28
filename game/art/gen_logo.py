"""
gen_logo.py — "FOX DASH" 像素封面 Logo (Minecraft 式块状立体字 + 游戏冬季美术风格)

设计:
- 字母为 9x12 单元格网格的手工块状字形 (F/O/X/D/A/S/H), 单元格 C=5px => logo ~385px 宽
  (占 640x360 视口 60%, 正中间偏上做封面)
- Minecraft 式 3D: 字形向右下挤出 5 层 (冰蓝=>深navy 渐变暗面)
- 游戏美术风格: 正面 = 雪白渐变 (上亮下暗 + Bayer 抖动过渡 + 冰纹理斑点)
  + 顶缘积雪帽 (不规则隆起/外沿垂搭) + 底缘冰棱 (长短随机) + 深navy 1px 描边
输出: godot/assets/ui/logo_fox_dash.png (原生尺寸 RGBA)
      out/logo_preview.png (3x 放大审阅图, 夜空底)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PAL, save, upscale  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_GODOT = os.path.join(HERE, "..", "godot", "assets", "ui")
OUT_PREVIEW = os.path.join(HERE, "out")

C = 5            # 单元格边长 px
DEPTH = 5        # 3D 挤出层数
GAP = 2          # 字母间距 (单元格)
WORD_GAP = 4     # 词间距 (单元格)

BAYER4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

# 手工块状字形 (9 宽 x 12 高, X=实心) — Minecraft logo 式粗壮笔画 (3 单元格)
GLYPHS = {
    "F": [
        "XXXXXXXXX",
        "XXXXXXXXX",
        "XXX......",
        "XXX......",
        "XXXXXXX..",
        "XXXXXXX..",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXX......",
    ],
    "O": [
        "..XXXXX..",
        ".XXXXXXX.",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        ".XXXXXXX.",
        "..XXXXX..",
    ],
    "X": [
        "XX.....XX",
        "XXX...XXX",
        "XXX...XXX",
        ".XXXXXXX.",
        "..XXXXX..",
        "...XXX...",
        "...XXX...",
        "..XXXXX..",
        ".XXXXXXX.",
        "XXX...XXX",
        "XXX...XXX",
        "XX.....XX",
    ],
    "D": [
        "XXXXXXX..",
        "XXX..XXX.",
        "XXX...XXX",
        "XXX....XX",
        "XXX....XX",
        "XXX....XX",
        "XXX....XX",
        "XXX....XX",
        "XXX....XX",
        "XXX...XXX",
        "XXX..XXX.",
        "XXXXXXX..",
    ],
    "A": [
        "..XXXXX..",
        ".XXXXXXX.",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXXXXXXXX",
        "XXXXXXXXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
    ],
    "S": [
        "XXXXXXXXX",
        "XXXXXXXXX",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXXXXXXXX",
        "XXXXXXXXX",
        "......XXX",
        "......XXX",
        "......XXX",
        "XXXXXXXXX",
        "XXXXXXXXX",
    ],
    "H": [
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXXXXXXXX",
        "XXXXXXXXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
    ],
    # --- GAME OVER 用字 (v2 扩展) ---
    "G": [
        "..XXXXX..",
        ".XXXXXXX.",
        "XXX...XXX",
        "XXX......",
        "XXX......",
        "XXX..XXXX",
        "XXX..XXXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        ".XXXXXXX.",
        "..XXXXX..",
    ],
    "M": [
        "XX.....XX",
        "XX.....XX",
        "XXX...XXX",
        "XX.X.X.XX",
        "XX..X..XX",
        "XX.....XX",
        "XX.....XX",
        "XX.....XX",
        "XX.....XX",
        "XX.....XX",
        "XX.....XX",
        "XX.....XX",
    ],
    "E": [
        "XXXXXXXXX",
        "XXXXXXXXX",
        "XXX......",
        "XXX......",
        "XXXXXX...",
        "XXXXXX...",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXX......",
        "XXXXXXXXX",
        "XXXXXXXXX",
    ],
    "V": [
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        "XXX...XXX",
        ".XX...XX.",
        ".XX...XX.",
        "..XX.XX..",
        "..XX.XX..",
        "...XXX...",
        "...XXX...",
        "....X....",
    ],
    "R": [
        "XXXXXXX..",
        "XXX...XXX",
        "XXX....XX",
        "XXX....XX",
        "XXX....XX",
        "XXX...XXX",
        "XXX..XXX.",
        "XXXXXXX..",
        "XXXXXX...",
        "XXX..XX..",
        "XXX...XX.",
        "XXX....XX",
    ],
}


def _h(x, y):
    """确定性哈希 (雪帽隆起/冰棱分布用)"""
    return ((x * 73856093) ^ (y * 19349663)) & 0x7FFFFFFF


def build_cell_mask(text):
    """'FOX DASH' -> 单元格布尔网格 (12 行; 每字母 9 列 + 间距列)"""
    # 校验: 所有字形必须 12 行 x 9 列 (曾经 M 混入 10 宽行 => 剪切错位成斜线)
    for ch, g in GLYPHS.items():
        assert len(g) == 12, "glyph %s: %d rows" % (ch, len(g))
        for row in g:
            assert len(row) == 9, "glyph %s row '%s': %d wide" % (ch, row, len(row))
    strips = []                      # 每条 = 12 行的 1 列
    for ch in text:
        if ch == " ":
            strips += [[0] * 12 for _ in range(WORD_GAP)]
            continue
        g = GLYPHS[ch]
        rows = [1 if c == "X" else 0 for row in g for c in row]   # 108, 行优先
        for cx in range(9):
            strips.append([rows[ry * 9 + cx] for ry in range(12)])
        strips += [[0] * 12 for _ in range(GAP)]
    while strips and all(v == 0 for v in strips[-1]):
        strips.pop()
    return [[s[r] for s in strips] for r in range(12)]


def make_logo(text="FOX DASH"):
    snow_hi, snow_mid, snow_low = PAL["snow_hi"], PAL["snow_mid"], PAL["snow_low"]
    ice_hi, ice_mid = PAL["ice_hi"], PAL["ice_mid"]
    EXT_NEAR = (56, 70, 106)     # 挤出面近端 (冰蓝暗)
    EXT_FAR = (30, 38, 66)       # 挤出面远端 (深 navy)
    OUTLINE = (16, 15, 40)       # 描边

    # 单元格网格 -> 像素掩码
    grid = build_cell_mask(text)
    gw = len(grid[0])
    cw, ch = gw * C, 12 * C
    ox, oy = 3, 6                       # 内容原点 (留雪帽/描边边距)
    W = cw + DEPTH + 8
    H = ch + DEPTH + 14
    img = _new_img(W, H)
    px = img.load()

    mask = [[False] * W for _ in range(H)]
    for cy in range(12):
        for cx in range(gw):
            if grid[cy][cx]:
                for yy in range(C):
                    for xx in range(C):
                        mask[oy + cy * C + yy][ox + cx * C + xx] = True

    def setp(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            px[x, y] = (c[0], c[1], c[2], 255)

    def in_mask(x, y):
        return 0 <= x < W and 0 <= y < H and mask[y][x]

    # === 1. 3D 挤出 (右下, 远->近) ===
    for d in range(DEPTH, 0, -1):
        t = 1.0 - (d - 1) / max(1, DEPTH - 1)      # 深层更暗
        c = tuple(int(EXT_FAR[i] + (EXT_NEAR[i] - EXT_FAR[i]) * t) for i in range(3))
        # 平移掩码绘制
        for y in range(oy - 1, min(H, oy + ch + d + 2)):
            for x in range(ox - 1, min(W, ox + cw + d + 2)):
                sy, sx = y - (d + 1), x - d
                if 0 <= sy < H and 0 <= sx < W and mask[sy][sx]:
                    setp(x, y, c)

    # === 2. 正面 (雪白渐变 + 抖动过渡 + 冰斑 + 右下斜切暗边) ===
    for y in range(oy, oy + ch):
        y_rel = (y - oy) / ch
        for x in range(ox, ox + cw):
            if not mask[y][x]:
                continue
            th = BAYER4[y % 4][x % 4] / 16.0
            if y_rel < 0.40:
                c = snow_hi
            elif y_rel < 0.46:
                c = snow_hi if th < (y_rel - 0.40) / 0.06 else snow_mid
            else:
                c = snow_mid
            if _h(x, y) % 17 == 0:
                c = snow_low                     # 冰纹理斑点
            # 斜切: 右/下边缘 1px 暗
            if not in_mask(x + 1, y) or not in_mask(x, y + 1):
                c = snow_low
            setp(x, y, c)

    # === 3. 顶缘积雪帽 (隆起 + 外沿垂搭, 不规则) ===
    cap = [[False] * W for _ in range(H)]
    for y in range(oy, oy + ch):
        for x in range(ox, ox + cw):
            if mask[y][x] and not in_mask(x, y - 1):     # 顶缘像素
                cap[y - 1][x] = True
                if _h(x, y) % 5 == 0 and y >= 2:
                    cap[y - 2][x] = True                  # 隆起
                # 外沿垂搭: 相邻列若也是字母 => 帽外扩 1px (角部包裹感)
                if in_mask(x - 1, y) and not in_mask(x - 1, y - 1):
                    cap[y - 1][x - 1] = True
                if in_mask(x + 1, y) and not in_mask(x + 1, y - 1):
                    cap[y - 1][x + 1] = True
    for y in range(H):
        for x in range(W):
            if cap[y][x]:
                setp(x, y, snow_hi)
                if _h(x + 31, y) % 9 == 0:
                    setp(x, y, snow_mid)                  # 阴影斑点

    # === 4. 底缘冰棱 (下半部底缘, 长短随机, 尖端亮) ===
    for y in range(oy + ch // 2, oy + ch):
        for x in range(ox, ox + cw):
            if mask[y][x] and not in_mask(x, y + 1) and _h(x, y) % 3 < 2:
                ln = 2 + _h(x + 7, y + 3) % 4
                for k in range(1, ln + 1):
                    setp(x, y + k, ice_hi if k == ln else ice_mid)

    # === 5. 深navy 1px 描边 (整体轮廓) ===
    drawn = [[px[x, y][3] > 0 for x in range(W)] for y in range(H)]
    outline_px = []
    for y in range(H):
        for x in range(W):
            if drawn[y][x]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < W and 0 <= ny < H and drawn[ny][nx]:
                    outline_px.append((x, y))
                    break
    for x, y in outline_px:
        setp(x, y, OUTLINE)
    return img


def _new_img(w, h):
    from PIL import Image
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def main():
    os.makedirs(OUT_GODOT, exist_ok=True)
    os.makedirs(OUT_PREVIEW, exist_ok=True)
    logo = make_logo("FOX DASH")
    save(logo, os.path.join(OUT_GODOT, "logo_fox_dash.png"))
    # GAME OVER logo (v2: 结算画面 — 与 FOX DASH 同字体同位置)
    logo_go = make_logo("GAME OVER")
    save(logo_go, os.path.join(OUT_GODOT, "logo_game_over.png"))
    # 审阅图: 夜空底 3x 放大 (两个 logo 上下叠排)
    from PIL import Image
    bg = Image.new("RGBA", (max(logo.width, logo_go.width) + 20,
                            logo.height + logo_go.height + 30), (16, 14, 42, 255))
    bg.paste(logo, (10, 10), logo)
    bg.paste(logo_go, (10, logo.height + 20), logo_go)
    save(upscale(bg, 3), os.path.join(OUT_PREVIEW, "logo_preview.png"))
    print("logo ok:", logo.size, "+ game_over:", logo_go.size)


if __name__ == "__main__":
    main()