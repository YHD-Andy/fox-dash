# Fox Dash 安卓导出研究报告（2026-12-24，用户决定：暂不安装）

状态：**已安装并出包**（2026-12-24 20:08）。JDK 17（brew openjdk@17）+ Android SDK
（platform-tools / build-tools 34.0.0 / android-34）+ release keystore + Android 预设全配置；
`export/FoxDash.apk` ≈91.9MB（arm64-v8a、已签名、com.foxrun.foxdash v1.0）。
包名决定：显示名 **"Fox Dash"**；application ID 规范化为 **`com.foxrun.foxdash`**
（Android 包名规则：小写字母数字+下划线、点分段、不允许空格/大写；安装时可改）。

## 一、已具备（无需安装）
| 项 | 状态 | 证据 |
|---|---|---|
| Godot 4.7.stable.mono + 导出模板 | ✅ 含安卓模板 | `~/Library/Application Support/Godot/export_templates/4.7.stable.mono/` 内有 `android_debug.apk` / `android_release.apk` / `android_source.zip` |
| .NET Android | 不需要 | 工程纯 GDScript（`find` 无 `.cs`/`.csproj`）；机器 dotnet 用不上 |
| 系统 Gradle | 不需要 | 基础导出 = 模板 APK 修补 + SDK build-tools（aapt2/apksigner/zipalign）签名；gradle 仅自定义插件构建才用 |
| 启动图标 | ✅ | `godot/icon.png`（安卓 launcher 图标源） |
| 触摸操作 | ✅ | 手机分支触摸控制已就绪（点按=跳/松手=截断/空中再点=二段跳） |
| brew | ✅ | `/opt/homebrew/bin/brew`（用于装 JDK/SDK） |

## 二、缺失项与安装步骤
1. **JDK 17**（现仅 JDK 8 `1.8.0_513`；Godot 4.7 安卓导出需 17+）
   `brew install --cask temurin@17`（或 `brew install openjdk@17` 后符号链接）；
   构建时 `JAVA_HOME` 指向它。
2. **Android SDK**（完全缺失：无 sdkmanager/adb/`ANDROID_HOME`/`~/Library/Android/sdk`）
   - command-line tools（brew cask `android-commandline-tools` 或官方 zip 解到
     `~/Library/Android/sdk/cmdline-tools/latest`）
   - `sdkmanager "platform-tools" "build-tools;34.0.0" "platforms;android-34"` + `sdkmanager --licenses`
   - 导出时 `ANDROID_HOME=~/Library/Android/sdk`
3. **安卓导出预设**：`export_presets.cfg` 现仅有 Mac OS X / Windows Desktop / iOS；
   需新增 Android preset（安装时生成并校验），要点：
   - `package_name="com.foxrun.foxdash"`、`version_code=1`、`version_name="1.0"`
   - `screen_orientation="landscape"`、零权限、`icon.png` 作 launcher 图标
4. **签名**：
   - 调试包：`keytool -genkeypair -v -keystore ~/.android/debug.keystore -alias androiddebugkey -storepass android -keypass android -dname "CN=Android Debug,O=Android,C=US"`（一条命令）
   - 正式包：另生成 release keystore（alias/密码写入 preset）；侧载调试用 debug 即可
5. **装机**（可选）：platform-tools 自带 `adb install FoxDash.apk`；或 APK 拷手机手装（同 iOS 侧载流程）
6. **可选打磨**：安卓返回键映射暂停/退出；沉浸式全屏隐藏状态栏。

## 三、安装完成后的构建命令
```
JAVA_HOME=<jdk17> ANDROID_HOME=$HOME/Library/Android/sdk \
/Applications/Godot_mono.app/Contents/MacOS/Godot --headless --path . \
  --export-debug "Android" export/FoxDash.apk      # 调试包
# 正式包: --export-release "Android" export/FoxDash.apk（preset 内含 release keystore）
```

## 四、工作量估计
JDK17 + SDK 下载约 20–30 分钟（大头为下载）；preset + keystore + 首包构建自检约 5–10 分钟。
基础导出离线可行（模板已装）；若日后启用 gradle 自定义构建才需下载 gradle 发行版（可配国内镜像）。

## 五、复跑入口
- 本报告：`pixel-runner-mobile/godot/ANDROID_EXPORT.md`
- 用户改主意要安装时：按第二节顺序执行，再按第三节命令出包。

## 六、安装与打包执行记录（2026-12-24）

1. `brew install openjdk@17` → /opt/homebrew/opt/openjdk@17（17.0.21）。
2. commandlinetools-mac-11076708 → `~/Library/Android/sdk/cmdline-tools/latest`；
   `sdkmanager --licenses` + `platform-tools` + `build-tools;34.0.0` + `platforms;android-34` ✓。
3. editor_settings-4.7.tres：`export/android/java_sdk_path` = openjdk@17（android_sdk_path 已指向新 SDK 目录）。
4. Release keystore：`godot/foxdash.keystore`（alias foxdash / storepass foxdash / 有效期 10000 天）。
5. export_presets.cfg 新增 Android 预设 (preset.3)：com.foxrun.foxdash v1.0、arm64-v8a、
   横屏 (screen/orientation=0)、immersive_mode=true、零权限、icon.png、release keystore 签名。
6. 出包：`JAVA_HOME=… ANDROID_HOME=… Godot --headless --path . --export-release "Android" export/FoxDash.apk` ✓ 91.9MB。
7. 对齐 iOS：安卓返回键 (ui_cancel) = 暂停/恢复（与暂停按钮同语义）；触摸/刷新率/安全区/启动屏
   全走 mobile 分支 is_mobile() 路径，与 iOS 同表现。
8. 验证：aapt2 badging 包名/label ✓；apksigner 证书 CN=Fox Dash ✓；零 uses-permission ✓。
9. 复跑：同第 6 条命令；改机重装需先卸载旧包（或提升 version/code）。