extends SceneTree
## Tek araç: motor gücü ve direksiyon yönü ölçümü.
var oyun
var t := 0.0
var a
var bas: Transform3D
var asama := 0
func _initialize() -> void:
	oyun = load("res://sahneler/ana.tscn").instantiate()
	root.add_child(oyun)
func _physics_process(delta: float) -> bool:
	t += delta
	if asama == 0 and t > 0.3:
		a = load("res://betikler/arac.gd").new()
		oyun.add_child(a)
		a.kur(oyun, oyun.MODELLER["tosun"], oyun.veri["araclar"]["tosun"], "deney", null, false, {})
		a.global_position = Vector3(0, 0.3, -15)
		a.reset_physics_interpolation()
		a.set_physics_process(false)
		asama = 1
	elif asama == 1 and t > 1.3:
		bas = a.global_transform
		a.engine_force = a.motor_gucu
		a.brake = 0
		print("engine_force=%.0f mass=%.0f  y=%.2f" % [a.engine_force, a.mass, a.global_position.y])
		asama = 2
	elif asama == 2:
		var v: Vector3 = bas.basis.inverse() * a.linear_velocity
		if int(t * 60) % 30 == 0:
			print("t=%.1f  yerel hız x=%.2f z=%.2f" % [t - 1.3, v.x, v.z])
		if t > 4.3:
			a.steering = 0.4
			bas = a.global_transform
			asama = 3
	elif asama == 3 and t > 5.3:
		var d := bas.basis.z.signed_angle_to(a.global_basis.z, Vector3.UP)
		print("steering=+0.4 1 sn: yön değişimi=%.1f° (pozitif = +X yönüne)" % rad_to_deg(d))
		return true
	return false
