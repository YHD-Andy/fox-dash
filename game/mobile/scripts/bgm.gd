extends Node
## BGM 管理器 — 游戏启动即随机播放, 直到关闭游戏。
##
## 规则 (用户定义):
##   1. 进入游戏 (应用启动) 即开始随机播放
##   2. 一首播完 → 立刻无缝播放下一首 (finished 信号驱动, 无间隙)
##   3. 一轮 (全部曲目) 播完 → 重新洗牌开始新一轮
##
## 作为 autoload 常驻, 跨 菜单↔游戏↔结算 不中断。
##
## 注意: 曲目表是硬编码的 — 导出的 pck 里 mp3 实际存为
## .godot/imported/*.mp3str, 源路径只在 UID remap 表里,
## DirAccess 扫目录不可靠; load() 源路径才是标准方式
## (与贴图加载同机制)。
## 加新歌: 文件放 assets/music/ → 下面加一行 → 重新导出。

const TRACKS: PackedStringArray = [
	# v8: CC0 选曲 (用户选 1/4/5/6/7) — 全部免署名可商用
	"res://assets/music/01 Calm Piano 1.mp3",
	"res://assets/music/02 Calm Ambient 1.mp3",
	"res://assets/music/03 Calm Ambient 2.mp3",
	"res://assets/music/04 Calm Ambient 3.mp3",
	"res://assets/music/05 Calm Relax 1.mp3",
]

const VOLUME_DB := -5.0  ## BGM 电平; 音效接入做混音时再统一调

var _player: AudioStreamPlayer
var _playlist: Array[int] = []
var _pos := -1
var _fails := 0


func _ready() -> void:
	_player = AudioStreamPlayer.new()
	_player.volume_db = VOLUME_DB
	add_child(_player)
	_player.process_mode = Node.PROCESS_MODE_ALWAYS   # v7.3: 暂停 (tree.paused) 期间 BGM 继续播放
	_player.finished.connect(_on_finished)
	print("BGM: %d 首曲目, 随机播放开始" % TRACKS.size())
	_reshuffle()
	_play_next()


func _reshuffle() -> void:
	_playlist.clear()
	for i in TRACKS.size():
		_playlist.append(i)
	# Fisher-Yates 洗牌
	for i in range(_playlist.size() - 1, 0, -1):
		var j := randi() % (i + 1)
		var tmp := _playlist[i]
		_playlist[i] = _playlist[j]
		_playlist[j] = tmp
	_pos = -1


func _play_next() -> void:
	if _pos + 1 >= _playlist.size():
		_reshuffle()  # 一轮播完 → 洗牌开新一轮
	_pos += 1
	var path := TRACKS[_playlist[_pos]]
	var stream := load(path) as AudioStream
	if stream == null:
		_fails += 1
		push_warning("BGM: 加载失败, 跳过: %s" % path)
		if _fails < TRACKS.size():
			_play_next()
		return
	_fails = 0
	_player.stream = stream
	_player.play()


func _on_finished() -> void:
	_play_next()