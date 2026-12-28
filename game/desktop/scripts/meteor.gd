extends Node2D
class_name Meteor

## 流星: 斜线匀速 + 淡入淡出, 寿命结束自动回收。
var _vel := Vector2(-260.0, 130.0)
var _life := 0.0
var _max_life := 1.6

func _ready() -> void:
	var spr := Sprite2D.new()
	spr.texture = preload("res://assets/bg/meteor_tail.png")
	spr.centered = false
	add_child(spr)
	spr.rotation = _vel.angle() + PI   # 尾迹指向速度反方向 => 与滑行路径共线

func _process(delta: float) -> void:
	_life += delta
	position += _vel * delta
	var t := _life / _max_life
	modulate.a = clampf(minf(t * 6.0, (1.0 - t) * 3.0), 0.0, 1.0)
	if _life >= _max_life:
		queue_free()