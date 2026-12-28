extends Node2D
class_name Platform
## 单向平台 (马里奥式浮空冰砖): 向左滚动, 出屏回收。
## 玩家可从下方跳穿、落上顶面 (top_y)、在上面奔跑; 平台上可刷障碍/金币。

var block_count: int = 4          # 冰砖块数 (每块 16px)
var top_y: float = 218.0          # 平台基准顶 y 坐标 (v12: 贴图上移7px起绘, 雪层底缘=stand_y)

const STAND_OFFSET := 7.0         # 雪帽厚度: 碰撞站立面 = 泥土层顶面 = top_y + 7
## 真正站立面 (泥土层顶面): 薄雪在其上方, 会盖过雪狐腿一点点 (平台 z=12 > 狐 z=10)
var stand_y: float:
	get:
		return top_y + STAND_OFFSET

var width_px: int:
	get:
		return block_count * 16

var bottom_y: float:
	get:
		return top_y + 18.0          # 板底 (跳跃撞头判定面)

func _ready() -> void:
	add_to_group("platform")
	z_index = 12                   # 置于雪狐(z=10)之前 => 薄雪盖过腿
	var spr := Sprite2D.new()
	var path := "res://assets/platforms/platform_row_%d.png" % block_count
	if not ResourceLoader.exists(path):
		push_warning("Platform row texture missing: " + path)
		path = "res://assets/platforms/platform_row_8.png"
	spr.texture = load(path)
	spr.centered = false
	# v14: 雪层 7px (素材等比例压缩 10→7) => 贴图以 top_y 起绘 (偏移归零),
	#      雪层底缘 = top_y+7 = stand_y (站立面/碰撞/测试全部不变)
	spr.position = Vector2(0.0, top_y)
	add_child(spr)

func _process(delta: float) -> void:
	position.x -= Game.effective_speed * delta
	if position.x + width_px < -40.0:
		queue_free()

func get_left() -> float:
	return position.x

func get_right() -> float:
	return position.x + width_px