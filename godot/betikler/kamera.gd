extends Camera3D
## Takip kamerası (oyunda) ve vitrin yörüngesi (menüde).

var hedef: Node3D = null
var mod := "vitrin"
var vitrin_merkez := Vector3(0, 0.8, 11.5)
var mesafe := 7.6
var yukseklik := 3.1
var yon := Vector3(0, 0, 1)
var aci := 0.0
var sarsinti := 0.0


func sars(miktar: float) -> void:
	sarsinti = maxf(sarsinti, miktar)


func takip_et(h: Node3D) -> void:
	hedef = h
	mod = "takip"
	yon = h.global_basis.z
	yon.y = 0.0
	yon = yon.normalized()
	global_position = h.global_position - yon * mesafe + Vector3.UP * yukseklik
	reset_physics_interpolation()


func _process(delta: float) -> void:
	if mod == "takip" and hedef != null and is_instance_valid(hedef):
		var tf := hedef.get_global_transform_interpolated()
		var ileri := tf.basis.z
		ileri.y = 0.0
		if ileri.length() > 0.2:
			yon = yon.slerp(ileri.normalized(), clampf(delta * 3.0, 0.0, 1.0)).normalized()
		var hedef_konum := tf.origin - yon * mesafe + Vector3.UP * yukseklik
		global_position = global_position.lerp(hedef_konum, clampf(delta * 6.0, 0.0, 1.0))
		look_at(tf.origin + yon * 3.0 + Vector3.UP * 0.9)
		var nitro: bool = hedef.get("nitro_aktif") == true
		fov = lerpf(fov, 80.0 if nitro else 68.0, clampf(delta * 4.0, 0.0, 1.0))
	elif mod == "vitrin":
		aci += delta * 0.25
		global_position = vitrin_merkez + Vector3(sin(aci) * 7.5, 1.9, cos(aci) * 7.5)
		look_at(vitrin_merkez)
		fov = 55.0
	elif mod == "yorunge":
		aci += delta * 0.1
		global_position = Vector3(sin(aci) * 42.0, 24.0, cos(aci) * 30.0)
		look_at(Vector3.ZERO)
		fov = 60.0
	var taban := -2.6 if mod == "vitrin" else 0.0
	if sarsinti > 0.001:
		v_offset = randf_range(-sarsinti, sarsinti) * 0.5
		h_offset = taban + randf_range(-sarsinti, sarsinti) * 0.5
		sarsinti *= exp(-8.0 * delta)
	else:
		v_offset = 0.0
		h_offset = taban
