extends Node2D
## 主场景: 组装视差背景 / 雪狐 / 障碍 / 金币 / UI, 管理游戏主循环。
## 跑酷"跑步机"模式: 雪狐固定 x, 世界向左滚动; 背景各层按不同速率滚动形成视差。

const PPM: float = 16.0             # 每米像素数
const SPEED_BASE: float = 150.0     # 起步速度 (v4: 130->150 玩家反馈偏慢)
const SPEED_MAX: float = 270.0      # 最高速 (v3: 190->270)
const RAMP_DISTANCE: float = 1200.0 # 达到最高速的距离(米)
const MENU_SPEED: float = 40.0      # 菜单/结算时背景环境滚动速度

var player: Player
var spawner: Spawner
var obstacles_root: Node2D
var coins_root: Node2D
var platforms_root: Node2D
var background_root: Node2D

var ui_menu: Control
var ui_gameover: Control
var ui_go_logo: TextureRect
var _go_hint: Label   # v6: game over 改提示文字闪动 (logo 不闪)
var _pause_btn: TextureRect   # v7: 右上暂停按钮 (⏸️/▶️ 双形态, 纯灰)
var _pause_dim: ColorRect     # v7: 暂停暗幕 (桌面同色, 无文字)
var ui_pause: Control
var ui_hud: Control
var ui_logo: TextureRect
var ui_hint: Label
var _coin_icon: TextureRect
var _hud_origin := Vector2(12.0, 9.0)
var _hint_t := 0.0
var _go_t := 0.0
var _digit_atlases: Array = []
var _score_shown := -1   # v7.7: _set_score 每帧冗余赋值缓存
var _digit_nodes: Array = []
var _ui_flash: ColorRect
var _ui_canvas: CanvasLayer
var _heart_tex: Texture2D
var _heart_nodes: Array = []
var _ui_font: Font = null    # 项目中子集化的中文字体 (修复默认字体缺字形)

# === 生命周期 ===
func _ready() -> void:
	# 暂停时主场景仍需接收 Esc 等输入 (否则暂停后无法恢复)
	process_mode = Node.PROCESS_MODE_ALWAYS
	randomize()
	_load_ui_font()
	_setup_window()
	_build_background()
	obstacles_root = Node2D.new(); obstacles_root.name = "Obstacles"; add_child(obstacles_root)
	coins_root = Node2D.new(); coins_root.name = "Coins"; add_child(coins_root)
	platforms_root = Node2D.new(); platforms_root.name = "Platforms"; add_child(platforms_root)
	_build_player()
	_build_spawner()
	_build_ui()
	# 世界节点显式可暂停: Esc 暂停时全部冻结
	# (main/Game 为 ALWAYS 负责接收恢复输入; 子节点默认 INHERIT 会跟着 ALWAYS 不停)
	for n in [background_root, obstacles_root, coins_root, platforms_root, player, spawner]:
		n.process_mode = Node.PROCESS_MODE_PAUSABLE
	Game.game_over.connect(_on_game_over)
	Game.game_started.connect(_on_game_started)
	Game.effective_speed = MENU_SPEED
	Game.state = Game.GameState.MENU
	_show_menu()
	# 无头自检钩子: headless 模式 + /tmp/sf_test_flag 内容为 "platform" 时运行
	# (终端工具的后台模式环境变量不可靠 => 用文件标志触发; headless 守卫防窗口版误触)
	if _test_flag_on() and DisplayServer.get_name() == "headless":
		_dbg("flag ok")
		var scr: GDScript = load("res://tests/test_platform_node.gd")
		_dbg("script loaded %s" % scr)
		var t: Node = scr.new()
		_dbg("instantiated")
		t.name = "SelfTest"
		add_child(t)
		_dbg("test mounted")

const DBG_PATH := "/tmp/snowfox_dbg.txt"
func _test_flag_on() -> bool:
	var f := FileAccess.open("/tmp/sf_test_flag", FileAccess.READ)
	return f != null and f.get_as_text().strip_edges() == "platform"

func _dbg(msg: String) -> void:
	var f := FileAccess.open(DBG_PATH, FileAccess.READ_WRITE)
	if f == null:
		f = FileAccess.open(DBG_PATH, FileAccess.WRITE)
	else:
		f.seek_end()
	if f:
		f.store_line(msg)
		f.close()

func _setup_window() -> void:
	if Game.is_mobile():
		return    # 手机: 系统全屏; 整数倍窗口会在全面屏两侧留黑边
	var screen := DisplayServer.screen_get_size()
	var s := minf(floorf(float(screen.x) / 640.0), floorf(float(screen.y) / 360.0))
	s = clampf(s, 1.0, 3.0)
	get_window().size = Vector2i(int(640 * s), int(360 * s))
	get_window().title = "雪狐快跑 Snow Fox Dash"


## 角安全内缩 (圆角+刘海): 左上/右上共用 — 按视口实际尺寸动态推导
func _corner_inset() -> Vector2:
	var vp := get_viewport().get_visible_rect().size
	if vp.y <= 0.0:
		return Vector2(12.0, 9.0)
	# iPhone 系圆角半径 ≈ 短边 12.5% (实测 31-49 世界px), 取视口高 6.25% 作 45° 内缩安全量
	var x := vp.y * 0.0625
	var y := vp.y * 0.035
	# 系统安全区 (刘海等) 若左上内缩更大则取大者
	var sa := DisplayServer.get_display_safe_area()
	if sa.size.x > 0.0:
		var scale := float(DisplayServer.screen_get_size().y) / vp.y
		if scale > 0.0:
			x = maxf(x, sa.position.x / scale + 4.0)
			y = maxf(y, sa.position.y / scale + 4.0)
	return Vector2(x, y)


## HUD 左上原点: 圆角安全放置 (共用 _corner_inset)
func _compute_hud_origin() -> Vector2:
	return _corner_inset()


func _layout_hud() -> void:
	if _coin_icon:
		_coin_icon.position = _hud_origin
	for i in range(_digit_nodes.size()):
		_digit_nodes[i].position = _hud_origin + Vector2(20.0 + i * 9.0, 4.0)
	for i in range(_heart_nodes.size()):
		if is_instance_valid(_heart_nodes[i]):
			_heart_nodes[i].position = _hud_origin + Vector2(i * 22.0, 23.0)


func _notification(what: int) -> void:
	# 屏幕尺寸变化 (旋转/分屏) 后重排 HUD
	if what == NOTIFICATION_WM_SIZE_CHANGED:
		_hud_origin = _compute_hud_origin()
		_layout_hud()
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		# v7.7: iOS 中断 (控制中心/来电) 会吞掉触摸 release => 清 stuck 触点, 防下一次点按被吞
		if _touch_idx != -1:
			_touch_idx = -1
			Input.action_release("jump")

# === 场景搭建 ===
func _build_background() -> void:
	var bg := Node2D.new(); bg.name = "Background"; add_child(bg)
	background_root = bg
	# 由远及近: 天空(0.05x) -> 远山(0.2x) -> 地面(1.0x) -> 近山+树(0.5x)
	_add_layer(bg, "res://assets/bg/layer_sky_static.png", 0.0, 0.0)   # 银河+点状星钉死 => 无平铺断裂
	_add_layer(bg, "res://assets/bg/layer_sky_scroll.png", 0.05, 0.0)  # 十字星+月牙慢滚
	_add_layer(bg, "res://assets/bg/layer_mtn_far.png", 0.20, 0.0)
	_add_layer(bg, "res://assets/bg/layer_near.png", 0.50, -4.0)   # 树最低像素 293=地面顶 => 地面不遮树
	_add_layer(bg, "res://assets/bg/ground.png", 1.00, 276.0)   # 雪顶抹平=293 直线; 带 ~67px
	# 月亮独立节点: 开局固定屏幕右上角 (不随滚动层平铺 => 一开始就在屏内)
	_moon = Sprite2D.new()
	_moon.texture = preload("res://assets/bg/moon_sprite.png")
	_moon.centered = false
	_moon.position = Vector2(_world_vw().x - 102.0, 38.0)
	background_root.add_child(_moon)
	background_root.move_child(_moon, 2)   # 天空/滚动层之上、远山之下

func _add_layer(parent: Node, tex_path: String, factor: float, y: float) -> void:
	var layer := ScrollingLayer.new()
	layer.texture = load(tex_path)
	layer.use_game_speed = true
	layer.speed_factor = factor
	layer.position = Vector2(0.0, y)
	parent.add_child(layer)

func _build_player() -> void:
	player = Player.new()
	player.name = "Player"
	add_child(player)
	player.player_hit.connect(_on_player_hit_flash)
	player.hit_landed.connect(_on_player_land)
	player.snowman_hit.connect(_on_snowman_hit)

func _on_player_hit_flash() -> void:
	_flash_screen(Color(1.0, 0.25, 0.25), 0.35, 0.45)


## 全屏闪 (受击红/雪人蓝共用一条路径)
func _flash_screen(col: Color, a0: float, dur: float) -> void:
	if _ui_flash == null:
		return
	_ui_flash.color = Color(col.r, col.g, col.b, a0)
	var tw := create_tween()
	tw.tween_method(func(a: float): _ui_flash.color = Color(col.r, col.g, col.b, a), a0, 0.0, dur)

## 雪人碰触: 雪爆粒子四溅 + 淡蓝屏闪 (区别于受击红闪)
func _on_snowman_hit(pos: Vector2) -> void:
	for i in range(12):
		var p := ColorRect.new()
		p.size = Vector2(randf_range(2, 4), randf_range(2, 4))
		p.color = Color(0.92, 0.95, 1.0, 0.95)
		p.position = pos + Vector2(randf_range(-8, 8), randf_range(-20, 4))
		p.z_index = 7   # v7.7: 障碍(z5)之上、狐(z10)之下 => 雪爆不被障碍遮
		add_child(p)
		var tw := create_tween()
		tw.set_parallel(true)
		tw.tween_property(p, "position",
			p.position + Vector2(randf_range(-36, -6), randf_range(-40, -8)), 0.5)
		tw.tween_property(p, "color:a", 0.0, 0.5)
		tw.chain().tween_callback(p.queue_free)
	_flash_screen(Color(0.55, 0.75, 1.0), 0.3, 0.4)

func _on_player_land() -> void:
	# 落地雪雾: 在玩家脚下生成几粒白色像素上飘 (简易特效)
	if player == null:
		return
	for i in range(4):
		var p := ColorRect.new()
		p.size = Vector2(2, 2)
		p.color = Color(0.88, 0.91, 0.98, 0.9)
		p.position = player.position + Vector2(randf_range(-8, 8), randf_range(-2, 2))
		p.z_index = 7   # v7.7: 落地雪雾不被障碍/平台遮
		add_child(p)
		var tw := create_tween()
		tw.set_parallel(true)
		tw.tween_property(p, "position:y", p.position.y - randf_range(4, 10), 0.3)
		tw.tween_property(p, "color:a", 0.0, 0.3)
		tw.chain().tween_callback(p.queue_free)

func _build_spawner() -> void:
	spawner = Spawner.new()
	spawner.name = "Spawner"
	add_child(spawner)
	spawner.setup(obstacles_root, coins_root, platforms_root)

# === UI ===
func _build_ui() -> void:
	var cl := CanvasLayer.new(); cl.name = "UI"; add_child(cl)
	_ui_canvas = cl
	# === HUD (极简: 只保留左上角两行 — 第一行爱心=生命, 第二行金币图标+分数数字) ===
	ui_hud = Control.new()
	ui_hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_hud.set_anchors_preset(Control.PRESET_FULL_RECT)
	cl.add_child(ui_hud)
	_heart_tex = load("res://assets/ui/heart_full.png")
	var coin_icon := TextureRect.new()
	coin_icon.texture = load("res://assets/fx/coin_hud.png")  # v3: 裁边版 (零边距, 左缘与爱心像素对齐)
	_coin_icon = coin_icon
	_hud_origin = _compute_hud_origin()   # 手机: 圆角安全左上原点 (动态)
	coin_icon.position = _hud_origin
	coin_icon.size = Vector2(14, 14)
	coin_icon.stretch_mode = TextureRect.STRETCH_SCALE
	coin_icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_hud.add_child(coin_icon)
	# v7: 暂停暗幕 (桌面 dim 同色, 无文字) + 右上暂停按钮 (双形态纯灰)
	_pause_dim = ColorRect.new()
	_pause_dim.color = Color(0.03, 0.03, 0.1, 0.55)
	_pause_dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pause_dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	_pause_dim.visible = false
	cl.add_child(_pause_dim)
	_pause_btn = TextureRect.new()
	_pause_btn.texture = load("res://assets/ui/pause_icon.png")
	_pause_btn.size = Vector2(24, 24)   # v7.2: 加大
	_pause_btn.stretch_mode = TextureRect.STRETCH_SCALE
	_pause_btn.mouse_filter = Control.MOUSE_FILTER_STOP   # 消费事件 => 不误触跳
	_pause_btn.process_mode = Node.PROCESS_MODE_ALWAYS    # v7.3: tree.paused 中仍可点 => 可恢复
	_pause_btn.gui_input.connect(_on_pause_btn_input)
	cl.add_child(_pause_btn)
	# 分数: 像素数字条 (0-9 精灵表 9x12/字, 5 位; 与金币图标垂直居中 — v5)
	var digits_tex: Texture2D = load("res://assets/ui/digits.png")
	for d in range(10):
		var at := AtlasTexture.new()
		at.atlas = digits_tex
		at.region = Rect2(d * 9, 0, 9, 12)
		_digit_atlases.append(at)
	for i in range(5):
		var dr := TextureRect.new()
		dr.texture = _digit_atlases[0]
		dr.position = _hud_origin + Vector2(20.0 + i * 9.0, 4.0)  # 跟随 HUD 原点
		dr.size = Vector2(9, 12)
		dr.stretch_mode = TextureRect.STRETCH_SCALE
		dr.mouse_filter = Control.MOUSE_FILTER_IGNORE
		dr.visible = false  # 由 _set_score 按实际位数显示
		ui_hud.add_child(dr)
		_digit_nodes.append(dr)
	# === 主菜单 (极简: FOX DASH 像素 logo + 闪烁开始提示, 无信息面板) ===
	ui_menu = Control.new()
	ui_menu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_menu.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui_logo = TextureRect.new()
	ui_logo.texture = load("res://assets/ui/logo_fox_dash.png")
	ui_logo.stretch_mode = TextureRect.STRETCH_SCALE
	ui_logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_menu.add_child(ui_logo)
	ui_hint = _label(18, Color(0.85, 0.9, 1.0))   # v7.4: 字号调大
	ui_hint.text = "轻触屏幕开始" if Game.is_mobile() else "按 [空格] 开始"
	ui_hint.size = Vector2(400, 26)
	ui_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ui_menu.add_child(ui_hint)
	cl.add_child(ui_menu)
	_logo_layout()
	# 暂停面板
	ui_pause = Control.new()
	ui_pause.set_anchors_preset(Control.PRESET_FULL_RECT)
	var dim := ColorRect.new()
	dim.color = Color(0.03, 0.03, 0.1, 0.55)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui_pause.add_child(dim)
	var pt := _label(26, Color.WHITE)
	pt.anchor_right = 1.0   # 全宽拉伸+文字居中: 适配任意视口宽度
	pt.offset_top = 148.0; pt.offset_bottom = 180.0
	pt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	pt.text = "已 暂 停"
	ui_pause.add_child(pt)
	var ph := _label(13, Color(0.75, 0.8, 1.0))
	ph.anchor_right = 1.0
	ph.offset_top = 192.0; ph.offset_bottom = 212.0
	ph.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ph.text = "按 [Esc] 继续"
	ui_pause.add_child(ph)
	ui_pause.visible = false
	cl.add_child(ui_pause)
	# === 结算 (v5: 无信息面板 — 只有闪烁的 GAME OVER 像素 logo, 与 FOX DASH 同位置; Esc 回菜单) ===
	ui_gameover = Control.new()
	ui_gameover.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_gameover.set_anchors_preset(Control.PRESET_FULL_RECT)
	ui_go_logo = TextureRect.new()
	ui_go_logo.texture = load("res://assets/ui/logo_game_over.png")
	ui_go_logo.stretch_mode = TextureRect.STRETCH_SCALE
	ui_go_logo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui_gameover.add_child(ui_go_logo)
	var gsz := ui_go_logo.texture.get_size()
	ui_go_logo.size = gsz
	ui_go_logo.anchor_left = 0.5   # x 锚点居中 (与 FOX DASH logo 同逻辑)
	ui_go_logo.anchor_right = 0.5
	ui_go_logo.offset_left = -gsz.x / 2.0
	ui_go_logo.offset_right = gsz.x / 2.0
	ui_go_logo.offset_top = 96.0
	ui_go_logo.offset_bottom = 96.0 + gsz.y
	var go_hint := _label(18, Color(0.85, 0.9, 1.0))   # v7.4: 字号调大
	go_hint.text = "轻触屏幕重新开始" if Game.is_mobile() else ""   # 手机: logo 下方重启提示
	go_hint.size = Vector2(400, 26)
	go_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	go_hint.anchor_left = 0.5
	go_hint.anchor_right = 0.5
	go_hint.offset_left = -200.0
	go_hint.offset_right = 200.0
	go_hint.offset_top = 96.0 + gsz.y + 24.0
	go_hint.offset_bottom = 96.0 + gsz.y + 50.0   # v7.4: 框高 22=>26
	ui_gameover.add_child(go_hint)
	_go_hint = go_hint
	ui_gameover.visible = false
	cl.add_child(ui_gameover)
	# 信号
	Game.score_changed.connect(_set_score)
	Game.lives_changed.connect(_update_lives)
	_set_score(0)
	_update_lives(Game.lives)
	# 受击红闪层 (最上层, 平时全透明)
	_ui_flash = ColorRect.new()
	_ui_flash.color = Color(1.0, 0.25, 0.25, 0.0)
	_ui_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	cl.add_child(_ui_flash)

func _label(size: int, color: Color) -> Label:
	var l := Label.new()
	l.add_theme_font_size_override("font_size", size)
	if _ui_font:
		l.add_theme_font_override("font", _ui_font)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0.05, 0.05, 0.12))
	l.add_theme_constant_override("outline_size", 3)
	return l

## 分数像素数字: 无前缀0; 左对齐金币右端(留6px); 位数增长向右延伸; 数字紧贴(步进9)
func _set_score(v: int) -> void:
	if v == _score_shown:
		return    # v7.7: score_changed 每帧触发 => 值未变跳过冗余赋值
	_score_shown = v
	var s := str(clampi(v, 0, 99999))
	for i in range(_digit_nodes.size()):
		if i < s.length():
			var dr: TextureRect = _digit_nodes[i]
			dr.visible = true
			dr.texture = _digit_atlases[s.unicode_at(i) - 48]
			dr.position = _hud_origin + Vector2(20.0 + i * 9.0, 4.0)   # 跟随 HUD 原点 (与 _build_ui 一致)
		else:
			_digit_nodes[i].visible = false

## logo 居中偏上 + 提示置其下方 (视口 640x360; "正中间偏上" => logo 中心 y≈135)
func _logo_layout() -> void:
	if ui_logo == null or ui_logo.texture == null:
		return
	var ls := ui_logo.texture.get_size()
	ui_logo.size = ls
	# x 锚点居中: 不依赖 640 硬编码宽度 (手机全面屏 expand 视口更宽)
	ui_logo.anchor_left = 0.5
	ui_logo.anchor_right = 0.5
	ui_logo.anchor_top = 0.0
	ui_logo.anchor_bottom = 0.0
	ui_logo.offset_left = -ls.x / 2.0
	ui_logo.offset_right = ls.x / 2.0
	ui_logo.offset_top = 96.0
	ui_logo.offset_bottom = 96.0 + ls.y
	var hw := ui_hint.size.x / 2.0
	ui_hint.anchor_left = 0.5
	ui_hint.anchor_right = 0.5
	ui_hint.anchor_top = 0.0
	ui_hint.anchor_bottom = 0.0
	ui_hint.offset_left = -hw
	ui_hint.offset_right = hw
	ui_hint.offset_top = 96.0 + ls.y + 30.0
	ui_hint.offset_bottom = 96.0 + ls.y + 56.0   # v7.4: 框高 22=>26

## 加载中文字体: 项目内子集化字体 (Godot 默认字体缺「远」等字形,
## 且 4.7 的 FontFile 无 load_font_data, 必须走 res:// 导入)
func _load_ui_font() -> void:
	var p := "res://assets/fonts/ui_font.ttf"
	if ResourceLoader.exists(p):
		var f := load(p) as Font
		if f != null:
			_ui_font = f
			return
	push_warning("UI 字体缺失: " + p)

func _center_panel() -> Control:
	var panel := Panel.new()
	panel.position = Vector2(120, 40)
	panel.size = Vector2(400, 280)
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.07, 0.06, 0.16, 0.9)
	style.border_color = Color(0.55, 0.6, 0.9)
	style.set_border_width_all(2)
	style.set_corner_radius_all(10)
	panel.add_theme_stylebox_override("panel", style)
	return panel

func _update_lives(v: int) -> void:
	# v5: 重建爱心节点 — 左上角第一行 (无文字标签, 无圆圈空槽)
	for h in _heart_nodes:
		if is_instance_valid(h):
			var par: Node = h.get_parent()
			if par:
				par.remove_child(h)
			h.free()
	_heart_nodes.clear()
	if _heart_tex == null or ui_hud == null:
		return
	for i in range(maxi(v, 0)):
		var h := TextureRect.new()
		h.texture = _heart_tex
		# 19×19 爱心 (v13: 与金币图标实际渲染尺寸一致满幅): 行 y=32 (金币底28+4), 间距 3px
		h.position = _hud_origin + Vector2(i * 22.0, 23.0)
		h.size = _heart_tex.get_size()
		h.stretch_mode = TextureRect.STRETCH_SCALE
		h.mouse_filter = Control.MOUSE_FILTER_IGNORE
		ui_hud.add_child(h)
		_heart_nodes.append(h)

func _show_menu() -> void:
	# 修复: 死亡后回菜单, 狐狸保持死亡静止姿势 => 重置玩家+清残留实体 (恢复初始菜单状态)
	_clear_entities()
	ui_menu.visible = true
	ui_hud.visible = false
	ui_gameover.visible = false
	ui_pause.visible = false
	# HUD 复位 (避免残留上一局的生命/分数)
	Game.lives = Game.START_LIVES
	_update_lives(Game.START_LIVES)
	_set_score(0)

func _on_game_started() -> void:
	ui_menu.visible = false
	ui_hud.visible = true
	ui_gameover.visible = false
	ui_pause.visible = false
	_clear_entities()
	spawner.reset_timers()    # v5 (审计修复): 复位生成计时器, 清上一局残留

func _on_game_over(final_score: int, best: int) -> void:
	# v5: 无信息面板 — 延迟弹出闪烁 GAME OVER logo (先看清阵亡动画)
	# 回菜单: 桌面 Esc / 手机点按屏幕; _go_t>1.0 锁定防阵亡动画期间误触跳过结算屏
	_go_t = 0.0
	var tw := get_tree().create_timer(0.7)
	tw.timeout.connect(func():
		if Game.state == Game.GameState.GAME_OVER:
			ui_gameover.visible = true
	)

func _clear_entities() -> void:
	for c in obstacles_root.get_children():
		c.queue_free()
	for c in coins_root.get_children():
		c.queue_free()
	for c in platforms_root.get_children():
		c.queue_free()
	if player:
		player.dead = false
		player._dead_landed = false
		player.position = Vector2(120, Player.GROUND_Y)
		player.vel_y = 0.0
		player.on_ground = true
		player.can_double_jump = true
		player.invincible = false
		player.inv_timer = 0.0
		player.stumbling = false
		player.stumble_timer = 0.0
		player.speed_factor = 1.0
		player.rolling = false
		player.roll_timer = 0.0
		player.roll_cooldown = 0.0
		player.current_platform = null
		player._coyote = 0.0
		player._jump_buffer = 0.0
		player._drop_through = 0.0
		player.slow_jump_timer = 0.0
		player._anim.modulate = Color(1, 1, 1)
		player._anim.play("run")
		player._update_hitbox()

func _start_game() -> void:
	Game.start_game()


# === 移动端触摸: 原始屏幕触摸事件 → 合成 jump 动作边 ===
# (iOS 真机上 InputEventScreenTouch 的动作匹配不可靠, 这里直接捕获)
# 按下 = jump press (菜单开局/一段跳/二段跳都走现有状态机);
# 松手 = jump release (JUMP_CUT 可变跳高)。首指按住期间忽略第二指。
var _touch_idx := -1
const HINT_BLINK_RATE := 1.2   # v7.6: 菜单/重启提示闪频统一 (慢于旧 go 1.7 / 菜单 2.2)


var _pause_last_ms := 0


func _on_pause_btn_input(event: InputEvent) -> void:
	if (event is InputEventScreenTouch and event.pressed) or \
			(event is InputEventMouseButton and event.pressed):
		# v7.2: 触摸会同时生成模拟鼠标事件 => 去抖防双切换 (点击无反应 bug 根因)
		var now := Time.get_ticks_msec()
		if now - _pause_last_ms < 150:
			return
		_pause_last_ms = now
		_toggle_pause()


func _toggle_pause() -> void:
	if Game.state != Game.GameState.PLAYING and Game.state != Game.GameState.PAUSED:
		return
	Game.toggle_pause()   # v7.3: tree.paused 引擎级冻结 (世界/障碍/平台全停); 原来只改 state 漏了它
	_pause_btn.texture = load("res://assets/ui/play_icon.png") \
		if Game.state == Game.GameState.PAUSED \
		else load("res://assets/ui/pause_icon.png")
	_apply_pause_visuals()


## 暂停视觉统一入口: 暗幕 (双端) + 文字面板 (仅桌面; 手机规格=无文字行)
func _apply_pause_visuals() -> void:
	var paused := Game.state == Game.GameState.PAUSED
	_pause_dim.visible = paused
	ui_pause.visible = paused and not Game.is_mobile()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		if event.pressed:
			if _touch_idx == -1:
				_touch_idx = event.index
				Input.action_press("jump")
		elif event.index == _touch_idx:
			_touch_idx = -1
			Input.action_release("jump")

# === 主循环 ===
var _shot_n := 0
var _meteor_timer := 1.6
var _moon: Sprite2D   # 月亮独立节点: 开局固定右上角, PLAYING 后随十字星平移

## 流星: 随机间隔生成, 斜线划过, 寿命结束自动回收。
func _world_vw() -> Vector2:
	var xform := get_viewport().get_canvas_transform()
	return get_viewport().get_visible_rect().size / xform.get_scale()


func _spawn_meteor() -> void:
	var xform := get_viewport().get_canvas_transform()
	var vw := get_viewport().get_visible_rect().size / xform.get_scale()   # 世界尺寸
	var m := Meteor.new()
	m.position = Vector2(randf_range(vw.x * 0.3, vw.x * 1.05),
		randf_range(8.0, 80.0))
	m._vel = Vector2(-randf_range(200.0, 300.0), randf_range(90.0, 150.0))
	background_root.add_child(m)
	background_root.move_child(m, 1)   # 天空之后、远山之前 => 山后划过

func _process(delta: float) -> void:
	# v7: 暂停按钮实时钉右上角 (每帧读屏幕尺寸 => 各机型绝对角位一致)
	if _pause_btn != null:
		var vp := get_viewport().get_visible_rect().size
		var inset := _corner_inset()   # v7.5: 圆角+刘海安全内缩 (与 HUD 共用), 不再固定边距
		_pause_btn.visible = (Game.state == Game.GameState.PLAYING
				or Game.state == Game.GameState.PAUSED)
		_pause_btn.position = Vector2(vp.x - inset.x - 24.0, inset.y)
	if OS.has_environment("FOX_SHOT"):
		_shot_n += 1
		if _shot_n == 30:
			_start_game()
		if _shot_n == int(OS.get_environment("FOX_SHOT_FRAME") if OS.has_environment("FOX_SHOT_FRAME") else "160"):
			get_viewport().get_texture().get_image().save_png(
				OS.get_environment("FOX_SHOT"))
			get_tree().quit()
	# 流星: 随机间隔 (v7.7: 暂停中不再新刷 => 避免冻在半空的流星堆积)
	if Game.state != Game.GameState.PAUSED:
		_meteor_timer -= delta
		if _meteor_timer <= 0.0:
			_meteor_timer = randf_range(5.0, 12.0)
			_spawn_meteor()
	# 月亮: 菜单/结算钉住; PLAYING 后以十字星速度的一半 (0.025x) 左移, 出左缘从右循环入屏
	if _moon != null and Game.state == Game.GameState.PLAYING:
		_moon.position.x -= Game.effective_speed * 0.025 * delta
		if _moon.position.x < -70.0:
			_moon.position.x = _world_vw().x + 60.0
	# 全局输入 (process_mode=ALWAYS, 暂停中也生效 => Esc 可暂停/恢复)
	if Input.is_action_just_pressed("pause"):
		if Game.state == Game.GameState.PLAYING or Game.state == Game.GameState.PAUSED:
			Game.toggle_pause()
			_apply_pause_visuals()
		elif Game.state == Game.GameState.GAME_OVER:
			Game.state = Game.GameState.MENU
			_show_menu()
	# v7.9.3: 安卓返回键 (ui_cancel) = 暂停/恢复 (与 iOS 暂停按钮同语义; iOS 无返回键不受影响)
	if Input.is_action_just_pressed("ui_cancel") and Game.is_mobile() \
			and (Game.state == Game.GameState.PLAYING
					or Game.state == Game.GameState.PAUSED):
		_toggle_pause()
	if Input.is_action_just_pressed("restart") and Game.state == Game.GameState.GAME_OVER:
		_start_game()
	# 点按屏幕回主界面 (手机主路径; 桌面空格同样生效) — _go_t>1.0 防误触
	if Input.is_action_just_pressed("jump") and Game.state == Game.GameState.GAME_OVER and _go_t > 1.0:
		Game.state = Game.GameState.MENU
		_show_menu()
	if Input.is_action_just_pressed("jump") and Game.state == Game.GameState.MENU:
		_start_game()

	# 菜单提示呼吸闪烁
	if Game.state == Game.GameState.MENU and ui_hint != null:
		_hint_t += delta
		ui_hint.modulate.a = 0.3 + 0.7 * absf(sin(_hint_t * HINT_BLINK_RATE))

	# GAME OVER logo 闪烁 (v5: 结算只有闪烁 logo; Esc 回菜单)
	if Game.state == Game.GameState.GAME_OVER and ui_go_logo != null:
		_go_t += delta
		ui_go_logo.modulate.a = 1.0    # v6: GAME OVER 不再闪动
		if _go_hint != null:
			_go_hint.modulate.a = 0.15 + 0.85 * absf(sin(_go_t * HINT_BLINK_RATE))   # v7.6: 统一闪频

	if Game.state == Game.GameState.PAUSED:
		return    # 世界冻结: 不推进速度/距离

	if Game.state == Game.GameState.GAME_OVER:
		# 死后: 世界 (背景/障碍/平台) 急停至 0 — 回到主界面才恢复环境滚动
		Game.effective_speed = move_toward(Game.effective_speed, 0.0, delta * 300.0)
		return
	if Game.state != Game.GameState.PLAYING:
		# 主界面: 背景以环境速度滚动
		Game.effective_speed = move_toward(Game.effective_speed, MENU_SPEED, delta * 80.0)
		return

	# 难度提速
	var progress := clampf(Game.distance / RAMP_DISTANCE, 0.0, 1.0)
	Game.world_speed = lerpf(SPEED_BASE, SPEED_MAX, progress)
	# 实际速度 (含撞击减速)
	var sf := player.speed_factor if (player and not player.dead) else 1.0
	Game.effective_speed = Game.world_speed * sf
	# 距离 & 分数
	Game.distance += Game.effective_speed * delta / PPM
	Game.sync_score()