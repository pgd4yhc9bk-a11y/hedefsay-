extends Control
## Çoklu dokunuşlu kontroller: solda direksiyon, sağda gaz / fren / nitro.
## Parmak bir düğmeden diğerine kaydırılabilir.

var yon := 0.0      # +1 sol, -1 sağ
var gaz := false
var fren := false
var nitro := false

var dugmeler := {}
var basili := {}    # dokunuş indeksi -> düğme adı
var nitro_dolu := 1.0


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	resized.connect(_yerlesim)
	_yerlesim()


func _yerlesim() -> void:
	var s := size
	var b := s.y * 0.2
	var m := 28.0
	dugmeler = {
		"sol": Rect2(m, s.y - b * 1.3 - m, b * 1.15, b * 1.3),
		"sag": Rect2(m * 1.6 + b * 1.15, s.y - b * 1.3 - m, b * 1.15, b * 1.3),
		"gaz": Rect2(s.x - m - b * 1.25, s.y - b * 1.7 - m, b * 1.25, b * 1.7),
		"fren": Rect2(s.x - m * 1.6 - b * 1.25 - b * 1.05, s.y - b * 1.05 - m, b * 1.05, b * 1.05),
		"nitro": Rect2(s.x - m - b * 1.25, s.y - b * 1.7 - m * 1.6 - b * 0.85, b * 1.25, b * 0.85),
	}
	queue_redraw()


func _hangi(p: Vector2) -> String:
	for ad in dugmeler:
		if dugmeler[ad].grow(14.0).has_point(p):
			return ad
	return ""


func _input(e: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	if e is InputEventScreenTouch:
		if e.pressed:
			basili[e.index] = _hangi(e.position)
		else:
			basili.erase(e.index)
		_guncelle()
	elif e is InputEventScreenDrag:
		basili[e.index] = _hangi(e.position)
		_guncelle()


func birak() -> void:
	basili.clear()
	_guncelle()


func _guncelle() -> void:
	var v := basili.values()
	yon = (1.0 if "sol" in v else 0.0) - (1.0 if "sag" in v else 0.0)
	gaz = "gaz" in v
	fren = "fren" in v
	nitro = "nitro" in v
	queue_redraw()


func _draw() -> void:
	if size.y < 50.0:
		return
	var font := get_theme_default_font()
	var v := basili.values()
	for ad in dugmeler:
		var r: Rect2 = dugmeler[ad]
		var on: bool = ad in v
		var sb := StyleBoxFlat.new()
		sb.set_corner_radius_all(int(r.size.y * 0.18))
		sb.bg_color = Color(0.95, 0.76, 0.19, 0.85) if on else Color(0.09, 0.07, 0.05, 0.45)
		sb.border_color = Color(0.37, 0.7, 1.0, 0.8) if ad == "nitro" else Color(0.95, 0.92, 0.85, 0.45)
		sb.set_border_width_all(3)
		draw_style_box(sb, r)
		var renk := Color(0.09, 0.07, 0.05) if on else Color(0.95, 0.92, 0.85)
		var c := r.get_center()
		var k := r.size.x * 0.22
		match ad:
			"sol":
				draw_colored_polygon(PackedVector2Array([c + Vector2(-k, 0), c + Vector2(k * 0.7, -k), c + Vector2(k * 0.7, k)]), renk)
			"sag":
				draw_colored_polygon(PackedVector2Array([c + Vector2(k, 0), c + Vector2(-k * 0.7, -k), c + Vector2(-k * 0.7, k)]), renk)
			_:
				var yazi: String = {"gaz": "GAZ", "fren": "FREN", "nitro": "NİTRO"}[ad]
				var fs := int(r.size.y * (0.22 if ad != "gaz" else 0.17))
				draw_string(font, Vector2(r.position.x, c.y + fs * 0.35), yazi, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, fs, renk)
		if ad == "nitro":
			var bar := Rect2(r.position + Vector2(10, r.size.y - 12), Vector2((r.size.x - 20) * nitro_dolu, 5))
			draw_rect(bar, Color(0.37, 0.7, 1.0, 0.95))
