"""언더넷 심연 (해커 길드): 거대한 수직굴, 벽면에 얽힌 판자촌, 깨진 화면처럼 어긋난 집, 바이러스 버섯, 중계기 3개. 겉모습만 만든다.
실행: blender -b -P undernet_abyss.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix, noise

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1988)

def glow(n, c, k):
    m = mat(n, c, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
ROCK = [mat('Shaft%d' % i, c, 0.9) for i, c in enumerate(('#22274A', '#2B2852', '#1B1F3C'))]
SCRAP = [mat('Scrap%d' % i, c, 0.6, 0.3) for i, c in enumerate(('#252B4A', '#33244A', '#1C3450', '#2C2444', '#222C58'))]
ROOF = [mat('Tin%d' % i, c, 0.45, 0.5) for i, c in enumerate(('#3A4270', '#4E3464', '#2C4A66'))]
PLANK = mat('Plank', '#332E52'); CABLE = mat('Cable', '#1A1C28'); GROUND = mat('Surface', '#14162C', 0.8); STEM = mat('Stem', '#3A2C58')
BLUE = glow('NeonBlue', '#1E8CFF', 2.4); PINK = glow('NeonPink', '#FF2E9A', 2.4); WARM = glow('NeonWindow', '#FF7AC8', 2.2); ACID = glow('NeonVirus', '#35D8FF', 2.0); DEEP = glow('NeonDeep', '#5A1E8C', 0.9)

R0, DEPTH = 92.0, 270.0
def wr(a, z):                                                 # 굴 벽의 반지름(들쭉날쭉)
    return R0*(1 + 0.11*noise.noise(Vector((math.cos(a)*2.3, math.sin(a)*2.3, z*0.03))) + 0.05*noise.noise(Vector((math.cos(a)*7, math.sin(a)*7, z*0.09)))) - 0.12*(-z)
def P(a, z, inset=0.0):
    rr = wr(a, z) - inset; return Vector((rr*math.cos(a), rr*math.sin(a), z))

# ═════ 굴과 지면 ═════
COLS, ROWS = 96, 44
V = [tuple(P(2*math.pi*i/COLS, -DEPTH*j/ROWS)) for j in range(ROWS + 1) for i in range(COLS)]
F = [[] for _ in ROCK]
for j in range(ROWS):
    for i in range(COLS):
        k = int(abs(noise.noise(Vector((i*0.21, j*0.6, 3.0))))*9) % 3
        F[k].append((j*COLS + i, (j+1)*COLS + i, (j+1)*COLS + (i+1) % COLS, j*COLS + (i+1) % COLS))
for k, f in enumerate(F):
    used = sorted({v for q in f for v in q}); ix = {v: n for n, v in enumerate(used)}
    obj('shaft', [V[v] for v in used], [tuple(ix[v] for v in q) for q in f], ROCK[k])
far = [(250*math.cos(2*math.pi*i/COLS), 250*math.sin(2*math.pi*i/COLS), 0) for i in range(COLS)]
obj('surface', V[:COLS] + far, [(i, COLS + i, COLS + (i+1) % COLS, (i+1) % COLS) for i in range(COLS)], GROUND)
tube('lip', V[:COLS] + [V[0]], 1.2, ROCK[1], 6)
# 바닥: 어둠 속의 깨진 격자
bot = V[ROWS*COLS:]
obj('abyss', bot, [tuple(range(COLS))], mat('Black', '#05050A', 0.9))
BR = R0 - 0.12*DEPTH - 14
for u in range(-6, 7):
    h = math.sqrt(max(0.0, BR*BR - (u*10.0)**2))
    for horiz in (0, 1):
        v = -h
        while v < h:
            L = r.uniform(5, 18)
            a, b = (u*10.0, v), (u*10.0, min(h, v + L))
            if horiz: a, b = (a[1], a[0]), (b[1], b[0])
            off = r.choice((0.0, 0.0, 2.5, -2.5))
            tube('grid', [(a[0] + off, a[1], -DEPTH + 0.6), (b[0] + off, b[1], -DEPTH + 0.6)], 0.25, DEEP, 4)
            v += L + r.uniform(2, 7)

# ═════ 판자촌 ═════
def rbox(name, c, size, m, rz=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, m); o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def shack(a, z, w, h, d, glitch):
    b = set(bpy.context.scene.objects)
    # 지역 좌표: x = 벽에 나란한 방향, -y = 굴 안쪽
    body = r.choice(SCRAP); slices = 4 if glitch else 1
    for s in range(slices):
        off = r.choice((-3.2, -1.6, 1.8, 3.4)) if glitch and s % 2 else 0.0
        hh = h/slices
        rbox('wall', (off, -d/2, hh*(s + 0.5)), (w, d, hh - (0.25 if glitch else 0)), body)
        if glitch and s % 2:
            for sx in (-1, 1): rbox('tear', (off + sx*w/2, -d - 0.05, hh*(s + 0.5)), (0.5, 0.4, hh - 0.3), PINK if sx < 0 else BLUE)
    tilt = r.uniform(-0.16, 0.16)
    rbox('roof', (0, -d/2, h + 0.7), (w + 2.0, d + 2.2, 0.55), r.choice(ROOF), 0, r.uniform(-0.12, 0.05), tilt)
    for k in range(int(w//3.2)):
        if r.random() < 0.68:
            rbox('win', (-w/2 + 2.0 + 3.2*k, -d - 0.12, h*r.choice((0.34, 0.66))), (1.5, 0.2, 1.8), r.choice((WARM, BLUE, BLUE, PINK)))
    rbox('door', (w*0.3, -d - 0.1, 2.0), (2.0, 0.2, 4.0), CABLE)
    rbox('deck', (0, -d/2 - 1.6, -0.35), (w + 3.0, d + 3.2, 0.7), PLANK)
    for sx in (-1, 1):
        tube('brace', [(sx*w*0.4, -d*0.8, -0.6), (sx*w*0.4, 1.0, -h*1.1 - 2)], 0.45, PLANK, 6)
        tube('post', [(sx*(w/2 + 1.2), -d - 2.9, 0), (sx*(w/2 + 1.2), -d - 2.9, 2.6)], 0.2, PLANK, 4)
    tube('rail', [(-w/2 - 1.2, -d - 2.9, 2.6), (w/2 + 1.2, -d - 2.9, 2.6)], 0.18, PLANK, 4)
    if r.random() < 0.65:                                      # 처마 네온
        tube('eave', [(-w/2 - 1.0, -d - 1.2, h + 0.7 - (w/2 + 1.0)*math.sin(-tilt)), (w/2 + 1.0, -d - 1.2, h + 0.7 + (w/2 + 1.0)*math.sin(-tilt))], 0.26, r.choice((BLUE, PINK)), 4)
    if r.random() < 0.55:                                      # 네온 간판
        sx = r.choice((-1, 1)); c = r.choice((BLUE, PINK)); x, zz = sx*(w/2 + 0.9), h*0.6
        tube('sign', [(x - 0.9, -d - 1, zz - 2.6), (x + 0.9, -d - 1, zz - 2.6), (x + 0.9, -d - 1, zz + 2.6), (x - 0.9, -d - 1, zz + 2.6), (x - 0.9, -d - 1, zz - 2.6)], 0.3, c, 4)
        o2 = PINK if c is BLUE else BLUE
        tube('glyph', [(x - 0.4, -d - 1, zz + 1.8), (x + 0.4, -d - 1, zz + 0.9), (x - 0.4, -d - 1, zz), (x + 0.4, -d - 1, zz - 0.9), (x - 0.4, -d - 1, zz - 1.8)], 0.22, o2, 4)
    if r.random() < 0.35: tube('aerial', [(w*0.25, -d/2, h + 1), (w*0.25, -d/2, h + 6)], 0.15, CABLE, 4)
    q = P(a, z, -1.5)
    m = Matrix.Translation(q) @ Matrix.Rotation(a - math.pi/2, 4, 'Z')
    for o in set(bpy.context.scene.objects) - b: o.matrix_basis = m @ o.matrix_basis

LEVELS = (-12, -29, -46, -63, -80, -97, -113, -130, -147, -164, -181, -198, -216, -235)
decks = {}
for li, z in enumerate(LEVELS):
    a = r.uniform(0, 0.3); end = a + 2*math.pi - 0.14; prev = None
    while a < end:
        w = r.uniform(9, 16); rad = wr(a, z); da = (w + 3.6)/rad
        if r.random() < 0.83:
            zz = z + r.uniform(-4, 4); am = a + da/2
            shack(am, zz, w, r.uniform(6, 9.5), r.uniform(6, 10), r.random() < 0.14)
            decks.setdefault(li, []).append((am, zz))
        a += da + r.uniform(0.0, 0.06)
    for (a0, z0), (a1, z1) in zip(decks[li], decks[li][1:]):    # 이웃집 사이 판자 다리와 늘어진 전선
        p, q = P(a0, z0 - 0.3, 6.5), P(a1, z1 - 0.3, 6.5)
        tube('walk', [tuple(p), tuple(q)], 0.55, PLANK, 4)
        tube('walkneon', [(p.x, p.y, p.z + 0.8), (q.x, q.y, q.z + 0.8)], 0.22, BLUE if li % 2 else PINK, 4)
        mid = (P(a0, z0 + 8, 5) + P(a1, z1 + 8, 5))/2 + Vector((0, 0, -3.5))
        tube('wire', [tuple(P(a0, z0 + 8, 5)), tuple(mid), tuple(P(a1, z1 + 8, 5))], 0.14, CABLE, 4)
for li in range(len(LEVELS) - 1):                              # 층 사이 사다리
    for a, z in decks[li][::3]:
        lower = min(decks[li+1], key=lambda d: abs(d[0] - a))
        p, q = P(a, z - 0.5, 9), P(lower[0], lower[1] + 0.3, 9)
        side = Vector((-math.sin(a), math.cos(a), 0))*1.0
        for s in (-1, 1): tube('ladder', [tuple(p + side*s), tuple(q + side*s)], 0.18, PLANK, 4)
        for k in range(1, 9):
            c = p.lerp(q, k/9); tube('rung', [tuple(c - side), tuple(c + side)], 0.14, PLANK, 4)

# 굴을 가로지르는 처진 구름다리
def bridge(a0, a1, z, m):
    p, q = P(a0, z, 9), P(a1, z - 5, 9); n = 24
    pts = [p.lerp(q, i/n) + Vector((0, 0, -9*math.sin(math.pi*i/n))) for i in range(n + 1)]
    d = (q - p); side = Vector((-d.y, d.x, 0)).normalized()*2.4
    for i in range(n):
        a_, b_ = pts[i], pts[i].lerp(pts[i+1], 0.78)
        obj('slat', [tuple(a_ - side), tuple(a_ + side), tuple(b_ + side), tuple(b_ - side)], [(0, 1, 2, 3)], PLANK)
    for s in (-1, 1):
        tube('rope', [tuple(x + side*s + Vector((0, 0, 2.6))) for x in pts], 0.25, CABLE, 4)
        tube('deckrope', [tuple(x + side*s) for x in pts], 0.2, m, 4)
bridge(0.25, 2.5, -30, BLUE); bridge(2.9, 0.75, -66, PINK); bridge(3.55, 5.6, -92, BLUE); bridge(1.3, 3.9, -128, PINK); bridge(5.1, 1.9, -170, BLUE)

# 지상에서 벽을 타고 내려가는 굵은 전선
for i in range(18):
    a = 2*math.pi*i/18 + r.uniform(-0.1, 0.1); end = r.uniform(-90, -240)
    pts = [P(a, 0.8, -12), P(a, 0.8, 0.5)] + [P(a + 0.06*math.sin(k*1.7 + i), end*k/8, 1.0) for k in range(1, 9)]
    tube('trunk', [tuple(p) for p in pts], r.uniform(0.35, 0.8), CABLE, 5)

# ═════ 중계기 3개 ═════
for a, z, m in ((1.15, -18, BLUE), (2.3, -55, PINK), (0.55, -88, BLUE)):
    base = P(a, z, 15)
    tube('arm', [tuple(P(a, z - 6, -1)), tuple(base)], 0.9, SCRAP[0], 8)
    lathe('relaybase', (base.x, base.y, base.z), [(3.4, 0), (2.4, 1.6)], SCRAP[4], 12, False)
    tube('mast', [tuple(base), tuple(base + Vector((0, 0, 15)))], 0.6, ROOF[0], 8)
    for k, rr in enumerate((4.6, 3.4, 2.2)):
        tube('wave', [tuple(base + Vector((rr*math.cos(2*math.pi*i/32), rr*math.sin(2*math.pi*i/32), 7 + 3*k))) for i in range(33)], 0.3, m, 5)
    lathe('tip', (base.x, base.y, base.z + 15), [(0.05, 0), (1.4, 1.4), (0.05, 2.8)], m, 8, False)

# ═════ 바이러스 버섯 ═════
def mushroom(pos, h, cap):
    x, y, z = pos
    lit = r.choice((ACID, PINK))
    tube('stem', [(x, y, z), (x + h*0.08, y, z + h*0.55), (x, y, z + h)], h*0.11, STEM, 8)
    lathe('cap', (x, y, z + h - cap*0.2), [(cap, 0), (cap*0.9, cap*0.35), (cap*0.55, cap*0.68), (0.2, cap*0.8)], mat('CapSkin', '#2E1A52', 0.5), 14, True)
    tube('gill', [(x + cap*0.93*math.cos(2*math.pi*i/24), y + cap*0.93*math.sin(2*math.pi*i/24), z + h - cap*0.18) for i in range(25)], cap*0.07, lit, 5)
    for i in range(7):
        a = i*2.4; rr = cap*(0.3 + 0.08*(i % 4)); zz = z + h + cap*0.62 - rr*0.55
        tip = Vector((x + rr*math.cos(a), y + rr*math.sin(a), zz))
        out = Vector((math.cos(a), math.sin(a), 1.1)).normalized()*cap*0.36
        tube('spike', [tuple(tip), tuple(tip + out)], cap*0.045, lit, 4)
        lathe('spore', (tip.x + out.x, tip.y + out.y, tip.z + out.z - cap*0.1), [(0.05, 0), (cap*0.11, cap*0.1), (0.05, cap*0.2)], lit, 8, False)
for li, k in ((0, 2), (1, 6), (2, 3), (3, 8), (4, 1), (5, 4)):
    a, z = decks[li][k % len(decks[li])]
    q = P(a + 0.09, z - 2, 8); tube('ledge', [tuple(P(a + 0.09, z - 5, -1)), tuple(q)], 1.4, ROCK[1], 6)
    mushroom(tuple(q), r.uniform(7, 11), r.uniform(3.6, 5.4))
for _ in range(14):
    a = r.uniform(0, 2*math.pi); d = wr(a, 0) + r.uniform(9, 34)
    if abs(a - 1.5*math.pi) < 0.4: continue
    mushroom((d*math.cos(a), d*math.sin(a), 0), r.uniform(5, 13), r.uniform(2.5, 6))

# ═════ 지상: 가장자리 판잣집, 진입로, 승강 기중기 ═════
def topshack(a, dist):
    b = set(bpy.context.scene.objects); w, h, d = r.uniform(9, 15), r.uniform(6, 12), r.uniform(8, 11)
    body = r.choice(SCRAP)
    rbox('wall', (0, 0, h/2), (w, d, h), body); rbox('up', (r.uniform(-2, 2), 0, h + 3), (w*0.7, d*0.8, 6), r.choice(SCRAP), r.uniform(-0.2, 0.2))
    rbox('roof', (0, 0, h + 6.4), (w*0.8, d*0.95, 0.6), r.choice(ROOF), 0, 0.1, r.uniform(-0.15, 0.15))
    for k in range(int(w//3.4)):
        if r.random() < 0.7: rbox('win', (-w/2 + 2.2 + 3.4*k, -d/2 - 0.1, h*0.55), (1.5, 0.2, 1.8), r.choice((WARM, BLUE, BLUE, PINK)))
    c1 = r.choice((BLUE, PINK)); c2 = PINK if c1 is BLUE else BLUE
    tube('eave', [(-w/2 - 0.3, -d/2 - 0.4, h), (w/2 + 0.3, -d/2 - 0.4, h)], 0.32, c1, 4)
    tube('topneon', [(sx*w*0.4, sy*d*0.48, h + 6.8) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], 0.26, c2, 4)
    if r.random() < 0.6:                                       # 세로 네온 간판
        x = r.choice((-1, 1))*(w/2 + 1.2)
        tube('sign', [(x - 1.0, -d/2 - 0.6, 1.5), (x + 1.0, -d/2 - 0.6, 1.5), (x + 1.0, -d/2 - 0.6, 8.5), (x - 1.0, -d/2 - 0.6, 8.5), (x - 1.0, -d/2 - 0.6, 1.5)], 0.3, c2, 4)
        tube('glyph', [(x - 0.45, -d/2 - 0.6, 7.6), (x + 0.45, -d/2 - 0.6, 6.3), (x - 0.45, -d/2 - 0.6, 5.0), (x + 0.45, -d/2 - 0.6, 3.7), (x - 0.45, -d/2 - 0.6, 2.4)], 0.24, c1, 4)
    q = Vector((dist*math.cos(a), dist*math.sin(a), 0))
    m = Matrix.Translation(q) @ Matrix.Rotation(a - math.pi/2, 4, 'Z')
    for o in set(bpy.context.scene.objects) - b: o.matrix_basis = m @ o.matrix_basis
for i in range(26):
    a = 2*math.pi*i/26 + r.uniform(-0.05, 0.05)
    if abs(a - 1.5*math.pi) < 0.45: continue
    topshack(a, wr(a, 0) + r.uniform(8, 16))
    if i % 2: topshack(a + 0.1, wr(a, 0) + r.uniform(34, 62))
front = wr(1.5*math.pi, 0)
box('road', (0, -front - 75, 0.3), (15, 150, 0.5), PLANK)
for sx, m in ((-1, BLUE), (1, PINK)):
    box('edge', (sx*7.8, -front - 75, 0.6), (0.4, 150, 0.4), m)
    tube('leg', [(sx*9, -front - 6, 0), (sx*3, -front - 2, 30)], 1.0, SCRAP[3], 8)
    tube('leg2', [(sx*9, -front + 0.5, 0), (sx*3, -front - 2, 30)], 1.0, SCRAP[3], 8)
tube('jib', [(0, -front - 24, 24), (0, -front - 2, 31), (0, -front + 34, 34)], 1.1, SCRAP[3], 8)
tube('stay', [(0, -front - 24, 24), (0, -front - 24, 0)], 0.3, CABLE, 5)
cy = -front + 34
tube('hoist', [(0, cy, 34), (0, cy, -20)], 0.3, CABLE, 5)
rbox('cage_floor', (0, cy, -30), (9, 9, 0.8), SCRAP[0]); rbox('cage_top', (0, cy, -20), (9.6, 9.6, 0.8), ROOF[1])
for sx in (-1, 1):
    for sy in (-1, 1): tube('bar', [(sx*4.2, cy + sy*4.2, -30), (sx*4.2, cy + sy*4.2, -20)], 0.3, SCRAP[0], 5)
    tube('cagelight', [(sx*4.6, cy - 4.6, -19.4), (sx*4.6, cy + 4.6, -19.4)], 0.3, BLUE if sx < 0 else PINK, 4)

def shaft_lights():                                          # 미리보기 조명(FBX에는 안 들어감; Unity에서 따로 배치)
    def lamp(pos, color, energy):
        l = bpy.data.lights.new('lamp', 'POINT'); l.energy = energy; l.color = color; l.shadow_soft_size = 6
        o = bpy.data.objects.new('lamp', l); bpy.context.scene.collection.objects.link(o); o.location = pos
    for k, (z, color, e) in enumerate(((-4, (0.15, 0.45, 1.0), 26000), (-42, (1.0, 0.1, 0.55), 20000), (-86, (0.15, 0.4, 1.0), 9000), (-140, (0.9, 0.1, 0.7), 3500))):
        for i in range(4):
            a = math.pi/2*i + 0.6*k; lamp((46*math.cos(a), 46*math.sin(a), z), color, e)
    lamp((0, -40, 80), (0.6, 0.7, 1.0), 60000)

# ═════ 깊을수록 어둡게: 면의 높이에 따라 어두운 재질로 바꾼다 ═════
bpy.context.view_layer.update()
for o in bpy.context.scene.objects: o.select_set(True)
bpy.context.view_layer.objects.active = next(o for o in bpy.context.scene.objects if o.type == 'MESH')
bpy.ops.object.convert(target='MESH')
bpy.context.view_layer.update()
TIERS, shades = 9, {}
def shade(m, k):
    if k == 0 or m.name == 'Black': return m
    if (m.name, k) not in shades:
        c = m.copy(); c.name = '%s_d%d' % (m.name, k); b = c.node_tree.nodes['Principled BSDF']
        t = k/(TIERS - 1); f = (1 - t)**1.7*0.97 + 0.03
        col = b.inputs['Base Color'].default_value; b.inputs['Base Color'].default_value = (col[0]*f, col[1]*f, col[2]*f, 1.0)
        b.inputs['Metallic'].default_value *= f
        b.inputs['Emission Strength'].default_value *= (1 - t)**1.2*0.9 + 0.1
        shades[(m.name, k)] = c
    return shades[(m.name, k)]
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or not o.data.materials: continue
    me = o.data.copy(); o.data = me; base = list(me.materials); mw = o.matrix_world; slot = {}
    for poly in me.polygons:
        z = (mw @ poly.center).z
        k = min(TIERS - 1, max(0, int((-z - 8)/(DEPTH - 40)*TIERS)))
        if k == 0: continue
        key = (poly.material_index, k)
        if key not in slot:
            me.materials.append(shade(base[poly.material_index], k)); slot[key] = len(me.materials) - 1
        poly.material_index = slot[key]

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-135, -200, 345), (0, 10, -75), 42),
         ('gate', (-4.0, -135.0, 310.0), (0, 14, -95), 32)]
export_and_render('UndernetAbyss', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, night=True, after_export=shaft_lights)
