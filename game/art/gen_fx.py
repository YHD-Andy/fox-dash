"""
gen_fx.py — 障碍物 & 特效素材
障碍 (v5 精简为 4 种): 岩石/冰锥/大雪人/雪球(滚动动画帧)
  - 删除 木箱/低枝/圆木/冰晶 (作用重复)
  - 雪人放大 32×44 三段式; 碰触不扣血 => 跳高减弱 (见 player.gd)
  - 雪球 28×28 圆形 + 8 帧滚动动画 (从屏幕右侧滚入)
特效: 雪尘/跳跃爆发/落地 puff/星光/受击星/金币/速度线
统一使用 形状mask + 描边 + 填充 + 细节 管线, 与狐狸同风格。
原生像素绘制, 导出 3x。
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw, ImageFilter
from common import PAL, save, upscale, EXPORT_SCALE

HERE = os.path.dirname(__file__)

def rgb(k):
    r, g, b = PAL[k]
    return (r, g, b)

def rgba(k, a=255):
    return rgb(k) + (a,)

def make_sprite(size, shape_fn, base_key, detail_fn=None, outline="fox_outline"):
    W, H = size
    mask = Image.new("L", (W, H), 0)
    shape_fn(ImageDraw.Draw(mask))
    dil = mask.filter(ImageFilter.MaxFilter(3))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ring = Image.composite(Image.new("L", (W, H), 0), dil, mask)
    img.paste(Image.new("RGBA", (W, H), rgba(outline)), (0, 0), ring)
    img.paste(Image.new("RGBA", (W, H), rgba(base_key)), (0, 0), mask)
    if detail_fn:
        detail_fn(ImageDraw.Draw(img))
    return img

# ===========================================================================
# 障碍物
# ===========================================================================
def obs_rock(d):
    d.polygon([(3, 20), (6, 10), (12, 6), (20, 8), (25, 14), (24, 20)], fill=255)
def obs_rock_detail(d):
    d.polygon([(8, 11), (12, 8), (17, 9), (13, 13)], fill=rgb("rock_hi"))
    d.polygon([(6, 18), (22, 18), (21, 20), (7, 20)], fill=rgb("rock_low"))
    # v2: 顶部飘雪点缀 — 石顶小积雪团 + 肩部零星雪花 (fox_white 硬像素,
    #     像雪花飘落在石头上; 只点缀不铺雪帽, 全部落在岩石轮廓内部)
    SNOW = rgb("fox_white")
    for (x, y) in ((12, 6), (11, 7), (12, 7), (13, 7),   # 石顶积雪团 (坐在脊线上)
                   (8, 11), (16, 9),                      # 飘落的雪花 (零星点)
                   (19, 9), (20, 10)):                    # 右肩小积雪
        d.point((x, y), fill=SNOW)


def obs_rock_hat_detail(d):
    # v3.2: "白雪小帽子"版 — 分界线去生硬: 雪底缘改不规则波浪 (11-14 起伏,
    #       x13 垂雪点), 帽檐影线跟随波浪走 => 自然积雪线, 不再直切。
    #       形状仍与 v2 完全一样 (同 obs_rock 轮廓, 雪全在轮廓内)。
    d.polygon([(8, 11), (12, 8), (17, 9), (13, 13)], fill=rgb("rock_hi"))
    d.polygon([(6, 18), (22, 18), (21, 20), (7, 20)], fill=rgb("rock_low"))
    SNOW = rgb("fox_white")
    BRIM = (184, 212, 234)          # 淡蓝帽檐影 (与平台雪影 SNOW_LOW 同系)
    top = {6: 10, 7: 10, 8: 9, 9: 9, 10: 8, 11: 7, 12: 6,
           13: 7, 14: 7, 15: 7, 16: 8, 17: 8, 18: 8, 19: 8, 20: 8}
    bot = {6: 12, 7: 11, 8: 12, 9: 13, 10: 12, 11: 11, 12: 12, 13: 14,
           14: 13, 15: 12, 16: 11, 17: 12, 18: 13, 19: 12, 20: 11}
    for x, y0 in top.items():
        for y in range(y0, bot[x] + 1):
            d.point((x, y), fill=SNOW)
        d.point((x, bot[x] + 1), fill=BRIM)   # 帽檐影线随波浪 (贴合雪底缘)

def obs_icespike(d):
    # A 刻面水晶 (v4): 三尖刺, 尖端更高 (5/9/13)
    d.polygon([(2, 26), (7, 5), (11, 26)], fill=255)
    d.polygon([(9, 26), (14, 9), (18, 26)], fill=255)
    d.polygon([(15, 26), (19, 13), (22, 26)], fill=255)
def obs_icespike_detail(d):
    # A 刻面水晶: 左亮刻面/右暗缘/左缘高光/白尖/折射光/基霜
    IL = (168, 228, 255)
    LOW = rgb("ice_low"); HI = rgb("ice_hi"); WH = rgb("fox_white")
    for (x0, tx, x1, ty) in ((2, 7, 11, 5), (9, 14, 18, 9), (15, 19, 22, 13)):
        d.polygon([(x0, 26), (tx, ty), (tx, 26)], fill=IL)    # 左刻面亮
        d.line([(tx, ty), (x1, 26)], fill=LOW)                 # 右缘暗
        d.line([(x0, 26), (tx, ty)], fill=HI)                  # 左缘高光
        for k in range(3):
            d.point((tx, ty + k), fill=WH)                     # 白尖
        d.line([(tx + 1, ty + 5), (tx + 2, ty + 9)], fill=HI)  # 折射光
    d.rectangle([(2, 25), (22, 26)], fill=LOW)                 # 基底
    for (fx, fy) in ((4, 24), (9, 24), (13, 25), (17, 24), (21, 25)):
        d.point((fx, fy), fill=WH)                             # 基部霜点


def obs_icespike_cluster(d):
    # B 晶簇 (v4): 6 根密集团簇, 高低错落
    d.polygon([(1, 26), (4, 15), (7, 26)], fill=255)
    d.polygon([(5, 26), (8, 8), (11, 26)], fill=255)
    d.polygon([(9, 26), (12, 17), (15, 26)], fill=255)
    d.polygon([(12, 26), (15, 6), (18, 26)], fill=255)
    d.polygon([(16, 26), (19, 13), (22, 26)], fill=255)
    d.polygon([(19, 26), (21, 18), (23, 26)], fill=255)
def obs_icespike_cluster_detail(d):
    # B 晶簇: 每根亮左缘/暗右缘/白尖 + 基部霜雪
    IL = (168, 228, 255)
    LOW = rgb("ice_low"); HI = rgb("ice_hi"); WH = rgb("fox_white")
    for (x0, tx, x1, ty) in ((1, 4, 7, 15), (5, 8, 11, 8), (9, 12, 15, 17),
                             (12, 15, 18, 6), (16, 19, 22, 13), (19, 21, 23, 18)):
        d.polygon([(x0, 26), (tx, ty), (tx, 26)], fill=IL)
        d.line([(tx, ty), (x1, 26)], fill=LOW)
        d.line([(x0, 26), (tx, ty)], fill=HI)
        for k in range(2):
            d.point((tx, ty + k), fill=WH)
    d.rectangle([(1, 25), (23, 26)], fill=LOW)
    for (fx, fy) in ((3, 24), (7, 24), (11, 24), (15, 24), (19, 24), (22, 25)):
        d.point((fx, fy), fill=WH)

def obs_snowman(d):
    # 大雪人 v2 (32×44): 三段雪球 + 围巾 + 胡萝卜鼻 + coal 扣子 + 树枝手臂
    d.ellipse([4, 27, 28, 43], fill=255)    # 下身大雪球
    d.ellipse([7, 16, 25, 30], fill=255)    # 中球
    d.ellipse([10, 4, 22, 18], fill=255)    # 头
def obs_snowman_detail(d):
    d.ellipse([6, 30, 17, 41], fill=rgb("fox_light"))       # 下身阴影侧
    d.ellipse([8, 29, 14, 35], fill=rgb("fox_white"))       # 下身高光
    d.rectangle([9, 15, 23, 18], fill=rgb("scarf"))         # 围巾
    d.polygon([(19, 18), (24, 19), (23, 26), (20, 25)], fill=rgb("scarf"))  # 围巾垂尾
    d.point((13, 9), fill=rgb("fox_outline"))               # 眼
    d.point((18, 9), fill=rgb("fox_outline"))
    d.polygon([(15, 11), (22, 12), (15, 13)], fill=rgb("scarf_dark"))  # 胡萝卜鼻
    d.point((16, 22), fill=rgb("fox_outline"))              # 扣子
    d.point((16, 26), fill=rgb("fox_outline"))
    d.line([(7, 21), (2, 17)], fill=rgb("wood_mid"), width=1)      # 左树枝手
    d.line([(3, 18), (2, 21)], fill=rgb("wood_mid"), width=1)
    d.line([(25, 21), (30, 17)], fill=rgb("wood_mid"), width=1)    # 右树枝手
    d.line([(29, 18), (30, 21)], fill=rgb("wood_mid"), width=1)

def obs_snowball(d):
    d.ellipse([2, 2, 25, 25], fill=255)     # 圆形雪球 24×24 (滚动用)
def obs_snowball_detail(d):
    d.ellipse([5, 5, 15, 13], fill=rgb("fox_light"))
    d.ellipse([7, 6, 13, 10], fill=rgb("fox_white"))
    d.point((12, 18), fill=rgb("fox_mid")); d.point((18, 15), fill=rgb("fox_mid"))

def make_snowball_roll_frames(n=8, size=28):
    """雪球滚动动画帧: 球体轮廓与光照固定(光源左上), 表面斑点随角度旋转
    => 无滑动滚动观感。n 帧 = 360°/n 步进, 由 obstacle.gd 按距离选帧。"""
    frames = []
    cx = cy = size // 2                 # 14
    r = size // 2 - 1                   # 13
    # 表面特征 (基准角, 半径比, 尺寸) — 不对称分布 => 旋转可感知
    feats = [(0.3, 0.55, 2), (1.6, 0.68, 1), (2.7, 0.48, 2),
             (4.0, 0.62, 1), (5.2, 0.42, 1)]
    for i in range(n):
        a0 = 2 * math.pi * i / n
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse([cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1],
                  fill=rgb("fox_outline"))                    # 描边
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb("fox_light"))  # 球身
        d.pieslice([cx - r, cy - r, cx + r, cy + r], 15, 165, fill=rgb("fox_mid"))  # 下缘暗
        d.ellipse([cx - r + 3, cy - r + 2, cx - r + 10, cy - r + 8],
                  fill=rgb("fox_white"))                       # 左上高光
        for (fa, fr, fs) in feats:                             # 旋转斑点
            a = fa + a0
            fx = cx + math.cos(a) * fr * r
            fy = cy + math.sin(a) * fr * r
            d.ellipse([fx - fs, fy - fs, fx + fs, fy + fs], fill=rgb("fox_mid"))
        frames.append(img)
    return frames

OBSTACLES = [
    ("rock",      (28, 22), obs_rock,      "rock_mid",   obs_rock_detail),
    ("rock_hat",  (28, 22), obs_rock,      "rock_mid",   obs_rock_hat_detail),  # v3: 白雪帽子版 (与rock各50%)
    ("icespike",  (24, 28), obs_icespike,  "ice_mid",    obs_icespike_detail),
    ("icespike_cluster", (24, 28), obs_icespike_cluster, "ice_mid", obs_icespike_cluster_detail),  # v4: B晶簇 (与icespike各50%)
    ("snowman",   (32, 44), obs_snowman,   "fox_white",  obs_snowman_detail),
    ("snowball",  (28, 28), obs_snowball,  "fox_white",  obs_snowball_detail),
]

# ===========================================================================
# 特效
# ===========================================================================
def fx_dust(d):
    for (cx, cy, r) in [(6, 10, 4), (12, 8, 5), (18, 11, 4), (11, 13, 4)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
def fx_dust_detail(d):
    d.point((8, 9), fill=rgb("fox_white")); d.point((14, 7), fill=rgb("fox_white"))

def fx_jumpburst(d):
    for (cx, cy, r) in [(8, 14, 3), (14, 10, 4), (20, 14, 3), (14, 17, 3)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
def fx_jumpburst_detail(d):
    # 向上爆裂感: 顶部亮三角碎片 + 青色火花 (替代易误读为眼睛的圆点)
    d.polygon([(14, 4), (16, 9), (12, 9)], fill=rgb("fox_white"))
    d.polygon([(8, 8), (9, 12), (7, 12)], fill=rgb("fx_cyan"))
    d.polygon([(20, 8), (21, 12), (19, 12)], fill=rgb("fx_cyan"))

def fx_landpuff(d):
    for (cx, cy, r) in [(5, 10, 3), (11, 8, 4), (17, 8, 4), (23, 10, 3), (14, 12, 4)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)

def fx_sparkle(d):
    d.polygon([(8, 0), (10, 6), (16, 8), (10, 10), (8, 16), (6, 10), (0, 8), (6, 6)], fill=255)
def fx_sparkle_detail(d):
    d.point((8, 8), fill=rgb("fx_white"))

def fx_hitstar(d):
    pts = []
    for i in range(10):
        r = 8 if i % 2 == 0 else 3.5
        a = i * math.pi / 5 - math.pi / 2
        pts.append((9 + r * math.cos(a), 9 + r * math.sin(a)))
    d.polygon(pts, fill=255)
def fx_hitstar_detail(d):
    d.ellipse([6, 6, 12, 12], fill=rgb("fx_gold"))

def fx_coin(d):
    d.ellipse([2, 2, 18, 18], fill=255)
def fx_coin_detail(d):
    # 内斜角环 (bevel)
    d.ellipse([4, 4, 16, 16], fill=rgb("coin_low"))
    d.ellipse([5, 5, 15, 15], fill=rgb("coin_mid"))
    # 居中四角星徽章
    cx, cy = 10, 10
    d.polygon([(cx, cy - 4), (cx + 1, cy - 1), (cx + 4, cy), (cx + 1, cy + 1),
               (cx, cy + 4), (cx - 1, cy + 1), (cx - 4, cy), (cx - 1, cy - 1)],
              fill=rgb("coin_hi"))
    # 左上新月高光
    d.point((7, 6), fill=rgb("coin_hi")); d.point((6, 7), fill=rgb("coin_hi"))

def fx_snowflake(d):
    cx, cy = 8, 8
    for ang in range(0, 360, 60):
        a = math.radians(ang)
        for r in range(1, 7):
            d.point((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))), fill=255)
        bx, by = cx + 4 * math.cos(a), cy + 4 * math.sin(a)
        for s in (-1, 1):
            a2 = a + s * math.pi / 3
            for r in range(1, 3):
                d.point((int(bx + r * math.cos(a2)), int(by + r * math.sin(a2))), fill=255)
def fx_snowflake_detail(d):
    d.point((8, 8), fill=rgb("fx_white"))

def fx_speedline(d):
    d.rectangle([0, 3, 18, 4], fill=255)
    d.rectangle([4, 8, 24, 9], fill=255)
    d.rectangle([2, 13, 14, 14], fill=255)

# 清理: 仅保留游戏引用的 coin; dust/jumpburst/landpuff/sparkle/hitstar/speedline/
# snowflake 的生成函数仍保留在上方, 需要时加回一行即可重新启用
EFFECTS = [
    ("coin",      (21, 21), fx_coin,      "coin_mid",  fx_coin_detail),
]

def sheet(items, cols, pad=6, scale=EXPORT_SCALE):
    imgs = [make_sprite(size, sfn, bkey, dfn) for (_, size, sfn, bkey, dfn) in items]
    fw = max(im.size[0] for im in imgs)
    fh = max(im.size[1] for im in imgs)
    rows = (len(imgs) + cols - 1) // cols
    W = cols * fw + (cols + 1) * pad
    H = rows * fh + (rows + 1) * pad
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        out.paste(im, (pad + c * (fw + pad) + (fw - im.size[0]) // 2,
                       pad + r * (fh + pad) + (fh - im.size[1]) // 2), im)
    return upscale(out, scale)

def main():
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    save(sheet(OBSTACLES, 4), os.path.join(HERE, "out", "obstacles_sheet.png"))
    save(sheet(EFFECTS, 4), os.path.join(HERE, "out", "effects_sheet.png"))
    # 单独导出每个障碍/特效 (3x, 便于程序引用与审阅)
    for (name, size, sfn, bkey, dfn) in OBSTACLES:
        save(upscale(make_sprite(size, sfn, bkey, dfn), EXPORT_SCALE),
             os.path.join(HERE, "out", f"obs_{name}.png"))
    for (name, size, sfn, bkey, dfn) in EFFECTS:
        save(upscale(make_sprite(size, sfn, bkey, dfn), EXPORT_SCALE),
             os.path.join(HERE, "out", f"fx_{name}.png"))
    print("fx done")

if __name__ == "__main__":
    main()