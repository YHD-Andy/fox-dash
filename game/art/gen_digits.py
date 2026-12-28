"""
gen_digits.py — HUD 分数像素数字 0-9 (精灵表, 每字 9x12)

风格: 与游戏一致 — 雪白色字身 + 深navy 1px 描边 (与爱心/logo同语言),
块状粗笔画像素字 (7x10 字身 + 描边 => 9x12 每字)。
10 个数字横向拼接 => 90x12 精灵表; Godot 侧用 AtlasTexture 按列取字。
输出: godot/assets/ui/digits.png + out/digits_preview_8x.png
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "godot", "assets", "ui", "digits.png")
PREVIEW = os.path.join(HERE, "out", "digits_preview_8x.png")

FILL = (238, 244, 252)        # 雪白字身
OUTLINE = (20, 16, 42)        # 深navy 描边

# 7 宽 x 10 高 块状数字 (X=实心)
GLYPHS = {
    "0": [
        ".XXXXX.",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        ".XXXXX.",
    ],
    "1": [
        "..XX...",
        ".XXX...",
        "..XX...",
        "..XX...",
        "..XX...",
        "..XX...",
        "..XX...",
        "..XX...",
        "..XX...",
        ".XXXXX.",
    ],
    "2": [
        ".XXXXX.",
        "XX...XX",
        "....XX.",
        "...XX..",
        "..XX...",
        ".XX....",
        "XX.....",
        "XX.....",
        "XX.....",
        "XXXXXXX",
    ],
    "3": [
        ".XXXXX.",
        "XX...XX",
        ".....XX",
        ".....XX",
        ".XXXXX.",
        ".....XX",
        ".....XX",
        ".....XX",
        "XX...XX",
        ".XXXXX.",
    ],
    "4": [
        "....XX.",
        "...XXX.",
        "..X.XX.",
        ".X..XX.",
        "XX..XX.",
        "XXXXXXX",
        "....XX.",
        "....XX.",
        "....XX.",
        "....XX.",
    ],
    "5": [
        "XXXXXXX",
        "XX.....",
        "XX.....",
        "XXXXX..",
        ".....XX",
        ".....XX",
        ".....XX",
        ".....XX",
        "XX...XX",
        ".XXXXX.",
    ],
    "6": [
        ".XXXXX.",
        "XX...XX",
        "XX.....",
        "XXXXX..",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        ".XXXXX.",
    ],
    "7": [
        "XXXXXXX",
        "XX...XX",
        ".....XX",
        "....XX.",
        "....XX.",
        "...XX..",
        "...XX..",
        "..XX...",
        "..XX...",
        "..XX...",
    ],
    "8": [
        ".XXXXX.",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        ".XXXXX.",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        ".XXXXX.",
    ],
    "9": [
        ".XXXXX.",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        "XX...XX",
        ".XXXXXX",
        ".....XX",
        ".....XX",
        "XX...XX",
        ".XXXXX.",
    ],
}

GW, GH = 7, 10          # 字身
CW, CH = GW + 2, GH + 2  # 每字画布 (含描边) = 9x12


def build_sheet():
    sheet = Image.new("RGBA", (CW * 10, CH), (0, 0, 0, 0))
    sp = sheet.load()
    for di, ch in enumerate("0123456789"):
        g = GLYPHS[ch]
        ox, oy = di * CW + 1, 1     # 字身在画布内偏移 1px (留描边位)
        # 字身
        for y in range(GH):
            for x in range(GW):
                if g[y][x] == "X":
                    sp[ox + x, oy + y] = FILL + (255,)
        # 描边: 画布内、字身外、4邻域接触字身 => OUTLINE
        def in_glyph(x, y):
            gx, gy = x - ox, y - oy
            return 0 <= gx < GW and 0 <= gy < GH and g[gy][gx] == "X"
        for y in range(CH):
            for x in range(CW):
                px_x, px_y = di * CW + x, y
                if sp[px_x, px_y][3] > 0:
                    continue
                if any(in_glyph(x + dx, y + dy)
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    sp[px_x, px_y] = OUTLINE + (255,)
    return sheet


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    os.makedirs(os.path.dirname(PREVIEW), exist_ok=True)
    sheet = build_sheet()
    sheet.save(OUT, "PNG")
    print("wrote", OUT, sheet.size)
    # 审阅图: 夜空底 8x
    from common import upscale
    bg = Image.new("RGBA", (sheet.width + 8, sheet.height + 8), (16, 14, 42, 255))
    bg.paste(sheet, (4, 4), sheet)
    upscale(bg, 8).save(PREVIEW)
    print("wrote", PREVIEW)


if __name__ == "__main__":
    main()