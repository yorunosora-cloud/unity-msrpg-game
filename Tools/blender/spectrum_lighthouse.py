"""분광 분석의 등대 (아날리티카 연맹): 고딕 유리 등대 + 꼭대기 거대 프리즘 + 빛의 다리로 이어진 관측탑 다섯.
겉모습만 만든다(던전 내부는 입장 구조를 따로 설계). 실행: blender -b -P spectrum_lighthouse.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1860)

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
def veil(name, color, alpha, power=0.0, rough=0.1):
    m = glow(name, color, power); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Alpha'].default_value = alpha; b.inputs['Roughness'].default_value = rough
    return m
FRAME = mat('Silver', '#8A9098', 0.35, 0.8); STONE = mat('Stone', '#B9BEC6'); STONE2 = mat('StoneDark', '#8D939E'); GOLD = mat('Gold', '#C9A646', 0.3, 0.9)
WATER = mat('Water', '#1F3A5C', 0.05, 0.3)
GLASS = veil('Glass', '#CFE8F0', 0.32, 0.25); PRISM = veil('PrismGlass', '#E8F6FF', 0.42, 0.7)
MIST = veil('HallMist', '#B8C4CC', 0.14, 0.15, 1.0)
WHITE = glow('NeonWhite', '#F4FAFF', 5.0)
RAINBOW = [glow('NeonSpec%d' % i, c, 3.5) for i, c in enumerate(('#E0443C', '#F0C030', '#50B060', '#3E78D0', '#7A4EB0'))]
FAN = [veil('NeonFan%d' % i, c, 0.55, 2.0) for i, c in enumerate(('#E0443C', '#F0C030', '#50B060', '#3E78D0', '#7A4EB0'))]
STAINED = [veil('NeonPane%d' % i, c, 0.75, 0.9) for i, c in enumerate(('#7FC8E0', '#8AA8E8', '#A890D8', '#7FD0B8'))]
ELEMENTS = [('Li', '#E8485A'), ('Na', '#F5C542'), ('K', '#A070E0'), ('Cu', '#3FCFC0'), ('Cs', '#6FA8FF')]

def ngon(cx, cy, r, z, n=8, turn=math.pi/8):
    return [(cx + r*math.cos(turn + 2*math.pi*i/n), cy + r*math.sin(turn + 2*math.pi*i/n), z) for i in range(n)]
def prismoid(name, cx, cy, r0, r1, z0, z1, m, n=8, caps=False):
    v = ngon(cx, cy, r0, z0, n, math.pi/n) + ngon(cx, cy, r1, z1, n, math.pi/n)
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    if caps: f += [tuple(range(n))[::-1], tuple(range(n, 2*n))]
    return obj(name, v, f, m)
def loop(pts, th, m, seg=5): tube('loop', list(pts) + [pts[0]], th, m, seg)
def pinnacle(x, y, z, h, r, m=FRAME):
    lathe('pin', (x, y, z), [(r, 0), (r, h*0.3), (r*1.4, h*0.34), (r*0.7, h*0.4), (0.05, h)], m, 8, False)
    ball(x, y, z + h + r*0.4, r*0.5, GOLD)
def ball(x, y, z, r, m, seg=10):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/6) + 0.02, r - r*math.cos(math.pi*i/6)) for i in range(7)], m, seg)

def tier(cx, cy, r0, r1, z0, z1, n=8, windows=True):
    """유리 팔각 한 층: 은회색 골조, 면마다 첨두 아치창, 위에 테두리와 첨탑."""
    prismoid('glass', cx, cy, r0, r1, z0, z1, GLASS, n)
    a, b = ngon(cx, cy, r0, z0, n, math.pi/n), ngon(cx, cy, r1, z1, n, math.pi/n)
    for i in range(n):
        tube('rib', [a[i], b[i]], r0*0.055, FRAME, 6)
        if windows:
            p0, p1, q0, q1 = Vector(a[i]), Vector(a[(i + 1) % n]), Vector(b[i]), Vector(b[(i + 1) % n])
            def P(u, v):
                p = (p0.lerp(p1, u)).lerp(q0.lerp(q1, u), v)
                out = Vector((p.x - cx, p.y - cy, 0)).normalized()
                return tuple(p + out*0.18)
            arch = [(0.2, 0.1), (0.8, 0.1), (0.8, 0.62), (0.72, 0.74), (0.61, 0.82), (0.5, 0.9), (0.39, 0.82), (0.28, 0.74), (0.2, 0.62)]
            obj('pane', [P(u, v) for u, v in arch], [tuple(range(len(arch)))], STAINED[i % 4])
            loop([P(u, v) for u, v in arch], r0*0.022, FRAME, 4)
            tube('mull', [P(0.5, 0.1), P(0.5, 0.9)], r0*0.012, FRAME, 4)
            tube('tran', [P(0.2, 0.42), P(0.8, 0.42)], r0*0.012, FRAME, 4)
            tube('gable', [P(0.08, 0.74), P(0.5, 1.02), P(0.92, 0.74)], r0*0.018, GOLD, 4)
    loop(ngon(cx, cy, r0*1.04, z0 + 0.3, n, math.pi/n), r0*0.06, STONE)
    loop(ngon(cx, cy, r1*1.12, z1, n, math.pi/n), r1*0.08, FRAME)
    for x, y, z in ngon(cx, cy, r1*1.14, z1, n, math.pi/n): pinnacle(x, y, z, r1*0.75, r1*0.055)

# ═════ 중앙 등대 ═════
prismoid('plinth', 0, 0, 27, 26, 0, 2.0, STONE2, 8, True); prismoid('plinth2', 0, 0, 23, 22.5, 2.0, 3.6, STONE, 8, True)
for z0, z1, r0, r1 in ((3.6, 38, 18, 15.5), (38, 68, 14, 12), (68, 92, 10.8, 9.2)):
    tier(0, 0, r0, r1, z0, z1)
    prismoid('floor', 0, 0, r1*1.1, r1*1.1, z1 - 0.8, z1, STONE, 8, True)
tier(0, 0, 8.2, 8.2, 92, 104)                           # 등명기 방
prismoid('lroof', 0, 0, 9.6, 3.2, 104, 110, FRAME, 8, True)
ball(0, 0, 98, 3.6, WHITE, 16)
tube('shaft', [(0, 0, 4), (0, 0, 118)], 0.9, WHITE, 10)  # 탑 속을 올라가는 흰빛
for i in range(8):                                        # 공중 버팀벽
    a = math.pi/4*i                                       # 면 가운데 방향
    if i == 6: continue                                   # 정면은 문
    c, s = math.cos(a), math.sin(a)
    px, py = 31*c, 31*s
    prismoid('pier', px, py, 2.4, 1.8, 0, 26, STONE, 4, True)
    pinnacle(px, py, 26, 12, 1.1, STONE)
    for z0, z1, r in ((20, 36, 15.8), (25, 50, 13.6)):
        tube('fly', [((31 - (31 - r)*t)*c, (31 - (31 - r)*t)*s, z0 + (z1 - z0)*math.sin(t*math.pi/2)) for t in (j/10 for j in range(11))], 0.75, STONE, 6)

# ═════ 정문: 첨두 아치 현관 + 장미창 ═════
def pointed(cy, half, spring, rise, z0):
    pts = [(-half, cy, z0), (-half, cy, spring)]
    pts += [(-half + half*math.sin(math.pi/2*i/8)**1.0*1.0, cy, spring + rise*math.sin(math.pi/2*i/8)**0.8) for i in range(1, 9)]
    pts += [(-x, y, z) for x, y, z in pts[::-1][1:]]
    return pts
front = -18.6
for k, (half, rise) in enumerate(((8.6, 10.0), (7.2, 8.6), (5.8, 7.2))):
    tube('portal', pointed(front - 3.0 + k*1.1, half, 14.0, rise, 3.6), 0.75 - 0.1*k, STONE if k != 1 else GOLD, 8)
door = pointed(front - 0.6, 5.0, 14.0, 6.4, 3.6)
obj('door', door, [tuple(range(len(door)))], STAINED[1])
tube('dmid', [(0, front - 0.8, 3.6), (0, front - 0.8, 20.2)], 0.3, FRAME, 6)
obj('tympanum', [(-10.5, front - 2.2, 23.5), (10.5, front - 2.2, 23.5), (0, front - 2.2, 36)], [(0, 1, 2)], STONE)
tube('gab', [(-11, front - 2.6, 23.3), (0, front - 2.6, 36.8), (11, front - 2.6, 23.3)], 0.6, FRAME, 8)
pinnacle(0, front - 2.6, 36.8, 6, 0.6, GOLD)
for sx in (-1, 1):
    prismoid('ptower', sx*11.0, front - 2.0, 2.2, 1.9, 3.6, 26, STONE, 8, True); pinnacle(sx*11.0, front - 2.0, 26, 12, 1.6)
def wheel(cy, cz, r):
    ring = [(r*math.cos(2*math.pi*i/32), cy, cz + r*math.sin(2*math.pi*i/32)) for i in range(32)]
    loop(ring, 0.35, GOLD, 6)
    for i in range(12):
        a, b = 2*math.pi*i/12, 2*math.pi*(i + 1)/12
        obj('petal', [(0, cy + 0.1, cz), (r*math.cos(a), cy + 0.1, cz + r*math.sin(a)), (r*math.cos(b), cy + 0.1, cz + r*math.sin(b))], [(0, 1, 2)], RAINBOW[i % 5])
        tube('spoke', [(0, cy - 0.15, cz), (r*math.cos(a), cy - 0.15, cz + r*math.sin(a))], 0.14, FRAME, 4)
wheel(front - 2.7, 28.0, 3.6)

# ═════ 꼭대기: 거대 프리즘과 분해된 빛 ═════
PZ, L, S = 110.0, 13.0, 19.0                            # 받침 높이, 프리즘 반길이, 한 변
tri = [(-S/2, PZ + 7.0), (S/2, PZ + 7.0), (0, PZ + 7.0 + S*0.866)]
v = [(x, y, z) for y in (-L/2, L/2) for x, z in tri]
obj('prism', v, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], PRISM)
for a, b in ((0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3), (0, 3), (1, 4), (2, 5)): tube('edge', [v[a], v[b]], 0.45, GOLD, 8)
for sx in (-1, 1):
    for y in (-L/2, L/2):
        tube('cradle', [(sx*3.0, y*0.6, 108), (sx*8.5, y, PZ + 4), (sx*S/2, y, PZ + 7.0)], 0.6, FRAME, 8)
for i in range(4):
    a = math.pi/4 + math.pi/2*i; pinnacle(11.5*math.cos(a), 11.5*math.sin(a), 100, 26, 0.8)
ENTRY, EXIT = Vector((-2.0, 0, PZ + 14.0)), Vector((5.2, 0, PZ + 13.0))
def ribbon(name, p0, p1, w0, w1, m):
    d = (p1 - p0).normalized(); side = Vector((-d.z, 0, d.x))
    obj(name, [tuple(p0 + side*w0), tuple(p0 - side*w0), tuple(p1 - side*w1), tuple(p1 + side*w1)], [(0, 1, 2, 3)], m)
    obj(name + 'y', [tuple(p0 + Vector((0, w0, 0))), tuple(p0 - Vector((0, w0, 0))), tuple(p1 - Vector((0, w1, 0))), tuple(p1 + Vector((0, w1, 0)))], [(0, 1, 2, 3)], m)
tube('white_up', [(0, 0, 105), tuple(ENTRY)], 1.0, WHITE, 8)
tube('inside', [tuple(ENTRY), tuple(EXIT)], 0.7, WHITE, 8)
ENDX = 104.0
for i in range(5):                                        # 빨강이 가장 덜 꺾인다
    end = Vector((ENDX, 0, 122.0 - 15.0*i))
    ribbon('fan%d' % i, EXIT, end, 0.35, 5.2, FAN[i])
# 선 스펙트럼: 부채꼴 끝에 서는 세로 선
for i in range(5):
    base = 122.0 - 15.0*i
    for dx, th in ((random.uniform(0, 2), 0.8), (random.uniform(4, 6), 0.35), (random.uniform(8, 10), 0.5)):
        tube('line', [(ENDX + dx + i*1.2, 0, base - 13), (ENDX + dx + i*1.2, 0, base + 13)], th, RAINBOW[i], 8)

# ═════ 해자와 진입로 ═════
for r, z, m in ((48.0, 0.05, STONE2), (45.0, 0.12, WATER), (29.5, 0.2, STONE)):
    prismoid('moat', 0, 0, r, r, z - 0.04, z + 0.04, m, 32, True)
rbox = lambda c, s, m: box('b', c, s, m)
rbox((0, -68, 0.8), (13, 82, 1.0), STONE)                # 진입 다리와 길
for y in range(-106, -27, 7):
    for sx in (-1, 1):
        rbox((sx*6.6, y, 1.9), (0.8, 0.8, 1.4), STONE2); ball(sx*6.6, y, 3.2, 0.55, RAINBOW[(y//7) % 5])
    if y < -34:
        for sx in (-1, 1): tube('rail', [(sx*6.6, y, 2.4), (sx*6.6, y + 7, 2.4)], 0.2, FRAME, 6)
for i in range(3): rbox((0, -27.2 + 1.5*i, 1.6 + 0.7*i), (13, 1.6, 0.7), STONE)
for sx in (-1, 1):                                       # 입구 문기둥: 작은 프리즘을 얹은 첨탑
    prismoid('gate', sx*10, -108, 2.6, 2.1, 0, 16, STONE, 8, True)
    pinnacle(sx*10, -108, 16, 9, 1.8)
tube('gatearch', [(-10*math.cos(math.pi*i/16), -108, 14 + 9*math.sin(math.pi*i/16)**0.8) for i in range(17)], 0.6, FRAME, 8)
tube('gatearch2', [(-10*math.cos(math.pi*i/16), -108, 15.6 + 9.6*math.sin(math.pi*i/16)**0.8) for i in range(17)], 0.25, GOLD, 6)

# ═════ 관측탑 다섯과 빛의 다리(원소의 선 무늬) ═════
for k, (deg, (sym, color)) in enumerate(zip((205, 150, 90, 30, -25), ELEMENTS)):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    x, y, H = 76*c, 76*s, (34, 42, 50, 42, 34)[k]
    flame = glow('NeonEl' + sym, color, 4.0); light = veil('NeonBridge' + sym, color, 0.35, 1.0)
    prismoid('tbase', x, y, 9.5, 9.0, 0, 2.5, STONE2, 8, True)
    tier(x, y, 6.2, 4.8, 2.5, H)
    prismoid('tfloor', x, y, 5.4, 5.4, H - 0.6, H, STONE, 8, True)
    lathe('spire', (x, y, H), [(4.6, 0), (3.4, 3.0), (0.3, 10.0)], FRAME, 8, False)
    tri2 = [(-3.0, H + 11.5), (3.0, H + 11.5), (0, H + 16.7)]
    w = [(x + dx, y + dy, z) for dy in (-2.0, 2.0) for dx, z in tri2]
    obj('sprism', w, [(0, 1, 2), (5, 4, 3), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], PRISM)
    for i0, i1 in ((0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3), (0, 3), (1, 4), (2, 5)): tube('sedge', [w[i0], w[i1]], 0.18, GOLD, 6)
    ball(x, y, H + 10.6, 1.1, flame); ball(x, y, H*0.55, 1.6, flame)
    # 다리: 관측탑 중간층 -> 중앙 탑 둘레
    zb = H*0.62; p0, p1 = Vector(((76 - 5.4)*c, (76 - 5.4)*s, zb)), Vector((17.0*c, 17.0*s, zb))
    side = Vector((-s, c, 0))
    obj('bridge', [tuple(p0 + side*2.6), tuple(p0 - side*2.6), tuple(p1 - side*2.6), tuple(p1 + side*2.6)], [(0, 1, 2, 3)], light)
    for e in (-2.7, 2.7): tube('brail', [tuple(p0 + side*e), tuple(p1 + side*e)], 0.22, FRAME, 6)
    for t in sorted(random.uniform(0.05, 0.95) for _ in range(6)):       # 다리의 선 무늬
        q = p0.lerp(p1, t) + Vector((0, 0, 0.08)); tube('mark', [tuple(q + side*2.5), tuple(q - side*2.5)], random.choice((0.16, 0.34)), flame, 5)
    for e in (-4.2, 4.2):                                 # 다리 입구의 화덕과 불꽃
        bx, by = x - 10.2*c + side.x*e, y - 10.2*s + side.y*e
        prismoid('stand', bx, by, 0.9, 0.6, 0, zb, STONE, 8, True); prismoid('bowl', bx, by, 0.7, 1.4, zb, zb + 0.9, FRAME, 8, True)
        lathe('flame', (bx, by, zb + 0.9), [(1.0, 0), (0.55, 1.2), (0.05, 3.2)], flame, 8)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-165, -255, 150), (22, 0, 62), 44),
         ('gate', (-14.0, -168.0, 12.0), (20, 0, 70), 26)]
export_and_render('SpectrumLighthouse', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#5E6878', night='dusk')
