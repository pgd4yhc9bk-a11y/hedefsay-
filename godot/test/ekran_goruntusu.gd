extends SceneTree
## xvfb-run godot --rendering-driver opengl3 --path godot -s res://test/ekran_goruntusu.gd -- <klasör>
var oyun
var t := 0.0
var asama := 0
var klasor := "user://"

func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		klasor = args[0]
	oyun = load("res://sahneler/ana.tscn").instantiate()
	root.add_child(oyun)

func _cek(ad: String) -> void:
	var img := root.get_viewport().get_texture().get_image()
	img.save_png(klasor.path_join(ad))
	print("kaydedildi: ", ad)

func _process(delta: float) -> bool:
	t += delta
	match asama:
		0:
			if t > 2.5:
				_cek("1_menu.png")
				oyun.secim["rakip"] = 5
				oyun.mac_baslat()
				oyun.dokunmatik.visible = true
				asama = 1
		1:
			if t > 4.0:
				_cek("2_geri_sayim.png")
				asama = 2
		2:
			if oyun.durum == "oyun":
				oyun.dokunmatik.gaz = true
				oyun.dokunmatik.basili = {0: "gaz"}
				oyun.dokunmatik.queue_redraw()
			if t > 9.0:
				_cek("3_oyun.png")
				oyun.oyuncu.oyuncu = false
				oyun.oyuncu.z = oyun.ZORLUKLAR["zor"]
				oyun.dokunmatik.basili = {}
				asama = 3
		3:
			if t > 30.0:
				_cek("4_carpisma.png")
				asama = 4
		4:
			if t > 55.0:
				_cek("5_hasar.png")
				return true
	return false
