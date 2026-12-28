"""
gen_fox.py — 白色雪狐主角 (v5 精修)
改进: 尖口鼻 / 大蓬松尾巴 / 清晰跳跃&下落&奔跑步态 / 围巾打结+流苏 / 待机呼吸
chibi 比例, 朝向: 右。画布 44x32。
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw, ImageFilter
from common import PAL, save, upscale, EXPORT_SCALE

HERE = os.path.dirname(__file__)
W, H = 44, 32

def rgb(k):
    r, g, b = PAL[k]
    return (r, g, b)

def rgba(k, a=255):
    return rgb(k) + (a,)

def thick_px(d, x0, y0, x1, y1, color, width=2):
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx - dy
    x, y = x0, y0
    hw = width // 2
    for _ in range(4096):
        d.rectangle([x - hw, y - hw, x - hw + width - 1, y - hw + width - 1], fill=color)
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy; x += sx
        if e2 < dx:
            err += dx; y += sy

def tri(d, pts, color):
    d.polygon(pts, fill=color)

def leg_geometry(phase, bdy, leg_amp):
    hip_y = 22 + bdy
    fs = math.sin(phase) * leg_amp
    bs = math.sin(phase + math.pi) * leg_amp
    fl = max(0.0, math.sin(phase)) * 2.5
    bl = max(0.0, math.sin(phase + math.pi)) * 2.5
    far = [(21, hip_y, int(round(21 - fs * 0.6)), 28 + bdy),
           (14, hip_y, int(round(14 - bs * 0.6)), 28 + bdy)]
    near = [(23, hip_y, int(round(23 + fs)), int(round(30 + bdy - fl))),
            (12, hip_y, int(round(12 + bs)), int(round(30 + bdy - bl)))]
    return far, near

# ---------------------------------------------------------------------------
# 轮廓层
# ---------------------------------------------------------------------------
def draw_silhouette(d, phase=0.0, bdy=0, tuck=0, curl=0, ear_flat=0, leg_amp=5,
                    fall=0, ear_twitch=0, wind=0):
    if curl:
        d.ellipse([10, 8, 34, 30], fill=255)   # 团球
        return
    # --- 大蓬松尾巴 (整体下移给梢部留上扬空间, 避免下落帧梢部被画布顶边裁成平口;
    #      wind: 根部固定贴身体, 梢部随风摆幅最大 => 柔性物理;
    #      非对称摆幅: 跃起下垂(K=10, 需明显垂尾) > 下落上扬(K=6, 梢部防裁切) ---
    K = 10.0 if wind > 0 else 6.0
    tail = [(15, 21, 6), (12, 19, 6), (9, 17, 6), (7, 14, 6), (6, 12, 5)]
    tail_t = [0.0, 0.35, 0.65, 0.88, 1.0]      # 距根部归一化 (梢部摆幅最大)
    for (cx, cy, r), t in zip(tail, tail_t):
        dy = int(round(wind * K * t))
        d.ellipse([cx - r, cy - r + bdy + dy, cx + r, cy + r + bdy + dy], fill=255)
    # 毛刺 (蓬松剪影, 跟随下移后的尾巴; 梢部毛刺摆幅大, 根部小)
    fur_dy = [int(round(wind * K * t)) for t in (0.9, 0.6, 0.3)]
    tri(d, [(10, 13 + bdy + fur_dy[0]), (5, 10 + bdy + fur_dy[0]), (12, 11 + bdy + fur_dy[0])], 255)
    tri(d, [(13, 16 + bdy + fur_dy[1]), (7, 14 + bdy + fur_dy[1]), (13, 20 + bdy + fur_dy[1])], 255)
    tri(d, [(9, 19 + bdy + fur_dy[2]), (5, 17 + bdy + fur_dy[2]), (11, 23 + bdy + fur_dy[2])], 255)
    # --- 身体 ---
    d.ellipse([9, 15 + bdy, 27, 26 + bdy], fill=255)
    # --- 头 (颅骨) ---
    d.ellipse([22, 4 + bdy, 38, 20 + bdy], fill=255)
    # --- 脖子 ---
    d.polygon([[23, 14 + bdy], [30, 14 + bdy], [28, 22 + bdy], [23, 22 + bdy]], fill=255)
    # --- 尖口鼻 (向右收窄) ---
    d.polygon([[34, 10 + bdy], [40, 12 + bdy], [43, 14 + bdy], [40, 17 + bdy], [34, 18 + bdy]],
              fill=255)
    # --- 耳朵 (v6.1: 左右耳同高 — 右耳基部抬1px贴合颅顶, 内耳粉色同步) ---
    if not ear_flat:
        tw = ear_twitch
        tri(d, [(27, 0 + bdy + tw), (24, 8 + bdy), (31, 6 + bdy)], 255)   # 左耳(可抽动)
        tri(d, [(34, 0 + bdy), (31, 6 + bdy), (37, 8 + bdy)], 255)        # 右耳
    else:
        tri(d, [(26, 3 + bdy), (23, 9 + bdy), (30, 8 + bdy)], 255)
        tri(d, [(33, 3 + bdy), (30, 8 + bdy), (36, 8 + bdy)], 255)
    # --- 腿 ---
    hip_y = 22 + bdy
    if tuck:            # 跳跃: 腿向后收拢 (扑跃)
        thick_px(d, 23, hip_y, 18, hip_y + 1, 255, 3)
        thick_px(d, 12, hip_y, 7, hip_y + 1, 255, 3)
    elif fall:          # 下落: 腿向下前伸
        thick_px(d, 23, hip_y, 26, hip_y + 6, 255, 3)
        thick_px(d, 12, hip_y, 9, hip_y + 6, 255, 3)
    else:
        far, near = leg_geometry(phase, bdy, leg_amp)
        for (x0, y0, x1, y1) in far:
            thick_px(d, x0, y0, x1, y1, 255, 2)
        for (x0, y0, x1, y1) in near:
            thick_px(d, x0, y0, x1, y1, 255, 3)

# ---------------------------------------------------------------------------
# 细节层
# ---------------------------------------------------------------------------
def draw_details(d, phase=0.0, bdy=0, tuck=0, curl=0, ear_flat=0, hit=False,
                 leg_amp=5, fall=0, ear_twitch=0, wind=0):
    if curl:
        d.arc([12, 10, 32, 28], start=200, end=340, fill=rgb("fox_light"), width=2)
        d.arc([16, 14, 30, 26], start=200, end=340, fill=rgb("fox_mid"), width=1)
        tri(d, [(24, 12), (22, 16), (27, 15)], rgb("fox_pink"))
        d.rectangle([27, 16, 28, 17], fill=rgb("fox_outline"))
        return
    # 身体下部阴影 (顶光: 上亮下暗) — 先画, 腿随后叠在上面保证完整可见
    d.ellipse([10, 20 + bdy, 26, 26 + bdy], fill=rgb("fox_light"))
    d.ellipse([12, 22 + bdy, 25, 26 + bdy], fill=rgb("fox_mid"))
    d.ellipse([14, 24 + bdy, 24, 27 + bdy], fill=rgb("fox_deep"))  # 底缘加深, 脱离雪色
    # 腿部层次 (叠在腹部阴影上)
    if tuck:
        thick_px(d, 23, 22 + bdy, 18, 23 + bdy, rgb("fox_white"), 3)
        thick_px(d, 12, 22 + bdy, 7, 23 + bdy, rgb("fox_white"), 3)
    elif fall:
        thick_px(d, 23, 22 + bdy, 26, 28 + bdy, rgb("fox_white"), 3)
        thick_px(d, 12, 22 + bdy, 9, 28 + bdy, rgb("fox_white"), 3)
        thick_px(d, 21, 22 + bdy, 23, 27 + bdy, rgb("fox_mid"), 2)
        thick_px(d, 14, 22 + bdy, 12, 27 + bdy, rgb("fox_mid"), 2)
    else:
        far, near = leg_geometry(phase, bdy, leg_amp)
        for (x0, y0, x1, y1) in far:
            thick_px(d, x0, y0, x1, y1, rgb("fox_mid"), 2)
        for (x0, y0, x1, y1) in near:
            thick_px(d, x0, y0, x1, y1, rgb("fox_white"), 3)
    # 头顶高光
    d.ellipse([25, 5 + bdy, 36, 10 + bdy], fill=rgb("fox_white"))
    # 尾巴下缘阴影 (顶光: 上亮下暗; 跟随下移后的尾巴, 非对称摆幅与尾巴一致)
    _tk = 10.0 if wind > 0 else 6.0
    _tsd = int(round(wind * _tk * 0.55))
    d.ellipse([7, 17 + bdy + _tsd, 15, 25 + bdy + _tsd], fill=rgb("fox_light"))
    d.ellipse([9, 19 + bdy + _tsd, 15, 25 + bdy + _tsd], fill=rgb("fox_mid"))
    # 耳内粉 (v6.1: 跟随耳朵位移; 右耳尖抬1px与左耳同高)
    tw = ear_twitch
    if not ear_flat:
        tri(d, [(27, 2 + bdy + tw), (25, 7 + bdy), (29, 6 + bdy)], rgb("fox_pink"))
        tri(d, [(34, 2 + bdy), (32, 6 + bdy), (35, 6 + bdy)], rgb("fox_pink"))
    else:
        tri(d, [(26, 4 + bdy), (24, 8 + bdy), (28, 7 + bdy)], rgb("fox_pink"))
        tri(d, [(33, 4 + bdy), (31, 8 + bdy), (34, 8 + bdy)], rgb("fox_pink"))
    # 眼睛
    if hit:
        thick_px(d, 30, 9 + bdy, 33, 12 + bdy, rgb("fox_outline"), 1)
        thick_px(d, 33, 9 + bdy, 30, 12 + bdy, rgb("fox_outline"), 1)
    else:
        d.rectangle([31, 9 + bdy, 32, 11 + bdy], fill=rgb("fox_outline"))
        d.point((32, 9 + bdy), fill=rgb("fox_white"))
    # 鼻子 (口鼻尖端)
    d.rectangle([41, 13 + bdy, 42, 14 + bdy], fill=rgb("fox_outline"))
    # 嘴
    d.point((39, 16 + bdy), fill=rgb("fox_mid"))
    # 围巾 (脖子) + 结 + 飘动流苏
    draw_scarf(d, bdy, wind)

def draw_scarf(d, bdy, wind=0):
    # 围脖 (贴着脖子, 头身交界; 固定)
    d.rectangle([21, 16 + bdy, 29, 19 + bdy], fill=rgb("scarf"))
    d.rectangle([21, 19 + bdy, 29, 20 + bdy], fill=rgb("scarf_dark"))
    # 结 (脖子前侧小结; 固定)
    d.rectangle([27, 15 + bdy, 30, 18 + bdy], fill=rgb("scarf_dark"))
    d.point((28, 16 + bdy), fill=rgb("scarf"))
    # 飘动尾端 (wind: 靠结端摆幅小 => 梢部摆幅大, 柔性布料物理;
    #      非对称: 跃起下垂(K=8, 明显下飘) > 下落上扬(K=5))
    _sk = 8.0 if wind > 0 else 5.0
    def _sy(t, y):
        return y + bdy + int(round(wind * _sk * t))
    d.rectangle([16, _sy(0.40, 13), 22, _sy(0.40, 16)], fill=rgb("scarf"))
    d.rectangle([12, _sy(0.70, 12), 17, _sy(0.70, 15)], fill=rgb("scarf"))
    d.rectangle([9, _sy(0.90, 11), 13, _sy(0.90, 14)], fill=rgb("scarf_dark"))
    # 流苏 (末端小穗, 摆幅最大)
    d.point((8, _sy(1.0, 11)), fill=rgb("scarf_dark"))
    d.point((8, _sy(1.0, 13)), fill=rgb("scarf"))
    d.point((9, _sy(1.0, 14)), fill=rgb("scarf_dark"))

# ---------------------------------------------------------------------------
# 趴姿阵亡帧 (腹部贴地 / 头低垂触地 / 耳平贴后掠 / 闭眼 / 前腿前伸瘫倒 / 尾与围巾拖地)
# ---------------------------------------------------------------------------
def draw_prone_silhouette(d):
    # 身体: 低平, 腹部贴地 (底 y~30)
    d.ellipse([12, 23, 33, 30], fill=255)
    # 胸/前肩 (略抬, 与身体充分重叠成一体)
    d.ellipse([24, 22, 38, 30], fill=255)
    # 头 (前右, 低垂)
    d.ellipse([32, 23, 42, 30], fill=255)
    # 颈 (平滑连接头身)
    d.polygon([[29, 24], [37, 24], [36, 29], [29, 29]], fill=255)
    # 口鼻 (向右下)
    d.polygon([[40, 26], [44, 28], [43, 30], [39, 30]], fill=255)
    # 耳朵: 竖直尖耳 (用户偏好版本 — 粉色内耳, 从低垂的头颅上竖起)
    tri(d, [(33, 18), (30, 24), (36, 23)], 255)   # 后耳 (竖直尖)
    tri(d, [(38, 18), (35, 23), (41, 24)], 255)   # 前耳 (竖直尖)
    # 前腿 (向前伸展, 瘫倒姿)
    thick_px(d, 33, 28, 42, 30, 255, 2)
    # 后腿 (蜷身, 后部隆起)
    d.ellipse([12, 26, 21, 30], fill=255)
    # 尾巴 (平铺拖地在左后; 与身体重叠相连)
    d.ellipse([5, 26, 15, 30], fill=255)
    d.ellipse([2, 27, 8, 30], fill=255)

def draw_prone_details(d):
    # 身体阴影 (极简: 仅底缘一条暗线, 保持白色一体感)
    d.ellipse([15, 28, 31, 30], fill=rgb("fox_light"))
    # 尾巴: 梢部白尖高光 + 极淡下缘 (蓬松感, 不发灰)
    d.ellipse([3, 27, 8, 29], fill=rgb("fox_white"))
    d.ellipse([5, 29, 14, 30], fill=rgb("fox_light"))
    # 胸背高光
    d.ellipse([26, 22, 37, 26], fill=rgb("fox_white"))
    d.ellipse([33, 23, 41, 26], fill=rgb("fox_white"))
    # 耳内粉 (竖直耳的内耳)
    tri(d, [(33, 20), (31, 24), (35, 23)], rgb("fox_pink"))
    tri(d, [(38, 20), (36, 23), (40, 24)], rgb("fox_pink"))
    # 眼睛 (闭目阵亡: 一条眼线)
    thick_px(d, 35, 27, 39, 27, rgb("fox_outline"), 1)
    # 鼻子
    d.rectangle([42, 27, 43, 28], fill=rgb("fox_outline"))
    # 围巾 (颈圈)
    d.rectangle([28, 24, 36, 27], fill=rgb("scarf"))
    d.rectangle([28, 26, 36, 28], fill=rgb("scarf_dark"))
    # 围巾飘带拖曳在地上 (颈后短段, 与尾巴分离)
    d.rectangle([22, 27, 29, 29], fill=rgb("scarf"))
    d.rectangle([18, 28, 23, 30], fill=rgb("scarf_dark"))
    # 流苏
    d.point((17, 29), fill=rgb("scarf_dark"))

def make_fox_prone():
    mask = Image.new("L", (W, H), 0)
    draw_prone_silhouette(ImageDraw.Draw(mask))
    dil = mask.filter(ImageFilter.MaxFilter(3))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ring_mask = Image.composite(Image.new("L", (W, H), 0), dil, mask)
    img.paste(Image.new("RGBA", (W, H), rgba("fox_outline")), (0, 0), ring_mask)
    img.paste(Image.new("RGBA", (W, H), rgba("fox_white")), (0, 0), mask)
    draw_prone_details(ImageDraw.Draw(img))
    return img

# ---------------------------------------------------------------------------
def make_fox(phase=0.0, bdy=0, tuck=0, curl=0, ear_flat=0, hit=False,
             leg_amp=5, fall=0, ear_twitch=0, wind=0):
    mask = Image.new("L", (W, H), 0)
    draw_silhouette(ImageDraw.Draw(mask), phase, bdy, tuck, curl, ear_flat,
                    leg_amp, fall, ear_twitch, wind)
    dil = mask.filter(ImageFilter.MaxFilter(3))
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ring_mask = Image.composite(Image.new("L", (W, H), 0), dil, mask)
    img.paste(Image.new("RGBA", (W, H), rgba("fox_outline")), (0, 0), ring_mask)
    img.paste(Image.new("RGBA", (W, H), rgba("fox_white")), (0, 0), mask)
    draw_details(ImageDraw.Draw(img), phase, bdy, tuck, curl, ear_flat, hit,
                 leg_amp, fall, ear_twitch, wind)
    return img

# ---------------------------------------------------------------------------
def build_frames():
    f = {}
    # 待机: 呼吸 (身体起伏) + 耳朵抽动
    f["idle0"] = make_fox(leg_amp=0)
    f["idle1"] = make_fox(bdy=1, leg_amp=0, ear_twitch=-2)
    # 跑步循环 (4 帧): 伸展(相位π/2, 3π/2) 与 收拢(相位0, π) 交替 + 身体起伏
    f["run0"] = make_fox(phase=math.pi/2, bdy=-1, leg_amp=8)      # 伸展: 前腿前/后腿后
    f["run1"] = make_fox(phase=0.0, bdy=0, leg_amp=8)             # 收拢: 腿垂直并拢
    f["run2"] = make_fox(phase=3*math.pi/2, bdy=-1, leg_amp=8)    # 反伸展: 前腿后/后腿前
    f["run3"] = make_fox(phase=math.pi, bdy=0, leg_amp=8)         # 收拢
    # 跳跃: 腿后收 + 耳后掠 + 上升; wind=+1 => 围巾向下飘垂 / 尾巴下垂 (上升迎面风)
    f["jump"] = make_fox(bdy=-2, tuck=1, ear_flat=1, leg_amp=0, wind=1)
    # 下落: 腿下探 + 耳竖直; wind=-1 => 围巾向上飘 / 尾巴上扬 (下落气流顶起)
    f["fall"] = make_fox(bdy=0, fall=1, ear_flat=0, leg_amp=0, wind=-1)
    # 翻滚 (团球, 两帧微转)
    f["roll0"] = make_fox(curl=1)
    f["roll1"] = make_fox(curl=1, bdy=1)
    # 受击
    f["hit"] = make_fox(bdy=1, hit=True, leg_amp=0, ear_twitch=2)
    # 阵亡趴姿 (死后落地静止帧)
    f["dead"] = make_fox_prone()
    return f

def preview(name, img, scale=6, bg=(30, 25, 62)):
    up = upscale(img, scale)
    canvas = Image.new("RGBA", up.size, (bg[0], bg[1], bg[2], 255))
    canvas.paste(up, (0, 0), up)
    save(canvas, os.path.join(HERE, "preview", name))

def main():
    os.makedirs(os.path.join(HERE, "preview"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    frames = build_frames()
    for k in ["idle0", "run0", "run1", "run2", "run3", "jump", "fall", "roll0", "hit"]:
        preview(f"fox_v5_{k}.png", frames[k])
    # 奔跑 GIF
    run_up = [upscale(frames[f"run{i}"], 6) for i in range(4)]
    run_up[0].save(os.path.join(HERE, "preview", "fox_run.gif"),
                   save_all=True, append_images=run_up[1:], duration=100, loop=0,
                   disposal=2)
    print("run.gif ok")
    # sprite sheet
    keys = ["idle0", "idle1", "run0", "run1", "run2", "run3", "jump", "fall",
            "roll0", "roll1", "hit"]
    imgs = [frames[k] for k in keys]
    fw, fh = imgs[0].size
    cols, pad = 6, 4
    rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols*fw + (cols+1)*pad, rows*fh + (rows+1)*pad), (0,0,0,0))
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        sheet.paste(im, (pad + c*(fw+pad), pad + r*(fh+pad)), im)
    save(upscale(sheet, EXPORT_SCALE), os.path.join(HERE, "out", "fox_sprite_sheet.png"))
    print("sheet ok")

if __name__ == "__main__":
    main()