"""해부학의 지하 성역 (제네시스 왕국): 전통 도관 뜰 한가운데의 거대 청동 렌즈, 그 아래로 장기→조직→세포 확대 하강. 겉모습만 만든다.
실행: blender -b -P anatomy_sanctum.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1855)

def glow(n, c, k, alpha=1.0, rough=0.6):
    m = mat(n, c, rough); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k; b.inputs['Alpha'].default_value = alpha
    return m
TILE = mat('InkTile', '#4A4A42', 0.5); EAVE = mat('Eave', '#34322C'); RIDGE = mat('RidgeInk', '#26251F', 0.6); WHITE = mat('Hanji', '#EDE7D8', 0.9)
WOOD = mat('DarkWood', '#5A4232', 0.7); WOOD2 = mat('Wood', '#7A5A40', 0.7); STONE = mat('Stone', '#CFC9BA'); STONE2 = mat('StoneShade', '#A9A393'); PAVE = mat('Paving', '#B7AE98', 1.0)
LAND = mat('Land', '#7F9462', 1.0); PINE = mat('Pine', '#2F5E44'); BAMBOO = mat('Bamboo', '#7E9A4A'); ROCK = mat('Rock', '#7C7C74', 1.0)
BRONZE = mat('Bronze', '#8A6A3A', 0.38, 0.75); BRONZE2 = mat('BronzeDark', '#5E4626', 0.45, 0.7); GOLD = mat('Gold', '#CDA24A', 0.35, 0.8)
LENS = glow('LensGlass', '#BFE3DE', 0.12, 0.15, 0.03); SHINE = glow('LensShine', '#FFFFFF', 0.6, 0.4, 0.1)
PITW = mat('PitWall', '#2E3A3C', 0.9); PITF = mat('PitFloor', '#1F2A2E', 0.9)
TEAL = glow('TealGlow', '#5FD8D0', 1.6); PINKG = glow('CellPink', '#E8A0B8', 0.7); NUCLEUS = glow('Nucleus', '#B0508C', 0.9); DNA = glow('Chromatin', '#F4D0E4', 1.2)
MEMBRANE = glow('Membrane', '#9FE4DC', 0.25, 0.22, 0.2); MITO = glow('Mito', '#E8824A', 0.9); MITO2 = glow('MitoFold', '#FFD09A', 1.2); ER = glow('ER', '#7FA8E8', 0.8); GOLGI = glow('Golgi', '#E8D060', 0.8)
TIS1 = glow('Tissue1', '#D77F98', 0.35); TIS2 = glow('Tissue2', '#E8A0B8', 0.45); TIS3 = glow('Tissue3', '#B86A8C', 0.3)
HEART = glow('Heart', '#B8403C', 0.35); VESSEL = glow('VesselBlue', '#4E6FB8', 0.35); LUNG = glow('Lung', '#E89A9A', 0.35); BRAIN = glow('Brain', '#E6B8B0', 0.3)
LIVER = glow('Liver', '#8E4A3A', 0.3); KIDNEY = glow('Kidney', '#A8523E', 0.35); STOM = glow('Stomach', '#D88878', 0.3)
WIN = glow('Window', '#F6D590', 0.6)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def P(rad, a, z): return (rad*math.cos(a), rad*math.sin(a), z)
def ring(name, r0, z0, r1, z1, m, n=128):
    v = [P(r0, 2*math.pi*i/n, z0) for i in range(n)] + [P(r1, 2*math.pi*i/n, z1) for i in range(n)]
    obj(name, v, [(i, (i+1) % n, n + (i+1) % n, n + i) for i in range(n)], m)
def ball(c, rx, rz, m, seg=20, name='ball'):
    lathe(name, (c[0], c[1], c[2] - rz), [(rx*math.sin(math.pi*i/10) + 0.01, rz*(1 - math.cos(math.pi*i/10))) for i in range(11)], m, seg)
def circle(rad, z, n=96): return [P(rad, 2*math.pi*i/n, z) for i in range(n + 1)]

# ═════ 땅과 지하 (렌즈 반지름 58) ═════
R = 58.0
ring('paving', 122, 0, R + 4, 0, PAVE); ring('land', 290, 0, 122, 0, LAND); ring('skirt', 292, -5, 290, 0, ROCK)
ring('lip', R + 4, 0, R, 0, BRONZE2)
# 1단: 장기
ring('w1', R, 0, R, -14, PITW); ring('f1', R, -14, 44, -14, PITF)
# 2단: 조직
ring('w2', 44, -14, 44, -28, PITW); ring('f2', 44, -28, 28, -28, PITF)
# 3단: 세포
ring('w3', 28, -28, 28, -46, PITW); ring('f3', 28, -46, 0.01, -46, PITF)
for rad, z in ((R - 0.3, -13.6), (43.7, -27.6), (27.7, -45.4), (R - 0.3, -1.5), (43.7, -15.5), (27.7, -29.5)):
    tube('trim', circle(rad, z), 0.35, TEAL, 5)

# ── 장기: 심장·폐·뇌·간·위·콩팥 ──
def heart(x, y, z):
    lathe('heart', (x, y, z + 1), [(0.2, 0), (2.6, 2.2), (4.0, 5.0), (3.4, 7.2), (1.4, 8.0), (0.2, 7.6)], HEART, 16)
    tube('aorta', [(x - 1, y, z + 8), (x - 1, y, z + 11), (x + 1, y, z + 12), (x + 3, y, z + 11), (x + 3.4, y, z + 7)], 1.0, HEART, 8)
    tube('vein', [(x + 1.6, y - 1, z + 8), (x + 2.0, y - 1.6, z + 12.5)], 0.85, VESSEL, 8)
    for s in (-1, 1): tube('cor', [(x, y - 3.9, z + 7.5), (x + s*1.4, y - 4.1, z + 5.5), (x + s*2.0, y - 3.2, z + 3.4)], 0.28, VESSEL, 5)
def lungs(x, y, z):
    for s in (-1, 1): lathe('lung', (x + s*2.8, y, z + 1), [(0.4, 0), (2.5, 0.8), (2.6, 3.4), (2.0, 6.0), (0.8, 8.0), (0.1, 8.6)], LUNG, 16)
    tube('trachea', [(x, y, z + 11), (x, y, z + 7)], 0.8, WHITE, 8)
    for s in (-1, 1): tube('bronchus', [(x, y, z + 7), (x + s*2.0, y - 2.2, z + 5), (x + s*3.2, y - 2.4, z + 3.4)], 0.45, WHITE, 6)
def brain(x, y, z):
    ball((x, y, z + 5), 4.4, 3.4, BRAIN)
    for k in range(9):
        a = -1.2 + 0.3*k
        tube('gyrus', [(x + 4.5*math.sin(a) + 0.5*math.sin(t*9 + k), y - 4.5*math.cos(t)*math.cos(a), z + 5 + 3.5*math.sin(t)*math.cos(a)) for t in [math.pi*i/14 for i in range(15)]], 0.55, BRAIN, 6)
    tube('stem', [(x, y + 1, z + 2.5), (x, y + 1.6, z + 0.5)], 1.0, BRAIN, 8)
def liver(x, y, z):
    ball((x, y, z + 3.4), 5.0, 2.6, LIVER); ball((x + 3.4, y, z + 3.0), 3.0, 1.8, LIVER); tube('bile', [(x + 1, y - 4, z + 3), (x + 2, y - 4.5, z + 1)], 0.5, MITO, 6)
def stomach(x, y, z):
    pts = [(x - 0.5, y, z + 10), (x - 0.5, y, z + 7.5), (x + 2.2, y, z + 6), (x + 2.4, y, z + 3.4), (x, y, z + 2.4), (x - 3.2, y, z + 3.6)]
    tube('gullet', pts[:2], 0.7, STOM, 8); tube('stom', pts[1:5], 2.2, STOM, 12); tube('duod', pts[4:], 0.9, STOM, 8)
    ball((x + 2.3, y, z + 4.4), 2.8, 2.8, STOM)
def kidney(x, y, z):
    for s in (-1, 1):
        tube('kid', [(x + s*(2.4 + 1.4*math.sin(t)), y, z + 5.5 - 2.6*math.cos(t)) for t in [math.pi*i/10 for i in range(11)]], 1.5, KIDNEY, 10)
        tube('ureter', [(x + s*2.6, y, z + 5.5), (x + s*0.8, y, z + 4), (x + s*0.6, y, z + 0.6)], 0.35, GOLGI, 6)
for i, organ in enumerate((heart, lungs, brain, liver, stomach, kidney)*2):
    a = 2*math.pi*(i + 0.5)/12
    x, y, z = P(51, a, -14)
    lathe('stand', (x, y, z), [(5.6, 0), (5.0, 0.8)], BRONZE, 16, False)
    b = mark(); organ(0, 0, 0)
    transform(b, Matrix.Translation((x, y, z + 0.6)) @ Matrix.Rotation(a + math.pi/2, 4, 'Z') @ Matrix.Scale(1.3, 4))

# ── 조직: 벌집처럼 맞붙은 세포 기둥, 저마다 핵 ──
S = 2.7
for i in range(-20, 21):
    for j in range(-20, 21):
        x, y = S*1.5*i, S*math.sqrt(3)*(j + i/2)
        d = math.hypot(x, y)
        if not 31 < d < 41.5: continue
        h = 3.0 + 2.2*math.sin(x*0.13)*math.cos(y*0.11) + r.uniform(0, 1.0)
        pts = [(x + S*0.92*math.cos(k*math.pi/3), y + S*0.92*math.sin(k*math.pi/3)) for k in range(6)]
        obj('tcell', [(px, py, -28) for px, py in pts] + [(px, py, -28 + h) for px, py in pts],
            [(k, (k+1) % 6, 6 + (k+1) % 6, 6 + k) for k in range(6)] + [tuple(range(6, 12))], r.choice((TIS1, TIS2, TIS3)))
        ball((x, y, -28 + h + 0.2), 0.8, 0.45, NUCLEUS, 8, 'tnuc')

# ── 세포 하나 (가장 크게 확대) ──
ball((0, 0, -37), 24, 8.5, MEMBRANE, 48, 'membrane')
tube('memrim', circle(24, -37), 0.7, TEAL, 8)
ball((0, 0, -36), 8.0, 6.0, NUCLEUS, 32, 'nucleus'); ball((2.0, -1.5, -30.6), 2.2, 1.6, DNA, 16, 'nucleolus')
for k in range(5):
    a0 = 2*math.pi*k/5
    tube('chrom', [(5.6*math.cos(a0 + 0.35*i) + 0.8*math.sin(i*2.1), 5.6*math.sin(a0 + 0.35*i) + 0.8*math.cos(i*1.7), -31.4 + 0.9*math.sin(i*1.3 + k)) for i in range(6)], 0.4, DNA, 6)
for rad, a0, a1 in ((10.0, 0.3, 2.3), (11.8, 0.5, 2.5), (13.6, 0.8, 2.2)):                   # 소포체
    tube('er', [((rad + 0.7*math.sin(9*t))*math.cos(t), (rad + 0.7*math.sin(9*t))*math.sin(t), -36.0) for t in [a0 + (a1 - a0)*i/40 for i in range(41)]], 0.8, ER, 8)
for k in range(5):                                                                              # 골지체
    tube('golgi', [((-15 - 1.1*k + 0.12*u*u)*1.0, u, -35.5) for u in [-5 + 0.5*i for i in range(int((10 - k)*2) - 1)]], 0.55, GOLGI, 8)
for x, y, rz in ((13, -9, 0.6), (-3, -17, 0.1), (16, 6, 2.0), (-10, -12, -0.7), (4, 18, 0.2)):   # 미토콘드리아
    b = mark()
    ball((0, 0, 0), 2.2, 1.6, MITO, 16, 'mito')
    for o in set(bpy.context.scene.objects) - b: o.matrix_basis = Matrix.Scale(2.0, 4, (1, 0, 0)) @ o.matrix_basis
    tube('crista', [(-3.4 + 0.5*i, 1.2*(-1)**i, 1.7) for i in range(15)], 0.22, MITO2, 5)
    transform(b, Matrix.Translation((x, y, -34)) @ Matrix.Rotation(rz, 4, 'Z'))
for _ in range(26):
    a, d = r.uniform(0, 2*math.pi), r.uniform(10, 20)
    ball((d*math.cos(a), d*math.sin(a), r.uniform(-38, -33)), 0.7, 0.7, r.choice((PINKG, TEAL)), 8, 'vesicle')

# ═════ 거대 렌즈: 청동 테, 눈금, 살짝 볼록한 유리 ═════
lens = [P((R - 1)*math.sin(math.pi/2*j/10) + 0.01, 2*math.pi*i/96, 1.2 + 5.0*math.cos(math.pi/2*j/10)) for j in range(11) for i in range(96)]
obj('lens', lens, [(j*96 + i, j*96 + (i+1) % 96, (j+1)*96 + (i+1) % 96, (j+1)*96 + i) for j in range(10) for i in range(96)], LENS)
for o in bpy.context.scene.objects:
    if o.name.startswith('lens'):
        for f in o.data.polygons: f.use_smooth = True
def arc_shine(frac, a0, a1, th):                              # 볼록한 유리 위의 반사광: 렌즈로 읽히게
    rad = (R - 1)*math.sin(math.pi/2*frac); z = 1.2 + 5.0*math.cos(math.pi/2*frac) + 0.25
    n = 30
    for i in range(n):
        t0, t1 = a0 + (a1 - a0)*i/n, a0 + (a1 - a0)*(i + 1)/n
        tube('shine', [P(rad, t0, z), P(rad, t1, z)], th*math.sin(math.pi*(i + 0.5)/n), SHINE, 6)
arc_shine(0.86, math.radians(100), math.radians(172), 1.5); arc_shine(0.74, math.radians(112), math.radians(155), 0.8); arc_shine(0.88, math.radians(292), math.radians(328), 0.9)
for rad, z, th, m in ((R - 0.4, 1.6, 1.5, BRONZE), (R + 3.6, 1.2, 1.2, BRONZE), (R + 1.6, 2.2, 0.55, GOLD), (R + 7.5, 0.5, 0.5, BRONZE2)):
    tube('rim', circle(rad, z, 160), th, m, 10)
ring('rimface', R + 3.6, 1.6, R - 0.4, 1.9, BRONZE2, 160)
for i in range(120):
    a = 2*math.pi*i/120; big = i % 10 == 0
    tube('tick', [P(R + 0.2, a, 2.5), P(R + (3.4 if big else 2.0), a, 2.5)], 0.35 if big else 0.18, GOLD, 4)
for i in range(8):
    a = 2*math.pi*(i + 0.5)/8
    x, y, _ = P(R + 4.5, a, 0)
    lathe('knob', (x, y, 0), [(3.4, 0), (3.0, 3.2), (1.6, 4.0), (2.2, 5.6), (0.4, 7.4)], BRONZE, 12)

# ═════ 도관 건물 ═════
def roof(cx, cy, z, hw, hd, h, lift, ribs=8, top=None):
    b = mark()
    tw, td = top if top else (max(0.6, hw - hd*0.9), 0.5)
    curved_roof('roof', z, hw, hd, tw, td, h, lift, TILE, EAVE, RIDGE, ribs=ribs)
    if not top: tube('ridge', [(-tw - 0.8, 0, z + h + 0.9), (-tw, 0, z + h + 0.3), (tw, 0, z + h + 0.3), (tw + 0.8, 0, z + h + 0.9)], 0.55, RIDGE, 6)
    transform(b, Matrix.Translation((cx, cy, 0)))
def post(x, y, z, h, rad=0.6): lathe('post', (x, y, z), [(rad*1.4, 0), (rad*1.4, 0.4), (rad, 0.7), (rad*0.92, h)], WOOD, 8)
def storey(w, d, z, h):
    box('wall', (0, 0.6, z + h/2), (w - 1.4, d - 2.6, h), WHITE)
    n = max(3, int(w//7))
    for i in range(n + 1):
        x = -w/2 + 0.8 + (w - 1.6)*i/n
        post(x, -d/2 + 0.6, z, h); post(x, d/2 - 0.4, z, h)
    for i in range(n):
        x = -w/2 + 0.8 + (w - 1.6)*(i + 0.5)/n; ww = (w - 1.6)/n - 1.8; y = -d/2 + 1.85
        box('win', (x, y, z + h*0.5), (ww, 0.25, h*0.6), WIN)
        for k in (-0.25, 0.25): box('mul', (x + k*ww, y - 0.18, z + h*0.5), (0.2, 0.12, h*0.6), WOOD)
    box('beam', (0, -d/2 + 0.6, z + h + 0.3), (w, 0.7, 0.7), WOOD2)
def hall(cx, cy, w, d, h, tiers=1, face=0.0):
    b = mark()
    box('base', (0, 0, 1.2), (w + 6, d + 6, 2.4), STONE)
    for i in range(4): box('step', (0, -d/2 - 3.4 - 0.9*i, 2.0 - 0.55*i), (w*0.3, 1.0, 0.6), STONE2)
    z, ww, dd = 2.4, w, d
    for t in range(tiers):
        hh = h*(1 if t == 0 else 0.7)
        storey(ww, dd, z, hh)
        last = t == tiers - 1
        nw, nd = ww*0.76, dd*0.72
        roof(0, 0, z + hh + 0.6, ww/2 + 3.4, dd/2 + 3.4, dd*0.36 + 1.2 if last else 4.2, 2.2, int(ww//3.5), None if last else (nw/2, nd/2))
        z += hh + 4.6; ww, dd = nw, nd
    transform(b, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(face, 4, 'Z'))

hall(0, 100, 76, 28, 13, 3)                                   # 북쪽 본전 (3중 지붕)
for sx in (-1, 1):
    hall(sx*56, 100, 26, 18, 9, 1)
    hall(sx*102, 34, 46, 17, 9.5, 2, sx*math.pi/2)            # 동·서 배전
    hall(sx*102, -34, 36, 15, 8, 1, sx*math.pi/2)
    hall(sx*82, -82, 14, 14, 9, 3, -sx*math.pi/4)             # 종루·고루
    hall(sx*52, -112, 34, 11, 7, 1)
hall(0, -112, 36, 16, 10, 2)                                  # 정문
box('door', (0, -120.2, 7.4), (10, 1.6, 10), RIDGE)
for x in (-6, 6): post(x, -121.4, 2.4, 10, 1.1)
box('gplq', (0, -121.2, 13.6), (12, 0.5, 2.2), GOLD)
box('road', (0, -170, 0.25), (16, 92, 0.4), STONE2); box('inroad', (0, -84, 0.25), (16, 36, 0.4), STONE)
for sx in (-1, 1):                                            # 낮은 담
    for x0, y0, x1, y1 in ((sx*70, -116, sx*126, -116), (sx*126, -116, sx*126, 122), (sx*126, 122, 0, 122)):
        L = math.hypot(x1 - x0, y1 - y0); rz = math.atan2(y1 - y0, x1 - x0)
        for zz, size, m in ((3.0, (L, 2.0, 6.0), WHITE), (6.3, (L, 3.4, 0.7), TILE), (7.0, (L, 1.6, 0.8), RIDGE)):
            o = box('cwall', (0, 0, 0), size, m); o.location = ((x0 + x1)/2, (y0 + y1)/2, zz); o.rotation_euler = (0, 0, rz)

# ═════ 소나무·대숲·바위 ═════
def bamboo(x, y):
    for _ in range(7):
        bx, by = x + r.uniform(-5, 5), y + r.uniform(-5, 5); h = r.uniform(12, 20)
        tube('culm', [(bx, by, 0), (bx + r.uniform(-1, 1), by, h)], 0.35, BAMBOO, 5)
        for k in range(3): lathe('bleaf', (bx, by, h - 3.5*k - 1), [(2.0 - 0.3*k, 0), (0.1, 1.6)], BAMBOO, 5, False)
def pine(x, y, s):
    tube('ptrunk', [(x, y, 0), (x + s, y, 5*s), (x - s, y, 9*s), (x + 0.5*s, y, 13*s)], 0.9*s, WOOD, 6)
    for z, rad in ((7*s, 6*s), (10.5*s, 4.8*s), (13.5*s, 3.4*s)):
        lathe('needles', (x, y, z), [(rad, 0), (rad*0.6, 1.2*s), (0.1, 3.0*s)], PINE, 9, False)
for x, y in ((-76, 58), (76, 58), (-70, -50), (70, -50), (-42, 72), (42, 72)): pine(x, y, 1.35)
for _ in range(170):
    a, d = r.uniform(0, 2*math.pi), r.uniform(152, 262)
    x, y = d*math.cos(a), d*math.sin(a)
    if y < -100 and abs(x) < 45: continue
    if r.random() < 0.5: bamboo(x, y)
    else: pine(x, y, r.uniform(0.9, 1.9))
for _ in range(45):
    a, d = r.uniform(0, 2*math.pi), r.uniform(135, 270)
    x, y = d*math.cos(a), d*math.sin(a); s = r.uniform(1.5, 4)
    if y < -100 and abs(x) < 24: continue
    lathe('rock', (x, y, -0.4), [(s, 0), (s*0.85, s*0.8), (s*0.3, s*1.5)], ROCK, 7, False)

def preview():                                                # 미리보기 전용: 바깥 바닥과 지하 조명(FBX에는 안 들어감)
    ring('far', 1500, -0.2, 289, -0.2, LAND)
    for x, y, z, c, e in ((0, 0, -20, '#BFF4EC', 14000), (30, -30, -6, '#FFE6D0', 7000), (-30, -30, -6, '#FFE6D0', 7000), (30, 30, -6, '#FFE6D0', 7000), (-30, 30, -6, '#FFE6D0', 7000)):
        l = bpy.data.lights.new('pl', 'POINT'); l.energy = e; l.color = srgb(c)[:3]; l.shadow_soft_size = 4
        o = bpy.data.objects.new('pl', l); o.location = (x, y, z); bpy.context.scene.collection.objects.link(o)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-270, -350, 390), (0, -6, -8), 56),
         ('gate', (-6.0, -330.0, 285.0), (0, -8, -12), 55)]
export_and_render('AnatomySanctum', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, after_export=preview)
