extends Node3D
## Hurda Arena: arena kurulumu, menü, maç akışı, arayüz, efektler.

const AracBetik := preload("res://betikler/arac.gd")
const DokunmatikBetik := preload("res://betikler/dokunmatik.gd")
const SesBetik := preload("res://betikler/ses.gd")
const KameraBetik := preload("res://betikler/kamera.gd")

const MODELLER := {
	"tosun": preload("res://modeller/arac_tosun.glb"),
	"pasli": preload("res://modeller/arac_pasli.glb"),
	"bickin": preload("res://modeller/arac_bickin.glb"),
	"kocabas": preload("res://modeller/arac_kocabas.glb"),
}
const ARENA := preload("res://modeller/arena.glb")
const ONARIM := preload("res://modeller/onarim_kutusu.glb")
const NITRO := preload("res://modeller/nitro_tupu.glb")
const ARAC_IDLERI := ["tosun", "pasli", "bickin", "kocabas"]
const EK_ADLAR := ["Dinamo", "Kontak", "Zıpzıp", "Hurdacı", "Çaylak"]
const EK_RENKLER := [Color("#b04fc4"), Color("#2fb5a3"), Color("#e07bb0"), Color("#8a9a3c"), Color("#e8e2d0")]
const ZORLUKLAR := {
	"kolay": {"guc": 0.8, "tepki": 1.5, "sapma": 0.35, "nitro": false, "oyuncu_egilimi": 0.0},
	"normal": {"guc": 0.9, "tepki": 1.0, "sapma": 0.15, "nitro": true, "oyuncu_egilimi": 6.0},
	"zor": {"guc": 1.0, "tepki": 0.6, "sapma": 0.05, "nitro": true, "oyuncu_egilimi": 15.0},
}
const SINIR := Vector2(31.9, 19.9)
const LASTIKLER := [[Vector3(-12, 0, 7), 1.35], [Vector3(12, 0, 7), 1.35], [Vector3(-12, 0, -7), 1.35], [Vector3(12, 0, -7), 1.35], [Vector3(0, 0, 0), 1.9]]
const SARI := Color("#f2c230")
const TEBESIR := Color("#f3ead9")
const KOYU := Color("#17120d")

var veri: Dictionary = {}
var araclar: Array = []
var oyuncu = null
var toplanabilirler: Array = []
var enkazlar: Array = []
var durum := "menu"
var geri_sayim := 0.0
var bitis_sayac := 0.0
var toplanabilir_sayac := 5.0
var mac_zamani := 0.0
var secim := {"arac": 0, "rakip": 5, "zorluk": "normal"}
var istatistik := {"mac": 0, "galibiyet": 0}

var kamera
var ses
var dokunmatik
var vitrin: Node3D
var yumusak: GradientTexture2D

# arayüz
var ui: CanvasLayer
var menu: Control
var hud: Control
var sonuc: Control
var olum_paneli: Control
var kalan_etiket: Label
var can_bar: ProgressBar
var nitro_bar: ProgressBar
var akis: VBoxContainer
var sayac_etiket: Label
var olum_yazi: Label
var sonuc_baslik: Label
var sonuc_liste: VBoxContainer
var istatistik_etiket: Label
var ses_dugme: Button
var arac_aciklama: Label


func _ready() -> void:
	randomize()
	veri = JSON.parse_string(FileAccess.get_file_as_string("res://veri/araclar.json"))
	_istatistik_yukle()
	yumusak = _yumusak_doku()
	_ortam_kur()
	_arena_kur()
	kamera = KameraBetik.new()
	add_child(kamera)
	kamera.current = true
	ses = SesBetik.new()
	ses.oyun = self
	add_child(ses)
	_arayuz_kur()
	_menuyu_goster()


# ================================================================ sahne
func _ortam_kur() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	var psm := ProceduralSkyMaterial.new()
	psm.sky_top_color = Color("#5f8bbd")
	psm.sky_horizon_color = Color("#c9d3da")
	psm.ground_horizon_color = Color("#a8977f")
	psm.ground_bottom_color = Color("#4a3f33")
	sky.sky_material = psm
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.05
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	var gunes := DirectionalLight3D.new()
	gunes.rotation_degrees = Vector3(-52, -35, 0)
	gunes.light_energy = 1.25
	gunes.shadow_enabled = true
	gunes.directional_shadow_max_distance = 65.0
	gunes.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	add_child(gunes)


func _arena_kur() -> void:
	var arena := ARENA.instantiate()
	add_child(arena)
	malzeme_duzelt(arena)
	var zemin := StaticBody3D.new()
	zemin.add_to_group("zemin")
	add_child(zemin)
	_kutu(zemin, Vector3(0, -0.5, 0), Vector3(200, 1, 200))
	var duvar := StaticBody3D.new()
	var pm := PhysicsMaterial.new()
	pm.friction = 0.25
	pm.bounce = 0.2
	duvar.physics_material_override = pm
	add_child(duvar)
	_kutu(duvar, Vector3(SINIR.x + 0.6, 1.5, 0), Vector3(1.2, 3, 46))
	_kutu(duvar, Vector3(-SINIR.x - 0.6, 1.5, 0), Vector3(1.2, 3, 46))
	_kutu(duvar, Vector3(0, 1.5, SINIR.y + 0.6), Vector3(70, 3, 1.2))
	_kutu(duvar, Vector3(0, 1.5, -SINIR.y - 0.6), Vector3(70, 3, 1.2))
	for l in LASTIKLER:
		var cs := CollisionShape3D.new()
		var cyl := CylinderShape3D.new()
		cyl.radius = l[1]
		cyl.height = 1.4
		cs.shape = cyl
		cs.position = l[0] + Vector3(0, 0.7, 0)
		duvar.add_child(cs)


func _kutu(govde: Node3D, konum: Vector3, boyut: Vector3) -> void:
	var cs := CollisionShape3D.new()
	var b := BoxShape3D.new()
	b.size = boyut
	cs.shape = b
	cs.position = konum
	govde.add_child(cs)


# ---------------------------------------------------------------- yardımcılar
func bul(kok: Node, onek: String) -> Node:
	for c in kok.get_children():
		var n := String(c.name)
		if n == onek or n.begins_with(onek + "_0") or n.begins_with(onek + "."):
			return c
		var r := bul(c, onek)
		if r != null:
			return r
	return null


func mesler(kok: Node) -> Array:
	var sonuc_: Array = []
	if kok is MeshInstance3D:
		sonuc_.append(kok)
	for c in kok.get_children():
		sonuc_.append_array(mesler(c))
	return sonuc_


func malzeme_duzelt(kok: Node) -> void:
	## glTF köşe rengini (kir, pas, zemin rengi) taban rengiyle çarp.
	for mi in mesler(kok):
		if mi.mesh == null:
			continue
		for i in mi.mesh.get_surface_count():
			if mi.mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
				var m = mi.mesh.surface_get_material(i)
				if m is StandardMaterial3D:
					m.vertex_color_use_as_albedo = true


func _yumusak_doku() -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var t := GradientTexture2D.new()
	t.gradient = g
	t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5)
	t.fill_to = Vector2(0.5, 0.0)
	t.width = 64
	t.height = 64
	return t


func _rampa(renkler: Array) -> Gradient:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array()
	g.colors = PackedColorArray()
	for i in renkler.size():
		g.add_point(float(i) / (renkler.size() - 1), renkler[i])
	return g


func _egri(a: float, b: float) -> Curve:
	var c := Curve.new()
	c.add_point(Vector2(0, a))
	c.add_point(Vector2(1, b))
	return c


func parcacik(tur: String) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	var q := QuadMesh.new()
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = yumusak
	p.local_coords = false
	p.direction = Vector3.UP
	match tur:
		"duman":
			q.size = Vector2(1.1, 1.1)
			p.amount = 22
			p.lifetime = 1.9
			p.spread = 20.0
			p.initial_velocity_min = 1.0
			p.initial_velocity_max = 2.2
			p.gravity = Vector3(0, 1.0, 0)
			p.scale_amount_curve = _egri(0.5, 2.2)
			p.color_ramp = _rampa([Color(0.22, 0.2, 0.19, 0.6), Color(0.3, 0.28, 0.26, 0.0)])
		"ates":
			q.size = Vector2(0.8, 0.8)
			m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			p.amount = 18
			p.lifetime = 0.5
			p.spread = 25.0
			p.initial_velocity_min = 0.6
			p.initial_velocity_max = 1.6
			p.gravity = Vector3(0, 3.0, 0)
			p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
			p.emission_sphere_radius = 0.25
			p.scale_amount_curve = _egri(1.0, 0.3)
			p.color_ramp = _rampa([Color(1, 0.85, 0.45, 1), Color(1, 0.4, 0.1, 0.7), Color(0.3, 0.1, 0.05, 0)])
		"kivilcim":
			q.size = Vector2(0.12, 0.12)
			m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			p.amount = 28
			p.lifetime = 0.45
			p.one_shot = true
			p.explosiveness = 1.0
			p.spread = 180.0
			p.initial_velocity_min = 4.0
			p.initial_velocity_max = 11.0
			p.gravity = Vector3(0, -9.8, 0)
			p.color_ramp = _rampa([Color(1, 0.95, 0.6, 1), Color(1, 0.6, 0.15, 1), Color(1, 0.3, 0.05, 0)])
		"patlama":
			q.size = Vector2(1.8, 1.8)
			m.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			p.amount = 40
			p.lifetime = 0.9
			p.one_shot = true
			p.explosiveness = 0.95
			p.spread = 180.0
			p.initial_velocity_min = 3.0
			p.initial_velocity_max = 9.0
			p.gravity = Vector3(0, 2.0, 0)
			p.scale_amount_curve = _egri(1.0, 2.0)
			p.color_ramp = _rampa([Color(1, 0.9, 0.55, 1), Color(1, 0.45, 0.1, 0.8), Color(0.2, 0.1, 0.05, 0)])
		"toz":
			q.size = Vector2(1.6, 1.6)
			p.amount = 30
			p.lifetime = 1.4
			p.one_shot = true
			p.explosiveness = 0.9
			p.spread = 180.0
			p.initial_velocity_min = 1.0
			p.initial_velocity_max = 4.0
			p.gravity = Vector3(0, 0.5, 0)
			p.scale_amount_curve = _egri(0.7, 2.5)
			p.color_ramp = _rampa([Color(0.18, 0.15, 0.13, 0.7), Color(0.25, 0.22, 0.2, 0)])
	q.material = m
	p.mesh = q
	return p


func _tek_seferlik(tur: String, konum: Vector3, adet: int = -1) -> void:
	var p := parcacik(tur)
	if adet > 0:
		p.amount = adet
	add_child(p)
	p.global_position = konum
	p.emitting = true
	get_tree().create_timer(p.lifetime + 0.6).timeout.connect(p.queue_free)


func kivilcim(konum: Vector3, guc: float) -> void:
	_tek_seferlik("kivilcim", konum, clampi(int(guc * 3.0), 8, 40))


func patlama(konum: Vector3, oyuncu_mu: bool) -> void:
	_tek_seferlik("patlama", konum)
	_tek_seferlik("toz", konum)
	var isik := OmniLight3D.new()
	isik.light_color = Color(1, 0.6, 0.25)
	isik.omni_range = 14.0
	isik.light_energy = 8.0
	add_child(isik)
	isik.global_position = konum + Vector3.UP
	var tw := create_tween()
	tw.tween_property(isik, "light_energy", 0.0, 0.7)
	tw.tween_callback(isik.queue_free)
	ses.patlama(konum)
	var yakin: bool = oyuncu != null and is_instance_valid(oyuncu) and oyuncu.global_position.distance_to(konum) < 18.0
	if oyuncu_mu or yakin:
		kamera.sars(0.8 if oyuncu_mu else 0.35)


func enkaz_ekle(rb: Node) -> void:
	enkazlar.append(rb)
	while enkazlar.size() > 24:
		var e = enkazlar.pop_front()
		if is_instance_valid(e):
			e.queue_free()


# ================================================================ maç akışı
func _temizle() -> void:
	for a in araclar:
		if is_instance_valid(a):
			a.queue_free()
	araclar.clear()
	for p in toplanabilirler:
		if is_instance_valid(p):
			p.queue_free()
	toplanabilirler.clear()
	for e in enkazlar:
		if is_instance_valid(e):
			e.queue_free()
	enkazlar.clear()
	oyuncu = null
	for c in akis.get_children():
		c.queue_free()


func mac_baslat() -> void:
	_temizle()
	_istatistik_kaydet()
	if vitrin:
		vitrin.queue_free()
		vitrin = null
	var z: Dictionary = ZORLUKLAR[secim["zorluk"]]
	var n: int = 1 + secim["rakip"]
	var oyuncu_id: String = ARAC_IDLERI[secim["arac"]]
	var kullanim := {oyuncu_id: 1}
	var ek := 0
	var bas := randf() * TAU
	for i in n:
		var aci := bas + i * TAU / n
		var konum := Vector3(cos(aci) * 24.0, 0.4, sin(aci) * 13.5)
		var mid := oyuncu_id
		var ad := "Sen"
		var renk = null
		if i > 0:
			mid = ARAC_IDLERI[(secim["arac"] + i) % 4]
			if kullanim.get(mid, 0) == 0:
				ad = veri["araclar"][mid]["ad"]
			else:
				ad = EK_ADLAR[ek % EK_ADLAR.size()]
				renk = EK_RENKLER[ek % EK_RENKLER.size()]
				ek += 1
			kullanim[mid] = kullanim.get(mid, 0) + 1
		var a = AracBetik.new()
		add_child(a)
		a.kur(self, MODELLER[mid], veri["araclar"][mid], ad, renk, i == 0, z)
		a.global_position = konum
		a.look_at(Vector3(0, konum.y, 0), Vector3.UP)
		a.rotate_object_local(Vector3.UP, PI)
		a.reset_physics_interpolation()
		a.hurdaya_dondu.connect(_hurdaya_dondu)
		araclar.append(a)
		if i == 0:
			oyuncu = a
	kamera.takip_et(oyuncu)
	durum = "geri_sayim"
	geri_sayim = 3.5
	mac_zamani = 0.0
	toplanabilir_sayac = 6.0
	menu.visible = false
	sonuc.visible = false
	olum_paneli.visible = false
	hud.visible = true
	dokunmatik.visible = _dokunmatik_mi()
	dokunmatik.birak()


func _physics_process(delta: float) -> void:
	if durum == "geri_sayim":
		geri_sayim -= delta
		if geri_sayim <= 0.0:
			durum = "oyun"
	elif durum == "oyun" or durum == "bitis":
		mac_zamani += delta
		toplanabilir_sayac -= delta
		if toplanabilir_sayac <= 0.0:
			if toplanabilirler.size() < 3:
				_toplanabilir_ekle()
			toplanabilir_sayac = randf_range(8.0, 12.0)
		if durum == "bitis":
			bitis_sayac -= delta
			if bitis_sayac <= 0.0:
				_sonucu_goster()


func _hurdaya_dondu(arac, katil) -> void:
	var kalan := _canli_sayisi()
	arac.sira = kalan + 1
	var kim: String = "Sen" if arac.oyuncu else arac.ad
	if katil != null:
		if katil.oyuncu:
			_akis_ekle("Hurdaya çevirdin: %s" % kim)
		elif arac.oyuncu:
			_akis_ekle("%s seni hurdaya çevirdi" % katil.ad)
		else:
			_akis_ekle("%s hurdaya çevirdi: %s" % [katil.ad, kim])
	else:
		_akis_ekle("%s hurdaya döndü" % kim)
	if arac.oyuncu and kalan > 1:
		olum_yazi.text = "Hurdaya döndün. %d. oldun." % arac.sira
		olum_paneli.visible = true
		dokunmatik.visible = false
		kamera.mod = "yorunge"
	if kalan <= 1 and durum == "oyun":
		durum = "bitis"
		bitis_sayac = 2.2


func _canli_sayisi() -> int:
	var n := 0
	for a in araclar:
		if a.canli:
			n += 1
	return n


func _sonucu_goster() -> void:
	durum = "sonuc"
	var kazanan = null
	for a in araclar:
		if a.canli:
			kazanan = a
			a.sira = 1
	istatistik["mac"] += 1
	if kazanan != null and kazanan.oyuncu:
		istatistik["galibiyet"] += 1
	_istatistik_kaydet()
	if kazanan == null:
		sonuc_baslik.text = "Herkes hurda oldu"
	elif kazanan.oyuncu:
		sonuc_baslik.text = "Sona sen kaldın!"
	else:
		sonuc_baslik.text = "%s kazandı" % kazanan.ad
	for c in sonuc_liste.get_children():
		c.queue_free()
	var sirali := araclar.duplicate()
	sirali.sort_custom(func(a, b): return a.sira < b.sira)
	for a in sirali:
		var satir := HBoxContainer.new()
		satir.add_theme_constant_override("separation", 18)
		var s := _etiket("%d." % a.sira, 30, SARI if a.sira == 1 else Color("#b9a68b"))
		s.custom_minimum_size.x = 56
		satir.add_child(s)
		var ad := _etiket("Sen" if a.oyuncu else a.ad, 30, SARI if a.oyuncu else TEBESIR)
		ad.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		satir.add_child(ad)
		satir.add_child(_etiket("%d hurda" % a.lesler, 26, Color("#b9a68b")))
		sonuc_liste.add_child(satir)
	hud.visible = false
	dokunmatik.visible = false
	olum_paneli.visible = false
	sonuc.visible = true


func _menuyu_goster() -> void:
	_temizle()
	durum = "menu"
	hud.visible = false
	sonuc.visible = false
	olum_paneli.visible = false
	dokunmatik.visible = false
	menu.visible = true
	_vitrini_guncelle()
	_istatistik_yaz()


func _vitrini_guncelle() -> void:
	if vitrin:
		vitrin.queue_free()
	var id: String = ARAC_IDLERI[secim["arac"]]
	vitrin = MODELLER[id].instantiate()
	add_child(vitrin)
	malzeme_duzelt(vitrin)
	vitrin.position = kamera.vitrin_merkez - Vector3(0, 0.8, 0)
	kamera.mod = "vitrin"
	var v: Dictionary = veri["araclar"][id]
	arac_aciklama.text = "%s · %s · %d kg" % [v["ad"], v["tip"], int(v["kutle_kg"])]


func _process(delta: float) -> void:
	for p in toplanabilirler:
		if is_instance_valid(p):
			var m: Node3D = p.get_child(1)
			m.rotate_y(delta * 1.6)
			m.position.y = 0.25 + sin(Time.get_ticks_msec() * 0.004) * 0.15
	if hud.visible and oyuncu != null and is_instance_valid(oyuncu):
		kalan_etiket.text = "Kalan  %d" % _canli_sayisi()
		can_bar.value = oyuncu.can
		nitro_bar.value = oyuncu.nitro
		dokunmatik.nitro_dolu = oyuncu.nitro / 100.0
		var fs: StyleBoxFlat = can_bar.get_theme_stylebox("fill")
		fs.bg_color = Color("#6fcf5b") if oyuncu.can > 35.0 else Color("#e0543a")
		if durum == "geri_sayim":
			sayac_etiket.text = str(int(ceil(geri_sayim)))
		elif durum == "oyun" and mac_zamani < 0.8:
			sayac_etiket.text = "VUR!"
		else:
			sayac_etiket.text = ""


# ---------------------------------------------------------------- toplanabilirler
func _toplanabilir_ekle() -> void:
	var tur := "onarim" if randf() < 0.6 else "nitro"
	for deneme in 30:
		var p := Vector3(randf_range(-28, 28), 0, randf_range(-16, 16))
		var uygun := true
		for l in LASTIKLER:
			if p.distance_to(l[0]) < l[1] + 3.0:
				uygun = false
		for a in araclar:
			if a.global_position.distance_to(p) < 6.0:
				uygun = false
		if not uygun:
			continue
		var alan := Area3D.new()
		add_child(alan)
		alan.global_position = p
		var cs := CollisionShape3D.new()
		var sp := SphereShape3D.new()
		sp.radius = 1.7
		cs.shape = sp
		cs.position.y = 0.8
		alan.add_child(cs)
		var m: Node3D = (ONARIM if tur == "onarim" else NITRO).instantiate()
		malzeme_duzelt(m)
		alan.add_child(m)
		alan.set_meta("tur", tur)
		alan.body_entered.connect(_toplandi.bind(alan))
		toplanabilirler.append(alan)
		_tek_seferlik("toz", p + Vector3.UP * 0.3, 12)
		return


func _toplandi(govde, alan) -> void:
	if not is_instance_valid(alan) or not (govde is AracBetik) or not govde.canli:
		return
	if alan.get_meta("tur") == "onarim":
		govde.onar(28.0)
	else:
		govde.nitro = 100.0
	if govde.oyuncu:
		ses.toplama()
		_akis_ekle("Gövde onarıldı +28" if alan.get_meta("tur") == "onarim" else "Nitro doldu")
	toplanabilirler.erase(alan)
	alan.queue_free()


# ================================================================ arayüz
func _dokunmatik_mi() -> bool:
	return DisplayServer.is_touchscreen_available() or OS.has_feature("mobile")


func _etiket(yazi: String, boy: int, renk: Color = TEBESIR) -> Label:
	var l := Label.new()
	l.text = yazi
	l.add_theme_font_size_override("font_size", boy)
	l.add_theme_color_override("font_color", renk)
	return l


func _kutu_stil(renk: Color, kenar: Color = Color(0, 0, 0, 0), yaricap: int = 8) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = renk
	s.border_color = kenar
	s.set_border_width_all(2 if kenar.a > 0.0 else 0)
	s.set_corner_radius_all(yaricap)
	s.content_margin_left = 18
	s.content_margin_right = 18
	s.content_margin_top = 10
	s.content_margin_bottom = 10
	return s


func _tema() -> Theme:
	var t := Theme.new()
	t.default_font_size = 28
	t.set_color("font_color", "Label", TEBESIR)
	t.set_stylebox("normal", "Button", _kutu_stil(Color("#1c150f"), Color("#3d2f22")))
	t.set_stylebox("hover", "Button", _kutu_stil(Color("#2a2017"), Color("#6b5640")))
	t.set_stylebox("pressed", "Button", _kutu_stil(SARI, SARI))
	t.set_stylebox("hover_pressed", "Button", _kutu_stil(SARI, SARI))
	t.set_stylebox("focus", "Button", _kutu_stil(Color(0, 0, 0, 0), SARI))
	t.set_stylebox("disabled", "Button", _kutu_stil(Color("#1c150f"), Color("#3d2f22")))
	t.set_color("font_color", "Button", TEBESIR)
	t.set_color("font_hover_color", "Button", TEBESIR)
	t.set_color("font_pressed_color", "Button", KOYU)
	t.set_color("font_hover_pressed_color", "Button", KOYU)
	t.set_color("font_focus_color", "Button", TEBESIR)
	t.set_stylebox("panel", "PanelContainer", _kutu_stil(Color(0.14, 0.105, 0.075, 0.93), Color("#3d2f22"), 10))
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(0.09, 0.07, 0.05, 0.8)
	bg.set_corner_radius_all(4)
	t.set_stylebox("background", "ProgressBar", bg)
	t.set_font_size("font_size", "ProgressBar", 1)
	return t


func _dugme(yazi: String, boy: int, cagri: Callable) -> Button:
	var b := Button.new()
	b.text = yazi
	b.add_theme_font_size_override("font_size", boy)
	b.pressed.connect(cagri)
	return b


func _secim_satiri(baslik: String, secenekler: Array, secili: int, cagri: Callable) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 6)
	v.add_child(_etiket(baslik.to_upper(), 20, Color("#b9a68b")))
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 8)
	var grup := ButtonGroup.new()
	for i in secenekler.size():
		var b := Button.new()
		b.text = secenekler[i]
		b.toggle_mode = true
		b.button_group = grup
		b.button_pressed = i == secili
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size.y = 58
		b.pressed.connect(cagri.bind(i))
		h.add_child(b)
	v.add_child(h)
	return v


func _arayuz_kur() -> void:
	ui = CanvasLayer.new()
	add_child(ui)
	var kok := Control.new()
	kok.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	kok.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kok.theme = _tema()
	ui.add_child(kok)

	# dokunmatik kontroller
	dokunmatik = DokunmatikBetik.new()
	kok.add_child(dokunmatik)

	# HUD
	hud = Control.new()
	hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kok.add_child(hud)
	var sol_ust := VBoxContainer.new()
	sol_ust.position = Vector2(24, 18)
	sol_ust.custom_minimum_size.x = 300
	sol_ust.add_theme_constant_override("separation", 6)
	hud.add_child(sol_ust)
	kalan_etiket = _etiket("Kalan", 30, SARI)
	sol_ust.add_child(kalan_etiket)
	can_bar = _bar(Color("#6fcf5b"))
	sol_ust.add_child(_etiketli("GÖVDE", can_bar))
	nitro_bar = _bar(Color("#4fb3ff"))
	sol_ust.add_child(_etiketli("NİTRO", nitro_bar))
	akis = VBoxContainer.new()
	akis.set_anchors_preset(Control.PRESET_CENTER_TOP)
	akis.position = Vector2(-260, 18)
	akis.custom_minimum_size = Vector2(520, 0)
	akis.alignment = BoxContainer.ALIGNMENT_BEGIN
	hud.add_child(akis)
	var menu_d := _dugme("II", 28, _menuyu_goster)
	menu_d.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	menu_d.position = Vector2(-96, 18)
	menu_d.custom_minimum_size = Vector2(72, 60)
	hud.add_child(menu_d)
	sayac_etiket = _etiket("", 140, SARI)
	sayac_etiket.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	sayac_etiket.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	sayac_etiket.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	sayac_etiket.add_theme_color_override("font_outline_color", Color.BLACK)
	sayac_etiket.add_theme_constant_override("outline_size", 18)
	sayac_etiket.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hud.add_child(sayac_etiket)

	# ölüm paneli
	olum_paneli = PanelContainer.new()
	olum_paneli.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	olum_paneli.position = Vector2(-330, -190)
	olum_paneli.custom_minimum_size = Vector2(660, 0)
	kok.add_child(olum_paneli)
	var ov := VBoxContainer.new()
	ov.add_theme_constant_override("separation", 12)
	olum_paneli.add_child(ov)
	olum_yazi = _etiket("Hurdaya döndün.", 34)
	olum_yazi.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ov.add_child(olum_yazi)
	var oh := HBoxContainer.new()
	oh.add_theme_constant_override("separation", 12)
	ov.add_child(oh)
	for d in [_dugme("Yeniden başla", 30, mac_baslat), _dugme("Menü", 30, _menuyu_goster)]:
		d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		d.custom_minimum_size.y = 68
		oh.add_child(d)

	# menü
	menu = Control.new()
	menu.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	menu.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kok.add_child(menu)
	var panel := PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_LEFT_WIDE)
	panel.offset_left = 28
	panel.offset_top = 24
	panel.offset_bottom = -24
	panel.custom_minimum_size.x = 620
	menu.add_child(panel)
	var kaydir := ScrollContainer.new()
	kaydir.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	panel.add_child(kaydir)
	var mv := VBoxContainer.new()
	mv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mv.add_theme_constant_override("separation", 16)
	kaydir.add_child(mv)
	var serit := ColorRect.new()
	serit.color = SARI
	serit.custom_minimum_size.y = 8
	mv.add_child(serit)
	var baslik := _etiket("HURDA ARENA", 64, SARI)
	baslik.add_theme_color_override("font_outline_color", KOYU)
	baslik.add_theme_constant_override("outline_size", 10)
	mv.add_child(baslik)
	mv.add_child(_etiket("Rakiplerine çarp, gövdeni koru. Sona kalan kazanır.", 22, Color("#b9a68b")))
	var adlar: Array = []
	for id in ARAC_IDLERI:
		adlar.append(veri["araclar"][id]["ad"])
	mv.add_child(_secim_satiri("Aracın", adlar, secim["arac"], func(i):
		secim["arac"] = i
		_vitrini_guncelle()))
	arac_aciklama = _etiket("", 22, Color("#b9a68b"))
	mv.add_child(arac_aciklama)
	mv.add_child(_secim_satiri("Rakip sayısı", ["3", "5", "7"], [3, 5, 7].find(secim["rakip"]), func(i): secim["rakip"] = [3, 5, 7][i]))
	mv.add_child(_secim_satiri("Zorluk", ["Kolay", "Normal", "Zor"], ["kolay", "normal", "zor"].find(secim["zorluk"]), func(i): secim["zorluk"] = ["kolay", "normal", "zor"][i]))
	var basla := _dugme("ARENAYA GİR", 36, mac_baslat)
	basla.custom_minimum_size.y = 84
	basla.add_theme_stylebox_override("normal", _kutu_stil(SARI, SARI))
	basla.add_theme_stylebox_override("hover", _kutu_stil(Color("#ffd451"), SARI))
	basla.add_theme_color_override("font_color", KOYU)
	basla.add_theme_color_override("font_hover_color", KOYU)
	mv.add_child(basla)
	var alt := HBoxContainer.new()
	alt.add_theme_constant_override("separation", 12)
	mv.add_child(alt)
	ses_dugme = _dugme("Ses açık", 22, func():
		ses.sessiz = not ses.sessiz
		ses_dugme.text = "Ses kapalı" if ses.sessiz else "Ses açık")
	alt.add_child(ses_dugme)
	istatistik_etiket = _etiket("", 22, Color("#b9a68b"))
	istatistik_etiket.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	istatistik_etiket.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	alt.add_child(istatistik_etiket)

	# sonuç
	sonuc = Control.new()
	sonuc.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	sonuc.mouse_filter = Control.MOUSE_FILTER_IGNORE
	kok.add_child(sonuc)
	var sp := PanelContainer.new()
	sp.set_anchors_preset(Control.PRESET_CENTER)
	sp.custom_minimum_size = Vector2(640, 0)
	sp.position = Vector2(-320, -300)
	sonuc.add_child(sp)
	var sv := VBoxContainer.new()
	sv.add_theme_constant_override("separation", 12)
	sp.add_child(sv)
	var serit2 := ColorRect.new()
	serit2.color = SARI
	serit2.custom_minimum_size.y = 8
	sv.add_child(serit2)
	sonuc_baslik = _etiket("", 48, SARI)
	sv.add_child(sonuc_baslik)
	sonuc_liste = VBoxContainer.new()
	sv.add_child(sonuc_liste)
	var sh := HBoxContainer.new()
	sh.add_theme_constant_override("separation", 12)
	sv.add_child(sh)
	for d in [_dugme("Tekrar oyna", 30, mac_baslat), _dugme("Menü", 30, _menuyu_goster)]:
		d.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		d.custom_minimum_size.y = 72
		sh.add_child(d)


func _bar(renk: Color) -> ProgressBar:
	var b := ProgressBar.new()
	b.custom_minimum_size = Vector2(220, 16)
	b.show_percentage = false
	b.max_value = 100.0
	b.value = 100.0
	var f := StyleBoxFlat.new()
	f.bg_color = renk
	f.set_corner_radius_all(4)
	b.add_theme_stylebox_override("fill", f)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return b


func _etiketli(yazi: String, c: Control) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 10)
	var l := _etiket(yazi, 20)
	l.custom_minimum_size.x = 76
	h.add_child(l)
	h.add_child(c)
	return h


func _akis_ekle(yazi: String) -> void:
	var l := _etiket(yazi, 24)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 8)
	akis.add_child(l)
	akis.move_child(l, 0)
	while akis.get_child_count() > 3:
		akis.get_child(akis.get_child_count() - 1).free()
	var tw := create_tween()
	tw.tween_interval(3.5)
	tw.tween_property(l, "modulate:a", 0.0, 0.6)
	tw.tween_callback(l.queue_free)


# ---------------------------------------------------------------- kayıt
func _istatistik_yukle() -> void:
	var cf := ConfigFile.new()
	if cf.load("user://hurda.cfg") == OK:
		istatistik["mac"] = cf.get_value("istatistik", "mac", 0)
		istatistik["galibiyet"] = cf.get_value("istatistik", "galibiyet", 0)
		secim["arac"] = cf.get_value("secim", "arac", 0)
		secim["rakip"] = cf.get_value("secim", "rakip", 5)
		secim["zorluk"] = cf.get_value("secim", "zorluk", "normal")


func _istatistik_kaydet() -> void:
	var cf := ConfigFile.new()
	cf.set_value("istatistik", "mac", istatistik["mac"])
	cf.set_value("istatistik", "galibiyet", istatistik["galibiyet"])
	cf.set_value("secim", "arac", secim["arac"])
	cf.set_value("secim", "rakip", secim["rakip"])
	cf.set_value("secim", "zorluk", secim["zorluk"])
	cf.save("user://hurda.cfg")


func _istatistik_yaz() -> void:
	if istatistik["mac"] > 0:
		istatistik_etiket.text = "%d maç · %d galibiyet" % [istatistik["mac"], istatistik["galibiyet"]]
	else:
		istatistik_etiket.text = ""
