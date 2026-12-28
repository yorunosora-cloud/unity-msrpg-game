"""CRISPR 편집 연구소 (헬릭스 제국): 자금성풍 원형 연구동 + 거대 유리 돔, 돔에서 솟는 염기 빛기둥(표적 20 + PAM NGG), 뒤편 공장 굴뚝. 겉모습만 만든다.
게임적 설정: 빛기둥 23개 = 가이드 RNA가 찾는 20염기 표적 + PAM(NGG).
실행: blender -b -P crispr_lab.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys, random
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
r = random.Random(2012)

def glow(n, c, k, alpha=1.0, rough=0.5, metal=0.0):
    m = mat(n, c, rough, metal); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k; b.inputs['Alpha'].default_value = alpha
    return m
RED = mat('Lacquer', '#A03030', 0.5); REDD = mat('LacquerDeep', '#7A2428', 0.6); TILE = mat('GoldTile', '#D8A23A', 0.35, 0.35); EAVE = mat('Eave', '#2F5E56'); GOLD = glow('Gold', '#F0C04A', 0.15, 1.0, 0.3, 0.8)
MARBLE = mat('Marble', '#E4DFD2', 0.7); MARBLE2 = mat('MarbleShade', '#BDB6A6', 0.8); PAVE = mat('Paving', '#6E675E', 0.95); BRICK = mat('Brick', '#8A4A3A', 0.9); IRON = mat('Iron', '#4A4E58', 0.5, 0.7)
GLASS = glow('Glass', '#BFE3DE', 0.06, 0.16, 0.08); FRAME = glow('Frame', '#CFF2EC', 0.35, 1.0, 0.3, 0.6); WIN = glow('Window', '#FFD98A', 1.6); CYAN = glow('CyanTrim', '#4FD8CC', 1.4); WATER = mat('Water', '#24506A', 0.08, 0.3)
BASE = {k: (c, glow('Beam' + k, c, 1.0, 0.55), glow('Core' + k, c, 1.8), glow('Dna' + k, c, 2.4)) for k, c in (('A', '#22C048'), ('T', '#E0261C'), ('G', '#F5B400'), ('C', '#1E62E8'))}

def mark(): return set(bpy.context.scene.objects)
def transform(before, m):
    for o in set(bpy.context.scene.objects) - before: o.matrix_basis = m @ o.matrix_basis
def P(rad, a, z): return (rad*math.cos(a), rad*math.sin(a), z)
def circle(rad, z, n=128): return [P(rad, 2*math.pi*i/n, z) for i in range(n + 1)]
def roof(cx, cy, z, hw, hd, h, lift, ribs=10, top=None):
    b = mark()
    tw, td = top if top else (max(0.6, hw - hd*0.9), 0.5)
    curved_roof('roof', z, hw, hd, tw, td, h, lift, TILE, EAVE, GOLD, ribs=ribs)
    if not top: tube('ridge', [(-tw - 1.0, 0, z + h + 1.2), (-tw, 0, z + h + 0.4), (tw, 0, z + h + 0.4), (tw + 1.0, 0, z + h + 1.2)], 0.7, GOLD, 6)
    transform(b, Matrix.Translation((cx, cy, 0)))
def column(x, y, z, h, rad=0.9): lathe('col', (x, y, z), [(rad*1.5, 0), (rad*1.4, 0.7), (rad, 0.9), (rad*0.92, h - 0.8), (rad*1.3, h - 0.5), (rad*1.3, h)], RED, 10)
def hall(cx, cy, w, d, h, tiers=1, face=0.0):
    b = mark()
    box('base', (0, 0, 1.3), (w + 7, d + 7, 2.6), MARBLE)
    for i in range(4): box('step', (0, -d/2 - 3.9 - 0.9*i, 2.2 - 0.6*i), (w*0.3, 1.0, 0.65), MARBLE2)
    z, ww, dd = 2.6, w, d
    for t in range(tiers):
        hh = h*(1 if t == 0 else 0.65)
        box('wall', (0, 0.6, z + hh/2), (ww - 1.6, dd - 2.8, hh), REDD)
        n = max(3, int(ww//6.5))
        for i in range(n + 1): column(-ww/2 + 0.9 + (ww - 1.8)*i/n, -dd/2 + 0.7, z, hh)
        for i in range(n): box('win', (-ww/2 + 0.9 + (ww - 1.8)*(i + 0.5)/n, -dd/2 + 1.9, z + hh*0.48), ((ww - 1.8)/n - 2.0, 0.25, hh*0.58), WIN)
        box('beam', (0, -dd/2 + 0.7, z + hh + 0.35), (ww, 0.9, 0.8), EAVE)
        last = t == tiers - 1
        nw, nd = ww*0.74, dd*0.7
        roof(0, 0, z + hh + 0.7, ww/2 + 3.6, dd/2 + 3.6, dd*0.36 + 1.4 if last else 4.2, 2.6, int(ww//3.2), None if last else (nw/2, nd/2))
        z += hh + 4.6; ww, dd = nw, nd
    transform(b, Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(face, 4, 'Z'))

# ═════ 바닥과 해자 ═════
def disc(name, rad, z, m, n=96): obj(name, [P(rad, 2*math.pi*i/n, z) for i in range(n)], [tuple(range(n))], m)
disc('yard', 215, 0.1, PAVE); disc('moat', 90, 0.3, WATER)
tube('moatkerb', circle(90, 0.6), 1.2, MARBLE, 8)

# ═════ 3단 백옥 기단 ═════
for rad, z0, z1 in ((80, 0, 4), (73, 4, 8), (66, 8, 12)):
    lathe('terrace', (0, 0, z0), [(rad, 0), (rad, z1 - z0 - 0.6), (rad + 1.2, z1 - z0 - 0.4), (rad + 1.2, z1 - z0), (0.1, z1 - z0)], MARBLE, 64, False)
    for i in range(72):
        a = 2*math.pi*(i + 0.5)/72
        if abs(math.cos(a)) < 0.17: continue
        x, y, _ = P(rad + 0.6, a, 0)
        lathe('post', (x, y, z1), [(0.55, 0), (0.45, 2.0), (0.75, 2.3), (0.1, 3.3)], MARBLE2, 6, False)
    tube('rail', circle(rad + 0.6, z1 + 1.6), 0.28, MARBLE2, 5)
# 사방의 대계단과 해자 다리
for k in range(4):
    b = mark()
    for i in range(20): box('stair', (0, -66 - 0.85*(20 - i), 0.3*(i + 1)), (17, 1.0, 0.6*(i + 1)), MARBLE2)
    box('ramp', (0, -84.5, 0.7), (17, 4, 1.4), MARBLE2)
    pts = [(-92 + i*1.0, 0.9 + 1.8*math.sin(math.pi*i/14)) for i in range(15)]
    obj('bridge', [(-9, y - 0, z) for y, z in pts] + [(9, y, z) for y, z in pts], [(i, i + 1, 16 + i, 15 + i) for i in range(14)], MARBLE)
    for x in (-9, 9): tube('brail', [(x, y, z + 2.2) for y, z in pts], 0.5, RED, 6)
    transform(b, Matrix.Rotation(math.pi/2*k, 4, 'Z'))

# ═════ 원형 연구동: 붉은 기둥, 두 겹 황금 처마 ═════
def eave(rad, z, out, rise, n=48):
    lathe('eave', (0, 0, z), [(rad + out, 1.3), (rad + out*0.6, 0.9), (rad, 2.2), (rad - 4, rise)], TILE, n*2, False)
    tube('eaverim', circle(rad + out, z + 1.3), 0.55, GOLD, 6)
    lathe('soffit', (0, 0, z - 0.6), [(rad - 1, 0), (rad + out, 1.9)], EAVE, n*2, False)
    for i in range(n):
        a = 2*math.pi*i/n
        tube('erib', [P(rad - 4, a, z + rise + 0.2), P(rad, a, z + 2.5), P(rad + out*0.6, a, z + 1.2), P(rad + out + 0.4, a, z + 2.0)], 0.35, GOLD, 5)
lathe('drum1', (0, 0, 12), [(58, 0), (58, 13)], REDD, 96, False)
for i in range(48):
    a = 2*math.pi*(i + 0.5)/48
    column(*P(61.5, a, 12)[:2], 12, 13, 1.1)
    for da, z in ((2*math.pi/96, 18),):
        o = box('dwin', (0, 0, 0), (0.3, 4.4, 8.0), WIN); o.location = P(58.2, a + da, z); o.rotation_euler = (0, 0, a + da)
eave(61, 25, 7, 5.5)
lathe('drum2', (0, 0, 29), [(55, 0), (55, 8)], RED, 96, False)
for i in range(48):
    a = 2*math.pi*i/48
    o = box('dwin2', (0, 0, 0), (0.3, 4.0, 4.6), WIN); o.location = P(55.2, a, 33); o.rotation_euler = (0, 0, a)
eave(56.5, 36.5, 5.5, 4.0)
lathe('collar', (0, 0, 40), [(53.5, 0), (53.5, 2.0), (51.5, 2.4)], GOLD, 96, False)
tube('collarlight', circle(53.8, 41), 0.6, CYAN, 6)

# ═════ 유리 돔 ═════
DR, DH, DZ = 52.0, 46.0, 42.0
def dome(a, t): return (DR*math.cos(t)*math.cos(a), DR*math.cos(t)*math.sin(a), DZ + DH*math.sin(t))
n, m = 96, 16
obj('dome', [dome(2*math.pi*i/n, math.pi/2*j/m*0.93) for j in range(m + 1) for i in range(n)], [(j*n + i, j*n + (i+1) % n, (j+1)*n + (i+1) % n, (j+1)*n + i) for j in range(m) for i in range(n)], GLASS, True)
for i in range(24): tube('drib', [dome(2*math.pi*i/24, math.pi/2*j/20*0.93) for j in range(21)], 0.5, FRAME, 6)
for t in (0.3, 0.62, 0.93):
    tt = math.pi/2*t
    tube('dring', circle(DR*math.cos(tt), DZ + DH*math.sin(tt)), 0.45, FRAME, 6)
top_z = DZ + DH*math.sin(math.pi/2*0.93)
lathe('crown', (0, 0, top_z - 0.5), [(7.0, 0), (6.0, 2.0), (2.5, 3.0), (3.5, 5.0), (1.0, 7.0), (2.0, 8.5), (0.1, 14)], GOLD, 24)

# 돔 안: 편집대와 그 위의 이중나선 한 가닥 토막(잘린 자리)
lathe('table', (0, 0, 42), [(20, 0), (18, 3), (14, 3.5), (0.1, 3.6)], MARBLE, 32, False)
tube('tablering', circle(18.5, 45.4), 0.5, CYAN, 6)
def strand(phase, z0, z1, m): tube('helix', [(9*math.cos(0.19*z + phase), 9*math.sin(0.19*z + phase), z) for z in [z0 + (z1 - z0)*i/36 for i in range(37)]], 1.3, m, 8)
for z0, z1 in ((47, 62), (68, 82)):
    strand(0, z0, z1, BASE['C'][3]); strand(2.4, z0, z1, BASE['T'][3])
    z = z0 + 1.5
    while z < z1:
        a = (9*math.cos(0.19*z), 9*math.sin(0.19*z), z); b_ = (9*math.cos(0.19*z + 2.4), 9*math.sin(0.19*z + 2.4), z)
        mid = tuple((a[i] + b_[i])/2 for i in range(3))
        k1, k2 = r.choice((('A', 'T'), ('T', 'A'), ('G', 'C'), ('C', 'G')))
        tube('rung', [a, mid], 0.75, BASE[k1][3], 6); tube('rung', [mid, b_], 0.75, BASE[k2][3], 6)
        z += 3.0
tube('cutline', circle(15, 65, 72), 0.4, CYAN, 6)

# ═════ 염기 빛기둥: 표적 20 + PAM(NGG) ═════
SEQ = 'GACGCATAAAGATGAGACGC' + 'TGG'
lat = math.radians(36)
slots = 25                                                    # 표적과 PAM 사이를 한 칸 띄운다
for i, k in enumerate(SEQ):
    s = i if i < 20 else i + 1
    a = 1.5*math.pi + math.pi*2*(s - 10.5)/slots
    x, y, z = dome(a, lat)
    h = 118 + (26 if i >= 20 else 9*math.sin(i*1.3))
    lathe('emitter', (x, y, z - 1), [(3.2, 0), (2.6, 2.0), (1.6, 2.6), (2.0, 3.6)], GOLD, 12)
    lathe('beam', (x, y, z + 2.5), [(1.35, 0), (1.35, h*0.62), (0.8, h*0.88), (0.1, h)], BASE[k][1], 12, False)
    lathe('core', (x, y, z + 2.5), [(0.55, 0), (0.45, h*0.6), (0.05, h*0.93)], BASE[k][2], 6, False)

# ═════ 곁채, 정문 ═════
for sx in (-1, 1):
    hall(sx*122, 6, 56, 22, 12, 2, sx*math.pi/2)
    hall(sx*116, -86, 26, 18, 10, 3, sx*math.pi/5)
    hall(sx*56, -138, 46, 14, 9, 1)
hall(0, -138, 48, 20, 14, 2)
box('gdoor', (0, -148.2, 9.4), (13, 1.4, 13), IRON)
for x in (-8, 8): column(x, -149.6, 2.6, 14, 1.4)
box('gplq', (0, -149.2, 18.4), (14, 0.6, 2.6), GOLD)
box('road', (0, -185, 0.4), (19, 72, 0.4), MARBLE2)
for sx in (-1, 1):
    for i in range(6):
        lathe('lpost', (sx*13, -156 - 11*i, 0), [(1.1, 0), (0.5, 0.8), (0.45, 6.0)], IRON, 8, False)
        lathe('lamp', (sx*13, -156 - 11*i, 6.0), [(0.6, 0), (1.3, 1.0), (1.0, 2.2), (0.1, 2.8)], WIN, 8, False)

# ═════ 공장 도시: 톱날 지붕 공장과 나란한 굴뚝 ═════
def chimney(x, y, h, rad):
    lathe('chimbase', (x, y, 0), [(rad*1.9, 0), (rad*1.7, 6)], BRICK, 16, False)
    lathe('chim', (x, y, 6), [(rad*1.25, 0), (rad, h - 6), (rad*1.3, h - 5.4), (rad*1.3, h - 3.6), (rad*1.05, h - 3)], BRICK, 16, False)
    for f in (0.42, 0.72): lathe('band', (x, y, 6 + (h - 6)*f), [(rad*(1.25 - 0.25*f) + 0.4, 0), (rad*(1.25 - 0.25*f) + 0.35, 2.0)], GOLD, 16, False)
    tube('chimlight', [(x + rad*1.35*math.cos(t), y + rad*1.35*math.sin(t), h + 2.4) for t in [2*math.pi*q/24 for q in range(25)]], 0.45, BASE['T'][2], 5)
def factory(cx, cy, w, d, h):
    box('fbody', (cx, cy, h/2), (w, d, h), BRICK)
    teeth = int(w//11)
    for i in range(teeth):
        x0 = cx - w/2 + w*i/teeth; x1 = x0 + w/teeth
        v = [(x0, cy - d/2, h), (x1, cy - d/2, h), (x0, cy - d/2, h + 6), (x0, cy + d/2, h), (x1, cy + d/2, h), (x0, cy + d/2, h + 6)]
        obj('tooth', v, [(0, 1, 2), (3, 5, 4), (2, 1, 4, 5)], IRON)
        box('skylight', (x0 - 0.05, cy, h + 3), (0.2, d - 3, 3.6), WIN)
        tube('gold', [(x0, cy - d/2, h + 6.2), (x0, cy + d/2, h + 6.2)], 0.45, GOLD, 5)
    for i in range(int(w//7)):
        box('fwin', (cx - w/2 + 4 + 7*i, cy - d/2 - 0.1, h*0.52), (3.2, 0.3, h*0.42), WIN)
    box('fcornice', (cx, cy, h + 0.2), (w + 2, d + 2, 0.8), EAVE)
for sx in (-1, 1):
    factory(sx*78, 138, 70, 30, 17); factory(sx*152, 92, 40, 28, 14)
factory(0, 164, 62, 28, 19)
for i in range(11):
    x = -150 + 30*i
    chimney(x, 196 - 0.0016*x*x, 92 - abs(i - 5)*5, 4.6)
for sx in (-1, 1):
    for y, h in ((48, 58), (20, 48), (-8, 40)): chimney(sx*178, y, h, 3.6)

def preview():
    disc('far', 1600, 0.0, mat('Far', '#2A2A38', 1.0))
    for x, y, z, c, e in ((0, 0, 66, '#CFF6F0', 5000), (0, -110, 40, '#FFD9A0', 60000), (-120, -60, 60, '#B8C8FF', 90000), (120, 40, 70, '#B8C8FF', 60000)):
        l = bpy.data.lights.new('pl', 'POINT'); l.energy = e; l.color = srgb(c)[:3]; l.shadow_soft_size = 8
        o = bpy.data.objects.new('pl', l); o.location = (x, y, z); bpy.context.scene.collection.objects.link(o)

args = sys.argv[sys.argv.index('--')+1:]
ONLY = os.environ.get('VIEWS', '').split()
views = [('quarter', (-360, -500, 280), (0, 0, 62), 52),
         ('gate', (-16.0, -560.0, 130.0), (0, 0, 80), 50)]
export_and_render('CrisprLab', args[0], args[1], [v for v in views if not ONLY or v[0] in ONLY], lens=40, ground=None, night='dusk', after_export=preview)
