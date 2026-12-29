# Fox Dash · 雪狐快跑

像素风跑酷游戏，操控雪狐在雪地奔跑：点按/空格跳跃，松手截断跳跃高度，空中再按使用二段跳；躲避岩石、冰锥、雪人与滚动雪球；拾取金币以获得分数；可随时暂停。离线单机、无账号、无广告、无内购。

A pixel-art runner. Guide the snow fox across the tundra: tap/space to jump, release to cut the jump, tap again in the air to double-jump. Dodge rocks, ice spikes, snowmen and rolling snowballs; collect coins to earn points; can be paused anytime. Fully offline, no account, no ads, no IAP.

![menu](docs/screenshots/menu.png)
![gameplay](docs/screenshots/gameplay.png)

## 下载

| 平台 | 文件 | 说明 |
|---|---|---|
| Windows | `Fox.Dash.exe` | 双击运行 |
| macOS | `Fox.Dash.dmg` | 拖入 Applications（未签名包：右键→打开） |
| iPhone / iPad | `FoxDash.ipa` | 侧载（AltStore/Sideloadly）；上架 App Store 准备中 |
| Android | `FoxDash.apk` | arm64，允许未知来源安装 |
| 浏览器 | [▶ Play in browser](https://yhd-andy.github.io/fox-dash/web/index.html) / `Fox.Dash.Web.zip` | 免安装即玩（桌面+手机浏览器） |

Releases: <https://github.com/YHD-Andy/fox-dash/releases/tag/v1.0>
Web page: <https://yhd-andy.github.io/fox-dash/>

## 操作

- 键盘：Space / ↑ / W 跳跃（松手截断；空中再按=二段跳）；Esc 暂停；R 重开
- 触屏：点按=跳跃/二段跳；松手=截断；右上角按钮=暂停

## 源码结构

```
game/desktop/   Godot 4 桌面工程 (Windows/macOS)
game/mobile/    Godot 4 手机工程 (iOS/Android, 触摸+暂停按钮+安全区适配)
game/art/       素材/字体/图标生成器 (Python+Pillow, 确定性种子)
docs/           商店截图 + 本页面 (GitHub Pages)
```

## 许可

- 代码：MIT（见 LICENSE）
- 音乐：5 首 CC0（Calm Piano 1 / Calm Ambient 1-3 / Calm Relax 1，OpenGameArt）——免署名可商用
- 钢琴采样（若使用生成器重渲染音效）：Salamander Grand Piano © Alexander Holm, CC-BY 3.0

## 构建

需 Godot 4.7 mono + （安卓）JDK17 + Android SDK；手机 ipa 另需 Xcode/Team ID。
桌面：`godot --headless --path . --export-release "Mac OS X" ...`（见各工程 export_presets.cfg）。