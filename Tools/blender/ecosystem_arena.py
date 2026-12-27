"""생태계 순환 대원 (에코스 연맹): 동심원 다랑이 분지(생산자·소비자·분해자 링), 흘러내리는 물과 다시 퍼 올리는 물레방아,
중앙 연못의 3단+ 누각(에너지 피라미드). 겉모습만 만든다.
실행: blender -b -P ecosystem_arena.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1805)

def veil(n, c, alpha, k):
    m = mat(n, c, 0.15); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k; b.inputs['Alpha'].default_value = alpha
    return m
def M(n, c, rough=0.9): return mat(n, c, rough)
PRODUCER = [M('Paddy0', '#5FA05A'), M('Paddy1', '#86B95A'), M('Paddy2', '#4B8A4C')]
CONSUMER = [M('Meadow0', '#C79A4A'), M('Meadow1', '#D9B766'), M('Meadow2', '#A9813C')]
DECOMP = [M('Humus0', '#5A4A3E'), M('Humus1', '#6E5A48'), M('Humus2', '#46382F')]
WALL = [M('Earth0', '#9A7C5C'), M('Earth1', '#86674B'), M('Earth2', '#6A513D')]
DIKE = M('Dike', '#B59A74'); STONE = M('Stone', '#E6E0D0'); STONE2 = M('StoneShade', '#C4BCA8'); RED = M('Lacquer', '#A8362C', 0.55); JADE = M('JadeTile', '#2F8F6E', 0.45); EAVE = M('Eave', '#3B5E4C')
OCHRE = M('OchreTile', '#B9822F', 0.45); UMBER = M('UmberTile', '#6A4430', 0.5); GOLD = mat('Gold', '#D8A23A', 0.35, 0.8); FRAME = mat('Frame', '#EEF2EE', 0.35, 0.6); WOOD = M('Wood', '#6B4A34')
GLASS = veil('Glass', '#A9E4DC', 0.3, 0.15); WATER = mat('Water', '#3E9C9A', 0.12, 0.1); FALL = veil('HallFall', '#CFEFF0', 0.8, 0.35); PADDYW = mat('PaddyWater', '#6FB8B4', 0.15, 0.1)
LEAF = M('Leaf', '#3F8A3C'); LEAF2 = M('Leaf2', '#6FAE4A'); PINK = M('Blossom', '#E98BA6'); SHROOM = M('Shroom', '#E0D2B8'); CAP = M('ShroomCap', '#C4603C'); WIN = veil('Window', '#F6D590', 1.0, 0.6)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def wob(a): return 1 + 0.028*math.sin(3*a + 0.7) + 0.014*math.sin(7*a)
def Q(rad, a, z): return Vector((rad*wob(a)*math.cos(a), rad*wob(a)*math.sin(a), z))
def arc(name, r0, z0, r1, z1, a0, a1, m, n=None):
    n = n or max(2, int((a1 - a0)*26))
    v = [tuple(Q(r0, a0 + (a1 - a0)*i/n, z0)) for i in range(n + 1)] + [tuple(Q(r1, a0 + (a1 - a0)*i/n, z1)) for i in range(n + 1)]
    obj(name, v, [(i, i+1, n+1+i+1, n+1+i) for i in range(n)], m)

N, ROUT, DR, DH = 9, 208.0, 17.0, 6.5
def rad_of(k): return ROUT - DR*k                            # k번째 단의 바깥 반지름
def z_of(k): return -DH*k                                     # k번째 단 바닥 높이 (k=1..9)
FRONT = 1.5*math.pi
def on_stair(a, rad): return abs((a - FRONT + math.pi) % (2*math.pi) - math.pi)*rad < 13

# ═════ 땅과 다랑이 ═════
arc('lawn', 268, 0, ROUT, 0, 0, 2*math.pi, PRODUCER[2], 144)
arc('skirt', 270, -4, 268, 0, 0, 2*math.pi, WALL[2], 144)
for k in range(1, N + 1):
    ring = (k - 1)//3; surf = (PRODUCER, CONSUMER, DECOMP)[ring]
    ro, ri, z = rad_of(k - 1), rad_of(k), z_of(k)
    arc('wall', ro, z_of(k - 1), ro - 2.0, z, 0, 2*math.pi, WALL[ring], 144)
    arc('dike', ro + 0.6, z_of(k - 1) + 0.9, ro - 1.2, z_of(k - 1) + 0.9, 0, 2*math.pi, DIKE, 144)
    arc('dikeside', ro - 1.2, z_of(k - 1) + 0.9, ro - 1.9, z_of(k - 1) - 0.6, 0, 2*math.pi, DIKE, 144)
    a = r.uniform(0, 1)
    end = a + 2*math.pi
    while a < end - 0.01:
        span = min(r.uniform(0.18, 0.42), end - a)
        water = ring == 0 and r.random() < 0.34
        arc('field', ro - 2.0, z, ri, z, a, a + span, PADDYW if water else r.choice(surf))
        arc('cross', ro - 2.0, z + 0.5, ri, z + 0.5, a, a + min(0.008, span), DIKE, 1)
        for _ in range(int(span*ro*(0.20 if ring == 0 else 0.11))):      # 식생
            b = a + r.uniform(0.02, span - 0.01) if span > 0.04 else a
            d = r.uniform(ri + 2.5, ro - 4.0)
            if on_stair(b, d): continue
            p = Q(d, b, z)
            if ring == 0:
                if water or r.random() < 0.8:
                    lathe('rice', (p.x, p.y, z), [(0.75, 0), (0.05, r.uniform(1.6, 2.6))], LEAF2, 5, False)
                else:
                    lathe('trunk', (p.x, p.y, z), [(0.5, 0), (0.4, 2.6)], WOOD, 5, False)
                    lathe('crown', (p.x, p.y, z + 2.0), [(0.2, 0), (2.6, 1.6), (2.2, 3.6), (0.2, 5.4)], PINK if r.random() < 0.12 else LEAF, 7)
            elif ring == 1:
                lathe('bush', (p.x, p.y, z), [(1.4, 0), (1.6, 0.8), (0.2, 2.0)], r.choice((CONSUMER[2], LEAF2)), 6)
            else:
                h = r.uniform(1.2, 3.4)
                lathe('stem', (p.x, p.y, z), [(0.45, 0), (0.35, h)], SHROOM, 6, False)
                lathe('cap', (p.x, p.y, z + h - 0.4), [(h*0.62, 0), (h*0.45, h*0.32), (0.1, h*0.5)], CAP, 9)
        a += span

# ═════ 중앙 연못 ═════
PR, PZ = rad_of(N), z_of(N)
obj('pond', [tuple(Q(PR, 2*math.pi*i/96, PZ + 0.4)) for i in range(96)], [tuple(range(96))], WATER)
for i in range(30):
    a, d = r.uniform(0, 2*math.pi), r.uniform(32, PR - 4)
    if on_stair(a, d): continue
    p = Q(d, a, PZ + 0.6)
    lathe('pad', (p.x, p.y, p.z), [(2.2, 0), (2.0, 0.25)], LEAF, 9, False)
    if i % 3 == 0: lathe('lotus', (p.x, p.y, p.z + 0.2), [(0.8, 0), (1.4, 0.9), (0.2, 1.5)], PINK, 8, False)

# ═════ 중앙 누각: 위로 갈수록 좁아지는 5단 (에너지 피라미드) ═════
lathe('island', (0, 0, PZ), [(30, 0), (28, 3.5)], STONE2, 8, False)
lathe('island2', (0, 0, PZ + 3.5), [(25, 0), (24, 3.0)], STONE, 8, False)
z = PZ + 6.5
for t, (hw, h, tile) in enumerate(((19, 15, JADE), (14.5, 12.5, JADE), (11, 11, OCHRE), (8, 9.5, OCHRE), (5.5, 8.5, UMBER))):
    box('core', (0, 0, z + h/2), (hw*1.45, hw*1.45, h), STONE)
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            if sx or sy: lathe('col', (sx*hw*0.86, sy*hw*0.86, z), [(1.0, 0), (0.9, h)], RED, 10)
    for a in range(4):
        a_ = math.pi/2*a
        for u in (-0.36, 0.36):
            o = box('win', (0, 0, 0), (hw*0.34, 0.3, h*0.55), WIN)
            o.location = (math.sin(a_)*hw*0.73 + math.cos(a_)*u*hw, -math.cos(a_)*hw*0.73 + math.sin(a_)*u*hw, z + h*0.48); o.rotation_euler = (0, 0, a_)
    box('beam', (0, 0, z + h + 0.4), (hw*2.0, hw*2.0, 0.9), RED)
    top = 1.0 if t == 4 else hw*0.62
    curved_roof('roof', z + h + 0.8, hw*1.45, hw*1.45, top, top, hw*0.45 + 1.5, hw*0.17 + 0.8, tile, EAVE, GOLD, ribs=10)
    z += h + hw*0.45 + 2.0
lathe('spire', (0, 0, z - 0.5), [(2.2, 0), (0.7, 1.6), (1.8, 3.2), (0.5, 4.8), (1.3, 6.4), (0.1, 12)], GOLD, 12)

# ═════ 정자와 유리 온실 ═════
def pavilion(p, s, tile, face):
    b = mark()
    lathe('pbase', (0, 0, 0), [(8.2, 0), (7.6, 1.2)], STONE, 8, False)
    for sx in (-1, 1):
        for sy in (-1, 1): lathe('pcol', (sx*4.6, sy*4.6, 1.2), [(0.7, 0), (0.6, 7.0)], RED, 10)
    box('core', (0, 0, 4.4), (6.4, 6.4, 6.4), STONE)
    box('pwin', (0, -3.3, 4.2), (3.2, 0.2, 3.6), WIN)
    box('beam', (0, 0, 8.6), (11.0, 11.0, 0.7), RED)
    curved_roof('proof', 8.9, 8.4, 8.4, 0.8, 0.8, 5.0, 2.0, tile, EAVE, GOLD, ribs=8)
    lathe('pf', (0, 0, 13.6), [(1.0, 0), (0.3, 0.8), (0.8, 1.6), (0.1, 3.2)], GOLD, 9)
    transform(b, Matrix.Translation(p) @ Matrix.Rotation(face + math.pi/2 + math.pi, 4, 'Z') @ Matrix.Scale(s, 4))
def vault(k, a0, a1):
    """단 위를 덮는 둥근 유리 온실."""
    ro, ri, z = rad_of(k - 1) - 3.0, rad_of(k) + 1.0, z_of(k)
    mid, half, high = (ro + ri)/2, (ro - ri)/2, 13.0
    n, m = max(6, int((a1 - a0)*30)), 10
    pt = lambda i, j: Q(mid + half*math.cos(math.pi*j/m), a0 + (a1 - a0)*i/n, z + high*math.sin(math.pi*j/m))
    obj('vault', [tuple(pt(i, j)) for i in range(n + 1) for j in range(m + 1)], [(i*(m+1)+j, (i+1)*(m+1)+j, (i+1)*(m+1)+j+1, i*(m+1)+j+1) for i in range(n) for j in range(m)], GLASS)
    for i in range(0, n + 1, 2): tube('vrib', [tuple(pt(i, j)) for j in range(m + 1)], 0.45, FRAME, 6)
    for j in (0, 3, 5, 7, 10): tube('vline', [tuple(pt(i, j)) for i in range(n + 1)], 0.35 if j != 5 else 0.6, FRAME if j != 5 else GOLD, 5)
for k, a0, a1 in ((1, 0.35, 1.15), (2, 2.3, 3.05), (4, 3.55, 4.25), (5, 5.35, 6.05), (7, 1.35, 2.2)):
    vault(k, a0, a1)
for k, angles, tile, s in ((1, (2.2, 3.6, 4.4, 5.0, 5.8), JADE, 1.15), (3, (0.2, 1.5, 3.3, 6.0), JADE, 1.0), (4, (1.0, 2.6, 5.0), OCHRE, 1.0),
                           (6, (0.45, 3.0, 4.2, 5.7), OCHRE, 0.9), (7, (3.7, 0.3), UMBER, 0.85), (8, (2.0, 5.2), UMBER, 0.8)):
    for a in angles:
        p = Q((rad_of(k - 1) + rad_of(k))/2 - 1, a, z_of(k)); pavilion(p, s, tile, a)
for i in range(16):                                          # 바깥 둘레의 누각
    a = 2*math.pi*i/16 + 0.1
    if on_stair(a, 232) or abs((a - FRONT + math.pi) % (2*math.pi) - math.pi) < 0.3: continue
    pavilion(Q(232, a, 0), 1.7 if i % 4 == 0 else 1.15, JADE, a)

# ═════ 물의 순환: 단을 타고 내리는 폭포, 다시 퍼 올리는 큰 물레방아 ═════
def falls(a, width):
    for k in range(1, N + 1):
        ro, ri, z0, z1 = rad_of(k - 1), rad_of(k), z_of(k - 1), z_of(k)
        da = width/2/ro
        arc('lip', ro + 4, z0 + 1.15, ro - 1.0, z0 + 1.15, a - da, a + da, WATER, 3)
        arc('drop', ro - 1.0, z0 + 1.15, ro - 3.6, z1 + 0.8, a - da, a + da, FALL, 3)
        arc('run', ro - 3.6, z1 + 0.8, ri - 1.0, z1 + 1.15, a - da*0.8, a + da*0.8, WATER, 3)
        for s in (-1, 1): tube('kerb', [tuple(Q(ro - 3, a + s*da, z1 + 1.4)), tuple(Q(ri, a + s*da, z1 + 1.4))], 0.7, STONE2, 5)
for a in (0.75, 2.75, 3.95, 5.55): falls(a, 11.0)
def wheel(a, R):
    c = Q(ROUT + 10, a, R*0.55)
    t = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-math.sin(a), math.cos(a), 0))
    def p(ang, rad, off): return tuple(c + t*(math.cos(ang)*rad) + Vector((0, 0, math.sin(ang)*rad)) + side*off)
    for off in (-4.0, 4.0):
        tube('wrim', [p(2*math.pi*i/48, R, off) for i in range(49)], 1.0, WOOD, 7)
        tube('wrim2', [p(2*math.pi*i/48, R*0.72, off) for i in range(49)], 0.6, WOOD, 6)
        for i in range(12): tube('spoke', [p(0, 0, off), p(2*math.pi*i/12, R, off)], 0.6, WOOD, 5)
    for i in range(24):
        ang = 2*math.pi*i/24
        tube('paddle', [p(ang, R, -4), p(ang, R, 4)], 0.5, WOOD, 5)
        tube('bucket', [p(ang, R + 0.4, 0), p(ang - 0.1, R + 3.0, 0)], 1.4, RED if i % 2 else WOOD, 7)
    tube('axle', [p(0, 0, -8), p(0, 0, 8)], 1.6, STONE2, 10)
    for off in (-7.5, 7.5):
        for u in (-1, 1): tube('aleg', [tuple(c + side*off + t*(u*R*0.45) - Vector((0, 0, c.z + 1))), p(0, 0, off)], 1.2, STONE2, 7)
    # 퍼 올린 물을 첫 단으로 돌려보내는 수로
    q0 = c + Vector((0, 0, R*0.72)) - t*(R*0.4); q1 = Q(ROUT - 6, a, 1.4)
    tube('flume', [tuple(q0), tuple(q1)], 1.3, WATER, 8)
    for s in (-1, 1): tube('flside', [tuple(q0 + side*s*2.0 + Vector((0, 0, 0.8))), tuple(q1 + side*s*2.0 + Vector((0, 0, 0.8)))], 0.6, WOOD, 6)
    obj('moat', [tuple(c + t*u + side*s - Vector((0, 0, c.z - 0.5))) for u, s in ((-R, -11), (R*1.1, -11), (R*1.1, 11), (-R, 11))], [(0, 1, 2, 3)], WATER)
for a in (0.75, 2.75, 3.95, 5.55): wheel(a, 24.0)

# ═════ 정면: 정문, 대계단, 연못 다리 ═════
def stairs():
    for k in range(1, N + 1):
        y0, z0, z1 = -(rad_of(k - 1))*wob(FRONT), z_of(k - 1), z_of(k)
        for i in range(6):
            box('step', (0, y0 + 0.9*i + 0.2, z0 - DH*(i + 1)/6 + 1.0), (19, 1.2, 1.4), STONE)
        yl = -(rad_of(k))*wob(FRONT)
        box('land', (0, (y0 + 5 + yl)/2, z1 + 0.8), (19, abs(yl - y0 - 5) + 0.6, 0.8), STONE)
        for sx in (-1, 1):
            lathe('lpost', (sx*10.6, y0 + 1, z0 - 0.4), [(0.9, 0), (0.7, 3.4), (1.3, 3.8), (1.1, 5.2), (0.1, 6.2)], STONE2, 8, False)
            tube('srail', [(sx*10.0, y0, z0 + 3.2), (sx*10.0, y0 + 6, z1 + 3.6), (sx*10.0, yl, z1 + 3.6)], 0.55, RED, 6)
stairs()
y0 = -PR*wob(FRONT)
pts = [Vector((0, y0 + (abs(y0) - 27)*i/20, PZ + 1.2 + 5.0*math.sin(math.pi*i/20))) for i in range(21)]
obj('bridge', [(-9, p.y, p.z) for p in pts] + [(9, p.y, p.z) for p in pts], [(i, i+1, 22+i, 21+i) for i in range(20)], STONE)
for sx in (-9, 9):
    tube('brail', [(sx, p.y, p.z + 2.8) for p in pts], 0.55, RED, 6)
    for p in pts[::2]: tube('bpost', [(sx, p.y, p.z - 0.8), (sx, p.y, p.z + 3.4)], 0.55, RED, 6)
b = mark()                                                   # 큰 패루
for x in (-27, -13, 13, 27):
    lathe('gbase', (x, 0, 0), [(3.4, 0), (2.6, 3.0)], STONE, 8, False)
    lathe('gcol', (x, 0, 3.0), [(1.9, 0), (1.7, 30 if abs(x) < 20 else 22)], RED, 14)
box('gb1', (0, 0, 28), (30, 2.6, 4.0), RED); box('gplq', (0, -1.6, 28), (16, 0.5, 2.8), GOLD); box('gb0', (0, 0, 33), (30, 2.4, 1.6), WOOD)
for x in (-20, 20): box('gb2', (x, 0, 21), (16, 2.4, 3.0), RED)
curved_roof('groof', 34.0, 21, 7, 9, 0.6, 8.0, 3.4, JADE, EAVE, GOLD, ribs=14)
for x in (-25.5, 25.5):
    s = mark(); curved_roof('sroof', 23.5, 11, 5.5, 3.5, 0.5, 5.0, 2.4, JADE, EAVE, GOLD, ribs=9); transform(s, Matrix.Translation((x, 0, 0)))
transform(b, Matrix.Translation((0, -ROUT*wob(FRONT) - 14, 0)))
box('road', (0, -ROUT - 44, 0.3), (19, 56, 0.4), STONE2)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-360, -500, 430), (0, -10, -25), 46),
         ('gate', (-24.0, -470.0, 150.0), (0, -20, -22), 38)]
export_and_render('EcosystemArena', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None)
