"""벤젠의 육각 신전: 건물 배치 자체가 벤젠 분자.
탄소 6자리=육각 신전 탑, 결합=아치 회랑(단일·이중 번갈아), 수소=바깥 작은 예배당,
고리 전체에 퍼진 전자=탑들을 잇는 원형 회랑, 진입로=가지 친 탄소 사슬.
실행: blender -b -P benzene_temple.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
IVORY = mat('Ivory', '#E8E0CC'); SHADE = mat('IvoryShade', '#C4BBA4'); WHITE = mat('WhiteStone', '#F3F0E6')
GOLD = mat('BaroqueGold', '#C9A646', 0.3, 0.8); GRAPH = mat('Graphite', '#4A4A4A', 0.35, 0.5); PAVE = mat('Pave', '#A79F8E')
PURPLE = mat('DomePurple', '#8E3E7A', 0.45, 0.2); TEAL = mat('DomeTeal', '#3E9C9A', 0.45, 0.2); ORANGE = mat('DomeOrange', '#E8823C', 0.45, 0.2)
def glow(n, c, k):
    m = mat(n, c, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
PI = glow('PiLight', '#BFE8FF', 1.0); WIN = glow('Window', '#6FA8DC', 0.3)

R = 58.0                                     # 탄소 고리 반지름
BASE = 3.0
DOMES = [PURPLE, TEAL, ORANGE]

def polar(r, deg, z=0.0): return Vector((r*math.cos(math.radians(deg)), r*math.sin(math.radians(deg)), z))

def rbox(name, c, a, size, material, bevel=0.0):
    o = box(name, (0, 0, 0), size, material, bevel) if bevel else box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (0, 0, a)
    return o

def prism6(name, c, r, z0, z1, material, turn=0.0, r2=None):
    lathe(name, (c.x, c.y, z0), [(r, 0), (r2 if r2 else r, z1 - z0)], material, 6, False)

def arched(name, c, u, width, z0, spring, rise, y_out, material):
    """벽면에 붙는 아치창. c=벽 중심, u=벽 방향 단위벡터, y_out=바깥 법선."""
    pts = [(-width/2, z0), (width/2, z0)]
    pts += [(width/2*math.cos(t/8*math.pi), z0 + spring + rise*math.sin(t/8*math.pi)) for t in range(9)]
    def P(x, z, d): q = c + u*x + y_out*d; return (q.x, q.y, z)
    n = len(pts)
    v = [P(x, z, 0.0) for x, z in pts] + [P(x, z, 0.3) for x, z in pts]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2*n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    obj(name, v, f, material)

def tier(c, r, z0, h, windows=True, win_w=None):
    """육각 한 층: 몸체 + 모서리 기둥 + 면마다 아치창 + 금 처마."""
    prism6('tier', c, r, z0, z0 + h, IVORY)
    prism6('cornice', c, r + 0.9, z0 + h - 0.5, z0 + h + 0.3, WHITE)
    prism6('cornice_gold', c, r + 1.1, z0 + h + 0.3, z0 + h + 0.6, GOLD)
    for k in range(6):
        corner = c + polar(r, 60*k)
        lathe('pilaster', (corner.x, corner.y, z0), [(r*0.11, 0), (r*0.085, 0.6), (r*0.08, h - 1.0), (r*0.12, h - 0.4)], WHITE, 10)
        if windows:
            nd = polar(1, 60*k + 30); u = Vector((-nd.y, nd.x, 0))
            face = c + nd*(r*math.cos(math.radians(30)))
            w = win_w or r*0.46
            arched('frame', face, u, w + 0.9, z0 + h*0.16, h*0.48, w*0.62, nd, GOLD)
            arched('win', face + nd*0.12, u, w, z0 + h*0.18, h*0.46, w*0.5, nd, WIN)

def dome(c, r, z, material, spire):
    prism6('drum', c, r*0.82, z, z + r*0.35, WHITE)
    prism6('drum_gold', c, r*0.9, z + r*0.35, z + r*0.42, GOLD)
    zz = z + r*0.42
    lathe('dome', (c.x, c.y, zz), [(r*0.82, 0), (r*0.93, r*0.28), (r*0.84, r*0.56), (r*0.55, r*0.82), (r*0.22, r*0.98), (r*0.18, r*1.02)], material, 24)
    for k in range(6):                        # 돔의 금빛 갈비
        d = polar(1, 60*k)
        tube('rib', [(c.x + d.x*a*r, c.y + d.y*a*r, zz + b*r) for a, b in ((0.82, 0), (0.93, 0.28), (0.84, 0.56), (0.55, 0.82), (0.2, 1.0))], r*0.028, GOLD)
    top = zz + r*1.0
    lathe('lantern', (c.x, c.y, top), [(r*0.22, 0), (r*0.22, r*0.3), (r*0.3, r*0.34), (r*0.12, r*0.55), (0.1, r*0.55 + spire)], GOLD, 8, False)
    lathe('orb', (c.x, c.y, top + r*0.55 + spire - 0.2), [(0.1, 0), (r*0.09, r*0.09), (0.1, r*0.18)], PI, 8)

def arcade(p0, p1, z, h, depth, bays, material):
    """p0~p1을 잇는 아치 회랑 한 층."""
    d = p1 - p0; L = d.length; u = d.normalized(); a = math.atan2(u.y, u.x); side = Vector((-u.y, u.x, 0))
    bay = L/bays; pw = bay*0.2; rad = (bay - pw)/2
    spring = max(0.8, h - rad - 1.0)
    for i in range(bays + 1):
        rbox('pier', p0 + u*(bay*i) + Vector((0, 0, z + h/2)), a, (pw, depth, h), material)
    for i in range(bays):
        mid = p0 + u*(bay*(i + 0.5))
        for s in (-1, 1):
            o = side*(s*depth/2)
            pts = [(rad*math.cos(math.pi*(1 - t/10)), spring + min(rad, h - spring - 0.6)*math.sin(math.pi*t/10)) for t in range(11)]
            v = [tuple(mid + u*x + o + Vector((0, 0, z + zz))) for x, zz in pts] + [tuple(mid + u*x + o + Vector((0, 0, z + h))) for x, zz in pts]
            obj('spandrel', v, [(k, k + 1, k + 12, k + 11) for k in range(10)], material)
        v = []
        for t in range(11):
            x = rad*math.cos(math.pi*(1 - t/10)); zz = spring + min(rad, h - spring - 0.6)*math.sin(math.pi*t/10)
            v += [tuple(mid + u*x + side*(depth/2) + Vector((0, 0, z + zz))), tuple(mid + u*x - side*(depth/2) + Vector((0, 0, z + zz)))]
        obj('soffit', v, [(2*k, 2*k + 1, 2*k + 3, 2*k + 2) for k in range(10)], SHADE)
    rbox('deck', p0 + u*(L/2) + Vector((0, 0, z + h + 0.35)), a, (L, depth + 1.2, 0.7), WHITE)
    for s in (-1, 1):
        o = side*(s*(depth/2 + 0.45))
        tube('rail', [tuple(p0 + o + Vector((0, 0, z + h + 2.0))), tuple(p1 + o + Vector((0, 0, z + h + 2.0)))], 0.22, GOLD)
        for i in range(int(L//2.4) + 1):
            rbox('baluster', p0 + u*(i*2.4) + o + Vector((0, 0, z + h + 1.3)), a, (0.35, 0.35, 1.3), WHITE)

# ── 기단: 육각 광장 ──
O = Vector((0, 0, 0))
prism6('plaza', O, R + 17, 0, 1.6, SHADE)
prism6('plaza_top', O, R + 14, 1.6, BASE, PAVE)
prism6('court_ring', O, 30, BASE, BASE + 0.25, WHITE)
prism6('court_pool', O, 26, BASE + 0.25, BASE + 0.4, WIN)
prism6('court_isle', O, 8, BASE + 0.4, BASE + 1.2, IVORY)
lathe('court_font', (0, 0, BASE + 1.2), [(3.4, 0), (1.2, 1.4), (0.8, 5.0), (2.6, 5.8), (0.4, 6.4), (0.3, 9.0)], GOLD, 12)

# ── 남쪽 계단: 수소 예배당 양옆으로 광장(3m)에 오른다 ──
for sx in (-28, 28):
    edge = -(R + 14)*math.cos(math.radians(30))          # 광장 남쪽 변
    for i in range(12):
        h = BASE*(i + 1)/12
        box('stair', (sx, edge - 12 + i + 0.55, h/2), (12, 1.1, h), WHITE)
    for t in (-6.5, 6.5):
        for i in range(3):
            box('newel', (sx + t, edge - 12 + i*6, BASE*i/2/2 + 1.2), (1.0, 1.0, BASE*i/2 + 2.4), IVORY, 0.1)
            box('newel_cap', (sx + t, edge - 12 + i*6, BASE*i/2*0.75 + 2.6), (1.3, 1.3, 0.3), GOLD)

# ── 탄소 6자리: 육각 바로크 신전 탑 ──
CARBON = [polar(R, 90 + 60*i) for i in range(6)]   # 0=북, 3=남(입구)
for i, c in enumerate(CARBON):
    deg = 90 + 60*i
    prism6('foot', c, 19.0, 0, BASE, SHADE)
    prism6('step', c, 17.0, BASE, BASE + 1.2, WHITE)
    tier(c, 14.0, BASE + 1.2, 20.0)
    tier(c, 11.0, BASE + 21.8, 15.0)
    tier(c, 8.2, BASE + 37.4, 12.0)
    dome(c, 8.6, BASE + 50.0, DOMES[i % 3], 9.0)
    for k in range(6):                        # 층 모서리의 작은 첨탑
        for rr, zz, hh in ((12.6, BASE + 21.8, 6.0), (9.8, BASE + 37.4, 5.0)):
            q = c + polar(rr, 60*k)
            lathe('pinnacle', (q.x, q.y, zz), [(0.9, 0), (0.7, hh*0.45), (1.0, hh*0.5), (0.05, hh)], GOLD, 6, False)
    nd = polar(1, deg + 180)                  # 마당 쪽 문
    u = Vector((-nd.y, nd.x, 0))

# ── 결합: 단일·이중 번갈아 ──
for i in range(6):
    a, b = CARBON[i], CARBON[(i + 1) % 6]
    u = (b - a).normalized(); side = Vector((-u.y, u.x, 0))
    if side.dot(-(a + b)) < 0: side = -side    # 안쪽 방향
    offs = [-6.0, 6.0] if i % 2 == 0 else [0.0]
    for off in offs:
        trim = 12.0
        p0 = a + u*trim + side*off; p1 = b - u*trim + side*off
        arcade(p0, p1, BASE, 11.0, 4.6, 4, IVORY)
        arcade(p0, p1, BASE + 11.7, 7.0, 4.0, 6, IVORY)

# ── 수소: 바깥 작은 예배당 ──
for i, c in enumerate(CARBON):
    deg = 90 + 60*i; h = polar(R + 40, deg)
    d = polar(1, deg)
    arcade(c + d*12.5, h - d*8.0, BASE - 1.4, 9.0, 4.0, 3, WHITE)
    prism6('h_base', h, 12.0, 0, BASE + 0.6, SHADE)
    tier(h, 8.6, BASE + 0.6, 12.0)
    dome(h, 7.6, BASE + 13.2, WHITE, 4.0)

# ── 고리 전체에 퍼진 전자: 탑을 잇는 원형 회랑(위·아래 두 겹) ──
def ring(r, z, th, material, n=120):
    tube('pi', [tuple(polar(r, 360*t/n, z)) for t in range(n + 1)], th, material)
for z in (BASE + 24.0, BASE + 43.0):
    rr = R - 23.0
    for i in range(6):                        # 원형 회랑과 탄소 탑을 잇는 다리
        deg = 90 + 60*i; r0, r1 = rr + 3.0, R - 9.0
        rbox('spoke', polar((r0 + r1)/2, deg, z - 0.1), math.radians(deg), (r1 - r0, 3.6, 0.9), WHITE)
        for t in (-1.8, 1.8):
            side = polar(t, deg + 90)
            tube('spoke_rail', [tuple(polar(r0, deg, z + 1.6) + side), tuple(polar(r1, deg, z + 1.6) + side)], 0.18, GOLD)
    lathe_n = 96
    v = []; f = []
    prof = [(-3.4, -0.6), (3.4, -0.6), (3.4, 0.4), (-3.4, 0.4)]
    for t in range(lathe_n):
        v += [tuple(polar(rr + dr, 360*t/lathe_n, z + dz)) for dr, dz in prof]
    for t in range(lathe_n):
        for j in range(4):
            p = t*4 + j; q = t*4 + (j + 1) % 4; s = ((t + 1) % lathe_n)*4
            f.append((p, s + j, s + (j + 1) % 4, q))
    obj('gallery', v, f, WHITE)
    ring(rr - 3.6, z - 0.2, 0.85, PI); ring(rr + 3.6, z - 0.2, 0.55, PI)
    ring(rr - 3.3, z + 2.4, 0.18, GOLD); ring(rr + 3.3, z + 2.4, 0.18, GOLD)
    for t in range(48):
        for dr in (-3.3, 3.3):
            rbox('gpost', polar(rr + dr, 7.5*t, z + 1.4), math.radians(7.5*t), (0.4, 0.4, 2.0), WHITE)

# ── 진입로: 가지 친 탄소 사슬(이성질체 갈림길) ──
seen = set()
def chain(points):
    for p, q in zip(points, points[1:]):
        d = q - p; a = math.atan2(d.y, d.x)
        rbox('road', (p + q)/2 + Vector((0, 0, 0.4)), a, (d.length, 6.0, 0.8), WHITE)
        for s in (-3.1, 3.1):
            side = Vector((-d.y, d.x, 0)).normalized()*s
            tube('curb', [tuple(p + side + Vector((0, 0, 1.0))), tuple(q + side + Vector((0, 0, 1.0)))], 0.25, GOLD)
    for p in points:
        if (p.x, p.y) in seen: continue
        seen.add((p.x, p.y))
        lathe('node', (p.x, p.y, 0), [(5.2, 0), (5.2, 0.9), (4.2, 1.3)], PAVE, 6, False)
def bead(p):
    lathe('bpost', (p.x, p.y, 0), [(1.0, 0), (0.45, 0.8), (0.4, 2.6)], IVORY, 8)
    lathe('bead', (p.x, p.y, 2.5), [(0.1, 0), (0.85, 0.35), (1.1, 1.1), (0.85, 1.85), (0.1, 2.2)], GRAPH, 16)
y0 = -(R + 49)
main = [Vector((0, y0, 0))] + [Vector((11 if k % 2 == 0 else -1, y0 - 15*(k + 1), 0)) for k in range(5)]
chain(main)
chain([main[2], main[2] + Vector((-19, -7, 0)), main[2] + Vector((-33, 4, 0))])
chain([main[4], main[4] + Vector((19, -5, 0))])
for sx in (-28, 28):                                     # 진입로에서 계단으로 갈라지는 가지
    chain([main[1], Vector((sx, -(R + 14)*math.cos(math.radians(30)) - 17, 0))])
for p in main[1:]:
    bead(p + Vector((-13.0, 0, 0))); bead(p + Vector((13.0, 0, 0)))

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('BenzeneTemple', args[0], args[1], [
    ('quarter', (175, -285, 185), (0, -28, 18)),
    ('top', (0, -55, 455), (0, -38, 0)),
    ('ground', (46, -200, 10), (0, -40, 32))], lens=55, ground='#8C9A6E')
