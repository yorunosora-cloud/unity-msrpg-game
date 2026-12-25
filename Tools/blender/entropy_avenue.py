"""엔트로피의 대로 (볼츠만 열공화국): 링슈트라세풍 환상 대로. 걸어갈수록 무질서가 늘어난다(게임적 설정).
입구 개선문 -> 정연한 거리(좌 따뜻 / 우 차가움) -> 섞여 가는 거리 -> 흩어진 거리 -> 녹아내린 시청사.
다 지은 뒤 한 번에: 긴 모서리를 잘게 나누고, 안쪽일수록 녹인 다음, 거리를 원호로 휜다.
실행: blender -b -P entropy_avenue.py -- <fbx> <미리보기 폴더>"""
import bpy, bmesh, math, os, sys, random
from mathutils.bvhtree import BVHTree
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1877)
L = 300.0                                            # 대로 길이
RING = 330.0                                         # 환상 대로의 반지름

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
IRON = mat('CastIron', '#33302C', 0.5, 0.6); BRASS = mat('Brass', '#B08D57', 0.3, 0.85); ROAD = mat('Cobble', '#6F6A64'); WALK = mat('Sidewalk', '#B9AF9C')
CURB = mat('Curb', '#D6CEBC'); BARK = mat('Bark', '#5A4030'); LEAF = mat('Leaf', '#5F8A3C'); LEAFW = mat('LeafWarm', '#C77A35'); LEAFC = mat('LeafCool', '#4E8A86'); LEAFL = mat('LeafLuke', '#8A8A5E')
PAPER = mat('Paper', '#EEE8D8'); STEAM = mat('Steam', '#F1EFEA'); DOOR = mat('Door', '#4A3226'); WATER = mat('Water', '#67AFCF', 0.1, 0.1)
HOT = glow('NeonHotLamp', '#FFA646', 4.0); COLD = glow('NeonColdLamp', '#7FC4FF', 4.0); MILD = glow('NeonMildLamp', '#E9DDB8', 2.5)
def palette(key, wall, trim, roof, pane):
    return dict(wall=mat(key + 'Wall', wall), trim=mat(key + 'Trim', trim), roof=mat(key + 'Roof', roof, 0.6, 0.2), pane=mat(key + 'Pane', pane, 0.2, 0.3))
WARM = palette('Warm', '#D39A62', '#F3E0BE', '#A24A30', '#7A3F24')
COOL = palette('Cool', '#9DB4C8', '#E6EEF4', '#35577C', '#243F63')
SAND = palette('Sand', '#C8B496', '#EADFC8', '#5E6E66', '#38424A')
LUKE = palette('Luke', '#B3A893', '#CFC8B8', '#7E776E', '#5A5A58')

def ball(x, y, z, r, m, seg=8):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/5) + 0.02, r - r*math.cos(math.pi*i/5)) for i in range(6)], m, seg, False)
def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def rbox(name, c, size, material, rz=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def disorder(y): return min(1.0, max(0.0, y/L))

# ═════ 건물: (0, y0) 에서 +x 쪽으로 깊이 18, 정면이 x=0 (거리 쪽은 -x) ═════
def window(u, z, w, h, kind, pal):
    """u = 거리 방향 위치. 정면(x=0) 에 붙는다."""
    r = w/2
    if kind == 'classic': pts = [(-r, 0), (r, 0), (r, h), (-r, h)]
    elif kind == 'gothic': pts = [(-r, 0), (r, 0), (r, h*0.65), (r*0.6, h*0.88), (0, h*1.1), (-r*0.6, h*0.88), (-r, h*0.65)]
    elif kind == 'renaissance': pts = [(-r, 0), (r, 0)] + [(r*math.cos(math.pi*i/8), h - r + r*math.sin(math.pi*i/8)) for i in range(9)]
    else: pts = [(r*math.cos(2*math.pi*i/14), h/2 + h*0.5*math.sin(2*math.pi*i/14)) for i in range(14)]
    obj('pane', [(-0.3, u + a, z + b) for a, b in pts], [tuple(range(len(pts)))], pal['pane'])
    tube('frame', [(-0.38, u + a, z + b) for a, b in pts + pts[:1]], 0.17, pal['trim'], 4)
    tube('mull', [(-0.34, u, z), (-0.34, u, z + h)], 0.07, pal['trim'], 4)
    rbox('sill', (-0.3, u, z - 0.18), (0.6, w + 0.7, 0.25), pal['trim'])
    if kind == 'classic': tube('ped', [(-0.3, u - r - 0.35, z + h + 0.35), (-0.3, u, z + h + 1.0), (-0.3, u + r + 0.35, z + h + 0.35), (-0.3, u - r - 0.35, z + h + 0.35)], 0.13, pal['trim'], 4)
    if kind == 'baroque':
        tube('scroll', [(-0.3, u + (r + 0.4)*math.cos(math.pi*i/10), z + h + 0.1 + 0.55*math.sin(math.pi*i/10)) for i in range(11)], 0.14, BRASS, 4)

def chimney(x, y, z):
    rbox('chimney', (x, y, z + 1.6), (1.4, 1.4, 3.2), WARM['roof']); rbox('chimney_cap', (x, y, z + 3.4), (1.8, 1.8, 0.4), IRON)
    if y > L*0.35: return
    for k in range(2): ball(x + 0.4*k, y, z + 4.5 + 1.3*k, 0.6 + 0.25*k, STEAM)

def building(y0, w, kind, pal, floors, wallpal=None):
    H = floors*5.0 + 1.0
    cy = y0 + w/2
    wp = wallpal or pal
    rbox('body', (9.0, cy, H/2), (18.0, w - 0.8, H), wp['wall'])
    rbox('base', (8.8, cy, 1.0), (18.8, w - 0.4, 2.0), pal['trim'])
    for f in range(1, floors + 1): rbox('band', (8.8, cy, 1.0 + 5.0*f), (18.6 if f < floors else 19.8, w - (0.6 if f < floors else 0.1), 0.3 if f < floors else 0.9), pal['trim'])
    n = max(3, int(w/5.0))
    door_i = n//2
    for f in range(floors):
        for i in range(n):
            u = y0 + w*(i + 0.5)/n
            if f == 0 and i == door_i:
                pts = [(-1.7, 0), (1.7, 0)] + [(1.7*math.cos(math.pi*k/8), 3.4 + 1.7*math.sin(math.pi*k/8)) for k in range(9)]
                obj('door', [(-0.3, u + a, b) for a, b in pts], [tuple(range(len(pts)))], DOOR)
                tube('door_frame', [(-0.25, u + a, b) for a, b in pts[1:] + pts[:1]], 0.3, pal['trim'], 5)
                continue
            window(u, 2.2 + 5.0*f, 2.3, 3.0, kind, pal)
    z = H + 0.45
    y1, y2 = y0 + 0.4, y0 + w - 0.4
    if kind == 'gothic':
        obj('roof', [(0, y1, z), (18, y1, z), (18, y2, z), (0, y2, z), (9, y1, z + 11), (9, y2, z + 11)], [(0, 3, 5, 4), (1, 4, 5, 2), (0, 4, 1), (3, 2, 5), (0, 1, 2, 3)], pal['roof'])
        for i in range(n + 1):
            u = y1 + (y2 - y1)*i/n
            lathe('spire', (0.3, u, z - 1.0), [(0.55, 0), (0.55, 2.4), (0.75, 2.6), (0.05, 6.4)], pal['trim'], 6, False)
    else:
        obj('roof', [(0, y1, z), (18, y1, z), (18, y2, z), (0, y2, z), (3, y1 + 2.5, z + 4.5), (15, y1 + 2.5, z + 4.5), (15, y2 - 2.5, z + 4.5), (3, y2 - 2.5, z + 4.5)],
            [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)], pal['roof'])
    if kind == 'classic':
        for i in range(n + 1):
            u = y0 + 0.8 + (w - 1.6)*i/n
            lathe('pilaster', (-0.5, u, 6.0), [(0.55, 0), (0.45, 0.4), (0.38, H - 6.4), (0.62, H - 5.9)], pal['trim'], 8)
        obj('pediment', [(-0.9, cy - 5, H + 0.9), (-0.9, cy + 5, H + 0.9), (-0.9, cy, H + 4.0), (0.6, cy - 5, H + 0.9), (0.6, cy + 5, H + 0.9), (0.6, cy, H + 4.0)],
            [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5)], pal['trim'])
    if kind == 'renaissance':
        lathe('drum', (6.0, cy, z + 3.0), [(4.4, 0), (4.4, 4.0), (4.9, 4.4)], wp['wall'], 16, False)
        lathe('cupola', (6.0, cy, z + 7.4), [(4.4, 0), (4.0, 2.0), (2.8, 3.5), (1.0, 4.3), (0.3, 6.6)], pal['roof'], 16)
    if kind == 'baroque':
        tube('curl', [(-0.4, cy - 6 + 12*i/24, H + 0.9 + 3.4*math.sin(math.pi*i/24) + 0.7*math.sin(3*math.pi*i/24)) for i in range(25)], 0.45, pal['trim'], 5)
        ball(-0.4, cy, H + 5.6, 1.0, BRASS)
        for u in (cy - 7, cy + 7):                    # 지붕 위 조각상
            lathe('statue', (0.6, u, H + 0.9), [(0.8, 0), (0.55, 1.0), (0.75, 2.0), (0.3, 2.9)], CURB, 8); ball(0.6, u, H + 4.2, 0.42, CURB)
        for u in (y0 + 1.0, y0 + w - 1.0): lathe('bcol', (-0.6, u, 2.0), [(0.7, 0), (0.45, 1.0), (0.65, H*0.45), (0.4, H - 2.0), (0.8, H - 1.4)], pal['trim'], 10)
    chimney(12.0, y0 + w*0.28, z + 2.5); chimney(14.0, y0 + w*0.74, z + 2.5)

def drip(x, y, top, length, r, m, flat=1.0):
    """top 에 매달려 length 만큼 흘러내린 자국. flat<1 이면 x 방향으로 납작해 벽에 붙는다."""
    b = mark()
    lathe('drip', (0, 0, -length), [(0.03, 0), (r*0.8, r*0.5), (r*0.85, r*1.2), (r*0.4, r*2.2), (r*0.34, max(r*2.6, length*0.6)), (r*0.6, max(r*2.8, length*0.85)), (r*1.5, length)], m, 10)
    transform(b, Matrix.Translation((x, y, top)) @ Matrix.Scale(flat, 4, (1, 0, 0)))
def puddle(x, y, rx, ry, z, m):
    n = 20; k = [random.uniform(0.65, 1.25) for _ in range(n)]
    v = [(x + rx*k[i]*math.cos(2*math.pi*i/n), y + ry*k[i]*math.sin(2*math.pi*i/n), z) for i in range(n)]
    obj('puddle', v + [(a, b, z + 0.22) for a, b, _ in [(x + (a - x)*0.8, y + (b - y)*0.8, 0) for a, b, _ in v]],
        [(i, (i+1) % n, (i+1) % n + n, i + n) for i in range(n)] + [tuple(range(n, 2*n))], m, True)
def melting(y0, w, floors, wp, pal, t):
    """건물 정면(x=0)에서 흘러내리는 방울과 밑동의 웅덩이."""
    d = max(0.0, (t - 0.4)/0.6)
    if d <= 0: return
    H = floors*5.0 + 1.0
    for f in range(1, floors + 1):
        for i in range(int(d*w*0.3)):
            u = random.uniform(y0 + 0.8, y0 + w - 0.8); top = 1.0 + 5.0*f
            drip(-0.35 if f < floors else -0.7, u, top + 0.2, min(top - 0.6, random.uniform(1.5, 3.0 + 7.0*d)), random.uniform(0.3, 0.45 + 0.5*d),
                 random.choice((pal['trim'], pal['trim'], wp['wall'])), 0.4)
    for i in range(int(1 + 3*d)):
        puddle(-1.0 - random.uniform(0, 2.5*d), random.uniform(y0 + 3, y0 + w - 3), 1.5 + 4.5*d, 2.5 + 4.0*d, 0.58 + 0.03*i, random.choice((wp['wall'], pal['trim'])))

def smooth01(a, b, x):
    t = min(1.0, max(0.0, (x - a)/(b - a)))
    return t*t*(3 - 2*t)
def mound(x, y, rx, ry, h, m):
    b = mark()
    lathe('mound', (0, 0, 0), [(1.0, 0), (0.97, 0.3), (0.86, 0.65), (0.64, 0.9), (0.34, 1.0), (0.02, 1.03)], m, 24)
    transform(b, Matrix.Translation((x, y, 0.4)) @ Matrix.Diagonal((rx, ry, h, 1.0)))
MELTED = []                                          # 이미 잘게 나뉜 녹은 덩어리
def joined(objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = next(o for o in objs if o.type == 'MESH')
    bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
    one = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return one
def soften(before, field, m, axis=0, plane=0.0):
    """벽·지붕·장식은 하나의 덩어리로 다시 만들어 뭉개고, 창과 문은 그 표면에 달라붙어 흘러내리게 한 뒤, 통째로 녹인다.
    axis/plane = 정면이 바라보는 축과 원래 정면 위치."""
    objs = list(mark() - before)
    DETAIL = ('pane', 'frame', 'mull', 'door', 'door_frame')
    details = [o for o in objs if o.name.split('.')[0] in DETAIL]
    detail = joined(details)
    one = joined([o for o in mark() - before if o != detail])
    me = one.data
    tree = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(q.vertices) for q in me.polygons])
    colors = [q.material_index for q in me.polygons]
    me.remesh_voxel_size = 0.42
    bpy.ops.object.select_all(action='DESELECT'); one.select_set(True); bpy.context.view_layer.objects.active = one
    bpy.ops.object.voxel_remesh()
    me = one.data
    bm = bmesh.new(); bm.from_mesh(me)
    for _ in range(int(2 + 12*m)): bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    up = Vector((0, 0, 1))
    for q in bm.faces:
        c = q.calc_center_median(); n = q.normal
        if abs(n.z) < 0.7:                                      # 세로 면: 위의 색이 혀처럼 흘러내린다
            h = c.y + c.x
            c = c + up*m*(5.0*(0.5 + 0.5*math.sin(h*0.55 + 1.4*math.sin(h*0.17)))**2 + 0.4)
        hit = tree.ray_cast(c + n*1.3, -n, 2.6)
        k = hit[2]
        if k is None: k = tree.find_nearest(c)[2]
        q.material_index = colors[k]
    for _ in range(4):                                          # 얼룩 없애기: 이웃 면의 색으로 다수결
        new = []
        for q in bm.faces:
            near = [q.material_index] + [f.material_index for e in q.edges for f in e.link_faces if f != q]
            new.append(max(set(near), key=near.count))
        for q, k in zip(bm.faces, new): q.material_index = k
    bm.to_mesh(me); bm.free(); me.update()
    dec = one.modifiers.new('less', 'DECIMATE'); dec.ratio = 0.4
    bpy.ops.object.modifier_apply(modifier=dec.name)
    me = one.data
    surface = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(q.vertices) for q in me.polygons])
    bm = bmesh.new(); bm.from_mesh(detail.data)
    for limit in (1.6, 0.8):
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > limit], cuts=1, use_grid_fill=True)
    direction = Vector((0, 0, 0)); direction[axis] = 1.0
    for v in bm.verts:
        c = v.co.copy(); h = c[1 - axis]
        c.z -= m*1.6*(0.5 + 0.5*math.sin(h*1.7 + math.sin(c.z*0.4)*2.0))**3     # 창틀도 아래로 늘어진다
        depth = c[axis] - plane
        origin = c.copy(); origin[axis] = plane - 9.0
        hit = surface.ray_cast(origin, direction, 24.0)[0]
        if hit is None: hit = surface.find_nearest(c)[0]
        c[axis] = hit[axis] + min(-0.1, depth)
        v.co = c
    bm.to_mesh(detail.data); bm.free()
    for o in (one, detail):
        for v in o.data.vertices: v.co = field(v.co.copy())
        o.data.update(); MELTED.append(o)

def building_field(y0, w, top, m):
    """통째로 녹는 아이스크림: 가장자리가 먼저 무너지고, 앞면이 불룩하게 쏟아지고, 밑이 퍼진다."""
    cy = y0 + w/2; phase = random.uniform(0, 6.28); side = random.choice((-1.0, 1.0))
    def f(p):
        u = max(-1.3, min(1.3, (p.y - cy)/(w/2)))
        t = max(0.0, min(1.2, p.z/top))
        front = 1.0 - smooth01(0.0, 16.0, p.x)                    # 앞쪽일수록 1
        wave = math.sin(u*2.6 + phase)*0.6 + math.sin(u*4.3 - phase*1.7 + p.x*0.25)*0.4
        keep = 1.0 - m*(0.34 + 0.30*u*u + 0.10*wave + 0.06*front) # 남는 높이: 가운데만 봉긋
        z = p.z*max(0.2, keep)
        low = (1.0 - min(1.0, t))**2
        x = p.x - m*front*(7.5*low + 3.2*math.sin(math.pi*min(1.0, t))*(0.7 + 0.5*wave) + 3.5*t*t)
        y = cy + (p.y - cy)*(1.0 + m*(0.30*low - 0.22*t*t)) + m*side*3.0*t*t + m*1.2*wave*math.sin(math.pi*min(1.0, t))
        return Vector((x, y, max(0.3, z)))
    return f

STYLES = ('classic', 'gothic', 'renaissance', 'baroque')
for sx in (-1, 1):
    y = 4.0
    while y < L - 6:
        t = disorder(y + 10)
        if t < 0.3:
            kind, pal, w, floors, wp, setback = 'classic', (WARM if sx < 0 else COOL), 20.0, 4, None, 0.0
        elif t < 0.66:
            kind = 'classic' if random.random() < 0.4 else random.choice(STYLES)
            pal = random.choice((WARM, COOL, SAND)); wp = random.choice((None, WARM, COOL, SAND))
            w, floors, setback = random.uniform(17, 23), random.choice((3, 4, 4, 5)), random.uniform(0.0, 1.5)
        else:
            kind = random.choice(STYLES); pal = LUKE if random.random() < 0.7 else random.choice((SAND, WARM, COOL))
            wp = LUKE; w, floors, setback = random.uniform(17, 23), random.choice((3, 4, 5)), random.uniform(0.0, 2.0)
        b = mark(); building(y, w, kind, pal, floors, wp); melting(y, w, floors, wp or pal, pal, t)
        melt_m = smooth01(0.28, 0.92, t)
        if melt_m > 0.02:
            body = (wp or pal)['wall']
            soften(b, building_field(y, w, floors*5.0 + 7.0, melt_m), melt_m)
            for i in range(2 + int(3*melt_m)):
                mound(-random.uniform(1.0, 6.0)*melt_m, y + random.uniform(2, w - 2), 1.5 + 5.0*melt_m*random.uniform(0.6, 1.1), 2.0 + 5.0*melt_m*random.uniform(0.6, 1.1),
                      0.5 + 1.8*melt_m*random.uniform(0.5, 1.0), random.choice((body, body, pal['trim'])))
        yaw = random.uniform(-0.03, 0.03)*max(0.0, t - 0.4)*2
        m = Matrix.Translation((26.0 + setback, y + w/2, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation((0, -(y + w/2), 0))
        if sx < 0: m = Matrix.Translation((-26.0 - setback, y + w/2, 0)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(-1, 4, (1, 0, 0)) @ Matrix.Translation((0, -(y + w/2), 0))
        transform(b, m)
        y += w + 0.6

# ═════ 길 ═════
rbox('road', (0, L/2 - 4, 0.12), (30, L + 56, 0.24), ROAD)
for sx in (-1, 1):
    rbox('walk', (sx*21.0, L/2 - 4, 0.28), (12, L + 56, 0.56), WALK)
    rbox('curb', (sx*15.2, L/2 - 4, 0.42), (0.6, L + 56, 0.84), CURB)
for k in range(int(L/6) + 1):                         # 가운데 선: 갈수록 흩어진다
    y = 6.0*k; d = disorder(y)**1.5
    rbox('mark', (random.uniform(-9, 9)*d, y + random.uniform(-3, 3)*d, 0.27), (0.5, 3.0, 0.06), BRASS, rz=random.uniform(-1.6, 1.6)*d)

# ═════ 가로수와 가스등: 입구는 같은 간격, 끝은 제멋대로 ═════
def tree(x, y, lean, leaf, s):
    b = mark()
    tube('trunk', [(0, 0, 0), (0.1, 0.1, 2.6), (-0.1, 0, 4.6)], 0.38, BARK, 6)
    for dx, dy, dz, r in ((0, 0, 6.6, 2.2), (1.3, 0.4, 5.6, 1.4), (-1.3, -0.3, 5.7, 1.5), (0.2, 1.2, 5.4, 1.3), (-0.2, -1.2, 5.5, 1.3), (0.1, 0, 8.3, 1.3)):
        ball(dx, dy, dz, r, leaf, 8)
    lathe('pit', (0, 0, 0.0), [(1.5, 0), (1.5, 0.65)], IRON, 8, False)
    sag = max(0.0, (disorder(y) - 0.5)/0.5)
    if sag > 0:
        for i in range(int(4 + 6*sag)):
            a = random.uniform(0, 6.28); r = random.uniform(0.6, 2.2)
            drip(r*math.cos(a), r*math.sin(a), 5.6, 1.0 + random.uniform(0.5, 3.6)*sag, random.uniform(0.25, 0.55), leaf)
        puddle(0, 0, 1.5 + 2.0*sag, 1.5 + 2.0*sag, 0.67, leaf)
    transform(b, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(lean[0], 4, 'X') @ Matrix.Rotation(lean[1], 4, 'Y') @ Matrix.Scale(s, 4))
def lamp(x, y, lean, light):
    b = mark()
    lathe('lbase', (0, 0, 0), [(0.7, 0), (0.4, 0.5), (0.22, 1.2)], IRON, 8)
    sag = max(0.0, (disorder(y) - 0.5)/0.5)
    if sag <= 0:
        tube('pole', [(0, 0, 1.0), (0, 0, 6.0)], 0.16, IRON, 6)
        tube('arm', [(-1.0, 0, 5.6), (0, 0, 6.2), (1.0, 0, 5.6)], 0.09, IRON, 4)
        for dx, z in ((0, 6.8), (-1.0, 5.0), (1.0, 5.0)):
            ball(dx, 0, z, 0.4, light); lathe('cap', (dx, 0, z + 0.4), [(0.55, 0), (0.08, 0.45)], IRON, 8)
    else:                                             # 녹아서 고개를 숙인다
        side = 1 if x < 0 else -1
        neck = [(side*3.2*sag*(k/8)**2.2, 0, 1.0 + 5.4*math.sin(math.pi*(0.5 + 0.28*sag)*k/8)/math.sin(math.pi*(0.5 + 0.28*sag))*(1 - 0.35*sag*(k/8)**4)) for k in range(9)]
        tube('pole', neck, 0.17, IRON, 6)
        hx, _, hz = neck[-1]
        lathe('cap', (hx, 0, hz - 0.1), [(0.6, 0), (0.1, 0.5)], IRON, 8)
        drip(hx, 0, hz, 0.9 + 1.8*sag, 0.45, light); drip(hx*0.6, 0, hz - 0.6, 0.8 + 1.2*sag, 0.18, IRON)
        puddle(hx, 0, 0.6 + 1.2*sag, 0.6 + 1.0*sag, 0.12, light)
    transform(b, Matrix.Translation((x, y, 0.5)) @ Matrix.Rotation(lean[0], 4, 'X') @ Matrix.Rotation(lean[1], 4, 'Y'))
for i in range(int(L/12)):
    y = 8.0 + 12.0*i; d = max(0.0, disorder(y) - 0.2)*1.25
    for sx in (-1, 1):
        def jit(a): return random.uniform(-a, a)*d
        if random.random() > 0.15*d:
            x = sx*17.6 + jit(7.0); yy = y + jit(9.0)
            leaf = (LEAFW if sx < 0 else LEAFC) if d < 0.1 else (random.choice((LEAF, LEAFW, LEAFC)) if d < 0.65 else LEAFL)
            tree(x, yy, (jit(0.42), jit(0.42)), leaf, 1.0 + jit(0.4))
        light = (HOT if sx < 0 else COLD) if d < 0.1 else (random.choice((HOT, COLD, MILD)) if d < 0.65 else MILD)
        lamp(sx*13.6 + jit(9.0), y + 6.0 + jit(10.0), (jit(0.5), jit(0.5)), light)

# ═════ 낙엽·종이: 입구의 가지런한 더미 ═════
def leafbit(x, y, z, s, m, tilt):
    rbox('bit', (x, y, z), (0.7*s, 0.95*s, 0.06), m, rz=random.uniform(-3, 3)*tilt, rx=random.uniform(-1.4, 1.4)*tilt, ry=random.uniform(-1.4, 1.4)*tilt)
for sx in (-1, 1):
    for y0 in (14, 38, 62):                           # 정돈된 더미
        for i in range(3):
            for j in range(3):
                for k in range(3):
                    leafbit(sx*(11.0 + 1.0*i), y0 + 1.3*j, 0.3 + 0.16*k, 1.0, PAPER if (i + j) % 2 else (LEAFW if sx < 0 else LEAFC), 0.0)
# ═════ 입구의 분수(뜨거운 김 / 차가운 물)와 조각상 ═════
def fountain(x, y, hot):
    lathe('basin', (x, y, 0.4), [(4.2, 0), (4.6, 1.1), (4.0, 1.2)], CURB, 20, False)
    lathe('water', (x, y, 1.45), [(3.9, 0), (3.9, 0.15)], WATER, 20, False)
    lathe('stem', (x, y, 1.4), [(0.9, 0), (0.45, 2.4), (1.9, 3.0), (2.0, 3.4)], CURB, 12)
    ball(x, y, 5.5, 0.7, HOT if hot else COLD)
    for i in range(8):
        a = 2*math.pi*i/8
        if hot:
            for k in range(3): ball(x + math.cos(a)*(0.8 + 0.6*k), y + math.sin(a)*(0.8 + 0.6*k), 5.4 + 1.3*k, 0.3 + 0.2*k, STEAM)
        else: tube('jet', [(x + math.cos(a)*q, y + math.sin(a)*q, z) for q, z in ((0.3, 4.8), (1.6, 6.6), (2.9, 5.9), (3.7, 1.6))], 0.1, WATER, 4)
fountain(-9.0, 26.0, True); fountain(9.0, 26.0, False)
def statue(x, y, pal):
    rbox('ped', (x, y, 2.0), (2.6, 2.6, 3.0), pal['trim'])
    lathe('figure', (x, y, 3.5), [(1.0, 0), (0.7, 1.4), (0.95, 2.9), (0.35, 3.9)], BRASS, 10); ball(x, y, 8.0, 0.55, BRASS)
    tube('staff', [(x + 1.1, y, 3.6), (x + 1.3, y, 8.8)], 0.12, BRASS, 4); ball(x + 1.3, y, 9.2, 0.45, HOT if pal is WARM else COLD)
for yy in (44, 68): statue(-9.0, yy, WARM); statue(9.0, yy, COOL)

# ═════ 입구 개선문: 반은 따뜻한 색, 반은 차가운 색으로 정확히 대칭 ═════
for sx, pal, light in ((-1, WARM, HOT), (1, COOL, COLD)):
    for x in (17.0, 34.0):
        rbox('pier', (sx*x, -12.0, 13.0), (7.0, 9.0, 26.0), pal['wall'])
        rbox('pbase', (sx*x, -12.0, 1.4), (8.0, 10.0, 2.8), pal['trim'])
        rbox('pcap', (sx*x, -12.0, 26.6), (8.4, 10.4, 1.4), pal['trim'])
        for dx in (-2.6, 2.6): lathe('gcol', (sx*x + dx, -17.0, 2.8), [(1.2, 0), (0.95, 0.8), (0.82, 21.0), (1.35, 22.4), (1.35, 23.2)], pal['trim'], 12)
        lathe('dome', (sx*x, -12.0, 27.3), [(3.8, 0), (3.5, 2.2), (2.3, 4.0), (0.8, 4.8), (0.25, 7.6)], pal['roof'], 16)
        ball(sx*x, -12.0, 36.0, 1.0, light)
    n = 16                                            # 반쪽 아치
    outer = [(sx*13.5*math.cos(math.pi/2*i/n), 19.0 + 13.5*math.sin(math.pi/2*i/n)) for i in range(n + 1)]
    v = [(x, y, z) for y in (-16.0, -8.0) for x, z in outer] + [(x, y, 36.0) for y in (-16.0, -8.0) for x, _ in outer]
    N = n + 1
    f = []
    for i in range(n):
        f += [(i, i + 1, 2*N + i + 1, 2*N + i), (N + i, 3*N + i, 3*N + i + 1, N + i + 1), (i, N + i, N + i + 1, i + 1), (2*N + i, 2*N + i + 1, 3*N + i + 1, 3*N + i)]
    obj('arch', v, f, pal['wall'])
    tube('arch_edge', [(x, -16.3, z) for x, z in outer], 0.7, pal['trim'], 8)
    rbox('attic', (sx*10.0, -12.0, 37.6), (20.0, 10.0, 3.2), pal['trim'])
    for i in range(5): rbox('dentil', (sx*(2 + 4*i), -17.3, 36.4), (1.6, 0.8, 1.0), pal['roof'])
    for y in (-16.4,): tube('gline', [(sx*0.3, y - 0.9, 39.6), (sx*20, y - 0.9, 39.6)], 0.28, BRASS, 6)
ball(0, -12.0, 42.0, 2.0, BRASS, 16); tube('axis', [(0, -12.0, 39.0), (0, -12.0, 41.0)], 0.5, BRASS, 8)

# ═════ 끝: 녹아내리는 시청사와 흩어진 조각들 ═════
END = L + 26.0
rbox('end_plaza', (0, END - 6, 0.14), (96, 56, 0.28), WALK)
def melt_hall():
    rbox('hall', (0, END + 14, 16), (76, 18, 32), LUKE['wall'])
    for z in (2, 12, 22, 32): rbox('hband', (0, END + 14, z), (78, 20, 0.9), LUKE['trim'])
    for i in range(-6, 7):
        for f, z in enumerate((4.0, 14.0, 24.0)):
            kind = STYLES[(i + f*3) % 4]
            b = mark(); window(0, z, 3.4, 6.0, kind, random.choice((LUKE, LUKE, SAND, WARM, COOL)))
            transform(b, Matrix.Translation((i*5.6, END + 4.9, 0)) @ Matrix.Rotation(math.pi/2, 4, 'Z'))
    for x, h, r in ((0, 76, 7.0), (-24, 54, 5.0), (24, 58, 5.0), (-38, 44, 4.0), (38, 42, 4.0)):
        lathe('tower', (x, END + 12, 0), [(r, k*h/24) for k in range(25)], LUKE['wall'], 12, False)
        for k in range(1, 6): lathe('tband', (x, END + 12, h*k/6), [(r + 0.6, 0), (r + 0.6, 0.8)], LUKE['trim'], 12, False)
        lathe('troof', (x, END + 12, h), [(r + 0.8, 0), (r*0.7, r*0.9), (r*0.35, r*2.0), (0.1, r*3.4)], random.choice((SAND, COOL, WARM))['roof'], 12)
        ball(x, END + 12, h + r*3.6, 0.9, BRASS)
        for k in range(3):
            tube('tw', [(x + (r + 0.2)*math.sin(a), END + 12 - (r + 0.2)*math.cos(a), h*(0.45 + 0.17*k) + 3.0*math.sin(a*2)) for a in [-1.2 + 0.2*i for i in range(13)]], 0.3, BRASS, 4)
hall_before = mark()
melt_hall()
for i in range(120):                                  # 시청사 띠에서 흘러내리는 방울
    top = random.choice((12, 22, 32))
    drip(random.uniform(-38, 38), END + 3.6, top, random.uniform(2.0, min(top - 0.8, 11.0)), random.uniform(0.35, 0.9), random.choice((LUKE['trim'], LUKE['wall'])))
for x, h, r in ((0, 76, 7.0), (-24, 54, 5.0), (24, 58, 5.0), (-38, 44, 4.0), (38, 42, 4.0)):
    for i in range(10):
        a = random.uniform(-1.6, 1.6); top = random.uniform(0.55, 1.0)*h
        drip(x + (r + 0.4)*math.sin(a), END + 12 - (r + 0.4)*math.cos(a), top, random.uniform(3.0, 10.0), random.uniform(0.4, 0.9), LUKE['trim'])
for i in range(16): puddle(random.uniform(-36, 36), random.uniform(END - 14, END + 2), random.uniform(3, 9), random.uniform(3, 8), 0.3 + 0.012*i, random.choice((LUKE['wall'], LUKE['trim'])))

def hall_field(p):
    u = max(-1.2, min(1.2, p.x/40.0))
    t = max(0.0, min(1.0, p.z/80.0))
    wave = math.sin(p.x*0.16 + 0.7)*0.6 + math.sin(p.x*0.31 + 2.0)*0.4
    z = p.z*max(0.25, 1.0 - (0.34 + 0.20*u*u + 0.09*wave))
    low = (1.0 - t)**2
    front = 1.0 - smooth01(END + 8.0, END + 22.0, p.y)
    y = p.y - front*(9.0*math.exp(-p.z/12.0) + 4.0*math.sin(math.pi*min(1.0, p.z/34.0))*(0.7 + 0.5*wave)) - 16.0*t*t
    x = p.x*(1.0 + 0.16*low - 0.10*t) + 14.0*t*t*math.sin(p.x*0.09 + 0.9)
    return Vector((x, y, max(0.3, z)))
soften(hall_before, hall_field, 0.6, 1, END + 5.0)
for i in range(16): mound(random.uniform(-38, 38), END - random.uniform(-2, 9), random.uniform(4, 10), random.uniform(3, 8), random.uniform(1.0, 3.0), random.choice((LUKE['wall'], LUKE['wall'], LUKE['trim'])))

# ═════ 한 번에: 나누고 → 녹이고 → 휜다 ═════
def bend(p):
    a = p.y/RING; r = RING - p.x
    return Vector((RING - r*math.cos(a), r*math.sin(a), p.z))
bpy.ops.object.select_all(action='DESELECT')
rest = [o for o in bpy.context.scene.objects if o not in MELTED]
for o in rest: o.select_set(True)
bpy.context.view_layer.objects.active = next(o for o in rest if o.type == 'MESH')
bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
street = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bm = bmesh.new(); bm.from_mesh(street.data)
for limit in (24.0, 12.0, 6.0, 3.0, 2.2):
    edges = [e for e in bm.edges if e.calc_length() > limit]
    bmesh.ops.subdivide_edges(bm, edges=edges, cuts=1, use_grid_fill=True)
bm.to_mesh(street.data); bm.free(); street.data.update()
bpy.ops.object.select_all(action='DESELECT')
for o in [street] + MELTED: o.select_set(True)
bpy.context.view_layer.objects.active = street
bpy.ops.object.join()
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)     # 좌우 반전된 건물의 면 방향까지 정리
for v in street.data.vertices: v.co = bend(v.co.copy())
street.data.update()
for f in street.data.polygons: f.use_smooth = True
street.data.set_sharp_from_angle(angle=math.radians(50))     # 녹은 면은 매끈하게, 모서리는 또렷하게

def at(x, y, z): return tuple(bend(Vector((x, y, z))))
args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()           # 메모리가 모자랄 때 일부 화면만
views = [
    ('quarter', (-150, -190, 210), at(0, 150, 0), 34),
    ('start', at(1.0, -46.0, 13.0), at(0, 60, 9), 28),
    ('middle', at(-4.0, 126.0, 9.0), at(3, 190, 9), 24),
    ('end', at(3.0, 226.0, 8.0), at(0, 318, 24), 22)]
export_and_render('EntropyAvenue', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=55, ground='#8C9078')
