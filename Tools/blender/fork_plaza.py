"""포크의 자유 광장 (오픈소스 연합): 갈라지고 다시 합쳐지는 거대한 나무(버전 관리 그래프), 가지 다리와 증축 작업실, 갈래 연못. 겉모습만 만든다.
실행: blender -b -P fork_plaza.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1991)

def glow(n, c, k):
    m = mat(n, c, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
BARK = mat('BlackIron', '#353B52', 0.45, 0.35); STEEL = mat('BlackSteel', '#4C5470', 0.4, 0.4); DECK = mat('Deck', '#262A40', 0.5, 0.3); PAVE = mat('Pave', '#161926', 0.55, 0.25)
BOX = [mat('Module%d' % i, c, 0.5, 0.25) for i, c in enumerate(('#2A3150', '#3A2A50', '#1F3A52', '#342C48'))]
BLUE = glow('NeonBlue', '#1E8CFF', 2.4); PINK = glow('NeonPink', '#FF2E9A', 2.4); WHITE = glow('NeonWhite', '#DDF2FF', 3.0)
POOLB = glow('NeonPoolBlue', '#0A4FB0', 0.9); POOLP = glow('NeonPoolPink', '#99145C', 0.9)

def P(rad, deg, z=0.0): return Vector((rad*math.cos(math.radians(deg)), rad*math.sin(math.radians(deg)), z))
def rbox(name, c, size, m, deg=0.0):
    o = box(name, (0, 0, 0), size, m); o.location = c; o.rotation_euler = (0, 0, math.radians(deg))
    return o
def ball(c, rad, m, seg=14):
    lathe('ball', (c[0], c[1], c[2] - rad), [(rad*math.sin(math.pi*i/8) + 0.02, rad - rad*math.cos(math.pi*i/8)) for i in range(9)], m, seg, True)
def circle(c, rad, th, m, n=40):
    tube('ring', [(c[0] + rad*math.cos(2*math.pi*i/n), c[1] + rad*math.sin(2*math.pi*i/n), c[2]) for i in range(n + 1)], th, m, 6)
def bez(p0, p1, p2, p3, n=40):
    return [p0*(1-t)**3 + p1*3*t*(1-t)**2 + p2*3*t*t*(1-t) + p3*t**3 for t in (i/n for i in range(n + 1))]
def commit(c, m, s=1.0):                                        # 그래프의 점(커밋)
    ball(c, 3.6*s, BARK); circle(c, 4.6*s, 0.6*s, m, 24); ball((c[0], c[1], c[2] + 4.4*s), 1.3*s, WHITE, 8)

# ═════ 본선: 곧게 오르는 줄기 ═════
def trunk_r(z): return 10.0 + 19.0*max(0.0, 1 - z/150)**1.6
lathe('trunk', (0, 0, 0), [(40, 0), (31, 5)] + [(trunk_r(z), z) for z in range(10, 161, 10)], BARK, 14, False)
for k, deg in enumerate((270, 342, 54, 126, 198)):             # 줄기를 타고 오르는 회로선
    tube('vein', [tuple(P(trunk_r(z) + 0.2, deg + 10*math.sin(z/18 + k), z)) for z in range(5, 161, 5)], 0.55, BLUE if k % 2 == 0 else PINK, 5)
for z in (36, 72, 108, 144): circle((0, 0, z), trunk_r(z) + 1.2, 0.7, WHITE)
for x, y in ((0, 0),):
    lathe('headbase', (0, 0, 160), [(7, 0), (12, 5), (12, 7)], STEEL, 14, False)
    ball((0, 0, 178), 8.0, WHITE, 20)
    circle((0, 0, 178), 13.0, 0.9, BLUE)
    tube('vring', [(13*math.cos(2*math.pi*i/40), 0, 178 + 13*math.sin(2*math.pi*i/40)) for i in range(41)], 0.9, PINK, 6)

# ═════ 가지 = 다리 ═════
def deck(pts, m, width=11.0):
    L, R_ = [], []
    for i, p in enumerate(pts):
        d = pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]; side = Vector((-d.y, d.x, 0)).normalized()*width/2
        L.append(p + side + Vector((0, 0, 5.0))); R_.append(p - side + Vector((0, 0, 5.0)))
    n = len(pts)
    obj('deck', [tuple(v) for v in L] + [tuple(v) for v in R_], [(i, i+1, n+i+1, n+i) for i in range(n - 1)], DECK)
    for side in (L, R_):
        tube('edge', [tuple(v + Vector((0, 0, 0.2))) for v in side], 0.3, m, 4)
        tube('rail', [tuple(v + Vector((0, 0, 3.0))) for v in side], 0.2, STEEL, 4)
        for v in side[2:-2:3]: tube('post', [tuple(v), tuple(v + Vector((0, 0, 3.0)))], 0.2, STEEL, 4)
def limb(pts, m, rad=4.6):
    tube('limb', [tuple(p) for p in pts], rad, BARK, 10)
    tube('limbneon', [tuple(p - Vector((0, 0, rad + 0.2))) for p in pts], 0.45, m, 5)
    deck(pts, m)

def merged(a0, z0, a1, z1, R, m):                              # 갈라졌다가 다시 본선에 합쳐진다
    pts = bez(P(trunk_r(z0) - 2, a0, z0), P(R*1.15, a0, z0 + 3), P(R*1.15, a1, z1 - 3), P(trunk_r(z1) - 2, a1, z1), 48)
    limb(pts, m)
    for k in (12, 24, 36): commit(tuple(pts[k] + Vector((0, 0, -1.0))), m, 0.9)
    for z, a in ((z0, a0), (z1, a1)): commit(tuple(P(trunk_r(z) + 2.5, a, z)), m, 1.15)
    return pts
M1 = merged(185, 14, 262, 62, 76, PINK)
M2 = merged(352, 30, 72, 92, 72, BLUE)
M3 = merged(108, 58, 196, 120, 64, PINK)
M4 = merged(292, 80, 372, 142, 54, BLUE)

# ═════ 증축 작업실 ═════
def workshop(c, s, m):
    c = Vector(c); m2 = PINK if m is BLUE else BLUE; s *= 1.55
    lathe('plat', (c.x, c.y, c.z - 2), [(9*s, 0), (13*s, 1.2), (13*s, 2.2)], STEEL, 8, False)
    circle((c.x, c.y, c.z + 0.4), 13.2*s, 0.45, m)
    z = c.z + 0.2; deg = r.uniform(0, 90)
    for k, (w, h) in enumerate(((13, 7), (10, 6), (7, 5))[:r.choice((2, 3, 3))]):
        w, h = w*s, h*s; off = Vector((r.uniform(-2, 2), r.uniform(-2, 2), 0))*(1 if k else 0)
        deg += r.uniform(18, 40); q = c + off
        rbox('mod', (q.x, q.y, z + h/2), (w, w*0.85, h), r.choice(BOX), deg)
        for side in range(4):
            a = math.radians(deg + 90*side); n = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-n.y, n.x, 0))
            half = w/2 if side % 2 == 0 else w*0.85/2
            for u in (-w*0.2, w*0.2):
                if r.random() < 0.75:
                    qq = q + n*(half + 0.1) + t*u
                    rbox('win', (qq.x, qq.y, z + h*0.52), (0.25, w*0.2, h*0.36), r.choice((m, m, m2, WHITE)), deg + 90*side)
        a0 = math.radians(deg); ux = Vector((math.cos(a0), math.sin(a0), 0))*w/2; uy = Vector((-math.sin(a0), math.cos(a0), 0))*w*0.425
        tube('roofline', [tuple(Vector((q.x, q.y, z + h)) + v) for v in (-ux-uy, ux-uy, ux+uy, -ux+uy, -ux-uy)], 0.3, m if k % 2 == 0 else m2, 4)
        z += h
    top = Vector((c.x, c.y, z))
    pick = r.randrange(3)
    if pick == 0:                                               # 작은 기중기
        tube('mast', [tuple(top), tuple(top + Vector((0, 0, 9*s)))], 0.5*s, STEEL, 6)
        tube('jib', [tuple(top + Vector((-3*s, 0, 9*s))), tuple(top + Vector((10*s, 0, 9*s)))], 0.4*s, STEEL, 6)
        tube('wire', [tuple(top + Vector((10*s, 0, 9*s))), tuple(top + Vector((10*s, 0, 1*s)))], 0.15, m, 4)
        rbox('load', tuple(top + Vector((10*s, 0, 0))), (2.4*s, 2.4*s, 2.4*s), r.choice(BOX), 20)
    elif pick == 1:                                             # 톱니바퀴(세로)
        tube('axle', [tuple(top), tuple(top + Vector((0, 0, 3*s)))], 0.6*s, STEEL, 6)
        cz = top.z + 7*s; R = 4.5*s
        tube('gear', [(c.x + R*math.cos(2*math.pi*i/32), c.y, cz + R*math.sin(2*math.pi*i/32)) for i in range(33)], 0.7*s, m2, 6)
        for i in range(8):
            a = 2*math.pi*i/8
            tube('tooth', [(c.x + R*math.cos(a), c.y, cz + R*math.sin(a)), (c.x + R*1.35*math.cos(a), c.y, cz + R*1.35*math.sin(a))], 0.6*s, m2, 5)
            if i % 2 == 0: tube('spoke', [(c.x, c.y, cz), (c.x + R*math.cos(a), c.y, cz + R*math.sin(a))], 0.3*s, STEEL, 4)
    else:                                                       # 안테나
        tube('ant', [tuple(top), tuple(top + Vector((0, 0, 10*s)))], 0.3*s, STEEL, 5)
        for k in range(3): circle(tuple(top + Vector((0, 0, 4*s + 2.6*s*k))), (2.8 - 0.7*k)*s, 0.3, m, 20)
        ball(tuple(top + Vector((0, 0, 10.6*s))), 0.9*s, WHITE, 8)

# 합쳐지는 가지 중간의 작업실
for pts, k, s, m in ((M1, 24, 1.15, PINK), (M2, 28, 1.05, BLUE), (M3, 24, 0.9, PINK), (M4, 20, 0.8, BLUE)):
    p = pts[k]; out = Vector((p.x, p.y, 0)).normalized(); q = p + out*(22*s) + Vector((0, 0, 5.0))
    tube('arm', [tuple(p), tuple(q - Vector((0, 0, 3.5)))], 2.6, BARK, 8)
    workshop(tuple(q), s, m)
# 갈라져 나간(아직 합쳐지지 않은) 가지: 끝이 작업실
for src, k, a, R, z, s, m in ((M1, 14, 222, 108, 46, 1.2, BLUE), (M2, 16, 18, 104, 66, 1.1, PINK), (M3, 18, 150, 100, 96, 1.0, BLUE),
                              (M2, 34, 52, 88, 112, 0.9, BLUE), (M1, 34, 312, 96, 74, 1.0, BLUE), (M3, 34, 158, 72, 140, 0.8, PINK), (M4, 30, 335, 80, 150, 0.8, PINK)):
    p0 = src[k]; end = P(R, a, z); mid = P(R*0.75, a, p0.z + 2)
    pts = bez(p0, p0.lerp(mid, 0.6), mid, end, 24)
    limb(pts, m, 3.2)
    commit(tuple(p0), m, 0.9); commit(tuple(pts[14]), m, 0.7)
    workshop(tuple(end + Vector((0, 0, 5.0))), s, m)
    foot = P(R, a, 0)
    if z < 80:                                                  # 낮은 작업실은 사다리 기둥으로 받친다
        tube('stilt', [tuple(foot), tuple(end - Vector((0, 0, 1)))], 2.6, STEEL, 8)
        for zz in range(8, int(z) - 4, 9): circle((foot.x, foot.y, zz), 3.3, 0.45, m, 16)

# 줄기에 덧붙여 지은 작업실
for deg, z, s, m in ((232, 36, 0.55, BLUE), (318, 100, 0.55, PINK), (45, 56, 0.6, PINK), (250, 122, 0.45, PINK), (140, 28, 0.6, BLUE)):
    q = P(trunk_r(z) + 12.0*s*1.2, deg, z)
    tube('bracket', [tuple(P(trunk_r(z) - 2, deg, z - 14)), tuple(q - Vector((0, 0, 1.5)))], 1.8, STEEL, 8)
    workshop(tuple(q), s, m)

# ═════ 광장: 바닥, 갈라지는 수로와 포크 풀 ═════
lathe('plaza', (0, 0, -1.6), [(142, 0), (139, 1.7)], PAVE, 80, False)
for rad, m in ((47, WHITE), (136, BLUE)): circle((0, 0, 0.3), rad, 0.45, m, 80)
def pool(c, rad, rim, water):
    lathe('pool', (c.x, c.y, 0), [(rad, 0), (rad - 0.6, 0.9)], STEEL, 32, False)
    obj('water', [(c.x + (rad - 1.6)*math.cos(2*math.pi*i/32), c.y + (rad - 1.6)*math.sin(2*math.pi*i/32), 1.0) for i in range(32)], [tuple(range(32))], water)
    circle((c.x, c.y, 1.2), rad - 1.0, 0.5, rim, 32)
for i, deg in enumerate((228, 312, 18, 90, 162)):
    m, w = (BLUE, POOLB) if i % 2 == 0 else (PINK, POOLP)
    a, fork = P(31, deg, 0.5), P(58, deg, 0.5)
    tube('root', [tuple(a), tuple(fork)], 1.1, m, 6); ball(tuple(fork), 2.2, WHITE, 10)
    for d, rad in ((-14, 12.0), (14, 9.0)):
        end = P(96, deg + d, 0.5)
        tube('branchroot', [tuple(p) for p in bez(fork, P(70, deg, 0.5), P(78, deg + d, 0.5), end, 20)], 0.8, m, 6)
        pool(P(96 + rad, deg + d), rad, m, w)

# ═════ 진입: 하나가 둘로 갈라졌다가 합쳐지는 문 ═════
box('road', (0, -172, -0.6), (18, 68, 1.2), DECK)
for sx, m in ((-1, BLUE), (1, PINK)):
    box('redge', (sx*9.2, -172, 0.3), (0.5, 68, 0.4), m)
    pts = bez(Vector((0, -150, 36)), Vector((sx*20, -150, 36)), Vector((sx*18, -150, 16)), Vector((sx*13, -150, 0)), 24)
    tube('gatearm', [tuple(p) for p in pts], 2.0, BARK, 10)
    tube('gateneon', [tuple(p + Vector((0, -2.2, 0))) for p in pts], 0.5, m, 5)
tube('gatestem', [(0, -150, 36), (0, -150, 48)], 2.0, BARK, 10); tube('stemneon', [(0, -152.2, 36), (0, -152.2, 48)], 0.5, WHITE, 5)
commit((0, -150, 36), WHITE); commit((0, -150, 50), WHITE, 0.9)

def lights():                                                   # 미리보기 조명(FBX에는 안 들어감)
    def lamp(pos, color, e):
        l = bpy.data.lights.new('lamp', 'POINT'); l.energy = e; l.color = color; l.shadow_soft_size = 8
        o = bpy.data.objects.new('lamp', l); bpy.context.scene.collection.objects.link(o); o.location = pos
    lamp((-110, -120, 90), (0.2, 0.5, 1.0), 120000); lamp((120, -80, 110), (1.0, 0.15, 0.6), 110000)
    lamp((0, -90, 200), (0.6, 0.7, 1.0), 90000); lamp((0, 110, 80), (0.3, 0.4, 1.0), 70000)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-270, -355, 255), (0, -10, 70), 45),
         ('gate', (-20.0, -415.0, 100.0), (0, 0, 88), 42)]
export_and_render('ForkPlaza', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#0B0D13', night=True, after_export=lights)
