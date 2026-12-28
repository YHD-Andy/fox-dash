"""
make_ui_font.py — 从系统字体提取 UI 用字子集 -> godot/assets/fonts/ui_font.ttf

背景: Godot 4.7 默认字体缺「远」等汉字字形, 且 FontFile 无 load_font_data,
      因此把项目内所有 .gd 字符串用到的字符做子集化, 作为 res:// 资源导入。
来源: /System/Library/Fonts/STHeiti Medium.ttc (取 SC 面); 缺失符号回退 Arial Unicode。
"""
import glob
import io
import os
import re
import sys

from fontTools.ttLib import TTFont, TTCollection
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
GODOT = os.path.join(HERE, "..", "godot")
OUT = os.path.join(GODOT, "assets", "fonts", "ui_font.ttf")

SRC_TTC = "/System/Library/Fonts/STHeiti Medium.ttc"
SRC_FALLBACK = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"

# 额外确保包含的符号 (心形/间隔号/箭头/空槽等 HUD 用字符) + 备选汉字
EXTRA = "♥♡○◇□■★☆·↑↓←→×÷—…〔〕【】「」『』、。，！？：；（）《》≈±%‰钻低枝雪崩远狐快跑暂停已继续轻触屏幕重新开始"


def collect_chars():
    """收集所有 .gd 文件字符串字面量中的字符 + ASCII 可打印字符。"""
    chars = set()
    patterns = (
        glob.glob(os.path.join(GODOT, "scripts", "*.gd"))
        + glob.glob(os.path.join(GODOT, "*.gd"))
    )
    for f in patterns:
        with open(f, encoding="utf-8") as fh:
            src = fh.read()
        # 双引号字符串 (含转义)
        for m in re.findall(r'"((?:[^"\\\n]|\\.)*)"', src):
            chars.update(m)
        # 单引号字符串 (GDScript 也支持)
        for m in re.findall(r"'((?:[^'\\\n]|\\.)*)'", src):
            chars.update(m)
    # ASCII 可打印全量 (数字/字母/标点, 保险)
    chars.update(chr(c) for c in range(0x20, 0x7F))
    chars.update(EXTRA)
    chars.discard("\n")
    chars.discard("\t")
    return chars


def load_face_from_ttc(path):
    tc = TTCollection(path)
    pick = None
    for f in tc.fonts:
        nm = (f["name"].getDebugName(4) or "") + "|" + (f["name"].getDebugName(16) or "")
        if "SC" in nm or "Heiti SC" in nm:
            pick = f
            break
    if pick is None:
        pick = tc.fonts[0]
    print("picked face:", pick["name"].getDebugName(4), "of", len(tc.fonts))
    return pick


def subset_font(font, text):
    opts = subset.Options()
    opts.desubroutinize = True
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    ss = subset.Subsetter(options=opts)
    ss.populate(text=text)
    ss.subset(font)
    return font


def main():
    chars = collect_chars()
    text = "".join(sorted(chars))
    print("unique chars:", len(chars))

    # 主字体: STHeiti Medium (SC 面)
    font = load_face_from_ttc(SRC_TTC)
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    font = TTFont(buf)

    # 检查主字体缺哪些字符
    cmap = font.getBestCmap() or {}
    missing = [c for c in chars if ord(c) not in cmap]
    if missing:
        print("missing in STHeiti:", "".join(missing))

    font = subset_font(font, text)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    font.save(OUT)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")

    # 校验子集覆盖
    f2 = TTFont(OUT)
    cmap2 = f2.getBestCmap() or {}
    miss2 = [c for c in chars if ord(c) not in cmap2]
    print("subset missing:", "".join(miss2) if miss2 else "(none)")
    # 关键字符确认
    for c in "远雪狐快跑暂停已继续":
        assert ord(c) in cmap2, "KEY CHAR MISSING: " + c
    print("key chars OK (远雪狐快跑暂停已继续)")


if __name__ == "__main__":
    main()