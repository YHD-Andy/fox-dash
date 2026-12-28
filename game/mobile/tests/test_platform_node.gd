extends Node
## 无头自检节点: SNOWFOX_TEST=*** 环境变量时由 main.gd 挂载。
## 验证: 跳跃顶点高度 / 平台落面 / 随平台滑出坠落 / ↓下穿平台。
## 运行: SNOWFOX_TEST=*** godot --headless --path .

func _log(msg: String) -> void:
	print(msg)
	var f := FileAccess.open("/tmp/snowfox_dbg.txt", FileAccess.READ_WRITE)
	if f == null:
		f = FileAccess.open("/tmp/snowfox_dbg.txt", FileAccess.WRITE)
	else:
		f.seek_end()
	if f:
		f.store_line(msg)
		f.close()

func _wait_until(cond: Callable, timeout_ms: int) -> bool:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < timeout_ms:
		if cond.call():
			return true
		await get_tree().process_frame
	return cond.call()

func _ready() -> void:
	var main := get_parent()
	_log("TEST: _ready start")
	await get_tree().process_frame
	_log("TEST: frame1 done, starting game")
	main._start_game()
	main.spawner.set_process(false)   # 关闭自动生成, 排除干扰
	_log("TEST: spawner off")
	await get_tree().process_frame
	var p: Player = main.player
	var results := []

	# === 测试0: 平台贴图齐全 (六种长度 v7) ===
	var tex_missing := ""
	for n in [4, 6, 8, 10, 12, 14]:
		if not ResourceLoader.exists("res://assets/platforms/platform_row_%d.png" % n):
			tex_missing += " %d" % n
	var t0 := tex_missing.length() == 0
	results.append(t0)
	print("TEST0 平台贴图2-16齐全%s => %s" % ["(缺:" + tex_missing + ")" if tex_missing.length() > 0 else "", "PASS" if t0 else "FAIL"])

	# === 测试1: 跳跃顶点高度 (按住不松 => 完整高度, 无截断) ===
	p.position = Vector2(120.0, Player.GROUND_Y)
	p.vel_y = 0.0
	p.on_ground = true
	p.current_platform = null
	Input.action_press("jump")
	var t_off := Time.get_ticks_msec()
	while p.on_ground and Time.get_ticks_msec() - t_off < 1000:
		await get_tree().process_frame
	var min_y := 9999.0
	var t_air := Time.get_ticks_msec()
	while not p.on_ground and Time.get_ticks_msec() - t_air < 3000:
		await get_tree().process_frame
		min_y = minf(min_y, p.position.y)
	Input.action_release("jump")
	var apex := Player.GROUND_Y - min_y
	var t1 := apex > 115.0 and apex < 165.0
	results.append(t1)
	print("TEST1 跳跃顶点 = %.1f px (期望120~165) => %s" % [apex, "PASS" if t1 else "FAIL"])

	# === 测试2: 从上方落上平台 ===
	var plat := Platform.new()
	plat.block_count = 5
	plat.top_y = Player.GROUND_Y - 82.0
	plat.position = Vector2(80.0, 0.0)
	main.platforms_root.add_child(plat)
	p.position = Vector2(120.0, Player.GROUND_Y - 100.0)
	p.vel_y = 50.0
	p.on_ground = false
	p.current_platform = null
	var landed2 := await _wait_until(func():
			return p.current_platform != null and p.on_ground, 2000)
	var t2 := landed2 and is_equal_approx(p.position.y, Player.GROUND_Y - 75.0)   # stand_y = top+7
	results.append(t2)
	print("TEST2 落上平台 = %s (y=%.1f, 期望225=泥土顶) => %s" % [landed2, p.position.y, "PASS" if t2 else "FAIL"])

	# === 测试3: 平台滑出脚下 => 坠落回地面 ===
	var slid := await _wait_until(func():
		return p.current_platform == null and not p.on_ground, 3000)
	await _wait_until(func():
		return p.on_ground and is_equal_approx(p.position.y, Player.GROUND_Y), 3000)
	var t3 := slid and is_equal_approx(p.position.y, Player.GROUND_Y)
	results.append(t3)
	print("TEST3 滑出坠落(触发=%s) 落地y=%.1f => %s" % [slid, p.position.y, "PASS" if t3 else "FAIL"])

	# === 测试4: 平台上按↓下穿 ===
	var plat2 := Platform.new()
	plat2.block_count = 5
	plat2.top_y = Player.GROUND_Y - 82.0
	plat2.position = Vector2(80.0, 0.0)
	main.platforms_root.add_child(plat2)
	p.position = Vector2(120.0, Player.GROUND_Y - 75.0)
	p.vel_y = 0.0
	p.on_ground = true
	p.current_platform = plat2
	p._drop_through = 0.0
	await get_tree().process_frame   # 贴合平台
	Input.action_press("roll")
	await get_tree().process_frame
	await get_tree().process_frame
	Input.action_release("roll")
	var dropped := await _wait_until(func():
		return p.on_ground and is_equal_approx(p.position.y, Player.GROUND_Y) and p.current_platform == null, 3000)
	results.append(dropped)
	print("TEST4 ↓下穿平台到地面 = %s => %s" % [dropped, "PASS" if dropped else "FAIL"])

	# === 测试5: 跳跃撞平台底 => 弹回地面 (实体板底) ===
	var plat3 := Platform.new()
	plat3.block_count = 6
	plat3.top_y = Player.GROUND_Y - 75.0                  # 板底 = top+16
	plat3.position = Vector2(80.0, 0.0)  # 覆盖玩家 x=120 正上方
	main.platforms_root.add_child(plat3)
	p.position = Vector2(120.0, Player.GROUND_Y)
	p.vel_y = 0.0
	p.on_ground = true
	p.current_platform = null
	p._drop_through = 0.0
	Input.action_press("jump")     # 按住不松 => 完整高度跳跃, 确保撞上板底
	await get_tree().process_frame
	var ever_on_plat := false
	var min_y5 := 9999.0
	var t_bump := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t_bump < 3000:
		await get_tree().process_frame
		min_y5 = minf(min_y5, p.position.y)
		if p.current_platform != null:
			ever_on_plat = true
		if Time.get_ticks_msec() - t_bump > 800 and p.on_ground \
				and is_equal_approx(p.position.y, Player.GROUND_Y):
			break
	# 撞板底: 脚底最高只能到 ~267 (板底241+身高26), 不会穿过到 166
	Input.action_release("jump")
	var t5 := (not ever_on_plat) and min_y5 > 170.0 \
		and p.on_ground and is_equal_approx(p.position.y, Player.GROUND_Y)
	results.append(t5)
	print("TEST5 撞板底弹回 (未落上平台=%s, 最高点y=%.1f>245=%s, 回地面=%s) => %s" % [
		not ever_on_plat, min_y5, min_y5 > 170.0,
		p.on_ground and is_equal_approx(p.position.y, Player.GROUND_Y),
		"PASS" if t5 else "FAIL"])

	# === 测试6: 雪人碰触 => 不扣生命 + 跳高减弱 (v5 新机制) ===
	var lives_before: int = Game.lives
	var snow := Obstacle.new()
	snow.obstacle_type = "snowman"
	var snow_col := CollisionShape2D.new()
	var snow_rect := RectangleShape2D.new()
	snow_rect.size = Vector2(26, 38)     # 与 spawner._make_obstacle 同款 (贴图-6)
	snow_col.shape = snow_rect
	snow.add_child(snow_col)
	main.obstacles_root.add_child(snow)
	snow.position = Vector2(p.position.x, Player.GROUND_Y - 22.0)  # 与玩家碰撞盒重叠
	await get_tree().physics_frame
	await get_tree().physics_frame
	var t6 := p.slow_jump_timer > 0.0 and Game.lives == lives_before \
		and is_equal_approx(p._jump_scale(), 0.75)
	results.append(t6)
	print("TEST6 雪人碰触 (生命不变=%s, 跳高减弱=%s, scale=%.2f) => %s" % [
		Game.lives == lives_before, p.slow_jump_timer > 0.0, p._jump_scale(),
		"PASS" if t6 else "FAIL"])
	p.slow_jump_timer = 0.0
	p._anim.modulate = Color(1, 1, 1)

	# === 测试7: 滚动雪球生成 (速度>世界速度 + 8帧动画已挂载) ===
	main.spawner._spawn_rolling_snowball()
	await get_tree().process_frame
	var sb: Obstacle = null
	for n in main.obstacles_root.get_children():
		var o := n as Obstacle
		if o != null and o.obstacle_type == "snowball":
			sb = o
	var t7 := sb != null and sb._speed_override > Game.effective_speed \
		and sb._roll_texts.size() == 8
	results.append(t7)
	print("TEST7 滚动雪球 (存在=%s, 额外速度=%.0f, 动画帧=%d) => %s" % [
		sb != null, sb._speed_override - Game.effective_speed if sb else 0.0,
		sb._roll_texts.size() if sb else 0, "PASS" if t7 else "FAIL"])

	# === 测试8: 雪球扬雪粒子 (滚动时接触点生成 SnowPuff) ===
	# TEST7 的雪球继续滚动; 等 45 帧 (~0.75s) 让它进入 x<660 扬雪区, 再数存活粒子
	for _i in range(45):
		await get_tree().process_frame
	var puffs := 0
	for n in main.obstacles_root.get_children():
		if n is SnowPuff:
			puffs += 1
	var t8 := puffs >= 2
	results.append(t8)
	print("TEST8 雪球扬雪粒子 (存活puffs=%d, 期望>=2) => %s" % [
		puffs, "PASS" if t8 else "FAIL"])

	# === 测试9: 石头踩踏 (v5) => 从上方落到石顶 = 安全弹跳 (不扣血+上弹速度) ===
	for n in main.obstacles_root.get_children():
		if n is Obstacle:
			n.queue_free()
	await get_tree().physics_frame
	var lives9: int = Game.lives
	p.invincible = false
	p.inv_timer = 0.0
	var rock9 := Obstacle.new()
	rock9.obstacle_type = "rock"
	var r9c := CollisionShape2D.new()
	var r9r := RectangleShape2D.new()
	r9r.size = Vector2(22, 16)          # 与 _make_obstacle 同款 (贴图-6)
	r9c.shape = r9r
	rock9.add_child(r9c)
	main.obstacles_root.add_child(rock9)
	rock9.position = Vector2(p.position.x + 20.0, Player.GROUND_Y - 11.0)  # 石顶=278
	p.position.y = Player.GROUND_Y - 11.0 - 20.0   # 石顶上方 20px 下落
	p.vel_y = 150.0
	p.on_ground = false
	var t9 := false
	for _i in range(30):
		await get_tree().physics_frame
		if p.vel_y < 0.0 and Game.lives == lives9:
			t9 = true
			break
	results.append(t9)
	print("TEST9 石头踩踏弹跳 (生命不变=%s, 上弹=%s, vel_y=%.0f) => %s" % [
		Game.lives == lives9, t9, p.vel_y, "PASS" if t9 else "FAIL"])

	# === 测试10: 石头侧撞 (v5) => 地面直线撞石头侧面 = 扣血 ===
	for n in main.obstacles_root.get_children():
		if n is Obstacle:
			n.queue_free()
	await get_tree().physics_frame
	var lives10: int = Game.lives
	p.invincible = false
	p.inv_timer = 0.0
	p.position.y = Player.GROUND_Y
	p.vel_y = 0.0
	p.on_ground = true
	var rock10 := Obstacle.new()
	rock10.obstacle_type = "rock_hat"
	var r10c := CollisionShape2D.new()
	var r10r := RectangleShape2D.new()
	r10r.size = Vector2(22, 16)
	r10c.shape = r10r
	rock10.add_child(r10c)
	main.obstacles_root.add_child(rock10)
	rock10.position = Vector2(p.position.x + 46.0, Player.GROUND_Y - 11.0)
	var t10 := await _wait_until(func(): return Game.lives < lives10, 3000)
	results.append(t10)
	print("TEST10 石头侧撞扣血 (生命 %d->%d, 受击无敌=%s) => %s" % [
		lives10, Game.lives, p.invincible, "PASS" if t10 else "FAIL"])

	# === 测试11: 雪球速度独立于玩家状态 (v6 审计修复) ===
	# 旧bug: 生成瞬间读 effective_speed (=世界速×玩家减速系数) 当雪球初速基准
	# => 撞后减速窗口生成的雪球永久偏慢。修复: 基准改 world_speed。
	# 验证: (a) 减速窗口生成的雪球余量仍在 130~210; (b) 测量中碰雪人+保持减速 => 实测速度不变
	for n in main.obstacles_root.get_children():
		if n is Obstacle:
			n.queue_free()
	await get_tree().physics_frame
	var sf11 := p.speed_factor
	p.speed_factor = 0.3
	main.spawner._spawn_rolling_snowball()
	await get_tree().process_frame
	var sb11: Obstacle = null
	for n in main.obstacles_root.get_children():
		var o11 := n as Obstacle
		if o11 != null and o11.obstacle_type == "snowball":
			sb11 = o11
	var extra11 := sb11._speed_override - Game.world_speed if sb11 != null else -1.0
	var t11a := sb11 != null and extra11 >= 129.5 and extra11 <= 210.5
	var x011 := sb11.position.x if sb11 != null else 0.0
	var el11 := 0.0
	var frames11 := 0
	while frames11 < 20:
		await get_tree().process_frame
		frames11 += 1
		el11 += get_process_delta_time()
		if frames11 == 10 and sb11 != null and is_instance_valid(sb11):
			var snow11 := Obstacle.new()
			snow11.obstacle_type = "snowman"
			var s11c := CollisionShape2D.new()
			var s11r := RectangleShape2D.new()
			s11r.size = Vector2(26, 38)
			s11c.shape = s11r
			snow11.add_child(s11c)
			main.obstacles_root.add_child(snow11)
			snow11.position = Vector2(p.position.x, Player.GROUND_Y - 22.0)
	var measured11 := (x011 - sb11.position.x) / el11 \
		if (sb11 != null and is_instance_valid(sb11) and el11 > 0.0) else -1.0
	var t11b := sb11 != null and is_instance_valid(sb11) \
		and absf(measured11 - sb11._speed_override) < sb11._speed_override * 0.1
	var t11 := t11a and t11b
	results.append(t11)
	print("TEST11 雪球速度独立于玩家状态 (spawn余量=%.0f 期望130~210, 实测速=%.0f 期望=%.0f, 测量中碰雪人=%s) => %s" % [
		extra11, measured11, sb11._speed_override if sb11 != null else 0.0,
		p.slow_jump_timer > 0.0, "PASS" if t11 else "FAIL"])
	p.speed_factor = sf11
	p.slow_jump_timer = 0.0
	p._anim.modulate = Color(1, 1, 1)

	var all_ok := true
	for r in results:
		all_ok = all_ok and r
	print("=== %s (%d/%d) ===" % ["ALL PASS" if all_ok else "SOME FAILED",
		results.count(true), results.size()])
	get_tree().quit(0 if all_ok else 1)