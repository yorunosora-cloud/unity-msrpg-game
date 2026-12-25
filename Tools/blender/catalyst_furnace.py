"""촉매의 영원한 화로 (피지컬리아 공국): 성채 한가운데 돔형 거대 화로와 꺼지지 않는 불기둥.
입구 앞은 에너지 언덕(높은 계단 길 + 촉매 터널의 낮은 길). 겉모습만 만든다.
실행: blender -b -P catalyst_furnace.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1889)

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
STONE = mat('Soot', '#6A5A50'); STONE2 = mat('SootDark', '#54473F'); TRIM = mat('SootLight', '#8E7C6C'); IRON = mat('BlackIron', '#2E2E34', 0.45, 0.8)
BRASS = mat('Brass', '#B08D57', 0.3, 0.9); GOLD = mat('Gold', '#C9A646', 0.3, 0.9); PAVE = mat('Pave', '#4C443F'); SLATE = mat('Slate', '#33333E', 0.6, 0.3)
FIRE1 = glow('NeonFireOut', '#F0501C', 2.6); FIRE2 = glow('NeonFireMid', '#F89030', 3.2); FIRE3 = glow('NeonFireCore', '#FFD860', 4.5)
EMBER = glow('NeonEmber', '#FF8A30', 3.0); CATA = glow('NeonCatalyst', '#48E0C0', 3.5)

def ball(x, y, z, r, m, seg=12):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/8) + 0.02, r - r*math.cos(math.pi*i/8)) for i in range(9)], m, seg)
def rbox(name, c, size, material, rz=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def flame(x, y, z, h, r, lean=(0, 0)):
    """겹겹의 불꽃: 바깥 주황, 가운데, 노란 심. 비틀리며 올라간다."""
    for k, (m, hk, rk) in enumerate(((FIRE1, 1.0, 1.0), (FIRE2, 0.8, 0.72), (FIRE3, 0.55, 0.45))):
        n, seg = 16, 14; v = []
        for j in range(n + 1):
            t = j/n
            rad = r*rk*(math.sin(math.pi*min(1.0, 0.12 + t*0.88))**0.9)*(1 - 0.35*t) + 0.02
            for i in range(seg):
                a = 2*math.pi*i/seg
                w = 1 + 0.28*math.sin(3*a + t*9 + k*2)*(t**0.5)
                v.append((x + lean[0]*t*t + rad*w*math.cos(a + t*1.6), y + lean[1]*t*t + rad*w*math.sin(a + t*1.6) - 0.02*k, z + h*hk*t*(1 + (0.12*math.sin(5*a + k) if j > n - 4 else 0))))
        # 바깥 겹은 앞쪽을 열어 안의 심이 보인다
        f = [(j*seg + i, j*seg + (i+1) % seg, (j+1)*seg + (i+1) % seg, (j+1)*seg + i) for j in range(n) for i in range(seg) if not (k < 2 and (i*3 + j) % 7 in (0, 1) and j > 5)]
        obj('flame', v, f, m, True)
def arch_pts(w, spring, z0, n=10):
    r = w/2
    pts = [(-r, z0), (-r, spring)] + [(-r + r*math.sin(math.pi/2*i/n)*1.0, spring + r*1.15*math.sin(math.pi/2*i/n)**0.7) for i in range(1, n + 1)]
    return pts + [(-u, z) for u, z in pts[::-1][1:]]
def mouth(cx, cy, rz, w, spring, z0, glowm, frame=IRON):
    """아치 아궁이/문. rz 방향(바깥)으로 향한다. 앞(-Y)이 rz=0."""
    c, s = math.cos(rz), math.sin(rz)
    P = lambda u, z, d=0.0: (cx + u*c + d*s, cy + u*s - d*c, z)
    pts = arch_pts(w, spring, z0)
    obj('mouth', [P(u, z) for u, z in pts], [tuple(range(len(pts)))], glowm)
    tube('mframe', [P(u, z, 0.5) for u, z in pts], 0.9, frame, 8)
    tube('mframe2', [P(u*1.18, z + (0.9 if z > spring else 0), 0.3) for u, z in pts], 0.55, TRIM, 6)
    for i in range(-2, 3):
        u = i*w/6
        tube('grate', [P(u, z0, 0.35), P(u, spring + w*0.42 - abs(i)*w*0.07, 0.35)], 0.22, IRON, 5)
    tube('grateh', [P(-w/2, (z0 + spring)/2, 0.35), P(w/2, (z0 + spring)/2, 0.35)], 0.22, IRON, 5)

# ═════ 중앙 화로 ═════
CY, R = 30.0, 34.0
for r, z, h, m in ((R + 6, 0, 3, STONE2), (R + 3, 3, 3, STONE)): lathe('base', (0, CY, z), [(r, 0), (r, h)], m, 32, False)
lathe('drum', (0, CY, 6), [(R, 0), (R, 24)], STONE, 32, False)
lathe('drumband', (0, CY, 28), [(R + 1.6, 0), (R + 1.6, 3)], IRON, 32, False)
dome = [(R*math.cos(math.radians(a)), 31 + R*0.92*math.sin(math.radians(a))) for a in range(0, 73, 8)]
lathe('dome', (0, CY, 0), dome, STONE2, 32, False)
for i in range(16):                                       # 검은 철 골조
    a = 2*math.pi*i/16 + math.pi/16
    tube('rib', [(r*1.015*math.cos(a), CY + r*1.015*math.sin(a), z + 0.3) for r, z in dome], 0.9, IRON, 6)
    tube('rib0', [((R + 0.4)*math.cos(a), CY + (R + 0.4)*math.sin(a), 6), ((R + 0.4)*math.cos(a), CY + (R + 0.4)*math.sin(a), 29)], 1.0, IRON, 6)
    lathe('pinn', ((R + 0.8)*math.cos(a), CY + (R + 0.8)*math.sin(a), 31), [(1.4, 0), (0.9, 3), (0.05, 10)], TRIM, 8, False)
for a in range(0, 360, 45):                               # 아궁이: 앞은 크게
    rz = math.radians(a)
    big = a == 0
    mouth((R + 0.3)*math.sin(rz), CY - (R + 0.3)*math.cos(rz), rz, 17 if big else 9, 16 if big else 14, 6.0, FIRE2 if big else EMBER)
    mouth_z = 45
    if a % 90 == 45 or big:                               # 돔의 둥근 창
        rr = R*math.cos(math.radians(28)) + 0.8
        ball(rr*math.sin(rz), CY - rr*math.cos(rz), 46.5, 3.0, EMBER)
        tube('porth', [(rr*math.sin(rz) + 3.6*math.cos(t)*math.cos(rz), CY - rr*math.cos(rz) + 3.6*math.cos(t)*math.sin(rz) - 2.4*math.cos(rz), 46.5 + 3.6*math.sin(t)) for t in [2*math.pi*i/20 for i in range(21)]], 0.55, BRASS, 6)
TOP = 31 + R*0.92*math.sin(math.radians(72))
rtop = R*math.cos(math.radians(72))
lathe('crown', (0, CY, TOP - 1), [(rtop + 1, 0), (rtop + 2.5, 3), (rtop + 1, 7), (rtop + 3.5, 9)], IRON, 24, False)
lathe('crownrim', (0, CY, TOP + 8), [(rtop + 3.6, 0), (rtop + 3.6, 1.2)], GOLD, 24, False)
for i in range(12):
    a = 2*math.pi*i/12
    lathe('tooth', ((rtop + 3.2)*math.cos(a), CY + (rtop + 3.2)*math.sin(a), TOP + 8), [(1.0, 0), (0.05, 8)], IRON, 6, False)
flame(0, CY, TOP + 6, 80, 15, (6, 0))                     # 꺼지지 않는 불기둥
for i in range(5):
    a = 2*math.pi*i/5
    flame(7*math.cos(a), CY + 7*math.sin(a), TOP + 6, random.uniform(24, 38), 5, (4*math.cos(a), 4*math.sin(a)))

# ═════ 성채: 성벽, 망루, 성문 ═════
W, Y0, Y1 = 78.0, -38.0, 100.0
rbox('yard', (0, 31, 0.1), (2*W + 8, Y1 - Y0 + 8, 0.2), PAVE)
def wall(p0, p1, h=14.0):
    p0, p1 = Vector((*p0, 0)), Vector((*p1, 0)); d = p1 - p0; L = d.length; ang = math.atan2(d.y, d.x); mid = (p0 + p1)/2
    rbox('wall', (mid.x, mid.y, h/2), (L, 5, h), STONE, rz=ang)
    rbox('wbase', (mid.x, mid.y, 1.5), (L, 6.4, 3), STONE2, rz=ang)
    rbox('wtop', (mid.x, mid.y, h + 0.4), (L, 6.2, 0.8), TRIM, rz=ang)
    n = int(L/4)
    for i in range(n):
        q = p0 + d*((i + 0.5)/n)
        rbox('merlon', (q.x, q.y, h + 2.0), (2.2, 6.0, 2.4), STONE, rz=ang)
def tower(x, y, h=30.0, r=8.0):
    lathe('tower', (x, y, 0), [(r + 1.2, 0), (r, 4), (r, h)], STONE, 16, False)
    lathe('tband', (x, y, h*0.55), [(r + 0.5, 0), (r + 0.5, 1.2)], IRON, 16, False)
    lathe('tcorbel', (x, y, h), [(r, 0), (r + 1.6, 2), (r + 1.6, 4)], TRIM, 16, False)
    lathe('troof', (x, y, h + 4), [(r + 1.2, 0), (r*0.55, 7), (1.2, 13)], SLATE, 16, False)
    lathe('brazier', (x, y, h + 17), [(1.0, 0), (2.4, 1.4)], IRON, 10, False)
    flame(x, y, h + 18, 9, 2.4)
    for a in range(0, 360, 90):
        t = math.radians(a)
        mouth(x + (r + 0.15)*math.sin(t), y - (r + 0.15)*math.cos(t), t, 2.4, h*0.72, h*0.6, EMBER)
for x in (-W, W):
    for y in (Y0, Y1): tower(x, y)
    tower(x, 31, 24, 6.5)
wall((-W, Y1), (W, Y1)); wall((-W, Y0), (-W, Y1)); wall((W, Y0), (W, Y1))
wall((-W, Y0), (-17, Y0)); wall((17, Y0), (W, Y0))
# 성문: 두 망루 + 뾰족 아치 + 박공
for sx in (-1, 1): tower(sx*15, Y0, 34, 6.5)
for y in (Y0 - 3, Y0 + 3):
    tube('garch', [(u, y, z) for u, z in arch_pts(17, 13, 0)], 1.6, TRIM, 8)
rbox('gtop', (0, Y0, 27), (18, 6, 8), STONE); rbox('gtrim', (0, Y0, 31.4), (19, 7, 0.8), TRIM)
obj('gable', [(-10, Y0 - 3.6, 31.8), (10, Y0 - 3.6, 31.8), (0, Y0 - 3.6, 45)], [(0, 1, 2)], STONE2)
tube('gline', [(-10.6, Y0 - 4, 31.6), (0, Y0 - 4, 45.8), (10.6, Y0 - 4, 31.6)], 0.7, IRON, 8)
ball(0, Y0 - 4, 47, 1.4, GOLD)
ring = [(3.6*math.cos(t), Y0 - 3.9, 36 + 3.6*math.sin(t)) for t in [2*math.pi*i/24 for i in range(25)]]
tube('gring', ring, 0.5, GOLD, 6); ball(0, Y0 - 3.4, 36, 2.4, EMBER)

# ═════ 황동 관과 반응로 ═════
def pipe(pts, r=1.1):
    tube('pipe', pts, r, BRASS, 8)
    for i in range(len(pts) - 1):
        a, b = Vector(pts[i]), Vector(pts[i+1]); d = (b - a).normalized()
        for t in (0.04, 0.96):
            p = a.lerp(b, t)
            tube('flange', [tuple(p - d*0.35), tuple(p + d*0.35)], r*1.45, IRON, 8)
for sx in (-1, 1):
    for z in (7.0, 10.5):
        pipe([(sx*(W + 3.6), Y0 + 9, z), (sx*(W + 3.6), 22, z), (sx*(W + 3.6), 40, z), (sx*(W + 3.6), Y1 - 9, z)], 0.9)
    pipe([(sx*30, CY, 22), (sx*52, CY, 22), (sx*52, CY + 28, 22), (sx*52, CY + 28, 8)], 1.6)
    pipe([(sx*24, CY + 24, 30), (sx*40, CY + 46, 30), (sx*40, Y1 - 4, 30), (sx*40, Y1 - 4, 10)], 1.3)
    for ry in (58.0, 6.0):                                # 반응로
        x = sx*55
        lathe('rbase', (x, ry, 0), [(7, 0), (7, 1.5)], STONE2, 16, False)
        for a in range(4): t = math.pi/4 + math.pi/2*a; tube('rleg', [(x + 5.6*math.cos(t), ry + 5.6*math.sin(t), 0), (x + 4.6*math.cos(t), ry + 4.6*math.sin(t), 8)], 0.7, IRON, 6)
        lathe('vessel', (x, ry, 4.5), [(1.5, 0), (5.5, 2), (6.2, 6), (5.5, 11), (2.5, 13.5), (1.4, 14)], BRASS, 20)
        for z in (7.5, 14): lathe('hoop', (x, ry, z), [(6.35, 0), (6.35, 0.9)], IRON, 20, False)
        ball(x - sx*6.1, ry, 10.8, 1.4, CATA if ry > 30 else EMBER)
        pipe([(x, ry, 18), (x, ry, 24), (x - sx*14, ry + (CY - ry)*0.4, 24)], 0.9)
for x, y, h in ((-62, 84, 46), (-48, 90, 36), (62, 84, 52), (30, 92, 40)):   # 굴뚝
    lathe('chim', (x, y, 0), [(4.2, 0), (3.0, h)], STONE2, 14, False)
    for f in (0.45, 0.72, 0.98): lathe('chband', (x, y, h*f), [(4.2 - 1.2*f, 0), (4.2 - 1.2*f, 1.0)], IRON, 14, False)
    flame(x, y, h + 0.5, 7, 2.2, (2, 0))

def gear(x, y, z, r, axis, m, teeth=None):
    """axis = 'x' 또는 'y' 를 향해 선 톱니바퀴."""
    P = (lambda a, rr, d: (x + d, y + rr*math.cos(a), z + rr*math.sin(a))) if axis == 'x' else (lambda a, rr, d: (x + rr*math.cos(a), y + d, z + rr*math.sin(a)))
    n = teeth or max(10, int(r*3.2))
    pts = []
    for i in range(n*4):
        a = 2*math.pi*i/(n*4); pts.append((a, r if i % 4 in (0, 1) else r*0.84))
    v = [P(a, rr, d) for d in (-0.6, 0.6) for a, rr in pts] + [P(a, r*0.6, d) for d in (-0.6, 0.6) for a, rr in pts]
    N = len(pts); f = []
    for i in range(N):
        j = (i+1) % N
        f += [(i, j, N + j, N + i), (i, 2*N + i, 2*N + j, j), (N + i, N + j, 3*N + j, 3*N + i), (2*N + i, 3*N + i, 3*N + j, 2*N + j)]
    obj('gear', v, f, m)
    for i in range(6): tube('spoke', [P(math.pi*i/3, 0, 0), P(math.pi*i/3, r*0.64, 0)], r*0.06, m, 6)
    tube('hub', [P(0, 0, -1.2), P(0, 0, 1.2)], r*0.15, IRON, 10)
# 오른쪽(물리 대륙 쪽): 맞물린 정밀 톱니. 왼쪽: 몇 개만
for y, z, r in ((-20, 9, 8), (-6.8, 14, 6), (4, 9, 5.4), (46, 10, 9), (60, 16, 6.5), (71, 10, 6), (82, 14, 7)):
    gear(W + 6.0, y, z, r, 'x', BRASS if r > 6 else GOLD)
for x, z, r in ((36, 10, 8), (48, 17, 6), (62, 9, 6.5)): gear(x, Y0 - 3.6, z, r, 'y', BRASS if r > 6 else GOLD)
gear(-(W + 6.0), 56, 9, 7, 'x', IRON); gear(-50, Y0 - 3.6, 9, 6, 'y', IRON)

# ═════ 에너지 언덕: 높은 계단 길과 낮은 촉매 터널 ═════
H0, H1, YA, YB = 0.3, 13.0, -116.0, -52.0               # 시작·끝 높이가 같다(반응 전후), 가운데가 고개
def hill(y):
    t = (y - YA)/(YB - YA)
    return H0 + (H1 - H0)*math.sin(math.pi*t)**2
steps = 40
for i in range(steps):
    ya, yb = YA + (YB - YA)*i/steps, YA + (YB - YA)*(i+1)/steps
    top = hill((ya + yb)/2); ym = (ya + yb)/2
    for x0, x1 in ((-22, -4.5), (4.5, 22)):               # 언덕 양쪽 몸통(가운데는 터널)
        rbox('mound', ((x0 + x1)/2, ym, top/2), (x1 - x0, yb - ya, top), STONE2 if i % 2 else STONE)
    if top > 7.4: rbox('tunroof', (0, ym, (top + 6.8)/2), (9, yb - ya, top - 6.8), STONE2 if i % 2 else STONE)
    rbox('tread', (13.2, ym, top + 0.2), (8, yb - ya + 0.1, 0.5), TRIM)       # 넘어가는 계단 길
for sx in (-1, 1):
    tube('hillrail', [(sx*22, YA + (YB - YA)*i/30, hill(YA + (YB - YA)*i/30) + 1.2) for i in range(31)], 0.5, IRON, 8)
    tube('hillline', [(sx*22.3, YA + (YB - YA)*i/30, hill(YA + (YB - YA)*i/30)*0.99 + 0.3) for i in range(31)], 0.35, EMBER, 6)
    for i in range(0, 31, 5):
        y = YA + (YB - YA)*i/30
        ball(sx*22, y, hill(y) + 2.6, 0.9, FIRE3, 8); tube('post', [(sx*22, y, hill(y)), (sx*22, y, hill(y) + 2.0)], 0.35, IRON, 6)
ya_t, yb_t = -100.0, -68.0                               # 터널 입구
for y in (ya_t, yb_t):
    tube('tarch', [(u, y, z) for u, z in arch_pts(9.6, 3.6, 0.2)], 0.8, BRASS, 8)
    tube('tarchglow', [(u*0.9, y - 0.2 if y == ya_t else y + 0.2, z*0.94) for u, z in arch_pts(9.6, 3.6, 0.2)], 0.28, CATA, 6)
rbox('lowpath', (0, (YA + YB)/2, 0.35), (8.4, YB - YA, 0.2), CATA)
for i in range(1, 16): rbox('lowslab', (0, YA + (YB - YA)*i/16, 0.5), (7.6, 2.6, 0.15), PAVE)
rbox('road', (0, -46, 0.3), (30, 16, 0.3), PAVE)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-190, -270, 175), (0, 8, 40), 45),
         ('gate', (-24.0, -188.0, 20.0), (0, 0, 58), 27)]
export_and_render('CatalystFurnace', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#453F3E', night='dusk')
