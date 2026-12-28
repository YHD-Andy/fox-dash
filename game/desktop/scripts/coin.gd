extends Area2D
class_name Coin
## 金币: 向左滚动, 被玩家拾取或出屏回收。

func _ready() -> void:
	add_to_group("coin")
	collision_layer = 4
	collision_mask = 1
	z_index = 5

func _process(delta: float) -> void:
	position.x -= Game.effective_speed * delta
	if position.x < -40.0:
		queue_free()