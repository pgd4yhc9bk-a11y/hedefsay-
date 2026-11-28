extends VehicleBody3D
## Hurda Arena aracı: sürüş, hasar, ezilme, kopan parçalar, yapay zekâ.
## Modelin önü +Z, sürücünün solu +X. Pozitif direksiyon aracı sola (+X) çevirir.

signal hurdaya_dondu(arac, katil)

const SINIR := Vector2(31.9, 19.9)
const HASAR_ESIGI := 1.6          # m/s hız değişimi; altı hasarsız
const HASAR_KATSAYI := 6.0         # can / (m/s)

var oyun                          # oyun.gd
var veri: Dictionary
var ad := ""
var oyuncu := false
var z: Dictionary = {}            # zorluk ayarları (botlar için)

var can := 100.0
var nitro := 100.0
var canli := true
var lesler := 0
var sira := 0
var son_vuran = null
var son_vurus_zamani := -10.0
var olum_zamani := 0.0
var zaman := 0.0

var girdi_gaz := 0.0
var girdi_yon := 0.0
var girdi_nitro := false
var nitro_aktif := false

var motor_gucu := 0.0
var fren_gucu := 0.0
var suruklenme := 0.0
var guc_carpani := 1.0

var model: Node3D
var govde: MeshInstance3D
var kabin: MeshInstance3D
var boya_malzemeleri: Array = []
var hasar := {"Hasar_On": 0.0, "Hasar_Arka": 0.0, "Hasar_Sol": 0.0, "Hasar_Sag": 0.0}
var kopanlar := {}
var bekleme := {}
var onceki_hiz := Vector3.ZERO
var takla_sayac := 0.0
var duman: CPUParticles3D
var ates: CPUParticles3D
var etiket: Label3D
var yz := {"hedef": null, "sayac": 0.0, "takili": 0.0, "geri": 0.0, "geri_yon": 1.0, "sapma": 0.0}


func kur(oyun_, sahne: PackedScene, v: Dictionary, ad_: String, renk, oyuncu_: bool, zorluk: Dictionary) -> void:
	oyun = oyun_
	veri = v
	ad = ad_
	oyuncu = oyuncu_
	z = zorluk
	mass = float(v["kutle_kg"])
	motor_gucu = mass * 1.4                       # 4 çekişli: toplam ~5.6 m/s² ivme
	fren_gucu = mass * 0.03
	suruklenme = 4.0 * motor_gucu / (22.0 * 22.0) # nitrosuz son hız ~22 m/s
	guc_carpani = 1.0 if oyuncu else float(z.get("guc", 1.0))
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = Vector3(0, 0.38, 0)
	contact_monitor = true
	max_contacts_reported = 6
	can_sleep = false
	var pm := PhysicsMaterial.new()
	pm.friction = 0.45
	pm.bounce = 0.15
	physics_material_override = pm

	# Çarpışma kutusu (Blender x,y,z -> Godot x,z,-y)
	var kutu: Dictionary = v["carpisma_kutusu"]
	var m: Array = kutu["merkez_blender"]
	var b: Array = kutu["boyut"]
	var cs := CollisionShape3D.new()
	var sh := BoxShape3D.new()
	sh.size = Vector3(b[0], b[2], b[1])
	cs.shape = sh
	cs.position = Vector3(m[0], m[2], -m[1])
	add_child(cs)

	model = sahne.instantiate()
	add_child(model)
	oyun.malzeme_duzelt(model)
	govde = oyun.bul(model, "Govde")
	kabin = oyun.bul(model, "Kabin")

	# Tekerlekler
	var t: Dictionary = v["tekerlek"]
	var r := float(t["yaricap"])
	var konumlar: Dictionary = t["konumlar_blender"]
	for isim in konumlar:
		var p: Array = konumlar[isim]
		var w := VehicleWheel3D.new()
		var on: bool = String(isim).begins_with("Teker_On")
		w.position = Vector3(p[0], r + 0.15, -p[1])
		w.wheel_radius = r
		w.wheel_rest_length = 0.15
		w.suspension_travel = 0.22
		w.suspension_stiffness = 38.0
		w.suspension_max_force = mass * 16.0
		w.damping_compression = 2.4
		w.damping_relaxation = 2.9
		w.wheel_friction_slip = 4.2 if on else 3.6
		w.wheel_roll_influence = 0.06
		w.use_as_steering = on
		w.use_as_traction = true
		add_child(w)
		var mesh = oyun.bul(model, isim)
		if mesh:
			mesh.reparent(w, false)
			mesh.transform = Transform3D.IDENTITY

	# Boya rengi
	for mi in oyun.mesler(model):
		for i in mi.mesh.get_surface_count():
			var mat = mi.mesh.surface_get_material(i)
			if mat is StandardMaterial3D and String(mat.resource_name).begins_with("Boya_"):
				var yeni: StandardMaterial3D = mat.duplicate()
				if renk != null:
					yeni.albedo_color = renk
				mi.set_surface_override_material(i, yeni)
				boya_malzemeleri.append(yeni)

	# Duman ve ateş
	var on_z := -float(konumlar["Teker_OnSol"][1]) + 0.25
	duman = oyun.parcacik("duman")
	duman.position = Vector3(0, 1.0, on_z)
	duman.emitting = false
	add_child(duman)
	ates = oyun.parcacik("ates")
	ates.position = Vector3(0, 0.95, on_z)
	ates.emitting = false
	add_child(ates)

	if not oyuncu:
		etiket = Label3D.new()
		etiket.text = ad
		etiket.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		etiket.no_depth_test = true
		etiket.font_size = 40
		etiket.outline_size = 12
		etiket.fixed_size = true
		etiket.pixel_size = 0.0011
		etiket.position = Vector3(0, 2.7, 0)
		add_child(etiket)


# ------------------------------------------------------------------ fizik döngüsü
func _physics_process(delta: float) -> void:
	zaman += delta
	if canli and (oyun.durum == "oyun" or oyun.durum == "bitis"):
		if oyuncu:
			_oyuncu_girdi()
		else:
			_yz(delta)
	else:
		girdi_gaz = 0.0
		girdi_yon = 0.0
		girdi_nitro = false
	_surus(delta)
	_takla_kontrol(delta)
	_efektler()


func _oyuncu_girdi() -> void:
	var g := 0.0
	var y := 0.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		g += 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		g -= 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		y += 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		y -= 1.0
	var n := Input.is_key_pressed(KEY_SPACE) or Input.is_key_pressed(KEY_SHIFT)
	var d = oyun.dokunmatik
	if d and d.visible:
		if d.gaz:
			g = 1.0
		if d.fren:
			g = -1.0
		if d.yon != 0.0:
			y = d.yon
		n = n or d.nitro
	girdi_gaz = clampf(g, -1.0, 1.0)
	girdi_yon = clampf(y, -1.0, 1.0)
	girdi_nitro = n


func _surus(delta: float) -> void:
	var hiz := linear_velocity.length()
	var ileri := global_basis.z
	var vF := linear_velocity.dot(ileri)
	nitro_aktif = canli and girdi_nitro and nitro > 0.0 and girdi_gaz > 0.0
	if nitro_aktif:
		nitro = maxf(0.0, nitro - 30.0 * delta)
	else:
		nitro = minf(100.0, nitro + 5.0 * delta)
	if not canli:
		engine_force = 0.0
		brake = mass * 0.04
		steering = move_toward(steering, 0.0, delta)
		return
	var guc := motor_gucu * guc_carpani * (0.55 + 0.45 * can / 100.0)
	if girdi_gaz > 0.05:
		engine_force = guc * girdi_gaz * (1.75 if nitro_aktif else 1.0)
		brake = 0.0
	elif girdi_gaz < -0.05:
		if vF > 2.0:
			engine_force = 0.0
			brake = fren_gucu
		else:
			engine_force = guc * 0.6 * girdi_gaz
			brake = 0.0
	else:
		engine_force = 0.0
		brake = mass * 0.004
	var max_aci := lerpf(0.55, 0.22, clampf(hiz / 24.0, 0.0, 1.0))
	steering = move_toward(steering, girdi_yon * max_aci, delta * 2.8)
	apply_central_force(-linear_velocity * hiz * suruklenme)
	apply_central_force(-global_basis.y * hiz * mass * 0.02)   # hafif yere bastırma


func _takla_kontrol(delta: float) -> void:
	if global_position.y < -6.0 or absf(global_position.x) > 60.0 or absf(global_position.z) > 50.0:
		_duzelt(Vector3(0, 1.5, 9))
		return
	if not canli:
		return
	if global_basis.y.y < 0.35:
		takla_sayac += delta
	else:
		takla_sayac = 0.0
	if takla_sayac > 1.6:
		_duzelt(global_position + Vector3.UP * 1.2)


func _duzelt(p: Vector3) -> void:
	takla_sayac = 0.0
	var yon := global_basis.z
	yon.y = 0.0
	if yon.length() < 0.1:
		yon = Vector3.FORWARD
	global_transform = Transform3D(Basis.looking_at(-yon.normalized(), Vector3.UP), p)
	linear_velocity = Vector3.ZERO
	angular_velocity = Vector3.ZERO
	onceki_hiz = Vector3.ZERO
	reset_physics_interpolation()


# ------------------------------------------------------------------ çarpışma ve hasar
func _integrate_forces(state: PhysicsDirectBodyState3D) -> void:
	var v := state.linear_velocity
	var dv := (v - onceki_hiz).length()
	onceki_hiz = v
	if dv < HASAR_ESIGI:
		return
	for i in state.get_contact_count():
		var o = state.get_contact_collider_object(i)
		if o == null or (o is Node and o.is_in_group("zemin")):
			continue
		_carpisma.call_deferred(o, dv, state.get_contact_local_position(i))
		return


var carpisma_kaydi: Array = []   # test için: dv değerleri


func _carpisma(o, dv: float, nokta: Vector3) -> void:
	carpisma_kaydi.append(dv)
	if not is_instance_valid(o):
		return
	var id: int = o.get_instance_id()
	if bekleme.get(id, -1.0) > zaman:
		return
	bekleme[id] = zaman + 0.25
	var yerel := to_local(nokta)
	var l := Vector2(yerel.x, yerel.z)
	if l.length() < 0.01:
		l = Vector2(0, 1)
	l = l.normalized()
	var anahtar := "Hasar_Sag"
	var carpan := 1.35
	if l.y > 0.6:
		anahtar = "Hasar_On"
		carpan = 0.35         # ön tampon zırhlı
	elif l.y < -0.6:
		anahtar = "Hasar_Arka"
		carpan = 1.1
	elif l.x > 0.0:
		anahtar = "Hasar_Sol"
	var arac_mi: bool = o.has_method("kur") and o.get("canli") != null
	var miktar := (dv - HASAR_ESIGI) * HASAR_KATSAYI * carpan
	if arac_mi:
		son_vuran = o
		son_vurus_zamani = zaman
	else:
		miktar *= 0.55
	oyun.kivilcim(nokta, dv)
	oyun.ses.carpma(nokta, dv / 12.0)
	if oyuncu or (arac_mi and o.oyuncu):
		oyun.kamera.sars(minf(dv * 0.05, 0.6))
	hasar[anahtar] = minf(1.0, hasar[anahtar] + (dv - HASAR_ESIGI) * 0.07)
	_sekil_guncelle()
	var itme := (global_position - nokta).normalized() * -2.0 + Vector3.UP * 2.0
	if hasar["Hasar_On"] > 0.55:
		_kopar("Tampon_On", itme)
	if hasar["Hasar_Arka"] > 0.55:
		_kopar("Tampon_Arka", itme)
	if hasar["Hasar_Sol"] > 0.5 or hasar["Hasar_Sag"] > 0.5:
		_kopar("Aynalar", itme)
	if dv > 9.0 and randf() < 0.5:
		_kopar("Koc_Plakasi" if anahtar == "Hasar_On" else "Kanat", itme)
	hasar_al(miktar)


func hasar_al(miktar: float) -> void:
	if not canli or miktar <= 0.0:
		return
	can -= miktar
	if can <= 0.0:
		_hurdaya_don()


func _sekil_guncelle() -> void:
	for mi in [govde, kabin]:
		if mi == null:
			continue
		for k in hasar:
			var idx: int = mi.find_blend_shape_by_name(k)
			if idx >= 0:
				mi.set_blend_shape_value(idx, hasar[k])


func _kopar(isim: String, itme: Vector3) -> void:
	if kopanlar.has(isim):
		return
	var mi = oyun.bul(model, isim)
	if mi == null:
		return
	kopanlar[isim] = true
	var rb := RigidBody3D.new()
	oyun.add_child(rb)
	rb.global_transform = mi.global_transform
	mi.reparent(rb, true)
	var aabb: AABB = mi.get_aabb()
	var cs := CollisionShape3D.new()
	var bs := BoxShape3D.new()
	bs.size = aabb.size.max(Vector3(0.05, 0.05, 0.05))
	cs.shape = bs
	cs.position = aabb.get_center()
	rb.add_child(cs)
	rb.mass = 30.0
	rb.linear_velocity = linear_velocity * 0.8 + itme
	rb.angular_velocity = Vector3(randf_range(-6, 6), randf_range(-6, 6), randf_range(-6, 6))
	rb.reset_physics_interpolation()
	oyun.enkaz_ekle(rb)


func onar(miktar: float) -> void:
	can = minf(100.0, can + miktar)
	for k in hasar:
		hasar[k] = maxf(0.0, hasar[k] - 0.3)
	_sekil_guncelle()


func _hurdaya_don() -> void:
	can = 0.0
	canli = false
	olum_zamani = zaman
	var katil = null
	if son_vuran != null and is_instance_valid(son_vuran) and son_vuran != self and zaman - son_vurus_zamani < 4.0:
		katil = son_vuran
		katil.lesler += 1
	apply_central_impulse(Vector3.UP * mass * 5.0)
	apply_torque_impulse(Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)) * mass * 2.0)
	for k in hasar:
		hasar[k] = maxf(hasar[k], 0.6)
	_sekil_guncelle()
	for mat in boya_malzemeleri:
		mat.albedo_color = Color(0.16, 0.12, 0.1)
		mat.metallic = 0.1
		mat.roughness = 0.95
	if etiket:
		etiket.visible = false
	oyun.patlama(global_position + Vector3.UP * 0.8, oyuncu)
	hurdaya_dondu.emit(self, katil)


func _efektler() -> void:
	var olu_sure := zaman - olum_zamani
	duman.emitting = (canli and can < 55.0) or (not canli and olu_sure < 20.0)
	ates.emitting = (canli and can < 25.0) or (not canli and olu_sure < 9.0)
	if etiket and canli:
		etiket.modulate = Color(1, 1, 1).lerp(Color(1, 0.3, 0.2), 1.0 - can / 100.0)
		etiket.text = "%s  %d" % [ad, int(ceil(can))]


# ------------------------------------------------------------------ yapay zekâ
func _hedef_sec():
	var en = null
	var es := INF
	for o in oyun.araclar:
		if o == self or not o.canli:
			continue
		var s: float = global_position.distance_to(o.global_position) + o.can * 0.25 + randf() * 8.0
		if o.oyuncu:
			s -= float(z.get("oyuncu_egilimi", 0.0))
		if o == yz["hedef"]:
			s -= 6.0
		if o == son_vuran and zaman - son_vurus_zamani < 5.0:
			s -= 12.0   # intikam
		if s < es:
			es = s
			en = o
	return en


func _yz(delta: float) -> void:
	yz["sayac"] -= delta
	var hedef = yz["hedef"]
	if yz["sayac"] <= 0.0 or hedef == null or not is_instance_valid(hedef) or not hedef.canli:
		hedef = _hedef_sec()
		yz["hedef"] = hedef
		yz["sayac"] = float(z.get("tepki", 1.0)) * randf_range(0.7, 1.3)
		yz["sapma"] = randf_range(-1.0, 1.0) * float(z.get("sapma", 0.1))
	if yz["geri"] > 0.0:
		yz["geri"] -= delta
		girdi_gaz = -1.0
		girdi_yon = yz["geri_yon"]
		girdi_nitro = false
		return
	var hiz := linear_velocity.length()
	var hedef_konum := Vector3.ZERO
	var mesafe := 999.0
	var amac = null
	if can < 45.0:
		var en_yakin := 35.0
		for p in oyun.toplanabilirler:
			if is_instance_valid(p) and p.get_meta("tur") == "onarim":
				var dd := global_position.distance_to(p.global_position)
				if dd < en_yakin:
					en_yakin = dd
					amac = p
	if amac != null:
		hedef_konum = amac.global_position
	elif hedef != null:
		mesafe = global_position.distance_to(hedef.global_position)
		hedef_konum = hedef.global_position + hedef.linear_velocity * clampf(mesafe / 22.0, 0.0, 0.9)
	var yerel := to_local(hedef_konum)
	var aci := atan2(yerel.x, yerel.z) + float(yz["sapma"]) * 0.4
	var bak := global_position + global_basis.z * (5.0 + hiz * 0.6)
	if (absf(bak.x) > SINIR.x - 2.0 or absf(bak.z) > SINIR.y - 2.0) and mesafe > 9.0:
		var mrk := to_local(Vector3.ZERO)
		aci = atan2(mrk.x, mrk.z)
	# Yakındaki rakip önünde değilse geri açıl, burnunu çevir, sonra hız alıp vur.
	if amac == null and hedef != null and mesafe < 9.0 and absf(aci) > 0.9:
		yz["geri"] = randf_range(0.7, 1.1)
		yz["geri_yon"] = -signf(aci)
		return
	girdi_yon = clampf(aci * 2.2, -1.0, 1.0)
	girdi_gaz = 1.0 if absf(aci) < 1.4 else 0.55
	girdi_nitro = bool(z.get("nitro", false)) and amac == null and hedef != null and absf(aci) < 0.2 and mesafe > 8.0 and mesafe < 30.0 and nitro > 30.0
	if hiz < 1.2 and oyun.durum == "oyun":
		yz["takili"] += delta
	else:
		yz["takili"] = maxf(0.0, yz["takili"] - delta * 2.0)
	if yz["takili"] > 1.3:
		yz["geri"] = randf_range(0.8, 1.3)
		yz["geri_yon"] = -signf(girdi_yon) if absf(girdi_yon) > 0.1 else (1.0 if randf() < 0.5 else -1.0)
		yz["takili"] = 0.0
