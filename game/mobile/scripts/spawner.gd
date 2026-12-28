extends Node2D
class_name Spawner
## 障碍 & 金币 & 平台生成器: 在右侧生成, 随难度提升缩短间隔。
## 生成规则保证可解性: 障碍间距按速度换算 >= 0.5s 反应时间。
## 平台 (马里奥式浮空冰砖): 低空/高空两层, 平台上可刷障碍与金币。

const GROUND_Y: float = 293.0
## 刷新 x: 屏幕右缘 + 48px 余量 — 动态读取实际视口宽度 (适配各款全面屏)
func _edge_x() -> float:
	return get_viewport().get_visible_rect().size.x + 48.0
# 三层平台高度 (顶面 y): v5 一层抬高 225=>215 (离地 85px); 层间差 60/65px, 单跳(134px)可达
# 平台高度 = 相对地面的距离 (地面改变自动跟随)
const PLAT_LOW_OFF: float = 85.0      # 一层: 地面上方 85px (平台下留起跳净空躲障碍)
const PLAT_MID_OFF: float = 145.0     # 二层: 一层上方 60px
const PLAT_HIGH_OFF: float = 200.0    # 三层: 二层上方 55px (350m 后解锁)
func plat_low() -> float:
	return GROUND_Y - PLAT_LOW_OFF
func plat_mid() -> float:
	return GROUND_Y - PLAT_MID_OFF
func plat_high() -> float:
	return GROUND_Y - PLAT_HIGH_OFF

# 障碍高度表 (原生 px) — v5: 精简为 4 种 (雪人放大 44, 雪球圆形 28)
const OBSTACLE_H := {
	"rock": 22, "rock_hat": 22, "icespike": 28, "icespike_cluster": 28, "snowman": 44, "snowball": 28,
}

# v7: 平台六种固定长度 (块数) — 游戏里只出现这六种 (一体手绘式贴图)
const PLATFORM_LENS := [4, 6, 8, 10, 12, 14]
const STAIR_LENS := [4, 6, 8]               # 阶梯阵型用短平台

# 滚动雪球: 解锁距离与生成间隔 (从屏幕右侧滚入, 快于世界速度)
const SNOWBALL_FROM: float = 60.0

var _obstacles_root: Node2D
var _coins_root: Node2D
var _platforms_root: Node2D
var _spawn_timer: float = 1.2
var _coin_timer: float = 2.5
var _platform_timer: float = 2.2
var _snowball_timer: float = 4.0

## v5 (审计修复): 重开复位 — main 收到 game_started 时调用;
##    避免上一局残留计时器导致新一局首波障碍/金币/平台/雪球时机异常。
func reset_timers() -> void:
	_spawn_timer = 1.2
	_coin_timer = 2.5
	_platform_timer = 2.2
	_snowball_timer = 4.0

func setup(obstacles_root: Node2D, coins_root: Node2D, platforms_root: Node2D) -> void:
	_obstacles_root = obstacles_root
	_coins_root = coins_root
	_platforms_root = platforms_root

func _process(delta: float) -> void:
	if Game.state != Game.GameState.PLAYING:
		return
	var difficulty := clampf(Game.distance / 1200.0, 0.0, 1.0)

	_spawn_timer -= delta
	if _spawn_timer <= 0.0:
		_spawn_obstacle(difficulty)
		# v13: 间隔整体拉长 (刷新频率降低); 随机幅度保持
		var base := lerpf(2.05, 1.2, difficulty)
		_spawn_timer = maxf(base, 0.5) * randf_range(0.72, 1.5)

	# 滚动雪球: 60m 后周期性从屏幕右侧滚入 (比世界速度更快 => 需把握时机跳越)
	# v13: 间隔拉长 => 频率低于雪人 (顺序: 石头>冰锥≈雪人>雪球)
	if Game.distance > SNOWBALL_FROM:
		_snowball_timer -= delta
		if _snowball_timer <= 0.0:
			_spawn_rolling_snowball()
			_snowball_timer = randf_range(6.0, 10.5)

	_coin_timer -= delta
	if _coin_timer <= 0.0:
		_spawn_coin_arc()
		# v20: 金币整体再降频
		_coin_timer = randf_range(6.5, 10.0)

	_platform_timer -= delta
	if _platform_timer <= 0.0:
		_spawn_platform()
		_platform_timer = randf_range(1.6, 3.2)    # v4: 3.0-5.5 => 更频繁

func _spawn_obstacle(difficulty: float) -> void:
	# v13: 加权选取 — 石头(36%) > 冰锥(32%) ≈ 雪人(32%)
	# v5: 25% 概率障碍组合 (120m 后) — 两个可跳间距的障碍, 节奏变化更多
	if Game.distance > 120.0 and randf() < 0.25:
		var t1: String = _pick_ground_type()
		var t2: String = _pick_ground_type()
		_make_obstacle(t1, _edge_x(), GROUND_Y)
		_make_obstacle(t2, _edge_x() + randf_range(95.0, 150.0), GROUND_Y)
	else:
		var type: String = _pick_ground_type()
		_make_obstacle(type, _edge_x(), GROUND_Y)
		# v20: 55% 概率在障碍上方生成金币弧线 (整体降频)
		if randf() < 0.55:
			_spawn_coin_over_obstacle(_edge_x(), OBSTACLE_H[type])

## v13: 加权障碍类型 — 石头刷新略多于冰锥, 冰锥≈雪人
## v3: 石头双变体各50% — rock (飘雪点缀) / rock_hat (白雪小帽子)
## v5: 雪人 32%=>16% 砍半, 腾出份额按比例给石头/冰锥 (44/40/16)
func _rock_variant() -> String:
	return "rock" if randf() < 0.5 else "rock_hat"

## v4: 冰锥双变体各50% — icespike (A 刻面水晶) / icespike_cluster (B 晶簇)
func _icespike_variant() -> String:
	return "icespike" if randf() < 0.5 else "icespike_cluster"

func _pick_ground_type() -> String:
	var r := randf()
	if r < 0.44:
		return _rock_variant()
	elif r < 0.84:
		return _icespike_variant()
	return "snowman"

## v19: 金币抛物线跨过障碍 — 紧凑低矮版: 窄跨度 (96px), 峰顶仅高出障碍顶 22px
## (贴近头顶); 等弧长采样 => 相邻金币间距全程一致。只在障碍生成时概率出现。
func _spawn_coin_over_obstacle(x: float, h: int) -> void:
	var x0 := x - 48.0
	var x1 := x + 48.0
	var y_base := GROUND_Y - 24.0                    # 两端: 跑动即可吃到的高度
	var apex_y := (GROUND_Y - float(h)) - 22.0       # 峰顶: 障碍头顶上方 22px
	var arc_h := y_base - apex_y
	# 密采样抛物线 + 累计弧长
	var samples := 240
	var pts: Array = []
	var cum: Array = [0.0]
	var total := 0.0
	var prev := Vector2.ZERO
	for i in range(samples + 1):
		var t := float(i) / float(samples)
		var p := Vector2(lerpf(x0, x1, t), y_base - arc_h * (1.0 - (2.0 * t - 1.0) ** 2))
		if i > 0:
			total += prev.distance_to(p)
		pts.append(p)
		cum.append(total)
		prev = p
	# v21: 整组范围与已有金币重叠 => 整组跳过 (不再逐枚剔除)
	if not _coin_zone_free(x - 48.0, x + 48.0, apex_y, y_base):
		return
	# 金币数按弧长定 (间距 ~26px, 全程一致)
	var n := clampi(int(total / 26.0) + 1, 3, 7)
	for k in range(n):
		var target := total * float(k) / float(n - 1)
		var idx := 0
		while idx < samples and cum[idx] < target:
			idx += 1
		var p: Vector2 = pts[clampi(idx, 0, samples)]
		_make_coin(p.x, p.y)

## 滚动雪球: 从屏幕右侧外生成, 速度 = 世界速度 + 130~210 => 比场景冲得更猛。
## 8 帧滚动动画由 obstacle.gd 按行进距离选帧 (无滑动滚动); 碰撞盒略小于球体。
func _spawn_rolling_snowball() -> void:
	var obs := Obstacle.new()
	obs.obstacle_type = "snowball"
	var texts: Array = []
	for i in range(8):
		texts.append(load("res://assets/obstacles/snowball_roll_%d.png" % i))
	var spr := Sprite2D.new()
	spr.texture = texts[0]
	obs.add_child(spr)
	obs.set_roll_sprite(spr, texts, 13.0)
	var col := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(20, 20)
	col.shape = rect
	obs.add_child(col)
	obs.position = Vector2(_edge_x() + 72.0, GROUND_Y - 14.0)   # 球心=地面-半径; 生成点=右屏缘外120 (动态视口)
	obs._speed_override = Game.world_speed + randf_range(130.0, 210.0)   # v6: 基准=世界速度 — 玩家减速/雪人碰触不再影响雪球初速
	_obstacles_root.add_child(obs)

## 生成浮空平台: 5-12 块宽, 三层高度随机; 250m 后 30% 概率生成阶梯阵型。
## 平台上可刷障碍(长平台)与金币线。
func _spawn_platform() -> void:
	# 上一批平台还没远离生成点 => 跳过 (避免重叠堆叠)
	var rightmost := -1e9
	for n in _platforms_root.get_children():
		var pl := n as Platform
		if pl != null:
			rightmost = maxf(rightmost, pl.get_right())
	if rightmost > _edge_x() - 110.0:
		return
	if Game.distance > 250.0 and randf() < 0.30:
		_spawn_staircase()
		return
	_place_platform(PLATFORM_LENS.pick_random(), _pick_tier(), _edge_x())

## 阶梯阵型: 2-3 块平台逐层升高、水平错开, 玩法为连续跳层攀爬
func _spawn_staircase() -> void:
	var max_tier := 2 if Game.distance > 350.0 else 1
	var start_tier := randi_range(0, maxi(0, max_tier - 1))
	var n := randi_range(2, 3)
	var x := _edge_x()
	var placed := 0
	for i in range(n):
		var tier := start_tier + i
		if tier > max_tier:
			break
		var blocks: int = STAIR_LENS.pick_random()
		_place_platform(blocks, _tier_y(tier), x)
		placed += 1
		x += blocks * 16.0 + randf_range(70.0, 130.0)

func _pick_tier() -> float:
	var r := randf()
	if Game.distance > 350.0 and r < 0.20:
		return plat_high()
	elif r < 0.55:
		return plat_mid()
	return plat_low()

func _tier_y(tier: int) -> float:
	match tier:
		0: return plat_low()
		1: return plat_mid()
		_: return plat_high()

func _place_platform(blocks: int, top: float, x: float) -> void:
	var plat := Platform.new()
	plat.block_count = blocks
	plat.top_y = top
	plat.position = Vector2(x, 0.0)
	_platforms_root.add_child(plat)
	# 长平台上刷障碍 (居中随机, 保证不悬出砖边) — v13: 概率略降
	if blocks >= 6 and randf() < 0.38:
		var r2 := randf()    # v5: 雪人 1/3=>1/6 砍半; 石头/冰锥各 5/12
		var type: String = "rock" if r2 < 5.0 / 12.0 else (
			"icespike" if r2 < 10.0 / 12.0 else "snowman")
		if type == "rock":
			type = _rock_variant()      # v3: 石头双变体各50%
		if type == "icespike":
			type = _icespike_variant()  # v4: 冰锥双变体各50%
		var tex: Texture2D = load("res://assets/obstacles/%s.png" % type)
		var ow := float(tex.get_width())
		var lo := ow / 2.0 + 6.0
		var hi := float(blocks * 16) - ow / 2.0 - 6.0
		if hi > lo:
			_make_obstacle(type, x + randf_range(lo, hi), top + plat.STAND_OFFSET)
	# v20: 平台金币 — 28% 平铺线 (行走可吃高度)。地->台抛物线已移除。
	if randf() < 0.28:
		var n_c := mini(blocks - 1, 5)
		# v21: 整线范围与已有金币重叠 => 整线跳过
		if _coin_zone_free(x + 11.0, x + 37.0 + float(n_c - 1) * 26.0,
				top - 31.0, top - 5.0):
			for i in range(n_c):
				_make_coin(x + 24.0 + i * 26.0, top - 18.0)

func _make_obstacle(type: String, x: float, bottom_y: float) -> void:
	var h: int = OBSTACLE_H[type]
	var tex: Texture2D = load("res://assets/obstacles/%s.png" % type)
	var obs := Obstacle.new()
	obs.obstacle_type = type
	var spr := Sprite2D.new()
	spr.texture = tex
	obs.add_child(spr)
	var col := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	var w := float(tex.get_width())
	rect.size = Vector2(w - 6, h - 6)     # 碰撞盒略小于贴图 (擦边宽容)
	col.shape = rect
	obs.add_child(col)
	obs.position = Vector2(x, bottom_y - h / 2.0)
	_obstacles_root.add_child(obs)

## v14: 周期性金币 = 地面平铺一排 (跑动可吃)。
## 抛物线只挂在障碍/平台生成上出现, 空中不再有无主的浮动弧线。
## 附近有地面障碍时跳过 (避免金币嵌进障碍体)。
func _spawn_coin_arc() -> void:
	var n := 5
	var y := GROUND_Y - 20.0
	var x_start := _edge_x() + 20.0
	var row_c := x_start + float(n - 1) * 13.0
	for obs in _obstacles_root.get_children():
		var o := obs as Obstacle
		if o != null and o.position.y > 260.0 \
				and absf(o.position.x - row_c) < 100.0:
			return
	# v21: 整排范围与已有金币重叠 => 整排跳过
	if not _coin_zone_free(x_start - 13.0, x_start + float(n - 1) * 26.0 + 13.0,
			y - 13.0, y + 13.0):
		return
	for i in range(n):
		_make_coin(x_start + i * 26.0, y)

## v21: 金币堆范围判重 — 候选金币组范围 (横向外扩36px/纵向40px, 活跃区x>300)
## 内已有金币 => 返回 false, 调用方整组跳过。
## 避免两组金币交叠时逐枚剔除导致"部分消失"的残缺形态。
func _coin_zone_free(x0: float, x1: float, y0: float, y1: float) -> bool:
	for c in _coins_root.get_children():
		if c.position.x > 300.0 \
				and c.position.x > x0 - 36.0 and c.position.x < x1 + 36.0 \
				and c.position.y > y0 - 40.0 and c.position.y < y1 + 40.0:
			return false
	return true

func _make_coin(x: float, y: float) -> void:
	var coin := Coin.new()
	var spr := Sprite2D.new()
	spr.texture = load("res://assets/fx/coin.png")
	coin.add_child(spr)
	var col := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(16, 16)
	col.shape = rect
	coin.add_child(col)
	coin.position = Vector2(x, y)
	_coins_root.add_child(coin)