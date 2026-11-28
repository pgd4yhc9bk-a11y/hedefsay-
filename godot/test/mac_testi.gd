extends SceneTree
## Ekransız maç testi:
##   godot --headless --fixed-fps 60 --path godot -s res://test/mac_testi.gd
## 1) Oyuncu aracı gaz + sola direksiyonla sürülür: ileri (+Z) ve sola (+X) gitmeli.
## 2) Botlar maçı oynar; hasar, hurdaya dönme ve maç sonu ölçülür.

var oyun
var t := 0.0
var asama := 0
var bas_tf: Transform3D
var hatalar := 0
var son_rapor := 0.0
var hiz_toplam := 0.0
var hiz_sayi := 0
var takili_sure := 0.0


func _initialize() -> void:
	oyun = load("res://sahneler/ana.tscn").instantiate()
	root.add_child(oyun)


func _physics_process(delta: float) -> bool:
	t += delta
	match asama:
		0:
			if t > 0.5:
				oyun.secim["rakip"] = 5
				oyun.secim["zorluk"] = "zor"
				oyun.mac_baslat()
				oyun.geri_sayim = 0.0
				oyun.dokunmatik.visible = true
				asama = 1
		1:
			if t > 1.6:
				var o = oyun.oyuncu
				print("Oyuncu yerde mi: y=%.2f  dik mi: %.2f" % [o.global_position.y, o.global_basis.y.y])
				bas_tf = o.global_transform
				oyun.dokunmatik.gaz = true
				asama = 2
		2:
			if t > 4.6:
				var o = oyun.oyuncu
				var yerel: Vector3 = bas_tf.affine_inverse() * o.global_position
				print("Düz gaz 3 sn: ileri=%.1f m  yan=%.1f m  hız=%.1f m/s" % [yerel.z, yerel.x, o.linear_velocity.length()])
				bas_tf = o.global_transform
				oyun.dokunmatik.yon = 1.0
				asama = 3
		3:
			if t > 5.6:
				var o = oyun.oyuncu
				var ileri0 := bas_tf.basis.z
				var ileri1: Vector3 = o.global_basis.z
				var donus := ileri0.signed_angle_to(ileri1, Vector3.UP)
				var yerel: Vector3 = bas_tf.affine_inverse() * o.global_position
				print("Sola direksiyon 1 sn: dönüş=%.0f°  yan kayma=%.1f m (sol pozitif olmalı)" % [rad_to_deg(donus), yerel.x])
				oyun.dokunmatik.yon = 0.0
				oyun.dokunmatik.gaz = false
				oyun.oyuncu.oyuncu = false   # oyuncuyu da bota çevir, maçı izle
				oyun.oyuncu.z = oyun.ZORLUKLAR["zor"]
				asama = 4
		4:
			for a in oyun.araclar:
				if a.canli:
					hiz_toplam += a.linear_velocity.length()
					hiz_sayi += 1
					if a.linear_velocity.length() < 1.0:
						takili_sure += delta
			if t - son_rapor > 15.0:
				son_rapor = t
				var satirlar := []
				for a in oyun.araclar:
					satirlar.append("%s:%d%s" % [a.ad, int(a.can), "" if a.canli else "✗"])
				for a in [] if true else oyun.araclar:
					var h = a.yz["hedef"]
					print("     %-8s p=(%5.1f,%5.1f,%5.1f) dik=%.2f hız=%.1f gaz=%.1f yön=%.1f geri=%.1f hedef=%s d=%.1f temas=%d" % [a.ad, a.global_position.x, a.global_position.y, a.global_position.z, a.global_basis.y.y, a.linear_velocity.length(), a.girdi_gaz, a.girdi_yon, a.yz["geri"], h.ad if h else "-", a.global_position.distance_to(h.global_position) if h else 0.0, a.get_contact_count()])
				print("   ort. hız=%.1f m/s  yavaş (<1 m/s) oranı=%.0f%%" % [hiz_toplam / maxi(hiz_sayi, 1), 100.0 * takili_sure / maxf(hiz_sayi / 60.0, 0.01)])
				print("t=%3.0f  durum=%s  kalan=%d  %s  enkaz=%d  toplanabilir=%d" % [t, oyun.durum, oyun._canli_sayisi(), " ".join(satirlar), oyun.enkazlar.size(), oyun.toplanabilirler.size()])
			if oyun.durum == "sonuc":
				print("MAÇ BİTTİ t=%.0f sn: %s" % [t, oyun.sonuc_baslik.text])
				for a in oyun.araclar:
					print("  %d. %s  hurda=%d  hasar=%s" % [a.sira, a.ad, a.lesler, str(a.hasar)])
				return true
			if t > 400.0:
				print("ZAMAN AŞIMI: maç bitmedi")
				var tum := []
				for a in oyun.araclar:
					tum.append_array(a.carpisma_kaydi)
				tum.sort()
				print("çarpışma sayısı=%d  dv medyan=%.1f  en büyük=%.1f" % [tum.size(), tum[tum.size() / 2] if tum.size() else 0.0, tum[-1] if tum.size() else 0.0])
				return true
	return false
