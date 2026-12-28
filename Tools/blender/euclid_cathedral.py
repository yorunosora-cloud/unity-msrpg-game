"""유클리드 대성당 (아틀란티스): 3:4:5 직각삼각형 본당과 세 변 위의 정사각형 예배당. 지붕 칸 수 3×3 + 4×4 = 5×5. 직선과 원만 쓴다. 겉모습만 만든다.
실행: blender -b -P euclid_cathedral.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)

def glow(n, c, k, alpha=1.0, rough=0.5, metal=0.0):
    m = mat(n, c, rough, metal); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k; b.inputs['Alpha'].default_value = alpha
    return m
WHITE = mat('Marble', '#D9D4C6', 0.6); SHADE = mat('MarbleShade', '#B9B3A2', 0.7); DEEP = mat('MarbleDeep', '#8E8878', 0.8); ROOF = mat('RoofMarble', '#CFD0C2', 0.5)
GOLD = mat('Gold', '#D8A93A', 0.3, 0.85); LIME = glow('Lime', '#A8B000', 0.1); LIMEGLASS = glow('LimeGlass', '#9CA81E', 0.25, 1.0, 0.2); SKY = glow('PaleGlass', '#BFD0A0', 0.15, 1.0, 0.15)
GLASS = glow('HallGlass', '#DCE86A', 0.12, 0.55, 0.08); PAVE = mat('Paving', '#8F8B7C', 0.95); GRASS = mat('Plain', '#7E9440', 1.0); HEDGE = mat('Hedge', '#6E8A34', 0.9); TRUNK = mat('Trunk', '#8A7A60', 0.9)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def circle(cx, cy, rad, z, n=128): return [(cx + rad*math.cos(2*math.pi*i/n), cy + rad*math.sin(2*math.pi*i/n), z) for i in range(n + 1)]
def vcircle(cx, y, cz, rad, n=72): return [(cx + rad*math.cos(2*math.pi*i/n), y, cz + rad*math.sin(2*math.pi*i/n)) for i in range(n + 1)]
def vdisc(name, cx, y, cz, rad, m, n=72): obj(name, [(cx + rad*math.cos(2*math.pi*i/n), y, cz + rad*math.sin(2*math.pi*i/n)) for i in range(n)], [tuple(range(n))], m)
def window(x, y, zb, w, h, m=LIMEGLASS):
    """반원 머리를 가진 창 (앞면은 -y)."""
    pts = [(x - w/2, zb), (x + w/2, zb)] + [(x + w/2*math.cos(math.pi*i/14), zb + h + w/2*math.sin(math.pi*i/14)) for i in range(15)]
    obj('window', [(px, y, pz) for px, pz in pts], [tuple(range(len(pts)))], m)
    tube('wframe', [(px, y - 0.25, pz) for px, pz in pts[1:] + pts[:2]], 0.45, GOLD, 6)
    box('mull', (x, y - 0.25, zb + h/2), (0.35, 0.3, h), WHITE)
    tube('wring', vcircle(x, y - 0.25, zb + h, w*0.26), 0.25, WHITE, 5)
def spire(x, y, zb, w, h_tower, h_spire):
    """정사각 탑 + 원 고리 + 사각뿔."""
    box('tower', (x, y, zb + h_tower/2), (w, w, h_tower), WHITE)
    for a in range(4):
        b = mark()
        window(0, -w/2 - 0.2, zb + h_tower*0.45, w*0.42, h_tower*0.28)
        vdisc('oc', 0, -w/2 - 0.2, zb + h_tower*0.2, w*0.17, SKY); tube('ocr', vcircle(0, -w/2 - 0.4, zb + h_tower*0.2, w*0.19), 0.5, GOLD, 6)
        transform(b, Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.pi/2*a, 4, 'Z'))
    for dz in (0.0, h_tower*0.36, h_tower): box('cornice', (x, y, zb + dz), (w*1.14, w*1.14, 1.4), SHADE)
    top = zb + h_tower
    for sx in (-1, 1):
        for sy in (-1, 1):
            px, py = x + sx*w*0.48, y + sy*w*0.48
            box('pin', (px, py, top + 3.5), (2.4, 2.4, 7), WHITE); lathe('pincap', (px, py, top + 7), [(1.9, 0), (0.05, 8)], GOLD, 4, False)
    b = mark(); lathe('spire', (0, 0, 0), [(w*0.62, 0), (0.05, h_spire)], ROOF, 4, False)
    for k in range(4):
        a = math.pi/2*k
        tube('sedge', [(w*0.62*math.cos(a), w*0.62*math.sin(a), 0.1), (0, 0, h_spire + 0.1)], 0.45, GOLD, 5)
    transform(b, Matrix.Translation((x, y, top + 0.5)) @ Matrix.Rotation(math.pi/4, 4, 'Z'))
    for f, rr in ((0.45, 0.62), (0.68, 0.46)): tube('halo', circle(x, y, w*rr, top + h_spire*f, 72), 0.4, LIME, 6)
    lathe('orb', (x, y, top + h_spire - 1), [(0.1, 0), (2.2, 2.2), (0.1, 4.4)], GOLD, 24)

U, H = 24.0, 36.0                                             # 한 칸 = 24m
def chapel(n, front=False):
    """한 변이 n칸인 정사각 예배당. 원점 중심, 바깥쪽이 -y."""
    s = n*U; h = s/2
    box('plinth', (0, 0, 2.0), (s, s, 4.0), DEEP); box('plinth2', (0, 0, 4.6), (s - 1.5, s - 1.5, 1.2), SHADE)
    box('walls', (0, 0, 5 + H/2), (s - 5, s - 5, H), WHITE)
    box('cornice', (0, 0, 5 + H + 0.9), (s - 1.5, s - 1.5, 1.8), SHADE)
    box('band', (0, 0, 5 + H + 2.3), (s - 3.0, s - 3.0, 1.0), GOLD)
    for side in (0, 1, 3):                                    # 삼각형과 맞닿는 뒷면은 비움
        b = mark()
        y = -h + 2.5
        for i in range(n + 1):                                # 곧은 버팀벽과 소첨탑
            x = -h + 2.5 + (s - 5)*i/n
            box('pilaster', (x, y - 0.8, 5 + H/2), (2.6, 2.2, H), SHADE)
            v = [(x + dx, y - 1.6 - dy, z) for dx in (-1.1, 1.1) for dy, z in ((0, 5), (4.0, 5), (0, 5 + H*0.66))]
            obj('buttress', v, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], SHADE)
            box('finbase', (x, y - 0.3, 5 + H + 5), (2.2, 2.2, 5), WHITE); lathe('fin', (x, y - 0.3, 5 + H + 7.5), [(1.7, 0), (0.05, 7)], GOLD, 4, False)
        for i in range(n):
            x = -h + 2.5 + (s - 5)*(i + 0.5)/n
            if front and side == 0 and abs(x) < U: continue
            window(x, y - 0.15, 12, (s - 5)/n*0.45, 17)
        transform(b, Matrix.Rotation(math.pi/2*side, 4, 'Z'))
    tube('square', [(-h + 1, -h + 1, 5 + H + 3.2), (h - 1, -h + 1, 5 + H + 3.2), (h - 1, h - 1, 5 + H + 3.2), (-h + 1, h - 1, 5 + H + 3.2), (-h + 1, -h + 1, 5 + H + 3.2)], 1.9, GOLD, 8)
    cell = (s - 4)/n                                           # 지붕: n×n 사각뿔
    zr = 5 + H + 2.8
    for i in range(n):
        for j in range(n):
            x, y = -s/2 + 2 + cell*(i + 0.5), -s/2 + 2 + cell*(j + 0.5)
            a, t = cell/2 - 0.9, 11.0
            v = [(x - a, y - a, zr), (x + a, y - a, zr), (x + a, y + a, zr), (x - a, y + a, zr), (x, y, zr + t)]
            obj('cellroof', v, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], ROOF)
            for k in range(4): tube('hip', [v[k], v[4]], 0.3, GOLD, 4)
            tube('celledge', v[:4] + v[:1], 0.55, LIME, 4)
            lathe('cellorb', (x, y, zr + t - 0.4), [(0.1, 0), (0.9, 0.9), (0.1, 1.8)], GOLD, 10)

L, R_, T = (-60.0, 0.0), (60.0, 0.0), (-16.8, 57.6)           # 3:4:5 → 72 : 96 : 120
for n, a, b_, nrm, fr in ((5, L, R_, (0, -1), True), (3, L, T, (-0.8, 0.6), False), (4, T, R_, (0.6, 0.8), False)):
    half = n*U/2
    cx, cy = (a[0] + b_[0])/2 + nrm[0]*half, (a[1] + b_[1])/2 + nrm[1]*half
    b = mark()
    chapel(n, fr)
    spire(0, 0, 5 + H + 2, {3: 16, 4: 19, 5: 23}[n], {3: 30, 4: 36, 5: 44}[n], {3: 56, 4: 68, 5: 86}[n])
    transform(b, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.atan2(nrm[0], -nrm[1]), 4, 'Z'))

# ═════ 가운데 직각삼각형 본당: 낮은 벽 + 유리 삼각뿔, 내접원 ═════
tri = (L, R_, T)
obj('hall', [(x, y, 0) for x, y in tri] + [(x, y, 46) for x, y in tri], [(0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5), (3, 4, 5)], SHADE)
IN = (-60 + 48, 24.0)                                         # 내심 (접선 길이 48, 반지름 24)
apex = (IN[0], IN[1], 72)
for i in range(3):
    p, q = tri[i], tri[(i + 1) % 3]
    obj('tent', [(p[0], p[1], 47), (q[0], q[1], 47), apex], [(0, 1, 2)], GLASS)
    tube('tedge', [(p[0], p[1], 47), apex], 1.0, GOLD, 8); tube('tbase', [(p[0], p[1], 47), (q[0], q[1], 47)], 1.3, GOLD, 8)
    for f in (0.25, 0.5, 0.75): tube('tmull', [(p[0] + (q[0] - p[0])*f, p[1] + (q[1] - p[1])*f, 47), apex], 0.3, WHITE, 5)
tube('incircle', circle(IN[0], IN[1], 23.4, 48.5), 1.0, LIME, 8)
lathe('apexorb', (apex[0], apex[1], apex[2] - 1), [(0.1, 0), (3, 3), (0.1, 6)], GOLD, 24)

# ═════ 정면: 솟은 파사드, 원 여섯 개의 장미창, 대문 ═════
FY = -120.0
box('facade', (0, FY + 3, 36), (50, 8, 62), WHITE)
obj('pediment', [(x, y, z) for y in (FY - 1.5, FY + 7) for x, z in ((-28, 67), (28, 67), (0, 88))], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)], WHITE)
tube('pedge', [(-28, FY - 1.8, 67), (28, FY - 1.8, 67), (0, FY - 1.8, 88), (-28, FY - 1.8, 67)], 0.8, GOLD, 8)
tube('pring', vcircle(0, FY - 1.9, 74.5, 4.5), 0.7, LIME, 8)
for x in (-27, 27):
    box('jamb', (x, FY + 1, 38), (6, 8, 68), SHADE); lathe('jcap', (x, FY + 1, 72), [(4.4, 0), (0.05, 20)], GOLD, 4, False)
RZ, RR = 46.0, 18.0
vdisc('rosebg', 0, FY - 1.2, RZ, RR, SKY)
vdisc('rosecore', 0, FY - 1.35, RZ, RR/2, LIMEGLASS)
for k in range(6):                                            # 컴퍼스만으로 그리는 여섯 꽃잎
    a = math.pi/3*k + math.pi/2
    tube('petal', vcircle(RR/2*math.cos(a), FY - 1.6, RZ + RR/2*math.sin(a), RR/2), 0.4, GOLD, 6)
tube('rosecentre', vcircle(0, FY - 1.6, RZ, RR/2), 0.4, GOLD, 6)
tube('roserim', vcircle(0, FY - 1.6, RZ, RR), 1.3, GOLD, 10); tube('roserim2', vcircle(0, FY - 1.2, RZ, RR + 2.6), 0.8, SHADE, 8)
window(0, FY - 1.2, 5, 14, 12, LIME)
for x in (-17, 17): window(x, FY - 1.2, 8, 7, 13)
for i in range(8): box('step', (0, FY - 3 - 1.6*(7 - i), 0.32*(i + 1)), (56 - i*2, 1.8, 0.64*(i + 1)), SHADE)

# ═════ 바닥: 작도선, 들판, 정다면체 정원 ═════
def disc(name, cx, cy, rad, z, m, n=128): obj(name, [(cx + rad*math.cos(2*math.pi*i/n), cy + rad*math.sin(2*math.pi*i/n), z) for i in range(n)], [tuple(range(n))], m)
CY = 7.0
disc('plain', 0, CY, 330, 0.0, GRASS); disc('paving', 0, CY, 192, 0.15, PAVE)
for rad, m, t in ((192, GOLD, 1.0), (170, LIME, 0.7), (150, GOLD, 0.45)): tube('gcircle', circle(0, CY, rad, 0.3, 180), t, m, 6)
for k in range(12):
    a = math.pi/6*k + math.pi/12
    tube('gray', [(150*math.cos(a), CY + 150*math.sin(a), 0.3), (192*math.cos(a), CY + 192*math.sin(a), 0.3)], 0.4, GOLD, 4)
for p, q in ((L, R_), (L, T), (T, R_)):                       # 세 변을 늘인 직선
    d = Vector((q[0] - p[0], q[1] - p[1])).normalized(); m_ = Vector(((p[0] + q[0])/2, (p[1] + q[1])/2 - CY))
    t0 = -m_.dot(d); half = math.sqrt(192**2 - m_.length_squared + m_.dot(d)**2)
    tube('gline', [(m_.x + d.x*(t0 + s*half), CY + m_.y + d.y*(t0 + s*half), 0.45) for s in (-1, 1)], 0.6, LIME, 5)
box('road', (0, -205, 0.4), (22, 150, 0.4), WHITE)
for sx in (-1, 1): box('roadline', (sx*11, -205, 0.7), (1.0, 150, 0.4), GOLD)
def solid(x, y, kind):
    box('ped', (x, y, 2.0), (5, 5, 4), WHITE)
    if kind == 0: lathe('tetra', (x, y, 4), [(4.6, 0), (0.05, 8)], HEDGE, 3, False)
    elif kind == 1: box('cube', (x, y, 7.2), (6.4, 6.4, 6.4), HEDGE)
    elif kind == 2: lathe('octa', (x, y, 4), [(0.05, 0), (4.6, 5), (0.05, 10)], HEDGE, 4, False)
    else: lathe('sphere', (x, y, 4), [(4.2*math.sin(math.pi*i/10) + 0.01, 4.2*(1 - math.cos(math.pi*i/10))) for i in range(11)], HEDGE, 24)
for sx in (-1, 1):
    for i in range(7): solid(sx*22, -146 - 20*i, i % 4)
    for i, y in enumerate((-290, -215)):
        box('obase', (sx*46, y, 2), (12, 12, 4), SHADE)
        lathe('obelisk', (sx*46, y, 4), [(4.2, 0), (2.6, 46), (0.05, 53)], WHITE, 4, False)
        tube('oring', circle(sx*46, y, 6.5, 34, 48), 0.45, GOLD, 6)
for k in range(48):
    a = 2*math.pi*k/48
    x, y = 215*math.cos(a), CY + 215*math.sin(a)
    if y < -150 and abs(x) < 70: continue
    lathe('tree', (x, y, 0), [(1.0, 0), (0.9, 4)], TRUNK, 6, False); lathe('cone', (x, y, 3.5), [(6, 0), (0.05, 17)], HEDGE, 16)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-70, -250, 640), (0, -2, 20), 64),
         ('gate', (-90.0, -520.0, 120.0), (0, -20, 58), 52)]
export_and_render('EuclidCathedral', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#7E9440')
