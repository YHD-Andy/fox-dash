"""
gen_bg.py — 雪夜星空背景 v2 (参考用户提供的像素夜景)
改进: Bayer 有序抖色天空/雪地 / 逐像素干净月牙 / 整齐松树林线 / 干净地面高光
原生 640x360, 导出 3x = 1920x1080。地面线 GROUND=300。
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(__file__))
from PIL import Image, ImageDraw
from common import PAL, save, upscale, EXPORT_SCALE

HERE = os.path.dirname(__file__)
W, H = 640, 360
HORIZON = 250
GROUND = 300

BAYER4 = [[0, 8, 2, 10],
          [12, 4, 14, 6],
          [3, 11, 1, 9],
          [15, 7, 13, 5]]

def lerp(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))

SKY_STOPS = None
def _sky_pal(n=8):
    stops = [PAL["sky_top"], PAL["sky_mid"], PAL["sky_low"], PAL["sky_horizon"]]
    pal = []
    for i in range(n):
        t = i / (n - 1) * (len(stops) - 1)
        si = min(int(t), len(stops) - 2)
        pal.append(lerp(stops[si], stops[si + 1], t - si))
    return pal

def hill(x, base, amp, seed):
    h = base
    h -= amp * 0.55 * (0.5 + 0.5 * math.sin(x * 0.011 + seed))
    h -= amp * 0.35 * (0.5 + 0.5 * math.sin(x * 0.024 + seed * 2.1))
    h -= amp * 0.22 * (0.5 + 0.5 * math.sin(x * 0.045 + seed * 3.7))
    return h

# 精致云杉调色 (光源左上: 每层左亮右暗; 阴影偏蓝、高光偏暖 — 色相偏移避免死板)
PINE_OUTLINE = (16, 28, 40)    # 最深 (层底阴影/轮廓)
PINE_DARK = (24, 46, 56)       # 阴影面 (navy)
PINE_MID = (38, 68, 68)
PINE_LIGHT = (56, 96, 86)      # 受光面 (偏暖绿)
PINE_HILITE = (82, 124, 106)   # 月光亮边
TRUNK = (92, 62, 46)           # 红棕树干 (参考图)
TRUNK_DK = (58, 40, 32)        # 树干暗侧/根flare

def draw_pine_snowy(px, W, cx, base_y, h, rng, rgba=False):
    """分层积雪松树 v7 (照用户参考图重画):
    - 5-7 层下垂枝簇: 圆钝锥形轮廓 + 正弦瓣状起伏 (=枝簇波), 非直筒梯形裙
    - Bayer 抖色针叶 (光源左上: 左亮右暗/上亮下暗), 每层底缘 navy 阴影 => 立体
    - 雪 = 不规则雪团 (稀松分布): 上层大团连续、下层碎小团; 超出枝梢下垂滴;
      偏一侧分布 (不对称); 最外枝梢保持深色 (雪不满覆 => 稀松感)
    - 红棕树干+根部外扩, 基部草丛, 接地阴影, 树顶雪闪, 整体轻微倾斜
    """
    def P(x, y, c):
        if 0 <= x < W and y >= 0:
            px[x, y] = (c[0], c[1], c[2], 255) if rgba else c
    snow_hi, snow_mid = PAL["snow_hi"], PAL["snow_mid"]
    snow_low = PAL["snow_low"]
    star_hi = PAL.get("star_hi", (255, 255, 255))

    trunk_h = max(4, h // 9)
    crown_h = h - trunk_h
    apex_y = base_y - h
    base_hw = max(8, int(h * 0.34))
    n_tiers = rng.randint(5, 7)             # 5-7 层枝簇 (参考图 6-8 层的紧凑版)
    tier_h = crown_h / n_tiers
    lean = rng.randint(-2, 2)               # 轻微倾斜 (手绘感)
    lobe_phase = -1.4 * math.pi + rng.uniform(-0.25, 0.25)  # 波峰对准枝簇底 (垂梢最宽处)

    # --- 接地阴影 (snow_low 抖色, 树坐在雪地上) ---
    for xx in range(cx - 6, cx + 7):
        if BAYER4[base_y % 4][xx % 4] < 9:
            P(xx, base_y, snow_low)

    # --- 树干 + 根部外扩 (红棕色) — v8: 树干加粗至 4px (树冠不变) ---
    for y in range(base_y - trunk_h, base_y):
        P(cx - 2, y, TRUNK_DK)      # 左暗侧
        P(cx - 1, y, TRUNK)         # 主色
        P(cx, y, TRUNK)             # 主色
        P(cx + 1, y, TRUNK)         # 主色 (加粗)
    P(cx - 3, base_y - 1, TRUNK_DK)         # 根 flare (左外扩)
    P(cx + 2, base_y - 1, TRUNK_DK)         # 根 flare (右外扩)

    # --- 基部草丛 (深绿 1-2px, 从雪里探出) ---
    for _ in range(rng.randint(2, 4)):
        gx = cx + rng.randint(-7, 7)
        if abs(gx - cx) > 2:
            P(gx, base_y - 1, PINE_DARK)
            if rng.random() < 0.4:
                P(gx, base_y - 2, PINE_DARK)

    # --- 针叶树身: 圆钝锥轮廓 + 枝簇瓣状 + Bayer 抖色四色调 ---
    tones = [PINE_DARK, PINE_MID, PINE_LIGHT, PINE_HILITE]

    def cone_hw(y):
        t = (y - apex_y) / max(1.0, crown_h)
        return 1.0 + (base_hw - 1.0) * (t ** 0.82)

    def lobe(y):
        # 正弦瓣 = n_tiers 个枝簇起伏; 波峰在每层底部 (垂梢处最宽), 振幅随深度增大
        t = (y - apex_y) / max(1.0, crown_h)
        return (0.5 + 0.5 * math.cos(2 * math.pi * n_tiers * t + lobe_phase)) * (1.2 + 5.0 * t)

    for y in range(apex_y, base_y - trunk_h + 2):
        t = (y - apex_y) / max(1.0, crown_h)
        hw = cone_hw(y) + lobe(y)
        hw_i = int(round(hw))
        cx_y = cx + int(round(lean * (1.0 - t)))    # 倾斜: 顶偏多/基座不动
        tier_t = (t * n_tiers) % 1.0
        for x in range(cx_y - hw_i, cx_y + hw_i + 1):
            xr = (x - cx_y) / max(1.0, hw)
            lum = -xr * 0.55 + (1.0 - t) * 0.38 + 0.08   # 光源左上
            th = BAYER4[y % 4][x % 4] / 16.0
            # 层底阴影: 厚带 (层区底 ~22%) + 波浪边界 => 层间分隔清晰 (下垂枝簇感)
            under_shadow = tier_t > 0.78 - 0.10 * (0.5 + 0.5 *
                                                   math.sin(x * 1.1 + lobe_phase))
            if under_shadow:
                c = PINE_OUTLINE if th < 0.4 else PINE_DARK
            else:
                q = max(0.0, min(2.999, (lum + 0.47) / 1.48 * 3.0))
                bi = int(q)
                c = tones[bi + 1] if th < (q - bi) else tones[bi]
            P(x, y, c)

    # --- 下垂针梢: 波峰处 (枝簇底) 规律伸出 1-2px 深色针尖 => 下垂枝簇感 ---
    for k in range(n_tiers):
        t_pk = (k + 0.7) / n_tiers
        y_pk = int(round(apex_y + t_pk * crown_h))
        if y_pk > base_y - trunk_h - 1:
            continue
        hw_pk = int(round(cone_hw(y_pk) + lobe(y_pk)))
        cx_pk = cx + int(round(lean * (1.0 - t_pk)))
        for xx in range(cx_pk - hw_pk, cx_pk + hw_pk + 1):
            if (xx * 7 + k * 13) % 6 < 2:
                P(xx, y_pk + 1, PINE_DARK)
                if (xx * 5 + k) % 9 == 0:
                    P(xx, y_pk + 2, PINE_OUTLINE)

    # --- 雪帽 (稀松分布): 每层 1 个不对称主雪团 + 40% 小碎团 ---
    # 上层大团连续、下层碎小; 最外枝梢保持深色 (雪不满覆 => 稀松感)
    for k in range(n_tiers):
        t_cap = (k + 0.22) / n_tiers          # 雪团坐在该层上部
        y_cap = int(round(apex_y + t_cap * crown_h))
        if y_cap > base_y - trunk_h - 3:
            break
        hw_cap = cone_hw(y_cap)
        cx_cap = cx + int(round(lean * (1.0 - t_cap)))
        # 主雪团: 丘状 (上层大/下层小), 宽受锥宽约束
        cw = rng.randint(5, 9) if k <= 1 else rng.randint(4, 7)
        cw = min(cw, max(3, int(hw_cap * 2)))
        ch = rng.randint(2, 3)
        # 不对称: 偏一侧 (光源左上, 雪多积在受光侧)
        side = -1 if rng.random() < 0.6 else 1
        x_off = side * rng.randint(0, max(1, int(hw_cap * 0.45)))
        cxp = cx_cap + x_off
        # 丘状雪团: 饱满剖面, 顶行最亮
        for yy in range(ch):
            ty = (yy - (ch - 1) / 2.0) / max(0.5, ch / 2.0)
            ww = max(1, int(round(cw / 2.0 * (1.0 - ty * ty) ** 0.6)))
            for xx in range(-ww, ww + 1):
                P(cxp + xx, y_cap + yy, snow_hi if yy == 0 else snow_mid)
        # 外沿垂搭 + 底部垂滴
        P(cxp - cw // 2 - 1, y_cap + ch - 1, snow_mid)
        P(cxp + cw // 2 + 1, y_cap + ch - 1, snow_mid)
        if rng.random() < 0.6:
            P(cxp + rng.randint(-cw // 2, cw // 2), y_cap + ch, snow_mid)
        # 碎雪团 (稀松感: 主团之外的零星雪点)
        if rng.random() < 0.4 and hw_cap > 4:
            fx = cx_cap - side * rng.randint(int(hw_cap * 0.4),
                                             max(int(hw_cap * 0.4) + 1,
                                                 int(hw_cap * 0.8)))
            fy = y_cap + rng.randint(0, 2)
            P(fx, fy, snow_mid)
            if rng.random() < 0.5:
                P(fx + 1, fy, snow_hi)

    # --- 树顶雪帽 + 雪闪 (参考图顶星) ---
    apex_cx = cx + lean
    P(apex_cx, apex_y - 1, snow_hi)
    P(apex_cx - 1, apex_y, snow_hi)
    P(apex_cx, apex_y, snow_hi)
    P(apex_cx + 1, apex_y, snow_mid)
    P(apex_cx, apex_y - 2, star_hi)

def make_bg():
    random.seed(20261215)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    px = img.load()
    sky_pal = _sky_pal(8)
    N = len(sky_pal)

    # ---- 1. 天空 (Bayer 抖色渐变) ----
    for y in range(HORIZON):
        t = (y / HORIZON) * (N - 1)
        i = min(int(t), N - 2)
        frac = t - i
        c0, c1 = sky_pal[i], sky_pal[i + 1]
        for x in range(W):
            th = BAYER4[y % 4][x % 4] / 16.0
            px[x, y] = c0 if frac <= th else c1

    # ---- 2. 银河 ----
    ax0, ay0, ax1, ay1 = 40, 30, 520, 215
    dx, dy = ax1 - ax0, ay1 - ay0
    L = math.hypot(dx, dy)
    nx, ny = -dy / L, dx / L
    for _ in range(1100):
        t = random.random()
        lx, ly = ax0 + dx * t, ay0 + dy * t
        width = 30 * (0.35 + 0.65 * math.sin(t * math.pi))
        off = random.gauss(0, width)
        gx, gy = int(lx + nx * off), int(ly + ny * off)
        if 0 <= gx < W and 0 <= gy < HORIZON - 6:
            r = random.random()
            px[gx, gy] = PAL["galaxy"] if r < 0.55 else (
                PAL["galaxy_hi"] if r < 0.88 else PAL["star"])

    # ---- 3. 散落星星 ----
    for _ in range(170):
        x = random.randint(2, W - 3)
        y = random.randint(2, HORIZON - 30)
        px[x, y] = PAL["star"] if random.random() < 0.82 else PAL["star_hi"]

    # ---- 4. 十字星 ----
    for (cx, cy) in [(120, 78), (302, 48), (430, 128), (206, 158),
                     (524, 92), (82, 178), (368, 182), (560, 160)]:
        s = random.choice([3, 4, 5])
        c = PAL["star_hi"]
        for k in range(-s, s + 1):
            if 0 <= cx + k < W and 0 <= cy < HORIZON:
                px[cx + k, cy] = c
            if 0 <= cx < W and 0 <= cy + k < HORIZON:
                px[cx, cy + k] = c
        px[cx, cy] = (255, 255, 255)

    # ---- 5. 流星 ----
    for (sx, sy, ln) in [(180, 60, 26), (420, 40, 20)]:
        for k in range(ln):
            xx, yy = sx + k, sy + int(k * 0.4)
            if 0 <= xx < W and 0 <= yy < HORIZON:
                px[xx, yy] = lerp(sky_pal[min(N - 1, int(yy / HORIZON * (N - 1)))],
                                  PAL["star_hi"], 1 - k / ln)

    # ---- 6. 新月 (平滑光晕 + 干净月牙) ----
    mx, my, mr = 548, 60, 17
    # 平滑径向光晕 (线性衰减, 无环形伪影)
    R = mr + 13
    for gy in range(my - R, my + R + 1):
        for gx in range(mx - R, mx + R + 1):
            if not (0 <= gx < W and 0 <= gy < HORIZON):
                continue
            dist = math.hypot(gx - mx, gy - my)
            if dist <= R:
                base = sky_pal[min(N - 1, int(gy / HORIZON * (N - 1)))]
                t = 1.0 - dist / R
                px[gx, gy] = lerp(base, PAL["moon"], 0.40 * t)
    # 月牙 (月盘 - 偏移圆), 仅亮部
    cut_dx, cut_dy = 7, -4
    for gy in range(my - mr - 1, my + mr + 1):
        for gx in range(mx - mr - 1, mx + mr + 1):
            if not (0 <= gx < W and 0 <= gy < HORIZON):
                continue
            in_moon = math.hypot(gx - mx, gy - my) <= mr
            in_cut = math.hypot(gx - (mx + cut_dx), gy - (my + cut_dy)) <= mr - 2
            if in_moon and not in_cut:
                px[gx, gy] = PAL["moon"]

    # ---- 7. 远山 ----
    for x in range(W):
        top = int(hill(x, HORIZON - 8, 62, 1.7))
        for y in range(max(0, top), HORIZON):
            px[x, y] = PAL["mtn_far"]
    # ---- 8. 近山 (向下填到 297 => 雪丘谷露山影, 无硬缝) ----
    for x in range(W):
        top = int(hill(x, HORIZON - 2, 40, 4.3))
        for y in range(max(0, top), GROUND - 3):
            px[x, y] = PAL["mtn_near"]

    # ---- 9. 前景雪地基底 (奔跑线以下: 渐变+抖色) ----
    snow_mid = PAL["snow_mid"]
    snow_low = PAL["snow_low"]
    snow_deep = PAL["snow_deep"]
    for y in range(GROUND, H):
        t = (y - GROUND) / max(1, (H - GROUND))
        c0 = lerp(snow_mid, snow_low, t)
        c1 = lerp(c0, snow_deep, 0.15)
        for x in range(W):
            th = BAYER4[y % 4][x % 4] / 16.0
            band = ((y - GROUND) % 3) / 3.0
            px[x, y] = c0 if th > band else c1
    # ---- 10. 后雪丘带 (亮白朦胧=远: snow_mid 平涂 + 脊顶雾) ----
    draw_drift_band(px, W, 256, 20, 1.3, GROUND - 3, False,
                    crest=PAL["snow_hi"], body=PAL["snow_mid"],
                    deep=PAL["snow_low"], haze=3)
    # ---- 11. 长在雪丘之间的松树 (抬高2px露树干; 被前景雪丘遮树根) ----
    x = 16
    while x < W - 16:
        if random.random() < 0.82:
            h = random.choice([56, 64, 72])
            base_y = 285 + random.randint(-2, 5)
            draw_pine_snowy(px, W, x, base_y, h, random)
        x += random.randint(62, 92)
    # ---- 12. 前景雪丘带 (近=暗: 深雪蓝平涂 + snow_deep 谷影 => 强明度台阶) ----
    draw_drift_band(px, W, 291, 22, 3.9, GROUND - 3, False,
                    crest=PAL["snow_hi"],
                    body=lerp(PAL["snow_low"], PAL["snow_deep"], 0.5),
                    deep=PAL["snow_deep"], haze=0)
    # ---- 13. 地面高光 (奔跑亮脊) ----
    for y in range(GROUND - 2, GROUND + 1):
        for x in range(W):
            px[x, y] = PAL["snow_hi"]
    for y in range(GROUND + 1, GROUND + 3):
        for x in range(W):
            px[x, y] = PAL["snow_mid"]
    # ---- 14. 前景起伏雪脊纹理 (振幅差异大 => 避免扫描线感) ----
    foreground_drifts(lambda xx, yy, c: px.__setitem__((xx, yy), c), W, H,
                      [(318, 4, 0.7), (333, 8, 2.9), (351, 5, 5.3)])
    # ---- 15. 雪地闪烁 ----
    for _ in range(140):
        x = random.randint(0, W - 1)
        y = random.randint(GROUND + 6, H - 3)
        px[x, y] = PAL["fx_white"] if random.random() < 0.5 else PAL["fx_cyan"]

    return img

# ---------------------------------------------------------------------------
# 视差层 (供 Godot): 天空 / 远山 / 近山+树, 均 640x360 RGBA, 水平可无缝平铺
# ---------------------------------------------------------------------------
TWO_PI_W = 2 * math.pi / W

def tile_hill(x, base, amp, seed):
    """可平铺山丘 (频率为 2π/W 的整数倍, 640px 处无缝衔接)。"""
    h = base
    h -= amp * 0.55 * (0.5 + 0.5 * math.sin(x * TWO_PI_W * 1 + seed))
    h -= amp * 0.35 * (0.5 + 0.5 * math.sin(x * TWO_PI_W * 2 + seed * 2.1))
    h -= amp * 0.22 * (0.5 + 0.5 * math.sin(x * TWO_PI_W * 4 + seed * 3.7))
    return h

def tile_dune(x, base, amp, seed):
    """可平铺雪丘曲线 (高频圆顶 => 明显雪包, 频率为 2π/W 整数倍 => 无缝)。"""
    h = base
    h -= amp * 0.58 * (0.5 + 0.5 * math.sin(x * TWO_PI_W * 3 + seed))
    h -= amp * 0.28 * (0.5 + 0.5 * math.sin(x * TWO_PI_W * 6 + seed * 2.7))
    h -= amp * 0.14 * (0.5 + 0.5 * math.sin(x * TWO_PI_W * 10 + seed * 4.1))
    return h

def draw_drift_band(px, W, base, amp, seed, fill_bottom, rgba=False,
                    crest=None, body=None, deep=None, haze=0):
    """雪丘带 v3 (参考图手法): 平色块 => 带间明度跳变 (大气透视)。
    crest=亮雪脊(2px) / body=雪身平涂 / deep=谷底阴影(抖动边缘) /
    haze=脊顶抖动雾(柔化与山体的交界)。"""
    def P(x, y, c):
        if 0 <= x < W and y >= 0:
            px[x, y] = (c[0], c[1], c[2], 255) if rgba else c
    snow_hi, snow_mid = PAL["snow_hi"], PAL["snow_mid"]
    snow_low = PAL["snow_low"]
    crest = snow_hi if crest is None else crest
    body = snow_mid if body is None else body
    for x in range(W):
        top = int(round(tile_dune(x, base, amp, seed)))
        # 脊顶抖动雾 (柔化过渡)
        for k in range(1, haze + 1):
            y = top - k
            if y >= 0 and BAYER4[y % 4][x % 4] < (haze - k + 1) * 4:
                P(x, y, snow_low)
        # 亮雪脊 2px + 雪缘 1px
        for y in (top, top + 1):
            if y >= 0:
                P(x, y, crest)
        if top + 2 >= 0:
            P(x, top + 2, snow_mid)
        # 雪身平涂 (=> 与远带形成明确明度台阶) + 谷底阴影
        deep_top = fill_bottom - 5 if deep is not None else fill_bottom + 1
        for y in range(top + 3, fill_bottom + 1):
            if y >= 0:
                if deep is not None and y >= deep_top and \
                        BAYER4[y % 4][x % 4] < (y - deep_top + 1) * 3:
                    P(x, y, deep)
                else:
                    P(x, y, body)

def foreground_drifts(put, W, hmax, seeds):
    """前景雪地起伏: 波浪雪脊分段绘制 (段间留缺口 => 避免扫描线感)。
    put(x, y, color) 回调; seeds = [(脊线y, 振幅, 相位), ...]"""
    for (ry_base, amp, seed) in seeds:
        x = 0
        seg = 0
        while x < W:
            seg_len = 90 + int((math.sin(seed * 7.3 + seg * 2.9) * 0.5 + 0.5) * 70)
            gap = 26 + int((math.sin(seed * 3.1 + seg * 5.7) * 0.5 + 0.5) * 46)
            for xx in range(x, min(W, x + seg_len)):
                ry = int(round(tile_dune(xx, ry_base, amp, seed)))
                for k, col in ((0, PAL["snow_hi"]), (1, PAL["snow_mid"])):
                    y = ry + k
                    if 0 <= y < hmax:
                        put(xx, y, col)
                # 脊下阴影渐隐 (加宽 => 柔和雪脊而非扫描线)
                for k in (2, 3, 4, 5):
                    y = ry + k
                    if 0 <= y < hmax and BAYER4[(ry + k) % 4][xx % 4] < max(0, 9 - k * 2):
                        put(xx, y, PAL["snow_low"])
            x += seg_len + gap
            seg += 1

def _sky_layer(sky_pal, N):
    sky = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = sky.load()
    for y in range(HORIZON):
        t = (y / HORIZON) * (N - 1)
        i = min(int(t), N - 2)
        frac = t - i
        c0, c1 = sky_pal[i], sky_pal[i + 1]
        for x in range(W):
            th = BAYER4[y % 4][x % 4] / 16.0
            px[x, y] = (c0 if frac <= th else c1) + (255,)
    random.seed(777)
    # 银河
    ax0, ay0, ax1, ay1 = 40, 30, 520, 215
    dx, dy = ax1 - ax0, ay1 - ay0
    L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    for _ in range(1100):
        t = random.random()
        lx, ly = ax0 + dx * t, ay0 + dy * t
        width = 30 * (0.35 + 0.65 * math.sin(t * math.pi))
        off = random.gauss(0, width)
        gx, gy = int(lx + nx * off), int(ly + ny * off)
        if 0 <= gx < W and 0 <= gy < HORIZON - 6:
            r = random.random()
            px[gx, gy] = (PAL["galaxy"] if r < 0.55 else
                          (PAL["galaxy_hi"] if r < 0.88 else PAL["star"])) + (255,)
    # 散星
    for _ in range(170):
        x = random.randint(2, W - 3); y = random.randint(2, HORIZON - 30)
        px[x, y] = (PAL["star"] if random.random() < 0.82 else PAL["star_hi"]) + (255,)
    # 十字星
    for (cx, cy) in [(120, 78), (302, 48), (430, 128), (206, 158),
                     (524, 92), (82, 178), (368, 182), (560, 160)]:
        s = random.choice([3, 4, 5]); c = PAL["star_hi"] + (255,)
        for k in range(-s, s + 1):
            if 0 <= cx + k < W and 0 <= cy < HORIZON: px[cx + k, cy] = c
            if 0 <= cx < W and 0 <= cy + k < HORIZON: px[cx, cy + k] = c
        px[cx, cy] = (255, 255, 255, 255)
    # 新月 + 光晕
    mx, my, mr = 548, 60, 17
    R = mr + 13
    for gy in range(my - R, my + R + 1):
        for gx in range(mx - R, mx + R + 1):
            if not (0 <= gx < W and 0 <= gy < HORIZON): continue
            dist = math.hypot(gx - mx, gy - my)
            if dist <= R:
                base = sky_pal[min(N - 1, int(gy / HORIZON * (N - 1)))]
                t = 1.0 - dist / R
                px[gx, gy] = lerp(base, PAL["moon"], 0.40 * t) + (255,)
    cut_dx, cut_dy = 7, -4
    for gy in range(my - mr - 1, my + mr + 1):
        for gx in range(mx - mr - 1, mx + mr + 1):
            if not (0 <= gx < W and 0 <= gy < HORIZON): continue
            in_moon = math.hypot(gx - mx, gy - my) <= mr
            in_cut = math.hypot(gx - (mx + cut_dx), gy - (my + cut_dy)) <= mr - 2
            if in_moon and not in_cut:
                px[gx, gy] = PAL["moon"] + (255,)
    return sky

def _mountain_layer(amp, base_off, seed, color_key, trees=False):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    col = PAL[color_key] + (255,)
    for x in range(W):
        top = int(tile_hill(x, HORIZON + base_off, amp, seed))
        d.rectangle([x, max(0, top), x, HORIZON], fill=col)
    if trees:
        random.seed(999)
        lpx = layer.load()
        x = 12
        while x < W - 12:
            if random.random() < 0.84:
                h = random.choice([56, 64, 72])
                base_y = 282 + random.randint(-3, 4)
                # 环绕绘制: 靠近边缘的树在另一侧补画一份, 保证平铺无缝
                for shift in (0, W, -W):
                    if -34 <= x + shift <= W + 34:
                        draw_pine_snowy(lpx, W, x + shift, base_y, h, random, rgba=True)
            x += random.randint(66, 96)
    return layer

def _field_layer():
    """近景层 v3: 紫色近山 + 双层白色雪丘带 + 松树长在雪丘之间。
    - 山体向下填到 297: 雪丘谷处露出紫山影 => 消除山/雪硬缝, 增加纵深
    - 后带亮白(朦胧=远), 前带大振幅深阴影(近) => 大气透视
    - 树根 lowered => 树干大部分被前排雪丘遮挡 => "长在雪丘间"而非"被切断"
    雪丘带止于 y=297, 给 ground.png 奔跑亮脊 (298-302) 让位。"""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # ① 紫色近山 (向下填到 297 => 雪丘谷露出山影, 无硬缝)
    col = PAL["mtn_near"] + (255,)
    for x in range(W):
        top = int(tile_hill(x, HORIZON - 2, 40, 4.3))
        d.rectangle([x, max(0, top), x, 297], fill=col)
    px = layer.load()
    # ② 后雪丘带 (亮白朦胧=远: snow_mid 平涂 + 脊顶雾)
    draw_drift_band(px, W, 256, 20, 1.3, 297, True,
                    crest=PAL["snow_hi"], body=PAL["snow_mid"],
                    deep=PAL["snow_low"], haze=3)
    # ③ 雪丘间的松树 (树根 lowered => 大部分被前排雪丘遮挡; 抬高2px露树干)
    random.seed(999)
    x = 12
    while x < W - 12:
        if random.random() < 0.84:
            h = random.choice([56, 64, 72])
            base_y = 285 + random.randint(-2, 5)
            for shift in (0, W, -W):
                if -34 <= x + shift <= W + 34:
                    draw_pine_snowy(px, W, x + shift, base_y, h, random, rgba=True)
        x += random.randint(66, 96)
    # ④ 前景雪丘带 (近=暗: 深雪蓝平涂 + snow_deep 谷影 => 强明度台阶)
    draw_drift_band(px, W, 291, 22, 3.9, 297, True,
                    crest=PAL["snow_hi"],
                    body=lerp(PAL["snow_low"], PAL["snow_deep"], 0.5),
                    deep=PAL["snow_deep"], haze=0)
    return layer

def make_layers():
    sky_pal = _sky_pal(8); N = len(sky_pal)
    sky = _sky_layer(sky_pal, N)
    far = _mountain_layer(62, -8, 1.7, "mtn_far", trees=False)
    near = _field_layer()
    return sky, far, near


def main():
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    bg = make_bg()
    save(bg, os.path.join(HERE, "out", "bg_night_native.png"))
    save(upscale(bg, EXPORT_SCALE), os.path.join(HERE, "out", "bg_night_3x.png"))
    # 视差层 (供 Godot 使用): 天空 / 远山 / 近山+树
    sky, far, near = make_layers()
    save(sky,  os.path.join(HERE, "out", "layer_sky.png"))
    save(far,  os.path.join(HERE, "out", "layer_mtn_far.png"))
    save(near, os.path.join(HERE, "out", "layer_near.png"))
    print("bg + layers done")

if __name__ == "__main__":
    main()