"""
export_godot_assets.py — 把原生(1x)素材导出到 Godot 工程 assets/
Godot 用 640x360 视口 + nearest 过滤 + 3x 拉伸显示, 故导入原生素材。
"""
import sys, os
ART = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ART)
from PIL import Image
from common import save
from gen_fox import build_frames
from gen_fx import make_sprite, OBSTACLES, EFFECTS
from gen_bg import make_layers
from make_parallax_preview import make_ground_tile

GODOT = os.path.join(ART, "..", "godot")

def ensure(p):
    os.makedirs(p, exist_ok=True)

def main():
    fox_dir = os.path.join(GODOT, "assets", "fox")
    obs_dir = os.path.join(GODOT, "assets", "obstacles")
    fx_dir = os.path.join(GODOT, "assets", "fx")
    bg_dir = os.path.join(GODOT, "assets", "bg")
    for d in (fox_dir, obs_dir, fx_dir, bg_dir):
        ensure(d)

    # 雪狐帧 (原生 44x32)
    frames = build_frames()
    for name, img in frames.items():
        save(img, os.path.join(fox_dir, f"fox_{name}.png"))

    # 障碍 (原生)
    for (name, size, sf, b, df) in OBSTACLES:
        save(make_sprite(size, sf, b, df), os.path.join(obs_dir, f"{name}.png"))

    # 雪球滚动动画帧 (8 帧, 无滑动滚动 => obstacle.gd 按距离选帧)
    from gen_fx import make_snowball_roll_frames
    for i, fr in enumerate(make_snowball_roll_frames(8)):
        save(fr, os.path.join(obs_dir, f"snowball_roll_{i}.png"))

    # 特效 (原生)
    for (name, size, sf, b, df) in EFFECTS:
        save(make_sprite(size, sf, b, df), os.path.join(fx_dir, f"{name}.png"))

    # 背景视差层 (原生 640x360)
    sky, far, near = make_layers()
    save(sky, os.path.join(bg_dir, "layer_sky.png"))
    save(far, os.path.join(bg_dir, "layer_mtn_far.png"))
    save(near, os.path.join(bg_dir, "layer_near.png"))

    # 地面瓦片 (原生, 可平铺)
    ground = make_ground_tile()
    save(ground, os.path.join(bg_dir, "ground.png"))

    print("godot assets exported:")
    for d in (fox_dir, obs_dir, fx_dir, bg_dir):
        print(" ", d, "->", sorted(os.listdir(d)))

if __name__ == "__main__":
    main()