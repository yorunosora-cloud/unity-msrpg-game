"""시공간 왜곡 관측소 (아인슈타인 연방): 아래층은 반듯하고 올라갈수록 휘어지는 관측탑.
주랑 현관 -> 현관 홀 -> 탑 속 중앙 홀(중심 질량에 바닥이 휘는 혼천의). 꼭대기 = 일식 관측 돔.
바깥: 탑을 감는 나선 계단, 탑 쪽으로 점점 기우는 회랑, 휘어진 바닥 눈금, 빛의 고리와 개기일식(게임적 설정).
실행: blender -b -P spacetime_observatory.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(11)
STONE = mat('WhiteStone', '#D9D4C8'); SHADE = mat('StoneShade', '#A8A294'); INNER = mat('InnerStone', '#8F8798')
BRONZE = mat('BronzeDome', '#4A7A6A', 0.45, 0.5); BRASS = mat('Brass', '#B08D57', 0.3, 0.85); GOLD = mat('Gilt', '#E8BC55', 0.22, 0.95)
NAVY = mat('Navy', '#1F2A44', 0.5); DARK = mat('Void', '#05060C', 0.4); WOOD = mat('Wood', '#5A3E2B'); PAVE = mat('Pave', '#6E6F80')
BARK = mat('Bark', '#4A3A30'); WILLOW = mat('Willow', '#4E8A72')

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
STAR = glow('NeonStar', '#CFE4FF', 4.0); LAMP = glow('HallLight', '#FFD596', 5.0); WIN = glow('NeonWindow', '#FFCF80', 1.3)
CORONA = glow('NeonCorona', '#FFF0D0', 2.6); GRID = glow('NeonGrid', '#6FA8FF', 0.9)

def rbox(name, c, size, material, bevel=0.0, rz=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, material, bevel)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def ball(x, y, z, r, m, seg=10):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/7) + 0.02, r - r*math.cos(math.pi*i/7)) for i in range(8)], m, seg, False)
def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def circle(x, y, z, r, th, m, seg=48):
    tube('circle', [(x + r*math.cos(2*math.pi*i/seg), y + r*math.sin(2*math.pi*i/seg), z) for i in range(seg + 1)], th, m, 6)
def column(x, y, z, h, r, m=STONE):
    rbox('plinth', (x, y, z + r*0.35), (r*2.7, r*2.7, r*0.7), m)
    lathe('shaft', (x, y, z + r*0.7), [(r*1.2, 0), (r, r*0.5), (r*0.97, h*0.35), (r*0.82, h - r*2.4), (r*1.3, h - r*1.4)], m, 12)
    rbox('abacus', (x, y, z + h - r*0.35), (r*2.8, r*2.8, r*0.7), m)

# ═════ 휘어지는 탑의 좌표: 높이 올라갈수록 비틀리고, 옆으로 휘고, 띠가 출렁인다 ═════
TOP = 112.0
def bend(z):
    t = min(1.0, max(0.0, (z - 26.0)/(TOP - 26.0)))
    return t, 1.9*t*t, 17.0*t*math.sin(math.pi*t*1.25), 7.0*t*t, 4.5*t
def radius(z): return 24.0 - 10.5*bend(z)[0]
def P(a, z, r=None):
    t, twist, cx, cy, amp = bend(z)
    r = radius(z) if r is None else r
    return (cx + r*math.cos(a + twist), cy + r*math.sin(a + twist), z + amp*math.sin(2*a + 3*t))
def off(z, d): return radius(z) + d
FRONT = -math.pi/2
def in_door(a, z): return abs((a - FRONT + math.pi) % (2*math.pi) - math.pi) < 0.34 and z < 20.0

NA, NZ = 96, 112
def shell(name, d, m, smooth=True):
    v = [P(2*math.pi*i/NA, TOP*j/NZ, off(TOP*j/NZ, d)) for j in range(NZ + 1) for i in range(NA)]
    f = [(j*NA + i, j*NA + (i+1) % NA, (j+1)*NA + (i+1) % NA, (j+1)*NA + i) for j in range(NZ) for i in range(NA) if not in_door(2*math.pi*(i + 0.5)/NA, TOP*(j + 0.5)/NZ)]
    obj(name, v, f, m, smooth)
shell('tower', 0.0, STONE); shell('tower_in', -1.2, INNER)
# 세로 기둥 띠와 수평 코니스(세 층)
for k in range(12):
    a = 2*math.pi*(k + 0.5)/12
    pts = [P(a, z, off(z, 0.45)) for z in range(0, int(TOP) + 1, 2)]
    if in_door(a, 1): pts = pts[11:]
    tube('pilaster', pts, 0.75, SHADE, 8)
def band(z, d, th, m, skip_door=False):
    pts = [P(2*math.pi*i/96 + FRONT, z, off(z, d)) for i in range(97)]
    if skip_door and z < 21: pts = pts[6:-6]
    tube('band', pts, th, m, 8)
for z in (26.0, 54.0, 82.0, TOP):
    band(z, 0.6, 1.1, STONE); band(z + 1.5, 1.2, 0.5, GOLD); band(z - 1.5, 0.9, 0.35, BRASS)
band(2.0, 0.9, 1.4, SHADE, True); band(21.0, 0.5, 0.45, BRASS)
# 창문: 벽의 휨을 그대로 따라 일그러진다
def window(a, z, da, h):
    def arc(u, v):                                   # u:-1..1, v:0..1 (위는 둥근 아치)
        zz = z + h*v*(1.0 if v < 0.72 else 0.72/v + (v - 0.72)/v*math.sqrt(max(0.0, 1 - u*u)))
        return P(a + u*da, zz, off(zz, 0.25))
    edge = [arc(-1, i/8*0.72) for i in range(9)] + [arc(u/8, 1.0) for u in range(-7, 8)] + [arc(1, (8 - i)/8*0.72) for i in range(9)]
    obj('pane', edge, [tuple(range(len(edge)))], WIN if random.random() < 0.55 else NAVY)
    tube('frame', edge + edge[:1], 0.28, BRASS, 6)
    tube('mull', [arc(0, i/10) for i in range(11)], 0.11, BRASS, 4)
    tube('tran', [arc(u/4, 0.45) for u in range(-4, 5)], 0.11, BRASS, 4)
for floor_z, h in ((8.0, 11.0), (34.0, 12.0), (61.0, 12.0), (89.0, 13.0)):
    for k in range(12):
        a = 2*math.pi*k/12
        if in_door(a, floor_z): continue
        window(a, floor_z, 0.12, h)
# 탑을 감아 오르는 나선 계단
def stair_point(s, d):
    z = 2.0 + (TOP - 2.0)*s
    return P(FRONT + 0.6 + 2*math.pi*2.4*s, z, off(z, d))
N = 420
for i in range(N):
    s0, s1 = i/N, (i + 0.86)/N
    obj('step', [stair_point(s0, 0.3), stair_point(s0, 5.0), stair_point(s1, 5.0), stair_point(s1, 0.3)], [(0, 1, 2, 3)], STONE)
under = [Vector(stair_point(i/N, 5.0)) - Vector((0, 0, 0.6)) for i in range(N + 1)]
tube('stringer', [tuple(p) for p in under], 0.45, SHADE, 6)
rail = [tuple(Vector(stair_point(i/N, 4.9)) + Vector((0, 0, 3.0))) for i in range(N + 1)]
tube('handrail', rail, 0.22, GOLD, 6)
for i in range(0, N + 1, 6):
    tube('baluster', [stair_point(i/N, 4.9), rail[i]], 0.14, BRASS, 4)
    if i % 24 == 0: ball(rail[i][0], rail[i][1], rail[i][2] + 0.6, 0.55, LAMP)

# ═════ 꼭대기: 일식 관측 돔과 굴절 망원경 ═════
t, twist, cx, cy, amp = bend(TOP)
lathe('deck', (cx, cy, TOP + amp - 1.0), [(radius(TOP) + 1.0, 0), (radius(TOP) + 4.5, 2.6), (radius(TOP) + 4.5, 3.6)], STONE, 48, False)
DZ = TOP + amp + 2.6
circle(cx, cy, DZ + 3.2, radius(TOP) + 4.2, 0.4, GOLD)
for i in range(20):
    a = 2*math.pi*i/20; rr = radius(TOP) + 4.2
    tube('dpost', [(cx + rr*math.cos(a), cy + rr*math.sin(a), DZ + 1.0), (cx + rr*math.cos(a), cy + rr*math.sin(a), DZ + 3.2)], 0.25, BRASS, 5)
RD = 13.5
for i in range(16):
    a = 2*math.pi*(i + 0.5)/16; column(cx + 12.6*math.cos(a), cy + 12.6*math.sin(a), DZ + 1.0, 7.0, 0.55)
lathe('drum', (cx, cy, DZ + 1.0), [(11.0, 0), (11.0, 7.0)], NAVY, 32)
lathe('drum_cornice', (cx, cy, DZ + 8.0), [(RD + 0.6, 0), (RD + 1.2, 0.8), (RD - 0.2, 1.6)], STONE, 48, False)
ZD = DZ + 9.6
NU, NV, slit = 48, 14, math.radians(14)
def dp(u, v, r=RD):
    a = FRONT + slit + (2*math.pi - 2*slit)*u; e = math.pi/2*v*0.97
    return (cx + r*math.cos(e)*math.cos(a), cy + r*math.cos(e)*math.sin(a), ZD + r*math.sin(e))
obj('dome', [dp(i/NU, j/NV) for j in range(NV+1) for i in range(NU+1)], [(j*(NU+1)+i, j*(NU+1)+i+1, (j+1)*(NU+1)+i+1, (j+1)*(NU+1)+i) for j in range(NV) for i in range(NU)], BRONZE, True)
for k in range(13): tube('drib', [dp(k/12, j/NV, RD + 0.15) for j in range(NV+1)], 0.42 if k in (0, 12) else 0.22, GOLD, 6)
c = mark()                                            # 굴절 망원경(+Z 축으로 만든 뒤 앞으로 기울인다)
lathe('scope', (0, 0, -6), [(2.0, 0), (2.0, 8), (2.6, 8.2), (2.6, 23), (3.1, 23.2), (3.1, 26)], BRASS, 24)
for h in (-6, 2.2, 8, 17, 20):
    circle(0, 0, h, 2.75 if h > 2.2 else 2.15, 0.3, NAVY)
lathe('lens', (0, 0, 20), [(2.9, 0), (0.1, 0.5)], STAR, 24)
transform(c, Matrix.Translation((cx, cy, ZD + 4.0)) @ Matrix.Rotation(math.radians(44), 4, 'X'))
tube('spire', [(cx, cy, ZD + RD), (cx, cy, ZD + RD + 8)], 0.3, GOLD, 6); ball(cx, cy, ZD + RD + 8.6, 0.9, GOLD)

# ═════ 하늘: 개기일식과 휘어진 별빛 ═════
EX, EY, EZ = cx + 34.0, cy + 40.0, ZD + 24.0
ball(EX, EY, EZ, 11.0, DARK, 32)
def ring_xz(x, y, z, r, a0, a1, th, m, n=64):
    tube('lens_ring', [(x + r*math.cos(a0 + (a1 - a0)*i/n), y, z + r*math.sin(a0 + (a1 - a0)*i/n)) for i in range(n + 1)], th, m, 6)
ring_xz(EX, EY - 1.0, EZ, 11.4, 0, 2*math.pi, 0.45, CORONA, 96)
for i in range(44):
    a = 2*math.pi*i/44 + random.uniform(-0.05, 0.05); L = 11.8 + random.uniform(1.5, 7.0)
    tube('ray', [(EX + 11.6*math.cos(a), EY, EZ + 11.6*math.sin(a)), (EX + L*math.cos(a + 0.05), EY, EZ + L*math.sin(a + 0.05))], 0.14, CORONA, 4)
for a0, r in ((0.5, 27.0), (math.pi + 0.3, 30.0)):     # 돔 둘레에 휘어 늘어난 별빛
    ring_xz(cx, cy + 6, ZD + 8, r, a0, a0 + 1.9, 0.28, STAR)
    ring_xz(cx, cy + 6, ZD + 8, r + 3.0, a0 + 0.35, a0 + 1.45, 0.14, STAR)
for i in range(170):
    ball(random.uniform(-190, 190), random.uniform(60, 150), random.uniform(60, 210), random.uniform(0.25, 0.7), STAR, 6)

# ═════ 현관 건물: 반듯한 아래층 ═════
def wall(x0, x1, y0, y1, z0, z1, m=STONE): rbox('wall', ((x0 + x1)/2, (y0 + y1)/2, (z0 + z1)/2), (x1 - x0, y1 - y0, z1 - z0), m, 0.05)
HY0, HY1 = -58.0, -23.0
rbox('h_floor', (0, (HY0 + HY1)/2, 1.0), (36, HY1 - HY0, 2.0), SHADE, 0.1)
for ix in range(8):
    for iy in range(8): rbox('tile', (-14 + 4*ix, -56 + 4*iy, 2.05), (3.9, 3.9, 0.1), STONE if (ix + iy) % 2 else NAVY)
rbox('carpet', (0, -40, 2.14), (4.0, 36, 0.08), NAVY);
for x in (-2.2, 2.2): rbox('carpet_edge', (x, -40, 2.2), (0.35, 36, 0.06), GOLD)
for sx in (-1, 1):
    wall(*sorted((sx*16.5, sx*18.0)), HY0, HY1, 2.0, 22.0)
    wall(*sorted((sx*6.5, sx*16.5)), HY0, HY0 + 1.4, 2.0, 22.0)
    for y in (-52, -44, -36, -28):
        column(sx*11.0, y, 2.0, 17.0, 0.85)
        ball(sx*14.6, y + 4, 11.0, 0.6, LAMP)
        # 로런츠의 서재: 벽의 시계와 자
        ball(sx*16.2, y, 13.0, 0.2, GOLD)
        for r, th, m in ((2.0, 0.22, BRASS), (1.7, 0.1, NAVY)):
            tube('clock', [(sx*16.3, y + r*math.cos(2*math.pi*i/24), 13.0 + r*math.sin(2*math.pi*i/24)) for i in range(25)], th, m, 6)
        tube('hand', [(sx*16.2, y, 13.0), (sx*16.2, y + 0.9, 14.0)], 0.1, DARK, 4); tube('hand2', [(sx*16.2, y, 13.0), (sx*16.2, y - 0.4, 14.5)], 0.08, DARK, 4)
        rbox('shelf', (sx*15.8, y, 5.2), (1.2, 5.6, 6.0), WOOD, 0.1)
        for k in range(12): rbox('book', (sx*15.0, y - 2.4 + 0.44*k, 4.2 + 2.6*(k % 2)), (0.3, 0.34, 1.6), (NAVY, BRONZE, BRASS)[k % 3])
    rbox('beam', (sx*11.0, (HY0 + HY1)/2, 19.6), (2.0, HY1 - HY0, 1.0), GOLD, 0.05)
wall(-6.5, 6.5, HY0, HY0 + 1.4, 17.0, 22.0)
rbox('h_roof', (0, (HY0 + HY1)/2, 22.4), (38, HY1 - HY0, 0.8), STONE, 0.15)
for y in (-50, -40, -30):
    for x in (-6.0, 6.0): ball(x, y, 17.0, 0.8, LAMP); tube('chain', [(x, y, 17.8), (x, y, 22)], 0.08, BRASS, 4); circle(x, y, 17.0, 1.3, 0.12, GOLD, 20)
def arch(y, r, spring, z0, th, m): tube('arch', [(-r, y, z0)] + [(-r*math.cos(math.pi*i/24), y, spring + r*math.sin(math.pi*i/24)) for i in range(25)] + [(r, y, z0)], th, m, 8)
arch(HY0 - 0.2, 6.5, 12.0, 2.0, 0.8, STONE); arch(HY0 - 0.5, 7.6, 12.0, 2.0, 0.3, GOLD)
# 주랑 현관
rbox('porch', (0, -63, 1.0), (50, 10, 2.0), SHADE, 0.15)
for x in (-21, -15, -9, 9, 15, 21): column(x, -65, 2.0, 20.0, 1.2)
rbox('entab', (0, -63, 22.8), (48, 9, 1.6), STONE, 0.1); rbox('entab_g', (0, -63, 23.9), (49, 9.6, 0.5), GOLD, 0.05)
obj('pediment', [(-24, -67.5, 24.2), (24, -67.5, 24.2), (0, -67.5, 34.0), (-24, -58, 24.2), (24, -58, 24.2), (0, -58, 34.0)],
    [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4)], STONE)
tube('ped_edge', [(-24.4, -67.8, 24.2), (0, -67.8, 34.4), (24.4, -67.8, 24.2)], 0.6, GOLD, 6)
for i in range(6): rbox('pstep', (0, -71.6 + 0.65*i, 0.17*(i + 1)), (44, 0.75, 0.34*(i + 1)), STONE)

# ═════ 탑 속 중앙 홀: 질량 주위로 휘는 바닥과 혼천의 ═════
def funnel(r):                                        # 바닥 높이: 중심으로 갈수록 꺼진다
    return 2.1 - 1.7*max(0.0, 1 - r/14.0)**1.6
lathe('r_floor', (0, 0, 0), [(23.5, 0), (23.5, 0.2)], DARK, 64, False)
radii = [2.0 + 21.0*i/28 for i in range(29)]
fv = [(r*math.cos(2*math.pi*i/64), r*math.sin(2*math.pi*i/64), funnel(r)) for r in radii for i in range(64)]
obj('funnel', fv, [(j*64+i, j*64+(i+1) % 64, (j+1)*64+(i+1) % 64, (j+1)*64+i) for j in range(28) for i in range(64)], NAVY, True)
for r in radii[::3]: circle(0, 0, funnel(r) + 0.08, r, 0.07, GRID, 64)
for i in range(24):
    a = 2*math.pi*i/24
    tube('grid', [(r*math.cos(a), r*math.sin(a), funnel(r) + 0.08) for r in radii], 0.05, GRID, 4)
rbox('bridge', (0, -15.0, 2.35), (4.6, 17.0, 0.35), STONE, 0.05)
for x in (-2.4, 2.4):
    tube('brail', [(x, -23.0, 4.2), (x, -7.0, 4.2)], 0.14, GOLD, 5)
    for y in range(-23, -6, 4): tube('bpost', [(x, y, 2.4), (x, y, 4.2)], 0.12, BRASS, 4); ball(x, y, 4.5, 0.25, LAMP)
ball(0, 0, 8.0, 3.6, DARK, 32)
for r, rx, ry, m in ((5.6, 0.35, 0.0, GOLD), (7.6, -0.6, 0.35, BRASS), (9.8, 0.25, -0.7, BRONZE), (11.8, 1.45, 0.2, GOLD)):
    b = mark(); circle(0, 0, 0, r, 0.28, m, 96); ball(r*math.cos(r), r*math.sin(r), 0, 0.55 + r*0.05, m, 16)
    transform(b, Matrix.Translation((0, 0, 11.0)) @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(ry, 4, 'Y'))
for i in range(12):                                   # 홀 벽의 등
    a = 2*math.pi*(i + 0.5)/12
    if in_door(a, 8): continue
    ball(21.4*math.cos(a), 21.4*math.sin(a), 10.0, 0.75, LAMP); circle(21.4*math.cos(a), 21.4*math.sin(a), 10.0, 1.2, 0.1, GOLD, 20)
    ball(20.0*math.cos(a), 20.0*math.sin(a), 24.0, 0.55, STAR)
for z, r in ((19.0, 21.0), (40.0, 18.0), (62.0, 15.0)):   # 위를 올려다보면 비틀려 올라가는 고리
    tube('inner_ring', [P(2*math.pi*i/96, z, off(z, -2.4)) for i in range(97)], 0.5, GOLD, 8)
    for i in range(10):
        p = P(2*math.pi*i/10, z - 1.2, off(z, -2.6)); ball(p[0], p[1], p[2], 0.6, LAMP)

# ═════ 바깥: 탑 쪽으로 점점 끌려 휘는 회랑, 휘어진 바닥 눈금, 버드나무 ═════
for sx in (-1, 1):
    base = []
    for i in range(15):
        t = i/14
        a = math.radians(-78 + 160*t)
        x, y = sx*(58 - 14*t*t)*math.cos(a)*1.02 + sx*6, -4 + 54*math.sin(a)
        lean = 0.34*t; h = 13.0 + 10.0*t*t
        d = Vector((-x, -y, 0)).normalized()
        col = [(x + d.x*lean*h*(k/8)**2, y + d.y*lean*h*(k/8)**2, h*k/8) for k in range(9)]
        tube('lean_col', col, 1.0, STONE, 10); rbox('col_base', (x, y, 0.6), (2.8, 2.8, 1.2), SHADE, 0.15)
        ball(col[-1][0], col[-1][1], col[-1][2] + 0.4, 1.3, GOLD)
        base.append(Vector(col[-1]))
    for p, q in zip(base, base[1:]):
        m = (p + q)/2 + Vector((0, 0, 4.5))
        pts = [tuple(p.lerp(m, k/6).lerp(m.lerp(q, k/6), k/6)) for k in range(7)]
        tube('lean_arch', pts, 0.55, STONE, 8); tube('lean_gold', [(x, y, z + 0.9) for x, y, z in pts], 0.2, GOLD, 5)
# 휘어진 바닥 눈금
lathe('plaza', (0, -4, 0.0), [(84, 0), (84, 0.25)], PAVE, 96, False)
def warped(r, a):
    a2 = a + 0.9*max(0.0, 1 - (r - 24)/60)**2
    return (r*math.cos(a2), -4 + r*math.sin(a2), 0.36)
for i in range(32):
    a = 2*math.pi*i/32
    pts = [warped(27 + 57*k/24, a) for k in range(25)]
    pts = [p for p in pts if not (abs(p[0]) < 26 and -74 < p[1] < -18)]
    if len(pts) > 1: tube('gline', pts, 0.14, BRASS, 4)
for r in (30, 36, 44, 55, 68, 82):
    seg = []
    for i in range(129):
        p = warped(r, 2*math.pi*i/128)
        if abs(p[0]) < 26 and -74 < p[1] < -18:
            if len(seg) > 1: tube('gring', seg, 0.14, BRASS, 4)
            seg = []
        else: seg.append(p)
    if len(seg) > 1: tube('gring', seg, 0.14, BRASS, 4)
def willow(x, y):
    d = Vector((-x, -y, 0)).normalized()
    trunk = [(x + d.x*3.2*(k/6)**2, y + d.y*3.2*(k/6)**2, 9.0*k/6) for k in range(7)]
    tube('wtrunk', trunk, 0.8, BARK, 8)
    top = Vector(trunk[-1])
    for i in range(22):
        a = 2*math.pi*i/22; r = random.uniform(2.5, 5.0)
        out = Vector((r*math.cos(a), r*math.sin(a), 0))
        pts = [tuple(top + out*s + d*(4.5*s*s) + Vector((0, 0, 3.0*math.sin(math.pi*s*0.75) - 6.5*s*s*s))) for s in [k/8 for k in range(9)]]
        tube('wbranch', pts, 0.16, WILLOW, 4)
        for p in pts[3::2]: ball(p[0], p[1], p[2] - 0.3, 0.45, WILLOW, 6)
for x, y in ((-44, -62), (44, -62), (-78, -26), (78, -26), (-74, 40), (74, 40), (-34, 62), (36, 64)): willow(x, y)
for x in (-12, 12):
    for y in (-78, -90, -102):
        tube('lpost', [(x, y, 0), (x, y, 6)], 0.25, NAVY, 6); ball(x, y, 6.5, 0.7, LAMP); circle(x, y, 6.5, 1.1, 0.1, GOLD, 16)
rbox('approach', (0, -88, 0.15), (16, 36, 0.3), PAVE)
for x in (-8.0, 8.0): rbox('approach_edge', (x, -88, 0.35), (0.6, 36, 0.2), BRASS)

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('SpacetimeObservatory', args[0], args[1], [
    ('quarter', (210, -330, 150), (6, 0, 66)),
    ('front', (26, -190, 14), (6, 0, 70), 30),
    ('entrance', (0.0, -55.5, 9.0), (0, 0, 10), 22),
    ('inside', (-7.0, -19.0, 6.0), (3, 8, 22), 17)], lens=55, ground='#3E4658', night='dusk')
