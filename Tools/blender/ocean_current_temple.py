"""세계 해류 신전 (해양 부족): 산호초 바다 위 폴리네시아풍 수상 신전, 밑을 가로지르는 해류. 겉모습만 만든다.
실행: blender -b -P ocean_current_temple.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1902)

def glow(name, color, power):
    m = mat(name, color, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
def veil(name, color, alpha, power):
    m = glow(name, color, power); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
    return m
WOOD = mat('DarkWood', '#4A3524'); WOOD2 = mat('Wood', '#6B4C32'); DECK = mat('Deck', '#8A6A48'); THATCH = mat('Thatch', '#5C6B3E'); THATCH2 = mat('ThatchDry', '#8A8448')
RED = mat('TapaRed', '#A23E2C'); BONE = mat('Shell', '#EFE6D2'); SAND = mat('Sand', '#E4D3A4'); LEAF = mat('Palm', '#3F8A3C'); TRUNK = mat('PalmTrunk', '#8C6E4A')
CORAL = [mat('Coral%d' % i, c) for i, c in enumerate(('#E8736A', '#F2A25C', '#C96FB0', '#F0D06A'))]; SAIL = mat('Sail', '#E9DDBF')
CUR1 = veil('NeonCurTeal', '#2FA8A0', 0.78, 1.1); CUR2 = veil('NeonCurNavy', '#1B4E8C', 0.85, 0.7); FOAM = glow('NeonFoam', '#BFF6EE', 1.6); TORCH = glow('NeonFire', '#FFA040', 4.0)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def rbox(name, c, size, material, rz=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def ball(x, y, z, r, m, seg=10):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/6) + 0.02, r - r*math.cos(math.pi*i/6)) for i in range(7)], m, seg)

def saddle_roof(cx, cy, z, hl, hd, rise, prow, rows=12):
    """용마루가 Y 방향(정면에 박공). 양 끝이 뱃머리처럼 치솟고 튀어나온다."""
    b = mark(); NU = 24
    def P(u, v, side, lift=0.0):                          # u: 용마루 방향(-1..1), v: 처마 0 -> 용마루 1
        length = hl*(1 + 0.32*v)
        h = z + rise*(v**1.45) + prow*(abs(u)**3.2)*(0.3 + 0.7*v) + lift
        return (u*length, side*hd*(1 - v)*(1 + 0.08*abs(u)**2), h)
    for side in (-1, 1):
        v = [P(i/NU*2 - 1, j/rows, side) for j in range(rows + 1) for i in range(NU + 1)]
        obj('roof', v, [(j*(NU+1) + i, j*(NU+1) + i + 1, (j+1)*(NU+1) + i + 1, (j+1)*(NU+1) + i) for j in range(rows) for i in range(NU)], THATCH)
        for j in range(rows):                             # 겹겹의 이엉
            tube('thatch', [P(i/NU*2 - 1, j/rows, side, 0.25) for i in range(NU + 1)], 0.42 if j == 0 else 0.3, THATCH2 if j % 3 == 0 else THATCH, 5)
        for u in (-1, 1): tube('barge', [P(u, j/rows, side, 0.5) for j in range(rows + 1)], 0.75, WOOD, 8)
    tube('ridge', [P(i/NU*2 - 1, 1.0, 1, 0.7) for i in range(NU + 1)], 1.0, WOOD, 8)
    for u in (-1, 1):
        tip = Vector(P(u, 1.0, 1, 0.7))
        tube('horn', [tuple(tip), tuple(tip + Vector((u*3.0, 0, 3.0))), tuple(tip + Vector((u*3.2, 0, 6.5))), tuple(tip + Vector((u*1.6, 0, 8.0)))], 0.6, WOOD, 8)
        ball(tip.x + u*1.6, 0, tip.z + 8.4, 0.9, BONE)
        x = u*hl*0.93                                     # 박공벽: 타파 무늬
        top = z + rise*0.84 + prow*0.6
        obj('gable', [(x, -hd*0.86, z + 1.0), (x, hd*0.86, z + 1.0), (x, 0, top)], [(0, 1, 2)], WOOD2)
        for k in range(1, 5):
            f = k/5.5; w = hd*0.86*(1 - f); zz = z + 1.0 + (top - z - 1.0)*f
            for i in range(-int(w/1.6), int(w/1.6) + 1):
                obj('tapa', [(x + u*0.2, i*1.6 - 0.7, zz), (x + u*0.2, i*1.6 + 0.7, zz), (x + u*0.2, i*1.6, zz + 1.5)], [(0, 1, 2)], RED if (i + k) % 2 else BONE)
    transform(b, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.pi/2, 4, 'Z'))

def carved_post(x, y, z0, h, r):
    lathe('post', (x, y, z0), [(r*1.3, 0), (r, 0.8), (r, h - 0.8), (r*1.4, h)], WOOD, 10, False)
    for f, m in ((0.22, RED), (0.3, BONE), (0.74, BONE), (0.82, RED)): lathe('band', (x, y, z0 + h*f), [(r*1.18, 0), (r*1.18, 0.55)], m, 10, False)

def platform(cx, cy, hx, hy, z, step=12.0):
    rbox('deck', (cx, cy, z - 0.6), (2*hx, 2*hy, 1.2), DECK)
    rbox('fascia', (cx, cy, z - 1.6), (2*hx + 0.6, 2*hy + 0.6, 0.9), WOOD)
    nx, ny = max(2, int(2*hx/step) + 1), max(2, int(2*hy/step) + 1)
    for i in range(nx):
        for j in range(ny):
            x, y = cx - hx + 1.5 + (2*hx - 3)*i/(nx - 1), cy - hy + 1.5 + (2*hy - 3)*j/(ny - 1)
            lathe('stilt', (x, y, -1.0), [(1.25, 0), (0.95, z - 0.6)], WOOD, 8, False)
    for y in (cy - hy + 1.5, cy + hy - 1.5):
        for i in range(nx - 1):
            x0 = cx - hx + 1.5 + (2*hx - 3)*i/(nx - 1); x1 = cx - hx + 1.5 + (2*hx - 3)*(i + 1)/(nx - 1)
            tube('brace', [(x0, y, 2.2), (x1, y, z - 2.2)], 0.3, WOOD2, 5)

def railing(x0, y0, x1, y1, z, gap=None):
    a, b = Vector((x0, y0, z)), Vector((x1, y1, z)); L = (b - a).length; n = max(1, int(L/4))
    for i in range(n + 1):
        p = a.lerp(b, i/n); tube('rp', [(p.x, p.y, z), (p.x, p.y, z + 2.2)], 0.25, WOOD, 6); ball(p.x, p.y, z + 2.4, 0.34, BONE, 6)
    tube('rail', [(x0, y0, z + 1.9), (x1, y1, z + 1.9)], 0.22, WOOD2, 6)

def torch(x, y, z):
    tube('tpole', [(x, y, z), (x, y, z + 4.5)], 0.3, WOOD, 6)
    lathe('tcup', (x, y, z + 4.5), [(0.35, 0), (0.9, 1.0)], WOOD2, 8, False)
    lathe('tflame', (x, y, z + 5.4), [(0.75, 0), (0.55, 0.9), (0.05, 2.4)], TORCH, 8)

# ═════ 본전 ═════
Z = 11.0
platform(0, 18, 34, 34, Z)
for sx in (-1, 1):
    for y in (-10, 2, 14, 26, 38, 46): carved_post(sx*20, y, Z, 17, 1.35)
for x in (-12, 12): carved_post(x, -10, Z, 17, 1.35); carved_post(x, 46, Z, 17, 1.35)
rbox('sanct', (0, 26, Z + 7), (24, 34, 14), WOOD2)
for x in range(-10, 11, 4): rbox('plank', (x, 8.85, Z + 7), (0.5, 0.4, 14), WOOD)
rbox('door', (0, 8.8, Z + 5.2), (7.6, 0.4, 10.4), mat('Void', '#1E1812'))
tube('dframe', [(-4.4, 8.4, Z), (-4.4, 8.4, Z + 10), (0, 8.4, Z + 13.6), (4.4, 8.4, Z + 10), (4.4, 8.4, Z)], 0.7, RED, 8)
ball(0, 8.0, Z + 13.9, 1.3, FOAM)
tube('eavebeam', [(-21, -11, Z + 17), (21, -11, Z + 17), (21, 47, Z + 17), (-21, 47, Z + 17), (-21, -11, Z + 17)], 0.9, WOOD, 8)
saddle_roof(0, 18, Z + 16.5, 33, 27, 30, 13, 14)
rbox('clere', (0, 18, Z + 40), (10, 26, 10), WOOD2)
saddle_roof(0, 18, Z + 44, 19, 13, 16, 8, 8)                # 위층 지붕
for side, y in ((-1, -18),):
    railing(-34, -16, -8, -16, Z); railing(8, -16, 34, -16, Z)
for x in (-34, 34): railing(x, -16, x, 52, Z)
railing(-34, 52, 34, 52, Z)
for sx in (-1, 1):
    for y in (-13, 20, 49): torch(sx*31, y, Z)
    # 티키 토템
    for k, (h, r) in enumerate(((5.0, 2.2), (4.4, 1.9), (3.8, 1.6))):
        z = Z + sum((5.0, 4.4, 3.8)[:k])
        lathe('tiki', (sx*11.5, -14, z), [(r*0.8, 0), (r, h*0.3), (r*0.9, h*0.85), (r*1.1, h)], WOOD2 if k % 2 else WOOD, 8, False)
        for dx in (-0.7, 0.7): ball(sx*11.5 + dx, -14 - r*0.95, z + h*0.62, 0.45, FOAM, 8)
        rbox('brow', (sx*11.5, -14 - r*0.9, z + h*0.76), (r*1.5, 0.5, 0.45), BONE)
        rbox('tmouth', (sx*11.5, -14 - r*0.95, z + h*0.3), (r*1.1, 0.4, 0.8), RED)

# ═════ 좌우 별채와 다리 ═════
for sx in (-1, 1):
    platform(sx*60, 18, 14, 16, Z - 2, 11)
    for dx in (-9, 9):
        for dy in (-10, 10): carved_post(sx*60 + dx, 18 + dy, Z - 2, 10, 0.9)
    saddle_roof(sx*60, 18, Z + 7.5, 16, 13, 15, 7, 8)
    a, b = Vector((sx*34, 18, Z)), Vector((sx*46, 18, Z - 2))
    obj('bridge', [(a.x, 13, a.z), (a.x, 23, a.z), (b.x, 23, b.z), (b.x, 13, b.z)], [(0, 1, 2, 3)], DECK)
    for y in (13, 23): tube('hand', [(a.x, y, a.z + 2), ((a.x + b.x)/2, y, a.z + 0.6), (b.x, y, b.z + 2)], 0.25, WOOD, 6)
    for dx in (-13, 13): torch(sx*60 + dx, 3, Z - 2)

# ═════ 진입: 계단, 부두, 카누 ═════
for i in range(14): rbox('stair', (0, -16.8 - 1.5*i, Z - 0.3 - 0.62*i), (16, 1.7, 0.6), DECK)
for sx in (-1, 1): tube('stringer', [(sx*8.4, -16, Z), (sx*8.4, -37, Z - 8.6)], 0.6, WOOD, 8)
platform(0, -70, 7, 33, 2.4, 9)
for y in range(-100, -38, 12):
    for sx in (-1, 1): torch(sx*6.4, y, 2.4)
for sx in (-1, 1):                                         # 부두 입구 대문
    carved_post(sx*8.6, -103, -0.5, 17, 1.2); ball(sx*8.6, -103, 17.6, 1.4, FOAM)
tube('gatebeam', [(-12.5, -103, 17.5), (-6, -103, 14.6), (0, -103, 13.8), (6, -103, 14.6), (12.5, -103, 17.5)], 0.9, WOOD, 8)

def canoe(x, y, rz, sail=True):
    b = mark()
    hull = [(-7, 0.6), (-5.5, 1.5), (-2, 2.0), (2, 2.0), (5.5, 1.5), (7, 0.6)]
    v = [(u, s*w, zz) for u, w in hull for s, zz in ((-1, 1.6), (-0.45, 0.2), (0.45, 0.2), (1, 1.6))]
    obj('hull', v, [(i*4 + j, i*4 + j + 1, (i+1)*4 + j + 1, (i+1)*4 + j) for i in range(len(hull) - 1) for j in range(3)], WOOD2)
    for u in (-7, 7): tube('stem', [(u, 0, 0.8), (u*1.14, 0, 2.6), (u*1.1, 0, 4.2)], 0.3, WOOD, 6)
    tube('float', [(-5, 4.6, 0.7), (5, 4.6, 0.7)], 0.55, WOOD, 8)
    for u in (-3, 3): tube('boom', [(u, 0, 1.6), (u, 4.6, 0.9)], 0.22, WOOD, 5)
    if sail:
        tube('mast', [(0, 0, 0.5), (0, 0, 12)], 0.3, WOOD, 6)
        obj('crab', [(0, 0.05, 2.6), (-5.2, 0.3, 12.5), (-1.6, 0.6, 9.8), (1.6, 0.6, 9.8), (5.2, 0.3, 12.5)], [(0, 1, 2), (0, 2, 3), (0, 3, 4)], SAIL)
    transform(b, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(rz, 4, 'Z'))
canoe(-16, -84, math.radians(78)); canoe(15, -64, math.radians(100)); canoe(-15, -52, math.radians(92), False); canoe(44, -96, math.radians(20))

# ═════ 해류: 신전 밑을 가로질러 흘러나가 크게 휘어 돈다 ═════
def flow(x): return 16.0 + 0.0016*math.copysign(max(0.0, abs(x) - 45)**2, x)*1.9   # 신전 밑은 곧게, 멀어지면 휜다
def band(off, half, z, m, wob, phase):
    xs = [-175 + 3.5*i for i in range(101)]
    pts = [(x, flow(x) + off + wob*math.sin(x*0.07 + phase)) for x in xs]
    widths = [half*(0.8 + 0.2*math.sin(x*0.11 + phase))*min(1.0, (175 - abs(x))/45 + 0.05) for x in xs]
    v = [(x, y - w, z) for (x, y), w in zip(pts, widths)] + [(x, y + w, z) for (x, y), w in zip(pts, widths)]
    n = len(xs); obj('current', v, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], m)
    return pts
band(0, 19, 0.15, CUR2, 3.0, 0.0)
band(-5, 6.5, 0.25, CUR1, 3.5, 1.3); band(8, 5.0, 0.3, CUR1, 2.5, 3.1)
for k in range(9):                                         # 물결 줄무늬
    off = -16 + 4*k + random.uniform(-1, 1); phase = random.uniform(0, 6)
    x = -165.0 + random.uniform(0, 30)
    while x < 165:
        L = random.uniform(10, 26)
        tube('streak', [(x + L*i/8, flow(x + L*i/8) + off + 2.5*math.sin((x + L*i/8)*0.09 + phase), 0.42) for i in range(9)], 0.24, FOAM, 4)
        x += L + random.uniform(14, 34)
for cx_, cy_, r in ((-112, 62, 16), (116, -28, 14)):        # 소용돌이
    for arm in range(3):
        tube('gyre', [(cx_ + r*(i/30)*math.cos(i*0.26 + arm*2.09), cy_ + r*(i/30)*math.sin(i*0.26 + arm*2.09), 0.35) for i in range(3, 31)], 0.55, CUR1 if arm else FOAM, 6)

# ═════ 산호섬과 산호 ═════
def palm(x, y, h, lean):
    pts = [(x + lean*(i/6)**2*h*0.3, y, 1.2 + h*i/6) for i in range(7)]
    tube('trunk', pts, 0.75, TRUNK, 8)
    tx, ty, tz = pts[-1]
    for i in range(8):
        a = 2*math.pi*i/8 + random.uniform(-0.2, 0.2); c, s = math.cos(a), math.sin(a); L = random.uniform(6, 9)
        sp = [(tx + c*L*t, ty + s*L*t, tz + 2.6*math.sin(math.pi*t*0.85) - 1.6*t*t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        w = (0.3, 1.5, 1.6, 1.0, 0.05)
        v = [(px - s*ww, py + c*ww, pz) for (px, py, pz), ww in zip(sp, w)] + [(px + s*ww, py - c*ww, pz) for (px, py, pz), ww in zip(sp, w)]
        obj('leaf', v, [(j, j + 1, j + 6, j + 5) for j in range(4)], LEAF)
    for d in (-0.6, 0.6): ball(tx + d, ty, tz - 0.6, 0.6, WOOD2, 8)
def islet(x, y, r, palms):
    lathe('islet', (x, y, -0.5), [(r*1.25, 0), (r, 1.3), (r*0.6, 2.2), (0.3, 2.6)], SAND, 18, False)
    for _ in range(palms): palm(x + random.uniform(-r, r)*0.45, y + random.uniform(-r, r)*0.45, random.uniform(9, 16), random.choice((-1, 1)))
for x, y, r, n in ((-78, -58, 13, 4), (84, -62, 15, 5), (-88, 82, 17, 5), (66, 92, 14, 4), (0, 100, 20, 6), (-140, -20, 10, 2), (138, 52, 11, 3)):
    islet(x, y, r, n)
def coral(x, y):
    m = random.choice(CORAL)
    for _ in range(random.randint(3, 6)):
        a, b = random.uniform(-2, 2), random.uniform(-2, 2)
        tube('coral', [(x, y, -0.3), (x + a*0.5, y + b*0.5, random.uniform(0.6, 1.4)), (x + a, y + b, random.uniform(1.6, 3.0))], 0.45, m, 6)
        ball(x + a, y + b, 2.4, 0.5, m, 6)
for x, y in ((-60, -66), (-66, -46), (68, -48), (98, -70), (-72, 74), (80, 86), (20, 88), (-22, 92), (-40, -88), (38, -74), (52, -110), (-58, -108)):
    for _ in range(3): coral(x + random.uniform(-6, 6), y + random.uniform(-6, 6))

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-185, -235, 160), (0, 2, 14), 42),
         ('gate', (-12.0, -172.0, 20.0), (0, 0, 27), 33)]
export_and_render('OceanCurrentTemple', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#2C86A0')
