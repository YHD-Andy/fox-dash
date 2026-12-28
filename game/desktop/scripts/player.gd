extends Node2D
class_name Player
## 雪狐主角: 固定 x, 手动重力物理。
## 手感: 上升慢重力(飘) + 下落终端速封顶 + 松键截断(可变跳跃高度) + 土狼时间 + 跳跃缓冲。
## 平台: 单向冰砖平台 — 下跳穿/落上顶面/随平台移动/平台上按↓下穿。
## 碰撞: Area2D 碰撞盒; 障碍按类型结算 — 雪人削跳高 / 石头顶可踩踏弹跳 / 其余扣血。

# === 信号 ===
signal hit_landed
signal player_hit
signal snowman_hit(pos: Vector2)

# === 常量 ===
const GRAVITY_RISE: float = 640.0     # 上升重力 (较轻 => 跳跃飘顺)
const GRAVITY_FALL: float = 800.0     # 下落重力
const MAX_FALL: float = 440.0         # 终端下落速度 (防止"落得太快")
const JUMP_VEL: float = -420.0        # 起跳速度 ( apex ≈ 138px )
const DOUBLE_JUMP_VEL: float = -360.0
const JUMP_CUT: float = 0.45          # 松键时上升速度截断系数
const COYOTE_TIME: float = 0.1        # 土狼时间: 离开边缘后仍可起跳
const JUMP_BUFFER: float = 0.12       # 跳跃缓冲: 落地前按键自动起跳
const GROUND_Y: float = 293.0         # 脚底=抹平雪顶 (像素级直线)
const ROLL_DURATION: float = 0.5
const ROLL_COOLDOWN: float = 0.3
const INVINCIBLE_TIME: float = 1.5
const STUMBLE_TIME: float = 0.8
const STUMBLE_SPEED_FACTOR: float = 0.4
const BODY_HALF_W: float = 9.0        # 身体半宽 (平台搭接判定)
const BODY_HEIGHT: float = 26.0       # 身体高度 (撞板底判定)
const BUMP_PUSH: float = 70.0         # 撞上平台底部后的下弹速度
const SLOW_JUMP_TIME: float = 4.0     # 雪人碰触: 跳高减弱持续 (秒), 不扣生命
const SLOW_JUMP_SCALE: float = 0.75   # 起跳速度系数 (apex 134px => ~75px, 水平速度不变)
const STOMP_BOUNCE_VEL: float = -170.0  # v5: 石头顶部踩踏弹跳速度 (apex ~18px 小弹一下)
const STOMP_TOL_TOP: float = 4.0        # v5: 踩踏判定 — 脚底高于石顶的容差
const STOMP_TOL_BOT: float = 12.0       # v5: 踩踏判定 — 脚底低于石顶的容差

# === 节点 ===
var _anim: AnimatedSprite2D
var _hitbox: Area2D
var _hit_shape: CollisionShape2D
var _shadow: Sprite2D

# === 状态 ===
var vel_y: float = 0.0
var on_ground: bool = true
var can_double_jump: bool = true
var rolling: bool = false
var roll_timer: float = 0.0
var roll_cooldown: float = 0.0
var invincible: bool = false
var inv_timer: float = 0.0
var stumbling: bool = false
var stumble_timer: float = 0.0
var slow_jump_timer: float = 0.0      # 雪人减益: >0 时跳跃高度 × SLOW_JUMP_SCALE
var speed_factor: float = 1.0          # 被撞后减速 (由 main 读取用于世界滚动)
var dead: bool = false
var _dead_landed: bool = false       # 死后是否已落地 (趴姿静止)
# 平台状态
var current_platform: Platform = null
var _coyote: float = 0.0
var _jump_buffer: float = 0.0
var _drop_through: float = 0.0
var _dust_timer := 0.0   # v7.8: 跑尘节拍 (地面/平台行走时扬起淡雪尘)

# 碰撞盒尺寸 (正常 / 翻滚)
const HITBOX_NORMAL := Rect2(-14, -26, 24, 26)   # 相对脚底
const HITBOX_ROLL := Rect2(-14, -13, 24, 13)

func _ready() -> void:
	position = Vector2(120, GROUND_Y)
	_build_nodes()
	_setup_animation()
	_update_hitbox()
	_anim.play("run")

func _build_nodes() -> void:
	# 脚下阴影
	_shadow = Sprite2D.new()
	var shadow_tex := _make_shadow_texture()
	_shadow.texture = shadow_tex
	_shadow.position = Vector2(2, 2)
	_shadow.modulate = Color(0.18, 0.2, 0.35, 0.55)
	add_child(_shadow)
	# 动画精灵
	_anim = AnimatedSprite2D.new()
	_anim.offset = Vector2(0, -14)      # 脚底对齐节点位置 (精灵脚在 y~30)
	_anim.z_index = 10
	add_child(_anim)
	# 碰撞盒 (Area2D)
	_hitbox = Area2D.new()
	_hit_shape = CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	_hit_shape.shape = rect
	_hitbox.add_child(_hit_shape)
	_hitbox.area_entered.connect(_on_area_entered)
	add_child(_hitbox)
	_hitbox.collision_layer = 1
	_hitbox.collision_mask = 6          # 检测障碍层(2) + 金币层(4)
	_hitbox.z_index = 10
	# 阴影用单独 layer 避免干扰
	_shadow.z_index = 9

func _make_shadow_texture() -> ImageTexture:
	var img := Image.create(28, 8, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	for y in range(8):
		for x in range(28):
			# 椭圆淡出
			var dx := (x - 14) / 14.0
			var dy := (y - 4) / 4.0
			var d := dx * dx + dy * dy
			if d <= 1.0:
				img.set_pixel(x, y, Color(1, 1, 1, (1.0 - d) * 0.9))
	return ImageTexture.create_from_image(img)

func _setup_animation() -> void:
	var frames := SpriteFrames.new()
	_add_anim(frames, "run", ["fox_run0", "fox_run1", "fox_run2", "fox_run3"], 12.0, true)
	_add_anim(frames, "jump", ["fox_jump"], 1.0, false)
	_add_anim(frames, "fall", ["fox_fall"], 1.0, false)
	_add_anim(frames, "roll", ["fox_roll0", "fox_roll1"], 10.0, true)
	_add_anim(frames, "idle", ["fox_idle0", "fox_idle1"], 3.0, true)
	_add_anim(frames, "hit", ["fox_hit"], 1.0, false)
	_add_anim(frames, "dead", ["fox_dead"], 1.0, false)
	_anim.sprite_frames = frames

func _add_anim(frames: SpriteFrames, name: String, tex_names: Array, fps: float, loop: bool) -> void:
	frames.add_animation(name)
	for tn in tex_names:
		var tex: Texture2D = load("res://assets/fox/%s.png" % tn)
		var atlas := AtlasTexture.new()
		atlas.atlas = tex
		frames.add_frame(name, atlas)
	frames.set_animation_speed(name, fps)
	frames.set_animation_loop(name, loop)

func _physics_process(delta: float) -> void:
	if dead:
		# 死后: 不再冻结 — 受重力下落, 落地(地面或平台)后呈趴姿静止
		if not _dead_landed:
			var prev_y := position.y
			vel_y = minf(vel_y + GRAVITY_FALL * delta, MAX_FALL)
			position.y += vel_y * delta
			var landed := false
			if position.y >= GROUND_Y:
				position.y = GROUND_Y
				landed = true
			elif vel_y >= 0.0:
				for node in get_tree().get_nodes_in_group("platform"):
					var plat := node as Platform
					if plat == null:
						continue
					if prev_y <= plat.stand_y + 2.0 and position.y >= plat.stand_y:
						if position.x + BODY_HALF_W > plat.get_left() and position.x - BODY_HALF_W < plat.get_right():
							position.y = plat.stand_y
							landed = true
							break
			if landed:
				_dead_landed = true
				on_ground = true
				vel_y = 0.0
				_anim.play("dead")       # 趴姿阵亡帧
		if _shadow:
			_shadow.position = Vector2(2, GROUND_Y - position.y)
		return
	if Game.state == Game.GameState.MENU:
		return    # 菜单阶段不处理物理与输入
	# --- 计时器 ---
	if roll_cooldown > 0:
		roll_cooldown -= delta
	if _drop_through > 0:
		_drop_through -= delta
	if invincible:
		inv_timer -= delta
		_anim.modulate.a = 0.4 if fmod(inv_timer, 0.2) < 0.1 else 1.0
		if inv_timer <= 0:
			invincible = false
			_anim.modulate.a = 1.0
	if stumbling:
		stumble_timer -= delta
		if stumble_timer <= 0:
			stumbling = false
			speed_factor = 1.0
	if slow_jump_timer > 0.0:
		slow_jump_timer -= delta
		if slow_jump_timer <= 0.0:
			_anim.modulate = Color(1, 1, 1)    # 恢复雪白 (冰冻蓝褪去)

	# --- 土狼时间 & 跳跃缓冲 ---
	_jump_buffer -= delta
	if on_ground:
		_coyote = COYOTE_TIME
	else:
		_coyote -= delta

	# --- 平台跟随: 站在平台上时贴合顶面; 平台滑出脚下则下落 ---
	if on_ground and current_platform != null:
		if not is_instance_valid(current_platform):
			current_platform = null
			on_ground = false
		else:
			position.y = current_platform.stand_y
			var pl := current_platform.get_left()
			var pr := current_platform.get_right()
			if position.x + BODY_HALF_W < pl or position.x - BODY_HALF_W > pr:
				current_platform = null
				on_ground = false
				vel_y = 0.0
				_coyote = COYOTE_TIME      # 滑出边缘的宽限

	# --- 重力 & 落地 ---
	if not on_ground:
		var prev_y := position.y
		var g := GRAVITY_RISE if vel_y < 0.0 else GRAVITY_FALL
		vel_y = minf(vel_y + g * delta, MAX_FALL)
		position.y += vel_y * delta
		if vel_y < 0.0:
			_try_platform_bump(prev_y)     # 实体板底: 跳跃撞头弹回
		if vel_y >= 0.0 and _drop_through <= 0.0:
			_try_platform_land(prev_y)     # 平台顶面: 仅下落时可落上
		if not on_ground and position.y >= GROUND_Y:
			position.y = GROUND_Y
			vel_y = 0.0
			_land()

	# --- 输入: 跳跃 (带缓冲) ---
	if Input.is_action_just_pressed("jump"):
		_jump_buffer = JUMP_BUFFER
	if _jump_buffer > 0.0 and not rolling:
		if on_ground or _coyote > 0.0:
			vel_y = JUMP_VEL * _jump_scale()
			on_ground = false
			current_platform = null
			_coyote = 0.0
			_jump_buffer = 0.0
			_play_jump()
		elif can_double_jump:
			vel_y = DOUBLE_JUMP_VEL * _jump_scale()
			can_double_jump = false
			_jump_buffer = 0.0
			_play_jump()
	# 可变跳跃高度: 提前松键 => 截断上升速度
	if Input.is_action_just_released("jump") and vel_y < 0.0:
		vel_y *= JUMP_CUT

	# --- 输入: 翻滚 / 平台下穿 ---
	if Input.is_action_just_pressed("roll"):
		if on_ground and current_platform != null and not rolling:
			# 站在平台上 => 下穿平台
			current_platform = null
			on_ground = false
			_drop_through = 0.25
			vel_y = 30.0
		elif on_ground and not rolling and roll_cooldown <= 0:
			rolling = true
			roll_timer = ROLL_DURATION
			_update_hitbox()
			_play_roll()

	# --- 翻滚计时 ---
	if rolling:
		roll_timer -= delta
		if roll_timer <= 0:
			rolling = false
			roll_cooldown = ROLL_COOLDOWN
			_update_hitbox()

	# --- 动画状态 ---
	_update_animation()

	# v7.8: 跑尘 — 仅地面/平台行走 (比雪球扬雪淡很多); 空中/翻滚无
	# 世界空间漂移 (-effective_speed => 尘留在世界随地面左移, 拖在狐身后)
	if on_ground and not rolling:
		_dust_timer -= delta
		if _dust_timer <= 0.0:
			_dust_timer = randf_range(0.05, 0.09)
			var dp := SnowPuff.new()
			dp.texture = load("res://assets/fx/snow_puff_%d.png" % randi_range(0, 2))   # v7.8.3: 根因 — 空 Sprite2D 不可见
			dp.position = global_position + Vector2(randf_range(-6.0, -1.0),
					randf_range(-2.0, 0.0))
			dp.setup(Vector2(-Game.effective_speed * randf_range(0.35, 0.55),
					randf_range(-45.0, -25.0)),
					randf_range(0.16, 0.24), 0.6, 0.55, 260.0)   # v7.9.1: 拖尾短/颗粒小/紧凑/下弯弱
			dp.modulate = Color(0.78, 0.86, 0.97, 1.0)   # (_process 只重写 .a, rgb 保留)
			get_parent().add_child(dp)

	# --- 阴影贴地 (不随跳跃上升) ---
	if _shadow:
		_shadow.position = Vector2(2, GROUND_Y - position.y)

## 实体板底碰撞: 上升中头部自下而上穿过平台底面 => 撞上弹回 (更符合物理)
func _try_platform_bump(prev_y: float) -> void:
	for node in get_tree().get_nodes_in_group("platform"):
		var plat := node as Platform
		if plat == null:
			continue
		var prev_head := prev_y - BODY_HEIGHT
		var head := position.y - BODY_HEIGHT
		if prev_head >= plat.bottom_y and head < plat.bottom_y:
			if position.x + BODY_HALF_W > plat.get_left() and position.x - BODY_HALF_W < plat.get_right():
				position.y = plat.bottom_y + BODY_HEIGHT
				vel_y = BUMP_PUSH           # 弹回下方
				current_platform = null
				return

## 单向平台落面检测: 本帧内脚底从平台顶面上方穿到下方 => 落上
func _try_platform_land(prev_y: float) -> void:
	for node in get_tree().get_nodes_in_group("platform"):
		var plat := node as Platform
		if plat == null:
			continue
		if prev_y <= plat.stand_y + 2.0 and position.y >= plat.stand_y:
			if position.x + BODY_HALF_W > plat.get_left() and position.x - BODY_HALF_W < plat.get_right():
				position.y = plat.stand_y
				vel_y = 0.0
				current_platform = plat
				on_ground = true
				can_double_jump = true
				_play_land()
				# 落地瞬间缓冲中的跳跃 => 直接起跳 (手感连贯)
				if _jump_buffer > 0.0 and not rolling:
					vel_y = JUMP_VEL * _jump_scale()
					on_ground = false
					current_platform = null
					_jump_buffer = 0.0
					_play_jump()
				return

func _land() -> void:
	on_ground = true
	vel_y = 0.0
	can_double_jump = true
	current_platform = null
	_play_land()
	if _jump_buffer > 0.0 and not rolling:
		vel_y = JUMP_VEL * _jump_scale()
		on_ground = false
		_jump_buffer = 0.0
		_play_jump()

## 雪人减益: 跳高减弱期间起跳速度系数 (水平速度不变)
func _jump_scale() -> float:
	return SLOW_JUMP_SCALE if slow_jump_timer > 0.0 else 1.0

func _update_animation() -> void:
	if dead:
		return
	if rolling:
		if _anim.animation != "roll":
			_anim.play("roll")
	elif not on_ground:
		var want := "jump" if vel_y < 0 else "fall"
		if _anim.animation != want:
			_anim.play(want)
	else:
		if _anim.animation != "run":
			_anim.play("run")

func _play_jump() -> void:
	_anim.play("jump")

func _play_roll() -> void:
	_anim.play("roll")

func _play_land() -> void:
	# 落地雪雾特效由 main 生成 (通过信号)
	hit_landed.emit()

func _update_hitbox() -> void:
	var r: Rect2 = HITBOX_ROLL if rolling else HITBOX_NORMAL
	var shape := _hit_shape.shape as RectangleShape2D
	shape.size = Vector2(r.size.x, r.size.y)
	# 碰撞盒中心 = 脚底上方
	_hit_shape.position = Vector2(r.position.x + r.size.x / 2.0,
		r.position.y + r.size.y / 2.0)

func _on_area_entered(area: Area2D) -> void:
	if dead or Game.state != Game.GameState.PLAYING:
		return
	if area.is_in_group("obstacle"):
		var obs := area as Obstacle
		if obs != null and obs.obstacle_type == "snowman":
			touch_snowman(obs)          # 雪人: 不扣生命 => 跳高减弱
		elif obs != null and obs.obstacle_type in ["rock", "rock_hat"] \
				and _is_stomp(obs):
			stomp_bounce(obs)           # v5: 从上方落到石头顶 => 安全弹跳 (不扣血)
		elif not invincible:
			take_hit()                  # 左侧直线撞/跳或落中擦正面 => 扣血
	elif area.is_in_group("coin"):
		_collect_coin(area)

## 雪人碰触 (v5): 不扣生命 — 雪人爆雪消失, 4 秒内跳高减弱 (水平速度不变)。
## 视觉: 雪狐冻蓝着色 + 雪雾爆裂 (main 生成粒子) + 蓝屏闪。
func touch_snowman(obs: Obstacle) -> void:
	if dead:
		return
	slow_jump_timer = SLOW_JUMP_TIME
	_anim.modulate = Color(0.72, 0.84, 1.0)    # 冻蓝着色 (跳高减弱标记)
	snowman_hit.emit(obs.global_position)      # main 生成雪爆粒子+蓝闪
	if is_instance_valid(obs):
		obs.queue_free()                        # 雪人被撞散
	_anim.play("hit")
	var tw := get_tree().create_timer(0.3)
	tw.timeout.connect(func():
		if not dead and not rolling:
			_anim.play("run") if on_ground else _anim.play("fall"))

## v5: 石头踩踏判定 — 下落中 (vel_y>40) 且脚底位于石顶缘 ±容差内 且
##    身体中心在石头上方 (x > 石心-16) => 安全踩踏;
##    地面直线撞 (vel_y≈0) / 跳起擦左侧 (vel_y<0) / 下落擦左脸 (石头刚接到,
##    石心≈x+21 => x条件不成立) 均判碰撞扣血。
func _is_stomp(obs: Obstacle) -> bool:
	var h: float = float(Spawner.OBSTACLE_H.get(obs.obstacle_type, 22))
	var rock_top: float = obs.position.y - h / 2.0
	return vel_y > 40.0 \
		and position.y >= rock_top - STOMP_TOL_TOP \
		and position.y <= rock_top + STOMP_TOL_BOT \
		and position.x > obs.position.x - 16.0

## v5: 落到石头顶后的安全弹跳 — 脚底吸附石顶 + 小跳上弹, 不扣血不减速。
func stomp_bounce(obs: Obstacle) -> void:
	var h: float = float(Spawner.OBSTACLE_H.get(obs.obstacle_type, 22))
	position.y = obs.position.y - h / 2.0
	vel_y = STOMP_BOUNCE_VEL
	on_ground = false
	_anim.play("fall")

func _collect_coin(coin: Area2D) -> void:
	Game.add_coin()
	coin.queue_free()

func take_hit() -> void:
	if invincible or dead:
		return
	player_hit.emit()
	var died: bool = Game.lose_life()     # ★ 碰障碍扣生命
	invincible = true
	inv_timer = INVINCIBLE_TIME
	_anim.play("hit")
	if died:
		set_dead()
		return
	stumbling = true
	stumble_timer = STUMBLE_TIME
	speed_factor = STUMBLE_SPEED_FACTOR
	# 等待受击动画后恢复
	var tw := get_tree().create_timer(0.4)
	tw.timeout.connect(func():
		if not dead and not rolling:
			_anim.play("run") if on_ground else _anim.play("fall")
	)

func set_dead() -> void:
	dead = true
	_dead_landed = false
	current_platform = null
	on_ground = false
	vel_y = 0.0
	_anim.modulate = Color(1, 1, 1)    # 清除冰冻蓝
	_anim.modulate.a = 1.0
	if position.y >= GROUND_Y - 1.0:
		# 已在地面 => 直接呈趴姿阵亡
		_dead_landed = true
		on_ground = true
		position.y = GROUND_Y
		_anim.play("dead")
	else:
		# 空中阵亡 => 下落动画, 落地(见 _physics_process)后转趴姿
		_anim.play("fall")