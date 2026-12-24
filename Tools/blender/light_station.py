"""빛의 속도 기차역: 지금은 쓰지 않는 계몽주의 양식의 옛 역 (맥스웰 공국).
정문 주랑 -> 대합실 -> 승강장 -> 건널목 -> 섬 승강장 -> 멈춘 열차(한 편성). 선로는 정문 벽과 나란하다(좌우). 위는 반원 철골 지붕(유리 일부 깨짐).
서쪽 = 코일이 감긴 발전소(패러데이), 뒤 = 갈라지는 선로(맥스웰), 동쪽 = 불꽃 간격 신호탑과 수신 고리(헤르츠).
실행: blender -b -P light_station.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(7)
BRICK = mat('FadedBrick', '#9A6A55'); STONE = mat('OldStone', '#D9D2C0'); SHADE = mat('StoneShade', '#A9A292')
RUST = mat('RustIron', '#7A4A34', 0.7, 0.5); IRON = mat('DarkIron', '#3A3E45', 0.55, 0.7); BRONZE = mat('BronzeRoof', '#4A7A6A', 0.55, 0.4)
COPPER = mat('Copper', '#B06A3C', 0.35, 0.85); BRASS = mat('Brass', '#B08D57', 0.3, 0.85); WOOD = mat('OldWood', '#6B4A2F')
GLASS = mat('Glass', '#3A4C5C', 0.15, 0.3); DARK = mat('Dark', '#23262C'); MOSS = mat('Moss', '#5E7A3E'); GRAVEL = mat('Gravel', '#8E877A')
ROSE = mat('ElecRose', '#8E5BD6', 0.5); PANE = mat('CrystalGlass', '#CDEBF2', 0.05)
PANE.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.16

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
LIGHT = glow('NeonLight', '#BFE8FF', 3.0); LAMP = glow('HallLight', '#FFDFA0', 5.0)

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

def window(x, y, z, w, h, rz=0.0):
    """아치창. (x,y,z) = 벽면 위의 창 아래 중심."""
    b = mark()
    r = w/2
    pts = [(-r, 0, 0), (r, 0, 0)] + [(r*math.cos(math.pi*i/10), 0, h - r + r*math.sin(math.pi*i/10)) for i in range(11)]
    obj('pane', [(a, -0.06, c) for a, _, c in pts], [tuple(range(len(pts)))], GLASS)
    tube('wframe', [(a, -0.2, c) for a, _, c in pts + pts[:1]], 0.22, STONE, 6)
    rbox('mull', (0, -0.12, h/2), (0.1, 0.1, h - 0.3), IRON)
    for k in (0.3, 0.6): rbox('tran', (0, -0.12, h*k), (w, 0.1, 0.1), IRON)
    rbox('sill', (0, -0.3, -0.2), (w + 0.9, 0.7, 0.35), STONE)
    transform(b, Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z'))

def arch_pts(cx, y, z0, spring, r, n=28):
    return [(cx - r, y, z0)] + [(cx - r*math.cos(math.pi*i/n), y, spring + r*math.sin(math.pi*i/n)) for i in range(n + 1)] + [(cx + r, y, z0)]

# ═════ 땅과 선로 ═════
# 선로 쪽은 y축 방향으로 만든 뒤 90° 돌린다: (x, y) -> (y - 74, 44 - x). 지역 x=+32 가 정문 쪽.
TURN = Matrix.Translation((-74, 44, 0)) @ Matrix.Rotation(-math.pi/2, 4, 'Z')
track_start = mark()
rbox('ballast', (0, 74, 0.15), (76, 352, 0.3), GRAVEL)
def rail_path(pts, gauge=2.4):
    for side in (-gauge/2, gauge/2):
        shifted = []
        for i, p in enumerate(pts):
            a = Vector(pts[max(0, i - 1)]); b = Vector(pts[min(len(pts) - 1, i + 1)]); d = (b - a).normalized()
            shifted.append(tuple(Vector(p) + Vector((-d.y, d.x, 0))*side))
        tube('rail', shifted, 0.18, RUST, 4)
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b); d = b - a; n = max(1, int(d.length/1.8))
        for k in range(n):
            p = a + d*((k + 0.5)/n)
            rbox('sleeper', (p.x, p.y, 0.4), (gauge + 1.4, 0.6, 0.22), WOOD, 0.0, math.atan2(d.y, d.x) - math.pi/2)
for x in (-18.0, 18.0): rail_path([(x, -100, 0.6), (x, 250, 0.6)])
rail_path([(0, -100, 0.6), (0, 250, 0.6)])
for sx in (-1, 1):                                   # 갈라지는 선로(전환기)
    rail_path([(0, 160, 0.66)] + [(sx*30*(0.5 - 0.5*math.cos(math.pi*i/12)), 160 + 6*i, 0.66) for i in range(1, 13)] + [(sx*30, 250, 0.66)])
    rbox('switch_base', (sx*4, 162, 0.8), (1.4, 1.4, 1.0), IRON)
    tube('lever', [(sx*4, 162, 1.2), (sx*5.2, 161, 3.4)], 0.18, RUST, 6); ball(sx*5.2, 161, 3.5, 0.45, BRONZE)

# ═════ 멈춘 열차: 기관차 + 탄수차 + 객차 3량 (한 편성) ═════
# 앞이 -Y 인 좌표(바퀴 바닥 z=2.3)로 만든 뒤 1.35배로 가운데 선로에 올린다
train = mark()
def cyl_y(y0, y1, z, r, m, seg=24, x=0.0):
    c = mark(); lathe('cyl', (0, 0, 0), [(r, 0), (r, y1 - y0)], m, seg)
    transform(c, Matrix.Translation((x, y0, z)) @ Matrix.Rotation(-math.pi/2, 4, 'X'))
def wheel(x, y, r, spokes=10):
    c = mark()
    circle(0, 0, 0, r, 0.2, IRON, 24); circle(0, 0, 0, r*0.82, 0.08, RUST, 24)
    circle(0, 0, 0, r*0.24, 0.18, BRASS, 12)
    for i in range(spokes):
        a = 2*math.pi*i/spokes; tube('spoke', [(0, 0, 0), (r*math.cos(a), r*math.sin(a), 0)], 0.08, RUST, 4)
    transform(c, Matrix.Translation((x, y, 2.3 + r)) @ Matrix.Rotation(math.pi/2, 4, 'Y'))
def rivets(x, y0, y1, z, step=0.7):
    for i in range(int((y1 - y0)/step) + 1): ball(x, y0 + i*step, z, 0.09, BRASS, 6)
def coupler(y):                                      # y ~ y+1: 연결기와 완충기, 연결 통로
    tube('drawbar', [(0, y - 0.3, 3.5), (0, y + 1.3, 3.5)], 0.22, IRON, 8)
    ball(0, y + 0.5, 3.5, 0.4, RUST, 8)
    for x in (-1.35, 1.35):
        cyl_y(y, y + 0.45, 3.6, 0.16, IRON, 8, x); cyl_y(y + 0.4, y + 0.6, 3.6, 0.42, IRON, 12, x); cyl_y(y + 0.55, y + 1.0, 3.6, 0.16, IRON, 8, x)
    tube('chain', [(0.5, y, 3.6), (0.2, y + 0.5, 3.0), (-0.3, y + 1.0, 3.6)], 0.07, IRON, 4)
def bellows(y):
    for k in range(6):
        d = 0.0 if k % 2 else 0.14
        rbox('bellows', (0, y + 0.08 + 0.17*k, 5.8), (2.2 + d, 0.13, 3.2 + d), DARK, 0.05)
def bogie(y):
    for x in (-1.55, 1.55):
        rbox('bogie_side', (x*1.1, y, 3.05), (0.25, 4.4, 0.45), IRON, 0.08)
        for d in (-1.35, 1.35):
            wheel(x, y + d, 0.75, 8); rbox('axlebox', (x*1.18, y + d, 3.05), (0.22, 0.6, 0.6), RUST, 0.06)
        for k in range(3): tube('leaf', [(x*1.18, y - 0.8 + 0.15*k, 3.45 - 0.1*k), (x*1.18, y, 3.65 - 0.1*k), (x*1.18, y + 0.8 - 0.15*k, 3.45 - 0.1*k)], 0.06, IRON, 4)
    for d in (-1.35, 1.35): tube('axle', [(-1.55, y + d, 3.05), (1.55, y + d, 3.05)], 0.14, IRON, 6)
    rbox('bolster', (0, y, 3.55), (2.8, 0.9, 0.4), IRON)

# ── 기관차 (-9.8 ~ 7) ──
cyl_y(-8.0, 3.0, 5.4, 1.9, IRON)                     # 보일러
for y in (-6.8, -3.8, -0.8, 2.0):
    cyl_y(y, y + 0.3, 5.4, 1.99, BRASS)
    for i in range(14):
        a = math.pi*(i - 2)/10; ball(1.98*math.cos(a), y - 0.2, 5.4 + 1.98*math.sin(a), 0.08, BRASS, 6)
cyl_y(-8.7, -8.0, 5.4, 1.75, DARK); circle(0, -8.72, 5.4, 0.01, 0.01, BRASS, 8)
c = mark(); circle(0, 0, 0, 1.3, 0.1, BRASS, 32); transform(c, Matrix.Translation((0, -8.75, 5.4)) @ Matrix.Rotation(math.pi/2, 4, 'X'))
for dz in (-0.55, 0.55): rbox('hinge', (-0.35, -8.78, 5.4 + dz), (1.9, 0.1, 0.16), BRASS)
ball(0, -8.95, 5.4, 0.3, BRASS)
lathe('chimney', (0, -6.6, 7.0), [(0.75, 0), (0.55, 0.4), (0.55, 1.8), (1.05, 2.8), (1.1, 3.0), (0.85, 3.3)], DARK, 20)
circle(0, -6.6, 9.85, 1.1, 0.1, BRASS, 24)
for y in (-3.0, 0.4):
    lathe('steam_dome', (0, y, 7.0), [(1.0, 0), (0.85, 0.2), (0.85, 0.8), (0.55, 1.35), (0.12, 1.6)], BRASS, 20)
tube('whistle', [(0.5, 1.6, 7.1), (0.5, 1.6, 8.5)], 0.1, BRASS, 8); ball(0.5, 1.6, 8.6, 0.18, BRASS)
for x in (-0.55, 0.55): tube('yoke', [(x, -4.8, 7.1), (x, -4.8, 8.3)], 0.09, IRON, 6)
lathe('bell', (0, -4.8, 7.55), [(0.55, 0), (0.4, 0.25), (0.33, 0.65), (0.1, 0.8)], BRASS, 16)
rbox('lamp_box', (0, -8.4, 7.5), (1.3, 0.9, 1.2), DARK, 0.1); ball(0, -8.95, 7.5, 0.45, LAMP)
rbox('lamp_cap', (0, -8.4, 8.2), (1.5, 1.1, 0.15), BRASS)
for x in (-2.25, 2.25):
    tube('handrail', [(x, -8.0, 6.2), (x, 2.8, 6.2)], 0.07, BRASS, 6)
    for y in range(-7, 3, 2): tube('stanchion', [(x*0.83, y, 6.0), (x, y, 6.2)], 0.06, BRASS, 4)
    rbox('running_board', (x*0.98, -2.6, 4.55), (0.9, 10.8, 0.15), IRON, 0.03)
    rivets(x*1.17, -7.8, 2.6, 4.55)
rbox('cab', (0, 5.0, 6.3), (4.6, 4.0, 4.6), BRICK, 0.15)
rbox('cab_roof', (0, 5.3, 8.75), (5.4, 5.0, 0.35), BRONZE, 0.15); rbox('cab_roof2', (0, 5.3, 9.05), (4.0, 5.0, 0.3), BRONZE, 0.15)
for x in (-2.33, 2.33):
    for y in (4.1, 5.9):
        rbox('cab_win', (x, y, 7.2), (0.08, 1.3, 1.7), GLASS)
        for dz in (-0.9, 0.9): rbox('cab_frame', (x*1.02, y, 7.2 + dz), (0.1, 1.5, 0.12), BRASS)
        for dy in (-0.7, 0.7): rbox('cab_frame', (x*1.02, y + dy, 7.2), (0.1, 0.12, 1.9), BRASS)
    for z in (4.3, 5.9): rbox('cab_band', (x*1.01, 5.0, z), (0.08, 4.0, 0.14), BRASS)
    tube('grab', [(x*1.08, 6.9, 3.6), (x*1.08, 6.9, 6.8)], 0.07, BRASS, 6)
    for z in (2.9, 3.6): rbox('step', (x*1.05, 6.4, z), (0.6, 1.1, 0.12), IRON)
for x in (-1.2, 1.2): rbox('cab_front_win', (x, 2.98, 7.6), (1.2, 0.08, 1.1), GLASS)
rbox('frame', (0, -1.0, 3.9), (3.4, 16.0, 0.9), IRON, 0.1)
for x in (-1.9, 1.9):
    for y, r in ((-6.0, 0.85), (-3.9, 0.85)): wheel(x, y, r, 10)
    for y in (-1.0, 2.0, 5.0):
        wheel(x, y, 1.4, 16)
        rbox('counter', (x*1.03, y, 2.95), (0.12, 1.3, 0.45), IRON, 0.15)
        ball(x*1.14, y + 0.4, 3.7, 0.22, BRASS, 8)
    tube('side_rod', [(x*1.17, -0.6, 3.7), (x*1.17, 5.4, 3.7)], 0.16, BRASS, 6)
    tube('main_rod', [(x*1.24, -4.6, 3.2), (x*1.24, 2.4, 3.7)], 0.14, IRON, 6)
    cyl_y(-7.0, -4.6, 3.2, 0.75, RUST, 16, x*1.15); cyl_y(-7.15, -7.0, 3.2, 0.8, BRASS, 16, x*1.15)
    tube('piston', [(x*1.15, -4.6, 3.2), (x*1.24, -3.6, 3.3)], 0.09, BRASS, 6)
rbox('buffer', (0, -9.0, 3.6), (4.2, 0.6, 1.0), RUST, 0.1)
for x in (-1.4, 1.4): cyl_y(-9.7, -9.3, 3.6, 0.2, IRON, 8, x); cyl_y(-9.9, -9.65, 3.6, 0.48, IRON, 12, x)
for i in range(9):                                   # 배장기 살
    x = -2.0 + 0.5*i
    tube('catcher', [(x*0.8, -9.2, 3.2), (x*0.25, -11.0, 2.35)], 0.09, IRON, 5)
tube('catcher_base', [(-1.7, -9.2, 2.4), (0, -11.1, 2.35), (1.7, -9.2, 2.4)], 0.12, RUST, 6)

# ── 탄수차 (8 ~ 15.8) ──
coupler(7.0)
rbox('tframe', (0, 11.9, 3.7), (3.4, 7.8, 0.6), IRON, 0.08)
rbox('tank', (0, 11.9, 5.4), (4.2, 7.6, 2.8), BRICK, 0.35)
for z in (4.3, 6.5): rbox('tank_band', (0, 11.9, z), (4.32, 7.7, 0.14), BRASS)
for x in (-2.16, 2.16):
    rivets(x, 8.6, 15.2, 4.55, 0.55)
    rbox('coal_side', (x*0.9, 11.6, 7.2), (0.25, 6.2, 0.9), IRON, 0.08)
    wheel(x*0.88, 9.6, 0.85); wheel(x*0.88, 11.9, 0.85); wheel(x*0.88, 14.2, 0.85)
for i in range(70):
    ball(random.uniform(-1.4, 1.4), random.uniform(9.0, 14.0), 7.0 + random.uniform(0, 0.55), random.uniform(0.3, 0.55), DARK, 6)
for x in (-0.6, 0.6): tube('ladder', [(x, 15.85, 3.6), (x, 15.85, 7.2)], 0.07, BRASS, 6)
for i in range(7): tube('rung', [(-0.6, 15.85, 4.0 + 0.5*i), (0.6, 15.85, 4.0 + 0.5*i)], 0.05, BRASS, 4)

# ── 객차 (15m) ──
def coach(y0, dusty):
    cy = y0 + 7.5
    rbox('cframe', (0, cy, 3.95), (3.6, 15.0, 0.4), IRON, 0.08)
    for y in (cy - 4.6, cy + 4.6): bogie(y)
    for x in (-1.5, 1.5):                            # 차 밑 버팀줄
        tube('truss', [(x, cy - 3.0, 3.8), (x, cy - 1.4, 2.95), (x, cy + 1.4, 2.95), (x, cy + 3.0, 3.8)], 0.07, IRON, 4)
    rbox('cbody', (0, cy, 6.1), (3.9, 13.4, 3.9), BRICK, 0.2)
    rbox('cwaist', (0, cy, 5.55), (4.02, 13.45, 0.22), BRASS, 0.04); rbox('ceave', (0, cy, 7.85), (4.1, 13.6, 0.2), STONE, 0.04)
    rbox('croof', (0, cy, 8.15), (4.3, 14.6, 0.45), BRONZE, 0.22); rbox('cclere', (0, cy, 8.65), (2.3, 11.5, 0.65), BRONZE, 0.12)
    rbox('ctop', (0, cy, 9.05), (2.7, 12.0, 0.22), BRONZE, 0.1)
    for y in (cy - 4.0, cy, cy + 4.0): lathe('vent', (0, y, 9.1), [(0.22, 0), (0.22, 0.4), (0.45, 0.55), (0.1, 0.75)], IRON, 10)
    for x in (-1.97, 1.97):
        for k in range(8):
            y = cy - 5.6 + 1.6*k
            broken = dusty and random.random() < 0.3
            rbox('cwin', (x, y, 6.65), (0.06, 1.05, 1.55), DARK if broken else GLASS)
            for dz in (-0.82, 0.82): rbox('cwf', (x*1.015, y, 6.65 + dz), (0.07, 1.22, 0.1), STONE)
            for dy in (-0.58, 0.58): rbox('cwf', (x*1.015, y + dy, 6.65), (0.07, 0.1, 1.72), STONE)
            rbox('cwm', (x*1.015, y, 6.95), (0.07, 1.05, 0.07), STONE)
            rbox('curtain', (x*1.008, y - 0.34, 6.8), (0.04, 0.3, 1.2), ROSE if k % 3 == 0 else BRONZE)
            rbox('panel', (x*1.005, y, 4.85), (0.06, 1.15, 0.85), WOOD, 0.03)
        for k in range(16): ball(x*1.03, cy - 6.4 + 0.85*k, 5.38, 0.07, BRASS, 6)
        for k in range(12): ball(x*0.75, cy - 5.5 + k, 8.65, 0.14, GLASS, 6)
    for y, s in ((y0 + 0.75, -1), (y0 + 14.25, 1)):  # 양끝 승강대와 문
        rbox('vestibule', (0, y, 6.0), (3.3, 0.5, 3.6), WOOD, 0.08)
        rbox('door_win', (1.15, y + s*0.27, 6.8), (0.8, 0.06, 1.2), GLASS); rbox('door_win', (-1.15, y + s*0.27, 6.8), (0.8, 0.06, 1.2), GLASS)
        for x in (-1.85, 1.85):
            tube('grab', [(x, y + s*0.15, 4.2), (x, y + s*0.15, 7.2)], 0.07, BRASS, 6)
            for i, z in enumerate((2.95, 3.55)): rbox('cstep', (x*(1.12 - 0.06*i), y - s*0.2, z), (0.6, 1.2, 0.12), IRON)

y = 16.8
for n in range(3):
    coupler(y - 1.0)
    if n: bellows(y - 1.05)
    coach(y, dusty=n > 0)
    y += 16.0
tube('tail_lamp_post', [(1.6, y - 0.9, 7.2), (1.6, y - 0.6, 7.2)], 0.08, IRON, 4); ball(1.6, y - 0.55, 7.2, 0.3, LAMP)
transform(train, Matrix.Translation((0, 63.35, 0.78)) @ Matrix.Scale(1.35, 4) @ Matrix.Translation((0, 0, -2.3)))

# ═════ 반원 철골 지붕 (선로 위의 대공간) ═════
SR, SP = 32.0, 10.0                                  # 반지름, 아치가 휘기 시작하는 높이
ys = [14 + 12*i for i in range(-3, 14) if 14 + 12*i != 74]   # 정문 앞(74)은 아치를 뺀다
for y in ys:
    tube('rib_out', arch_pts(0, y, 0, SP, SR), 0.55, IRON, 8)
    tube('rib_in', arch_pts(0, y, 0, SP, SR - 2.6), 0.3, RUST, 6)
    for i in range(25):
        a, c = math.pi*i/24, math.pi*(i + 0.5)/24
        p = lambda t, r: (-r*math.cos(t), y, SP + r*math.sin(t))
        tube('lace', [p(a, SR), p(c, SR - 2.6)], 0.12, RUST, 4)
        if i < 24: tube('lace2', [p(c, SR - 2.6), p(math.pi*(i + 1)/24, SR)], 0.12, RUST, 4)
    for sx in (-1, 1):
        rbox('rib_foot', (sx*(SR - 1.0), y, 1.2), (4.4, 2.2, 2.4), STONE, 0.2)
        ball(sx*(SR - 3.6), y, SP + 1.0, 0.7, LAMP)
        tube('bracket', [(sx*(SR - 2.6), y, SP + 3.0), (sx*(SR - 3.6), y, SP + 2.2), (sx*(SR - 3.6), y, SP + 1.6)], 0.12, IRON, 4)
NS = 16
for k in range(NS + 1):
    t = math.pi*k/NS
    spans = [(ys[0], 62), (86, ys[-1])] if k >= NS - 1 else [(ys[0], ys[-1])]     # 정문 위를 가로지르지 않게
    for a, b_ in spans: tube('purlin', [(-SR*math.cos(t), a, SP + SR*math.sin(t)), (-SR*math.cos(t), b_, SP + SR*math.sin(t))], 0.2, IRON, 5)
for y0, y1 in zip(ys, ys[1:]):
    for k in range(NS):
        if random.random() < (0.35 if 4 <= k <= 11 else 0.15): continue      # 깨져 나간 유리
        if k >= NS - 2 and y0 < 74 < y1: continue
        t0, t1 = math.pi*k/NS, math.pi*(k + 1)/NS
        p = lambda t, y: (-(SR + 0.1)*math.cos(t), y, SP + (SR + 0.1)*math.sin(t))
        obj('roofpane', [p(t0, y0), p(t1, y0), p(t1, y1), p(t0, y1)], [(0, 1, 2, 3)], PANE)
    for sx in (-1, 1):                               # 옆 벽: 낮은 벽돌 아케이드
        if sx > 0 and y0 < 74 < y1: continue          # 역사에서 나오는 곳
        rbox('side_base', (sx*SR, (y0 + y1)/2, 2.0), (1.4, y1 - y0, 4.0), BRICK, 0.1)
        tube('side_arch', [(sx*SR, (y0 + y1)/2 - 5.2*math.cos(math.pi*i/12), 4.0 + 5.2*math.sin(math.pi*i/12)) for i in range(13)], 0.45, STONE, 6)
# 뒤쪽 끝: 부채살 창틀
for end in (ys[0], ys[-1]):
    tube('end_beam', [(-SR, end, SP), (SR, end, SP)], 0.45, IRON, 6)
    for i in range(1, 12):
        t = math.pi*i/12
        tube('fan', [(0, end, SP), (-SR*math.cos(t), end, SP + SR*math.sin(t))], 0.22, RUST, 5)

# 승강장 (가운데 길)
for x, w, y0, y1 in ((9.0, 9.0, ys[0] - 1.0, ys[-1] + 1.0), (-26.0, 9.0, ys[0] - 1.0, ys[-1] + 1.0), (26.0, 9.0, ys[0] - 1.0, ys[-1] + 1.0)):
    rbox('platform', (x, (y0 + y1)/2, 1.0), (w, y1 - y0, 2.0), SHADE, 0.15)
    for sx in (-1, 1): rbox('edge', (x + sx*(w/2 - 0.3), (y0 + y1)/2, 2.05), (0.5, y1 - y0, 0.12), BRASS)
    for y in range(int(y0) + 5, int(y1) - 3, 8): rbox('seam', (x, y, 2.03), (w - 1.0, 0.25, 0.05), IRON)
for y in (30, 46, 62, 86, 102, 118):
    tube('lpost', [(9, y, 2), (9, y, 7.0)], 0.2, IRON, 6); ball(9, y, 7.4, 0.6, LAMP)
    circle(9, y, 7.4, 0.9, 0.08, BRASS, 16)
for y in (26, 42, 56, 92, 108, 122):
    for x in (-27.5, 27.5):
        rbox('bench', (x, y, 3.0), (1.4, 5.0, 0.3), WOOD); rbox('bench_back', (x + (0.7 if x > 0 else -0.7), y, 4.0), (0.25, 5.0, 1.6), WOOD)
        for d in (-2.0, 2.0): rbox('bench_leg', (x, y + d, 2.5), (1.2, 0.25, 1.0), IRON)

transform(track_start, TURN)
# 건널목: 앞 승강장에서 선로를 건너 전차대로
for i in range(12): rbox('crossing', (0, 22.8 + 0.66*i, 1.45), (8.0, 0.5, 0.3), WOOD)
for x in (-4.2, 4.2): rbox('crossing_side', (x, 25.9, 1.3), (0.4, 7.0, 0.9), IRON, 0.05)

# ═════ 역사(앞 건물): 정문 -> 대합실 -> 승강장 ═════
H = 24.0                                             # 처마 높이
rbox('hall_floor', (0, -1, 1.0), (52, 28, 2.0), SHADE, 0.1)
for ix in range(12):
    for iy in range(6): rbox('tile', (-22 + 4*ix, -11 + 4*iy, 2.05), (3.9, 3.9, 0.1), STONE if (ix + iy) % 2 else SHADE)
def wall(x0, x1, y, z0, z1): rbox('wall', ((x0 + x1)/2, y, (z0 + z1)/2), (x1 - x0, 1.2, z1 - z0), BRICK, 0.05)
for y in (-14.0, 12.0):
    r, spring = (6.0, 10.0) if y < 0 else (10.0, 9.0)
    for sx in (-1, 1): wall(*sorted((sx*r, sx*25)), y, 2.0, H)
    n = 24                                           # 아치 위를 채우는 벽
    for i in range(n):
        x0, x1 = -r + 2*r*i/n, -r + 2*r*(i + 1)/n
        z0, z1 = (spring + math.sqrt(max(0, r*r - x*x)) for x in (x0, x1))       # 아치 곡선을 그대로 따라간다
        v = [(x, y + d, z) for d in (-0.6, 0.6) for x, z in ((x0, z0), (x1, z1), (x1, H), (x0, H))]
        obj('spandrel', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (2, 6, 7, 3)], BRICK)
    face = y - 0.7 if y < 0 else y + 0.7
    tube('arch_stone', arch_pts(0, face, 2.0, spring, r), 0.7, STONE, 8)
    tube('arch_bronze', arch_pts(0, face - (0.3 if y < 0 else -0.3), 2.0, spring, r + 1.0), 0.3, BRONZE, 6)
for sx in (-1, 1):
    rbox('hside', (sx*25.4, -1, 13), (1.2, 26, 22), BRICK, 0.05)
    for y in (-7.0, 1.0, 8.0): column(sx*13.0, y, 2.0, 20.0, 0.9)
    rbox('hbeam', (sx*13.0, -1, 22.4), (1.8, 26, 0.8), BRONZE, 0.05)
    for x in (13.0, 19.0): window(sx*x, -14.65, 4.0, 3.4, 8.0); window(sx*x, -14.65, 15.0, 3.0, 6.0)
    # 대합실: 매표창구와 긴 의자
    rbox('ticket', (sx*22.0, -3.0, 4.5), (4.0, 10, 5.0), WOOD, 0.2); rbox('ticket_top', (sx*22.0, -3.0, 7.3), (4.6, 10.6, 0.6), BRONZE, 0.15)
    for y in (-6.0, -3.0, 0.0): rbox('slot', (sx*19.98, y, 4.9), (0.1, 2.0, 1.8), DARK); rbox('slot_bar', (sx*19.9, y, 4.9), (0.08, 0.12, 1.8), BRASS)
    for y in (-7.0, 3.0):
        rbox('wbench', (sx*8.6, y, 3.0), (1.6, 5.0, 0.3), WOOD); rbox('wback', (sx*9.4, y, 4.0), (0.25, 5.0, 1.8), WOOD)
        for d in (-2.0, 2.0): rbox('wleg', (sx*8.6, y + d, 2.45), (1.4, 0.25, 0.9), IRON)
    for y in (-9.0, -2.0, 6.0):
        ball(sx*7.0, y, 18.0, 0.85, LAMP); circle(sx*7.0, y, 18.0, 1.4, 0.12, BRASS, 20)
        tube('chain', [(sx*7.0, y, 19.0), (sx*7.0, y, H)], 0.08, IRON, 4)
rbox('hall_roof', (0, -1, H + 0.4), (52, 28, 0.8), STONE, 0.15)
obj('hall_hip', [(-24, -13, H + 0.8), (24, -13, H + 0.8), (24, 11, H + 0.8), (-24, 11, H + 0.8), (-16, -1, H + 7.0), (16, -1, H + 7.0)], [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], BRONZE)
tube('hall_ridge', [(-16, -1, H + 7.0), (16, -1, H + 7.0)], 0.35, BRASS, 6)
for x in (-16, 16): tube('hfin', [(x, -1, H + 7), (x, -1, H + 11)], 0.2, IRON, 5); ball(x, -1, H + 11.4, 0.6, BRASS)
# 주랑 현관, 박공, 멈춘 시계
rbox('porch', (0, -18.0, 1.0), (44, 8.0, 2.0), SHADE, 0.1)
for i in range(6): column((-20.0, -14.0, -8.0, 8.0, 14.0, 20.0)[i], -20.0, 2.0, 19.0, 1.15)
rbox('entab', (0, -18.0, 21.8), (44, 8.0, 1.6), STONE, 0.1); rbox('entab_b', (0, -18.0, 22.9), (45, 8.6, 0.6), BRONZE, 0.1)
obj('pediment', [(-22, -22.0, 23.2), (22, -22.0, 23.2), (0, -22.0, 33.0), (-22, -14.0, 23.2), (22, -14.0, 23.2), (0, -14.0, 33.0)],
    [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4)], STONE)
tube('ped_edge', [(-22.4, -22.3, 23.2), (0, -22.3, 33.4), (22.4, -22.3, 23.2)], 0.6, BRONZE, 6)
def clock(x, y, z, r):
    c = mark()
    lathe('face', (0, 0, 0), [(r, 0), (r, 0.3)], STONE, 32, False)
    circle(0, 0, 0.35, r, 0.3, BRASS, 32)
    for i in range(12):
        a = math.pi*i/6; tube('tick', [(r*0.74*math.cos(a), r*0.74*math.sin(a), 0.4), (r*0.9*math.cos(a), r*0.9*math.sin(a), 0.4)], 0.1, DARK, 4)
    tube('hand_h', [(0, 0, 0.5), (-r*0.45, r*0.2, 0.5)], 0.16, DARK, 4); tube('hand_m', [(0, 0, 0.55), (r*0.15, r*0.72, 0.55)], 0.11, DARK, 4)
    transform(c, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.pi/2, 4, 'X'))
clock(0, -22.1, 27.0, 3.2)
for i in range(6): rbox('pstep', (0, -25.4 + 0.6*i - 1.0, 0.17*(i + 1)), (40, 0.7, 0.34*(i + 1)), STONE)

# 양 날개
def wing(x0, x1, y, depth, h):
    cx, w = (x0 + x1)/2, x1 - x0
    rbox('wplinth', (cx, y, 1.0), (w + 1.0, depth + 1.0, 2.0), SHADE, 0.15)
    rbox('wbody', (cx, y, 2 + h/2), (w, depth, h), BRICK, 0.05)
    for z in (2 + h*0.5, 2 + h): rbox('wband', (cx, y, z), (w + 0.9, depth + 0.9, 0.7), STONE, 0.1)
    n = int(w/6.4)
    for i in range(n):
        x = x0 + w*(i + 0.5)/n
        window(x, y - depth/2 - 0.05, 4.0, 3.2, 6.0); window(x, y - depth/2 - 0.05, 3.5 + h*0.5, 2.8, 5.2)
        window(x, y + depth/2 + 0.05, 4.0, 3.2, 6.0, math.pi)
        rbox('pil', (x - w/n/2, y - depth/2 - 0.3, 2 + h/2), (1.0, 0.6, h), STONE, 0.1)
        ball(x - w/n/2, y - depth/2, 3 + h, 0.55, STONE)
    z = 2 + h + 0.35; hw, hd = w/2, depth/2
    obj('wroof', [(cx - hw, y - hd, z), (cx + hw, y - hd, z), (cx + hw, y + hd, z), (cx - hw, y + hd, z), (cx - hw + 5, y, z + 6), (cx + hw - 5, y, z + 6)],
        [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], BRONZE)
    tube('wridge', [(cx - hw + 5, y, z + 6), (cx + hw - 5, y, z + 6)], 0.3, RUST, 6)
    for k in range(int(w/12)):                        # 전기장 선을 닮은 첨탑 장식
        x = x0 + 8 + 12*k
        tube('spire', [(x, y, z + 5), (x, y, z + 11)], 0.16, IRON, 5); ball(x, y, z + 11.3, 0.4, BRASS)
        for s in (-1, 1):
            for q in (1.4, 2.4): tube('fline', [(x + s*q*math.sin(math.pi*i/10), y, z + 8 + 2.6*math.cos(math.pi*i/10)) for i in range(11)], 0.07, BRASS, 4)
for sx in (-1, 1): wing(*sorted((sx*26, sx*70)), -2.0, 18.0, 17.0)

# 등대 탑 두 기
def lighthouse(x, y):
    lathe('lh_base', (x, y, 0), [(10, 0), (10, 4), (9, 5)], STONE, 8, False)
    lathe('lh_body', (x, y, 5), [(8.0, 0), (5.6, 46)], BRICK, 24)
    for z in (14, 26, 38): lathe('lh_band', (x, y, z), [(8.0 - (z - 5)*0.052 + 0.5, 0), (8.0 - (z - 5)*0.052 + 0.45, 1.4)], STONE, 24, False)
    for k, z in enumerate((8, 18, 30, 42)):
        r = 8.0 - (z + 1.5 - 5)*0.052
        window(x, y - r - 0.1, z, 1.8, 3.6)
    lathe('lh_deck', (x, y, 51), [(5.6, 0), (8.2, 1.4), (8.2, 2.2)], STONE, 32, False)
    circle(x, y, 55.0, 7.8, 0.18, IRON)
    for i in range(16):
        a = math.pi*i/8; tube('lh_post', [(x + 7.8*math.cos(a), y + 7.8*math.sin(a), 53.2), (x + 7.8*math.cos(a), y + 7.8*math.sin(a), 55.0)], 0.14, IRON, 4)
    lathe('lantern', (x, y, 53.2), [(4.4, 0), (4.4, 7.0)], PANE, 12)
    for i in range(12):
        a = math.pi*i/6; tube('lmull', [(x + 4.45*math.cos(a), y + 4.45*math.sin(a), 53.2), (x + 4.45*math.cos(a), y + 4.45*math.sin(a), 60.2)], 0.2, BRASS, 4)
    ball(x, y, 56.6, 2.0, LIGHT, 16)
    lathe('lh_dome', (x, y, 60.2), [(5.4, 0), (4.8, 2.0), (3.0, 3.8), (0.8, 4.6), (0.3, 7.5)], BRONZE, 24)
    ball(x, y, 68.0, 0.7, BRASS)
for sx in (-1, 1): lighthouse(sx*78, -2.0)

# ═════ 서쪽: 코일이 감긴 발전소 (패러데이) ═════
GX, GY = -58.0, 108.0
lathe('g_base', (GX, GY, 0), [(17, 0), (17, 2), (15.5, 3), (15.5, 11), (16.5, 12)], BRICK, 16, False)
lathe('g_cap', (GX, GY, 12), [(16.8, 0), (16.8, 1.0)], STONE, 16, False)
for i in range(10):
    a = 2*math.pi*i/10
    window(GX + 15.45*math.sin(a), GY - 15.45*math.cos(a), 4.0, 3.0, 6.0, a)
lathe('g_core', (GX, GY, 13), [(6.0, 0), (6.0, 32)], IRON, 24)
tube('coil', [(GX + 8.6*math.cos(2*math.pi*13*i/650), GY + 8.6*math.sin(2*math.pi*13*i/650), 15 + 28*i/650) for i in range(651)], 0.9, COPPER, 8)
for z in (13.4, 44.6): lathe('flange', (GX, GY, z), [(11.0, 0), (11.0, 1.4)], BRASS, 32, False)
lathe('g_dome', (GX, GY, 46), [(10.0, 0), (9.0, 3.6), (6.0, 6.4), (2.0, 7.8), (0.4, 8.0), (0.3, 12)], BRONZE, 24)
for i in range(8):                                   # 코일을 지나는 자기력선
    a = 2*math.pi*i/8
    pts = []
    for k in range(33):
        t = math.pi*k/32; q = 24*math.sin(t)**2 + 0.001
        pts.append((GX + q*math.sin(t)*math.cos(a), GY + q*math.sin(t)*math.sin(a), 30 + q*math.cos(t)*1.0 + 17*math.cos(t)*(1 - math.sin(t))))
    tube('bfield', pts, 0.14, LIGHT, 4)

# ═════ 동쪽: 불꽃 간격 신호탑 + 수신 고리 (헤르츠) ═════
def pylon(x, y, h, w):
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    at = lambda c, z: (x + c[0]*w*(1 - 0.75*z/h), y + c[1]*w*(1 - 0.75*z/h), z)
    for c in corners: tube('leg', [at(c, 0), at(c, h)], 0.3, RUST, 5)
    n = 7
    for k in range(n):
        z0, z1 = h*k/n, h*(k + 1)/n
        for a, b_ in zip(corners, corners[1:] + corners[:1]):
            tube('brace', [at(a, z0), at(b_, z1)], 0.12, IRON, 4); tube('brace2', [at(b_, z0), at(a, z1)], 0.12, IRON, 4)
            tube('girt', [at(a, z1), at(b_, z1)], 0.14, IRON, 4)
    rbox('pcap', (x, y, h + 0.3), (w*0.9, w*0.9, 0.6), STONE, 0.1)
SX, SY = 54.0, 106.0
rbox('s_house', (SX, SY, 5.0), (20, 18, 10), BRICK, 0.15); rbox('s_house_roof', (SX, SY, 10.4), (21.4, 19.4, 0.9), BRONZE, 0.2)
for x in (-5.0, 0.0, 5.0): window(SX + x, SY - 9.05, 2.5, 3.0, 6.0)
b = mark(); pylon(0, 0, 40.0, 7.0); transform(b, Matrix.Translation((SX, SY, 10.8)))
top = 10.8 + 40.6
for s in (-1, 1):                                    # 큰 구 두 개와 불꽃 간격
    ball(SX + s*9.0, SY, top + 3.0, 3.2, BRASS, 24)
    tube('arm', [(SX + s*9.0, SY, top + 3.0), (SX + s*1.4, SY, top + 3.0)], 0.45, COPPER, 8)
    ball(SX + s*1.3, SY, top + 3.0, 0.8, BRASS)
    tube('post', [(SX + s*2.0, SY, top), (SX + s*2.0, SY, top + 3.0)], 0.3, IRON, 6)
tube('spark', [(SX - 0.7, SY, top + 3.0), (SX - 0.2, SY, top + 3.7), (SX + 0.15, SY, top + 2.4), (SX + 0.7, SY, top + 3.0)], 0.16, LIGHT, 4)
RX, RY = 100.0, 124.0                                 # 멀리 떨어진 수신 고리(틈 하나)
rbox('rx_base', (RX, RY, 2.5), (12, 12, 5), STONE, 0.3)
tube('rx_stem', [(RX, RY, 5), (RX, RY, 12)], 0.9, IRON, 8)
tube('rx_ring', [(RX + 10*math.cos(t), RY, 22 + 10*math.sin(t)) for t in [math.radians(98 + 344*i/64) for i in range(65)]], 0.8, COPPER, 10)
for t in (math.radians(98), math.radians(82)): ball(RX + 10*math.cos(t), RY, 22 + 10*math.sin(t), 1.2, BRASS)
tube('spark2', [(RX - 1.2, RY, 31.9), (RX - 0.3, RY, 32.7), (RX + 0.3, RY, 31.4), (RX + 1.2, RY, 31.9)], 0.16, LIGHT, 4)
for k in range(1, 4):                                # 퍼져 나가는 전파 고리
    r = 5.0 + 4.0*k
    for a0 in (-0.6, math.pi - 0.6):
        tube('wave', [(SX + r*math.cos(a0 + 1.2*i/12), SY, top + 3.0 + r*math.sin(a0 + 1.2*i/12)) for i in range(13)], 0.12, LIGHT, 4)

# ═════ 선로 위의 철탑과 빛줄기 ═════
track_start = mark()
for y in (-90, -50, 192, 222, 248):
    for sx in (-1, 1): pylon(sx*36, y, 30.0, 3.6)
    tube('wire', [(-36 + 72*i/20, y, 30.0 - 3.0*math.sin(math.pi*i/20)) for i in range(21)], 0.14, IRON, 4)
for k, x in enumerate((-18, 0, 18)):
    for dx, dz in ((-1.6, 7.0), (1.6, 9.5)):
        tube('stream', [(x + dx + 1.8*math.sin(y*0.09 + k + dx), y, dz + 1.6*math.sin(y*0.13 + k*2 + dx)) for y in range(96, 251, 3)], 0.07, LIGHT, 4)
        tube('stream_w', [(x + dx + 1.8*math.sin(y*0.09 + k + dx), y, dz + 1.6*math.sin(y*0.13 + k*2 + dx)) for y in range(-100, 53, 3)], 0.07, LIGHT, 4)

# ═════ 버려진 흔적: 이끼, 덩굴, 전자기 장미, 광자 새 ═════
for i in range(70):
    x = random.choice((-1, 1))*random.uniform(7, 30); y = random.uniform(16, 190)
    ball(x, y, 0.3 if abs(x) < 21 else 2.0, random.uniform(0.3, 0.9), MOSS, 7)
def rose(x, y, z):
    tube('stem', [(x, y, z), (x + random.uniform(-.5, .5), y, z + 1.4)], 0.1, MOSS, 4)
    ball(x, y, z + 1.6, 0.45, ROSE, 8); circle(x, y, z + 1.6, 0.75, 0.05, LIGHT, 12)
for i in range(34):
    rose(random.choice((random.uniform(-15, -5), random.uniform(14.2, 16))), random.uniform(20, 66), 0.3)
for i in range(16): rose(random.uniform(-15, -4), random.uniform(98, 150), 0.3)
for sx in (-1, 1):
    for y in (26, 74, 110):
        if sx > 0 and y == 74: continue
        pts = [(sx*(SR + 0.5) - sx*SR*(1 - math.cos(t)), y + 1.5*math.sin(t*9), SP + (SR + 0.5)*math.sin(t)) for t in [0.06*i for i in range(14)]]
        tube('vine', [(sx*(SR + 0.5), y, 1.0)] + pts, 0.25, MOSS, 5)
        for p in pts[::2]: ball(*p, random.uniform(0.7, 1.3), MOSS, 7)
def bird(x, y, z, s, a):
    c = mark()
    obj('wing', [(0, 0.5, 0), (-2.2, -0.2, 0.9), (0, -0.4, 0), (2.2, -0.2, 0.9)], [(0, 1, 2), (0, 2, 3)], LIGHT)
    tube('trail', [(0, -0.4, 0), (0, -3.4, -0.2)], 0.07, LIGHT, 4)
    transform(c, Matrix.Translation((x, y, z)) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Scale(s, 4))
for i in range(22):
    bird(random.uniform(-24, 24), random.uniform(30, 140), random.uniform(20, 36), random.uniform(0.6, 1.0), random.uniform(-1, 1))

transform(track_start, TURN)

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('LightSpeedStation', args[0], args[1], [
    ('quarter', (260, -330, 230), (0, 38, 4)),
    ('ground', (38, -118, 12), (-3, 0, 25), 30),
    ('entrance', (0.0, -12.4, 9.0), (0, 44, 9), 20),
    ('inside', (-46.0, 27.0, 13.0), (4, 46, 6), 22),
    ('train', (-38.0, 20.0, 11.0), (-6, 44, 6), 24),
    ('coupling', (6.0, 31.0, 8.0), (10, 44, 5), 26)], lens=55, ground='#8A9368')
