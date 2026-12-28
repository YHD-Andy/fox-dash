#!/usr/bin/env python3
# gen_sfx.py — 《远方 (Loner)》风格空灵音效生成器 (1.0 品质精进)
#
# 音色 DNA (来自专辑 5 曲的频谱分析 + 声谱图判读 + 乐评):
#   - 暗暖: 谱重心 365-522Hz, 85%能量<700Hz, 8kHz 以上无硬感 → 全局 5.5kHz 柔和低通
#   - 软 attack: 无咔哒, 10-40ms 余弦升起
#   - 长混响: 合成 IR 卷积 (L/R 去相关 = 宽声场, 对应专辑立体声相关 0.03-0.56)
#   - 安静稀疏: 峰值归一 ~0.7, 慢衰减
#   - 忧郁冥想: 五声音阶钟声动机 (game over), 音树式微失谐闪烁 (coin)
#   - 夜雨噪声洗: FFT 平滑带通噪声 (poof/roll/land)
#
# 输出: godot/assets/sfx/*.wav (44.1kHz 16-bit stereo)
# 运行: uv run --with numpy python gen_sfx.py

import numpy as np
import os
import wave

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "godot", "assets", "sfx")
PEAK_TARGET = 0.70          # 全套统一峰值 (游戏内响度一致)
DARK_CUT = 5500.0           # 全局柔和低通 (DNA: 8kHz+ 无内容)

# ---------- 基础工具 ----------

def _tt(n):
    return np.arange(n) / SR


def soft_attack(x, ms=15.0):
    n = min(int(SR * ms / 1000.0), len(x))
    if n > 1:
        x = x.copy()
        x[:n] *= 0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, n))
    return x


def dark(x):
    """全局柔和低通: 18dB/oct 软滚降 @ DARK_CUT — 抹掉所有硬感"""
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1.0 / SR)
    g = 1.0 / (1.0 + (fr / DARK_CUT) ** 3.5)
    return np.fft.irfft(X * g, len(x))


def band(x, lo, hi):
    """FFT 域平滑带通 (tanh 软边, 无振铃) — 夜雨噪声洗的骨架"""
    X = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1.0 / SR)
    up = 0.5 * (1.0 + np.tanh((fr - lo) / (lo * 0.30 + 40.0)))
    dn = 0.5 * (1.0 + np.tanh((fr - hi) / (hi * 0.35 + 60.0)))
    return np.fft.irfft(X * up * (1.0 - dn), len(x))


def bell(freq, dur, tau=0.55, amp2=0.22, amp3=0.06, atk_ms=22.0, detune=0.004):
    """柔attack加性钟音 (felt-piano/音树感): 基频+软二次三次谐波+微失谐闪烁层"""
    n = int(SR * dur)
    tt = _tt(n)
    out = np.sin(2 * np.pi * freq * tt)
    out += amp2 * np.sin(2 * np.pi * freq * 2.0 * tt + 0.7)
    out += amp3 * np.sin(2 * np.pi * freq * 3.0 * tt + 1.3)
    # 微失谐层 = 音树 (bar chime) 的拍频闪烁
    out += 0.5 * np.sin(2 * np.pi * freq * (1.0 + detune) * tt + 2.1)
    out *= np.exp(-tt / tau)
    return soft_attack(out, atk_ms)


def noise(dur, seed):
    return np.random.default_rng(seed).standard_normal(int(SR * dur))


def brown(dur, seed):
    b = np.random.default_rng(seed).standard_normal(int(SR * dur))
    b = np.cumsum(b)
    b -= np.linspace(b[0], b[-1], len(b))       # 去漂移
    return b / (np.abs(b).max() + 1e-9)


# ---------- 立体声混响 (合成 IR 卷积, L/R 去相关 = 宽声场) ----------

def _make_ir(dur_s, decay, seed, predelay_ms=18.0):
    r = np.random.default_rng(seed)
    n = int(SR * dur_s)
    ir = r.standard_normal(n) * np.exp(-_tt(n) * decay)
    pd = int(SR * predelay_ms / 1000.0)
    ir[:pd] *= np.linspace(0.0, 1.0, pd) ** 2   # pre-delay 缓起
    return ir / (np.abs(ir).max() + 1e-9)


def _conv(sig, ir):
    n = len(sig) + len(ir) - 1
    N = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(sig, N) * np.fft.rfft(ir, N), N)[:len(sig)]


_IR_CACHE = {}


def stereo(x, wet=0.35, ir_key="hall", width=1.0):
    """干声居中 + 去相关混响展宽; 返回 (L, R)"""
    if ir_key not in _IR_CACHE:
        conf = {"hall": (2.4, 2.6, 11), "soft": (1.4, 4.0, 33), "tight": (0.7, 6.5, 55)}
        d, dc, sd = conf[ir_key]
        _IR_CACHE[ir_key + "L"] = _make_ir(d, dc, sd)
        _IR_CACHE[ir_key + "R"] = _make_ir(d, dc, sd + 777)
    wl = _conv(x, _IR_CACHE[ir_key + "L"])
    wr = _conv(x, _IR_CACHE[ir_key + "R"])
    L = x + wet * wl
    R = x + wet * wr
    if width != 1.0:                            # 声场宽窄微调
        mid = (L + R) / 2.0
        side = (L - R) / 2.0 * width
        L, R = mid + side, mid - side
    return L, R


def finish(L, R, peak=PEAK_TARGET):
    m = max(np.abs(L).max(), np.abs(R).max(), 1e-9)
    L, R = L / m * peak, R / m * peak
    return dark(L), dark(R)                     # 全局暗化收尾


def write_wav(name, L, R):
    os.makedirs(OUT, exist_ok=True)
    n = len(L)
    inter = np.empty(2 * n, dtype=np.int16)
    inter[0::2] = np.clip(L * 32767, -32768, 32767).astype(np.int16)
    inter[1::2] = np.clip(R * 32767, -32768, 32767).astype(np.int16)
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(inter.tobytes())
    print(f"  {name:<26} {n/SR:5.2f}s  peak={np.abs(inter).max()/32767:.2f}")


# ---------- 音效定义 (全部对应游戏事件) ----------

def sfx_jump():
    """跳跃: 气声上扫 — 噪声洗 250-1000Hz + 软正弦滑扫 240→700Hz"""
    dur = 0.34
    n = int(SR * dur)
    tt = _tt(n)
    f = 240.0 * (1.0 + 1.9 * (tt / dur) ** 1.4)
    body = 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.15)
    wash = band(noise(dur, 3), 250, 1000) * np.exp(-tt / 0.18) * 0.6
    return stereo(soft_attack(body + wash, 18), wet=0.30, ir_key="soft")


def sfx_double_jump():
    """二段跳: 更高更亮一档 + 音树泛音点"""
    dur = 0.36
    n = int(SR * dur)
    tt = _tt(n)
    f = 330.0 * (1.0 + 2.1 * (tt / dur) ** 1.3)
    body = 0.45 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.16)
    shimmer = 0.10 * np.sin(2 * np.pi * 1320 * tt) * np.exp(-tt / 0.25)
    wash = band(noise(dur, 5), 400, 1500) * np.exp(-tt / 0.2) * 0.5
    return stereo(soft_attack(body + shimmer + wash, 18), wet=0.32, ir_key="soft")


def sfx_land():
    """落地: 闷软着地 — 低通噪声短burst + 110Hz 软'扑', 短混响(亲密感)"""
    dur = 0.22
    n = int(SR * dur)
    tt = _tt(n)
    thud = band(noise(dur, 7), 40, 260) * np.exp(-tt / 0.045) * 1.2
    put = 0.5 * np.sin(2 * np.pi * 110 * tt) * np.exp(-tt / 0.06)
    return stereo(soft_attack(thud + put, 8), wet=0.16, ir_key="tight")


def sfx_stomp():
    """踩踏弹跳 (石头新机制): 柔和'boing' — 正弦弯弹 260→400Hz + 钟泛音"""
    dur = 0.30
    n = int(SR * dur)
    tt = _tt(n)
    f = 260.0 + 150.0 * (1.0 - np.exp(-tt / 0.07))
    boing = 0.55 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.12)
    overt = 0.12 * bell(520, dur, tau=0.14, atk_ms=10)
    return stereo(soft_attack(boing + overt, 12), wet=0.28, ir_key="soft")


def _coin(seed_idx, note_a, note_b, stagger=0.055):
    """金币: 音树式双音钟 (微失谐闪烁), 三个音高组合做变体"""
    dur = 0.9 + stagger
    n = int(SR * dur)
    out = np.zeros(n)
    k = int(SR * stagger)
    out[:n - k] += 0.0
    a = bell(note_a, dur - 0, tau=0.5, atk_ms=25)
    b = bell(note_b, dur - k, tau=0.62, atk_ms=25, detune=0.005)
    out[:len(a)] += a * 0.8
    out[k:k + len(b)] += b * 0.9
    return stereo(out, wet=0.42, ir_key="hall")


def sfx_coin_variants():
    return [
        _coin(0, 1174.7, 1760.0),        # D6 → A6  (明亮但柔)
        _coin(1, 1318.5, 1975.5),        # E6 → B6
        _coin(2, 1046.5, 1568.0),        # C6 → G6  (更闷一档)
    ]


def _hit(seed, f0, f1):
    """受击: 暗闷撞击 — 低通噪声 + 下行正弦 200→80Hz, 无 harsh"""
    dur = 0.38
    n = int(SR * dur)
    tt = _tt(n)
    thud = band(noise(dur, seed), 50, 300) * np.exp(-tt / 0.07) * 1.3
    f = f1 + (f0 - f1) * np.exp(-tt / 0.09)
    groan = 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.13)
    return stereo(soft_attack(thud + groan, 10), wet=0.30, ir_key="soft")


def sfx_snowman_poof():
    """雪人爆雪: 夜雨式风声洗 — 带通噪声 400→1800Hz 缓起缓落 + 音树尘点"""
    dur = 0.85
    n = int(SR * dur)
    tt = _tt(n)
    env = np.sin(np.pi * np.clip(tt / dur, 0, 1)) ** 1.5      # 缓起缓落
    wash = band(noise(dur, 13), 400, 1800) * env * 1.1
    # 雪尘: 三粒很轻的高音钟点缀 (随机时刻)
    dust = np.zeros(n)
    r = np.random.default_rng(17)
    for i in range(3):
        f = float(r.choice([2093, 2637, 3136]))               # C7/E7/G7 很轻
        st = int(SR * float(r.uniform(0.05, 0.4)))
        b = bell(f, 0.3, tau=0.09, atk_ms=8) * 0.16
        dust[st:st + len(b)] += b[:max(0, min(len(b), n - st))]
    return stereo(soft_attack(wash + dust, 40), wet=0.5, ir_key="hall")


def sfx_snowball_roll():
    """雪球滚动循环: 棕色噪声低通 140Hz + 0.5Hz 慢振幅 LFO, 2.0s 无缝循环"""
    dur = 2.0
    n = int(SR * dur)
    tt = _tt(n)
    lfo = 0.72 + 0.28 * np.sin(2 * np.pi * 0.5 * tt)          # 整周期=无缝
    rumble = brown(dur, 19)
    X = np.fft.rfft(rumble)
    fr = np.fft.rfftfreq(n, 1.0 / SR)
    rumble = np.fft.irfft(X / (1.0 + (fr / 140.0) ** 2.5), n)
    rumble /= (np.abs(rumble).max() + 1e-9)
    x = rumble * lfo * 0.8
    xf = int(SR * 0.05)                                         # 50ms 交叉淡化保无缝
    fade = np.linspace(0.0, 1.0, xf)
    x[:xf] *= fade
    x[-xf:] = x[-xf:] * (1.0 - fade) + x[:xf] * fade * 0.0
    L, R = stereo(x, wet=0.18, ir_key="tight", width=0.7)
    return L, R


def sfx_bump():
    """撞平台底: 空软木击 — 280Hz+560Hz 短衰减, 木质感"""
    dur = 0.18
    n = int(SR * dur)
    tt = _tt(n)
    knock = (np.sin(2 * np.pi * 280 * tt) + 0.4 * np.sin(2 * np.pi * 560 * tt))
    knock *= np.exp(-tt / 0.035)
    tick = band(noise(dur, 23), 200, 900) * np.exp(-tt / 0.012) * 0.4
    return stereo(soft_attack(knock + tick, 6), wet=0.20, ir_key="tight")


def sfx_roll():
    """翻滚: 下滑气声 — 带通噪声 900→250Hz, 短而轻"""
    dur = 0.26
    n = int(SR * dur)
    tt = _tt(n)
    env = np.exp(-tt / 0.09)
    wash = band(noise(dur, 29), 250, 900) * env
    sweep = band(noise(dur, 31), 500, 1600) * env * 0.4
    return stereo(soft_attack(wash + sweep, 15), wet=0.24, ir_key="soft")


def sfx_gameover():
    """GAME OVER: 五声下行钟音动机 A5→F5→D5→A4 — 忧郁悠长, 混响饱满"""
    notes = [880.0, 698.5, 587.3, 440.0]
    stagger = 0.42
    dur = stagger * 3 + 2.2
    n = int(SR * dur)
    out = np.zeros(n)
    for i, f in enumerate(notes):
        b = bell(f, dur, tau=0.85, atk_ms=30, detune=0.006)
        st = int(SR * stagger * i)
        seg = b[:max(0, min(len(b), n - st))]
        out[st:st + len(seg)] += seg * (0.9 - 0.12 * i)
    return stereo(out, wet=0.52, ir_key="hall", width=1.2)


def sfx_ui_start():
    """开始: 温暖上行的双音短钟 D5→A5"""
    dur = 0.8
    n = int(SR * dur)
    out = np.zeros(n)
    k = int(SR * 0.13)
    a = bell(587.3, 0.5, tau=0.22, atk_ms=20)
    b = bell(880.0, dur - k, tau=0.4, atk_ms=20)
    out[:len(a)] += a * 0.8
    out[k:k + len(b)] += b * 0.9
    return stereo(out, wet=0.30, ir_key="hall")


def sfx_ui_pause():
    """暂停: 单音软嗒 660Hz"""
    dur = 0.16
    n = int(SR * dur)
    tt = _tt(n)
    x = 0.5 * np.sin(2 * np.pi * 660 * tt) * np.exp(-tt / 0.04)
    return stereo(soft_attack(x, 8), wet=0.15, ir_key="tight")


def sfx_ui_resume():
    """恢复: 上行双软嗒 660→880Hz"""
    dur = 0.24
    n = int(SR * dur)
    tt = _tt(n)
    x = np.zeros(n)
    a = np.sin(2 * np.pi * 660 * tt) * np.exp(-tt / 0.035)
    k = int(SR * 0.09)
    b = np.sin(2 * np.pi * 880 * tt) * np.exp(-tt / 0.04)
    x[:len(a)] += a * 0.5
    x[k:k + len(b)] += b[:max(0, min(len(b), n - k))] * 0.5
    return stereo(soft_attack(x, 8), wet=0.15, ir_key="tight")


# ---------- 主流程 ----------

def main():
    os.makedirs(OUT, exist_ok=True)
    print("生成《远方》风格音效 →", os.path.normpath(OUT))
    plan = [
        ("sfx_jump.wav",          sfx_jump),
        ("sfx_double_jump.wav",   sfx_double_jump),
        ("sfx_land.wav",          sfx_land),
        ("sfx_stomp.wav",         sfx_stomp),
        ("sfx_hit_0.wav",         lambda: _hit(37, 200, 82)),
        ("sfx_hit_1.wav",         lambda: _hit(41, 185, 74)),
        ("sfx_snowman_poof.wav",  sfx_snowman_poof),
        ("sfx_snowball_roll.wav", sfx_snowball_roll),
        ("sfx_bump.wav",          sfx_bump),
        ("sfx_roll.wav",          sfx_roll),
        ("sfx_gameover.wav",      sfx_gameover),
        ("sfx_ui_start.wav",      sfx_ui_start),
        ("sfx_ui_pause.wav",      sfx_ui_pause),
        ("sfx_ui_resume.wav",     sfx_ui_resume),
    ]
    for name, fn in plan:
        L, R = fn()
        L, R = finish(L, R)
        write_wav(name, L, R)
    for i, (L, R) in enumerate(sfx_coin_variants()):
        L, R = finish(L, R)
        write_wav(f"sfx_coin_{i}.wav", L, R)
    print("done:", 14 + 3, "files")


if __name__ == "__main__":
    main()