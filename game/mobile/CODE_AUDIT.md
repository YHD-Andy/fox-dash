# Fox Dash 代码审计 (v7.7, 2026-12-24)

范围: 双分支全部脚本 (各 10 个 .gd) + project.godot。结论: 架构/依赖清晰, 无残留暗病; 本轮修 7 处暗病 + 清理 3 处冗余 (见下)。

## 架构与依赖

- **Autoload**
  - `Game` (game.gd): 状态机 MENU/PLAYING/PAUSED/GAME_OVER; 程序化输入注册; 分数/生命/金币; 最高分持久化; 信号广播 (score_changed / lives_changed / coins_changed / game_over / game_started)。
  - `Bgm` (bgm.gd): 14 首曲目洗牌连播; finished 信号驱动; 播放器 PROCESS_MODE_ALWAYS (暂停不停乐)。
- **主场景** `main.gd`: 组装视差背景 (ScrollingLayer ×5 + 月亮 Sprite2D + Meteor)、Player、Spawner、UI (CanvasLayer: HUD/菜单/结算/暂停)。
- **世界实体** (各自按 `Game.effective_speed` 左滚、出屏回收): `Obstacle` (滚动动画+扬雪)、`Platform` (单向冰砖)、`Coin`、`SnowPuff`、`Meteor`。
- **依赖方向**: main → Game 信号; player → Game + Spawner.OBSTACLE_H; spawner → Obstacle/Coin/Platform 工厂; obstacle → SnowPuff。无循环依赖。
- **暂停链**: `Game.toggle_pause()` 置 `get_tree().paused`; main/Game/暂停按钮/BGM 播放器 = ALWAYS, 世界节点 = PAUSABLE。
- **定位约定** (无写死屏幕坐标): HUD/暂停按钮 = `_corner_inset()` (视口高比例圆角内缩 + 系统安全区取大); 刷怪/刷金币/平台 = `_edge_x()` (视口宽 + 48); 月亮 = 右缘相对; 文字 = anchor 0.5 水平中线。

## 本轮修复的暗病 (v7.7)

| # | 暗病 | 修复 | 分支 |
|---|---|---|---|
| 1 | 暂停中流星计时器仍跑 ⇒ 冻在半空的流星堆积 | 流星块加 `state != PAUSED` 门 | 双端 |
| 2 | 手机两条暂停路径 (按钮/Esc) 各改不同可见开关, 交叉组合残留暗幕或文字面板 | 统一 `_apply_pause_visuals()` (暗幕双端; 文字面板仅桌面) | 手机 |
| 3 | iOS 中断 (控制中心/来电) 吞触摸 release ⇒ `_touch_idx` 卡住 ⇒ 下一次点按被吞 | `NOTIFICATION_APPLICATION_FOCUS_OUT` 清触点 + release jump | 手机 |
| 4 | `_set_score` 每帧冗余赋值 (score_changed 每帧触发) | `_score_shown` 缓存早退 | 双端 |
| 5 | 雪爆/落地雪雾粒子 z=0 被障碍(z5)/平台(z12) 遮 | 粒子 `z_index = 7` | 双端 |
| 6 | (前轮) 暂停只改 state 漏 `tree.paused` ⇒ 世界不停 | `_toggle_pause` 走 `Game.toggle_pause()` | 手机 |
| 7 | (前轮) 触摸+模拟鼠标双事件连切两次 ⇒ 点击看似无反应 | 150ms 去抖 | 手机 |

## 冗余清理

- 受击红闪/雪人蓝闪合并为 `_flash_screen(col, a0, dur)` 单一路径 (双端)。
- 暂停视觉单一入口 `_apply_pause_visuals()`。
- **保留的有意冗余** (文档化, 非 bug): game.gd `_add_touch` 原生触摸事件 与 main `_unhandled_input` 手动合成 action 为双通道 (iOS 真机动作匹配兜底), 同帧单边沿、无冲突; `Game.coins`/`coins_changed` 未接 HUD (预留); `ScrollingLayer.speed` export 未用 (全层走 use_game_speed)。

## 分支有意差异 (非冗余)

- 手机 main.gd: 触摸合成、暂停按钮+暗幕、go_hint、`_corner_inset`; 桌面 main.gd: ui_pause 文字面板、仅 Esc 暂停、`SPAWN_X=700` (桌面窗口固定 640×360 整数倍)。
- scrolling_layer: 手机 3 份平铺 / 桌面 2 份 (视口宽差异)。
- game.gd: 手机追加触摸注册 + `is_mobile()`; spawner: 手机 `_edge_x()` 动态 / 桌面 SPAWN_X。

## 残留观察 (评估 OK, 未改)

- `FOX_SHOT`/`FOX_SHOT_FRAME` 截图钩子与 `/tmp/sf_test_flag` 自检钩子留在 `_process`/`_ready` (仅 env/flag 触发, 发布无影响)。
- `ui_pause` 文字面板在手机分支存在但恒隐藏 (is_mobile 门) — 保留代码对称。
- `_hint_t`/`_go_t` 不重置 (闪相位跨会话连续, 有意)。

## 验证

- 双端: `--headless --path . --import` 0 错误 + 自检 **12/12 ALL PASS**。
- 四端导出: Mac app / Win exe / dmg / iOS ipa (build_ios.sh)。

## v7.8 增补 (跑尘粒子 + 刷新率自动拉满)

- **跑尘**: player.gd 地面/平台行走时扬起 SnowPuff (alpha 上限 0.35、scale 0.7、寿命 0.22-0.32s、世界空间漂移 `-effective_speed×0.7~1.0` ⇒ 拖在狐身后); 空中/翻滚无; `SnowPuff.setup` 增 `alpha_cap`/`scl` 参数 (默认值不变, 雪球扬雪不受影响)。双端。
- **刷新率自动拉满**: game.gd 启动读 `DisplayServer.screen_get_refresh_rate()` → `Engine.physics_ticks_per_second = clamp(hz, 60, 120)` (玩家移动在 `_physics_process`; 60 tick 时 120Hz 屏观感仍 60) + `Engine.max_fps = 0`; 每 3s 实测 fps 对照屏幕 Hz, <85% push_warning。
- **iPhone 120Hz 根因**: `rendering_method.mobile` 原为 gl_compatibility (iPhone 上 Compatibility 渲染器锁 60Hz) → 手机分支改 `"mobile"` (Metal) + 显式 `display/window/ios/allow_high_refresh_rate=true` (Godot 据此加 `CADisableMinimumFrameDurationOnPhone`)。
- **机内监测**: 手机端 fps/hz 标签 (启动 6s 自动隐藏; env `FOX_FPS=1` 常显); 双端 print 监测行。
- **注意**: Low Power Mode 封顶 60 (屏幕同步降 60), 属系统策略; 过热也会降刷新率。
## v8.1 Web 导出 (浏览器即玩)
- Godot 4 **mono 编辑器不支持导 Web** (C# 限制报错); 本工程纯 GDScript, 用标准版 4.7.stable 编辑器导出
- preset.4 = Web; 导出目标目录 `export/web/` 必须预先存在, 否则报"目标文件夹不存在"
- 产物 ~85MB (index.wasm 39.5MB + index.pck 49MB); 仓库副本 `fox-dash/docs/web/` 由 GitHub Pages 直接服务
- 模板: 标准版编辑器读 `~/Library/Application Support/Godot/export_templates/4.7.stable/` (web_*.zip 需自行从 tpz 解出)
