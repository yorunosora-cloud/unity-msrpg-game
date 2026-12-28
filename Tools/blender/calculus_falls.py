"""뉴턴·라이프니츠 폭포 (아틀란티스): 좌우로 갈라진 폭포가 곡선 아래의 직사각형 물기둥(리만 합)으로 떨어지고, 곡선마다 접선 하나. 겉모습만 만든다.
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

X0, X1, HT = 14.0, 170.0, 172.0                               # 폭포의 x 범위와 꼭대기 높이
# 극점 (u, 높이). 좌우가 서로 다른 함수: 왼쪽은 봉우리 둘, 오른쪽은 큰 골짜기 하나
NODES = {-1: ((0, HT), (0.22, 74), (0.46, 136), (0.70, 46), (0.85, 82), (1, 16)),
          1: ((0, HT), (0.30, 54), (0.62, 118), (0.80, 66), (1, 14))}
def f(x, s):
    u = min(1, max(0, (x - X0)/(X1 - X0))); n = NODES[s]
    for (u0, h0), (u1, h1) in zip(n, n[1:]):
        if u <= u1:
            t = (u - u0)/(u1 - u0); return h0 + (h1 - h0)*t*t*(3 - 2*t)
    return n[-1][1]

# ═════ 절벽: 네모 돌기둥 ═════
def pillar(x, y, w, d, h, m, cap=True):
    box('rock', (x, y, h/2), (w, d, h), m, bevel=0.8)
    if cap: box('moss', (x, y, h + 0.6), (w*0.96, d*0.96, 1.4), MOSS)
x = -228.0
while x < 228:
    w = r.uniform(9, 16); cx = x + w/2; ax = abs(cx)
    side = -1 if cx < 0 else 1
    top = (f(ax, side) - 1) if ax < X1 + 2 else max(8, 40 - (ax - X1)*0.6)
    pillar(cx, 18 + r.uniform(-3, 3), w, 36, max(6, top - r.uniform(0, 3)), r.choice(ROCKS), ax >= X1)
    h2 = (f(ax, side) + r.uniform(6, 18)) if ax < X1 else r.uniform(14, 44)
    pillar(cx + r.uniform(-2, 2), 52 + r.uniform(-4, 4), w + 1, 30, h2, r.choice(ROCKS))
    pillar(cx + r.uniform(-4, 4), 80 + r.uniform(-5, 5), w + 3, 28, h2*r.uniform(0.55, 0.85), r.choice(ROCKS))
    x += w

# ═════ 좌우 폭포: 직사각형 물기둥 = 리만 합, 곡선과 접선 ═════
N = 26; dx = (X1 - X0)/N
def fall(s):
    for i in range(N):
        a = X0 + dx*i; mid = a + dx/2; h = f(mid, s); cx = s*mid
        front = -7.0 - 2.2*(i % 2)
        box('sheet', (cx, (front + 1)/2, h/2), (dx - 1.1, 1 - front, h), W1 if i % 2 else W2)
        box('lip', (cx, (front + 1)/2 - 0.3, h + 0.35), (dx - 0.9, 1.8 - front, 0.8), LIP)
        for _ in range(3):                                    # 떨어지는 물줄기
            px = cx + r.uniform(-dx*0.32, dx*0.32); z0 = r.uniform(0, h*0.5); z1 = min(h, z0 + r.uniform(h*0.25, h*0.6))
            tube('streak', [(px, front - 0.15, z0), (px, front - 0.15, z1)], 0.16, FOAM, 4)
        for _ in range(3):
            rad = r.uniform(1.6, 3.4); px, py = cx + r.uniform(-3, 3), front - r.uniform(0.5, 7)
            lathe('foam', (px, py, 0), [(rad, 0), (rad*0.75, rad*0.55), (0.1, rad*0.8)], FOAM, 9)
    tube('curve', [(s*x, -12.5, f(x, s)) for x in [X0 + (X1 - X0)*i/180 for i in range(181)]], 1.25, GOLD, 10)
    x0 = X0 + (X1 - X0)*(0.46 if s < 0 else 0.30)             # 접선: 봉우리(극댓값)와 골짜기(극솟값)에서 수평
    z = f(x0, s)
    tube('tangent', [(s*(x0 - 34), -15.5, z), (s*(x0 + 34), -15.5, z)], 1.0, TAN, 8)
    lathe('point', (s*x0, -15.8, z - 3.8), [(0.1, 0), (3.2, 1.6), (3.8, 3.8), (3.2, 6.0), (0.1, 7.6)], TAN, 24)
for s in (-1, 1): fall(s)

# ═════ 가운데: 물이 갈라지는 꼭대기 샘과 신전 ═════
box('spine', (0, 2, HT/2 + 3), (25, 30, HT + 6), ROCKS[2], bevel=1.0)
for i, z in enumerate((34, 76, 118, 160)): box('spineband', (0, 1, z), (27, 34, 3.0), SHADE)
box('spineface', (0, -13.5, (HT + 6)/2), (9, 1.6, HT + 6), WHITE); 
for x in (-4.8, 4.8): tube('spinegold', [(x, -14.4, 0), (x, -14.4, HT + 6)], 0.7, GOLD, 8)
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
temple(0, 4, HT + 6, 1.15)
for s in (-1, 1):                                             # 샘에서 좌우로 흘러나가는 물길
    box('spring', (s*14, -6, HT + 0.5), (8, 9, 2.0), LIP)

# ═════ 연못, 진입로, 두 발견자의 원형 정자 ═════
def disc(name, cx, cy, rad, z, m, n=96): obj(name, [(cx + rad*math.cos(2*math.pi*i/n), cy + rad*math.sin(2*math.pi*i/n), z) for i in range(n)], [tuple(range(n))], m)
obj('pool', [(-205, -1, 0.5), (205, -1, 0.5)] + [(205*math.cos(a), -1 + 128*math.sin(a), 0.5) for a in [-math.pi*i/48 for i in range(1, 48)]], [tuple(range(49))], POOL)
tube('shore', [(205*math.cos(a), -1 + 128*math.sin(a), 0.8) for a in [-math.pi*i/96 for i in range(97)]], 1.6, SHADE, 8)
lathe('stage', (0, -82, 0), [(27, 0), (27, 3), (25, 3.4), (0.1, 3.4)], WHITE, 48, False)
tube('stagering', circle(0, -82, 25, 3.8), 0.6, GOLD, 8); tube('stagering2', circle(0, -82, 16, 3.6), 0.4, LIME, 6)
box('causeway', (0, -146, 2.2), (15, 80, 2.2), WHITE); box('road', (0, -222, 0.3), (15, 76, 0.4), SHADE)
for sx in (-1, 1):
    box('rail', (sx*7.6, -146, 5.0), (0.8, 80, 0.8), GOLD)
    for i in range(9): box('post', (sx*7.6, -108 - 9.5*i, 3.8), (1.4, 1.4, 3.6), WHITE)
    lathe('pad', (sx*120, -76, 0), [(24, 0), (23, 3.2), (0.1, 3.2)], SHADE, 32, False)
    temple(sx*120, -76, 3.2, 1.05)
    pts = [(sx*(26 + (99 - 26)*i/20), -82 + 6*i/20, 3.0 + 4*math.sin(math.pi*i/20)) for i in range(21)]
    obj('bridge', [(x, y - 4, z) for x, y, z in pts] + [(x, y + 4, z) for x, y, z in pts], [(i, i + 1, 22 + i, 21 + i) for i in range(20)], WHITE)
    for o in (-4, 4): tube('brail', [(x, y + o, z + 2.2) for x, y, z in pts], 0.45, GOLD, 6)

# ═════ 나무 ═════
for _ in range(140):
    x, y = r.uniform(-290, 290), r.uniform(-230, 150)
    if abs(x) < 232 and y > -145: continue
    if abs(x) < 28: continue
    s = r.uniform(0.8, 1.7)
    lathe('trunk', (x, y, 0), [(1.0*s, 0), (0.8*s, 5*s)], TRUNK, 6, False)
    lathe('crown', (x, y, 4*s), [(0.2, 0), (5*s, 2.5*s), (4.4*s, 7*s), (0.2, 11*s)], r.choice((LEAF, LEAF, MOSS)), 10)

def preview(): box('far', (0, 0, -0.3), (2400, 2400, 0.3), GRASS)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-330, -470, 260), (0, -20, 66), 52),
         ('gate', (0.0, -580.0, 130.0), (0, 0, 82), 50)]
export_and_render('CalculusFalls', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, after_export=preview)
