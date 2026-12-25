"""판구조 산맥 신전 (지질 부족): 산 하나를 통째로 깎은 잉카풍 거석 요새. 두 봉우리 사이의 용암 열곡, 지층과 단층. 겉모습만 만든다.
실행: blender -b -P tectonic_temple.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, noise

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1785)

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
STRATA = [mat('Strata%d' % i, c, 1.0) for i, c in enumerate(('#4E4842', '#6A5D4E', '#45454A', '#7A6F5C', '#55504B', '#3C3A3D'))]
STONE = [mat('Megalith%d' % i, c, 0.95) for i, c in enumerate(('#8B8A8E', '#77767B', '#9A958C'))]
PAVE = mat('Paving', '#6E6A66'); DARK = mat('Void', '#141112'); WOOD = mat('Timber', '#5A4030'); ASH = mat('Ash', '#5F5851', 1.0); FERN = mat('FossilFern', '#8C8468', 0.8)
LAVA = glow('NeonLava', '#D63B1F', 3.2); HOT = glow('NeonLavaHot', '#FF8A2A', 4.0); TORCH = glow('NeonFire', '#FFA040', 4.0)

H = 185.0; FRONT = 1.5*math.pi
def phi(a): return (a - FRONT + math.pi) % (2*math.pi) - math.pi            # 정면에서 벗어난 각
def top(a): return H*(0.79 + 0.21*math.exp(-((abs(phi(a)) - 0.95)/0.42)**2) + 0.07*math.exp(-((abs(phi(a)) - 2.4)/0.5)**2))
def R(a, z):
    calm = 0.12 + 0.88*min(1.0, max(0.0, abs(phi(a)) - 0.55)/0.8)          # 요새가 있는 정면은 고르게
    t = max(0.0, 1.0 - z/(H*1.08))
    ridge = 0.15*math.sin(5*a + 1.3) + 0.09*math.sin(11*a + z*0.045)
    bump = noise.noise(Vector((math.cos(a)*3.1, math.sin(a)*3.1, z*0.035)))*0.22
    return 16 + 146*t**1.25*(1 + calm*(ridge + bump))
def S(a, z, off=0.0):
    r = R(a, z) + off
    return (r*math.cos(a), r*math.sin(a), z)

# ═════ 산: 지층 띠, 오른쪽에서 단층으로 어긋난다 ═════
COLS, ROWS = 120, 60
V = [S(2*math.pi*i/COLS, top(2*math.pi*i/COLS)*j/ROWS) for j in range(ROWS + 1) for i in range(COLS)]
faces = [[] for _ in STRATA]
for j in range(ROWS):
    for i in range(COLS):
        a = 2*math.pi*(i + 0.5)/COLS; z = top(a)*(j + 0.5)/ROWS
        shift = 17.0 if 0.95 < phi(a) < 2.6 else 0.0
        k = int((z + shift + 5*math.sin(2*a))/11.0) % len(STRATA)
        faces[k].append((j*COLS + i, j*COLS + (i+1) % COLS, (j+1)*COLS + (i+1) % COLS, (j+1)*COLS + i))
for k, f in enumerate(faces):
    used = sorted({v for q in f for v in q}); ix = {v: n for n, v in enumerate(used)}
    obj('mountain', [V[v] for v in used], [tuple(ix[v] for v in q) for q in f], STRATA[k])
# 분화구
rim = V[ROWS*COLS:]
inner = [(x*0.55, y*0.55, H*0.66) for x, y, z in rim]
obj('crater', rim + inner, [(i, (i+1) % COLS, COLS + (i+1) % COLS, COLS + i) for i in range(COLS)], STRATA[5])
obj('lake', inner, [tuple(range(COLS))], LAVA)

# ═════ 용암 균열 ═════
def crack(a, z, zend, w, mat_):
    pts, rad = [], []
    z0 = z
    while z > zend:
        pts.append(S(a, z, 0.5)); z -= 5.0; a += random.uniform(-0.05, 0.05)*(1 + (H - z)/H)
    for i in range(len(pts) - 1):
        tube('lava', [pts[i], pts[i+1]], max(0.35, w*(1 - 0.8*i/len(pts))), mat_, 6)
    return pts
for p in (1.35, 1.95, 2.75, -1.3, -2.1, -2.8):
    a = FRONT + p; main = crack(a, top(a) - 0.5, random.uniform(40, 85), 1.7, LAVA)
    crack(a + random.uniform(-0.06, 0.06), main[len(main)//3][2], main[len(main)//3][2] - 35, 0.9, LAVA)
# 단층선
for p in (0.95, 2.6): crack(FRONT + p, top(FRONT + p) - 34, 4, 2.2, HOT)
# 봉우리 사이 열곡: 신전 양옆으로 흘러내린다
for p in (0.34, -0.34): crack(FRONT + p, top(FRONT + p) - 16, H*0.66, 2.4, HOT)

# ═════ 거석 성벽 테라스 ═════
def block(a, r, z, w, h, d, m):
    c = Vector((r*math.cos(a), r*math.sin(a), z)); t = Vector((-math.sin(a), math.cos(a), 0)); n = Vector((math.cos(a), math.sin(a), 0))
    j = lambda: random.uniform(-0.22, 0.22)
    v = []
    for dz, sw in ((-h/2, 1.0), (h/2, 0.93)):
        for st, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(tuple(c + t*(st*w/2*sw + j()) + n*(sn*d/2 + j()) + Vector((0, 0, dz + j()))))
    obj('stone', v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
def terrace(z, half, wall):
    n = 40; A = [FRONT - half + 2*half*i/n for i in range(n + 1)]
    outer = [R(a, z - wall*0.8) + 2.5 for a in A]
    obj('floor', [(r*math.cos(a), r*math.sin(a), z) for a, r in zip(A, outer)] + [S(a, z, -3.0) for a in A], [(i, i+1, n+1+i+1, n+1+i) for i in range(n)], PAVE)
    course = wall/3
    for k in range(3):
        a = FRONT - half
        while a < FRONT + half:
            r = R(a, z - wall*0.8) + 2.0 + (2 - k)*0.7
            w = random.uniform(4.5, 9.5); da = w/r
            if abs(phi(a + da/2))*r > 9.5 or z < 8: block(a + da/2, r, z - wall + course*(k + 0.5), w - 0.12, course - 0.1, 3.2, random.choice(STONE))
            a += da
    a = FRONT - half
    while a < FRONT + half:                                   # 흉벽
        r = R(a, z - wall*0.8) + 2.4; da = 6.5/r
        if abs(phi(a))*r > 10: block(a, r, z + 1.3, 3.4, 2.6, 2.4, random.choice(STONE))
        a += da
    for s in (-1, 1):                                         # 끝의 망루와 화톳불
        a = FRONT + s*half; r = R(a, z - wall*0.8) + 1.0
        for k in range(3): block(a, r, z - 3 + 5.2*k, 9.0 - 0.7*k, 5.1, 8.0 - 0.6*k, random.choice(STONE))
        x, y = r*math.cos(a), r*math.sin(a)
        lathe('bowl', (x, y, z + 10.0), [(1.0, 0), (2.4, 1.6)], STONE[1], 10, False)
        lathe('fire', (x, y, z + 11.4), [(1.8, 0), (1.2, 2.2), (0.05, 5.0)], TORCH, 8)
for z, half in ((15, 1.18), (33, 1.04), (51, 0.92), (69, 0.80), (87, 0.68), (105, 0.56)):
    terrace(z, half, 10.0)

# ═════ 중앙 대계단: 땅에서 정상 신전까지 ═════
TZ = H*0.66
def fy(z): return -(R(FRONT, max(0.0, z - 8.0)) + 4.5)
steps = 112
for s in range(steps):
    z = TZ*(s + 1)/steps; y = fy(z)
    box('step', (0, y + 3.0, z - TZ/steps/2), (15, 6.5, TZ/steps + 0.05), PAVE if s % 2 else STONE[1])
    if s % 4 == 0:
        for sx in (-1, 1): box('cheek', (sx*9.0, y + 3.0, z + 0.6), (3.0, 8.0, 3.6), STONE[s//4 % 3])
    if s % 16 == 8:
        for sx in (-1, 1):
            lathe('post', (sx*9.0, y + 2.0, z + 2.0), [(0.9, 0), (0.7, 2.6), (1.5, 3.8)], STONE[0], 8, False)
            lathe('fire', (sx*9.0, y + 2.0, z + 5.6), [(1.1, 0), (0.7, 1.4), (0.05, 3.2)], TORCH, 8)

# ═════ 정상 신전: 사다리꼴 문과 계단형 지붕 ═════
ty = fy(TZ) + 20.0
def trap(cx, cy, z, wb, wt, h, d, m, name='trap'):
    v = [(cx + sx*w/2, cy + sy*dd/2, z + zz) for w, dd, zz in ((wb, d, 0), (wt, d*0.92, h)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    obj(name, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
trap(0, ty, TZ - 20, 72, 64, 20, 34, STONE[1], 'plinth')
def door(cx, cy, z, w, h):
    trap(cx, cy - 0.15, z, w, w*0.66, h, 0.5, DARK)
    trap(cx, cy - 0.45, z, w*0.5, w*0.34, h*0.72, 0.2, HOT)
    trap(cx, cy - 0.5, z + h, w*1.05, w*0.95, 1.6, 1.4, STONE[2], 'lintel')
    for sx in (-1, 1): block(FRONT, 0, 0, 0.1, 0.1, 0.1, DARK) if False else trap(cx + sx*w*0.55, cy - 0.3, z, 1.8, 1.2, h, 1.0, STONE[2])
trap(0, ty, TZ, 46, 40, 17, 22, STONE[0])
trap(0, ty, TZ + 17, 46, 46, 2.2, 25, STONE[2])
trap(0, ty, TZ + 19.2, 32, 27, 11, 16, STONE[1])
trap(0, ty, TZ + 30.2, 33, 33, 1.8, 19, STONE[2])
trap(0, ty, TZ + 32.0, 18, 13, 8, 11, STONE[0])
trap(0, ty, TZ + 40.0, 19, 19, 1.5, 13, STONE[2])
lathe('brazier', (0, ty, TZ + 41.5), [(2.0, 0), (5.0, 3.0)], STONE[1], 12, False)
lathe('beacon', (0, ty, TZ + 44.0), [(4.0, 0), (2.8, 4.0), (0.1, 11.0)], HOT, 10)
door(0, ty - 11.0, TZ, 9.0, 12.0)
for sx in (-1, 1):
    door(sx*14, ty - 10.8, TZ, 5.0, 9.0)
    for k, (w, h) in enumerate(((13, 14), (11, 12), (9, 10))):
        z = TZ + sum((14, 12, 10)[:k])
        trap(sx*29, ty, z, w, w*0.82, h - 1.4, w, STONE[k % 3]); trap(sx*29, ty, z + h - 1.4, w, w, 1.4, w + 1, STONE[2])
        door(sx*29, ty - w/2*0.98, z + 2.5, 2.8, 5.0)
    lathe('fire', (sx*29, ty, TZ + 36), [(2.4, 0), (1.6, 2.6), (0.1, 6.5)], TORCH, 8)

# ═════ 아래 정문: 갱도 입구 ═════
gy = fy(0) + 1.0
for sx in (-1, 1):
    trap(sx*17, gy, 0, 15, 11, 27, 16, STONE[0]); trap(sx*17, gy, 27, 13, 13, 3, 17, STONE[2])
    lathe('fire', (sx*17, gy, 30), [(2.6, 0), (1.8, 3.0), (0.1, 7.0)], TORCH, 8)
    tube('beam', [(sx*7.6, gy - 6.8, 0), (sx*5.8, gy - 6.8, 17)], 0.9, WOOD, 6)
trap(0, gy + 1, 19, 24, 23, 8, 12, STONE[1], 'biglintel'); trap(0, gy + 1, 27, 17, 14, 4, 11, STONE[2])
tube('cross', [(-6.6, gy - 6.8, 17), (6.6, gy - 6.8, 17)], 1.0, WOOD, 6)
obj('adit', [(-9, gy + 5, 0), (9, gy + 5, 0), (7, gy + 5, 20), (-7, gy + 5, 20)], [(0, 1, 2, 3)], DARK)
obj('adit_light', [(-3.5, gy + 4.6, 0.3), (3.5, gy + 4.6, 0.3), (2.4, gy + 4.6, 10), (-2.4, gy + 4.6, 10)], [(0, 1, 2, 3)], HOT)
for y in range(int(gy) - 62, int(gy) - 5, 6): box('road', (0, y, 0.2), (13, 5.6, 0.4), PAVE)
for sx in (-1, 1):
    for k in range(4):
        y = gy - 14 - 15*k
        trap(sx*11, y, 0, 4.2, 2.8, 9, 3.6, STONE[k % 3]); trap(sx*11, y, 9, 4.0, 4.0, 1.2, 4.0, STONE[2])
        lathe('fire', (sx*11, y, 10.2), [(1.0, 0), (0.6, 1.2), (0.05, 3.0)], TORCH, 8)

# ═════ 화산재 기둥 ═════
before = set(bpy.context.scene.objects)
for i in range(46):
    t = i/45
    for _ in range(2):
        x = 6 + 62*t**1.6 + random.uniform(-7, 7)*(0.4 + t); y = 8 + 26*t + random.uniform(-7, 7)*(0.4 + t)
        r = 9 + 17*t + random.uniform(-2, 3)
        lathe('puff', (x, y, H*0.74 + 100*t - r), [(r*math.sin(math.pi*k/6) + 0.02, r - r*math.cos(math.pi*k/6)) for k in range(7)], ASH, 10)
puffs = list(set(bpy.context.scene.objects) - before)
bpy.ops.object.select_all(action='DESELECT')
for o in puffs: o.select_set(True)
bpy.context.view_layer.objects.active = puffs[0]
bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
plume = bpy.context.view_layer.objects.active; plume.name = 'ashplume'
rm = plume.modifiers.new('remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 3.6; rm.use_smooth_shade = True
tx = bpy.data.textures.new('ashnoise', 'CLOUDS'); tx.noise_scale = 13.0
dp = plume.modifiers.new('displace', 'DISPLACE'); dp.texture = tx; dp.strength = 9.0; dp.mid_level = 0.5
de = plume.modifiers.new('decimate', 'DECIMATE'); de.ratio = 0.4

# ═════ 주변: 곁봉우리, 바위, 화석 고사리 ═════
lathe('terrain', (0, 0, -2.0), [(345, 0), (335, 2.03)], mat('AshGround', '#5E564C', 1.0), 72, False)
def peak(x, y, r, h):
    seg, n = 20, 8; v = []
    for j in range(n + 1):
        t = j/n
        for i in range(seg):
            a = 2*math.pi*i/seg; rr = r*(1 - t)**1.15*(1 + 0.35*noise.noise(Vector((x*0.01 + math.cos(a)*2, y*0.01 + math.sin(a)*2, t*3)))) + 0.5
            v.append((x + rr*math.cos(a), y + rr*math.sin(a), h*t - 0.5))
    for k in (0, 1):
        obj('peak', v, [(j*seg+i, j*seg+(i+1) % seg, (j+1)*seg+(i+1) % seg, (j+1)*seg+i) for j in range(n) for i in range(seg) if (j//2) % 2 == k], STRATA[(k*3 + int(abs(x))) % 6])
for x, y, r, h in ((-185, 45, 72, 92), (180, 70, 80, 112), (-120, 160, 85, 105), (95, 175, 70, 80), (215, -40, 48, 46), (-210, -70, 44, 38)):
    peak(x, y, r, h)
for _ in range(70):
    x, y = random.uniform(-220, 220), random.uniform(-260, -90)
    if abs(x) < 26: continue
    r = random.uniform(1.5, 6)
    lathe('rock', (x, y, -0.5), [(r, 0), (r*0.8, r*0.7), (0.2, r*1.2)], random.choice(STRATA), 6, False)
def fern(x, y, s):
    tube('stem', [(x, y, 0), (x + 0.4*s, y, 3.2*s), (x + 1.6*s, y, 5.0*s), (x + 2.9*s, y, 4.6*s), (x + 2.8*s, y, 3.4*s), (x + 2.1*s, y, 3.6*s)], 0.35*s, FERN, 6)
    for k in range(5):
        px, pz = x + 0.12*k*s, (0.8 + 0.6*k)*s
        for d in (-1, 1): tube('pinna', [(px, y, pz), (px + d*1.6*s*(1 - k*0.1), y, pz + 0.7*s)], 0.18*s, FERN, 4)
for _ in range(22):
    fern(random.choice((-1, 1))*random.uniform(20, 75), random.uniform(gy - 75, gy - 12), random.uniform(0.8, 1.6))

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-300, -400, 250), (0, 0, 100), 40),
         ('gate', (-30.0, -430.0, 45.0), (0, 0, 118), 37)]
export_and_render('TectonicTemple', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#5E564C', night='storm')
