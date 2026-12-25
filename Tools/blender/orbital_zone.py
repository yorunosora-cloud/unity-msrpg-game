"""전자구름의 혼돈 지대 (오비탈 혁명파): 공중에 뜬 부서진 고딕 성당을 거대한 오비탈 구름이 감싼다.
아래는 촉매 빈민가, 성당 문까지 떠 있는 발판이 이어진다. 겉모습만 만든다.
실행: blender -b -P orbital_zone.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1926)

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
def veil(name, color, alpha, power):
    m = glow(name, color, power); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
    return m
STONE = mat('Lime', '#948E88'); STONE2 = mat('LimeDark', '#6F6963'); TRIM = mat('LimeLight', '#C4BCB0'); ROCK = mat('Rock', '#4A413A'); ROCK2 = mat('Rock2', '#5C5048')
RUST = mat('Rust', '#7A5A44', 0.6, 0.6); COPPER = mat('Copper', '#B87333', 0.3, 0.9); GOLD = mat('Gold', '#C9A646', 0.3, 0.9); DARK = mat('Void', '#1B1822')
WOOD = mat('Plank', '#5E4A38'); TIN = mat('Tin', '#6F767A', 0.5, 0.6); ROOFR = mat('RoofRed', '#7A3E34'); DIRT = mat('Dirt', '#453C36')
PURPLE = glow('NeonOrbP', '#A878E0', 2.6); TEAL = glow('NeonOrbT', '#4AD8D0', 2.4); SPARK = glow('NeonSpark', '#E8F4FF', 6.0); WINDOW = glow('NeonLamp', '#FFC870', 3.0)
HAZE_P = veil('HallHazeP', '#8E6BB8', 0.10, 0.9); HAZE_T = veil('HallHazeT', '#4AC0C0', 0.10, 0.9)
PANES = [veil('NeonGlassS%d' % i, c, 0.8, 0.8) for i, c in enumerate(('#7E5AA8', '#3E9C9C', '#A8485A', '#C9A646'))]

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def rbox(name, c, size, material, rz=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def ball(x, y, z, r, m, seg=10):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/6) + 0.02, r - r*math.cos(math.pi*i/6)) for i in range(7)], m, seg)
def drift(before, offset, rx=0.0, ry=0.0, rz=0.0, pivot=(0, 0, 0)):
    """조각 하나를 통째로 떼어 띄운다."""
    p = Vector(pivot)
    transform(before, Matrix.Translation(Vector(offset) + p) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(rx, 4, 'X') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Translation(-p))

# ═════ 오비탈 구름: 점이 빽빽할수록 확률이 높다 ═════
def dot(x, y, z, r, m):
    obj('dot', [(x+r, y, z), (x-r, y, z), (x, y+r, z), (x, y-r, z), (x, y, z+r), (x, y, z-r)],
        [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)], m)
def lobe(origin, direction, length, width, m, haze, n):
    """마디(origin)에서 direction 으로 뻗은 물방울 모양의 확률 구름."""
    o, d = Vector(origin), Vector(direction).normalized()
    q = Vector((0, 0, 1)).rotation_difference(d).to_matrix()
    def radius(t): return width*math.sin(math.pi*t**0.75)**0.8 if 0 < t < 1 else 0.0
    for k, shrink in enumerate((1.0, 0.62)):
        seg = 24
        v = [tuple(o + q @ Vector((radius(j/14)*shrink*math.cos(2*math.pi*i/seg), radius(j/14)*shrink*math.sin(2*math.pi*i/seg), length*(0.5 + (j/14 - 0.5)*shrink)))) for j in range(15) for i in range(seg)]
        obj('haze', v, [(j*seg + i, j*seg + (i+1) % seg, (j+1)*seg + (i+1) % seg, (j+1)*seg + i) for j in range(14) for i in range(seg)], haze, True)
    for _ in range(n):
        t = min(0.98, max(0.02, random.gauss(0.58, 0.2)))
        a = random.uniform(0, 2*math.pi); rr = radius(t)*min(1.25, abs(random.gauss(0, 0.62)))
        p = o + q @ Vector((rr*math.cos(a), rr*math.sin(a), length*t))
        dot(p.x, p.y, p.z, random.uniform(0.3, 0.75), m)

C = Vector((0, 20, 62))                                  # 성당이 떠 있는 마디면의 중심
lobe((0, 34, 108), (0, 0, 1), 60, 36, PURPLE, HAZE_P, 1500)      # p 오비탈: 위
lobe((0, 24, 34), (0, 0, -1), 33, 34, TEAL, HAZE_T, 900)        # p 오비탈: 아래
for sx, m, h in ((-1, TEAL, HAZE_T), (1, PURPLE, HAZE_P)):                  # 작은 p 오비탈(좌우)
    lobe((sx*92, 30, 52), (0, 0, 1), 22, 10, m, h, 260); lobe((sx*92, 30, 52), (0, 0, -1), 22, 10, m, h, 260)
for k in range(4):                                                          # d 오비탈: 네 잎
    a = math.pi/4 + math.pi/2*k
    lobe((-66, 82, 100), (math.cos(a), 0, math.sin(a)), 22, 8.5, PURPLE if k % 2 else TEAL, HAZE_P if k % 2 else HAZE_T, 200)
for _ in range(420):                                                        # s 오비탈: 공
    v = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized()*min(1.3, abs(random.gauss(0, 0.6)))*13
    dot(68 + v.x, 72 + v.y, 104 + v.z, random.uniform(0.3, 0.8), TEAL)

# ═════ 뜯겨 떠오른 땅덩이 ═════
PIVOT, K = Vector((0, 24, 46)), 1.45                  # 성당(과 떠오른 땅)을 키운다
def big(x, y, z): return tuple(PIVOT + (Vector((x, y, z)) - PIVOT)*K)
def rockmass(x, y, z, r, depth, n=14):
    top = [(x + r*(1 + random.uniform(-0.18, 0.18))*math.cos(2*math.pi*i/n), y + r*(1 + random.uniform(-0.18, 0.18))*math.sin(2*math.pi*i/n), z) for i in range(n)]
    mid = [(x + (px - x)*0.62 + random.uniform(-2, 2), y + (py - y)*0.62 + random.uniform(-2, 2), z - depth*random.uniform(0.35, 0.55)) for px, py, _ in top]
    v = top + mid + [(x + random.uniform(-3, 3), y + random.uniform(-3, 3), z - depth)]
    f = [tuple(range(n))] + [(i, i + n, (i+1) % n + n, (i+1) % n) for i in range(n)] + [(i + n, 2*n, (i+1) % n + n) for i in range(n)]
    obj('rockmass', v, f, ROCK)
cathedral = mark()
rockmass(0, 24, 46, 34, 30, 18)

def arch_pts(u, z, w, h):
    r = w/2
    return [(u - r, z), (u + r, z), (u + r, z + h*0.62), (u + r*0.62, z + h*0.86), (u, z + h), (u - r*0.62, z + h*0.86), (u - r, z + h*0.62)]
def window(u, z, w, h, place, pane):
    """place(u, z, 깊이) -> 좌표. 깊이 0 = 벽면, 양수 = 바깥."""
    pts = arch_pts(u, z, w, h)
    obj('win', [place(a, b, 0.15) for a, b in pts], [tuple(range(len(pts)))], pane)
    tube('wf', [place(a, b, 0.35) for a, b in pts + pts[:1]], 0.3, TRIM, 4)
    tube('wm', [place(u, z, 0.3), place(u, z + h, 0.3)], 0.12, TRIM, 4)

def wall_chunk(x, y0, y1, z0, h, sx):
    """신랑 벽 한 조각: 위가 들쭉날쭉하게 깨졌다."""
    cy = (y0 + y1)/2
    n = 6
    tops = [h*random.uniform(0.7, 1.05) for _ in range(n + 1)]
    for i in range(n):
        ya, yb = y0 + (y1 - y0)*i/n, y0 + (y1 - y0)*(i + 1)/n
        v = [(x + dx, y, z) for dx in (-1.1, 1.1) for y, z in ((ya, z0), (yb, z0), (yb, z0 + tops[i + 1]), (ya, z0 + tops[i]))]
        obj('seg', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (3, 2, 6, 7), (0, 3, 7, 4), (1, 5, 6, 2)], STONE)
    window(cy, z0 + 3, 4.6, min(13, h*0.65), lambda u, z, d: (x + sx*(1.1 + d), u, z), random.choice(PANES))
    for y in (y0, y1):
        rbox('buttress', (x + sx*2.0, y, z0 + h*0.33), (2.4, 1.8, h*0.66), STONE2)
        lathe('pin', (x + sx*2.0, y, z0 + h*0.66), [(1.0, 0), (0.7, 2.0), (0.05, 6.5)], TRIM, 6, False)

# 바닥과 신랑: 조각마다 다르게 떠 있다
rbox('navefloor', (0, 22, 46.3), (30, 52, 0.6), STONE2)
for sx in (-1, 1):
    for k, (y0, y1) in enumerate(((0, 12), (13, 25), (27, 39), (41, 52))):
        b = mark(); wall_chunk(sx*15, y0, y1, 46.6, random.uniform(18, 24), sx)
        lift = (0, 0, 0, 0) if k == 0 else (sx*random.uniform(1, 3.5)*k, random.uniform(-1, 2), random.uniform(1.5, 4.0)*k)
        if k: drift(b, lift[:3], ry=sx*0.06*k + random.uniform(-0.05, 0.05), rx=random.uniform(-0.1, 0.1), pivot=(sx*15, (y0 + y1)/2, 56))

# 정면: 문, 장미창, 박공
b = mark()
fy = -2.0
obj('facade', [(-15, fy, 46.6), (15, fy, 46.6), (15, fy, 72), (0, fy, 87), (-15, fy, 72), (-15, fy + 2, 46.6), (15, fy + 2, 46.6), (15, fy + 2, 72), (0, fy + 2, 87), (-15, fy + 2, 72)],
    [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0)], STONE)
face = lambda u, z, d: (u, fy - d, z)
for k, (w, h) in enumerate(((11.0, 17.0), (9.0, 15.2), (7.2, 13.4))):
    pts = arch_pts(0, 46.6, w, h); tube('portal', [face(a, c, 0.5 + 0.5*(2 - k)) for a, c in pts[1:] + pts[:1]], 0.55, TRIM if k != 1 else GOLD, 6)
obj('doorway', [face(a, c, 0.2) for a, c in arch_pts(0, 46.6, 6.2, 12.6)], [tuple(range(7))], PANES[0])
tube('doorseam', [face(0, 46.6, 0.4), face(0, 59.2, 0.4)], 0.18, SPARK, 4)
ring = [face(6.0*math.cos(2*math.pi*i/24), 72 + 6.0*math.sin(2*math.pi*i/24), 0.4) for i in range(25)]
tube('rose', ring, 0.55, TRIM, 6)
for i in range(12):
    a, c = 2*math.pi*i/12, 2*math.pi*(i + 1)/12
    if i in (2, 3): continue                              # 깨져 나간 조각
    obj('petal', [face(0, 72, 0.2), face(5.6*math.cos(a), 72 + 5.6*math.sin(a), 0.2), face(5.6*math.cos(c), 72 + 5.6*math.sin(c), 0.2)], [(0, 1, 2)], PANES[i % 4])
    tube('spoke', [face(0, 72, 0.4), face(5.8*math.cos(a), 72 + 5.8*math.sin(a), 0.4)], 0.18, TRIM, 4)
tube('coping', [face(-15.6, 72, 0.3), face(0, 88, 0.3), face(15.6, 72, 0.3)], 0.7, TRIM, 6)

def spire_tower(x, y, z0, h, broken):
    rbox('tw', (x, y, z0 + h/2), (9, 9, h), STONE)
    for f in (0.02, 0.36, 0.7, 0.99): rbox('tb', (x, y, z0 + h*f), (10.2, 10.2, 0.8), TRIM)
    for f in (0.06, 0.4, 0.74):
        window(x, z0 + h*f, 3.0, h*0.24, lambda u, z, d: (u, y - 4.5 - d, z), random.choice(PANES))
        for sx in (-1, 1): window(y, z0 + h*f, 3.0, h*0.24, lambda u, z, d, sx=sx: (x + sx*(4.5 + d), u, z), random.choice(PANES))
    for dx in (-4.5, 4.5):
        for dy in (-4.5, 4.5): lathe('tp', (x + dx, y + dy, z0 + h), [(1.1, 0), (0.8, 2.5), (0.05, 8)], TRIM, 6, False)
    if broken:
        for i in range(8): rbox('jag', (x + random.uniform(-4, 4), y + random.uniform(-4, 4), z0 + h + random.uniform(0, 2)), (random.uniform(1, 3), random.uniform(1, 3), random.uniform(1.5, 4)), STONE, ry=random.uniform(-0.5, 0.5))
def spire(x, y, z0):
    lathe('spire', (x, y, z0), [(5.6, 0), (4.0, 4), (0.15, 24)], STONE2, 8, False)
    for i in range(8):
        a = math.pi/4*i; tube('rib', [(x + 5.6*math.cos(a), y + 5.6*math.sin(a), z0), (x, y, z0 + 24)], 0.25, TRIM, 4)
    ball(x, y, z0 + 24.6, 0.9, GOLD)
spire_tower(-19.5, 2, 46.6, 38, False); spire(-19.5, 2, 84.6)
spire_tower(19.5, 2, 46.6, 28, True)
b = mark(); spire_tower(19.5, 2, 82, 9, False); spire(19.5, 2, 91); drift(b, (9, -3, 6), ry=0.32, rx=-0.12, pivot=(19.5, 2, 86))   # 부러져 떠오른 첨탑
for x, y, z, rz, tilt in ((-9, 30, 88, 0.2, 0.5), (10, 42, 96, -0.4, -0.6), (2, 56, 80, 0.7, 0.35)):      # 떠오른 지붕 조각
    b = mark()
    obj('rooftile', [(-9, -6, 0), (9, -6, 0), (9, 6, 0), (-9, 6, 0), (-9, 0, 5), (9, 0, 5)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], ROOFR)
    tube('ridge', [(-9.5, 0, 5.2), (9.5, 0, 5.2)], 0.35, TRIM, 4)
    drift(b, (x, y, z), ry=tilt*0.4, rx=tilt, rz=rz)
# 뒤쪽 제단부: 반원 벽 조각
for i in range(5):
    a = math.radians(30 + 30*i)
    b = mark(); wall_chunk(0, -4.2, 4.2, 0, random.uniform(14, 20), 1)
    drift(b, (15*math.cos(a), 54 + 12*math.sin(a) + random.uniform(0, 4), 46.6 + abs(i - 2)*random.uniform(0.5, 3) + random.uniform(0, 4)), rz=a, rx=random.uniform(-0.1, 0.1))

transform(cathedral, Matrix.Translation(PIVOT) @ Matrix.Scale(K, 4) @ Matrix.Translation(-PIVOT))

# ═════ 둘레에 떠 있는 잔해와 불법 실험 기구 ═════
def coil(x, y, z):
    rbox('cbase', (x, y, z + 0.5), (4.5, 4.5, 1.0), RUST)
    lathe('ccore', (x, y, z + 1.0), [(0.7, 0), (0.6, 7)], TIN, 8)
    tube('winding', [(x + 1.2*math.cos(i*0.8), y + 1.2*math.sin(i*0.8), z + 1.3 + i*0.085) for i in range(70)], 0.16, COPPER, 5)
    lathe('torus', (x, y, z + 7.6), [(1.0, 0), (2.4, 0.5), (2.5, 1.2), (1.0, 1.7)], COPPER, 14)
    ball(x, y, z + 10.2, 0.8, SPARK)
def zap(a, b, m=SPARK, r=0.12, n=9, amp=1.6):
    a, b = Vector(a), Vector(b)
    tube('zap', [tuple(a.lerp(b, i/n) + (Vector((random.uniform(-amp, amp), random.uniform(-amp, amp), random.uniform(-amp, amp))) if 0 < i < n else Vector((0, 0, 0)))) for i in range(n + 1)], r, m, 4)
def cable(a, b, sag):
    a, b = Vector(a), Vector(b)
    tube('cable', [tuple(a.lerp(b, i/14) - Vector((0, 0, sag*math.sin(math.pi*i/14)))) for i in range(15)], 0.3, COPPER, 5)
isles = [(-64, -12, 56, 9), (66, -6, 68, 8), (-60, 64, 82, 10), (62, 60, 50, 9)]
for x, y, z, r in isles:
    rockmass(x, y, z, r, r*1.3, 10); coil(x, y, z)
    for i in range(3): rbox('chunk', (x + random.uniform(-r, r)*0.7, y + random.uniform(-r, r)*0.7, z + 1), (random.uniform(1, 3), random.uniform(1, 3), random.uniform(1, 3)), STONE, rz=random.uniform(0, 3), rx=random.uniform(-0.4, 0.4))
    cable((x, y, z - 1), big(math.copysign(15, x), max(2, min(48, y)), 47), 9)
    zap((x, y, z + 10.2), big(math.copysign(19.5, x), -2.5, 76) if y < 20 else big(math.copysign(16, x), 36, 64))
for i in range(44):                                        # 성당 조각돌
    a = random.uniform(0, 2*math.pi); r = random.uniform(44, 72)
    s = random.uniform(1.0, 3.6)
    rbox('debris', (r*math.cos(a), 22 + r*math.sin(a)*0.9, random.uniform(30, 88)), (s, s*random.uniform(0.6, 1.4), s*random.uniform(0.4, 0.9)), random.choice((STONE, STONE2, ROCK2)),
         rz=random.uniform(0, 3), rx=random.uniform(-1, 1), ry=random.uniform(-1, 1))

# ═════ 진입: 빈민가에서 성당 문까지 떠 있는 발판 ═════
steps = 26
for i in range(steps):
    t = i/(steps - 1)
    y = -108 + 92*t; z = 1.0 + 45.3*(t*t*(3 - 2*t)); x = 7.0*math.sin(t*math.pi*2)*(1 - t)
    w = 9.0 - 2.0*t + (3.0 if i in (0, steps - 1) else 0)
    lathe('stepstone', (x, y, z - 2.2), [(0.4, 0), (w*0.34, 1.0), (w*0.52, 1.8), (w*0.52, 2.3)], STONE if i % 2 else STONE2, 8, False)
    circle = [(x + w*0.56*math.cos(2*math.pi*j/8), y + w*0.56*math.sin(2*math.pi*j/8), z + 0.05) for j in range(9)]
    tube('rim', circle, 0.16, PURPLE if i % 2 else TEAL, 4)

# ═════ 아래: 팬 땅과 촉매 빈민가 ═════
for i in range(70):                                       # 성당이 뜯겨 나간 자리
    a = 2*math.pi*i/70; r = random.uniform(36, 46)
    rbox('rim_rock', (r*math.cos(a), 24 + r*math.sin(a), random.uniform(0.3, 1.8)), (random.uniform(3, 7), random.uniform(3, 7), random.uniform(1.5, 4.5)), random.choice((ROCK, ROCK2, DIRT)),
         rz=random.uniform(0, 3), rx=random.uniform(-0.4, 0.4), ry=random.uniform(-0.4, 0.4))
lathe('pit', (0, 24, 0.0), [(37, 0), (37, 0.12)], DARK, 40, False)
for i in range(9):
    a = random.uniform(0, 6.28); zap((random.uniform(-20, 20), 24 + random.uniform(-20, 20), 0.3), (10*math.cos(a), 24 + 10*math.sin(a), random.uniform(17, 22)), TEAL if i % 2 else PURPLE, 0.2, 10, 2.5)

def shack(x, y, rz):
    b = mark()
    w, d, h = random.uniform(7, 11), random.uniform(6, 9), random.uniform(4, 7)
    rbox('hut', (0, 0, h/2), (w, d, h), random.choice((WOOD, TIN, STONE2, RUST)))
    lift = random.uniform(1.5, 3.5)
    obj('hroof', [(-w/2 - 0.6, -d/2 - 0.8, h), (w/2 + 0.6, -d/2 - 0.8, h + 0.4), (w/2 + 0.6, d/2 + 0.8, h + 0.2), (-w/2 - 0.6, d/2 + 0.8, h), (-w/2, 0, h + lift), (w/2, 0, h + lift + 0.6)],
        [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], random.choice((ROOFR, TIN, RUST)))
    rbox('hdoor', (-w*0.2, -d/2 - 0.05, 1.5), (1.6, 0.2, 3.0), DARK)
    rbox('hwin', (w*0.22, -d/2 - 0.05, h*0.55), (1.6, 0.2, 1.4), WINDOW)
    tube('pipe', [(w*0.3, 1, h), (w*0.3, 1, h + lift + 1.5), (w*0.3 + 1.2, 1, h + lift + 2.6)], 0.35, RUST, 6)
    drift(b, (x, y, 0), rz=rz, ry=random.uniform(-0.06, 0.06))
for i in range(46):
    a = 2*math.pi*i/46 + random.uniform(-0.05, 0.05); r = random.uniform(58, 66) if i % 2 else random.uniform(74, 90)
    if 250 < math.degrees(a) % 360 < 290: continue          # 앞 진입로는 비운다
    shack(r*math.cos(a), 24 + r*math.sin(a), a - math.pi/2 + random.uniform(-0.3, 0.3))
for sx in (-1, 1):
    for y in (-96, -78): shack(sx*random.uniform(17, 22), y, sx*random.uniform(1.2, 1.9))

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-185, -275, 165), (0, 14, 68), 43),
         ('gate', (-6.0, -180.0, 14.0), (0, 0, 80), 26)]
export_and_render('OrbitalZone', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#3E3A44', night='dusk')
