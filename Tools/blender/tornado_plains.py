"""토네이도 정령의 영혼 평원 (대기 부족): 수십 개의 회오리와 한가운데의 거대하고 고요한 눈. 겉모습만 만든다.
실행: blender -b -P tornado_plains.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1735)

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
def veil(name, color, alpha, power):
    m = glow(name, color, power); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
    return m
WIND = veil('HallWind', '#C9CDD3', 0.2, 0.25); RIB = veil('HallRibbon', '#E4E8EE', 0.62, 0.35); DUST = veil('HallDust', '#B9AC8C', 0.5, 0.1)
EYE = veil('NeonEyeWall', '#D8ECF6', 0.26, 0.55); EYELINE = veil('NeonEyeLine', '#EAF8FF', 0.3, 0.8); LIGHT = glow('NeonAltar', '#CFF4FF', 4.0)
EYEDARK = veil('HallEyeDark', '#2E333D', 0.93, 0.0); STREAK = mat('EyeStreak', '#5A6270', 1.0)
CLOUD = mat('Storm', '#3A414D', 1.0); CLOUD2 = mat('StormDark', '#434955', 1.0)
GRASS = mat('Grass', '#4A6E46'); GRASS2 = mat('GrassDry', '#7A8048'); EARTH = mat('Earth', '#6E5A44'); CRACK = mat('Crack', '#141210'); ROCK = mat('Rock', '#77726A')
HIDE = mat('Hide', '#E3D2AE'); HIDE2 = mat('Hide2', '#C9A878'); WOOD = mat('Wood', '#5A4030'); RED = mat('Red', '#A8432F'); TEAL = mat('Teal', '#2F8A8A'); YELLOW = mat('Yellow', '#D9A62E')
VINE = mat('Vine', '#5E8A3A'); FIRE = glow('NeonFire', '#FF9A38', 4.0)

def ball(x, y, z, r, m, seg=10, sz=1.0, smooth=True):
    lathe('ball', (x, y, z - r*sz), [(r*math.sin(math.pi*i/8) + 0.02, (r - r*math.cos(math.pi*i/8))*sz) for i in range(9)], m, seg, smooth)

# ═════ 작은 회오리: 비틀거리며 감아 도는 띠 ═════
def tornado(x, y, h, rt, rb, lean, phase):
    def axis(t): return (x + lean*math.sin(t*math.pi*1.4 + phase)*t, y + lean*0.6*math.sin(t*math.pi*2.1 + phase*1.7)*t)
    def rad(t): return rb + (rt - rb)*t**1.7
    seg, n = 16, 14; v = []
    for j in range(n + 1):
        t = j/n; ax, ay = axis(t)
        v += [(ax + rad(t)*math.cos(2*math.pi*i/seg), ay + rad(t)*math.sin(2*math.pi*i/seg), 0.3 + h*t) for i in range(seg)]
    obj('funnel', v, [(j*seg + i, j*seg + (i+1) % seg, (j+1)*seg + (i+1) % seg, (j+1)*seg + i) for j in range(n) for i in range(seg)], WIND, True)
    turns = 2.6; m = 60
    for k in range(3):                                    # 나선 띠
        pts = []
        for j in range(m + 1):
            t = j/m; a = phase + k*2*math.pi/3 + t*turns*2*math.pi; ax, ay = axis(t); r = rad(t)*1.04
            w = h*0.022*math.sin(math.pi*min(0.97, t*0.94 + 0.03))
            pts.append(((ax + r*math.cos(a), ay + r*math.sin(a), 0.3 + h*t - w), (ax + r*math.cos(a), ay + r*math.sin(a), 0.3 + h*t + w)))
        obj('ribbon', [p[0] for p in pts] + [p[1] for p in pts], [(j, j+1, m+1+j+1, m+1+j) for j in range(m)], RIB, True)
    for i in range(3):                                    # 밑동의 먼지
        r = rb*(2.2 + i*1.3)
        tube('dust', [(x + r*math.cos(a*0.3 + i*2 + phase), y + r*math.sin(a*0.3 + i*2 + phase), 0.5 + 0.12*a) for a in range(15)], rb*0.22, DUST, 5)

placed = []
def free(x, y, d):
    if math.hypot(x, y) < 58 or (abs(x) < 30 and y < 0): return False
    return all(math.hypot(x - a, y - b) > d for a, b in placed)
tries = 0
while len(placed) < 30 and tries < 3000:
    tries += 1
    x, y = random.uniform(-160, 160), random.uniform(-110, 150)
    if not free(x, y, 30): continue
    placed.append((x, y))
    far = math.hypot(x, y)/190
    h = random.uniform(24, 44) + 16*far
    tornado(x, y, h, random.uniform(6, 10), random.uniform(0.8, 1.6), random.uniform(3, 7), random.uniform(0, 6.28))

# ═════ 중앙의 눈: 거대하고 곧게 선 고요한 벽. 앞은 트여 있다 ═════
ER = 30.0
def ewall(t): return ER*(1.0 + 0.04*math.sin(math.pi*t)) + 34*t**4
seg, n, EH = 48, 24, 138.0; v = []; f = []
for j in range(n + 1):
    t = j/n
    v += [(ewall(t)*math.cos(2*math.pi*i/seg), ewall(t)*math.sin(2*math.pi*i/seg), 0.3 + EH*t) for i in range(seg)]
for j in range(n):
    for i in range(seg):
        deg = (i + 0.5)*360/seg
        if abs(deg - 270) < 34 and j/n < 0.24 - 0.17*(abs(deg - 270)/34)**2: continue      # 정면의 아치형 틈
        f.append((j*seg + i, j*seg + (i+1) % seg, (j+1)*seg + (i+1) % seg, (j+1)*seg + i))
obj('eyewall', v, f, EYEDARK, True)
for k in range(14):                                       # 감아 올라가는 바람결
    a0 = 2*math.pi*k/14; pts = []
    for j in range(61):
        t = 0.24 + 0.76*j/60; an = a0 + t*7.0; r = ewall(t)*1.015
        pts.append((r*math.cos(an), r*math.sin(an), 0.3 + EH*t))
    tube('calm', pts, 0.55 if k % 2 else 0.95, STREAK, 6)
tube('arch', [(ER*1.02*math.cos(math.radians(270 + d)), ER*1.02*math.sin(math.radians(270 + d)), 0.3 + EH*(0.24 - 0.17*(d/34.0)**2)) for d in range(-34, 35, 4)], 0.55, EYELINE, 8)
# 제단과 토템
for r, z, h, m in ((20, 0, 1.6, ROCK), (15, 1.6, 1.6, HIDE2), (10, 3.2, 1.6, ROCK)): lathe('altar', (0, 0, z), [(r, 0), (r - 0.8, h)], m, 24, False)
lathe('bowl', (0, 0, 4.8), [(1.6, 0), (4.0, 2.2)], ROCK, 16, False); ball(0, 0, 8.6, 2.4, LIGHT, 16)
tube('shaft', [(0, 0, 9), (0, 0, 70)], 0.5, EYELINE, 8)
for i in range(3): tube('spin', [((3 + i*1.6)*math.cos(2*math.pi*j/32), (3 + i*1.6)*math.sin(2*math.pi*j/32), 9 + 3.5*i) for j in range(33)], 0.18, LIGHT, 5)

def totem(x, y, h):
    colors = (RED, TEAL, YELLOW, WOOD); seg_h = h/4
    for k in range(4):
        z = seg_h*k; m = colors[(k + int(abs(x))) % 4]
        lathe('tot', (x, y, z), [(1.3, 0), (1.55, seg_h*0.5), (1.3, seg_h*0.96)], m, 8, False)
        for dx in (-0.6, 0.6): ball(x + dx, y - 1.45, z + seg_h*0.66, 0.3, HIDE, 6)
        box('beak', (x, y - 1.7, z + seg_h*0.36), (0.9, 0.9, 0.55), YELLOW)
    for sx in (-1, 1):
        obj('wing', [(x + sx*1.1, y, h - 1.6), (x + sx*5.6, y, h + 0.4), (x + sx*4.6, y, h - 1.4), (x + sx*3.0, y, h - 2.4), (x + sx*1.1, y, h - 3.0)], [(0, 1, 2), (0, 2, 3), (0, 3, 4)], RED if sx < 0 else TEAL)
    ball(x, y, h + 0.9, 1.1, WOOD, 8)
for a in (210, 330, 30, 90, 150): totem(24*math.cos(math.radians(a)), 24*math.sin(math.radians(a)), 14)

# ═════ 머리 위의 거대한 먹구름 ═════
before = set(bpy.context.scene.objects)
def puff(a, r, size):
    ball(r*math.cos(a), r*math.sin(a), 146 - (r - 50)*0.1 + random.uniform(-2, 2), size, CLOUD, 12, 0.6)
for i in range(70): puff(2*math.pi*i/70, random.uniform(54, 68), random.uniform(13, 18))        # 눈 둘레의 고리
for arm in range(4):                                                                              # 감아 도는 팔
    for i in range(30):
        t = i/29; a = arm*math.pi/2 + t*2.1
        puff(a + random.uniform(-0.06, 0.06), 64 + 78*t, (20 - 9*t)*random.uniform(0.8, 1.2))
        if i % 3 == 0: puff(a + random.uniform(-0.1, 0.1), 64 + 78*t + random.uniform(-7, 7), (13 - 5*t))
puffs = list(set(bpy.context.scene.objects) - before)
bpy.ops.object.select_all(action='DESELECT')
for o in puffs: o.select_set(True)
bpy.context.view_layer.objects.active = puffs[0]
bpy.ops.object.convert(target='MESH'); bpy.ops.object.join()
storm = bpy.context.view_layer.objects.active; storm.name = 'storm'
rm = storm.modifiers.new('remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 3.2; rm.use_smooth_shade = True
sm = storm.modifiers.new('smooth', 'SMOOTH'); sm.factor = 0.8; sm.iterations = 2
tx = bpy.data.textures.new('puffnoise', 'CLOUDS'); tx.noise_scale = 11.0
dp = storm.modifiers.new('displace', 'DISPLACE'); dp.texture = tx; dp.strength = 7.0; dp.mid_level = 0.5
de = storm.modifiers.new('decimate', 'DECIMATE'); de.ratio = 0.45

# ═════ 초원의 협곡 균열선 세 줄기 ═════
def crack(angle, length, wig):
    a = math.radians(angle); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))
    n = 26; mid = []
    off = 0.0
    for i in range(n + 1):
        t = i/n; off += random.uniform(-wig, wig); off *= 0.85
        mid.append(d*(36 + length*t) + s*(off + 7*math.sin(t*7)*t))
    w = [max(0.3, 4.5*(1 - i/n))*random.uniform(0.75, 1.25) for i in range(n + 1)]
    L = [mid[i] + s*w[i] for i in range(n + 1)]; R = [mid[i] - s*w[i] for i in range(n + 1)]
    obj('crack', [(p.x, p.y, 0.12) for p in L] + [(p.x, p.y, 0.12) for p in R], [(i, i+1, n+1+i+1, n+1+i) for i in range(n)], CRACK)
    for side, pts in ((1, L), (-1, R)):
        tube('lip', [(p.x, p.y, 0.25) for p in pts], 0.9, EARTH, 5)
        for p in pts[1::3]:
            q = p + s*side*random.uniform(1, 3)
            lathe('stone', (q.x, q.y, -0.2), [(random.uniform(0.9, 2.2), 0), (0.3, random.uniform(1.0, 2.6))], ROCK, 6, False)
crack(195, 135, 3.0); crack(-18, 140, 3.0); crack(92, 125, 3.0)

# ═════ 진입: 티피 야영지와 토템 길 ═════
for y in range(-150, -28, 6): box('path', (random.uniform(-0.5, 0.5), y, 0.12), (11 + random.uniform(-1, 1), 5.6, 0.22), EARTH)
def tipi(x, y, r, h):
    seg = 12; top = (x, y, h*0.86)
    v = [(x + r*math.cos(2*math.pi*i/seg), y + r*math.sin(2*math.pi*i/seg), 0) for i in range(seg)] + [(x + r*0.1*math.cos(2*math.pi*i/seg), y + r*0.1*math.sin(2*math.pi*i/seg), h*0.86) for i in range(seg)]
    door = int(random.uniform(8, 9.99))
    obj('tipi', v, [(i, (i+1) % seg, (i+1) % seg + seg, i + seg) for i in range(seg) if i != door], HIDE)
    obj('tdoor', [v[door], v[(door+1) % seg], tuple(Vector(v[door]).lerp(Vector(v[door+seg]), 0.45)), tuple(Vector(v[(door+1) % seg]).lerp(Vector(v[(door+1) % seg + seg]), 0.45))], [(0, 1, 3, 2)], CRACK)
    for f, m in ((0.1, RED), (0.2, TEAL), (0.62, YELLOW)):
        rr = r*(1 - 0.9*f/0.86) + 0.12
        tube('paint', [(x + rr*math.cos(2*math.pi*i/seg), y + rr*math.sin(2*math.pi*i/seg), h*f) for i in range(seg + 1)], 0.32, m, 4)
    for i in range(0, seg, 2):
        a = 2*math.pi*i/seg
        tube('pole', [(x + r*math.cos(a), y + r*math.sin(a), 0), (x - r*0.28*math.cos(a), y - r*0.28*math.sin(a), h*1.08)], 0.22, WOOD, 5)
for x, y, r, h in ((-30, -112, 7, 15), (-48, -86, 6, 13), (-26, -70, 5, 11), (30, -106, 8, 17), (50, -80, 6, 13), (27, -64, 5, 11), (-62, -122, 5, 11), (64, -118, 6, 12)):
    tipi(x, y, r, h)
for sx in (-1, 1):
    for y in (-132, -92, -52): totem(sx*10, y, 12)
for x, y in ((-24, -92), (24, -88)):
    for i in range(8): a = math.pi*i/4; ball(x + 2.2*math.cos(a), y + 2.2*math.sin(a), 0.5, 0.8, ROCK, 6, 0.7, False)
    lathe('camp', (x, y, 0.2), [(1.5, 0), (0.9, 2.0), (0.05, 4.6)], FIRE, 8)

# ═════ 풀과 토네이도 덩굴 ═════
for _ in range(900):
    x, y = random.uniform(-175, 175), random.uniform(-150, 165)
    if math.hypot(x, y) < 34 or (abs(x) < 8 and y < 0): continue
    m = random.choice((GRASS, GRASS, GRASS2))
    for k in range(3):
        dx, dy = random.uniform(-1.2, 1.2), random.uniform(-1.2, 1.2); hh = random.uniform(1.2, 2.8)
        obj('blade', [(x + dx - 0.35, y + dy, 0), (x + dx + 0.35, y + dy, 0), (x + dx + hh*0.45, y + dy, hh)], [(0, 1, 2)], m)
for _ in range(26):
    x, y = random.choice((-1, 1))*random.uniform(16, 90), random.uniform(-135, -36)
    r = random.uniform(1.0, 2.0)
    tube('vine', [(x + r*(1 - i/40)*math.cos(i*0.55), y + r*(1 - i/40)*math.sin(i*0.55), i*0.11) for i in range(36)], 0.28, VINE, 5)
    ball(x, y, 4.2, 0.5, HIDE, 6)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-230, -300, 190), (0, 0, 52), 42),
         ('gate', (-8.0, -222.0, 18.0), (0, 0, 66), 28)]
export_and_render('TornadoPlains', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#3C5A3E', night='storm')
