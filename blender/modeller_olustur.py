"""Hurda Arena 3B varlıkları: araçlar, arena parçaları, toplanabilirler.

Çalıştırma (Blender 4.2+ / 5.x):
    blender -b -P blender/modeller_olustur.py
veya bpy Python modülüyle:
    python blender/modeller_olustur.py [--render]

Çıktılar bu dosyanın klasörüne yazılır:
    hurda_arena.blend      tüm varlıklar, düzenlemeye hazır
    glb/*.glb              oyun motoru için (Godot, Three.js, Unity)
    araclar.json           tekerlek konumları, ölçüler (oyun kodu için)
    onizleme/*.png         --render verilirse Cycles önizlemeleri

Kurallar:
    1 birim = 1 metre, Z yukarı. Araçların önü -Y yönüne bakar
    (glTF'e +Z ön olarak çıkar; Godot 4.4+ ve Three.js ile uyumlu).
    Araç kökü (boş nesne) yerde, gövde merkezinin altında.
    Tekerleklerin pivotu tekerlek merkezinde, dönme ekseni X.
    Boya malzemesinin adı her araçta "Boya_<ad>": oyunda renk değiştirmek için.
    Gövde ve kabinde 4 hasar şekil anahtarı (glTF morph target):
    Hasar_On, Hasar_Arka, Hasar_Sol, Hasar_Sag (sol = sürücünün solu, +X).
"""
import bpy, bmesh, math, json, os, random, sys
from mathutils import Vector, Matrix, noise

OUT = os.path.dirname(os.path.abspath(__file__))
RENDER = '--render' in sys.argv


# ---------------------------------------------------------------- yardımcılar
def srgb(h):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def clamp(v, a, b):
    return a if v < a else b if v > b else v


MATS = {}


def mat(name, hexcol, rough=.6, metal=0., emit=None):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    try:
        if bpy.app.version < (5, 0, 0):
            m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get('Principled BSDF')
    col = srgb(hexcol)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        b.inputs['Emission Strength'].default_value = 4.0
    m.diffuse_color = (*col, 1)
    MATS[name] = m
    return m


def new_coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def empty(name, coll, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = .6
    e.location = loc
    coll.objects.link(e)
    return e


def mesh_obj(name, bm, mats, coll, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = loc
    if parent:
        ob.parent = parent
    return ob


def faces_of(verts):
    return {f for v in verts for f in v.link_faces}


def add_box(bm, center, size, mi=0, rot=None):
    m = Matrix.Translation(center)
    if rot:
        m = m @ rot
    m = m @ Matrix.Diagonal((*size, 1))
    r = bmesh.ops.create_cube(bm, size=1, matrix=m)
    fs = faces_of(r['verts'])
    for f in fs:
        f.material_index = mi
    return r['verts'], fs


def add_cyl(bm, p1, p2, r, mi=0, seg=10, r2=None):
    p1, p2 = Vector(p1), Vector(p2)
    v = p2 - p1
    rot = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_matrix().to_4x4()
    m = Matrix.Translation((p1 + p2) / 2) @ rot
    res = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg,
                                radius1=r, radius2=r if r2 is None else r2, depth=v.length, matrix=m)
    fs = faces_of(res['verts'])
    for f in fs:
        f.material_index = mi
    return res['verts'], fs


def add_torus(bm, center, R, r, mi=0, seg=14, ring=6, zscale=1.0):
    cx, cy, cz = center
    rows = []
    for i in range(seg):
        a = i / seg * math.tau
        row = []
        for j in range(ring):
            b = j / ring * math.tau
            d = R + r * math.cos(b)
            row.append(bm.verts.new((cx + d * math.cos(a), cy + d * math.sin(a), cz + r * math.sin(b) * zscale)))
        rows.append(row)
    for i in range(seg):
        for j in range(ring):
            f = bm.faces.new((rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]))
            f.material_index = mi


# ---------------------------------------------------------------- araç gövdesi
def densify(stations, n=2):
    """İstasyonlar arasına ara kesitler ekler (hasar şekil anahtarları için yeterli köşe)."""
    out = []
    for a, b in zip(stations, stations[1:]):
        for k in range(n):
            t = k / n
            out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(5)))
    out.append(stations[-1])
    return out


def section(y, w, zb, zt, c):
    zm = (zb + zt) / 2
    return [(-w, y, zb), (w, y, zb), (w, y, zm), (w, y, zt - c), (w - c, y, zt), (-(w - c), y, zt), (-w, y, zt - c), (-w, y, zm)]


def loft_body(stations):
    """stations: (y, yarı_genişlik, alt_z, üst_z, pah) önden (-Y) arkaya."""
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in section(*s)] for s in densify(stations)]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    for f in bm.faces:
        f.material_index = 1 if f.normal.z < -.8 else 0   # 0 Boya, 1 Şasi
        f.smooth = True
    for e in bm.edges:   # yumuşak yüzey, keskin kenarlar korunur
        e.smooth = e.calc_face_angle(math.pi) < math.radians(38)
    return bm


def cabin(bot_y, bot_w, bot_z, top_y, top_w, top_z, frame=.07):
    bm = bmesh.new()
    (y0, y1), (t0, t1) = bot_y, top_y
    v = [bm.verts.new(p) for p in [(-bot_w, y0, bot_z), (bot_w, y0, bot_z), (bot_w, y1, bot_z), (-bot_w, y1, bot_z),
                                   (-top_w, t0, top_z), (top_w, t0, top_z), (top_w, t1, top_z), (-top_w, t1, top_z)]]
    for q in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
        bm.faces.new([v[i] for i in q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    sides = [f for f in bm.faces if f.normal.z < .9]
    bmesh.ops.inset_individual(bm, faces=sides, thickness=frame, depth=-.015)
    for f in bm.faces:
        f.material_index = 0
    for f in sides:
        f.material_index = 2   # Cam
    return bm


def wheel(r, w, seg=14):
    bm = bmesh.new()
    _, fs = add_cyl(bm, (-w / 2, 0, 0), (w / 2, 0, 0), r, mi=0, seg=seg)
    bm.normal_update()
    caps = [f for f in fs if abs(f.normal.x) > .9]
    for f in fs:
        if f not in caps:
            f.smooth = True
    bmesh.ops.inset_individual(bm, faces=caps, thickness=r * .32, depth=-.03)
    for f in caps:
        f.material_index = 1
    # bijon somunları yerine göbek
    for sx in (-1, 1):
        add_cyl(bm, (sx * (w / 2 - .03), 0, 0), (sx * (w / 2 + .01), 0, 0), r * .18, mi=1, seg=8)
    return bm


# ---------------------------------------------------------------- hasar
def damage_keys(ob, yF, yR, w, strength=1.0):
    me = ob.data
    rng = random.Random(ob.name)
    nz = [Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) for _ in me.vertices]
    L = yR - yF
    yc = (yF + yR) / 2
    ob.shape_key_add(name='Basis', from_mix=False)

    def front(co, i):
        t = clamp((yF + .32 * L - co.y) / (.32 * L), 0, 1) ** 1.4
        return co + Vector((-co.x * .08 * t, .42 * t, -.07 * t)) + nz[i] * .06 * t

    def rear(co, i):
        t = clamp((co.y - (yR - .28 * L)) / (.28 * L), 0, 1) ** 1.4
        return co + Vector((-co.x * .06 * t, -.32 * t, -.05 * t)) + nz[i] * .05 * t

    def side(sign):
        def f(co, i):
            across = clamp((sign * co.x - .25 * w) / (.75 * w), 0, 1)
            along = max(0., 1 - ((co.y - yc) / (.42 * L)) ** 2)
            t = across * along
            return co + Vector((-sign * .3 * t, 0, -.04 * t)) + nz[i] * .05 * t
        return f

    for name, fn in [('Hasar_On', front), ('Hasar_Arka', rear), ('Hasar_Sol', side(1)), ('Hasar_Sag', side(-1))]:
        sk = ob.shape_key_add(name=name, from_mix=False)
        for i, v in enumerate(me.vertices):
            base = v.co.copy()
            sk.data[i].co = base.lerp(fn(base.copy(), i), strength)


# ---------------------------------------------------------------- araç tanımları
CARS = [
    dict(id='tosun', name='Tosun', kind='Sedan', paint='#c8372a',
         st=[(-2.15, .82, .40, .78, .12), (-2.0, .92, .32, .86, .12), (-1.5, .95, .30, .93, .12), (-.7, .95, .30, 1.0, .12),
             (.5, .95, .30, 1.0, .12), (1.6, .95, .30, .99, .12), (2.0, .93, .32, .96, .12), (2.15, .86, .40, .90, .12)],
         cab=((-.65, 1.25), .88, .98, (-.05, .95), .72, 1.48),
         wheel=dict(r=.36, w=.27, x=.83, yf=-1.35, yr=1.35), mass=1300, extras=['ram', 'roofnum']),
    dict(id='pasli', name='Paslı', kind='Kamyonet', paint='#b8692e',
         st=[(-2.4, .84, .45, .86, .1), (-2.25, .94, .38, .95, .1), (-1.6, .96, .36, 1.02, .1), (-.8, .96, .36, 1.05, .1),
             (.5, .96, .36, 1.0, .08), (2.2, .96, .36, 1.0, .08), (2.4, .9, .45, .96, .08)],
         cab=((-.95, .4), .9, 1.03, (-.45, .32), .8, 1.66),
         wheel=dict(r=.40, w=.30, x=.86, yf=-1.55, yr=1.55), mass=1700, extras=['bed', 'rust', 'stack']),
    dict(id='bickin', name='Bıçkın', kind='Spor', paint='#2f7fd0',
         st=[(-2.05, .84, .30, .58, .1), (-1.9, .94, .25, .64, .1), (-1.2, .97, .25, .72, .12), (-.4, .97, .25, .78, .12),
             (.8, .97, .25, .80, .12), (1.7, .96, .26, .80, .12), (2.05, .9, .32, .76, .1)],
         cab=((-.45, 1.3), .86, .76, (.15, 1.0), .66, 1.18),
         wheel=dict(r=.34, w=.30, x=.85, yf=-1.3, yr=1.32), mass=1150, extras=['spoiler', 'pipes', 'roofnum']),
    dict(id='kocabas', name='Kocabaş', kind='Arazi', paint='#6b7f2e',
         st=[(-2.2, .9, .50, 1.0, .1), (-2.05, .98, .44, 1.08, .1), (-1.4, .98, .42, 1.12, .1), (.5, .98, .42, 1.12, .1),
             (1.9, .98, .42, 1.12, .1), (2.2, .94, .48, 1.08, .1)],
         cab=((-.8, 2.08), .93, 1.10, (-.4, 1.98), .86, 1.88),
         wheel=dict(r=.45, w=.34, x=.88, yf=-1.4, yr=1.45), mass=2100, extras=['bullbar', 'lightbar', 'spare']),
]


def build_car(spec, coll):
    pid = spec['name']
    paint = mat('Boya_' + spec['id'], spec['paint'], rough=.45, metal=.25)
    sasi = mat('Sasi', '#1d1a18', .8)
    cam = mat('Cam', '#1a2733', .12, .2)
    lastik = mat('Lastik', '#151313', .9)
    jant = mat('Jant', '#8d8f93', .35, .9)
    celik = mat('Celik', '#55585c', .45, .8)
    far = mat('Far', '#fff1b8', .2, emit='#fff1b8')
    stop = mat('Stop', '#b3160c', .3, emit='#ff2a12')
    beyaz = mat('Beyaz', '#efe9dc', .5)
    pas = mat('Pas', '#6b3a1c', .95)

    root = empty('Arac_' + spec['id'], coll)
    st = spec['st']
    yF, yR = st[0][0], st[-1][0]
    w = max(s[1] for s in st)
    zt_front = st[1][3]
    zt_rear = st[-2][3]

    body = mesh_obj('Govde', loft_body(st), [paint, sasi], coll, root)
    damage_keys(body, yF, yR, w)

    cb, cbw, cbz, ct, ctw, ctz = spec['cab']
    cab = mesh_obj('Kabin', cabin(cb, cbw, cbz, ct, ctw, ctz), [paint, sasi, cam], coll, root)
    damage_keys(cab, yF, yR, w, strength=.6)

    # tamponlar (oyunda kopabilen ayrı parçalar)
    zb0 = st[0][2]
    for nm, y, s in [('Tampon_On', yF - .04, 1), ('Tampon_Arka', yR + .04, -1)]:
        bm = bmesh.new()
        add_box(bm, (0, 0, 0), (2 * w * .97, .2, .2))
        for sx in (-1, 1):
            add_box(bm, (sx * (w * .97 - .05), s * .12, 0), (.1, .22, .2))
        mesh_obj(nm, bm, [celik if 'ram' in spec['extras'] or 'bullbar' in spec['extras'] else sasi], coll, root, (0, y, zb0 + .08))

    # farlar, stoplar, ızgara
    bm = bmesh.new()
    for sx in (-1, 1):
        add_box(bm, (sx * (w - .22), yF - .005, zt_front - .14), (.3, .04, .11))
    mesh_obj('Farlar', bm, [far], coll, root)
    bm = bmesh.new()
    for sx in (-1, 1):
        add_box(bm, (sx * (w - .2), yR + .005, zt_rear - .14), (.26, .04, .1))
    mesh_obj('Stoplar', bm, [stop], coll, root)
    bm = bmesh.new()
    add_box(bm, (0, yF - .005, (zt_front + zb0) / 2), (w * .9, .04, (zt_front - zb0) * .45))
    for k in range(-3, 4):
        add_box(bm, (k * w * .12, yF - .03, (zt_front + zb0) / 2), (.03, .04, (zt_front - zb0) * .42), 1)
    mesh_obj('Izgara', bm, [sasi, celik], coll, root)

    # tekerlekler
    wh = spec['wheel']
    for nm, sx, y in [('Teker_OnSol', 1, wh['yf']), ('Teker_OnSag', -1, wh['yf']), ('Teker_ArkaSol', 1, wh['yr']), ('Teker_ArkaSag', -1, wh['yr'])]:
        mesh_obj(nm, wheel(wh['r'], wh['w']), [lastik, jant], coll, root, (sx * wh['x'], y, wh['r']))

    # karaktere özel parçalar
    ex = spec['extras']
    if 'ram' in ex:
        bm = bmesh.new()
        rot = Matrix.Rotation(math.radians(-22), 4, 'X')
        add_box(bm, (0, 0, 0), (2 * w * .95, .07, .5), rot=rot)
        for sx in (-.55, .55):
            add_cyl(bm, (sx, .12, -.05), (sx, .45, -.02), .04, seg=6)
        mesh_obj('Koc_Plakasi', bm, [celik], coll, root, (0, yF - .3, .5))
    if 'roofnum' in ex:
        bm = bmesh.new()
        add_cyl(bm, (0, 0, 0), (0, 0, .012), .26, seg=16)
        mesh_obj('Tavan_Numarasi', bm, [beyaz], coll, root, (0, (ct[0] + ct[1]) / 2, ctz))
    if 'bed' in ex:
        bm = bmesh.new()
        y0, y1 = cb[1] + .08, yR - .05
        top = st[-2][3]
        for sx in (-1, 1):
            add_box(bm, (sx * (w - .05), (y0 + y1) / 2, top + .18), (.08, y1 - y0, .36))
        add_box(bm, (0, y1, top + .18), (2 * w - .02, .08, .36))
        add_box(bm, (0, y0, top + .14), (2 * w - .02, .08, .28))
        mesh_obj('Kasa', bm, [paint], coll, root)
        bm = bmesh.new()
        add_box(bm, (.15, (y0 + y1) / 2 + .2, top + .17), (.9, .55, .32), rot=Matrix.Rotation(.3, 4, 'Z'))
        mesh_obj('Kasa_Yuk', bm, [mat('Ahsap', '#7a5532', .9)], coll, root)
    if 'rust' in ex:
        bm = bmesh.new()
        rng = random.Random(7)
        for _ in range(7):
            sx = rng.choice((-1, 1))
            y = rng.uniform(yF + .6, yR - .6)
            add_box(bm, (sx * (w + .004), y, rng.uniform(.45, .85)), (.01, rng.uniform(.25, .6), rng.uniform(.15, .3)))
        add_box(bm, (0, rng.uniform(-1.5, -1.0), st[2][3] + .003), (rng.uniform(.4, .8), .5, .01))
        mesh_obj('Pas_Lekeleri', bm, [pas], coll, root)
    if 'stack' in ex:
        bm = bmesh.new()
        add_cyl(bm, (-w + .12, cb[1] - .05, .9), (-w + .12, cb[1] - .05, 2.0), .06, seg=8)
        mesh_obj('Egzoz_Bacasi', bm, [celik], coll, root)
    if 'spoiler' in ex:
        bm = bmesh.new()
        add_box(bm, (0, yR - .15, zt_rear + .32), (2 * w * .92, .32, .05), rot=Matrix.Rotation(math.radians(-8), 4, 'X'))
        for sx in (-1, 1):
            add_box(bm, (sx * w * .55, yR - .12, zt_rear + .16), (.05, .14, .3))
            add_box(bm, (sx * w * .92, yR - .15, zt_rear + .3), (.03, .38, .2))
        mesh_obj('Kanat', bm, [sasi], coll, root)
    if 'pipes' in ex:
        bm = bmesh.new()
        for sx in (-1, 1):
            add_cyl(bm, (sx * .45, yR - .1, .32), (sx * .45, yR + .12, .32), .06, seg=10)
        mesh_obj('Egzozlar', bm, [celik], coll, root)
    if 'bullbar' in ex:
        bm = bmesh.new()
        y = yF - .28
        for sx in (-.55, .55):
            add_cyl(bm, (sx, y, .4), (sx, y, 1.05), .05, seg=8)
            add_cyl(bm, (sx, y, .5), (sx, yF + .05, .5), .04, seg=6)
        add_cyl(bm, (-.62, y, 1.02), (.62, y, 1.02), .05, seg=8)
        add_cyl(bm, (-.75, y, .72), (.75, y, .72), .05, seg=8)
        mesh_obj('Koruma_Demiri', bm, [celik], coll, root)
    if 'lightbar' in ex:
        bm = bmesh.new()
        add_box(bm, (0, ct[0] + .15, ctz + .08), (1.4, .12, .1))
        mesh_obj('Tavan_Lambasi_Govde', bm, [sasi], coll, root)
        bm = bmesh.new()
        for k in range(4):
            add_box(bm, (-.48 + k * .32, ct[0] + .085, ctz + .08), (.2, .02, .07))
        mesh_obj('Tavan_Lambalari', bm, [far], coll, root)
    if 'spare' in ex:
        bm = wheel(.42, .26)
        o = mesh_obj('Yedek_Teker', bm, [lastik, jant], coll, root, (0, yR + .2, .95))
        o.rotation_euler = (0, 0, math.pi / 2)

    meta = dict(ad=spec['name'], tip=spec['kind'], kutle_kg=spec['mass'], boya_malzemesi='Boya_' + spec['id'],
                uzunluk_m=round(yR - yF + .14, 2), genislik_m=round(2 * w, 2), yukseklik_m=round(ctz, 2),
                carpisma_kutusu=dict(merkez_blender=[0, round((yF + yR) / 2, 3), round((st[2][2] + ctz) / 2, 3)],
                                     boyut=[round(2 * w, 3), round(yR - yF, 3), round(ctz - st[2][2], 3)]),
                tekerlek=dict(yaricap=wh['r'], genislik=wh['w'],
                              konumlar_blender={'Teker_OnSol': [wh['x'], wh['yf'], wh['r']], 'Teker_OnSag': [-wh['x'], wh['yf'], wh['r']],
                                                'Teker_ArkaSol': [wh['x'], wh['yr'], wh['r']], 'Teker_ArkaSag': [-wh['x'], wh['yr'], wh['r']]}),
                hasar_anahtarlari=['Hasar_On', 'Hasar_Arka', 'Hasar_Sol', 'Hasar_Sag'],
                hasar_alan_nesneler=['Govde', 'Kabin'])
    return root, meta


# ---------------------------------------------------------------- arena parçaları
def build_barrier(coll):
    beton = mat('Beton', '#8f8b84', .85)
    sari = mat('Serit_Sari', '#f2c230', .55)
    siyah = mat('Serit_Siyah', '#1a1510', .6)
    root = empty('Bariyer', coll)
    bm = bmesh.new()
    prof = [(-.32, 0), (.32, 0), (.32, .08), (.12, .3), (.1, .82), (-.1, .82), (-.12, .3), (-.32, .08)]
    L = 3.0
    a = [bm.verts.new((-L / 2 + .02, x, z)) for x, z in prof]
    b = [bm.verts.new((L / 2 - .02, x, z)) for x, z in prof]
    for i in range(len(prof)):
        j = (i + 1) % len(prof)
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # tepedeki sarı-siyah şerit bandı
    n = 6
    for k in range(n):
        x0 = -L / 2 + .02 + k * (L - .04) / n
        add_box(bm, (x0 + (L - .04) / n / 2, 0, .76), ((L - .04) / n, .215, .13), mi=1 + k % 2)
    mesh_obj('Bariyer_Govde', bm, [beton, sari, siyah], coll, root)
    return root


def tire_stack_mesh(bm, x, y, count, mi=0):
    for k in range(count):
        add_torus(bm, (x, y, .13 + k * .26), .33, .13, mi=mi, zscale=1.0)


def build_tire_pile(coll):
    lastik = mat('Lastik', '#151313', .9)
    root = empty('Lastik_Yigini', coll)
    bm = bmesh.new()
    tire_stack_mesh(bm, 0, 0, 4)
    for i in range(6):
        a = i / 6 * math.tau + .3
        tire_stack_mesh(bm, math.cos(a) * .92, math.sin(a) * .92, 3 if i % 2 else 2)
    mesh_obj('Lastikler', bm, [lastik], coll, root)
    return root


def build_repair(coll):
    yesil = mat('Onarim_Yesil', '#3f9d35', .6)
    beyaz = mat('Beyaz', '#efe9dc', .5)
    root = empty('Onarim_Kutusu', coll)
    bm = bmesh.new()
    s = .8
    add_box(bm, (0, 0, s / 2), (s, s, s))
    for (nx, ny, nz) in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)]:
        c = Vector((nx, ny, nz)) * (s / 2 + .006) + Vector((0, 0, s / 2))
        t = .012
        if nz:
            add_box(bm, c, (.48, .14, t), 1); add_box(bm, c, (.14, .48, t * 1.6), 1)
        elif nx:
            add_box(bm, c, (t, .48, .14), 1); add_box(bm, c, (t * 1.6, .14, .48), 1)
        else:
            add_box(bm, c, (.48, t, .14), 1); add_box(bm, c, (.14, t * 1.6, .48), 1)
    for z in (.03, s - .03):  # kenar çıtaları
        add_box(bm, (0, 0, z), (s + .03, s + .03, .06), 0)
    mesh_obj('Kutu', bm, [yesil, beyaz], coll, root)
    return root


def build_nitro(coll):
    mavi = mat('Nitro_Mavi', '#2a7fd0', .3, .6)
    gri = mat('Celik', '#55585c', .45, .8)
    beyaz = mat('Beyaz', '#efe9dc', .5)
    root = empty('Nitro_Tupu', coll)
    bm = bmesh.new()
    add_cyl(bm, (0, 0, .05), (0, 0, .85), .22, 0, seg=16)
    add_cyl(bm, (0, 0, .85), (0, 0, .97), .22, 1, seg=16, r2=.1)
    add_cyl(bm, (0, 0, .97), (0, 0, 1.1), .06, 1, seg=10)
    add_cyl(bm, (0, 0, 0), (0, 0, .06), .23, 1, seg=16)
    add_cyl(bm, (0, 0, .5), (0, 0, .62), .225, 2, seg=16)
    mesh_obj('Tup', bm, [mavi, gri, beyaz], coll, root)
    return root


def build_ground(coll, sx=96, sy=70, res=1.0):
    nx, ny = int(sx / res), int(sy / res)
    bm = bmesh.new()
    grid = [[bm.verts.new((-sx / 2 + i * res, -sy / 2 + j * res, 0)) for i in range(nx + 1)] for j in range(ny + 1)]
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    me = bpy.data.meshes.new('Zemin')
    bm.to_mesh(me)
    bm.free()
    attr = me.color_attributes.new(name='Renk', type='FLOAT_COLOR', domain='POINT')
    base, dark, light = Vector(srgb('#86653f')), Vector(srgb('#4a3522')), Vector(srgb('#a7865b'))
    for i, v in enumerate(me.vertices):
        p = v.co * .09
        n1 = noise.noise(p) * .5 + noise.noise(p * 3.1) * .3 + noise.noise(p * 9.0) * .2
        col = base.lerp(dark, clamp(n1 * 1.4, 0, 1)) if n1 > 0 else base.lerp(light, clamp(-n1 * 1.2, 0, 1))
        oil = noise.noise(v.co * .21 + Vector((40, 9, 3)))
        if oil > .55:
            col = col.lerp(Vector(srgb('#221a12')), clamp((oil - .55) * 4, 0, .85))
        attr.data[i].color = (*col, 1)
    m = bpy.data.materials.new('Zemin')
    try:
        if bpy.app.version < (5, 0, 0):
            m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    vc = nt.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Renk'
    nt.links.new(vc.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .95
    me.materials.append(m)
    ob = bpy.data.objects.new('Zemin', me)
    coll.objects.link(ob)
    return ob


def copy_tree(root, coll, loc=None, rot_z=None, deep=False):
    def rec(o, parent):
        c = o.copy()
        if deep and o.data is not None:
            c.data = o.data.copy()
        coll.objects.link(c)
        c.parent = parent
        for ch in o.children:
            rec(ch, c)
        return c
    r = rec(root, None)
    if loc is not None:
        r.location = loc
    if rot_z is not None:
        r.rotation_euler = (0, 0, rot_z)
    return r


def tree(o):
    out = [o]
    for c in o.children:
        out += tree(c)
    return out


def export_glb(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    path = os.path.join(OUT, 'glb', name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True,
                              export_morph=True, export_apply=False)
    return path


# ---------------------------------------------------------------- ana akış
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(os.path.join(OUT, 'glb'), exist_ok=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'

    c_cars = new_coll('Araclar')
    c_props = new_coll('Arena_Parcalari')
    c_ground = new_coll('Zemin')
    c_arena = new_coll('Arena')
    c_dmg = new_coll('Hasar_Onizleme')

    metas, roots = {}, {}
    for spec in CARS:
        cc = new_coll('Arac_' + spec['name'], c_cars)
        root, meta = build_car(spec, cc)
        roots[spec['id']], metas[spec['id']] = root, meta

    props = dict(bariyer=build_barrier(c_props), lastik_yigini=build_tire_pile(c_props),
                 onarim_kutusu=build_repair(c_props), nitro_tupu=build_nitro(c_props))

    # glTF dışa aktarım (her şey orijindeyken)
    for k, r in roots.items():
        export_glb(tree(r), 'arac_' + k)
    for k, r in props.items():
        export_glb(tree(r), k)

    # Arena düzeni: 64 x 40 m iç alan
    ground = build_ground(c_ground)
    AX, AY = 32.3, 20.3
    barriers = []
    for i in range(22):
        x = -31.5 + i * 3
        barriers.append(copy_tree(props['bariyer'], c_arena, (x, -AY, 0)))
        barriers.append(copy_tree(props['bariyer'], c_arena, (x, AY, 0)))
    for i in range(14):
        y = -19.5 + i * 3
        barriers.append(copy_tree(props['bariyer'], c_arena, (-AX, y, 0), math.pi / 2))
        barriers.append(copy_tree(props['bariyer'], c_arena, (AX, y, 0), math.pi / 2))
    piles = [copy_tree(props['lastik_yigini'], c_arena, (x, y, 0), random.Random(i).uniform(0, 6))
             for i, (x, y) in enumerate([(-12, -7), (12, -7), (-12, 7), (12, 7), (0, 0)])]
    big = piles[-1]
    big.scale = (1.4, 1.4, 1.15)
    arena_objs = [ground]
    for o in barriers + piles:
        arena_objs += tree(o)
    export_glb(arena_objs, 'arena')

    # Arenadaki gösterim araçları ve toplanabilirler (önizleme için)
    c_arena_cars = new_coll('Arena_Araclari', c_arena)
    for (k, x, y, a) in [('tosun', -6, -3.5, -.9), ('pasli', 7.5, 4, 2.3), ('bickin', 5, -6, .6), ('kocabas', -8, 5, 3.6)]:
        copy_tree(roots[k], c_arena_cars, (x, y, 0), a)
    copy_tree(props['onarim_kutusu'], c_arena_cars, (-3, 9, 0), .4)
    copy_tree(props['nitro_tupu'], c_arena_cars, (17, -3, 0))

    # Vitrin: araçlar arena önünde sıra halinde
    for i, k in enumerate(['tosun', 'pasli', 'bickin', 'kocabas']):
        roots[k].location = (-8.1 + i * 5.4, -25.5, 0)
        roots[k].rotation_euler = (0, 0, math.radians(-28))
    for i, k in enumerate(['bariyer', 'lastik_yigini', 'onarim_kutusu', 'nitro_tupu']):
        props[k].location = (-6 + i * 4, -31, 0)

    # Hasar önizleme: aynı araç, sağlam ve tam hasarlı
    ok = copy_tree(roots['tosun'], c_dmg, (-2.6, -25.5, 0), math.radians(-35), deep=True)
    bad = copy_tree(roots['tosun'], c_dmg, (2.6, -25.5, 0), math.radians(-35), deep=True)
    for o in tree(bad):
        if o.data is not None and getattr(o.data, 'shape_keys', None):
            for kb in o.data.shape_keys.key_blocks:
                if kb.name in ('Hasar_On', 'Hasar_Sol'):
                    kb.value = 1.0
    bad.children  # noqa
    for o in tree(bad):
        if o.name.startswith('Tampon_On'):
            o.location.z -= .12
            o.rotation_euler = (math.radians(-12), math.radians(8), .25)
            o.location.y -= .25

    with open(os.path.join(OUT, 'araclar.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(birim='metre', blender_eksenleri='Z yukarı, araç önü -Y, sol +X',
                       gltf_eksenleri='Y yukarı, araç önü +Z, sol +X (Blender (x,y,z) -> glTF (x,z,-y))',
                       araclar=metas), f, ensure_ascii=False, indent=2)

    setup_render(scene)
    c_dmg.hide_viewport = True
    c_dmg.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'hurda_arena.blend'), compress=True)

    if RENDER:
        do_renders(scene, c_cars, c_props, c_arena, c_dmg)


def setup_render(scene):
    world = bpy.data.worlds.new('Gokyuzu')
    scene.world = world
    try:
        if bpy.app.version < (5, 0, 0):
            world.use_nodes = True
    except Exception:
        pass
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*srgb('#b9c4cc'), 1)
    bg.inputs['Strength'].default_value = .7
    sun = bpy.data.lights.new('Gunes', 'SUN')
    sun.energy = 4.0
    sun.angle = math.radians(6)
    so = bpy.data.objects.new('Gunes', sun)
    scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(12), math.radians(35))
    cam = bpy.data.cameras.new('Kamera')
    co = bpy.data.objects.new('Kamera', cam)
    scene.collection.objects.link(co)
    scene.camera = co
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    try:
        scene.cycles.use_denoising = True
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.render.image_settings.file_format = 'PNG'
    aim(co, (11, -38, 6.5), (0, -26, .9), 42)


def aim(cam, pos, target, lens):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


def do_renders(scene, c_cars, c_props, c_arena, c_dmg):
    os.makedirs(os.path.join(OUT, 'onizleme'), exist_ok=True)
    cam = scene.camera

    def shot(name):
        scene.render.filepath = os.path.join(OUT, 'onizleme', name)
        bpy.ops.render.render(write_still=True)
        print('render:', name, flush=True)

    c_props.hide_render = True
    c_dmg.hide_render = True
    aim(cam, (10, -38, 6), (0, -25.5, .8), 46)
    shot('araclar.png')

    c_cars.hide_render = True
    c_dmg.hide_render = False
    aim(cam, (4, -33.5, 3.6), (0, -25.6, .7), 48)
    shot('hasar.png')

    c_dmg.hide_render = True
    aim(cam, (0, -44, 36), (0, -1, 0), 30)
    shot('arena.png')

    c_arena.hide_render = True
    c_props.hide_render = False
    aim(cam, (3, -38.5, 4.2), (0, -31, .6), 40)
    shot('parcalar.png')


main()
