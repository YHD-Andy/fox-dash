extends Sprite2D
class_name SnowPuff
## 雪球滚动扬雪粒子: 世界空间独立精灵 (抛物线 + 渐隐)。
## 由 obstacle.gd 在雪球接地时生成; 寿命结束自动回收。

var _vel := Vector2.ZERO
var _grav := 560.0   # v2: 高重力 => 雪雾贴地快落, 拖尾短
var _life := 0.45
var _age := 0.0
var _alpha_cap := 1.0   # v7.8: 不透明度上限 (狐跑尘 0.35 => 比雪球扬雪淡很多)


func setup(v: Vector2, life: float, alpha_cap: float = 1.0, scl: float = 1.0,
		grav: float = 560.0) -> void:
	_vel = v
	_life = maxf(life, 0.05)
	_alpha_cap = clampf(alpha_cap, 0.0, 1.0)
	_grav = grav
	z_index = 4          # 地面之上、障碍 (5) 之下
	if not is_equal_approx(scl, 1.0):
		self.scale = Vector2(scl, scl)


func _process(delta: float) -> void:
	_age += delta
	if _age >= _life:
		queue_free()
		return
	position += _vel * delta
	_vel.y += _grav * delta
	var t := _age / _life
	# 前 40% 寿命保持上限不透明度, 其后线性渐隐
	modulate.a = _alpha_cap * (1.0 - clampf((t - 0.4) / 0.6, 0.0, 1.0))