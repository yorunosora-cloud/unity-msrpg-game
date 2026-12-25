"""알고리즘 코어 (데이터 마이닝 공화국): 계단식 채굴 갱도, 데이터센터 타워, 신경망 모양 채굴탑, 바닥의 코어. 겉모습만 만든다.
실행: blender -b -P algorithm_core.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1986)

def glow(n, c, k):
    m = mat(n, c, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
IRON = mat('BlackIron', '#3A4156', 0.45, 0.35); STEEL = mat('BlackSteel', '#545D78', 0.4, 0.4); ROCK = mat('PitRock', '#2B3044', 0.8, 0.1); LEDGE = mat('PitLedge', '#3B4259', 0.7, 0.15); PAVE = mat('Pave', '#1C2030', 0.6, 0.2)
BLUE = glow('NeonBlue', '#1E8CFF', 2.4); PINK = glow('NeonPink', '#FF2E9A', 2.4); CORE = glow('NeonCore', '#E8F6FF', 5.0); HALO = glow('NeonCoreHalo', '#59B8FF', 1.5)

def P(rad, deg, z=0.0): return Vector((rad*math.cos(math.radians(deg)), rad*math.sin(math.radians(deg)), z))
def rbox(name, c, size, m, deg=0.0):
    o = box(name, (0, 0, 0), size, m); o.location = c; o.rotation_euler = (0, 0, math.radians(deg))
    return o
def band(r0, z0, r1, z1, m, seg=72):
    v = [tuple(P(r0, 360*i/seg, z0)) for i in range(seg)] + [tuple(P(r1, 360*i/seg, z1)) for i in range(seg)]
    obj('pit', v, [(i, (i+1) % seg, seg + (i+1) % seg, seg + i) for i in range(seg)], m)
def circle(rad, z, th, m, seg=72): tube('ring', [tuple(P(rad, 360*i/seg, z)) for i in range(seg + 1)], th, m, 6)
def ball(c, rad, m, seg=20):
    lathe('ball', (c[0], c[1], c[2] - rad), [(rad*math.sin(math.pi*i/12) + 0.02, rad - rad*math.cos(math.pi*i/12)) for i in range(13)], m, seg, True)

# ═════ 지면과 계단식 갱도 ═════
TOP, STEPS, DW, DZ = 84.0, 6, 8.0, 10.0
band(TOP, 0, 250, 0, PAVE)
for k in range(STEPS):
    ro = TOP - DW*k; z = -DZ*k
    band(ro, z, ro - 1.5, z - DZ, ROCK)                       # 벽
    band(ro - 1.5, z - DZ, ro - DW, z - DZ, LEDGE)            # 계단참
    circle(ro, z + 0.2, 0.55, BLUE if k % 2 == 0 else PINK)
BR, BZ = TOP - DW*STEPS, -DZ*STEPS
obj('floor', [tuple(P(BR, 360*i/72, BZ)) for i in range(72)], [tuple(range(72))], PAVE)
# 갱도 벽을 오르내리는 데이터: 세로줄과 그 위의 밝은 토막
for i in range(36):
    deg = 10*i + 3; m = BLUE if i % 2 else PINK
    for k in range(STEPS):
        ro = TOP - DW*k; z = -DZ*k
        if (i + k) % 3 == 0: continue
        tube('data', [tuple(P(ro - 0.4, deg, z - 0.8)), tuple(P(ro - 1.7, deg, z - DZ + 0.4))], 0.18, m, 4)
        a = r.uniform(0.1, 0.6)
        tube('packet', [tuple(P(ro - 0.5 - 1.3*a, deg, z - DZ*a)), tuple(P(ro - 0.9 - 1.3*a, deg, z - DZ*(a + 0.25)))], 0.55, m, 5)

# ═════ 코어: 갱도 바닥 ═════
for rad, z, h in ((17, 0, 3), (12, 3, 3)): lathe('dais', (0, 0, BZ + z), [(rad, 0), (rad - 1.5, h)], STEEL, 16, False)
ball((0, 0, BZ + 18), 15.0, CORE)
for k, (rad, tilt) in enumerate(((20.0, 0.0), (23.0, 1.05), (26.0, -1.05))):
    tube('orbit', [(rad*math.cos(2*math.pi*i/48), rad*math.sin(2*math.pi*i/48)*math.cos(tilt), BZ + 18 + rad*math.sin(2*math.pi*i/48)*math.sin(tilt)*0.6) for i in range(49)], 0.55, HALO, 6)
for i in range(8):
    tube('feed', [tuple(P(BR - 1, 45*i, BZ + 0.4)), tuple(P(17, 45*i, BZ + 0.4))], 0.6, BLUE if i % 2 else PINK, 6)

# ═════ 신경망 채굴탑: 입력층 4 → 은닉층 5 → 출력층 1, 굵기 = 가중치 ═════
IN = [P(100, 45 + 90*i, 30) for i in range(4)]
HID = [P(52, 270 + 36 + 72*i, 92) for i in range(5)]
OUT = Vector((0, 0, 150))
def node(c, rad, m):
    ball(c, rad, IRON)
    for dz, rr in ((0.0, rad*1.12), (rad*0.55, rad*0.92), (-rad*0.55, rad*0.92)):
        tube('nring', [(c[0] + rr*math.cos(2*math.pi*i/32), c[1] + rr*math.sin(2*math.pi*i/32), c[2] + dz) for i in range(33)], 0.6 if dz == 0 else 0.3, m, 6)
def link(a, b, w, m):
    tube('weight', [tuple(a), tuple(b)], w, STEEL, 8)
    d = (b - a).normalized(); side = d.cross(Vector((0, 0, 1))).normalized() if abs(d.z) < 0.99 else Vector((1, 0, 0))
    up = side.cross(d).normalized()
    if up.z < 0: up = -up
    tube('signal', [tuple(a + up*(w + 0.15)), tuple(b + up*(w + 0.15))], 0.12 + w*0.22, m, 4)
for i, a in enumerate(IN):
    lathe('ipylon', (a.x, a.y, 0), [(9, 0), (5, 6), (3.6, 26)], STEEL, 8, False)
    node(a, 8.0, BLUE)
    for j, h in enumerate(HID): link(a, h, (0.5, 1.4, 0.8, 0.35, 1.0)[(i*2 + j) % 5], BLUE if (i + j) % 2 else PINK)
for j, h in enumerate(HID):
    node(h, 6.5, PINK)
    link(h, OUT, (1.8, 0.9, 2.4, 1.2, 1.5)[j], PINK if j % 2 else BLUE)
node(OUT, 13.0, BLUE)
tube('cable', [(0, 0, 138), (0, 0, BZ + 27)], 1.3, STEEL, 10)
for dx in (-1.6, 1.6): tube('cline', [(dx, 0, 138), (dx, 0, BZ + 27)], 0.25, HALO, 5)
for z in range(-10, 135, 22): circle(2.6, z, 0.4, BLUE, 24)
lathe('antenna', (0, 0, 163), [(2.0, 0), (0.5, 22)], STEEL, 8, False); ball((0, 0, 187), 1.8, PINK, 10)

# ═════ 데이터센터 타워와 냉각 파이프 ═════
def tower(deg, dist, w, h, m):
    c = P(dist, deg); face = deg + 180
    rbox('dc', (c.x, c.y, h/2), (w, w, h), IRON, deg)
    rbox('dcbase', (c.x, c.y, 2), (w + 4, w + 4, 4), STEEL, deg)
    rbox('dccap', (c.x, c.y, h + 1), (w + 2, w + 2, 2), STEEL, deg)
    for side in (0, 90, 180, 270):
        n = P(1, deg + side); t = P(1, deg + side + 90)
        z = 8.0
        while z < h - 4:                                       # 랙의 불빛 줄
            u = -w/2 + 2.0
            while u < w/2 - 2.0:
                L = r.choice((1.2, 2.4, 3.6))
                if r.random() < 0.72:
                    q = c + n*(w/2 + 0.1) + t*(u + L/2)
                    rbox('led', (q.x, q.y, z), (0.3, min(L, w/2 - 2.0 - u + 1.0), 0.5), m if r.random() < 0.8 else HALO, deg + side)
                u += L + 0.9
            z += 3.6
        for s in (-1, 1):
            q = c + n*(w/2 + 0.2) + t*(s*(w/2 - 0.6)); rbox('rib', (q.x, q.y, h/2), (0.9, 1.2, h), STEEL, deg + side)
    lathe('fan', (c.x, c.y, h + 2), [(w*0.34, 0), (w*0.36, 3.0)], STEEL, 16, False)
    tube('fanring', [(c.x + w*0.33*math.cos(2*math.pi*i/24), c.y + w*0.33*math.sin(2*math.pi*i/24), h + 5.2) for i in range(25)], 0.45, m, 6)
    # 파이프: 타워에서 갱도 벽을 타고 내려간다
    for off in (-4.0, 4.0):
        d2 = deg + off; drop = r.choice((2, 3, 4, 5))
        pts = [P(dist - w/2, d2, 9), P(TOP + 4, d2, 9), P(TOP - 2.5, d2, 6), P(TOP - 3, d2, -2)]
        for k in range(1, drop + 1):
            pts += [P(TOP - DW*(k - 1) - 3.2, d2, -DZ*k + 2), P(TOP - DW*k - 2.0, d2, -DZ*k + 2)]
        pts.append(P(TOP - DW*drop - 3.5, d2, -DZ*drop - 8))
        tube('pipe', [tuple(p) for p in pts], 1.7, STEEL, 8)
        for p in pts[1::2]: ball(p, 2.2, IRON, 10)
for deg, dist, w, h, m in ((0, 128, 26, 74, BLUE), (22, 168, 22, 104, PINK), (68, 140, 28, 92, PINK), (90, 182, 24, 118, BLUE), (112, 138, 24, 86, BLUE),
                           (158, 170, 22, 108, PINK), (180, 130, 26, 70, PINK), (205, 165, 20, 58, BLUE), (335, 162, 20, 54, PINK), (245, 175, 18, 34, PINK), (295, 175, 18, 36, BLUE)):
    tower(deg, dist, w, h, m)

# ═════ 진입로와 문, 갱도를 감아 내려가는 길 ═════
box('road', (0, -165, 0.2), (16, 150, 0.4), STEEL)
for sx, m in ((-1, BLUE), (1, PINK)):
    box('edge', (sx*8.2, -165, 0.5), (0.5, 150, 0.4), m)
    box('gatep', (sx*13, -92, 15), (6, 7, 30), IRON); box('gatel', (sx*9.7, -95.6, 15), (0.5, 0.4, 28), m)
box('gatetop', (0, -92, 32), (32, 8, 6), IRON); box('gatetl', (0, -96.2, 29.2), (20, 0.4, 0.6), BLUE)
node(Vector((0, -92, 40)), 3.4, PINK)
for x, m in ((-6, BLUE), (6, PINK)): link(Vector((x*2.2, -92, 36)), Vector((0, -92, 40)), 0.5, m)
N = 220; inner, outer = [], []
for i in range(N + 1):                                        # 나선 비탈길
    t = i/N; deg = 270 + 540*t; k = t*STEPS
    ro = TOP - DW*k - 1.2; z = -DZ*k + 0.8
    outer.append(P(ro, deg, z)); inner.append(P(ro - 6.0, deg, z))
obj('ramp', [tuple(p) for p in outer] + [tuple(p) for p in inner], [(i, i+1, N+1+i+1, N+1+i) for i in range(N)], STEEL)
tube('rampedge', [tuple(p + Vector((0, 0, 0.6))) for p in inner], 0.3, BLUE, 4)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-240, -310, 390), (0, 0, 10), 42),
         ('gate', (-10.0, -310.0, 280.0), (0, 0, 20), 36)]
export_and_render('AlgorithmCore', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, night=True)
