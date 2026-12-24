"""튜링 테스트 탑: 탑 = 튜링 기계. 끝없는 테이프가 땅에서 올라와 탑을 감고 하늘로 빠진다.
읽기·쓰기 헤드가 한 칸을 물고 있고, 테이프 릴 모양의 전각 3채가 세 구역, 꼭대기는 탑과 한 몸인 감시 렌즈.
실행: blender -b -P turing_tower.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, random, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector, Matrix

bpy.ops.wm.read_factory_settings(use_empty=True)
WHITE = mat('BlackMetal', '#14161D', 0.3, 0.6); SILVER = mat('BlackSteel', '#23262F', 0.3, 0.7); DARK = mat('Void', '#07080C', 0.5, 0.4)
TAPE = mat('Tape', '#0C0E14', 0.45, 0.3); PAVE = mat('Pave', '#181B23', 0.35, 0.3)
def glow(n, c, k):
    m = mat(n, c, 0.2); b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = srgb(c); b.inputs['Emission Strength'].default_value = k
    return m
CYAN = glow('NeonBlue', '#1E8CFF', 2.2); CYAN_D = glow('BlueGlass', '#1450C8', 0.6); MAG = glow('NeonPink', '#FF2E9A', 2.2); LIT = glow('LitCell', '#FFC4EA', 1.6)
PINK_D = glow('PinkGlass', '#B0186E', 0.6)
r = random.Random(7)

def polar(rad, deg, z=0.0): return Vector((rad*math.cos(math.radians(deg)), rad*math.sin(math.radians(deg)), z))

def rbox(name, c, a, size, material, bevel=0.0):
    o = box(name, (0, 0, 0), size, material, bevel) if bevel else box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (0, 0, a)
    return o

# ── 탑 몸통: 위로 갈수록 가늘어지는 원기둥 5단 ──
tiers = [(0, 24.0, 40), (40, 22.0, 40), (80, 20.0, 40), (120, 18.0, 36), (156, 16.0, 30)]
for z, rad, h in tiers:
    lathe('core', (0, 0, z), [(rad, 0), (rad - 1.0, h)], WHITE, 48)
    lathe('band', (0, 0, z + h - 1.4), [(rad - 0.2, 0), (rad + 0.9, 0.5), (rad + 0.9, 1.4), (rad - 1.2, 1.9)], SILVER, 48, False)
    lathe('band_light', (0, 0, z + h - 0.7), [(rad + 1.0, 0), (rad + 1.0, 0.45)], MAG, 48, False)
    lathe('band_light2', (0, 0, z + h - 2.0), [(rad + 0.3, 0), (rad + 0.3, 0.35)], CYAN, 48, False)
    for i in range(24):                       # 세로 창 줄
        deg = 15*i + 7
        rbox('slit', polar(rad - 0.45, deg, z + h/2), math.radians(deg), (0.6, 1.1, h - 7), CYAN_D if i % 3 else PINK_D)
        if i % 4 == 0: rbox('neon_v', polar(rad + 0.55, deg + 7.5, z + h/2 - 1), math.radians(deg + 7.5), (0.25, 0.3, h - 3), CYAN if i % 8 == 0 else MAG)
        rbox('fin', polar(rad - 0.2, deg + 7.5, z + h/2 - 1), math.radians(deg + 7.5), (1.4, 0.5, h - 2), SILVER)

# ── 감시 렌즈: 탑의 머리 ──
top = 186.0
lathe('neck', (0, 0, top), [(14, 0), (11, 4)], DARK, 48, False)
lathe('head_low', (0, 0, top + 4), [(11, 0), (22, 6), (24, 9)], WHITE, 48, False)
lathe('iris', (0, 0, top + 13), [(23.4, 0), (23.4, 7)], MAG, 48, False)
lathe('pupil_frame', (0, 0, top + 13), [(23.8, 0), (23.8, 0.6)], DARK, 48, False)
lathe('pupil_frame2', (0, 0, top + 19.4), [(23.8, 0), (23.8, 0.6)], DARK, 48, False)
for i in range(36):
    rbox('mullion', polar(23.7, 10*i, top + 16.5), math.radians(10*i), (0.6, 0.6, 7), DARK)
lathe('head_up', (0, 0, top + 20), [(24.5, 0), (25, 1.2), (21, 4), (12, 7.5), (0.2, 9)], WHITE, 48)
lathe('crown_light', (0, 0, top + 21), [(25.2, 0), (25.2, 0.45)], CYAN, 48, False)

# ── 테이프 ──
def cell(f0, f1, digit, lit=False, width=8.4):
    """f = (중심, 진행 방향, 앞면 방향). 두 틀 사이에 테이프 한 칸을 만든다."""
    v = []
    for c, t, n in (f0, f1):
        w = n.cross(t).normalized()
        v += [c - w*width/2, c + w*width/2, c + w*width/2 + n*0.7, c - w*width/2 + n*0.7]
    obj('cell', [tuple(p) for p in v], [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], LIT if lit else TAPE)
    (c0, t0, n0), (c1, t1, n1) = f0, f1
    c = (c0 + c1)/2; t = (c1 - c0).normalized(); n = (n0 + n1).normalized(); n = (n - t*n.dot(t)).normalized(); w = n.cross(t)
    M = Matrix((t, w, n)).transposed().to_4x4(); M.translation = c + n*0.9
    cu = bpy.data.curves.new('d', 'FONT'); cu.body = digit; cu.size = 5.6; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2; cu.extrude = 0.08
    cu.materials.append(DARK if lit else (MAG if digit == '1' else CYAN))
    o = bpy.data.objects.new('d', cu); bpy.context.collection.objects.link(o); o.matrix_world = M
    for s in (-1, 1):                         # 가장자리 네온선
        tube('edge', [tuple(c0 + n0.cross(t0).normalized()*s*(width/2 - 0.35) + n0*0.8), tuple(c1 + n1.cross(t1).normalized()*s*(width/2 - 0.35) + n1*0.8)], 0.24, MAG if s > 0 else CYAN)

def rad_at(z): return 31.0 - 8.0*min(1.0, max(0.0, (z - 14)/160))
Z0, PITCH, TURNS = 14.0, 24.0, 6.75
def helix(u):                                 # u = 바퀴 수
    a = math.radians(-90) + u*2*math.pi; z = Z0 + PITCH*u; R = rad_at(z)
    c = Vector((R*math.cos(a), R*math.sin(a), z))
    t = Vector((-math.sin(a), math.cos(a), PITCH/(2*math.pi*R))).normalized()
    n = Vector((math.cos(a), math.sin(a), 0))
    return c, t, n

HEAD_CELL = None; u = 0.0; idx = 0
while u < TURNS:
    du = 1.0/27
    f0, f1 = helix(u + du*0.04), helix(u + du*0.96)
    head = HEAD_CELL is None and u > 2.99
    cell(f0, f1, r.choice('01'), head)
    if head: HEAD_CELL = helix(u + du*0.5)
    if idx % 3 == 0:
        c, t, n = helix(u)
        tube('strut', [tuple(c - n*9 + Vector((0, 0, -2.5))), tuple(c - n*0.2 + Vector((0, 0, -2.5)))], 0.45, SILVER)
    u += du; idx += 1

# 땅에서 올라오는 구간: 누워 있던 테이프가 비틀려 세워진다
R0 = rad_at(Z0)
def ground(x):
    k = min(1.0, max(0.0, (x + 72)/72)); e = k*k*(3 - 2*k)
    c = Vector((x, -R0, 0.4 + (Z0 - 0.4)*e))
    slope = (Z0 - 0.4)*6*k*(1 - k)/72 + (PITCH/(2*math.pi*R0))*(k**6)
    t = Vector((1, 0, slope)).normalized()
    a = e*math.pi/2
    n = Vector((0, -math.sin(a), math.cos(a)))
    n = (n - t*n.dot(t)).normalized()
    return c, t, n
x = -168.0
while x < -0.1:
    nx = min(0.0, x + 7.2)
    cell(ground(x + 0.2), ground(nx - 0.2), r.choice('01'))
    x = nx

# 하늘로 빠져나가는 끝: 칸이 점점 흩어진다
c, t, n = helix(TURNS)
pos = c.copy(); d = t.copy()
for i in range(10):
    d = (d + Vector((0, 0, 0.035))).normalized()
    nn = (n - d*n.dot(d)).normalized()
    start = pos + d*(0.3 + i*0.35); end = start + d*(6.4 - i*0.4)
    cell((start, d, nn), (end, d, nn), r.choice('01'), i >= 7, 8.4 - i*0.35)
    pos = end

# 읽기·쓰기 헤드
c, t, n = HEAD_CELL
w = n.cross(t).normalized()
M = Matrix((t, w, n)).transposed().to_4x4()
def part(local, size, material, K=1.6):
    o = box('head', (0, 0, 0), tuple(d*K for d in size), material, 0.4)
    T = M.copy(); T.translation = c + t*local[0]*K + w*local[1]*K + n*local[2]*K
    o.matrix_world = T
for s in (-1, 1):
    part((0, s*7.0, 1.4), (11.0, 2.6, 3.0), WHITE); part((s*5.1, 0, 1.4), (1.4, 12.0, 1.8), WHITE)
    part((0, s*7.0, 3.0), (8.0, 0.9, 0.5), MAG)
    part((s*5.1, 0, 2.4), (0.6, 10.0, 0.4), CYAN)
    part((0, s*7.6, -2.6), (3.2, 2.0, 6.0), SILVER)          # 헤드를 탑에 붙드는 두 팔
    part((0, s*4.6, -5.6), (3.4, 8.0, 1.6), DARK)
part((0, 0, -6.0), (8.0, 7.0, 3.0), SILVER); part((0, 0, -1.4), (10.0, 14.0, 0.8), DARK)

# ── 테이프 릴 모양 전각 3채 = 세 구역(섀넌·폰노이만·튜링) ──
for deg in (270, 30, 150):
    p = polar(78, deg)
    def L(prof, z, material, seg=48): lathe('reel', (p.x, p.y, z), prof, material, seg, False)
    L([(23, 0), (23, 1.5)], 0, PAVE)
    L([(20, 0), (20, 1.4), (19, 2.0)], 1.5, WHITE)
    L([(15.5, 0), (15.5, 7.0)], 3.5, TAPE)                # 감긴 테이프(벽)
    for k in range(4): L([(15.8, 0), (15.8, 0.25)], 4.6 + 1.5*k, CYAN if k % 2 == 0 else MAG)
    L([(19, 0), (20, 0.6), (20, 2.0)], 10.5, WHITE)
    L([(21.0, 0), (21.0, 0.4)], 11.6, MAG); L([(20.3, 0), (20.3, 0.35)], 10.6, CYAN)
    L([(6.5, 0), (6.5, 2.5), (5.5, 3.0), (2.0, 3.4)], 12.5, SILVER)
    for k in range(3):                                    # 릴의 구멍 3개
        q = p + polar(12.0, 120*k + deg)
        lathe('hole', (q.x, q.y, 12.5), [(5.0, 0), (5.0, 0.3)], DARK, 32, False)
        lathe('hole_light', (q.x, q.y, 12.8), [(3.4, 0), (3.4, 0.15)], CYAN_D, 32, False)
    inward = polar(1, deg + 180)
    door = p + inward*(-15.7) if deg == 270 else p + inward*15.7
    rbox('door', door + Vector((0, 0, 6.5)), math.radians(deg), (0.6, 6.5, 6.0), CYAN_D)
    rbox('door_frame_t', door + Vector((0, 0, 9.9)), math.radians(deg), (1.4, 8.5, 0.8), MAG)
    for s in (-1, 1): rbox('door_frame_s', door + polar(s*3.8, deg + 90, 6.5), math.radians(deg), (1.4, 0.8, 7.4), CYAN)
    a0, a1 = 23.0, 58.0                                   # 중앙 탑으로 가는 통로
    rbox('corridor', polar((a0 + a1)/2, deg, 4.2), math.radians(deg), (a1 - a0 + 3, 7.0, 5.4), WHITE, 0.3)
    for s in (-1, 1):
        rbox('corr_light', polar((a0 + a1)/2, deg, 5.0) + polar(s*3.55, deg + 90), math.radians(deg), (a1 - a0, 0.15, 1.6), CYAN_D)
        rbox('corr_neon', polar((a0 + a1)/2, deg, 6.95) + polar(s*3.4, deg + 90), math.radians(deg), (a1 - a0, 0.35, 0.3), MAG)

# ── 광장 ──
lathe('plaza', (0, 0, 0), [(40, 0), (40, 0.5), (36, 0.9)], PAVE, 64, False)
lathe('ring_light', (0, 0, 0.9), [(33, 0), (33, 0.1)], CYAN_D, 64, False)
lathe('ring_in', (0, 0, 1.0), [(31.5, 0), (31.5, 0.1)], PAVE, 64, False)
rbox('walk', Vector((0, -133, 0.3)), 0, (12, 66, 0.6), PAVE)
for i in range(7):
    for s in (-1, 1):
        y = -105 - i*9
        box('pylon', (s*8.5, y, 3.0), (1.2, 1.2, 6.0), WHITE, 0.2)
        box('pylon_eye', (s*8.5, y, 6.4), (1.3, 1.3, 0.7), CYAN if i % 2 == 0 else MAG)

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('TuringTower', args[0], args[1], [
    ('quarter', (215, -385, 190), (-18, -12, 88)),
    ('front', (-20, -470, 90), (-20, 0, 98)),
    ('ground', (38, -188, 6), (-12, -20, 72))], lens=55, ground='#0D0F16', night=True)
