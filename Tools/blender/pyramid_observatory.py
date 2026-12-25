"""거대 천문대 피라미드 (천문 부족): 마야·아즈텍풍 9단 피라미드, 세 면의 계단(코페르니쿠스·갈릴레이·케플러)과 민벽 하나,
정상의 둥근 천문대와 밤하늘로 뻗는 빛기둥, 별자리. 겉모습만 만든다.
실행: blender -b -P pyramid_observatory.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
random.seed(1609)

def glow(name, color, power):
    m = mat(name, color); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(color); b.inputs['Emission Strength'].default_value = power
    return m
def veil(name, color, alpha, power):
    m = glow(name, color, power); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = alpha
    return m
LIME = mat('Lime', '#D8CFB8'); LIME2 = mat('LimeShade', '#BFB39A'); SAFF = mat('Saffron', '#C89A5E'); GOLD = mat('Gold', '#D4AF37', 0.3, 0.9)
DARK = mat('Void', '#241E1A'); RED = mat('Ochre', '#9A4A32'); JADE = mat('Jade', '#3E8C7A', 0.4, 0.3); EARTH = mat('Earth', '#8A7358'); CACT = mat('Cactus', '#4E6B45')
SKY = glow('NeonSky', '#8FE0E8', 3.5); STAR = glow('NeonStar', '#FFF6D8', 6.0); FIRE = glow('NeonFire', '#FFA040', 3.5)
BEAM = veil('NeonBeam', '#8FE0E8', 0.22, 2.0); CORE = veil('NeonBeamCore', '#E0FBFF', 0.6, 3.0)

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def rbox(name, c, size, material, rz=0.0, rx=0.0, ry=0.0):
    o = box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (rx, ry, rz)
    return o
def ball(x, y, z, r, m, seg=10):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/6) + 0.02, r - r*math.cos(math.pi*i/6)) for i in range(7)], m, seg)
def frustum(name, hb, ht, z0, z1, m):
    v = [(-hb, -hb, z0), (hb, -hb, z0), (hb, hb, z0), (-hb, hb, z0), (-ht, -ht, z1), (ht, -ht, z1), (ht, ht, z1), (-ht, ht, z1)]
    obj(name, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)

N, LH, BASE, IN = 9, 7.5, 70.0, 6.0
H = N*LH
def turn(k): return Matrix.Rotation(math.pi/2*k, 4, 'Z')     # 0 = 정면(-Y), 1 = +X, 2 = 뒤, 3 = -X

# ═════ 본체: 9단 + 처마 + 황금 계단무늬 부조 ═════
for i in range(N):
    hw, z = BASE - IN*i, LH*i
    frustum('level', hw, hw - 1.8, z, z + LH - 1.2, LIME if i % 2 == 0 else LIME2)
    frustum('cornice', hw - 0.8, hw - 0.8, z + LH - 1.2, z + LH, SAFF)
    for k in range(4):
        b = mark()
        rbox('line', (0, -(hw - 0.7), z + LH - 0.6), (2*hw - 1.4, 0.3, 0.35), GOLD)
        u = -hw + 5.0
        while u <= hw - 5.0:
            if (k == 2 or abs(u) > 13) and (k != 2 or i % 2 == 0):
                y = -(hw - 1.2)
                for du, dz, w, h in ((-1.2, 0.0, 0.6, 3.2), (-0.3, 1.3, 2.4, 0.6), (0.6, 0.45, 0.6, 1.1), (0.0, -1.3, 3.0, 0.6)):   # 계단 소용돌이 무늬
                    rbox('fret', (u + du, y, z + 2.9 + dz), (w, 0.5, h), GOLD if i % 2 == 0 else RED)
            u += 7.0
        transform(b, turn(k))

# 뒷면 민벽: 커다란 달력석 하나만
b = mark()
def disc(cy, cz, r, m, th=0.5):
    tube('disc', [(r*math.cos(2*math.pi*i/40), cy, cz + r*math.sin(2*math.pi*i/40)) for i in range(41)], th, m, 8)
for r, m, th in ((11, GOLD, 0.9), (8.4, SAFF, 0.6), (5.6, GOLD, 0.6), (2.6, JADE, 1.0)): disc(-(BASE - IN*2 + 0.4), 20.0, r, m, th)
for i in range(20):
    a = 2*math.pi*i/20
    tube('ray', [(5.6*math.cos(a), -(BASE - IN*2 + 0.4), 20 + 5.6*math.sin(a)), (11*math.cos(a), -(BASE - IN*2 + 0.4), 20 + 11*math.sin(a))], 0.3, RED, 4)
transform(b, turn(2))

# ═════ 세 면의 큰 계단 ═════
SW = 9.0                                                    # 계단 반폭
def sy(z): return -(BASE + 10.0 - (BASE + 10.0 - (BASE - IN*(N - 1) - 1.0))*z/H)     # 계단 표면의 y
def stair(k):
    b = mark(); steps = 75; sh = H/steps
    for s in range(steps):
        z0, z1 = s*sh, (s + 1)*sh
        y0 = sy(z0)
        depth = 9.0
        if k == 0 and z1 <= 15.0:                           # 정면 아래: 입구 양옆으로 갈라진다
            for sx in (-1, 1): rbox('step', (sx*(SW + 5.5)/2, y0 + depth/2, z0 + sh/2), (SW - 5.5, depth, sh), LIME if s % 2 else LIME2)
        else:
            rbox('step', (0, y0 + depth/2, z0 + sh/2), (2*SW, depth, sh), LIME if s % 2 else LIME2)
    for sx in (-1, 1):                                      # 난간과 뱀
        x = sx*(SW + 1.6)
        v = [(x + dx, sy(z) + dy, z) for dx in (-1.6, 1.6) for dy, z in ((-1.2, 0), (-1.2, H), (9.0, H), (9.0, 0))]
        obj('ramp', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], SAFF)
        tube('serpent', [(x + 0.7*math.sin(j*1.1), sy(H*j/40) - 1.9, H*j/40 + 0.9) for j in range(41)], 0.85, JADE, 8)
        for j in range(3, 40, 5): ball(x + 0.7*math.sin(j*1.1), sy(H*j/40) - 2.7, H*j/40 + 0.9, 0.5, GOLD, 8)
        # 뱀머리
        hy = sy(0) - 3.0
        rbox('head', (x, hy - 1.2, 2.6), (4.4, 6.0, 3.0), JADE)
        rbox('jaw', (x, hy - 2.0, 0.7), (4.0, 5.0, 1.2), JADE)
        rbox('mouth', (x, hy - 2.3, 1.55), (3.6, 4.4, 0.6), RED)
        for dx in (-1.5, -0.5, 0.5, 1.5): lathe('fang', (x + dx, hy - 4.0, 1.2), [(0.02, -0.9), (0.28, 0)], LIME, 6, False)
        for dx in (-1.5, 1.5): ball(x + dx, hy - 3.9, 3.6, 0.6, FIRE, 8)
        for dx in (-1.6, 0, 1.6): rbox('crest', (x + dx, hy + 0.4, 4.7), (1.0, 2.0, 1.6), GOLD, rx=-0.4)
        for z in (H + 0.5,):                                # 계단 꼭대기 화로
            lathe('urn', (x, sy(H) + 2.0, H), [(1.0, 0), (0.6, 2.2), (1.8, 3.2)], SAFF, 10, False); ball(x, sy(H) + 2.0, H + 4.2, 1.1, FIRE, 8)
    transform(b, turn(k))
for k in (0, 1, 3): stair(k)

# 정면 입구: 내민 아치(마야식 삼각 천장)
fy = sy(0) + 6.0
rbox('portal_back', (0, fy + 4.0, 7.0), (12, 1.0, 14), DARK)
for sx in (-1, 1):
    rbox('pj', (sx*4.9, fy, 5.0), (2.2, 9.0, 10), LIME)
    for i in range(3): rbox('corbel', (sx*(3.8 - 1.0*i), fy, 10.6 + 1.1*i), (2.2 + 2.0*0, 9.0, 1.1), SAFF if i % 2 else LIME)
rbox('plintel', (0, fy - 0.2, 14.4), (14, 9.6, 1.6), SAFF); rbox('pcrest', (0, fy - 1.0, 16.0), (10, 7.0, 1.6), LIME)
disc(fy - 4.7, 16.2, 2.0, GOLD, 0.5); ball(0, fy - 4.7, 16.2, 1.0, SKY)
obj('doorglow', [(-2.4, fy + 3.4, 0.2), (2.4, fy + 3.4, 0.2), (2.4, fy + 3.4, 10), (0, fy + 3.4, 12.6), (-2.4, fy + 3.4, 10)], [(0, 1, 2, 3, 4)], FIRE)

# ═════ 정상: 둥근 천문대 ═════
TH = BASE - IN*(N - 1) - 1.8                                # 정상 반폭
frustum('topplat', TH - 0.5, TH - 0.5, H, H + 0.8, SAFF)
for sx in (-1, 1):
    for sy_ in (-1, 1):
        x, y = sx*(TH - 3), sy_*(TH - 3)
        rbox('pillar', (x, y, H + 4.5), (2.6, 2.6, 7.4), LIME); rbox('pcap', (x, y, H + 8.6), (3.6, 3.6, 0.8), GOLD)
        ball(x, y, H + 10.4, 1.3, FIRE, 8)
lathe('tower', (0, 0, H + 0.8), [(12.5, 0), (12.0, 1.5), (11.0, 2.0), (11.0, 10.0), (12.2, 10.6), (12.2, 11.6)], LIME, 24, False)
for i in range(8):
    a = 2*math.pi*i/8
    b = mark(); rbox('tdoor', (0, -11.15, H + 6.0), (2.6, 0.4, 6.2), DARK); rbox('tlin', (0, -11.4, H + 9.4), (3.6, 0.5, 0.8), GOLD); transform(b, Matrix.Rotation(a, 4, 'Z'))
lathe('drum', (0, 0, H + 12.4), [(8.6, 0), (8.6, 5.0), (9.4, 5.6)], SAFF, 24, False)
for i in range(16):
    a = 2*math.pi*i/16; ball(8.8*math.cos(a), 8.8*math.sin(a), H + 15.2, 0.6, SKY, 8)
DZ = H + 18.0
dome = [(8.8*math.cos(math.radians(a)), 8.0*math.sin(math.radians(a))) for a in range(0, 84, 7)]
lathe('dome', (0, 0, DZ), dome, LIME2, 32, True)
for i in range(8):
    a = 2*math.pi*i/8 + 0.2
    tube('drib', [(r*1.02*math.cos(a), r*1.02*math.sin(a), DZ + z) for r, z in dome], 0.3, GOLD, 6)
lathe('oculus', (0, 0, DZ + 7.7), [(1.6, 0), (2.2, 0.7), (1.4, 1.0)], GOLD, 16, False)

# ═════ 빛기둥과 별자리 ═════
lathe('beam', (0, 0, DZ + 8.0), [(1.8, 0), (3.4, 45), (7.0, 95)], BEAM, 20, False)
lathe('beamcore', (0, 0, DZ + 8.0), [(0.8, 0), (0.6, 60), (0.1, 92)], CORE, 10, False)
for z, r in ((H + 36, 5.0), (H + 52, 7.0), (H + 70, 9.0)):
    tube('halo', [(r*math.cos(2*math.pi*i/32), r*math.sin(2*math.pi*i/32), z) for i in range(33)], 0.22, SKY, 6)
def constellation(cx, cz, scale, pts, edges):
    P = [(cx + u*scale, 45.0, cz + v*scale) for u, v in pts]
    for x, y, z in P:
        ball(x, y, z, 1.2, STAR, 8)
    for a, b in edges: tube('cline', [P[a], P[b]], 0.16, SKY, 4)
constellation(-82, 128, 9.0, [(-3.3, 1.2), (-2.0, 1.5), (-0.9, 1.1), (0.2, 0.7), (0.9, -0.4), (2.6, -0.3), (2.8, 1.0)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)])   # 북두칠성
constellation(46, 164, 9.0, [(-2.4, 0.3), (-1.2, -0.8), (0.0, 0.2), (1.2, -0.6), (2.3, 0.9)], [(0, 1), (1, 2), (2, 3), (3, 4)])                                               # 카시오페이아
constellation(82, 108, 9.0, [(-1.2, 2.0), (1.1, 1.8), (-0.5, 0.15), (0.0, 0.0), (0.5, -0.15), (-0.9, -2.0), (1.3, -1.8)], [(0, 2), (1, 4), (2, 3), (3, 4), (2, 5), (4, 6), (0, 1)])   # 오리온
for _ in range(90):
    x, z = random.uniform(-150, 150), random.uniform(85, 215)
    if abs(x) > 18: ball(x, random.uniform(60, 110), z, random.uniform(0.18, 0.45), STAR, 6)

# ═════ 고원: 광장, 석비, 별자리 선인장 ═════
rbox('plaza', (0, 0, 0.15), (184, 184, 0.3), EARTH)
for y in range(-134, -82, 6): rbox('path', (0, y, 0.35), (14, 5.6, 0.3), LIME2 if (y//6) % 2 else LIME)
def stela(x, y):
    rbox('sbase', (x, y, 0.8), (4.4, 3.4, 1.6), SAFF); rbox('slab', (x, y, 6.0), (3.0, 1.4, 9.0), LIME)
    rbox('scap', (x, y, 11.0), (4.0, 2.0, 1.2), RED)
    for dz in (3.4, 5.6, 7.8): rbox('glyph', (x, y - 0.8, dz + 0.4), (1.8, 0.3, 1.4), GOLD)
    ball(x, y, 12.6, 0.9, SKY, 8)
for sx in (-1, 1):
    for y in (-130, -112, -94): stela(sx*13, y)
    stela(sx*52, -96)
def cactus(x, y, h):
    tube('cac', [(x, y, 0), (x, y, h)], 0.8, CACT, 8); ball(x, y, h, 0.8, CACT, 8)
    for sx, zf in ((-1, 0.45), (1, 0.62)):
        tube('arm', [(x, y, h*zf), (x + sx*2.2, y, h*zf), (x + sx*2.2, y, h*zf + h*0.3)], 0.55, CACT, 8)
        ball(x + sx*2.2, y, h*zf + h*0.3 + 0.4, 0.42, STAR, 6)
    ball(x, y, h + 1.0, 0.42, STAR, 6)
for _ in range(46):
    x, y = random.uniform(-150, 150), random.uniform(-140, 130)
    if (abs(x) < 94 and abs(y) < 94) or (abs(x) < 22 and y < 0): continue
    if random.random() < 0.6: cactus(x, y, random.uniform(4, 8))
    else: lathe('rock', (x, y, -0.3), [(random.uniform(2, 5), 0), (random.uniform(1.5, 3), random.uniform(1, 3)), (0.3, random.uniform(2.5, 4))], EARTH, 7, False)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-215, -265, 165), (0, 0, 66), 40),
         ('gate', (-18.0, -212.0, 16.0), (0, 0, 74), 27)]
export_and_render('PyramidObservatory', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground='#6E5E4C', night='dusk')
