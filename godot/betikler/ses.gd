extends Node
## Dosyasız sesler: çarpma ve patlama gürültüleri çalışma anında üretilir,
## oyuncunun motoru AudioStreamGenerator ile sentezlenir.

const HZ := 22050

var oyun
var sessiz := false
var carpma_sesleri: Array = []
var patlama_sesi: AudioStreamWAV
var toplama_sesi: AudioStreamWAV
var motor: AudioStreamPlayer
var uretec: AudioStreamGeneratorPlayback
var faz := 0.0
var faz2 := 0.0
var frekans := 40.0
var siddet := 0.0


func _ready() -> void:
	for i in 3:
		carpma_sesleri.append(_gurultu(0.4, 0.45 + i * 0.18, 0.25))
	patlama_sesi = _gurultu(1.4, 0.2, 0.9)
	toplama_sesi = _ton()
	motor = AudioStreamPlayer.new()
	var gen := AudioStreamGenerator.new()
	gen.mix_rate = HZ
	gen.buffer_length = 0.12
	motor.stream = gen
	motor.volume_db = -8.0
	add_child(motor)
	motor.play()
	uretec = motor.get_stream_playback()


func _gurultu(sure: float, parlaklik: float, gumbur: float) -> AudioStreamWAV:
	var n := int(sure * HZ)
	var data := PackedByteArray()
	data.resize(n * 2)
	var lp := 0.0
	var lp2 := 0.0
	for i in n:
		var t := float(i) / n
		var zarf := pow(1.0 - t, 2.2)
		lp += (randf_range(-1.0, 1.0) - lp) * parlaklik
		lp2 += (lp - lp2) * 0.04
		var s := (lp * 0.8 + lp2 * gumbur * 7.0) * zarf
		data.encode_s16(i * 2, int(clampf(s, -1.0, 1.0) * 30000.0))
	var st := AudioStreamWAV.new()
	st.format = AudioStreamWAV.FORMAT_16_BITS
	st.mix_rate = HZ
	st.stereo = false
	st.data = data
	return st


func _ton() -> AudioStreamWAV:
	var n := int(0.28 * HZ)
	var data := PackedByteArray()
	data.resize(n * 2)
	var f := 0.0
	for i in n:
		var t := float(i) / n
		f += (520.0 + 620.0 * t) / HZ
		var s := sin(f * TAU) * (1.0 - t) * 0.5
		data.encode_s16(i * 2, int(s * 30000.0))
	var st := AudioStreamWAV.new()
	st.format = AudioStreamWAV.FORMAT_16_BITS
	st.mix_rate = HZ
	st.data = data
	return st


func _cal3d(akis: AudioStream, konum: Vector3, db: float, perde: float) -> void:
	if sessiz:
		return
	var p := AudioStreamPlayer3D.new()
	p.stream = akis
	p.volume_db = db
	p.unit_size = 14.0
	p.pitch_scale = perde
	oyun.add_child(p)
	p.global_position = konum
	p.play()
	p.finished.connect(p.queue_free)


func carpma(konum: Vector3, guc: float) -> void:
	_cal3d(carpma_sesleri.pick_random(), konum, linear_to_db(clampf(guc, 0.15, 1.0)) + 4.0, randf_range(0.8, 1.2))


func patlama(konum: Vector3) -> void:
	_cal3d(patlama_sesi, konum, 8.0, randf_range(0.85, 1.0))


func toplama() -> void:
	if sessiz:
		return
	var p := AudioStreamPlayer.new()
	p.stream = toplama_sesi
	p.volume_db = -4.0
	add_child(p)
	p.play()
	p.finished.connect(p.queue_free)


func _process(delta: float) -> void:
	if uretec == null:
		return
	var hedef_f := 38.0
	var hedef_s := 0.0
	var a = oyun.oyuncu
	if a != null and is_instance_valid(a) and a.canli and not sessiz and oyun.durum in ["geri_sayim", "oyun", "bitis"]:
		var h: float = a.linear_velocity.length()
		hedef_f = 38.0 + h * 3.4 + (28.0 if a.nitro_aktif else 0.0)
		hedef_s = 0.16 + absf(a.girdi_gaz) * 0.12
	frekans = lerpf(frekans, hedef_f, clampf(delta * 5.0, 0.0, 1.0))
	siddet = lerpf(siddet, hedef_s, clampf(delta * 4.0, 0.0, 1.0))
	for i in uretec.get_frames_available():
		faz = fmod(faz + frekans / HZ, 1.0)
		faz2 = fmod(faz2 + frekans * 0.5 / HZ, 1.0)
		var s := ((faz * 2.0 - 1.0) * 0.55 + (0.45 if faz2 < 0.5 else -0.45)) * siddet
		uretec.push_frame(Vector2(s, s))
