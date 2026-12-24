"""판게아 유적: 갈라져 떠 있는 대륙 조각 + 마그마 균열. 지름 약 170m.
실행: blender -b -P pangaea_ruins.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, random, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
ROCK = mat('Rock', '#6B5D4F'); ROCK_D = mat('RockDeep', '#473B32'); ROCK_L = mat('RockTop', '#8C7A64'); SAND = mat('Sand', '#A08B6C')
STONE = mat('Ruin', '#B7AA93'); MOSS = mat('Waste', '#75654F'); CRACK = mat('Crack', '#1C1412')
def glow(n, c, k):
    m = mat(n, c, 0.6); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
MAGMA = glow('Magma', '#E8622C', 0.9); MAGMA_R = glow('MagmaRed', '#8E2116', 0.55); MAGMA_H = glow('MagmaHot', '#F59A2C', 0.8)
GLOSS = mat('Glossopteris', '#63804F'); MESO = mat('Mesosaurus', '#577C93'); BELT = mat('MountainBelt', '#9C5A46')
S = 1.15                                                   # 전체 배율

# 판게아 배치(위=+Y=북). 이웃 조각은 꼭짓점을 공유해 퍼즐처럼 맞는다.
PIECES = {
 'NorthAmerica': ([(-62,30),(-50,55),(-28,68),(-8,60),(-6,42),(-10,22),(-18,12),(-34,10),(-48,18)], 7.5),
 'Eurasia':      ([(-8,60),(12,72),(45,66),(70,42),(62,22),(40,18),(22,24),(6,18),(-10,22),(-6,42)], 8.5),
 'Africa':       ([(-18,12),(-10,22),(6,18),(22,8),(30,-6),(22,-14),(18,-32),(8,-44),(0,-30),(-4,-10),(-16,-2),(-22,4)], 9.5),
 'SouthAmerica': ([(-22,4),(-16,-2),(-4,-10),(0,-30),(8,-44),(-6,-54),(-18,-68),(-26,-50),(-38,-30),(-46,-10),(-36,0)], 7.0),
 'Antarctica':   ([(-6,-54),(8,-44),(18,-32),(34,-36),(52,-46),(42,-64),(16,-74),(-6,-66)], 5.5),
 'India':        ([(22,-14),(34,-12),(42,-20),(34,-36),(18,-32)], 8.0),
 'Australia':    ([(34,-36),(42,-20),(58,-22),(72,-36),(52,-46)], 6.0),
}

def jagged(a, b):
    """두 점 사이를 들쭉날쭉하게. 같은 변은 어느 조각에서 불러도 같은 모양."""
    key = tuple(sorted([a, b])); p, q = Vector(key[0]), Vector(key[1])
    d = q - p; n = Vector((-d.y, d.x)).normalized(); r = random.Random(str(key))
    k = max(2, int(d.length // 3.5))
    pts = [p + d*(i/k) + n*r.uniform(-1.4, 1.4) for i in range(1, k)]
    pts = [p] + pts + [q]
    return pts if a == key[0] else pts[::-1]

def outline(poly):
    out = []
    for i, a in enumerate(poly):
        out += jagged(a, poly[(i+1) % len(poly)])[:-1]
    if sum(out[i].x*out[(i+1) % len(out)].y - out[(i+1) % len(out)].x*out[i].y for i in range(len(out))) < 0: out.reverse()
    return out

def centroid(poly): return Vector((sum(p[0] for p in poly)/len(poly), sum(p[1] for p in poly)/len(poly)))

def slab(name, pts, z0, z1, material, top=None, s0=1.0, s1=1.0, c=Vector((0,0))):
    """윤곽 pts를 z0(배율 s0)~z1(배율 s1) 덩어리로."""
    n = len(pts)
    v = [(*((c + (p - c)*s0)*S), z0) for p in pts] + [(*((c + (p - c)*s1)*S), z1) for p in pts]
    faces = [(i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n)]
    faces += [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    o = obj(name, v, faces, material)
    if top:
        o.data.materials.append(top); o.data.polygons[len(o.data.polygons)-1].material_index = 1
    return o

def inside(p, pts):
    x, y = p; hit = False
    for i in range(len(pts)):
        a, b = pts[i], pts[(i+1) % len(pts)]
        if (a.y > y) != (b.y > y) and x < a.x + (b.x - a.x)*(y - a.y)/(b.y - a.y): hit = not hit
    return hit

GAP = 0.11                                   # 중심에서 벌어진 정도
placed = {}
for name, (poly, h) in PIECES.items():
    c = centroid(poly); shift = c*GAP
    base = outline(poly)
    pts = [p + shift for p in base]; cc = c + shift
    lift = 2.4
    slab(name+'_keel', pts, lift - 2.2, lift + 0.6, ROCK_D, s0=0.72, s1=0.95, c=cc)
    slab(name+'_low',  pts, lift + 0.6, lift + h*0.45, ROCK_D, s0=0.95, s1=0.985, c=cc)
    slab(name+'_seam', pts, lift + h*0.45, lift + h*0.55, SAND, s0=1.0, s1=1.0, c=cc)
    slab(name+'_mid',  pts, lift + h*0.55, lift + h*0.85, ROCK, s0=0.975, s1=0.99, c=cc)
    slab(name+'_top',  pts, lift + h*0.85, lift + h, ROCK, top=ROCK_L, s0=1.0, s1=0.985, c=cc)
    placed[name] = (pts, shift, lift + h, cc)

def band(line, width, material, names, peaks=False):
    """원래(붙어 있던) 좌표의 선을 따라, 각 조각 위에 조각과 함께 벌어진 줄무늬를 놓는다."""
    r = random.Random(width + len(line))
    for a, b in zip(line, line[1:]):
        a, b = Vector(a), Vector(b); d = b - a; k = int(d.length // 1.6) + 1
        n = Vector((-d.y, d.x)).normalized()
        for i in range(k):
            p = a + d*((i + 0.5)/k)
            for name in names:
                pts, shift, top, cc = placed[name]
                q = p + shift
                if all(inside(q + n*s*width*0.6, pts) for s in (-1, 0, 1)):
                    if peaks:
                        h = r.uniform(2.2, 4.8); j = n*r.uniform(-1.2, 1.2)
                        lathe('peak', ((q.x+j.x)*S, (q.y+j.y)*S, top), [(r.uniform(1.8, 2.8), 0), (0.7, h*0.7), (0.05, h)], material, 5, False)
                    else:
                        for j in range(3):          # 흩어진 화석 자국(불규칙한 얼룩)
                            c2 = q + n*r.uniform(-width*0.45, width*0.45) + d.normalized()*r.uniform(-0.8, 0.8)
                            rad = r.uniform(0.45, 1.15); m = r.randint(5, 8); z = top + 0.05 + r.uniform(0, 0.08)
                            obj('fossil', [((c2.x + rad*r.uniform(0.5, 1.2)*math.cos(t/m*6.283))*S, (c2.y + rad*r.uniform(0.5, 1.2)*math.sin(t/m*6.283))*S, z) for t in range(m)],
                                [tuple(range(m))], material)
                    break
band([(-52,24),(-34,30),(-18,36),(0,38),(14,46),(30,56)], 4.0, BELT, ['NorthAmerica','Eurasia'], peaks=True)   # 이어지는 산맥
band([(-36,-28),(-18,-26),(-4,-22),(10,-24),(26,-28),(44,-32),(62,-34)], 4.2, GLOSS, ['SouthAmerica','Africa','India','Australia','Antarctica'])
band([(-6,-58),(8,-52),(24,-46),(34,-38),(40,-28)], 3.4, GLOSS, ['Antarctica','India','Australia','SouthAmerica'])
band([(-38,-8),(-24,-10),(-12,-6),(0,-2),(12,0)], 4.4, MESO, ['SouthAmerica','Africa'])

# 지형: 조각마다 솟은 바위 언덕(가장자리 쪽)
hr = random.Random(11)
for name, (pts, shift, top, cc) in placed.items():
    made = 0
    for i in range(60):
        p = cc + Vector((hr.uniform(-24, 24), hr.uniform(-20, 20)))
        rad = hr.uniform(2.0, 4.5)
        if (p - cc).length < 12 or not all(inside(p + Vector((math.cos(a), math.sin(a)))*(rad + 1), pts) for a in (0, 1.57, 3.14, 4.71)): continue
        h = hr.uniform(1.2, 4.0)
        lathe('mesa', (p.x*S, p.y*S, top - 0.1), [(rad*S, 0), (rad*0.82*S, h*0.55), (rad*0.55*S, h*0.6), (rad*0.45*S, h)], ROCK if made % 2 else ROCK_D, hr.randint(6, 9), False)
        made += 1
        if made == 5: break

# 유적: 조각마다 무너진 열주
r = random.Random(5)
def column(x, y, z, h, rad, broken):
    lathe('cbase', (x, y, z), [(rad*1.7, 0), (rad*1.7, 0.4), (rad*1.15, 0.7)], STONE, 8, False)
    lathe('cshaft', (x, y, z+0.7), [(rad, 0), (rad*0.85, h)], STONE, 8, False)
    if not broken: box('ccap', (x, y, z+0.7+h+0.25), (rad*3.2, rad*3.2, 0.5), STONE, 0.08)
for name, (pts, shift, top, cc) in placed.items():
    for i in range(11):
        a = i/11*2*math.pi
        p = cc + Vector((math.cos(a), math.sin(a)))*r.uniform(7.5, 10.5)
        if inside(p, pts):
            broken = r.random() < 0.55
            column(p.x*S, p.y*S, top, r.uniform(2.0, 4.0) if broken else 6.5, 0.7, broken)
    for i in range(14):
        p = cc + Vector((r.uniform(-18, 18), r.uniform(-18, 18)))
        if inside(p, pts):
            s = r.uniform(0.6, 2.0)
            lathe('rubble', (p.x*S, p.y*S, top), [(s, 0), (s*0.8, s*0.55), (s*0.2, s*0.9)], r.choice([ROCK, SAND, ROCK_D]), 5, False)

# 발산 경계 관문: 둘로 갈라진 거대한 아치(던전 입구)
pts, shift, top, cc = placed['Africa']
gx, gy, gz = (-5 + shift.x)*S, (8 + shift.y)*S, top
before = set(bpy.context.scene.objects)
for s in (-1, 1):
    ox = gx + s*3.6
    for k, (w, h) in enumerate(((4.6, 3.0), (3.8, 12.0), (4.4, 1.4))):
        box('pylon', (ox + s*2.0, gy, gz + sum((3.0, 12.0, 1.4)[:k]) + h/2), (w, w + 0.6, h), STONE if k != 1 else SAND, 0.2)
    for i in range(5):                       # 가운데가 벌어진 아치 반쪽
        t0, t1 = math.radians(i*14), math.radians((i+1)*14)
        v = []
        for y in (gy - 1.8, gy + 1.8):
            v += [(gx + s*math.cos(t)*rad, y, gz + 14.6 + math.sin(t)*rad) for t, rad in ((t0, 4.0), (t1, 4.0), (t1, 7.4), (t0, 7.4))]
        f = [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        if s > 0: f = [q[::-1] for q in f]
        obj('arch', v, f, STONE if i % 2 == 0 else SAND)
# 갈라진 틈 모양의 마그마 문
def rift(name, widths, y, material):
    zs = [0.2 + 2.1*i for i in range(len(widths))]
    left = [(gx - w + (0.35 if i % 2 else -0.35), y, gz + z) for i, (w, z) in enumerate(zip(widths, zs))]
    right = [(gx + w + (0.35 if i % 2 else -0.35), y, gz + z) for i, (w, z) in enumerate(zip(widths, zs))]
    obj(name, left + right[::-1], [tuple(range(2*len(widths)))[::-1]], material)
rift('portal_outer', [2.2, 1.7, 2.0, 1.4, 1.7, 1.0, 1.1, 0.05], gy + 0.5, MAGMA)
rift('portal_inner', [1.1, 0.7, 1.0, 0.5, 0.8, 0.4, 0.45, 0.02], gy + 0.4, MAGMA_H)
box('portal_floor', (gx, gy, gz + 0.1), (6.0, 9.0, 0.2), CRACK)
GS = 2.1                                     # 관문을 멀리서도 보이게 키운다
from mathutils import Matrix
pivot = Matrix.Translation((gx, gy, gz))
for o in set(bpy.context.scene.objects) - before:
    o.data.transform(pivot @ Matrix.Scale(GS, 4) @ pivot.inverted() @ o.matrix_world); o.matrix_world = Matrix.Identity(4)
for i in range(5):                           # 관문 둘레의 거대한 선돌
    for s in (-1, 1):
        x, y = gx + s*(17 + i*1.2), gy - 10 + i*6.5
        h = 13 - abs(i - 2)*2.5
        lathe('monolith', (x, y, gz - 0.2), [(1.9, 0), (1.5, h*0.6), (1.2, h*0.92), (0.25, h)], ROCK_D, 5, False)
        box('rune', (x - s*1.62, y, gz + h*0.45), (0.2, 0.5, h*0.4), MAGMA)

# 진입 계단과 다리(남쪽 황무지 → 아프리카 조각)
start = Vector((gx, -128, 0.3)); end = Vector((gx, gy - 6, gz + 0.2))
N = 46
for i in range(N):
    k = (i + 0.5)/N
    y = start.y + (end.y - start.y)*k
    z = start.z + (end.z - start.z)*min(1.0, max(0.0, (k - 0.15)/0.45))
    box('bridge', (gx, y, z - 0.3), (7.0, (end.y - start.y)/N + 0.15, 0.6), STONE if i % 6 else SAND, 0.05)
    if i % 4 == 0:
        for s in (-3.6, 3.6):
            box('marker', (gx + s, y, z + 0.9), (0.7, 0.7, 1.8), ROCK_D, 0.08)
            box('ember', (gx + s, y, z + 2.0), (0.45, 0.45, 0.4), MAGMA)
    if i % 7 == 3 and z > 2: box('pier', (gx, y, z/2 - 0.4), (3.0, 2.2, z), ROCK_D, 0.15)

# 떠 있는 암석 파편
for i in range(70):
    a = r.uniform(0, 6.283); d = r.uniform(5, 92)
    p = Vector((math.cos(a)*d, math.sin(a)*d))
    if any(inside(p, pl[0]) for pl in placed.values()): continue
    s = r.uniform(0.7, 2.4); z = r.uniform(4, 13)
    lathe('float', (p.x*S, p.y*S, z), [(0.1, -s), (s, -s*0.2), (s*0.85, s*0.35), (0.2, s*0.6)], r.choice([ROCK, ROCK_D, SAND]), 6, False)

# 조각 아래 마그마 호수와 방사형 균열
def disc(name, rad, z, material, seg=64, jit=0.0):
    v = [((rad*S + r.uniform(-jit, jit))*math.cos(i/seg*6.283), (rad*S + r.uniform(-jit, jit))*math.sin(i/seg*6.283), z) for i in range(seg)]
    obj(name, v, [tuple(range(seg))], material)
disc('lake', 80, 0.10, MAGMA_R, jit=6)
for i in range(34):                                  # 호수 위의 검게 식은 껍질
    a = r.uniform(0, 6.283); d = math.sqrt(r.random())*78*S; s = r.uniform(4, 11)
    n = 7; z = 0.16 + i*0.001
    obj('crust', [(d*math.cos(a) + s*r.uniform(0.5, 1.1)*math.cos(k/n*6.283), d*math.sin(a) + s*r.uniform(0.5, 1.1)*math.sin(k/n*6.283), z) for k in range(n)],
        [tuple(range(n))], ROCK_D)
for i in range(40):                                  # 더 뜨거운 흐름
    a = r.uniform(0, 6.283); d = math.sqrt(r.random())*74*S; s = r.uniform(2, 6); n = 7; z = 0.13 + i*0.0007
    obj('flow', [(d*math.cos(a) + s*r.uniform(0.3, 1.5)*math.cos(k/n*6.283), d*math.sin(a) + s*r.uniform(0.3, 1.0)*math.sin(k/n*6.283), z) for k in range(n)],
        [tuple(range(n))], MAGMA if i % 3 else MAGMA_H)
def crack(angle, r0, r1, w):
    p = Vector((math.cos(angle), math.sin(angle)))*r0; d = r0
    while d < r1:
        d += r.uniform(6, 11); a = angle + r.uniform(-0.09, 0.09)
        q = Vector((math.cos(a), math.sin(a)))*d
        t = (q - p).normalized(); n = Vector((-t.y, t.x))
        w2 = w*max(0.15, 1 - (d - r0)/(r1 - r0))
        for material, wk, z in ((CRACK, 1.0, 0.05), (MAGMA, 0.35, 0.07)):
            obj('crack', [(*(p - n*w2*wk), z), (*(q - n*w2*wk*0.7), z), (*(q + n*w2*wk*0.7), z), (*(p + n*w2*wk), z)], [(0,1,2,3)], material)
        p = q
for i in range(17):
    a = i/17*6.283 + r.uniform(-0.1, 0.1)
    if abs(a - 4.712) < 0.22: continue          # 남쪽 진입로는 비운다
    crack(a, 84*S, r.uniform(130, 190), r.uniform(2.4, 4.0))

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('PangaeaRuins', args[0], args[1], [
    ('quarter', (135, -215, 130), (-4, -12, 0)),
    ('top', (0, -38, 305), (0, -10, 0)),
    ('ground', (gx + 14, -122, 9), (gx - 3, -10, 22))], lens=48, ground='#7A6A55')
