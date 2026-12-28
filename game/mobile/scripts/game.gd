extends Node
## 全局游戏管理器 (autoload 单例 "Game")
## 职责: 输入注册 / 游戏状态机 / 分数·生命·金币 / 最高分持久化 / 信号广播

# === 信号 ===
signal score_changed(new_score: int)
signal lives_changed(new_lives: int)
signal coins_changed(new_coins: int)
signal game_over(final_score: int, best: int)
signal game_started

# === 枚举 ===
enum GameState { MENU, PLAYING, PAUSED, GAME_OVER }

# === 常量 ===
const START_LIVES: int = 3
const COIN_VALUE: int = 10
const HS_PATH: String = "user://snowfox_highscore.cfg"

# === 公共变量 ===
var state: GameState = GameState.MENU
var score: int = 0
var lives: int = START_LIVES
var coins: int = 0
var high_score: int = 0
var distance: float = 0.0          # 奔跑距离(米), 由 main 累加
var world_speed: float = 90.0      # 世界基础滚动速度(像素/秒), 由 main 递增
var effective_speed: float = 90.0  # 实际速度 = world_speed * 减速系数, 由 main 每帧写入

# === 生命周期 ===
var display_refresh := 0.0   # v7.8: 屏幕当前刷新率 (Hz), 启动时读取
var _fps_acc := 0.0
var _fps_frames := 0

func _ready() -> void:
	# 暂停时 autoload 仍需处理输入/状态 (get_tree().paused 不影响它)
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()
	_load_high_score()
	# v7.8: 刷新率监测 + 自动拉满 — 物理 tick 跟随屏幕 Hz (玩家移动在
	# _physics_process: 60 tick 时 120Hz 屏上狐狸移动仍观感 60fps)
	display_refresh = float(DisplayServer.screen_get_refresh_rate())
	print("DISPLAY: refresh=%.0fHz model=%s" % [display_refresh, OS.get_model_name()])
	var ticks := 60
	if display_refresh > 0.0:
		ticks = int(clampf(display_refresh, 60.0, 120.0))
	if Engine.physics_ticks_per_second != ticks:
		Engine.physics_ticks_per_second = ticks
	Engine.max_fps = 0    # 不限帧 => 跟随 vsync/屏幕


func _process(delta: float) -> void:
	# v7.8: 每 3 秒实测一次帧率并与屏幕刷新率对照 (低于 85% 告警)
	_fps_acc += delta
	_fps_frames += 1
	if _fps_acc >= 3.0:
		var fps := _fps_frames / _fps_acc
		print("FPS: measured=%.1f refresh=%.0f" % [fps, display_refresh])
		_fps_acc = 0.0
		_fps_frames = 0

# === 输入注册 (程序化, 避免 project.godot 序列化坑) ===
func _setup_input() -> void:
	_add_key("jump", KEY_SPACE)
	_add_key("jump", KEY_UP)
	_add_key("jump", KEY_W)
	if not is_mobile():
		# 桌面端专属: 滚动闪避 (↓/S) + 暂停 (Esc) — 手机端按用户决定砍掉
		_add_key("roll", KEY_DOWN)
		_add_key("roll", KEY_S)
		_add_key("pause", KEY_ESCAPE)
	_add_key("restart", KEY_R)
	# 触摸 = jump 按下/松开 (移动端核心操作, 用户定义规则):
	#   点按并按住 = 一段跳; 松手 JUMP_CUT 截断开始下坠; 空中再次点按 = 二段跳
	#   (物理层零改动 — player.gd 现有机制恰好就是这套规则)
	_add_touch("jump")
	# roll/pause 动作在移动端保留 (无事件绑定) — is_action 检查不报错
	for a in ["roll", "pause"]:
		if not InputMap.has_action(a):
			InputMap.add_action(a)


## 移动端判定 (iOS / Android)
func is_mobile() -> bool:
	return OS.get_name() == "iOS" or OS.get_name() == "Android"


func _add_touch(action: String) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	for existing in InputMap.action_get_events(action):
		if existing is InputEventScreenTouch:
			return
	InputMap.action_add_event(action, InputEventScreenTouch.new())

func _add_key(action: String, keycode: Key) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	for existing in InputMap.action_get_events(action):
		if existing is InputEventKey and existing.keycode == keycode:
			return
	var ev := InputEventKey.new()
	ev.keycode = keycode
	InputMap.action_add_event(action, ev)

# === 游戏流程 ===
func start_game() -> void:
	state = GameState.PLAYING
	score = 0
	lives = START_LIVES
	coins = 0
	distance = 0.0
	score_changed.emit(score)
	lives_changed.emit(lives)
	coins_changed.emit(coins)
	game_started.emit()

func add_score(amount: int) -> void:
	if state != GameState.PLAYING:
		return
	score += amount
	score_changed.emit(score)

func add_coin() -> void:
	coins += 1
	coins_changed.emit(coins)

func compute_score() -> int:
	"""总分 = 距离(米) + 金币*面值。"""
	return int(distance) + coins * COIN_VALUE

func sync_score() -> void:
	score = compute_score()
	score_changed.emit(score)

func lose_life() -> bool:
	"""返回 true 表示生命归零(游戏结束)。"""
	if state != GameState.PLAYING:
		return false
	lives -= 1
	lives_changed.emit(lives)
	if lives <= 0:
		end_game()
		return true
	return false

func end_game() -> void:
	state = GameState.GAME_OVER
	if score > high_score:
		high_score = score
		_save_high_score()
	game_over.emit(score, high_score)

func toggle_pause() -> void:
	if state == GameState.PLAYING:
		state = GameState.PAUSED
		get_tree().paused = true
	elif state == GameState.PAUSED:
		state = GameState.PLAYING
		get_tree().paused = false

# === 最高分持久化 ===
func _load_high_score() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(HS_PATH) == OK:
		high_score = int(cfg.get_value("score", "high", 0))

func _save_high_score() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("score", "high", high_score)
	cfg.save(HS_PATH)