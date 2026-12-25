"""진화의 도원 (에코스 연맹): 산처럼 거대한 복숭아나무, 도화 구름 수관, 뿌리와 줄기에 감긴 중국 정자·다리와 서양식 유리 온실. 겉모습만 만든다.
실행: blender -b -P evolution_garden.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix, noise

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1859)

def veil(n, c, alpha, k):
    m = mat(n, c, 0.15); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k; b.inputs['Alpha'].default_value = alpha
    return m
BARK = mat('Bark', '#6B5B4E', 0.95); BARK2 = mat('BarkDark', '#4E4038', 0.95); MOSS = mat('Moss', '#5F7A3C', 1.0)
# 'Canopy' 재질은 계절에 따라 Unity에서 색을 바꾼다 (지금은 봄)
CANOPY = [mat('CanopyBlossom%d' % i, c, 0.95) for i, c in enumerate(('#F4B6C2', '#EE9DB4', '#FAD0D8'))]; BLOOM = mat('CanopyBloom', '#FFE9EE', 0.8); HEART = mat('CanopyHeart', '#E0587E', 0.8)
PEACH = mat('Peach', '#F59A6A', 0.7); LEAF = mat('Leaf', '#5FA05A', 0.9); GRASS = mat('Grass', '#86AE5E', 1.0); PATH = mat('PathStone', '#D9D2C0')
RED = mat('Lacquer', '#A8362C', 0.55); STONE = mat('Stone', '#E6E0D0'); STONE2 = mat('StoneShade', '#C4BCA8'); JADE = mat('JadeTile', '#2F8F6E', 0.45); EAVE = mat('Eave', '#3B5E4C')
GOLD = mat('Gold', '#D8A23A', 0.35, 0.8); METAL = mat('Frame', '#E8ECE8', 0.35, 0.7); GLASS = veil('Glass', '#A9E4DC', 0.28, 0.15); WATER = mat('Water', '#4FA7B8', 0.12, 0.1); WIN = veil('Window', '#F6D590', 1.0, 0.6)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def P(rad, deg, z=0.0): return Vector((rad*math.cos(math.radians(deg)), rad*math.sin(math.radians(deg)), z))
def bez(p0, p1, p2, p3, n):
    return [p0*(1-t)**3 + p1*3*t*(1-t)**2 + p2*3*t*t*(1-t) + p3*t**3 for t in (i/n for i in range(n + 1))]
def limb(pts, r0, r1, m, seg=12, knot=0.14):
    """굵기가 줄어드는 가지."""
    v = []; up = Vector((0, 0, 1)); prev = None
    for i, p in enumerate(pts):
        t = i/(len(pts) - 1); d = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        side = prev - d*prev.dot(d) if prev else d.cross(up if abs(d.z) < 0.95 else Vector((1, 0, 0)))
        side.normalize(); prev = side; other = d.cross(side)
        rad = r0 + (r1 - r0)*t**0.8
        for k in range(seg):
            a = 2*math.pi*k/seg; q = p + side*(math.cos(a)*rad) + other*(math.sin(a)*rad)
            q += (side*math.cos(a) + other*math.sin(a))*rad*knot*noise.noise(q*0.12)*2
            v.append(tuple(q))
    f = [(i*seg+k, i*seg+(k+1) % seg, (i+1)*seg+(k+1) % seg, (i+1)*seg+k) for i in range(len(pts) - 1) for k in range(seg)]
    f.append(tuple((len(pts)-1)*seg + k for k in range(seg)))
    obj('limb', v, f, m, True)

# ═════ 줄기: 셋이 꼬여 오르는 거목 ═════
for i in range(3):
    a = 120*i + 30
    pts = [P(15 - 9*t + 2, a + 160*t, 108*t) for t in (j/24 for j in range(25))]
    limb(pts, 15.0, 8.5, BARK if i % 2 == 0 else BARK2, 16, 0.2)
limb([Vector((0, 0, z)) for z in range(0, 121, 10)], 19.0, 9.0, BARK2, 18, 0.18)
for i in range(11):                                          # 뿌리
    a = 33*i + r.uniform(-8, 8)
    if 250 < a % 360 < 290: a += 34
    reach = r.uniform(52, 82)
    limb(bez(P(9, a, r.uniform(20, 34)), P(24, a, 14), P(reach*0.6, a + r.uniform(-12, 12), 3), P(reach, a + r.uniform(-18, 18), -1.5), 16), 8.5, 1.0, BARK if i % 2 else BARK2, 10)
    ball_at = P(reach*0.42, a, 4)
    lathe('moss', (ball_at.x, ball_at.y, ball_at.z - 2), [(5.5, 0), (4.0, 2.6), (0.4, 3.6)], MOSS, 9)

# ═════ 큰 가지와 수관 ═════
CLUSTERS = []
def blob(c, rad, m, squash=0.68):
    nu, nv = 18, 11; v = []
    for j in range(nv + 1):
        th = math.pi*j/nv
        for i in range(nu):
            a = 2*math.pi*i/nu; d = Vector((math.sin(th)*math.cos(a), math.sin(th)*math.sin(a), -math.cos(th)))
            k = 1 + 0.34*noise.noise(d*2.3 + Vector(c)*0.05) + 0.16*noise.noise(d*5.5 + Vector(c)*0.11)
            v.append((c[0] + d.x*rad*k, c[1] + d.y*rad*k, c[2] + d.z*rad*k*squash))
    obj('canopy', v, [(j*nu+i, j*nu+(i+1) % nu, (j+1)*nu+(i+1) % nu, (j+1)*nu+i) for j in range(nv) for i in range(nu)], m, True)
    CLUSTERS.append((Vector(c), rad, squash))
def cluster(c, rad):
    c = Vector(c); blob(tuple(c), rad, r.choice(CANOPY))
    for k in range(6):
        a = 2*math.pi*k/6 + r.uniform(-0.3, 0.3)
        q = c + Vector((math.cos(a)*rad*0.82, math.sin(a)*rad*0.82, r.uniform(-0.18, 0.3)*rad))
        blob(tuple(q), rad*r.uniform(0.46, 0.66), r.choice(CANOPY))
BOUGHS = [(200, 78, 128, 26), (255, 66, 172, 24), (345, 80, 132, 27), (35, 74, 166, 26), (90, 70, 138, 28), (140, 76, 170, 26), (305, 52, 196, 22), (170, 40, 200, 24)]
for i, (deg, reach, z, rad) in enumerate(BOUGHS):
    start = Vector((0, 0, 84 + 5*(i % 4))); end = P(reach, deg, z)
    pts = bez(start, P(reach*0.25, deg, start.z + 24), P(reach*0.7, deg - 14, z - 16), end, 20)
    limb(pts, 8.0, 2.0, BARK, 11)
    for k, off in ((9, -40), (13, 38)):
        sub = bez(pts[k], pts[k].lerp(end, 0.4) + Vector((0, 0, 8)), P(reach*0.85, deg + off*0.6, z - 2), P(reach*0.95, deg + off, z + r.uniform(-8, 8)), 10)
        limb(sub, 3.6, 1.0, BARK2, 8)
        cluster(tuple(sub[-1]), rad*0.68)
    cluster(tuple(end + Vector((0, 0, 4))), rad)
limb(bez(Vector((0, 0, 112)), Vector((6, 0, 150)), Vector((-8, 4, 175)), Vector((0, 0, 205)), 20), 8.0, 2.0, BARK, 11)
cluster((0, 0, 212), 34); cluster((0, -18, 168), 22)
# 수관 겉면의 꽃송이와 복숭아
def flower(q, n, size, m):
    s = n.orthogonal().normalized(); t = n.cross(s); v = [tuple(q + n*0.25)]
    for k in range(10):
        a = math.pi*k/5; rr = size if k % 2 == 0 else size*0.55
        v.append(tuple(q + s*math.cos(a)*rr + t*math.sin(a)*rr + n*0.5*(k % 2 == 0)))
    obj('flower', v, [(0, k, k % 10 + 1) for k in range(1, 11)], m)
for c, rad, sq in CLUSTERS:
    for _ in range(int(rad*1.6)):
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        if d.z < -0.55: continue
        q = c + Vector((d.x*rad*1.1, d.y*rad*1.1, d.z*rad*sq*1.14))
        flower(q, d, r.uniform(1.1, 2.0), BLOOM if r.random() < 0.8 else HEART)
for _ in range(46):
    c, rad, sq = r.choice(CLUSTERS)
    a = r.uniform(0, 2*math.pi)
    q = c + Vector((math.cos(a)*rad*0.7, math.sin(a)*rad*0.7, -rad*sq*0.82))
    lathe('peach', (q.x, q.y, q.z - 3.0), [(0.2, -0.4), (2.0, 0.8), (2.6, 2.4), (1.7, 4.0), (0.3, 3.7)], PEACH, 10)
    lathe('pleaf', (q.x, q.y, q.z + 0.6), [(2.6, 0), (0.2, 0.8)], LEAF, 6, False)

# ═════ 정자와 온실 ═════
def pavilion(c, s, tiers=1):
    b = mark()
    lathe('pbase', (0, 0, -2.0), [(9.5, 0), (8.5, 2.0)], STONE2, 8, False)
    z = 0.0
    for t in range(tiers):
        hw = 6.2 - 1.3*t
        for sx in (-1, 1):
            for sy in (-1, 1):
                lathe('pcol', (sx*hw*0.82, sy*hw*0.82, z), [(0.55, 0), (0.5, 6.0)], RED, 10)
        box('core', (0, 0, z + 2.8), (hw*0.95, hw*0.95, 5.6), STONE)
        for a in range(4):
            a_ = math.pi/2*a
            o = box('pwin', (0, 0, 0), (hw*0.5, 0.2, 3.0), WIN); o.location = (math.sin(a_)*hw*0.49, -math.cos(a_)*hw*0.49, z + 2.8); o.rotation_euler = (0, 0, a_)
        box('beam', (0, 0, z + 6.2), (hw*2.0, hw*2.0, 0.6), RED)
        curved_roof('roof', z + 6.4, hw + 2.6, hw + 2.6, 0.7 if t == tiers - 1 else hw*0.55, 0.7 if t == tiers - 1 else hw*0.55, 4.2, 1.8, JADE, EAVE, GOLD, ribs=8)
        z += 8.6
    lathe('finial', (0, 0, z + 2.0), [(0.9, 0), (0.3, 0.7), (0.8, 1.4), (0.1, 3.0)], GOLD, 10)
    transform(b, Matrix.Translation(c) @ Matrix.Rotation(math.atan2(c[1], c[0]) - 1.5*math.pi, 4, 'Z') @ Matrix.Scale(s, 4))
def greenhouse(c, rad, h):
    b = mark()
    lathe('gbase', (0, 0, -1.5), [(rad + 1.2, 0), (rad + 0.4, 2.5)], STONE, 16, False)
    prof = [(rad, 1.0), (rad, h*0.45)] + [(rad*math.cos(math.radians(a)), h*0.45 + h*0.55*math.sin(math.radians(a))) for a in range(15, 91, 15)]
    lathe('gglass', (0, 0, 0), prof, GLASS, 16)
    for i in range(16):
        a = 2*math.pi*i/16
        tube('rib', [(x*math.cos(a)*1.01, x*math.sin(a)*1.01, z) for x, z in prof], 0.22, METAL, 5)
    for x, z in (prof[1], prof[3], prof[5]):
        tube('hoop', [(x*1.01*math.cos(2*math.pi*i/32), x*1.01*math.sin(2*math.pi*i/32), z) for i in range(33)], 0.22, METAL, 5)
    lathe('gtip', (0, 0, h), [(1.6, 0), (0.4, 1.4), (1.0, 2.4), (0.05, 5.0)], GOLD, 10)
    for i in range(6):                                        # 안의 나무
        a = i*1.1; x, y = rad*0.5*math.cos(a), rad*0.5*math.sin(a)
        lathe('bush', (x, y, 0.8), [(rad*0.18, 0), (rad*0.22, rad*0.16), (rad*0.14, rad*0.34), (0.1, rad*0.45)], LEAF, 8)
    transform(b, Matrix.Translation(c))
greenhouse(tuple(P(62, 208, 0)), 20, 30); greenhouse(tuple(P(64, 332, 0)), 17, 26); greenhouse(tuple(P(70, 92, 0)), 22, 32)
pavilion(tuple(P(62, 208, 31.5)), 0.9); pavilion(tuple(P(84, 245, 1.5)), 1.15, 2); pavilion(tuple(P(86, 296, 1.5)), 1.0, 2); pavilion(tuple(P(88, 25, 1.5)), 1.1); pavilion(tuple(P(90, 160, 1.5)), 1.0, 2)

# 줄기를 감아 오르는 붉은 잔도와 가지 위 정자
N = 150; spiral = [P(31 - 8*t, 285 + 560*t, 14 + 78*t) for t in (i/N for i in range(N + 1))]
L = [p + Vector((p.x, p.y, 0)).normalized()*3.5 for p in spiral]; R_ = [p - Vector((p.x, p.y, 0)).normalized()*4.5 for p in spiral]
obj('walk', [tuple(v) for v in L] + [tuple(v) for v in R_], [(i, i+1, N+1+i+1, N+1+i) for i in range(N)], STONE2)
tube('rail', [tuple(v + Vector((0, 0, 2.6))) for v in L], 0.45, RED, 6); tube('underrail', [tuple(v) for v in L], 0.6, RED, 6)
for i in range(0, N + 1, 3): tube('post', [tuple(L[i]), tuple(L[i] + Vector((0, 0, 2.6)))], 0.3, RED, 5)
limb([spiral[0] + Vector((0, 0, 0)), P(40, 280, 8), P(46, 272, 0)], 2.4, 2.4, STONE, 8, 0)
for deg, z, rad in ((250, 62, 44), (335, 96, 40), (190, 104, 38)):
    q = P(rad, deg, z)
    limb(bez(Vector((0, 0, z - 30)), P(rad*0.3, deg, z - 16), P(rad*0.7, deg, z - 8), q - Vector((0, 0, 1.5)), 12), 5.0, 2.6, BARK, 10)
    pavilion(tuple(q + Vector((0, 0, 1.5))), 0.8)

# ═════ 땅: 연못, 굽은 다리, 도원 정문, 작은 복숭아나무 ═════
lathe('lawn', (0, 0, -3.0), [(190, 0), (186, 3.05)], GRASS, 72, False)
def disc(x, y, rx, ry, z, m):
    obj('disc', [(x + rx*math.cos(2*math.pi*i/48)*(1 + 0.12*math.sin(5*i*0.13)), y + ry*math.sin(2*math.pi*i/48), z) for i in range(48)], [tuple(range(48))], m)
disc(0, -112, 70, 24, 0.3, STONE2); disc(0, -112, 66, 21, 0.45, WATER)
for x, y in ((-38, -110), (-24, -122), (30, -104), (46, -116), (-50, -114), (22, -124)):
    disc(x, y, 3.0, 3.0, 0.65, LEAF); lathe('lotus', (x, y, 0.6), [(1.0, 0), (1.5, 1.0), (0.2, 1.4)], HEART, 8, False)
n = 30; arch = [Vector((0, -140 + 56*i/n, 0.6 + 7.0*math.sin(math.pi*i/n))) for i in range(n + 1)]
obj('bridge', [(-6, p.y, p.z) for p in arch] + [(6, p.y, p.z) for p in arch], [(i, i+1, n+1+i+1, n+1+i) for i in range(n)], STONE)
for sx in (-6, 6):
    tube('brail', [(sx, p.y, p.z + 2.6) for p in arch], 0.45, RED, 6)
    for p in arch[::3]: tube('bpost', [(sx, p.y, p.z - 0.5), (sx, p.y, p.z + 3.2)], 0.45, RED, 6); lathe('knob', (sx, p.y, p.z + 3.2), [(0.7, 0), (0.1, 1.0)], GOLD, 8, False)
box('path1', (0, -160, 0.35), (12, 40, 0.3), PATH); box('path2', (0, -66, 0.35), (12, 38, 0.3), PATH)
b = mark()                                                    # 패방(牌坊)
for x in (-15, -7, 7, 15):
    lathe('gcol', (x, 0, 0), [(1.6, 0), (1.3, 1.6), (0.95, 2.0), (0.95, 16 if abs(x) < 10 else 12)], RED, 12)
box('gb1', (0, 0, 15.0), (16, 1.4, 2.2), RED); box('gplaque', (0, -0.8, 15.0), (9, 0.3, 1.5), GOLD)
for x in (-11, 11): box('gb2', (x, 0, 11.4), (9, 1.3, 1.6), RED)
curved_roof('groof', 16.4, 10.5, 3.4, 4.0, 0.3, 3.6, 1.5, JADE, EAVE, GOLD, ribs=10)
for x in (-13.5, 13.5):
    s = mark(); curved_roof('sroof', 12.4, 6.0, 2.8, 1.8, 0.3, 2.6, 1.1, JADE, EAVE, GOLD, ribs=7); transform(s, Matrix.Translation((x, 0, 0)))
transform(b, Matrix.Translation((0, -170, 0)))
def peach_tree(x, y, s):
    limb(bez(Vector((x, y, 0)), Vector((x + s, y, 4*s)), Vector((x - s, y, 6*s)), Vector((x, y, 8*s)), 6), 1.2*s, 0.6*s, BARK, 7)
    for k in range(4):
        q = (x + r.uniform(-3, 3)*s, y + r.uniform(-3, 3)*s, 8*s + r.uniform(0, 3)*s)
        blob(q, r.uniform(3.0, 4.6)*s, r.choice(CANOPY), 0.75)
for sx in (-1, 1):
    for y in (-176, -156, -68, -52): peach_tree(sx*17, y, 1.0)
for _ in range(46):
    a = r.uniform(0, 360); d = r.uniform(108, 172)
    q = P(d, a)
    if (abs(q.x) < 28 and q.y < 0) or (abs(q.x) < 80 and -142 < q.y < -82): continue
    peach_tree(q.x, q.y, r.uniform(0.8, 1.5))

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-330, -430, 290), (0, -14, 96), 46),
         ('gate', (-14.0, -425.0, 56.0), (0, 0, 108), 40)]
export_and_render('EvolutionGarden', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None)
