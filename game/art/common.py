"""
common.py — 统一美术规格 & 工具
所有素材共用本模块的调色板与像素放大规则，保证全局像素大小一致。

规格约定
--------
- 游戏逻辑分辨率: 640 x 360 (16:9)
- 美术像素(art pixel) = 1 个原生像素; 导出审阅图统一 3x NEAREST 放大
  => 背景 640x360 -> 1920x1080
  => 任意素材的 1 个美术像素在审阅图中都是 3x3 像素块 (全局一致)
"""
from PIL import Image

# ---------------------------------------------------------------------------
# 全局规格
# ---------------------------------------------------------------------------
GAME_W, GAME_H = 640, 360          # 游戏逻辑分辨率
EXPORT_SCALE = 3                   # 审阅图统一放大倍数 (1 art px = 3x3 screen px)
GROUND_Y = 300                     # 地面线 (角色脚底所在 y)

# ---------------------------------------------------------------------------
# 统一调色板 (冷色夜景 + 白色雪狐 + 暖色围巾点缀)
# ---------------------------------------------------------------------------
PAL = {
    # 夜空 (参考图: 深靛蓝 -> 紫罗兰 -> 薰衣草)
    "sky_top":      (16, 15, 44),
    "sky_mid":      (28, 25, 62),
    "sky_low":      (42, 36, 80),
    "sky_horizon":  (74, 63, 110),
    "galaxy":       (125, 114, 160),
    "galaxy_hi":    (158, 148, 192),
    "star":         (200, 196, 224),
    "star_hi":      (236, 234, 248),
    "moon":         (222, 219, 240),
    "moon_shade":   (176, 170, 205),
    # 山脉剪影
    "mtn_far":      (38, 28, 62),
    "mtn_near":     (26, 19, 48),
    # 雪地
    "snow_hi":      (226, 233, 250),
    "snow_mid":     (192, 204, 233),
    "snow_low":     (154, 169, 209),
    "snow_deep":    (114, 129, 174),
    # 雪狐 (白色皮毛 + 蓝灰阴影)
    "fox_white":    (244, 246, 252),
    "fox_light":    (216, 224, 242),
    "fox_mid":      (176, 189, 223),
    "fox_deep":     (124, 137, 178),
    "fox_outline":  (34, 27, 58),
    "fox_pink":     (240, 186, 202),
    # 围巾 (暖色点缀, 与冷夜景形成对比)
    "scarf":        (255, 138, 61),
    "scarf_dark":   (214, 94, 30),
    # 障碍: 岩石 / 冰 / 木
    "rock_hi":      (152, 157, 184),
    "rock_mid":     (110, 116, 148),
    "rock_low":      (74, 80, 112),
    "rock_out":      (44, 47, 72),
    "ice_hi":       (210, 244, 255),
    "ice_mid":      (110, 206, 255),
    "ice_low":      (56, 150, 204),
    "ice_out":      (30, 70, 110),
    "wood_hi":      (176, 122, 82),
    "wood_mid":     (140, 94, 62),
    "wood_low":     (104, 70, 46),
    "wood_out":     (66, 46, 32),
    # 金币
    "coin_hi":      (255, 240, 120),
    "coin_mid":     (255, 204, 40),
    "coin_low":     (214, 156, 20),
    "coin_out":     (130, 92, 10),
    # 特效
    "fx_white":     (255, 255, 255),
    "fx_cyan":      (160, 232, 255),
    "fx_lav":       (206, 160, 255),
    "fx_gold":      (255, 224, 130),
}

# 字母 -> 颜色键 (用于字符串画)
CHAR_MAP = {
    ".": None,
    "K": "fox_outline",
    "W": "fox_white",
    "L": "fox_light",
    "M": "fox_mid",
    "D": "fox_deep",
    "S": "scarf",
    "R": "scarf_dark",
    "P": "fox_pink",
    "E": "fox_outline",   # 眼睛
    "G": "fox_white",     # 眼睛高光
    "N": "fox_outline",   # 鼻子
}


def hx(name):
    """返回调色板颜色的 #rrggbb 字符串。"""
    r, g, b = PAL[name]
    return "#%02x%02x%02x" % (r, g, b)


def color_of(char):
    key = CHAR_MAP.get(char, None)
    if key is None:
        return None
    return PAL[key]


def upscale(img, factor=EXPORT_SCALE):
    """NEAREST 整数倍放大, 保持硬像素边缘。"""
    w, h = img.size
    return img.resize((w * factor, h * factor), Image.NEAREST)


def render_frame(lines, scale=EXPORT_SCALE):
    """把字符串画渲染成放大后的 RGBA 图像。"""
    h = len(lines)
    w = max(len(r) for r in lines)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(lines):
        for x, ch in enumerate(row):
            c = color_of(ch)
            if c is not None:
                px[x, y] = (c[0], c[1], c[2], 255)
    return upscale(img, scale)


def render_frame_native(lines):
    """渲染为原生尺寸 (1 art px = 1 image px) 的 RGBA。"""
    h = len(lines)
    w = max(len(r) for r in lines)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for y, row in enumerate(lines):
        for x, ch in enumerate(row):
            c = color_of(ch)
            if c is not None:
                px[x, y] = (c[0], c[1], c[2], 255)
    return img


def sprite_sheet(frames, cols, scale=EXPORT_SCALE, bg=None, pad=8):
    """把若干同尺寸 frame 拼成 sprite sheet。frames 为原生尺寸 PIL 图像列表。"""
    if not frames:
        raise ValueError("no frames")
    fw, fh = frames[0].size
    rows = (len(frames) + cols - 1) // cols
    W = cols * fw + (cols + 1) * pad
    H = rows * fh + (rows + 1) * pad
    sheet = Image.new("RGBA", (W, H), bg if bg else (0, 0, 0, 0))
    for i, f in enumerate(frames):
        r, c = divmod(i, cols)
        x = pad + c * (fw + pad)
        y = pad + r * (fh + pad)
        sheet.paste(f, (x, y), f)
    return upscale(sheet, scale)


def save(img, path):
    img.save(path, "PNG")
    print("wrote", path, img.size)