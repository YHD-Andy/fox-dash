extends Area2D
class_name Obstacle
## 障碍物: 向左滚动, 出屏回收。speed 从 Game.world_speed 读取 (含撞击减速)。
## 滚动雪球 (v5): set_roll_sprite 后按行进距离选帧 => 无滑动滚动动画。

var obstacle_type: String = "rock"
var _speed_override: float = 0.0     # >0 时使用 (特效障碍等)
var _roll_spr: Sprite2D = null       # 滚动动画精灵 (雪球)
var _roll_texts: Array = []          # 动画帧纹理
var _roll_radius: float = 13.0       # 滚动半径 (px) => 角速度 = v/r
var _roll_angle: float = 0.0
var _puff_timer: float = 0.0         # 扬雪节拍 (雪球)
var _puff_tex: Array = []            # 小雪云纹理 (懒加载)

func set_roll_sprite(spr: Sprite2D, texts: Array, radius: float) -> void:
	_roll_spr = spr
	_roll_texts = texts
	_roll_radius = maxf(radius, 1.0)

func _ready() -> void:
	add_to_group("obstacle")
	collision_layer = 2               # 障碍层: 被玩家 hitbox (mask=6) 检测
	collision_mask = 1                # 检测玩家(layer=1)
	z_index = 5

func _process(delta: float) -> void:
	# v5 (审计修复): 雪球超速仅 PLAYING 生效 — GAME_OVER 世界急停时
	# 雪球随 effective_speed 同步刹停 (原来会无视急停继续滚出屏)。
	var spd: float = Game.effective_speed
	if _speed_override != 0.0 and Game.state == Game.GameState.PLAYING:
		spd = _speed_override
	position.x -= spd * delta
	if position.x < -80.0:
		queue_free()
	# 滚动动画: 角度增量 = 行进距离/半径 (无滑动) => 帧率随速度同步
	if _roll_spr != null and _roll_texts.size() > 1:
		_roll_angle += (spd * delta) / _roll_radius
		var n: int = _roll_texts.size()
		var idx: int = int(fmod(_roll_angle, TAU) / TAU * n) % n
		if idx < 0:
			idx += n
		_roll_spr.texture = _roll_texts[idx]
	# 雪球扬雪 v1: 接地接触点周期性抛出小雪云 (世界空间独立精灵)
	if obstacle_type == "snowball":
		_snow_puff_tick(delta)


## 扬雪发射 v3: 每 0.013-0.020s 一枚 (~60枚/秒, v2的2倍密度),
## 短寿命+高重力 => 拖尾短; 颗粒更大 => 浓密雪雾。
func _snow_puff_tick(delta: float) -> void:
	if position.x > get_viewport().get_visible_rect().size.x + 20.0:   # 屏外不喷 (入屏前静默; 随视口宽动态)
		return
	if _puff_tex.is_empty():
		for i in range(3):
			_puff_tex.append(load("res://assets/fx/snow_puff_%d.png" % i))
	_puff_timer -= delta
	if _puff_timer > 0.0:
		return
	_puff_timer = randf_range(0.013, 0.020)
	var puff := SnowPuff.new()
	puff.texture = _puff_tex.pick_random()
	puff.position = Vector2(position.x + randf_range(-8.0, 4.0),
			position.y + 12.0)                       # 球底接触点
	puff.setup(Vector2(randf_range(15.0, 55.0),     # 向后 (+x) 减弱
			randf_range(-85.0, -35.0)),            # 向上: 低抛道
			randf_range(0.20, 0.30))               # 短寿命 => 拖尾短
	get_parent().add_child(puff)