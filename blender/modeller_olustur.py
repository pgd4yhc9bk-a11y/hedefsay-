"""Hurda Arena 3B varlıkları (detaylı sürüm): araçlar, arena, toplanabilirler.

Çalıştırma (Blender 4.2+ / 5.x):
    blender -b -P blender/modeller_olustur.py                 # .blend + glb + araclar.json
    blender -b -P blender/modeller_olustur.py -- --render     # ayrıca onizleme/*.png (Cycles)
veya bpy Python modülüyle:
    python blender/modeller_olustur.py [--render]

Kurallar:
    1 birim = 1 metre, Z yukarı. Araçların önü -Y, sürücünün solu +X
    (glTF'e +Z ön olarak çıkar; Godot 4.4+ ve Three.js ile uyumlu).
    Araç kökü (boş nesne) yerde, gövde ortasının altında.
    Tekerleklerin pivotu tekerlek merkezinde, dönme ekseni X.
    Gövde boyası "Boya_<id>" malzemesi: oyunda rengi buradan değiştir.
    Kir ve pas "Kir" köşe rengi katmanında (glTF COLOR_0); boyayla çarpılır,
    yani renk değişse de kir kalır.
    Govde ve Kabin üzerinde 4 hasar şekil anahtarı (glTF morph target):
    Hasar_On, Hasar_Arka, Hasar_Sol, Hasar_Sag.
"""
import bpy, bmesh, math, json, os, random, sys
from mathutils import Vector, Matrix, noise

OUT = os.path.dirname(os.path.abspath(__file__))
RENDER = '--render' in sys.argv
TAU = math.tau


# ================================================================ yardımcılar
def srgb(h):
    h = h.lstrip('#')
    return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))


def clamp(v, a, b):
    return a if v < a else b if v > b else v


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def cosmix(a, b, t):
    t = (1 - math.cos(t * math.pi)) / 2
    return a + (b - a) * t


def frame(X, Y, Z, t=(0, 0, 0)):
    """Sütunları X, Y, Z eksenleri olan dönüşüm matrisi."""
    return Matrix(((X[0], Y[0], Z[0], t[0]), (X[1], Y[1], Z[1], t[1]), (X[2], Y[2], Z[2], t[2]), (0, 0, 0, 1)))


MATS = {}


def mat(name, hexcol, rough=.6, metal=0., emit=None, alpha=1., coat=0., grime=False):
    """grime=True: taban rengi 'Kir' köşe rengiyle çarpılır (glTF: baseColorFactor × COLOR_0)."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    col = srgb(hexcol)
    if grime:
        vc = nt.nodes.new('ShaderNodeVertexColor')
        vc.layer_name = 'Kir'
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1.0
        mix.inputs[7].default_value = (*col, 1)
        nt.links.new(vc.outputs['Color'], mix.inputs[6])
        nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat:
        try:
            b.inputs['Coat Weight'].default_value = coat
            b.inputs['Coat Roughness'].default_value = .08
        except KeyError:
            pass
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(emit), 1)
        b.inputs['Emission Strength'].default_value = 5.0
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*col, alpha)
    m['kir'] = grime
    MATS[name] = m
    return m


class Slots:
    """Bir nesnenin malzeme listesi: malzeme -> indeks."""
    def __init__(self):
        self.mats = []

    def __call__(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)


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


def mesh_obj(name, bm, slots, coll, parent=None, loc=(0, 0, 0), smooth=40):
    if smooth:
        bm.normal_update()
        for f in bm.faces:
            f.smooth = True
        lim = math.radians(smooth)
        for e in bm.edges:
            e.smooth = e.is_manifold and e.calc_face_angle(math.pi) < lim
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in (slots.mats if isinstance(slots, Slots) else slots):
        me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = loc
    if parent:
        ob.parent = parent
    return ob


def faces_of(verts):
    return {f for v in verts for f in v.link_faces}


def add_box(bm, center, size, mi=0, rot=None, bev=0.):
    m = Matrix.Translation(center)
    if rot is not None:
        m = m @ rot
    m = m @ Matrix.Diagonal((*size, 1))
    r = bmesh.ops.create_cube(bm, size=1, matrix=m)
    vs = r['verts']
    for f in faces_of(vs):
        f.material_index = mi
    if bev:
        edges = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=edges, offset=bev, segments=1, affect='EDGES', profile=.5)
    return vs


def add_cyl(bm, p1, p2, r, mi=0, seg=10, r2=None, caps=True):
    p1, p2 = Vector(p1), Vector(p2)
    v = p2 - p1
    rot = Vector((0, 0, 1)).rotation_difference(v.normalized()).to_matrix().to_4x4()
    m = Matrix.Translation((p1 + p2) / 2) @ rot
    res = bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg,
                                radius1=r, radius2=r if r2 is None else r2, depth=v.length, matrix=m)
    fs = faces_of(res['verts'])
    for f in fs:
        f.material_index = mi
    return res['verts'], fs


def add_tube(bm, pts, r, mi=0, seg=8):
    """Kafes boruları: noktalar arası silindirler + eklem küreleri."""
    for a, b in zip(pts, pts[1:]):
        add_cyl(bm, a, b, r, mi, seg)
    for p in pts[1:-1]:
        add_sphere(bm, p, r * 1.05, mi, 8, 5)


def add_sphere(bm, c, r, mi=0, u=12, v=7, scale=(1, 1, 1)):
    m = Matrix.Translation(c) @ Matrix.Diagonal((*scale, 1))
    res = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=m)
    for f in faces_of(res['verts']):
        f.material_index = mi
    return res['verts']


def add_torus(bm, matrix, R, r, mi=0, seg=16, ring=6):
    rows = []
    for i in range(seg):
        a = i / seg * TAU
        row = []
        for j in range(ring):
            b = j / ring * TAU
            d = R + r * math.cos(b)
            row.append(bm.verts.new(matrix @ Vector((d * math.cos(a), d * math.sin(a), r * math.sin(b)))))
        rows.append(row)
    for i in range(seg):
        for j in range(ring):
            f = bm.faces.new((rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % ring], rows[i][(j + 1) % ring]))
            f.material_index = mi


def revolve(bm, prof, seg, mi=0, matrix=None, closed=False):
    """prof: (yarıçap, eksen_konumu) listesi; X ekseni etrafında döndürür. Dönüş: [halka][profil] köşeler ve yüzler."""
    matrix = matrix or Matrix()
    rings = []
    for i in range(seg):
        a = i / seg * TAU
        rings.append([bm.verts.new(matrix @ Vector((ax, rho * math.cos(a), rho * math.sin(a)))) for rho, ax in prof])
    faces = {}
    n = len(prof)
    for i in range(seg):
        A, B = rings[i], rings[(i + 1) % seg]
        for j in range(n if closed else n - 1):
            k = (j + 1) % n
            f = bm.faces.new((A[j], B[j], B[k], A[k]))
            f.material_index = mi
            faces[(i, j)] = f
    return rings, faces


def append_mesh(bm, me, mi):
    tmp = bmesh.new()
    tmp.from_mesh(me)
    vm = {v: bm.verts.new(v.co) for v in tmp.verts}
    for f in tmp.faces:
        try:
            nf = bm.faces.new([vm[v] for v in f.verts])
            nf.material_index = mi
        except ValueError:
            pass
    tmp.free()


def add_text(bm, text, size, matrix, mi, extrude=.004):
    cu = bpy.data.curves.new('yazi_tmp', 'FONT')
    cu.body = text
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    ob = bpy.data.objects.new('yazi_tmp', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    me.transform(matrix)
    append_mesh(bm, me, mi)
    bpy.data.meshes.remove(me)


# Yüzey yönleri: yazı ve plaka için (X: okuma yönü, Y: yukarı, Z: yüzey normali)
FACE_LEFT = ((0, 1, 0), (0, 0, 1), (1, 0, 0))      # +X yüzü (sürücü solu)
FACE_RIGHT = ((0, -1, 0), (0, 0, 1), (-1, 0, 0))   # -X yüzü
FACE_FRONT = ((1, 0, 0), (0, 0, 1), (0, -1, 0))    # -Y yüzü (ön)
FACE_BACK = ((-1, 0, 0), (0, 0, 1), (0, 1, 0))     # +Y yüzü (arka)
FACE_UP = ((-1, 0, 0), (0, -1, 0), (0, 0, 1))      # tavan, önü yukarı okunur


def decal(bm, face, center, text, size, mi_disc, mi_text, disc_r=None):
    X, Y, Z = (Vector(a) for a in face)
    c = Vector(center)
    if disc_r:
        add_cyl(bm, c, c + Z * .006, disc_r, mi_disc, seg=20)
        c = c + Z * .006
    add_text(bm, text, size, frame(X, Y, Z, c), mi_text, extrude=.003)


def plate(bm, face, center, text, slots):
    """Türkiye plakası: beyaz zemin, solda mavi TR şeridi, siyah yazı."""
    X, Y, Z = (Vector(a) for a in face)
    c = Vector(center)
    w, h = .52, .115
    M = frame(X, Y, Z, c)
    def box(local, size, mi):
        rot = frame(X, Y, Z).to_3x3().to_4x4()
        add_box(bm, M @ Vector(local), size, mi, rot=rot)
    box((0, 0, 0), (w + .02, h + .02, .01), slots(MATS['Siyah']))
    box((0, 0, .006), (w, h, .006), slots(MATS['Plaka']))
    box((-w / 2 + .03, 0, .01), (.05, h, .004), slots(MATS['Plaka_Mavi']))
    add_text(bm, 'TR', .028, M @ Matrix.Translation((-w / 2 + .03, -.03, .012)), slots(MATS['Plaka']), extrude=.001)
    add_text(bm, text, .072, M @ Matrix.Translation((.025, -.004, .009)), slots(MATS['Siyah']), extrude=.002)


# ================================================================ malzemeler
def common_mats():
    mat('Sasi', '#1f1c1a', .75, grime=True)
    mat('Derz', '#120f0d', .8, grime=True)
    mat('Krom', '#c9ccd0', .18, 1.0, grime=True)
    mat('Celik', '#5d6166', .42, .85, grime=True)
    mat('Siyah', '#141210', .6, grime=True)
    mat('Beyaz', '#efe9dc', .45, grime=True)
    mat('Plaka', '#f4f2ea', .4)
    mat('Plaka_Mavi', '#1f4aa8', .4)
    mat('Cam', '#24313c', .05, .0, alpha=.38)
    mat('Lastik', '#1a1817', .92, grime=True)
    mat('Jant', '#a3a6ab', .3, .9, grime=True)
    mat('Jant_Koyu', '#2c2e31', .4, .7, grime=True)
    mat('Disk', '#6e6a66', .5, .8)
    mat('Far', '#fff3c4', .15, emit='#fff1b8')
    mat('Far_Govde', '#3a3d41', .25, .9)
    mat('Stop', '#a3140b', .25, emit='#ff2a12')
    mat('Sinyal', '#d9820f', .25, emit='#ff9a1f')
    mat('Geri_Lamba', '#e9e6df', .2)
    mat('Kumas', '#2b2b2e', .95)
    mat('Kaput_Ici', '#2a2522', .8)
    mat('Kask_Vizor', '#141c24', .08, .3)
    mat('Tulum', '#c8a028', .8)
    mat('Ahsap', '#7a5532', .9, grime=True)
    mat('Varil_Kirmizi', '#9b2a1e', .55, .3, grime=True)
    mat('Bayrak', '#f2c230', .7)


# ================================================================ tekerlek
def build_wheel(r, w, style, side, tread=True, seg=24):
    """side=+1: jant yüzü +X'e bakar (sol), -1: -X (sağ). Pivot merkezde, eksen X."""
    s = Slots()
    L, J, JK, D, C = MATS['Lastik'], MATS['Jant'], MATS['Jant_Koyu'], MATS['Disk'], MATS['Boya_kaliper']
    bm = bmesh.new()
    hw = w / 2
    ri = r * (.66 if style != 'offroad' else .58)
    prof = [(ri, hw * .86), (r - .045, hw), (r - .012, hw * .93), (r, hw * .7), (r, -hw * .7),
            (r - .012, -hw * .93), (r - .045, -hw), (ri, -hw * .86)]
    rings, faces = revolve(bm, prof, seg, s(L))
    if tread:
        blocks = []
        for i in range(seg):
            if style == 'offroad':
                blocks.append(faces[(i, 3)])
                if i % 2 == 0:
                    blocks += [faces[(i, 2)], faces[(i, 4)]]
            elif i % 2 == 0:
                blocks.append(faces[(i, 3)])
        res = bmesh.ops.extrude_discrete_faces(bm, faces=blocks)
        depth = .022 if style == 'offroad' else .01
        moved = set()
        for f in res['faces']:
            for v in f.verts:
                if v not in moved:
                    rad = Vector((0, v.co.y, v.co.z)).normalized()
                    v.co += rad * depth
                    moved.add(v)
    # jant kovanı
    rim_prof = [(ri + .012, hw * .84), (ri - .02, hw * .8), (ri - .03, hw * .45), (ri - .03, -hw * .7), (ri + .01, -hw * .84)]
    revolve(bm, rim_prof, seg, s(J if style != 'offroad' else JK))
    face_x = hw * .5
    hub_r = ri * .27
    add_cyl(bm, (face_x - .05, 0, 0), (face_x + .015, 0, 0), hub_r, s(J), seg=16)
    add_cyl(bm, (face_x + .015, 0, 0), (face_x + .03, 0, 0), hub_r * .55, s(MATS['Krom']), seg=12)
    for k in range(5):  # bijon somunları
        a = k / 5 * TAU
        p = Vector((face_x + .015, math.cos(a) * hub_r * .68, math.sin(a) * hub_r * .68))
        add_cyl(bm, p, p + Vector((.018, 0, 0)), .012, s(MATS['Krom']), seg=6)
    if style == 'sport':
        spokes, sw = 10, .028
    elif style == 'offroad':
        spokes, sw = 6, .07
    else:
        spokes, sw = 5, .06
    for k in range(spokes):
        a = k / spokes * TAU + .2
        rot = Matrix.Rotation(a, 4, 'X')
        mid = (hub_r + ri - .03) / 2
        ln = ri - .03 - hub_r + .01
        add_box(bm, rot @ Vector((face_x - .01, 0, mid)), (.03, sw, ln), s(J if style != 'offroad' else JK), rot=rot)
    # fren diski ve kaliper (jant arasından görünür)
    add_cyl(bm, (-hw * .25, 0, 0), (-hw * .05, 0, 0), ri * .78, s(D), seg=20)
    add_box(bm, (-hw * .12, ri * .45, ri * .5), (.07, .12, .1), s(C), rot=Matrix.Rotation(-.8, 4, 'X'), bev=.01)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if side < 0:
        bmesh.ops.scale(bm, vec=(-1, 1, 1), verts=bm.verts)
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return bm, s


# ================================================================ gövde
class BodyShape:
    def __init__(self, spec):
        self.keys = spec['keys']
        self.sh = spec['sh']
        self.crown = spec['crown']
        self.flare = spec.get('flare', 0)
        wh = spec['wheel']
        self.r = wh['r']
        self.wheels = [wh['yf'], wh['yr']]
        self.yF, self.yR = self.keys[0][0], self.keys[-1][0]

    def base(self, y):
        k = self.keys
        if y <= k[0][0]:
            return k[0][1:]
        for a, b in zip(k, k[1:]):
            if a[0] <= y <= b[0]:
                t = (y - a[0]) / (b[0] - a[0])
                return tuple(cosmix(a[i], b[i], t) for i in (1, 2, 3))
        return k[-1][1:]

    def w(self, y):
        w = self.base(y)[0]
        for yw in self.wheels:
            d = abs(y - yw) / (self.r + .3)
            if d < 1:
                w += self.flare * (1 - d * d)
        return w

    def zt(self, y):
        return self.base(y)[1]

    def zb(self, y):
        zb = self.base(y)[2]
        Ra = self.r + .07
        for yw in self.wheels:
            d = abs(y - yw)
            if d < Ra:
                arch = self.r + math.sqrt(Ra * Ra - d * d)
                zb = max(zb, min(arch, self.zt(y) - self.sh - .05))
        return zb

    def section(self, y):
        w, zt, zb = self.w(y), self.zt(y), self.zb(y)
        sh, cr = self.sh, self.crown
        wb, wt = w * .92, w - sh
        side_top = zt - sh
        pts = [(-wb, zb), (wb, zb)]
        for t in (0, .35, .7):
            pts.append((w, zb + .06 + (side_top - zb - .06) * t))
        pts.append((w, side_top))
        for a in (30, 60):
            r = math.radians(a)
            pts.append((wt + sh * math.cos(r), side_top + sh * math.sin(r)))
        for x in (wt, wt * .6, .22, .1, 0, -.1, -.22, -wt * .6, -wt):
            pts.append((x, zt + cr * (1 - (x / wt) ** 2)))
        for a in (120, 150):
            r = math.radians(a)
            pts.append((-wt + sh * math.cos(r), side_top + sh * math.sin(r)))
        pts.append((-w, side_top))
        for t in (.7, .35, 0):
            pts.append((-w, zb + .06 + (side_top - zb - .06) * t))
        return [(x, y, z) for x, z in pts]

    def stations(self, step=.06):
        n = max(8, int((self.yR - self.yF) / step))
        return [self.yF + (self.yR - self.yF) * i / n for i in range(n + 1)]


def loft_body(shape, s):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in shape.section(y)] for y in shape.stations()]
    n = len(rings[0])
    paint, chassis = s(MATS['Boya']), s(MATS['Sasi'])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            f.material_index = chassis if i == 0 else paint
    for ring in (rings[0], list(reversed(rings[-1]))):
        f = bm.faces.new(ring)
        f.material_index = paint
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def stripe_faces(bm, s, x0, x1, ymin, ymax, lift=.004):
    """Üst yüzeydeki x0..x1 bandını kopyalayıp hafif kaldırır (yarış şeridi)."""
    src = []
    bm.normal_update()
    for f in bm.faces:
        if f.material_index != s(MATS['Boya']) or f.normal.z < .3:
            continue
        xs = [abs(v.co.x) for v in f.verts]
        ys = [v.co.y for v in f.verts]
        if min(xs) >= x0 - 1e-4 and max(xs) <= x1 + 1e-4 and min(ys) >= ymin and max(ys) <= ymax:
            src.append(f)
    vm = {}
    mi = s(MATS['Serit'])
    for f in src:
        vs = []
        for v in f.verts:
            if v not in vm:
                vm[v] = bm.verts.new(v.co + v.normal * lift)
            vs.append(vm[v])
        try:
            bm.faces.new(vs).material_index = mi
        except ValueError:
            pass


def cabin_bm(spec, s):
    (y0, y1), bw, bz, (t0, t1), tw, tz = spec['cab']
    bp = spec.get('bpillar')
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in [(-bw, y0, bz), (bw, y0, bz), (bw, y1, bz), (-bw, y1, bz),
                                   (-tw, t0, tz), (tw, t0, tz), (tw, t1, tz), (-tw, t1, tz)]]
    for q in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]:
        bm.faces.new([v[i] for i in q])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bp is not None:
        bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=(0, bp, 0), plane_no=(0, 1, 0))
    bm.normal_update()
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0) > math.radians(10)]
    res = bmesh.ops.bevel(bm, geom=sharp, offset=.05, segments=3, profile=.5, affect='EDGES')
    bevel_faces = set(res['faces'])
    for f in bm.faces:
        f.material_index = s(MATS['Boya'])
    bm.normal_update()
    wins = [f for f in bm.faces if f not in bevel_faces and abs(f.normal.z) < .85 and f.calc_area() > .04]
    bmesh.ops.inset_individual(bm, faces=wins, thickness=.045, depth=-.012)
    for f in wins:
        f.material_index = s(MATS['Cam'])
    # pencere lastikleri: inset sonrası çerçeve halkası koyu
    for f in wins:
        for e in f.edges:
            for lf in e.link_faces:
                if lf is not f and lf.material_index == s(MATS['Boya']) and lf not in bevel_faces:
                    lf.material_index = s(MATS['Derz'])
    return bm


# ================================================================ hasar ve kir
def damage_keys(ob, sh, strength=1.0):
    me = ob.data
    L = sh.yR - sh.yF
    yc = (sh.yF + sh.yR) / 2
    w = max(sh.w(y) for y in sh.stations(.2))
    off = ob.location.copy()

    def nz(co):
        return noise.noise_vector(co * 4.0 + Vector((3.1, 7.7, 1.3)))

    def front(co):
        t = clamp((sh.yF + .32 * L - co.y) / (.32 * L), 0, 1) ** 1.4
        return co + Vector((-co.x * .08 * t, .42 * t, -.07 * t)) + nz(co) * .07 * t

    def rear(co):
        t = clamp((co.y - (sh.yR - .28 * L)) / (.28 * L), 0, 1) ** 1.4
        return co + Vector((-co.x * .06 * t, -.32 * t, -.05 * t)) + nz(co) * .06 * t

    def side(sign):
        def f(co):
            across = clamp((sign * co.x - .25 * w) / (.75 * w), 0, 1)
            along = max(0., 1 - ((co.y - yc) / (.42 * L)) ** 2)
            t = across * along
            return co + Vector((-sign * .3 * t, 0, -.04 * t)) + nz(co) * .06 * t
        return f

    ob.shape_key_add(name='Basis', from_mix=False)
    for name, fn in [('Hasar_On', front), ('Hasar_Arka', rear), ('Hasar_Sol', side(1)), ('Hasar_Sag', side(-1))]:
        sk = ob.shape_key_add(name=name, from_mix=False)
        for i, v in enumerate(me.vertices):
            p = v.co + off
            sk.data[i].co = v.co.lerp(fn(p.copy()) - off, strength)


def apply_grime(ob, rust, seed, wheels):
    """'Kir' köşe rengi: altta toprak, tekerlek çevresinde çamur, isteğe bağlı pas."""
    me = ob.data
    if 'Kir' in me.color_attributes:
        return
    a = me.color_attributes.new('Kir', 'FLOAT_COLOR', 'POINT')
    mw = ob.matrix_local if ob.parent else Matrix()
    sd = Vector((seed * 1.7, seed * .3, 0))
    for i, v in enumerate(me.vertices):
        p = mw @ v.co
        d = smoothstep(.62, .08, p.z)
        n = noise.noise(p * 2.3 + sd)
        n2 = noise.noise(p * 7.0 + sd * 2)
        mud = 0.
        for (wx, wy, wr) in wheels:
            dist = math.hypot(p.y - wy, p.z - wr)
            if abs(p.x) > abs(wx) - .3:
                mud = max(mud, smoothstep(wr + .45, wr, dist))
        dirt = clamp(d * .7 + mud * .35 + (n * .5 + .5) * .16 + n2 * .05, 0, .88)
        c = Vector((1, 1, 1)).lerp(Vector(srgb('#8a6a48')) * 1.6, dirt)
        if rust > 0:
            r = noise.noise(p * 3.2 + sd * 3) * .6 + noise.noise(p * 9 + sd) * .4
            t = smoothstep(1 - rust, 1 - rust + .22, r * .5 + .5)
            c = c.lerp(Vector((.42, .2, .09)), t * .9)
        a.data[i].color = (clamp(c.x, 0, 1), clamp(c.y, 0, 1), clamp(c.z, 0, 1), 1)
    me.color_attributes.active_color = a


# ================================================================ araç tanımları
CARS = [
    dict(id='tosun', name='Tosun', kind='Sedan', paint='#c8372a', number='13', helmet='#efe9dc', rust=.16, mass=1300,
         keys=[(-2.22, .80, .70, .42), (-2.12, .90, .80, .32), (-1.9, .93, .86, .29), (-1.2, .94, .92, .28), (-.62, .95, .96, .28),
               (.6, .95, .97, .28), (1.55, .95, .96, .28), (2.0, .93, .93, .30), (2.18, .86, .86, .38)],
         sh=.13, crown=.025, flare=.02,
         cab=((-.62, 1.3), .86, .955, (-.02, .98), .72, 1.42), bpillar=.48,
         doors=[-.57, .48, 1.0], wheel=dict(r=.34, w=.26, x=.8, yf=-1.38, yr=1.40, style='steel'),
         plate='34 HRD 13', extras=['ram', 'roofnum']),
    dict(id='pasli', name='Paslı', kind='Kamyonet', paint='#b8692e', number='66', helmet='#3f8fd8', rust=.58, mass=1700,
         keys=[(-2.45, .82, .80, .46), (-2.33, .93, .92, .38), (-2.0, .96, .98, .36), (-1.0, .97, 1.03, .36), (-.55, .97, 1.04, .36),
               (.6, .97, 1.0, .36), (2.25, .97, 1.0, .36), (2.42, .93, .96, .44)],
         sh=.1, crown=.015, flare=.015,
         cab=((-.95, .42), .9, 1.025, (-.48, .34), .8, 1.62), bpillar=None,
         doors=[-.92, .38], wheel=dict(r=.38, w=.28, x=.84, yf=-1.58, yr=1.60, style='steel'),
         plate='06 PAS 66', extras=['bed', 'primer_door', 'stack']),
    dict(id='bickin', name='Bıçkın', kind='Spor', paint='#2f7fd0', number='7', helmet='#f2c230', rust=.06, mass=1150,
         keys=[(-2.08, .82, .60, .30), (-1.98, .92, .70, .24), (-1.6, .97, .78, .23), (-1.0, .98, .82, .23), (-.3, .98, .84, .23),
               (.9, .98, .86, .23), (1.75, .97, .86, .24), (2.06, .92, .82, .30)],
         sh=.09, crown=.03, flare=.05,
         cab=((-.5, 1.32), .86, .835, (.12, 1.02), .66, 1.2), bpillar=.62,
         doors=[-.45, .72], wheel=dict(r=.33, w=.30, x=.86, yf=-1.32, yr=1.34, style='sport'),
         plate='35 BCK 07', extras=['stripes', 'spoiler', 'scoop', 'splitter', 'pipes', 'roofnum']),
    dict(id='kocabas', name='Kocabaş', kind='Arazi', paint='#6b7f2e', number='4', helmet='#d8432f', rust=.22, mass=2100,
         keys=[(-2.25, .88, .95, .52), (-2.15, .96, 1.05, .46), (-1.6, .98, 1.10, .45), (1.9, .98, 1.12, .45), (2.22, .95, 1.08, .50)],
         sh=.08, crown=.01, flare=0,
         cab=((-.75, 2.12), .93, 1.1, (-.38, 2.02), .87, 1.86), bpillar=.75,
         doors=[-.72, .72], wheel=dict(r=.43, w=.34, x=.9, yf=-1.42, yr=1.45, style='offroad'),
         plate='58 KCB 04', extras=['bullbar', 'snorkel', 'roofrack', 'spare', 'flares']),
]


def build_car(spec, coll):
    MATS['Boya'] = mat('Boya_' + spec['id'], spec['paint'], rough=.38, metal=.35, coat=.6, grime=True)
    MATS['Boya_kaliper'] = mat('Kaliper_' + spec['id'], '#d8432f' if spec['id'] != 'tosun' else '#f2c230', .4, .3)
    MATS['Serit'] = mat('Serit_Beyaz', '#f1ede4', .4, coat=.5, grime=True)
    MATS['Kask'] = mat('Kask_' + spec['id'], spec['helmet'], .3, coat=.8)
    sh = BodyShape(spec)
    root = empty('Arac_' + spec['id'], coll)
    yF, yR = sh.yF, sh.yR
    wh = spec['wheel']
    (cy0, cy1), cbw, cbz, (ct0, ct1), ctw, ctz = spec['cab']
    parts = []

    # ---------------- Govde: kabuk + üzerine oturan detaylar (hasarla birlikte ezilir)
    s = Slots()
    bm = loft_body(sh, s)
    if 'stripes' in spec['extras']:
        stripe_faces(bm, s, .1, .22, yF - 1, cy0 + .02)
        stripe_faces(bm, s, .1, .22, cy1 - .02, yR + 1)
    D = s(MATS['Derz'])
    for y in spec['doors']:  # kapı derzleri
        zt = sh.zt(y)
        z0, z1 = sh.base(y)[2] + .1, zt - sh.sh - .01
        for sx in (-1, 1):
            add_box(bm, (sx * (sh.w(y) + .002), y, (z0 + z1) / 2), (.008, .012, z1 - z0), D)
    for a, b in zip(spec['doors'], spec['doors'][1:]):  # kapı kolları
        y = b - .2
        if b > sh.wheels[1] - sh.r - .1:
            continue
        z = sh.zt(y) - sh.sh - .09
        for sx in (-1, 1):
            add_box(bm, (sx * (sh.w(y) + .012), y, z), (.022, .13, .032), s(MATS['Krom']), bev=.006)
    # kaput derzi ve bagaj derzi (üst yüzeyde enine çizgi)
    for y in (cy0 - .06, (cy1 + yR) / 2 if 'bed' not in spec['extras'] else None):
        if y is None:
            continue
        add_box(bm, (0, y, sh.zt(y) + sh.crown * .7), (2 * (sh.w(y) - sh.sh) * .96, .012, .008), D)
    # yarış numaraları
    if spec['doors']:
        dy = (spec['doors'][0] + spec['doors'][1]) / 2
        z = (sh.base(dy)[2] + sh.zt(dy) - sh.sh) / 2 + .02
        rr = min(.22, (sh.zt(dy) - sh.sh - sh.base(dy)[2]) / 2 - .04)
        for sx, face in ((1, FACE_LEFT), (-1, FACE_RIGHT)):
            decal(bm, face, (sx * (sh.w(dy) + .001), dy, z), spec['number'], rr * 1.25, s(MATS['Beyaz']), s(MATS['Siyah']), disc_r=rr)
    # ızgara ve farlar ön yüzde
    fy, ftop, fbot, fw = yF, sh.zt(yF), sh.base(yF)[2], sh.w(yF)
    gz = fbot + (ftop - fbot) * .55
    add_box(bm, (0, fy - .006, gz), (fw * .78, .02, (ftop - fbot) * .42), s(MATS['Siyah']), bev=.01)
    for k in range(5):
        add_box(bm, (0, fy - .02, gz - (ftop - fbot) * .16 + k * (ftop - fbot) * .08), (fw * .74, .015, .016), s(MATS['Krom']))
    plate(bm, FACE_FRONT, (0, fy - .02, fbot + .05), spec['plate'], s)
    ry, rtop, rbot = yR, sh.zt(yR), sh.base(yR)[2]
    plate(bm, FACE_BACK, (0, ry + .02, rbot + (rtop - rbot) * .45), spec['plate'], s)
    # yan basamak / marşpiyel
    if 'splitter' in spec['extras']:
        for sx in (-1, 1):
            y0, y1 = sh.wheels[0] + sh.r + .1, sh.wheels[1] - sh.r - .1
            add_box(bm, (sx * (sh.w(0) + .01), (y0 + y1) / 2, sh.base(0)[2] + .03), (.06, y1 - y0, .07), s(MATS['Siyah']), bev=.01)
    if 'flares' in spec['extras']:
        for yw in sh.wheels:
            for sx in (-1, 1):
                for k in range(7):
                    a0, a1 = math.pi * k / 7, math.pi * (k + 1) / 7
                    R = sh.r + .1
                    p0 = Vector((sx * (sh.w(yw) + .03), yw + R * math.cos(a0), sh.r + R * math.sin(a0)))
                    p1 = Vector((sx * (sh.w(yw) + .03), yw + R * math.cos(a1), sh.r + R * math.sin(a1)))
                    d = p1 - p0
                    rot = Vector((0, 1, 0)).rotation_difference(d.normalized()).to_matrix().to_4x4()
                    add_box(bm, (p0 + p1) / 2, (.09, d.length + .02, .07), s(MATS['Siyah']), rot=rot)
    body = mesh_obj('Govde', bm, s, coll, root)
    parts.append(body)

    # ---------------- Kabin
    s = Slots()
    bm = cabin_bm(spec, s)
    if 'stripes' in spec['extras']:
        for sx in (-1, 1):
            add_box(bm, (sx * .16, (ct0 + ct1) / 2, ctz + .002), (.12, ct1 - ct0 - .06, .006), s(MATS['Serit']))
    if 'roofnum' in spec['extras'] and 'stripes' not in spec['extras']:
        decal(bm, FACE_UP, (0, (ct0 + ct1) / 2, ctz + .001), spec['number'], .3, s(MATS['Beyaz']), s(MATS['Siyah']), disc_r=.26)
    elif 'roofnum' in spec['extras']:
        decal(bm, FACE_UP, (0, (ct0 + ct1) / 2, ctz + .009), spec['number'], .26, s(MATS['Beyaz']), s(MATS['Siyah']))
    # silecekler
    for sx in (-.3, .25):
        add_box(bm, (sx, cy0 + .14, cbz + .05), (.42, .012, .012), s(MATS['Siyah']), rot=Matrix.Rotation(.18, 4, 'Z') @ Matrix.Rotation(-.9, 4, 'X'))
    cabin = mesh_obj('Kabin', bm, s, coll, root)
    parts.append(cabin)

    # ---------------- İç mekân: koltuklar, sürücü, direksiyon, kafes
    s = Slots()
    bm = bmesh.new()
    H = ctz - cbz
    add_box(bm, (0, (cy0 + cy1) / 2, cbz + .01), (2 * cbw - .1, cy1 - cy0 - .1, .02), s(MATS['Kumas']))
    add_box(bm, (0, cy0 + .44, cbz + .05), (2 * cbw - .2, .26, .11), s(MATS['Siyah']), bev=.025)   # torpido
    seat_y = (cy0 + cy1) / 2 - (.05 if spec.get('bpillar') else -.05)
    for sx in (.38, -.38):
        add_box(bm, (sx, seat_y + .16, cbz + H * .45), (.42, .1, H * .8), s(MATS['Kumas']), rot=Matrix.Rotation(.2, 4, 'X'), bev=.04)
        add_box(bm, (sx, seat_y + .2, cbz + H * .9), (.26, .08, .14), s(MATS['Kumas']), bev=.03)
    # sürücü (sol koltuk, +X)
    dx = .38
    hz = cbz + H * .66
    add_sphere(bm, (dx, seat_y - .02, hz), .125, s(MATS['Kask']), 14, 9)
    add_box(bm, (dx, seat_y - .1, hz + .01), (.17, .06, .07), s(MATS['Kask_Vizor']), rot=Matrix.Rotation(-.15, 4, 'X'), bev=.015)
    add_box(bm, (dx, seat_y + .04, cbz + H * .28), (.4, .22, H * .5), s(MATS['Tulum']), bev=.06)
    sw_y, sw_z = cy0 + .56, cbz + H * .3
    for sx in (1, -1):
        add_tube(bm, [(dx + sx * .17, seat_y, cbz + H * .45), (dx + sx * .16, seat_y - .25, cbz + H * .3), (dx + sx * .12, sw_y + .05, sw_z)], .04, s(MATS['Tulum']), 6)
    add_torus(bm, Matrix.Translation((dx, sw_y, sw_z)) @ Matrix.Rotation(math.radians(70), 4, 'X'), .15, .018, s(MATS['Siyah']), 16, 5)
    add_cyl(bm, (dx, sw_y, sw_z), (dx, sw_y - .3, sw_z - .12), .025, s(MATS['Siyah']), 6)
    # takla kafesi (derbi aracının olmazsa olmazı)
    cage = s(MATS['Celik'])
    m = .1
    hy = (spec['bpillar'] if spec.get('bpillar') is not None else (cy1 + ct1) / 2) + .02
    top = ctz - .06
    add_tube(bm, [(cbw - m, hy, cbz), (ctw - m, hy, top), (-(ctw - m), hy, top), (-(cbw - m), hy, cbz)], .028, cage)
    fy0, fyt = cy0 + .18, ct0 + .1
    for sx in (1, -1):
        add_tube(bm, [(sx * (cbw - m), fy0, cbz), (sx * (ctw - m), fyt, top), (sx * (ctw - m), hy, top)], .028, cage)
        add_cyl(bm, (sx * (cbw - m), fy0 + .05, cbz + .1), (sx * (cbw - m * 1.1), hy - .05, cbz + H * .5), .022, cage, 6)
    add_cyl(bm, (ctw - m, hy, top), (-(cbw - m), hy, cbz + .1), .024, cage, 6)
    mesh_obj('Ic_Mekan', bm, s, coll, root)

    # ---------------- Aynalar (kopabilir)
    s = Slots()
    bm = bmesh.new()
    for sx in (1, -1):
        base = Vector((sx * (cbw - .02), cy0 + .25, cbz + .05))
        tip = base + Vector((sx * .14, -.02, .06))
        add_cyl(bm, base, tip, .018, s(MATS['Siyah']), 6)
        add_box(bm, tip + Vector((sx * .04, 0, .03)), (.13, .06, .09), s(MATS['Boya']), bev=.02)
        add_box(bm, tip + Vector((sx * .04, .032, .03)), (.1, .01, .07), s(MATS['Krom']))
    mesh_obj('Aynalar', bm, s, coll, root)

    # ---------------- Tamponlar (kopabilir, ayrı)
    heavy = 'ram' in spec['extras'] or 'bullbar' in spec['extras']
    for nm, y, sgn in [('Tampon_On', yF - .05, -1), ('Tampon_Arka', yR + .05, 1)]:
        s = Slots()
        bm = bmesh.new()
        zb0 = sh.base(y - sgn * .05)[2]
        ww = sh.w(y - sgn * .1) * .98
        add_box(bm, (0, 0, 0), (2 * ww, .16, .2), s(MATS['Celik'] if heavy else MATS['Siyah']), bev=.03)
        add_box(bm, (0, sgn * .085, 0), (2 * ww - .1, .02, .05), s(MATS['Siyah']))
        for sx in (-1, 1):
            add_box(bm, (sx * (ww - .03), -sgn * .12, 0), (.1, .26, .19), s(MATS['Celik'] if heavy else MATS['Siyah']), bev=.025)
        for k in range(6):
            x = -ww * .8 + k * ww * .32
            add_cyl(bm, (x, sgn * .08, .05), (x, sgn * .1, .05), .014, s(MATS['Krom']), 6)
        if nm == 'Tampon_On':  # sis farları ve çeki demiri
            for sx in (-1, 1):
                add_cyl(bm, (sx * ww * .6, sgn * .08, -.02), (sx * ww * .6, sgn * .1, -.02), .045, s(MATS['Far']), 12)
        add_torus(bm, Matrix.Translation((ww * .45, sgn * .12, -.08)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), .04, .012, s(MATS['Celik']), 10, 5)
        mesh_obj(nm, bm, s, coll, root, (0, y, zb0 + .1))

    # ---------------- Farlar / stoplar (ayrı: oyunda yakıp söndürmek için)
    s = Slots()
    bm = bmesh.new()
    hz = sh.zt(yF) - .13
    for sx in (-1, 1):
        x = sx * (sh.w(yF) - .21)
        add_box(bm, (x, yF - .01, hz), (.3, .04, .13), s(MATS['Far_Govde']), bev=.015)
        add_cyl(bm, (x - sx * .055, yF - .02, hz), (x - sx * .055, yF - .035, hz), .048, s(MATS['Far']), 14)
        add_cyl(bm, (x + sx * .065, yF - .02, hz), (x + sx * .065, yF - .035, hz), .04, s(MATS['Far']), 14)
        add_box(bm, (sx * (sh.w(yF) - .06), yF - .01, hz), (.06, .04, .1), s(MATS['Sinyal']))
    mesh_obj('Farlar', bm, s, coll, root)
    s = Slots()
    bm = bmesh.new()
    tz = sh.zt(yR) - .14
    for sx in (-1, 1):
        x = sx * (sh.w(yR) - .2)
        add_box(bm, (x, yR + .012, tz), (.3, .03, .12), s(MATS['Far_Govde']), bev=.01)
        add_box(bm, (x - sx * .04, yR + .025, tz), (.18, .02, .1), s(MATS['Stop']))
        add_box(bm, (x + sx * .1, yR + .025, tz), (.06, .02, .1), s(MATS['Sinyal']))
        add_box(bm, (x - sx * .04, yR + .03, tz - .03), (.08, .01, .025), s(MATS['Geri_Lamba']))
    mesh_obj('Stoplar', bm, s, coll, root)

    # ---------------- Alt şasi: aks dolguları, egzoz, çamurluk lastikleri
    s = Slots()
    bm = bmesh.new()
    for yw in sh.wheels:
        inner = wh['x'] - wh['w'] / 2 - .04
        z0, z1 = .16, 2 * sh.r + .08
        add_box(bm, (0, yw, (z0 + z1) / 2), (2 * inner, 2 * (sh.r + .07), z1 - z0), s(MATS['Sasi']))
        add_cyl(bm, (-wh['x'] + .1, yw, sh.r), (wh['x'] - .1, yw, sh.r), .05, s(MATS['Celik']), 8)
    add_box(bm, (0, 0, sh.base(0)[2] - .02), (1.2, yR - yF - 1.2, .06), s(MATS['Sasi']))
    if 'pipes' not in spec['extras'] and 'stack' not in spec['extras']:
        add_cyl(bm, (.45, yR - .5, sh.base(yR)[2] - .02), (.45, yR + .1, sh.base(yR)[2] - .02), .04, s(MATS['Celik']), 10)
    for sx in (-1, 1):
        y = sh.wheels[1] + sh.r + .12
        add_box(bm, (sx * wh['x'], y, .3), (wh['w'] + .04, .015, .34), s(MATS['Siyah']))
    mesh_obj('Sasi_Alt', bm, s, coll, root)

    # ---------------- Tekerlekler
    for nm, side, y in [('Teker_OnSol', 1, wh['yf']), ('Teker_OnSag', -1, wh['yf']), ('Teker_ArkaSol', 1, wh['yr']), ('Teker_ArkaSag', -1, wh['yr'])]:
        bmw, sl = build_wheel(wh['r'], wh['w'], wh['style'], side)
        mesh_obj(nm, bmw, sl, coll, root, (side * wh['x'], y, wh['r']), smooth=35)

    # ---------------- Karaktere özel parçalar
    ex = spec['extras']
    if 'ram' in ex:   # Tosun: kaynaklı koç plakası
        s = Slots()
        bm = bmesh.new()
        rot = Matrix.Rotation(math.radians(-20), 4, 'X')
        add_box(bm, (0, 0, 0), (1.72, .06, .46), s(MATS['Celik']), rot=rot, bev=.012)
        for k in range(5):
            add_box(bm, (-.7 + k * .35, .03, 0), (.04, .05, .44), s(MATS['Celik']), rot=rot)
        for x in (-.75, -.35, .35, .75):
            for z in (-.15, .15):
                p = rot @ Vector((x, -.035, z))
                add_cyl(bm, p, p + rot.to_3x3() @ Vector((0, -.02, 0)), .018, s(MATS['Krom']), 6)
        for sx in (-.55, .55):
            add_cyl(bm, (sx, .05, -.05), (sx, .32, -.03), .035, s(MATS['Celik']), 8)
        add_text(bm, 'TOSUN', .13, Matrix.Translation((0, -.04, .02)) @ rot @ frame(*FACE_FRONT), s(MATS['Beyaz']), .004)
        mesh_obj('Koc_Plakasi', bm, s, coll, root, (0, yF - .32, .5))
    if 'bed' in ex:   # Paslı: kasa, kasa koruma, yük
        s = Slots()
        bm = bmesh.new()
        y0, y1 = cy1 + .08, yR - .04
        top = sh.zt(1.5)
        w = sh.w(1.5)
        P = s(MATS['Boya'])
        for sx in (-1, 1):
            add_box(bm, (sx * (w - .04), (y0 + y1) / 2, top + .2), (.07, y1 - y0, .4), P, bev=.015)
            add_box(bm, (sx * (w - .01), (y0 + y1) / 2, top + .41), (.12, y1 - y0 + .02, .04), s(MATS['Siyah']), bev=.01)
            for k in range(3):
                add_box(bm, (sx * (w - .09), y0 + .3 + k * .55, top + .3), (.03, .08, .2), s(MATS['Celik']))
        add_box(bm, (0, y1, top + .2), (2 * w - .02, .07, .4), P, bev=.015)        # kapak
        add_box(bm, (0, y1 + .04, top + .3), (.5, .01, .1), s(MATS['Siyah']))
        add_box(bm, (0, y0, top + .18), (2 * w - .02, .06, .36), P, bev=.015)
        add_box(bm, (0, (y0 + y1) / 2, top + .01), (2 * w - .1, y1 - y0 - .05, .02), s(MATS['Ahsap']))
        for k in range(6):
            add_box(bm, (0, y0 + .15 + k * (y1 - y0 - .3) / 5, top + .03), (2 * w - .12, .03, .02), s(MATS['Celik']))
        hr = [(w - .08, y0 - .02, top), (w - .1, y0 - .02, ctz - .05), (-(w - .1), y0 - .02, ctz - .05), (-(w - .08), y0 - .02, top)]
        add_tube(bm, hr, .03, s(MATS['Siyah']))
        for k in range(4):
            x = -.45 + k * .3
            add_cyl(bm, (x, y0 - .02, top + .4), (x, y0 - .02, ctz - .05), .015, s(MATS['Siyah']), 6)
        # yük: sandık, varil, eski lastik
        add_box(bm, (.35, y0 + .55, top + .22), (.55, .5, .4), s(MATS['Ahsap']), rot=Matrix.Rotation(.25, 4, 'Z'), bev=.02)
        for k in range(3):
            add_box(bm, (.35, y0 + .55, top + .1 + k * .12), (.57, .52, .015), s(MATS['Celik']), rot=Matrix.Rotation(.25, 4, 'Z'))
        add_cyl(bm, (-.45, y1 - .45, top + .02), (-.45, y1 - .45, top + .78), .27, s(MATS['Varil_Kirmizi']), 16)
        for z in (.25, .55):
            add_torus(bm, Matrix.Translation((-.45, y1 - .45, top + z)), .27, .015, s(MATS['Varil_Kirmizi']), 16, 4)
        add_torus(bm, Matrix.Translation((.3, y1 - .4, top + .12)), .3, .11, s(MATS['Lastik']), 16, 6)
        mesh_obj('Kasa', bm, s, coll, root)
    if 'primer_door' in ex:   # Paslı: hurdalıktan gelme astarlı kapı
        s = Slots()
        bm = bmesh.new()
        a, b = spec['doors'][0] + .02, spec['doors'][1] - .02
        y = (a + b) / 2
        z0, z1 = sh.base(y)[2] + .1, sh.zt(y) - sh.sh - .01
        add_box(bm, (-(sh.w(y) + .006), y, (z0 + z1) / 2), (.008, b - a, z1 - z0), s(mat('Astar', '#8d8f89', .9, grime=True)))
        mesh_obj('Astar_Kapi', bm, s, coll, root)
    if 'stack' in ex:
        s = Slots()
        bm = bmesh.new()
        x, y = -(sh.w(cy1) - .1), cy1 + .02
        add_cyl(bm, (x, y, .5), (x, y, 2.05), .055, s(MATS['Krom']), 12)
        add_cyl(bm, (x, y, 2.05), (x, y + .05, 2.14), .055, s(MATS['Krom']), 12)
        add_box(bm, (x, y, 1.2), (.14, .05, .5), s(MATS['Siyah']), bev=.01)
        mesh_obj('Egzoz_Bacasi', bm, s, coll, root)
    if 'spoiler' in ex:
        s = Slots()
        bm = bmesh.new()
        z = sh.zt(yR) + .34
        add_box(bm, (0, yR - .18, z), (2 * sh.w(yR) * .94, .34, .045), s(MATS['Siyah']), rot=Matrix.Rotation(math.radians(-10), 4, 'X'), bev=.012)
        add_box(bm, (0, yR - .12, z + .01), (2 * sh.w(yR) * .9, .04, .05), s(MATS['Boya']))
        for sx in (-1, 1):
            add_box(bm, (sx * .55, yR - .14, z - .17), (.04, .16, .33), s(MATS['Siyah']), bev=.01)
            add_box(bm, (sx * sh.w(yR) * .95, yR - .17, z - .02), (.02, .34, .15), s(MATS['Boya']), bev=.006)
        mesh_obj('Kanat', bm, s, coll, root)
    if 'scoop' in ex:
        s = Slots()
        bm = bmesh.new()
        y = -1.05
        add_box(bm, (0, y, sh.zt(y) + .05), (.55, .6, .1), s(MATS['Boya']), bev=.04)
        add_box(bm, (0, y - .3, sh.zt(y) + .05), (.45, .02, .06), s(MATS['Siyah']))
        mesh_obj('Kaput_Hava_Alimi', bm, s, coll, root)
    if 'splitter' in ex:
        s = Slots()
        bm = bmesh.new()
        add_box(bm, (0, yF + .02, sh.base(yF)[2] - .08), (2 * sh.w(yF) + .06, .36, .03), s(MATS['Siyah']), bev=.008)
        for k in range(5):
            add_box(bm, (-.6 + k * .3, yR - .05, sh.base(yR)[2] - .02), (.02, .4, .12), s(MATS['Siyah']))
        mesh_obj('Aero_Parcalar', bm, s, coll, root)
    if 'pipes' in ex:
        s = Slots()
        bm = bmesh.new()
        for sx in (-1, 1):
            add_cyl(bm, (sx * .42, yR - .3, .3), (sx * .42, yR + .14, .3), .06, s(MATS['Krom']), 14)
            add_cyl(bm, (sx * .42, yR + .14, .3), (sx * .42, yR + .145, .3), .045, s(MATS['Siyah']), 14)
        mesh_obj('Egzozlar', bm, s, coll, root)
    if 'bullbar' in ex:   # Kocabaş: koruma demiri + vinç
        s = Slots()
        bm = bmesh.new()
        y = yF - .32
        C = s(MATS['Celik'])
        add_tube(bm, [(-.72, y + .1, .45), (-.72, y, 1.0), (-.55, y - .04, 1.15), (.55, y - .04, 1.15), (.72, y, 1.0), (.72, y + .1, .45)], .05, C)
        add_cyl(bm, (-.72, y, .72), (.72, y, .72), .045, C, 8)
        for sx in (-.3, .3):
            add_cyl(bm, (sx, y - .02, .72), (sx, y - .04, 1.15), .035, C, 8)
        for sx in (-.72, .72):
            add_cyl(bm, (sx, y + .1, .5), (sx, yF + .05, .5), .045, C, 8)
        add_box(bm, (0, y + .02, .55), (.55, .2, .2), s(MATS['Siyah']), bev=.02)
        add_cyl(bm, (-.2, y - .02, .55), (.2, y - .02, .55), .08, s(MATS['Celik']), 12)
        add_torus(bm, Matrix.Translation((0, y - .13, .5)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), .05, .015, s(MATS['Krom']), 10, 5)
        mesh_obj('Koruma_Demiri', bm, s, coll, root)
    if 'snorkel' in ex:
        s = Slots()
        bm = bmesh.new()
        x = -(sh.w(cy0) + .04)
        add_tube(bm, [(x, cy0 - .35, .75), (x, cy0 - .05, .95), (x, cy0 + .05, ctz + .12)], .06, s(MATS['Siyah']), 10)
        add_box(bm, (x, cy0, ctz + .2), (.16, .22, .14), s(MATS['Siyah']), bev=.04)
        mesh_obj('Snorkel', bm, s, coll, root)
    if 'roofrack' in ex:
        s = Slots()
        bm = bmesh.new()
        z = ctz + .12
        C = s(MATS['Siyah'])
        for sx in (-1, 1):
            add_cyl(bm, (sx * (ctw - .05), ct0 + .1, z), (sx * (ctw - .05), ct1 - .1, z), .025, C, 8)
            for y in (ct0 + .2, ct1 - .2):
                add_box(bm, (sx * (ctw - .05), y, ctz + .06), (.06, .08, .12), C)
        for k in range(6):
            y = ct0 + .15 + k * (ct1 - ct0 - .3) / 5
            add_cyl(bm, (-(ctw - .05), y, z), (ctw - .05, y, z), .02, C, 6)
        for k in range(2):  # benzin bidonları
            add_box(bm, (.35 - k * .3, ct1 - .55, z + .2), (.18, .38, .32), s(MATS['Varil_Kirmizi']), bev=.03)
        add_box(bm, (0, ct0 + .25, z + .04), (1.2, .1, .1), s(MATS['Far_Govde']), bev=.015)
        for k in range(4):
            add_cyl(bm, (-.45 + k * .3, ct0 + .2, z + .04), (-.45 + k * .3, ct0 + .19, z + .04), .042, s(MATS['Far']), 12)
        add_cyl(bm, (ctw - .1, ct1 - .1, ctz), (ctw - .1, ct1 - .1, ctz + 1.3), .006, s(MATS['Siyah']), 4)
        add_box(bm, (ctw - .1, ct1 + .02, ctz + 1.18), (.005, .24, .16), s(MATS['Bayrak']))
        mesh_obj('Tavan_Bagaji', bm, s, coll, root)
    if 'spare' in ex:
        bmw, sl = build_wheel(.4, .28, 'offroad', 1)
        o = mesh_obj('Yedek_Teker', bmw, sl, coll, root, (0, yR + .22, .95), smooth=35)
        o.rotation_euler = (0, 0, -math.pi / 2)

    # ---------------- hasar şekil anahtarları ve kir
    damage_keys(body, sh)
    damage_keys(cabin, sh, strength=.6)
    wheels_g = [(wh['x'], wh['yf'], wh['r']), (wh['x'], wh['yr'], wh['r'])]
    for o in tree(root):
        if o.type == 'MESH':
            apply_grime(o, spec['rust'], sum(map(ord, spec['id'])) % 97, wheels_g)

    ws = max(sh.w(y) for y in sh.stations(.2))
    meta = dict(ad=spec['name'], tip=spec['kind'], kutle_kg=spec['mass'], boya_malzemesi='Boya_' + spec['id'],
                yaris_no=spec['number'], plaka=spec['plate'],
                uzunluk_m=round(yR - yF + .1, 2), genislik_m=round(2 * ws, 2), yukseklik_m=round(ctz, 2),
                carpisma_kutusu=dict(merkez_blender=[0, round((yF + yR) / 2, 3), round((sh.base(0)[2] + ctz) / 2, 3)],
                                     boyut=[round(2 * ws, 3), round(yR - yF, 3), round(ctz - sh.base(0)[2], 3)]),
                tekerlek=dict(yaricap=wh['r'], genislik=wh['w'],
                              konumlar_blender={'Teker_OnSol': [wh['x'], wh['yf'], wh['r']], 'Teker_OnSag': [-wh['x'], wh['yf'], wh['r']],
                                                'Teker_ArkaSol': [wh['x'], wh['yr'], wh['r']], 'Teker_ArkaSag': [-wh['x'], wh['yr'], wh['r']]}),
                hasar_anahtarlari=['Hasar_On', 'Hasar_Arka', 'Hasar_Sol', 'Hasar_Sag'],
                hasar_alan_nesneler=['Govde', 'Kabin'],
                kopabilir_parcalar=['Tampon_On', 'Tampon_Arka', 'Aynalar'])
    return root, meta


# ================================================================ arena parçaları
def tire_simple(bm, matrix, R=.46, w=.26, mi=0, seg=16):
    hw = w / 2
    prof = [(R * .62, hw * .8), (R - .04, hw), (R, hw * .6), (R, -hw * .6), (R - .04, -hw), (R * .62, -hw * .8)]
    revolve(bm, prof, seg, mi, matrix=matrix, closed=True)


def build_barrier(coll):
    s = Slots()
    beton, sari, siyah = mat('Beton', '#8f8b84', .88), mat('Serit_Sari', '#f2c230', .55), mat('Serit_Siyah', '#1a1510', .6)
    root = empty('Bariyer', coll)
    bm = bmesh.new()
    prof = [(-.32, 0), (.32, 0), (.32, .08), (.13, .3), (.1, .82), (-.1, .82), (-.13, .3), (-.32, .08)]
    L = 3.0
    xs = [-L / 2 + .02 + i * (L - .04) / 6 for i in range(7)]
    rings = [[bm.verts.new((x, y, z)) for y, z in prof] for x in xs]
    for a, b in zip(rings, rings[1:]):
        for i in range(len(prof)):
            j = (i + 1) % len(prof)
            bm.faces.new((a[i], a[j], b[j], b[i])).material_index = s(beton)
    bm.faces.new(rings[0]).material_index = s(beton)
    bm.faces.new(list(reversed(rings[-1]))).material_index = s(beton)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for k in range(6):
        x0 = xs[k]
        add_box(bm, (x0 + (L - .04) / 12, 0, .77), ((L - .04) / 6, .215, .12), s(sari if k % 2 == 0 else siyah))
    for x in (-.8, .8):   # forklift boşluğu ve kaldırma halkaları
        add_box(bm, (x, 0, .03), (.35, .66, .06), s(siyah))
        add_torus(bm, Matrix.Translation((x, 0, .83)) @ Matrix.Rotation(math.pi / 2, 4, 'X'), .05, .012, s(mat('Pas', '#6b3a1c', .95)), 10, 4)
    add_text(bm, 'HA-07', .08, Matrix.Translation((.9, -.135, .45)) @ Matrix.Rotation(-.12, 4, 'X') @ frame(*FACE_FRONT), s(siyah), .002)
    mesh_obj('Bariyer_Govde', bm, s, coll, root)
    return root


def build_tire_pile(coll):
    s = Slots()
    lastik = MATS['Lastik']
    root = empty('Lastik_Yigini', coll)
    bm = bmesh.new()
    up = Matrix.Rotation(math.pi / 2, 4, 'Y')
    rng = random.Random(3)

    def stack(x, y, n):
        for k in range(n):
            M = Matrix.Translation((x + rng.uniform(-.03, .03), y + rng.uniform(-.03, .03), .13 + k * .255)) @ Matrix.Rotation(rng.uniform(-.06, .06), 4, 'X') @ up
            tire_simple(bm, M, mi=s(lastik))
    stack(0, 0, 4)
    for i in range(6):
        a = i / 6 * TAU + .3
        stack(math.cos(a) * .92, math.sin(a) * .92, 3 if i % 2 else 2)
    # yaslanmış tek lastik
    tire_simple(bm, Matrix.Translation((1.55, .3, .38)) @ Matrix.Rotation(.4, 4, 'Z') @ Matrix.Rotation(-.35, 4, 'Y'), mi=s(lastik))
    mesh_obj('Lastikler', bm, s, coll, root, smooth=50)
    return root


def build_repair(coll):
    s = Slots()
    yesil, beyaz = mat('Onarim_Yesil', '#3f9d35', .55, coat=.3), MATS['Beyaz']
    root = empty('Onarim_Kutusu', coll)
    bm = bmesh.new()
    S = .8
    add_box(bm, (0, 0, S / 2), (S, S * .75, S * .8), s(yesil), bev=.05)
    add_box(bm, (0, 0, S * .8 + .01), (S * .92, S * .68, .03), s(MATS['Siyah']))
    add_box(bm, (0, 0, S * .4), (S + .01, S * .75 + .01, .04), s(MATS['Siyah']))   # kapak çizgisi
    for sx in (-1, 1):
        add_box(bm, (sx * .22, -S * .375 - .01, S * .42), (.08, .03, .12), s(MATS['Krom']), bev=.01)   # mandallar
    add_tube(bm, [(-.18, 0, S * .8), (-.15, 0, S * .8 + .1), (.15, 0, S * .8 + .1), (.18, 0, S * .8)], .02, s(MATS['Siyah']))
    for face, c in ((FACE_FRONT, (0, -S * .375 - .005, S * .58)), (FACE_BACK, (0, S * .375 + .005, S * .58)), (FACE_LEFT, (S / 2 + .005, 0, S * .58)), (FACE_RIGHT, (-S / 2 - .005, 0, S * .58))):
        X, Y, Z = (Vector(a) for a in face)
        rot = frame(X, Y, Z).to_3x3().to_4x4()
        add_box(bm, Vector(c), (.26, .08, .012), s(beyaz), rot=rot)
        add_box(bm, Vector(c), (.08, .26, .013), s(beyaz), rot=rot)
    add_text(bm, 'TAMİR', .07, Matrix.Translation((0, -S * .375 - .006, S * .22)) @ frame(*FACE_FRONT), s(beyaz), .002)
    mesh_obj('Kutu', bm, s, coll, root)
    return root


def build_nitro(coll):
    s = Slots()
    mavi = mat('Nitro_Mavi', '#2a7fd0', .25, .6, coat=.6)
    root = empty('Nitro_Tupu', coll)
    bm = bmesh.new()
    prof = [(.0, .0), (.2, .0), (.22, .04), (.22, .82), (.18, .9), (.08, .95), (.0, .95)]
    revolve(bm, [(r, z) for r, z in prof], 20, s(mavi), matrix=Matrix.Rotation(-math.pi / 2, 4, 'Y'))
    add_cyl(bm, (0, 0, .94), (0, 0, 1.02), .05, s(MATS['Krom']), 12)
    add_cyl(bm, (0, 0, 1.02), (0, 0, 1.06), .07, s(MATS['Siyah']), 12)
    add_cyl(bm, (0, -.02, 1.0), (0, -.12, 1.0), .02, s(MATS['Krom']), 8)
    add_cyl(bm, (.06, .03, 1.03), (.06, .03, 1.06), .035, s(MATS['Beyaz']), 12)   # manometre
    for z in (.25, .7):
        add_cyl(bm, (0, 0, z), (0, 0, z + .05), .226, s(MATS['Siyah']), 20)
    add_cyl(bm, (0, 0, .4), (0, 0, .58), .224, s(MATS['Beyaz']), 20)
    add_text(bm, 'N2O', .1, Matrix.Translation((0, -.225, .49)) @ frame(*FACE_FRONT), s(MATS['Siyah']), .003)
    mesh_obj('Tup', bm, s, coll, root)
    return root


def build_barrels(coll, name, spots, seed):
    s = Slots()
    root = empty(name, coll)
    bm = bmesh.new()
    rng = random.Random(seed)
    cols = [MATS['Varil_Kirmizi'], mat('Varil_Mavi', '#2f5f9e', .55, .3), mat('Varil_Pas', '#6b3a1c', .9, .2)]
    for (x, y, lying) in spots:
        c = s(rng.choice(cols))
        if lying:
            M = Matrix.Translation((x, y, .3)) @ Matrix.Rotation(rng.uniform(0, 3), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y')
        else:
            M = Matrix.Translation((x, y, 0))
        p1, p2 = M @ Vector((0, 0, 0)), M @ Vector((0, 0, .9))
        if lying:
            p1, p2 = M @ Vector((0, 0, -.45)), M @ Vector((0, 0, .45))
        add_cyl(bm, p1, p2, .3, c, 16)
        d = (p2 - p1).normalized()
        rot = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
        for t in (.3, .7):
            add_torus(bm, Matrix.Translation(p1.lerp(p2, t)) @ rot, .3, .015, c, 16, 4)
    mesh_obj('Variller', bm, s, coll, root)
    return root


def build_light_tower(coll):
    s = Slots()
    root = empty('Isik_Kulesi', coll)
    bm = bmesh.new()
    C = s(MATS['Celik'])
    for sx in (-1, 1):
        for sy in (-1, 1):
            add_cyl(bm, (sx * .5, sy * .5, 0), (sx * .15, sy * .15, 11), .05, C, 6)
    for k in range(8):
        z0, z1 = k * 1.35, (k + 1) * 1.35
        f0, f1 = .5 - .35 * z0 / 11, .5 - .35 * z1 / 11
        for (ax, ay, bx, by) in ((-1, -1, 1, -1), (1, -1, 1, 1), (1, 1, -1, 1), (-1, 1, -1, -1)):
            add_cyl(bm, (ax * f0, ay * f0, z0), (bx * f1, by * f1, z1), .02, C, 4)
    add_box(bm, (0, 0, 11.1), (2.6, .3, .2), C)
    add_box(bm, (0, 0, 12.1), (2.6, .3, .2), C)
    for k in range(4):
        x = -.95 + k * .63
        for z in (11.6, 12.6):
            add_box(bm, (x, -.1, z), (.5, .3, .4), s(MATS['Far_Govde']), bev=.03)
            add_box(bm, (x, -.26, z), (.42, .02, .32), s(MATS['Far']))
    mesh_obj('Kule', bm, s, coll, root, smooth=0)
    return root


def build_banner(coll):
    s = Slots()
    root = empty('Afis', coll)
    bm = bmesh.new()
    for x in (-5, 5):
        add_cyl(bm, (x, 0, 0), (x, 0, 4.2), .12, s(MATS['Celik']), 10)
    add_box(bm, (0, 0, 3.2), (11, .12, 1.8), s(mat('Afis_Zemin', '#1a1510', .7)), bev=.03)
    add_box(bm, (0, -.065, 3.2), (10.6, .01, 1.5), s(MATS['Serit_Sari'] if 'Serit_Sari' in MATS else mat('Serit_Sari', '#f2c230', .55)))
    add_text(bm, 'HURDA ARENA', 1.05, Matrix.Translation((0, -.075, 3.12)) @ frame(*FACE_FRONT), s(mat('Afis_Zemin', '#1a1510', .7)), .02)
    mesh_obj('Afis_Govde', bm, s, coll, root, smooth=0)
    return root


def build_ground(coll, sx=110, sy=80, res=.5):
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
        grit = noise.noise(v.co * 1.7)
        col = col * (1 + grit * .08)
        oil = noise.noise(v.co * .21 + Vector((40, 9, 3)))
        if oil > .55:
            col = col.lerp(Vector(srgb('#221a12')), clamp((oil - .55) * 4, 0, .85))
        if abs(v.co.x) > 32.6 or abs(v.co.y) > 20.6:   # arena dışı: sıkıştırılmış çakıl
            col = col.lerp(Vector(srgb('#6d6458')), .55)
        attr.data[i].color = (*col, 1)
    m = bpy.data.materials.new('Zemin')
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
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


# ================================================================ sahne yardımcıları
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


def set_damage(root, values):
    for o in tree(root):
        if o.type == 'MESH' and o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks:
                if kb.name in values:
                    kb.value = values[kb.name]


def damaged_copy(src, coll, loc, rot_z, values, replace_paint=None):
    """Kaynağın hasarlı hâlini sabit örgü olarak kopyalar; kaynağın anahtarları sıfıra döner."""
    set_damage(src, values)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    baked = {}
    for o in tree(src):
        if o.type == 'MESH':
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            if replace_paint:
                for i, m in enumerate(me.materials):
                    if m and (m.name.startswith('Boya_') or m.name == 'Cam'):
                        me.materials[i] = replace_paint
            baked[o] = me
    set_damage(src, {k: 0. for k in values})

    def rec(o, parent):
        c = o.copy()
        if o in baked:
            c.data = baked[o]
        coll.objects.link(c)
        c.parent = parent
        for ch in o.children:
            rec(ch, c)
        return c
    r = rec(src, None)
    r.location = loc
    r.rotation_euler = (0, 0, rot_z)
    return r


def export_glb(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    path = os.path.join(OUT, 'glb', name + '.glb')
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_morph=True, export_apply=False)
    try:
        bpy.ops.export_scene.gltf(export_vertex_color='ACTIVE', **kw)
    except TypeError:
        bpy.ops.export_scene.gltf(**kw)
    return path


# ================================================================ ana akış
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for d in ('glb', 'onizleme'):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    for f in os.listdir(os.path.join(OUT, 'glb')):
        os.remove(os.path.join(OUT, 'glb', f))
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    common_mats()

    c_cars = new_coll('Araclar')
    c_props = new_coll('Arena_Parcalari')
    c_ground = new_coll('Zemin')
    c_arena = new_coll('Arena')
    c_dmg = new_coll('Hasar_Onizleme')

    metas, roots, car_colls = {}, {}, {}
    for spec in CARS:
        cc = new_coll('Arac_' + spec['name'], c_cars)
        root, meta = build_car(spec, cc)
        roots[spec['id']], metas[spec['id']], car_colls[spec['id']] = root, meta, cc

    props = dict(bariyer=build_barrier(c_props), lastik_yigini=build_tire_pile(c_props),
                 onarim_kutusu=build_repair(c_props), nitro_tupu=build_nitro(c_props))

    for k, r in roots.items():
        export_glb(tree(r), 'arac_' + k)
    for k, r in props.items():
        export_glb(tree(r), k)

    # ---------------- Arena (64 x 40 m iç alan)
    ground = build_ground(c_ground)
    AX, AY = 32.3, 20.3
    deco = []
    for i in range(22):
        x = -31.5 + i * 3
        deco.append(copy_tree(props['bariyer'], c_arena, (x, -AY, 0)))
        deco.append(copy_tree(props['bariyer'], c_arena, (x, AY, 0)))
    for i in range(14):
        y = -19.5 + i * 3
        deco.append(copy_tree(props['bariyer'], c_arena, (-AX, y, 0), math.pi / 2))
        deco.append(copy_tree(props['bariyer'], c_arena, (AX, y, 0), math.pi / 2))
    for i, (x, y) in enumerate([(-12, -7), (12, -7), (-12, 7), (12, 7), (0, 0)]):
        p = copy_tree(props['lastik_yigini'], c_arena, (x, y, 0), random.Random(i).uniform(0, 6))
        if (x, y) == (0, 0):
            p.scale = (1.4, 1.4, 1.15)
        deco.append(p)
    tower = build_light_tower(c_props)
    for (x, y) in [(-36, -24), (36, -24), (-36, 24), (36, 24)]:
        deco.append(copy_tree(tower, c_arena, (x, y, 0), math.atan2(-x, y)))
    banner = build_banner(c_props)
    deco.append(copy_tree(banner, c_arena, (0, 24.5, 0)))
    for k, spots in enumerate([[(-34.5, 10, 0), (-35.2, 10.5, 0), (-34.8, 11.3, 0), (-35.5, 9.4, 1)],
                               [(34.6, -12, 0), (35.3, -11.4, 0), (35.6, -12.6, 1)],
                               [(-20, 22.6, 0), (-19.3, 23.1, 0), (-21, 23.3, 1)]]):
        deco.append(build_barrels(c_arena, 'Variller_%d' % k, spots, k))
    # hurda yığını (dekor): ezilmiş araçlar üst üste
    hurda = mat('Hurda_Boya', '#5a3a26', .9, .2, grime=True)
    pile = empty('Hurda_Yigini', c_arena, (37, 13, 0))
    for k, (cid, z, a) in enumerate([('tosun', 0, .3), ('pasli', 1.0, -.2), ('bickin', 1.85, .6)]):
        r = damaged_copy(roots[cid], c_arena, (0, 0, z), a, {'Hasar_On': 1, 'Hasar_Sol': 1, 'Hasar_Sag': .8, 'Hasar_Arka': .7}, hurda)
        r.scale = (1, 1, .72)
        r.parent = pile
    deco.append(pile)
    arena_objs = [ground]
    for o in deco:
        arena_objs += tree(o)
    export_glb(arena_objs, 'arena')

    # gösterim için arenadaki araçlar
    c_arena_cars = new_coll('Arena_Araclari', c_arena)
    for (k, x, y, a) in [('tosun', -6, -3.5, -.9), ('pasli', 7.5, 4, 2.3), ('bickin', 5, -6, .6), ('kocabas', -8, 5, 3.6)]:
        copy_tree(roots[k], c_arena_cars, (x, y, 0), a)
    copy_tree(props['onarim_kutusu'], c_arena_cars, (-3, 9, 0), .4)
    copy_tree(props['nitro_tupu'], c_arena_cars, (17, -3, 0))

    # vitrin sırası
    for i, k in enumerate(['tosun', 'pasli', 'bickin', 'kocabas']):
        roots[k].location = (-8.1 + i * 5.4, -25.5, 0)
        roots[k].rotation_euler = (0, 0, math.radians(-28))
    for i, k in enumerate(['bariyer', 'lastik_yigini', 'onarim_kutusu', 'nitro_tupu']):
        props[k].location = (-6 + i * 4, -31, 0)
    tower.location = (-60, -60, 0)
    banner.location = (-60, -70, 0)

    # hasar önizlemesi
    copy_tree(roots['tosun'], c_dmg, (-2.6, -25.5, 0), math.radians(-35))
    bad = damaged_copy(roots['tosun'], c_dmg, (2.6, -25.5, 0), math.radians(-35), {'Hasar_On': 1.0, 'Hasar_Sol': 1.0})
    for o in tree(bad):
        if o.name.startswith('Tampon_On'):
            o.location.z -= .14
            o.location.y -= .3
            o.rotation_euler = (math.radians(-12), math.radians(10), .3)
        if o.name.startswith('Aynalar'):
            o.hide_render = True

    with open(os.path.join(OUT, 'araclar.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(birim='metre', blender_eksenleri='Z yukarı, araç önü -Y, sol +X',
                       gltf_eksenleri='Y yukarı, araç önü +Z, sol +X (Blender (x,y,z) -> glTF (x,z,-y))',
                       kir_katmani='COLOR_0 (Kir): taban rengiyle çarpılır',
                       araclar=metas), f, ensure_ascii=False, indent=2)

    setup_render(scene)
    c_dmg.hide_viewport = True
    c_dmg.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'hurda_arena.blend'), compress=True)

    if RENDER:
        do_renders(scene, c_cars, car_colls, c_props, c_arena, c_dmg)


def setup_render(scene):
    world = bpy.data.worlds.new('Gokyuzu')
    scene.world = world
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    bg = world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (*srgb('#c3ccd3'), 1)
    bg.inputs['Strength'].default_value = .75
    sun = bpy.data.lights.new('Gunes', 'SUN')
    sun.energy = 4.2
    sun.angle = math.radians(4)
    so = bpy.data.objects.new('Gunes', sun)
    scene.collection.objects.link(so)
    so.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))
    cam = bpy.data.cameras.new('Kamera')
    co = bpy.data.objects.new('Kamera', cam)
    scene.collection.objects.link(co)
    scene.camera = co
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    scene.render.image_settings.file_format = 'PNG'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    aim(co, (11, -38, 6.5), (0, -26, .9), 42)


def aim(cam, pos, target, lens, dof=None):
    cam.location = pos
    d = Vector(target) - Vector(pos)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens
    cam.data.dof.use_dof = dof is not None
    if dof:
        cam.data.dof.focus_distance = d.length
        cam.data.dof.aperture_fstop = dof


def do_renders(scene, c_cars, car_colls, c_props, c_arena, c_dmg):
    cam = scene.camera

    def shot(name):
        scene.render.filepath = os.path.join(OUT, 'onizleme', name)
        bpy.ops.render.render(write_still=True)
        print('render:', name, flush=True)

    c_props.hide_render = True
    c_dmg.hide_render = True
    aim(cam, (10, -38, 6), (0, -25.5, .8), 46)
    shot('araclar.png')

    for i, k in enumerate(['tosun', 'pasli', 'bickin', 'kocabas']):
        for kk, cc in car_colls.items():
            cc.hide_render = kk != k
        x = -8.1 + i * 5.4
        aim(cam, (x - 1.2, -25.5 - 6.4, 1.75), (x + .15, -25.5, .72), 55, dof=5.6)
        shot('arac_%s.png' % k)
    for cc in car_colls.values():
        cc.hide_render = False

    c_cars.hide_render = True
    c_dmg.hide_render = False
    aim(cam, (4, -33.5, 3.6), (0, -25.6, .7), 48)
    shot('hasar.png')

    c_dmg.hide_render = True
    aim(cam, (0, -50, 34), (0, -1, 0), 28)
    shot('arena.png')

    c_arena.hide_render = True
    c_props.hide_render = False
    aim(cam, (3, -38.5, 4.2), (0, -31, .6), 40)
    shot('parcalar.png')


main()
