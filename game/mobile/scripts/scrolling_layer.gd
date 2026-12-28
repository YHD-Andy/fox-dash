extends Node2D
class_name ScrollingLayer
## 无缝滚动的背景层: 内置两份平铺贴图, 向左滚动并循环复位。
## speed < 0 表示向左 (奔跑时背景左移)。各层用不同 speed 形成视差。

@export var texture: Texture2D
@export var speed: float = 0.0          # 固定速度 像素/秒 (use_game_speed=false 时)
@export var use_game_speed: bool = false # true: 速度 = Game.world_speed * speed_factor
@export var speed_factor: float = 1.0    # Game.world_speed 的比例 (视差)

var _offset: float = 0.0
var _tex_w: float = 640.0

func _current_speed() -> float:
	if use_game_speed:
		return -Game.effective_speed * speed_factor
	return speed

func _ready() -> void:
	if texture == null:
		push_warning("ScrollingLayer: texture 未设置")
		return
	_tex_w = float(texture.get_width())
	# 三份贴图首尾相接 (覆盖1920px): 手机全面屏 expand 视口 (~780px 宽) 也不露边
	for i in range(3):
		var s := Sprite2D.new()
		s.texture = texture
		s.centered = false
		s.position = Vector2(i * _tex_w, 0.0)
		add_child(s)

func _process(delta: float) -> void:
	_offset += _current_speed() * delta
	while _offset <= -_tex_w:
		_offset += _tex_w
	while _offset > 0.0:
		_offset -= _tex_w
	position.x = _offset