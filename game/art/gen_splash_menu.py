#!/usr/bin/env python3
"""加载背景 = 开始菜单背景合成 (天空+远山+近山树+地面, 无狐/金币/障碍) + FOX DASH logo。
1266x390 (844 x1.5): boot splash fullsize+stretch_mode=Cover => 任意屏幅等比放大铺满、
左右溢出裁切; @2x/@3x 邻近放大 = iOS 启动屏 imageset (scaleAspectFill 同语义)。
同图写双端 assets/splash_menu.png 供引擎 boot splash (邻近采样保像素风)。
v7.9.2: 宽 x1.5; logo 顶边 = 主菜单相对位 (96/360 => 104/390), x 居中恒定。"""
import os
from PIL import Image

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = os.path.join(_ROOT, "game/desktop")
M = os.path.join(_ROOT, "game/mobile")
W, H = 1266, 390
BG = (21, 19, 52, 255)          # 天空顶色 = boot_splash bg_color

sky = Image.open(R + "/assets/bg/layer_sky_static.png").convert("RGBA")
sky = sky.resize((W, 360), Image.NEAREST)              # 竖直渐变不受横拉影响; 星点块状放大可接受
mtn = Image.open(R + "/assets/bg/layer_mtn_far.png").convert("RGBA")
near = Image.open(R + "/assets/bg/layer_near.png").convert("RGBA")
grd = Image.open(R + "/assets/bg/ground.png").convert("RGBA")
logo = Image.open(M + "/assets/ui/logo_fox_dash.png").convert("RGBA")

canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
canvas.alpha_composite(sky, (0, 0))


def tile(img, y):
    x = 0
    while x < W:
        canvas.alpha_composite(img, (x, y))
        x += img.width


tile(mtn, 0)
tile(near, -4)                                        # 近山 y=-4 同游戏内
tile(grd, 276)                                       # 地面 y=276 同游戏内
gpx = grd.load()
fill = gpx[0, grd.height - 1][:3]                    # 底缝 (365<H) 用地面底边色填
for y in range(276 + grd.height, H):
    for x in range(W):
        canvas.putpixel((x, y), fill + (255,))
cpx = canvas.load()
for y in range(H):                                   # 其余透明缝 => 天空顶色
    for x in range(W):
        if cpx[x, y][3] == 0:
            cpx[x, y] = BG
canvas.alpha_composite(logo, ((W - logo.width) // 2, round(96.0 / 360.0 * H)))
# v7.9.2: logo 顶边 = 主菜单相对位 (视口 96/360 => 104/390), x 居中 => 与游戏内菜单同位

canvas.save(R + "/assets/splash_menu.png")
canvas.save(M + "/assets/splash_menu.png")
canvas.resize((W * 2, H * 2), Image.NEAREST).save(M + "/ios_splash_2x.png")
canvas.resize((W * 3, H * 3), Image.NEAREST).save(M + "/ios_splash_3x.png")
print("splash_menu %dx%d + 2x/3x saved both branches" % (W, H))