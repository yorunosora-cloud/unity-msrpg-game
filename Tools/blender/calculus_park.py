"""뉴턴·라이프니츠 놀이동산 (아틀란티스): 좌우 두 롤러코스터(미분·적분), 가운데 성, 대관람차, 좌표평면 광장, 울타리. 겉모습만 만든다.
실행: blender -b -P calculus_park.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(1675)

def glow(n, c, k, alpha=1.0, rough=0.5, metal=0.0):
    m = mat(n, c, rough, metal); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k; b.inputs['Alpha'].default_value = alpha
    return m
RED = mat('CoasterRed', '#E2483D', 0.35, 0.3); BLUE = mat('CoasterBlue', '#1E9DC4', 0.35, 0.3); WHITE = mat('White', '#E6E2D6', 0.5); STEEL = mat('Steel', '#C9CFD4', 0.35, 0.6); DARK = mat('Dark', '#3A4250', 0.6)
YEL = mat('Lemon', '#C8D200', 0.45); PINK = mat('Pink', '#F27BA0', 0.45); ORANGE = mat('Orange', '#F29A33', 0.45); PURPLE = mat('Purple', '#8E6BD1', 0.45); GOLD = mat('Gold', '#E0AE3A', 0.3, 0.8)
WATER = glow('Water', '#4FC3D9', 0.2, 0.9, 0.08); FOAM = glow('Foam', '#F2FCFA', 0.3, 1.0, 0.7); BULB = glow('Bulb', '#FFE7A0', 2.0)
PAVE = mat('Paving', '#C4B49A', 0.95); PATH = mat('Path', '#E2D6BC', 0.9); GRASS = mat('Grass', '#7FA044', 1.0); LEAF = mat('Leaf', '#4F8A36', 0.9); TRUNK = mat('Trunk', '#8A6A4A', 0.9)
CANDY = (RED, YEL, BLUE, PINK, ORANGE, PURPLE)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def circle(cx, cy, rad, z, n=64): return [(cx + rad*math.cos(2*math.pi*i/n), cy + rad*math.sin(2*math.pi*i/n), z) for i in range(n + 1)]
def disc(name, cx, cy, rad, z, m, n=96): obj(name, [(cx + rad*math.cos(2*math.pi*i/n), cy + rad*math.sin(2*math.pi*i/n), z) for i in range(n)], [tuple(range(n))], m)
def ball(x, y, z, rad, m, seg=12): lathe('ball', (x, y, z - rad), [(rad*math.sin(math.pi*i/8) + 0.01, rad*(1 - math.cos(math.pi*i/8))) for i in range(9)], m, seg)
def striped(x, y, z, rad, h, m1, m2, n=16, eave=True):
    """줄무늬 원뿔 지붕."""
    for i in range(n):
        a, b_ = 2*math.pi*i/n, 2*math.pi*(i + 1)/n
        p, q = (x + rad*math.cos(a), y + rad*math.sin(a), z), (x + rad*math.cos(b_), y + rad*math.sin(b_), z)
        obj('stripe', [p, q, (x, y, z + h)], [(0, 1, 2)], m1 if i % 2 else m2)
        if eave: ball((p[0] + q[0])/2, (p[1] + q[1])/2, z - rad*0.08, rad*0.085, m1 if i % 2 else m2, 8)
    ball(x, y, z + h + rad*0.07, rad*0.09, GOLD)

# ═════ 롤러코스터 ═════
def spline(P, per=14):
    n = len(P); out = []
    for i in range(n):
        p0, p1, p2, p3 = (Vector(P[(i + k - 1) % n]) for k in range(4))
        for j in range(per):
            t = j/per
            out.append(0.5*((2*p1) + (p2 - p0)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (3*p1 - p0 - 3*p2 + p3)*t*t*t))
    return out
def coaster(pts, col, spine, car_at, no_sup=()):
    path = spline(pts); n = len(path)
    ups, sides, tans = [], [], []
    up = Vector((0, 0, 1))
    for i in range(n):
        t = (path[(i + 1) % n] - path[i - 1]).normalized()
        up = (up - t*up.dot(t)).normalized()
        flat = Vector((0, 0, 1)) - t*t.z
        if flat.length > 0.8 and up.z > 0: up = (up*0.8 + flat.normalized()*0.2).normalized()
        ups.append(up.copy()); tans.append(t); sides.append(t.cross(up).normalized())
    closed = list(range(n)) + [0]
    for s in (-2.2, 2.2): tube('rail', [tuple(path[i] + sides[i]*s) for i in closed], 0.75, col, 8)
    tube('spine', [tuple(path[i] - ups[i]*2.4) for i in closed], 1.25, spine, 8)
    run = 0.0; last_sup = 0.0
    for i in range(n):
        run += (path[(i + 1) % n] - path[i]).length
        if i % 3 == 0:
            tube('tie', [tuple(path[i] - sides[i]*2.2), tuple(path[i] - ups[i]*2.4), tuple(path[i] + sides[i]*2.2)], 0.35, spine, 4)
        if run - last_sup > 19 and ups[i].z > 0.6 and path[i].z > 9 and not (no_sup and no_sup[0] <= i < no_sup[1]):
            last_sup = run
            b = path[i] - ups[i]*3.2
            tube('support', [(b.x, b.y, 0), tuple(b)], 1.0, WHITE, 8)
            lathe('foot', (b.x, b.y, 0), [(2.6, 0), (1.6, 2.0)], DARK, 8, False)
            if b.z > 45:
                for s in (-1, 1): tube('brace', [(b.x + sides[i].x*s*b.z*0.14, b.y + sides[i].y*s*b.z*0.14, 0), (b.x, b.y, b.z*0.7)], 0.55, WHITE, 6)
    start = int(car_at*n)
    for c in range(5):                                        # 열차 5량
        i = (start + c*6) % n
        t, u, s = tans[i], ups[i], sides[i]
        o = path[i] + u*2.0
        v = [tuple(o + t*a + s*b_ + u*h) for h in (-0.8, 2.2) for a, b_ in ((-3.3, -2.7), (3.3, -2.7), (3.3, 2.7), (-3.3, 2.7))]
        obj('car', v, [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)], YEL if col is RED else PINK)
        for a in (-1.5, 1.5): ball(*(o + t*a + u*3.0), 1.0, WHITE, 8)
    return path, tans, ups

# 왼쪽(뉴턴·미분): 높은 리프트 → 수직 낙하 → 수직 회전 → 낙타 등
loop = [(-138 + 30*math.sin(a), -62 + 7*a/(2*math.pi), 8 + 34*(1 - math.cos(a))) for a in [2*math.pi*i/10 for i in range(11)]]
RP, RT, RU = coaster([(-60, -40, 12), (-52, 30, 26), (-64, 96, 78), (-92, 128, 128), (-124, 136, 140), (-158, 126, 122), (-176, 108, 40), (-192, 80, 9), (-224, 34, 30), (-226, -20, 56), (-204, -60, 14), (-176, -68, 8)]
        + loop + [(-104, -56, 9), (-76, -84, 30), (-48, -82, 12)], RED, DARK, 0.30)
# 오른쪽(라이프니츠·적분): 점점 낮아지는 작은 언덕의 연속 + 나선
helix = [(168 + (30 - k*0.4)*math.cos(a), 82 + (30 - k*0.4)*math.sin(a), 96 - 3.6*k) for k, a in enumerate([-math.pi/2 + 2*math.pi*k/8 for k in range(17)])]
BP, BT, BU = coaster([(56, -46, 12), (50, 24, 34), (74, 72, 76), (120, 62, 100)] + helix
        + [(188, 40, 30), (218, 8, 52), (228, -26, 34), (210, -66, 72), (178, -86, 90), (146, -90, 62), (116, -90, 40), (90, -88, 26), (66, -82, 12)], BLUE, WHITE, 0.62, no_sup=(14*22, 14*28))

# ── 적분: 선로 아래 넓이를 채우는 직사각형 판. 뒤로 갈수록 얇아진다 (리만 합의 극한) ──
RIEM = [glow('Riem%d' % i, c, 0.25, 0.8, 0.3) for i, c in enumerate(('#C8D200', '#35B8D8'))]
seg = BP[14*22:14*28 + 1]
acc = [0.0]
for a, b_ in zip(seg, seg[1:]): acc.append(acc[-1] + math.hypot(b_.x - a.x, b_.y - a.y))
def at(d):
    for i in range(len(seg) - 1):
        if d <= acc[i + 1]:
            t = (d - acc[i])/max(acc[i + 1] - acc[i], 1e-6); return seg[i].lerp(seg[i + 1], t)
    return seg[-1]
d, k = 0.0, 0
while d < acc[-1] - 2:
    w = 11.0 - 8.4*(d/acc[-1])
    a, m_, b_ = at(d), at(d + w/2), at(min(d + w, acc[-1]))
    h = m_.z - 3.8
    if h > 2:
        o = box('riemann', (0, 0, 0), (w - 0.7, 3.2, h), RIEM[k % 2])
        o.location = (m_.x, m_.y, h/2); o.rotation_euler = (0, 0, math.atan2(b_.y - a.y, b_.x - a.x))
        tube('rtop', [(a.x, a.y, h + 0.1), (b_.x, b_.y, h + 0.1)], 0.5, WHITE, 5)
    d += w; k += 1

# ── 미분: 빨간 선로의 접선 (꼭대기·급강하·바닥) ──
TAN = glow('Tangent', '#FF2E93', 1.3)
crest = max(range(14*9), key=lambda i: RP[i].z)
drop_ = min(range(crest, crest + 14*3), key=lambda i: RT[i].z)
valley = min(range(crest, crest + 14*5), key=lambda i: RP[i].z)
for i, half in ((crest, 34), (drop_, 32), (valley, 30)):
    q = RP[i] + Vector((0, -4.0, 0)); t = RT[i].copy()
    if i != drop_: t.z = 0; t.normalize()
    tube('tangent', [tuple(q - t*half*1.15), tuple(q + t*half*1.15)], 1.35, TAN, 8)
    ball(q.x, q.y, q.z, 3.4, TAN, 16)

# ═════ 대관람차 ═════
WX, WY, WZ, WR = 0.0, 165.0, 100.0, 82.0
def wp(a, rad, dy): return (WX + rad*math.cos(a), WY + dy, WZ + rad*math.sin(a))
for dy in (-5, 5):
    tube('wrim', [wp(2*math.pi*i/96, WR, dy) for i in range(97)], 1.5, WHITE, 8)
    tube('wrim2', [wp(2*math.pi*i/96, WR*0.66, dy) for i in range(97)], 0.8, YEL, 6)
    for k in range(20): tube('spoke', [wp(0, 0, dy), wp(2*math.pi*k/20, WR, dy)], 0.55, STEEL, 5)
    for s in (-1, 1): tube('aframe', [(WX + s*46, WY + dy*3.2, 0), (WX, WY + dy*1.6, WZ)], 2.6, BLUE, 10)
for k in range(20):
    a = 2*math.pi*k/20 + 0.08
    x, y, z = wp(a, WR, 0); m = CANDY[k % 6]
    tube('hang', [(x, y - 5, z), (x, y + 5, z)], 0.5, STEEL, 5)
    lathe('cabin', (x, y, z - 11), [(3.0, 0), (5.2, 1.6), (5.4, 4.2), (0.1, 4.4)], m, 14, False)
    lathe('glass', (x, y, z - 6.8), [(4.4, 0), (4.4, 3.4)], BULB, 14, False)
    lathe('cap', (x, y, z - 3.6), [(5.6, 0), (2.0, 2.2), (0.1, 3.2)], m, 14, False)
for i in range(60): x, y, z = wp(2*math.pi*i/60, WR + 2.4, -6); ball(x, y, z, 1.0, BULB, 8)
ball(WX, WY - 9, WZ, 7, GOLD, 24)

# ═════ 가운데 성 (포물선 높이의 탑들) ═════
STONE = mat('CastleStone', '#E9DCC4', 0.7); ROOFB = mat('CastleRoof', '#2F6FB5', 0.45); DOOR = mat('CastleDoor', '#4A2F55', 0.7)
def spire(x, y, z0, h, rad, m=ROOFB):
    lathe('tw', (x, y, z0), [(rad*1.15, 0), (rad, 2.5), (rad*0.94, h - 2), (rad*1.2, h), (rad*1.2, h + 2)], STONE, 20, False)
    for k in range(3): box('twin', (x, y - rad*0.98, z0 + h*(0.3 + 0.22*k)), (rad*0.3, 0.6, rad*0.6), BULB)
    lathe('cone', (x, y, z0 + h + 2), [(rad*1.45, 0), (rad*0.7, rad*1.5), (0.1, rad*3.6)], m, 24, False)
    top = z0 + h + 2 + rad*3.6
    tube('cpole', [(x, y, top - 1), (x, y, top + 6)], 0.3, GOLD, 5); obj('cflag', [(x, y, top + 6), (x + 7, y, top + 4.2), (x, y, top + 2.4)], [(0, 1, 2)], PINK)
    ball(x, y, top, rad*0.2, GOLD)
CY = 48.0
box('cbase', (0, CY, 3), (86, 44, 6), PATH)
box('keep', (0, CY + 4, 22), (58, 24, 32), STONE)
for x in range(-28, 29, 8): box('merlon', (x, CY - 8, 39.5), (4, 2.5, 3), STONE)
box('gatehouse', (0, CY - 12, 18), (24, 10, 24), STONE)
box('cdoor', (0, CY - 17.2, 14), (10, 0.6, 14), DOOR); obj('carch', [(5*math.cos(math.pi*i/16), CY - 17.55, 21 + 5*math.sin(math.pi*i/16)) for i in range(17)], [tuple(range(17))], DOOR)
for i in range(6): box('cstep', (0, CY - 23 - 1.2*(5 - i), 0.5*(i + 1)), (16, 1.4, 1.0*(i + 1)), PATH)
for x in (-20, -11, 11, 20): box('kwin', (x, CY - 8.2, 27), (4, 0.6, 8), BULB)
for x in (-38, -24, -12, 0, 12, 24, 38):                      # 탑 높이가 뒤집은 포물선을 그린다
    h = 66 - 0.028*x*x
    spire(x, CY + (10 if x == 0 else (-6 if abs(x) == 24 else 4)), 6, h, 6.5 if x == 0 else (5.6 if abs(x) == 38 else 4.4), PINK if abs(x) in (12,) else ROOFB)

# ═════ 회전목마, 찻잔, 그네, 낙하탑 ═════
TANPINK = glow('MarkPink', '#FF2E93', 1.3)
def text(body, x, y, z, size, m, depth=0.25):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.extrude = depth; cu.offset = size*0.018
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    tmp = bpy.data.objects.new('tmp', cu); bpy.context.scene.collection.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp); o = bpy.data.objects.new('text', me); bpy.context.scene.collection.objects.link(o)
    me.materials.clear(); me.materials.append(m); o.location = (x, y, z); o.rotation_euler = (math.pi/2, 0, 0)
    return o
def carousel(x, y):
    lathe('cbase', (x, y, 0), [(27, 0), (26, 3), (0.1, 3)], WHITE, 48, False); tube('cring', circle(x, y, 26.6, 3.2), 0.8, GOLD, 8)
    lathe('core', (x, y, 3), [(7, 0), (7, 17)], PINK, 16, False)
    for k in range(16):
        a = 2*math.pi*k/16; px, py = x + 20*math.cos(a), y + 20*math.sin(a)
        tube('pole', [(px, py, 3), (px, py, 20)], 0.35, GOLD, 6)
        z = 8 + 2.5*(k % 2); m = CANDY[k % 6]; tx, ty = -math.sin(a), math.cos(a)
        tube('horse', [(px - tx*2.6, py - ty*2.6, z), (px + tx*2.2, py + ty*2.2, z)], 1.4, WHITE, 8)
        tube('neck', [(px + tx*2.0, py + ty*2.0, z), (px + tx*3.4, py + ty*3.4, z + 2.8)], 0.8, WHITE, 8)
        ball(px + tx*3.8, py + ty*3.8, z + 3.0, 1.0, WHITE, 8); box('saddle', (px, py, z + 1.5), (2.0, 2.0, 0.7), m)
    lathe('crown', (x, y, 20), [(28, 0), (28, 3)], GOLD, 48, False)
    striped(x, y, 23, 29, 17, RED, WHITE, 24)
    for i in range(40): ball(x + 28.5*math.cos(2*math.pi*i/40), y + 28.5*math.sin(2*math.pi*i/40), 21.5, 0.8, BULB, 8)
carousel(0, -86)
def teacups(x, y):
    lathe('tbase', (x, y, 0), [(26, 0), (25, 2), (0.1, 2)], PURPLE, 40, False)
    for k in range(6):
        a = 2*math.pi*k/6; px, py = x + 16*math.cos(a), y + 16*math.sin(a); m = CANDY[k]
        lathe('cup', (px, py, 2), [(3.0, 0), (5.6, 2.0), (6.4, 5.4), (5.6, 5.2), (0.1, 2.0)], m, 20)
        tube('handle', [(px + 6.0, py, 6.0), (px + 8.6, py, 5.2), (px + 8.2, py, 3.4), (px + 5.4, py, 3.4)], 0.6, m, 6)
    lathe('pot', (x, y, 2), [(4, 0), (7, 4), (5, 9), (2, 10), (2.6, 11.5), (0.1, 12)], YEL, 24)
teacups(-112, -128)
def swings(x, y):
    lathe('sbase', (x, y, 0), [(15, 0), (14, 3), (5, 4), (4, 46)], BLUE, 24, False)
    lathe('shead', (x, y, 44), [(4, 0), (20, 3), (20, 6)], YEL, 32, False)
    striped(x, y, 50, 22, 10, PURPLE, WHITE, 20)
    for k in range(18):
        a = 2*math.pi*k/18; top = (x + 18*math.cos(a), y + 18*math.sin(a), 46); seat = (x + 31*math.cos(a), y + 31*math.sin(a), 22)
        tube('chain', [top, seat], 0.2, DARK, 4); box('seat', seat, (2.6, 2.6, 1.0), CANDY[k % 6]); ball(seat[0], seat[1], seat[2] + 2.0, 1.0, WHITE, 8)
swings(196, -150)
def drop(x, y):
    lathe('dbase', (x, y, 0), [(14, 0), (12, 5), (0.1, 5)], DARK, 8, False)
    for sx in (-3.5, 3.5):
        for sy in (-3.5, 3.5): tube('dpost', [(x + sx, y + sy, 5), (x + sx, y + sy, 150)], 0.8, ORANGE, 8)
    for z in range(10, 148, 9):
        tube('dlace', [(x - 3.5, y - 3.5, z), (x + 3.5, y - 3.5, z + 9), (x + 3.5, y + 3.5, z), (x - 3.5, y + 3.5, z + 9), (x - 3.5, y - 3.5, z)], 0.35, ORANGE, 4)
    for k in (1, 2, 3, 4):                                    # 떨어진 거리 ∝ 시간² : 1, 4, 9, 16
        z = 150 - 9*k*k
        tube('mark', [(x - 6, y - 6, z), (x + 6, y - 6, z), (x + 6, y + 6, z), (x - 6, y + 6, z), (x - 6, y - 6, z)], 0.9, TANPINK, 6)
        box('mplate', (x - 12, y - 6, z), (10, 0.8, 7), DARK); text(str(k*k), x - 12, y - 6.6, z, 6.0, BULB)
    lathe('gondola', (x, y, 108), [(7, 0), (12, 2), (12, 5), (6, 6)], PURPLE, 24, False)
    for k in range(12): ball(x + 11*math.cos(2*math.pi*k/12), y + 11*math.sin(2*math.pi*k/12), 115, 1.1, WHITE, 8)
    lathe('dcap', (x, y, 150), [(8, 0), (8, 3), (0.1, 12)], YEL, 16, False); ball(x, y, 165, 2.4, BULB)
drop(-108, 190); drop(108, 190)

# ═════ 정문, 가게, 길, 나무 ═════
disc('lawn', 0, 10, 330, 0.0, GRASS); disc('yard', 0, 20, 250, 0.2, PAVE)
box('avenue', (0, -200, 0.45), (30, 200, 0.3), PATH)
tube('loopway', circle(0, -86, 44, 0.3), 5.0, PATH, 6)
GY = -238.0
def turret(x, m):
    lathe('gtower', (x, GY, 0), [(11, 0), (9.5, 4), (9, 34), (11, 36), (11, 39)], WHITE, 20, False)
    for z in (12, 24): tube('gband', circle(x, GY, 9.6, z), 0.8, m, 8)
    for a in range(5): box('gwin', (x + 6*(a - 2)*0.5, GY - 9.2, 30), (1.6, 0.6, 4), BULB)
    striped(x, GY, 39, 13.5, 24, m, WHITE)
    tube('flagpole', [(x, GY, 63), (x, GY, 74)], 0.3, GOLD, 5)
    obj('flag', [(x, GY, 74), (x + 9, GY, 71.5), (x, GY, 69)], [(0, 1, 2)], YEL)
for x, m in ((-54, BLUE), (54, BLUE)): turret(x, m)
# 정문 기둥: 거대한 적분 기호 ∫
for sx in (-30, 30):
    lathe('ibase', (sx, GY, 0), [(10, 0), (9, 5), (6, 6), (0.1, 6)], WHITE, 24, False)
    S = [(-10, 16), (-9, 10), (-5, 7.5), (-1.5, 10), (-0.4, 18), (0, 30), (0, 45), (0.4, 62), (1.5, 74), (5, 81), (9, 78.5), (10, 72)]
    fine = []
    for i in range(len(S) - 1):
        p0, p1, p2, p3 = (Vector((S[k][0], 0, S[k][1])) for k in (max(i - 1, 0), i, i + 1, min(i + 2, len(S) - 1)))
        for j in range(8):
            t = j/8; fine.append(0.5*((2*p1) + (p2 - p0)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (3*p1 - p0 - 3*p2 + p3)*t*t*t))
    fine.append(Vector((S[-1][0], 0, S[-1][1])))
    tube('integral', [(sx + v.x, GY + v.y, v.z) for v in fine], 3.4, GOLD, 16)
    for v in (fine[0], fine[-1]): ball(sx + v.x, GY, v.z, 4.8, GOLD, 24)
    for z in (30, 45): tube('iring', circle(sx, GY, 5.0, z, 32), 0.7, RED, 6)
arch = [(26*math.cos(math.pi - math.pi*i/30), GY, 26 + 20*math.sin(math.pi*i/30)) for i in range(31)]
for dz, m, rad in ((0, RED, 2.2), (5, YEL, 1.6), (9, BLUE, 1.2)): tube('arch', [(x*(1 + dz/48), y, z + dz) for x, y, z in arch], rad, m, 10)
for x, y, z in arch[1::2]: ball(x, GY - 2.8, z, 1.0, BULB, 8)
for s in (-1, 1):
    box('wing', (s*42, GY, 9), (14, 9, 18), PINK); box('wroof', (s*42, GY, 19), (16, 11, 2), GOLD)
def stall(x, y, m):
    box('counter', (x, y, 3), (12, 9, 6), WHITE); box('top', (x, y, 6.3), (13, 10, 0.6), m)
    for sx in (-5.8, 5.8):
        for sy in (-4.3, 4.3): tube('spost', [(x + sx, y + sy, 6), (x + sx, y + sy, 11)], 0.35, GOLD, 5)
    striped(x, y, 11, 10, 7, m, WHITE, 12)
for i in range(4):
    for s in (-1, 1): stall(s*30, -138 - 24*i, CANDY[(i*2 + (s > 0)) % 6])
for i in range(9):
    for s in (-1, 1):
        y = -108 - 14.5*i
        tube('lamp', [(s*17, y, 0), (s*17, y, 10)], 0.45, DARK, 6); ball(s*17, y, 11, 1.4, BULB, 10)
def tree(x, y, s):
    lathe('trunk', (x, y, 0), [(1.0*s, 0), (0.8*s, 5*s)], TRUNK, 6, False); ball(x, y, 8*s, 5*s, LEAF, 10)
for _ in range(230):
    a, d = r.uniform(0, 2*math.pi), r.uniform(256, 320)
    x, y = d*math.cos(a), 10 + d*math.sin(a)
    if y < -200 and abs(x) < 90: continue
    tree(x, y, r.uniform(0.8, 1.5))
for x, y in ((-90, -40), (90, -40), (-58, -150), (58, -150), (-150, -130), (150, -130), (-170, 170), (170, 170), (-58, 120), (58, 120)):
    for _ in range(4): tree(x + r.uniform(-14, 14), y + r.uniform(-14, 14), r.uniform(0.7, 1.2))

# ═════ 둘레 울타리: 쇠창살, 기둥, 산울타리 ═════
IRON = mat('Iron', '#26304A', 0.4, 0.6); HEDGE = mat('Hedge', '#3E7030', 0.95)
FR, FC = 262.0, (0.0, 14.0)
def fp(a, rad=FR): return (FC[0] + rad*math.cos(a), FC[1] + rad*math.sin(a))
gap = math.asin(62/FR)
a0, a1 = 1.5*math.pi + gap, 3.5*math.pi - gap
npk = int((a1 - a0)*FR/3.2)
for i in range(npk + 1):
    a = a0 + (a1 - a0)*i/npk; x, y = fp(a)
    lathe('picket', (x, y, 0), [(0.32, 0), (0.32, 9.0), (0.85, 9.6), (0.05, 11.4)], IRON, 6, False)
for z, rad in ((2.0, 0.42), (7.8, 0.42)): tube('frail', [fp(a0 + (a1 - a0)*i/240) + (z,) for i in range(241)], rad, IRON, 6)
tube('hedge', [fp(a0 + (a1 - a0)*i/240, FR - 4.5) + (1.4,) for i in range(241)], 2.6, HEDGE, 8)
for i in range(29):
    a = a0 + (a1 - a0)*i/28; x, y = fp(a)
    box('fpillar', (x, y, 6.5), (4.6, 4.6, 13), STONE); box('fcap', (x, y, 13.5), (5.8, 5.8, 1.2), GOLD); ball(x, y, 16, 1.9, BULB, 10)
for s in (-1, 1):                                             # 정문과 울타리를 잇는 담
    x1, y1 = fp(1.5*math.pi + s*gap)
    for i in range(12):
        t = i/11; x, y = s*62 + (x1 - s*62)*t, GY + (y1 - GY)*t
        lathe('picket', (x, y, 0), [(0.32, 0), (0.32, 9.0), (0.85, 9.6), (0.05, 11.4)], IRON, 6, False)
    for z in (2.0, 7.8): tube('frail', [(s*62, GY, z), (x1, y1, z)], 0.42, IRON, 6)

# ═════ 좌표평면 광장: 축, 눈금, 사인(연두)과 그 미분인 코사인(분홍) ═════
AX = mat('AxisInk', '#2B3352', 0.6); SIN = mat('SinPaint', '#8FB300', 0.6); COS = mat('CosPaint', '#E0337F', 0.6)
OY = -86.0
def flat(name, pts, w, m, z):
    lf, rt = [], []
    for i, p in enumerate(pts):
        q0, q1 = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        dx, dy = q1[0] - q0[0], q1[1] - q0[1]; l = math.hypot(dx, dy) or 1
        lf.append((p[0] - dy/l*w/2, p[1] + dx/l*w/2, z)); rt.append((p[0] + dy/l*w/2, p[1] - dx/l*w/2, z))
    n = len(pts); obj(name, lf + rt, [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], m)
flat('xaxis', [(-228, OY), (228, OY)], 2.6, AX, 0.62); flat('yaxis', [(0, OY), (0, 150)], 2.6, AX, 0.62)
for x in range(-200, 201, 40):
    if x: flat('tick', [(x, OY - 6), (x, OY + 6)], 1.8, AX, 0.64)
obj('xarrow', [(246, OY, 0.66), (226, OY + 9, 0.66), (226, OY - 9, 0.66)], [(0, 1, 2)], AX)
obj('yarrow', [(0, 168, 0.66), (-9, 148, 0.66), (9, 148, 0.66)], [(0, 1, 2)], AX)
xs = [-214 + 428*i/300 for i in range(301)]
flat('sin', [(x, OY + 40*math.sin(x/34)) for x in xs], 5.0, SIN, 0.68)
flat('cos', [(x, OY + 40*math.cos(x/34)) for x in xs], 3.0, COS, 0.70)

# ═════ 전광판과 탑승장 ═════
def board(x, y, z, w, h):
    box('board', (x, y, z), (w, 2.0, h), DARK)
    tube('bframe', [(x - w/2, y - 1.2, z - h/2), (x + w/2, y - 1.2, z - h/2), (x + w/2, y - 1.2, z + h/2), (x - w/2, y - 1.2, z + h/2), (x - w/2, y - 1.2, z - h/2)], 0.8, GOLD, 8)
    for i in range(int(w/5) + 1):
        for dz in (-h/2 - 1.6, h/2 + 1.6): ball(x - w/2 + w*i/int(w/5), y - 1.2, z + dz, 0.8, BULB, 8)
MY = GY - 6
board(0, MY, 62, 66, 17)
text('∫', -26, MY - 1.3, 62, 12.0, BULB); text('b', -22.5, MY - 1.3, 67, 4.0, BULB); text('a', -22.6, MY - 1.3, 57.0, 4.6, BULB)
text('f(x) dx = F(b) − F(a)', 5.5, MY - 1.3, 62, 5.4, BULB)
def station(x, y, sign, col):
    box('deck', (x, y, 5), (34, 14, 2), PATH)
    for sx in (-15, 0, 15):
        for sy in (-5.5, 5.5): tube('stpost', [(x + sx, y + sy, 0), (x + sx, y + sy, 19)], 0.7, WHITE, 6)
    curved_b = mark(); striped(0, 0, 19, 12, 7, col, WHITE, 16, False)
    for o in set(bpy.context.scene.objects) - curved_b: o.matrix_basis = Matrix.Translation((x, y, 0)) @ Matrix.Diagonal((1.6, 0.8, 1, 1)) @ o.matrix_basis
    board(x, y - 11, 19, 24, 11); text(sign, x, y - 12.3, 19, 7.0, BULB)
    for k in range(4):                                        # 지그재그 대기줄
        yy = y - 16 - 4*k
        tube('queue', [(x - 14, yy, 2.6), (x + 14, yy, 2.6)], 0.3, STEEL, 5)
        for qx in range(-14, 15, 7): tube('qpost', [(x + qx, yy, 0), (x + qx, yy, 2.8)], 0.3, STEEL, 5)
station(-112, -30, 'dy/dx', RED)
station(112, -34, '∫ f dx', BLUE)

# ═════ 먹거리 광장, 벤치, 풍선 ═════
def table(x, y, m):
    lathe('tleg', (x, y, 0), [(0.4, 0), (0.4, 3.2), (3.0, 3.4), (3.0, 3.8), (0.1, 3.8)], WHITE, 12, False)
    tube('upole', [(x, y, 3.8), (x, y, 9)], 0.25, STEEL, 5); striped(x, y, 8.2, 5.2, 2.6, m, WHITE, 10, False)
for i in range(4):
    for j in range(3): table(-190 + 17*i + 6*(j % 2), -122 - 17*j, CANDY[(i + j) % 6])
for i in range(3): stall(-192 + 28*i, -102, CANDY[(i*2 + 1) % 6])
for i in range(7):
    for s in (-1, 1):
        y = -114 - 17*i
        box('bench', (s*12.4, y, 2.0), (2.4, 7, 0.8), TRUNK); box('bback', (s*13.6, y, 3.4), (0.6, 7, 2.2), TRUNK)
for bx, by in ((-34, -212), (34, -196), (-44, -100), (46, -118)):
    for k in range(7):
        dx, dy, dz = r.uniform(-4, 4), r.uniform(-4, 4), r.uniform(11, 18)
        tube('string', [(bx, by, 4), (bx + dx, by + dy, dz)], 0.08, DARK, 3); ball(bx + dx, by + dy, dz + 1.6, 1.8, CANDY[k % 6], 10)
    box('cart', (bx, by, 2), (4, 4, 4), RED)

def preview(): box('far', (0, 0, -0.3), (2600, 2600, 0.3), GRASS)
args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-300, -520, 440), (0, -12, 20), 48),
         ('gate', (-40.0, -610.0, 150.0), (0, -20, 66), 50),
         ('sign', (0.0, -430.0, 70.0), (0, -238, 48), 70)]
export_and_render('CalculusPark', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, after_export=preview)
