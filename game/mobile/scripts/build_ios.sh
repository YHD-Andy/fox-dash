#!/bin/zsh
# build_ios.sh — iOS 一键构建链:
#   Godot import/export → Info.plist 方向补丁 → xcodebuild(未签名) → ipa 打包
# 方向修复说明: iPhone 入口锁 UIInterfaceOrientationLandscapeRight (灵动岛在左)。
# Godot 每次重导出会重写 Info.plist, 所以本脚本每次都在导出后重新打补丁。
# 用法: zsh scripts/build_ios.sh
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="/Applications/Godot_mono.app/Contents/MacOS/Godot"
PLIST="export/ios/FoxDash/FoxDash-Info.plist"

echo "[1/4] Godot import + iOS 导出…"
"$GODOT" --headless --path . --import >/dev/null 2>&1
"$GODOT" --headless --path . --export-release "iOS" "export/ios/FoxDash.ipa" >/dev/null 2>&1

echo "[2/4] Info.plist 方向补丁 (iPhone → LandscapeRight)…"
/usr/libexec/PlistBuddy -c "Delete :UISupportedInterfaceOrientations" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :UISupportedInterfaceOrientations array" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :UISupportedInterfaceOrientations:0 string UIInterfaceOrientationLandscapeRight" "$PLIST"

echo "[2.5/4] 启动屏替换 (自定义夜空 splash, 去掉 Godot 标志闪屏)…"
SPLASH_ASSETS="export/ios/FoxDash/Images.xcassets/SplashImage.imageset"
cp ios_splash_2x.png "$SPLASH_ASSETS/splash@2x.png"
cp ios_splash_3x.png "$SPLASH_ASSETS/splash@3x.png"
sed -i '' 's/contentMode="center"/contentMode="scaleAspectFill"/' "export/ios/FoxDash/Launch Screen.storyboard"

echo "[3/4] xcodebuild (Release, 未签名)…"
rm -rf export/ios/build
xcodebuild -project export/ios/FoxDash.xcodeproj -scheme FoxDash -configuration Release \
  -sdk iphoneos -destination 'generic/platform=iOS' \
  -derivedDataPath export/ios/build CODE_SIGNING_ALLOWED=NO build >/dev/null 2>&1

echo "[4/4] 打包 ipa…"
rm -rf /tmp/fox_ipa && mkdir -p /tmp/fox_ipa/Payload
cp -R export/ios/build/Build/Products/Release-iphoneos/FoxDash.app /tmp/fox_ipa/Payload/
cd /tmp/fox_ipa && zip -qry FoxDash.ipa Payload && cd - >/dev/null
mv /tmp/fox_ipa/FoxDash.ipa export/ios/FoxDash.ipa
rm -rf /tmp/fox_ipa export/ios/build
echo "OK → $(pwd)/export/ios/FoxDash.ipa"