"""뉴턴·라이프니츠 폭포 (아틀란티스): 꼭대기에서 좌우로 갈라진 물이 작은 직사각형 계단을 타고 쏟아진다. 겉모습만 만든다.
실행: blender -b -P calculus_falls.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1684)

def glow(n, c, k, alpha=1.0, rough=0.5, metal=0.0):
    m = mat(n, c, rough, metal); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k; b.inputs['Alpha'].default_value = alpha
    return m
ROCKS = [mat('WetRock%d' % i, c, 0.6) for i, c in enumerate(('#4C5660', '#5C6670', '#3E4750', '#6A737A'))]; MOSS = mat('Moss', '#8FA030', 0.95)
W1 = glow('FallA', '#49B9C8', 0.18, 0.92, 0.12); W2 = glow('FallB', '#7AD3DA', 0.22, 0.92, 0.12); LIP = glow('FallLip', '#BFF0EE', 0.3, 1.0, 0.1); FOAM = glow('Foam', '#F2FCFA', 0.25, 1.0, 0.7)
POOL = mat('Pool', '#1F6E82', 0.06, 0.2); WHITE = mat('Marble', '#D9D4C6', 0.6); SHADE = mat('MarbleShade', '#B9B3A2', 0.7); GOLD = mat('Gold', '#D8A93A', 0.3, 0.85); LIME = glow('Lime', '#C8D200', 0.5)
GRASS = mat('Plain', '#7E9440', 1.0); TAN = glow('Tangent', '#FF8FB0', 0.9); LEAF = mat('Leaf', '#4F7A36', 0.9); TRUNK = mat('Trunk', '#8A7A60', 0.9)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def circle(cx, cy, rad, z, n=64): return [(cx + rad*math.cos(2*math.pi*i/n), cy + rad*math.sin(2*math.pi*i/n), z) for i in range(n + 1)]

C, HT, LEN = 6.0, 172.0, 186.0                               # 계단 한 칸, 꼭대기 높이, 흐름 길이
# 흐름 거리 t → 높이. 완만한 계단과 큰 낙차가 번갈아 나오고 좌우가 서로 다르다
NODES = {-1: ((0, HT), (0.12, 160), (0.22, 116), (0.42, 102), (0.52, 62), (0.72, 48), (0.82, 18), (1.0, 3)),
          1: ((0, HT), (0.20, 150), (0.30, 108), (0.45, 92), (0.60, 82), (0.68, 40), (0.86, 24), (1.0, 3))}
def height(t, s):
    n = NODES[s]
    if t <= 0: return HT
    for (t0, h0), (t1, h1) in zip(n, n[1:]):
        if t <= t1: return h0 + (h1 - h0)*(t - t0)/(t1 - t0)
    return 0.0
def cell(i, j):
    """칸 (i, j) → (종류, 높이). 흐름은 뒤 가운데에서 앞 바깥쪽으로 45도."""
    x, y = (i + 0.5)*C, (j + 0.5)*C; s = -1 if x < 0 else 1
    dx, dy = abs(x) - 10, y - 66
    along = (dx - dy)/math.sqrt(2); t = along/LEN; cross = (dx + dy)/math.sqrt(2)
    half = 13 + 30*max(0, min(1, t)) + 3*math.sin(along*0.11 + s)
    if t > 1.02: half = -1
    if abs(cross) <= half and t > -0.06:
        h = height(t, s)
        return ('w', round(h/5)*5) if h > 2 else (None, 0)
    block = random.Random((i//3)*977 + (j//3)*131)            # 바위는 18m 덩어리 단위
    if (cross > half and t <= 1.02) or y > 54:                # 뒤쪽: 위가 평평한 높은 절벽
        h = HT - 6 - max(0, abs(x) - 96)*1.15 - block.uniform(0, 16) - max(0, y - 96)*1.2
        if abs(cross) < half + 14: h = max(h, height(t, s) + 8)
    elif t <= 1.02:                                           # 물 앞쪽: 낮은 바위턱
        h = height(max(0, t), s) - 8 - block.uniform(0, 8) - (-cross - half)*2.6
    else: return (None, 0)
    return ('r', round(h/8)*8) if h > 5 else (None, 0)

GRID = {(i, j): cell(i, j) for i in range(-38, 38) for j in range(-14, 23)}
def quad(name, a, b_, z0, z1, off, m):
    obj(name, [(a[0] + off[0], a[1] + off[1], z0), (b_[0] + off[0], b_[1] + off[1], z0), (b_[0] + off[0], b_[1] + off[1], z1), (a[0] + off[0], a[1] + off[1], z1)], [(0, 1, 2, 3)], m)
for (i, j), (kind, h) in GRID.items():
    if not kind: continue
    cx, cy = (i + 0.5)*C, (j + 0.5)*C
    if kind == 'r':
        box('rock', (cx, cy, h/2), (C, C, h), r.choice(ROCKS))
        if h < HT + 6 and r.random() < 0.9: box('moss', (cx, cy, h + 0.5), (C, C, 1.0), MOSS)
        if r.random() < 0.035 and h > 40:
            lathe('trunk', (cx, cy, h), [(0.6, 0), (0.45, 3)], TRUNK, 6, False); lathe('crown', (cx, cy, h + 2), [(0.2, 0), (3.6, 2), (3.0, 5.5), (0.2, 8.5)], LEAF, 9)
        continue
    box('rock', (cx, cy, (h - 1.0)/2), (C, C, h - 1.0), ROCKS[2])
    box('water', (cx, cy, h - 0.5), (C, C, 1.0), W1 if (i + j) % 2 else W2)
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):        # 낮은 칸 쪽으로 떨어지는 물
        nk, nh = GRID.get((i + di, j + dj), (None, 0))
        if nk == 'r' or nh >= h - 0.5: continue
        ex, ey = cx + di*C/2, cy + dj*C/2; tx, ty = -dj*C/2, di*C/2
        a, b_ = (ex - tx, ey - ty), (ex + tx, ey + ty)
        quad('sheet', a, b_, nh, h, (di*0.25, dj*0.25), W2 if (i + j) % 2 else W1)
        tube('lip', [(a[0] + di*0.4, a[1] + dj*0.4, h), (b_[0] + di*0.4, b_[1] + dj*0.4, h)], 0.42, LIP, 5)
        for _ in range(2 if h - nh > 6 else 0):
            u = r.uniform(0.15, 0.85); px, py = a[0] + (b_[0] - a[0])*u + di*0.45, a[1] + (b_[1] - a[1])*u + dj*0.45
            z1 = h - r.uniform(0, (h - nh)*0.3); tube('streak', [(px, py, max(nh, z1 - r.uniform(5, 22))), (px, py, z1)], 0.2, FOAM, 4)
        if h - nh >= 10 or nk is None:                        # 큰 낙차 아래의 거품
            for _ in range(2):
                rad = r.uniform(1.4, 3.0)
                lathe('foam', (ex + di*r.uniform(0.5, 4) + r.uniform(-2, 2), ey + dj*r.uniform(0.5, 4) + r.uniform(-2, 2), nh), [(rad, 0), (rad*0.75, rad*0.5), (0.1, rad*0.75)], FOAM, 8)

# ═════ 가운데: 물이 갈라지는 바위 기둥과 신전 ═════
box('spine', (0, 72, (HT + 6)/2), (24, 36, HT + 6), ROCKS[2], bevel=1.2)
for z in (40, 90, 140): box('spineband', (0, 71, z), (26, 39, 2.6), SHADE)
box('spineface', (0, 53.6, (HT + 6)/2), (8, 1.0, HT + 6), WHITE)
def temple(x, y, z, s):
    b = mark()
    for i, rad in enumerate((17, 15.5, 14)): lathe('tstep', (0, 0, i*1.2), [(rad, 0), (rad, 1.2), (0.1, 1.2)], WHITE, 32, False)
    for k in range(10):
        a = 2*math.pi*k/10 + math.pi/10
        lathe('tcol', (11.5*math.cos(a), 11.5*math.sin(a), 3.6), [(1.7, 0), (1.3, 0.8), (1.05, 14), (1.6, 15), (1.6, 16)], WHITE, 12, False)
    lathe('tentab', (0, 0, 19.6), [(13.6, 0), (13.6, 2.6), (14.4, 3.2), (0.1, 3.2)], SHADE, 32, False)
    tube('tgold', circle(0, 0, 14.4, 22.9), 0.5, GOLD, 8)
    lathe('tdome', (0, 0, 22.8), [(12.5*math.cos(math.pi/2*i/8) + 0.01, 10*math.sin(math.pi/2*i/8)) for i in range(9)], LIME, 32)
    for k in range(10):
        a = 2*math.pi*k/10
        tube('drib', [(12.6*math.cos(math.pi/2*i/8)*math.cos(a), 12.6*math.cos(math.pi/2*i/8)*math.sin(a), 22.8 + 10.1*math.sin(math.pi/2*i/8)) for i in range(9)], 0.35, GOLD, 5)
    lathe('tfin', (0, 0, 32.5), [(1.8, 0), (0.6, 1.6), (1.3, 3.0), (0.1, 9)], GOLD, 12)
    transform(b, Matrix.Translation((x, y, z)) @ Matrix.Scale(s, 4))
temple(0, 72, HT + 6, 1.1)

# ═════ 연못, 진입로, 두 발견자의 원형 정자 ═════
def disc(name, cx, cy, rad, z, m, n=96): obj(name, [(cx + rad*math.cos(2*math.pi*i/n), cy + rad*math.sin(2*math.pi*i/n), z) for i in range(n)], [tuple(range(n))], m)
disc('pool', 0, -6, 1.0, 0.5, POOL)
for o in [o for o in bpy.context.scene.objects if o.name.startswith('pool')]: o.matrix_basis = Matrix.Translation((0, -6, 0)) @ Matrix.Diagonal((218, 150, 1, 1)) @ Matrix.Translation((0, 6, 0))
tube('shore', [(218*math.cos(a), -6 + 150*math.sin(a), 0.8) for a in [-math.pi*i/96 for i in range(97)]], 1.6, SHADE, 8)
lathe('stage', (0, -82, 0), [(27, 0), (27, 3), (25, 3.4), (0.1, 3.4)], WHITE, 48, False)
tube('stagering', circle(0, -82, 25, 3.8), 0.6, GOLD, 8); tube('stagering2', circle(0, -82, 16, 3.6), 0.4, LIME, 6)
box('causeway', (0, -144, 2.2), (15, 76, 2.2), WHITE); box('road', (0, -220, 0.3), (15, 78, 0.4), SHADE)
for sx in (-1, 1):
    box('rail', (sx*7.6, -146, 5.0), (0.8, 80, 0.8), GOLD)
    for i in range(9): box('post', (sx*7.6, -108 - 9.5*i, 3.8), (1.4, 1.4, 3.6), WHITE)
    lathe('pad', (sx*116, -100, 0), [(24, 0), (23, 3.2), (0.1, 3.2)], SHADE, 32, False)
    temple(sx*116, -100, 3.2, 1.05)
    pts = [(sx*(26 + (95 - 26)*i/20), -82 - 18*i/20, 3.0 + 4*math.sin(math.pi*i/20)) for i in range(21)]
    obj('bridge', [(x, y - 4, z) for x, y, z in pts] + [(x, y + 4, z) for x, y, z in pts], [(i, i + 1, 22 + i, 21 + i) for i in range(20)], WHITE)
    for o in (-4, 4): tube('brail', [(x, y + o, z + 2.2) for x, y, z in pts], 0.45, GOLD, 6)

# ═════ 나무 ═════
for _ in range(140):
    x, y = r.uniform(-290, 290), r.uniform(-230, 150)
    if abs(x) < 232 and y > -160: continue
    if abs(x) < 28: continue
    s = r.uniform(0.8, 1.7)
    lathe('trunk', (x, y, 0), [(1.0*s, 0), (0.8*s, 5*s)], TRUNK, 6, False)
    lathe('crown', (x, y, 4*s), [(0.2, 0), (5*s, 2.5*s), (4.4*s, 7*s), (0.2, 11*s)], r.choice((LEAF, LEAF, MOSS)), 10)

def preview(): box('far', (0, 0, -0.3), (2400, 2400, 0.3), GRASS)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-300, -430, 300), (0, -5, 58), 50),
         ('gate', (-30.0, -560.0, 190.0), (0, 0, 72), 50)]
export_and_render('CalculusFalls', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, after_export=preview)
