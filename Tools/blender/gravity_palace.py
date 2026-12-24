"""만유인력의 왕궁: 조지 왕조풍 대칭 궁전 + 반사망원경 돔.
정원 = 사과나무를 공통 초점으로 하는 타원 궤도(뉴턴), 서쪽 = 빗면 회랑(갈릴레이, 아치 간격 1·3·5·7),
동쪽 = 몸통이 용수철인 탑(훅).
실행: blender -b -P gravity_palace.py -- <fbx> <미리보기 폴더>"""
import bpy, math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
BRICK = mat('Brick', '#B87850'); STONE = mat('WhiteStone', '#EDEAE0'); SHADE = mat('StoneShade', '#C9C4B4'); SLATE = mat('Slate', '#5A6270', 0.6)
COPPER = mat('CopperPatina', '#4A9C8C', 0.45, 0.4); BRASS = mat('Brass', '#B08D57', 0.3, 0.85); GLASS = mat('Glass', '#33465C', 0.15, 0.3)
DOOR = mat('Door', '#4A2E22'); HEDGE = mat('Hedge', '#3E6A40'); LAWN = mat('Lawn', '#6E9A4E'); PATH = mat('Gravel', '#D8CDB0')
BARK = mat('Bark', '#6B4A2F'); LEAF = mat('Leaf', '#4F8A3A'); APPLE = mat('Apple', '#C0392B', 0.4); DARK = mat('Dark', '#23262C')

def rbox(name, c, rz, size, material, bevel=0.0):
    o = box(name, (0, 0, 0), size, material, bevel) if bevel else box(name, (0, 0, 0), size, material)
    o.location = c; o.rotation_euler = (0, 0, rz)
    return o

def sash(c, rz, w, h, arched=False):
    """조지 왕조풍 오르내리창. c = 벽면 위의 창 아래 중심, rz = 벽의 회전(0이면 -Y를 본다)."""
    n = Vector((math.sin(rz), -math.cos(rz), 0)); u = Vector((math.cos(rz), math.sin(rz), 0)); c = Vector(c)
    def q(du, dz, d, su, sz, sd, m): rbox('w', c + u*du + n*d + Vector((0, 0, dz)), rz, (su, sd, sz), m)
    q(0, h/2, 0.06, w + 0.5, h + 0.5, 0.18, STONE)
    q(0, h/2, 0.18, w, h, 0.1, GLASS)
    for du in (-w/6, w/6): q(du, h/2, 0.25, 0.08, h, 0.04, STONE)
    for k in (0.25, 0.5, 0.75): q(0, h*k, 0.25, w, 0.08 if k != 0.5 else 0.16, 0.04, STONE)
    q(0, -0.35, 0.3, w + 0.9, 0.25, 0.55, STONE)
    if arched:
        q(0, h + 0.55, 0.3, w + 1.0, 0.35, 0.55, STONE)
        obj('tri', [tuple(c + u*a + n*0.3 + Vector((0, 0, b))) for a, b in ((-w/2 - 0.5, h + 0.72), (w/2 + 0.5, h + 0.72), (0, h + 1.65))], [(0, 1, 2)], STONE)
    else:
        q(0, h + 0.45, 0.28, 0.5, 0.65, 0.35, STONE)

def column(x, y, z, h, r, material=STONE):
    rbox('plinth', (x, y, z + r*0.35), 0, (r*2.7, r*2.7, r*0.7), material)
    lathe('col_base', (x, y, z + r*0.7), [(r*1.25, 0), (r*1.05, r*0.5)], material, 14)
    lathe('shaft', (x, y, z + r*1.2), [(r, 0), (r*0.97, h*0.35), (r*0.82, h - r*2.9)], material, 14)
    lathe('capital', (x, y, z + h - r*1.7), [(r*0.85, 0), (r*1.3, r*1.0)], material, 14)
    rbox('abacus', (x, y, z + h - r*0.35), 0, (r*2.8, r*2.8, r*0.7), material)

def balustrade(p, q_, z, step=1.0):
    p, q_ = Vector((*p, z)), Vector((*q_, z)); d = q_ - p; n = max(1, int(d.length/step))
    for i in range(n + 1):
        a = p + d*(i/n)
        lathe('bal', (a.x, a.y, z), [(0.2, 0), (0.3, 0.45), (0.12, 1.1), (0.22, 1.4)], STONE, 6)
    tube('rail', [tuple(p + Vector((0, 0, 1.55))), tuple(q_ + Vector((0, 0, 1.55)))], 0.25, STONE, 6)

# ═════ 본관 ═════
F = 6.0                                            # 층높이
def wing(cx, cy, w, d, floors, bays, sides=True, front=True):
    H = F*floors
    rbox('plinth', (cx, cy, 1.0), 0, (w + 1.6, d + 1.6, 2.0), SHADE, 0.15)
    rbox('body', (cx, cy, 2 + H/2), 0, (w, d, H), BRICK, 0.05)
    for k in range(int(F/0.75)):                   # 1층 거친 돌쌓기
        rbox('rustic', (cx, cy, 2.3 + 0.75*k), 0, (w + 0.35, d + 0.35, 0.55), STONE, 0.08)
    for f in range(1, floors): rbox('string', (cx, cy, 2 + F*f), 0, (w + 0.7, d + 0.7, 0.4), STONE, 0.08)
    rbox('cornice', (cx, cy, 2 + H + 0.35), 0, (w + 1.8, d + 1.8, 0.7), STONE, 0.15)
    for i in range(int((w + 1.0)/1.1)):
        for s in (-1, 1): rbox('dentil', (cx - w/2 + 0.2 + 1.1*i, cy + s*(d/2 + 0.55), 2 + H - 0.2), 0, (0.5, 0.6, 0.45), STONE)
    z = 2 + H + 0.7
    for a, b in (((-1, -1), (1, -1)), ((-1, 1), (1, 1)), ((-1, -1), (-1, 1)), ((1, -1), (1, 1))):
        balustrade((cx + a[0]*(w/2 + 0.4), cy + a[1]*(d/2 + 0.4)), (cx + b[0]*(w/2 + 0.4), cy + b[1]*(d/2 + 0.4)), z, 1.1)
    hw, hd = w/2 - 1.0, d/2 - 1.0                  # 슬레이트 지붕
    v = [(cx - hw, cy - hd, z), (cx + hw, cy - hd, z), (cx + hw, cy + hd, z), (cx - hw, cy + hd, z),
         (cx - max(0.1, hw - 5), cy, z + 4.2), (cx + max(0.1, hw - 5), cy, z + 4.2)]
    obj('roof', v, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)], SLATE)
    for i in range(bays):
        x = cx - w/2 + w*(i + 0.5)/bays
        for f in range(floors):
            zz = 2 + F*f + 1.3; hh = 3.6 if f < floors - 1 else 3.0
            if front: sash((x, cy - d/2 - 0.1, zz), 0, 2.1, hh, f == 1)
            sash((x, cy + d/2 + 0.1, zz), math.pi, 2.1, hh, f == 1)
    if sides:
        for j in range(max(2, int(d/6))):
            y = cy - d/2 + d*(j + 0.5)/max(2, int(d/6))
            for f in range(floors):
                zz = 2 + F*f + 1.3
                sash((cx + w/2 + 0.1, y, zz), math.pi/2, 1.9, 3.3); sash((cx - w/2 - 0.1, y, zz), -math.pi/2, 1.9, 3.3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for k in range(int(H/1.0)):
                L = 1.8 if k % 2 == 0 else 1.2
                rbox('quoin', (cx + sx*(w/2 - L/2 + 0.2), cy + sy*(d/2 - 0.4 + 0.2), 2.5 + k), 0, (L, 0.9, 0.85), STONE, 0.08)

for sx in (-1, 1):
    wing(sx*31, 4, 24, 20, 3, 5)
    wing(sx*47, 2, 9, 25, 3, 2)                    # 끝 돌출부
wing(0, 2, 38, 28, 3, 7, sides=False)
# 중앙 현관: 6기둥 + 박공
for i in range(14):
    h = 2.0*(i + 1)/14
    rbox('step', (0, -22.0 + 0.45*i, h/2), 0, (26 - 0.2*i, 0.5, h), STONE)
rbox('porch', (0, -13.6, 1.0), 0, (25, 4.8, 2.0), SHADE, 0.1)
for i in range(6): column(-10.5 + 4.2*i, -15.0, 2.0, 13.0, 0.8)
rbox('entab', (0, -13.8, 15.6), 0, (25, 4.6, 1.2), STONE, 0.1)
rbox('frieze', (0, -13.8, 16.6), 0, (24.4, 4.2, 0.8), SHADE)
rbox('entab2', (0, -13.8, 17.3), 0, (26, 5.0, 0.6), STONE, 0.1)
obj('pediment', [(-13, -16.3, 17.6), (13, -16.3, 17.6), (0, -16.3, 23.6), (-13, -11.5, 17.6), (13, -11.5, 17.6), (0, -11.5, 23.6)],
    [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5), (1, 0, 3, 4)], STONE)
tube('ped_edge', [(-13.3, -16.5, 17.6), (0, -16.5, 23.9), (13.3, -16.5, 17.6)], 0.4, STONE, 6)
def door(c, w, h):
    x, y, z = c
    pts = [(x - w/2, y, z), (x + w/2, y, z)] + [(x + w/2*math.cos(math.pi*i/14), y, z + h - w/2 + w/2*math.sin(math.pi*i/14)) for i in range(15)]
    obj('door', pts, [tuple(range(len(pts)))], DOOR)
    tube('frame', [(x - w/2, y - 0.1, z)] + [(x - w/2*math.cos(math.pi*i/14), y - 0.1, z + h - w/2 + w/2*math.sin(math.pi*i/14)) for i in range(15)] + [(x + w/2, y - 0.1, z)], 0.35, STONE, 8)
    tube('seam', [(x, y - 0.1, z), (x, y - 0.1, z + h)], 0.08, BRASS, 4)
door((0, -12.2, 2.0), 5.0, 8.0)
for x in (-7.5, 7.5): door((x, -12.2, 2.0), 3.0, 5.5)

# ═════ 중앙 돔 천문대 + 뉴턴식 반사망원경 ═════
CY = 3.0
lathe('drum_base', (0, CY, 20.5), [(17.0, 0), (17.0, 4.0), (16.0, 4.5)], STONE, 48, False)
lathe('drum', (0, CY, 25.0), [(13.6, 0), (13.6, 11.0)], BRICK, 48)
for i in range(24):
    a = 2*math.pi*(i + 0.5)/24
    column(15.4*math.cos(a), CY + 15.4*math.sin(a), 25.0, 10.0, 0.55)
    b = a + math.pi/24
    sash((13.65*math.cos(b), CY + 13.65*math.sin(b), 27.0), b + math.pi/2, 1.7, 5.0)
lathe('drum_cornice', (0, CY, 35.0), [(16.4, 0), (16.8, 0.6), (15.0, 1.2), (14.6, 2.6)], STONE, 48, False)
for i in range(48):
    a = 2*math.pi*i/48
    lathe('dbal', (16.3*math.cos(a), CY + 16.3*math.sin(a), 35.9), [(0.2, 0), (0.3, 0.45), (0.12, 1.1), (0.22, 1.4)], STONE, 6)
tube('drum_rail', [(16.3*math.cos(2*math.pi*i/64), CY + 16.3*math.sin(2*math.pi*i/64), 37.45) for i in range(65)], 0.25, STONE, 6)
# 앞쪽이 열린 반구 돔(관측 슬릿)
R, Z = 14.4, 37.6
NU, NV = 48, 14
slit = math.radians(13)
def dp(u, v, r=R):
    a = -math.pi/2 + slit + (2*math.pi - 2*slit)*u
    e = math.pi/2*v*0.97
    return (r*math.cos(e)*math.cos(a), CY + r*math.cos(e)*math.sin(a), Z + r*math.sin(e))
verts = [dp(i/NU, j/NV) for j in range(NV + 1) for i in range(NU + 1)]
obj('dome', verts, [(j*(NU+1)+i, j*(NU+1)+i+1, (j+1)*(NU+1)+i+1, (j+1)*(NU+1)+i) for j in range(NV) for i in range(NU)], COPPER, True)
obj('dome_in', [dp(i/NU, j/NV, R - 0.4) for j in range(NV + 1) for i in range(NU + 1)], [(j*(NU+1)+i, (j+1)*(NU+1)+i, (j+1)*(NU+1)+i+1, j*(NU+1)+i+1) for j in range(NV) for i in range(NU)], DARK)
for k in range(17): tube('rib', [dp(k/16, j/NV, R + 0.1) for j in range(NV + 1)], 0.35 if k in (0, 16) else 0.2, BRASS, 6)
lathe('floor', (0, CY, 37.0), [(14.0, 0), (14.0, 0.5)], DARK, 48, False)
lathe('oculus', (0, CY, Z + R*0.985), [(2.6, 0), (2.4, 1.2), (1.2, 2.2), (0.25, 2.8), (0.2, 4.6)], BRASS, 16)
# 망원경: 열린 뼈대 경통, 뒤쪽 주경, 앞쪽 옆 접안부
p0 = Vector((0, CY + 3.0, 41.5)); d = Vector((0, -math.cos(math.radians(42)), math.sin(math.radians(42))))
e1 = Vector((1, 0, 0)); e2 = d.cross(e1).normalized()
def ring(t, r, th, m): tube('tring', [tuple(p0 + d*t + e1*r*math.cos(2*math.pi*i/32) + e2*r*math.sin(2*math.pi*i/32)) for i in range(33)], th, m, 6)
def cyl(t0, t1, r, m):
    n = 28
    v = [tuple(p0 + d*t + e1*r*math.cos(2*math.pi*i/n) + e2*r*math.sin(2*math.pi*i/n)) for t in (t0, t1) for i in range(n)]
    obj('tube', v, [(i, (i+1) % n, (i+1) % n + n, i + n) for i in range(n)] + [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))], m, False)
cyl(-7.0, 3.0, 3.4, BRASS)
for t in (-7.0, -2.0, 3.0): ring(t, 3.55, 0.3, DARK)
for i in range(8):
    a = math.pi*i/4; b = a + math.pi/4
    off = lambda an, t: tuple(p0 + d*t + e1*3.1*math.cos(an) + e2*3.1*math.sin(an))
    tube('truss', [off(a, 3.0), off(b, 13.0), off(a, 23.0)], 0.18, BRASS, 5)
ring(13.0, 3.1, 0.22, BRASS)
cyl(23.0, 27.0, 3.4, BRASS)
for t in (23.0, 27.0): ring(t, 3.55, 0.3, DARK)
tube('eyepiece', [tuple(p0 + d*24.5 + e1*3.2), tuple(p0 + d*24.5 + e1*5.4)], 0.6, DARK, 10)
tube('secondary', [tuple(p0 + d*24.5 - e1*3.3), tuple(p0 + d*24.5 + e1*3.3)], 0.12, DARK, 4)
for s in (-4.2, 4.2):
    obj('mount', [(s, CY - 1, 37.4), (s, CY + 6, 37.4), (s, CY + 1.2, 44.0)], [(0, 1, 2)], DARK)
    tube('mount_edge', [(s, CY - 1, 37.4), (s, CY + 1.2, 44.0), (s, CY + 6, 37.4)], 0.45, BRASS, 6)

# ═════ 정원: 사과나무를 초점으로 한 타원 궤도 ═════
rbox('lawn', (0, -55, 0.1), 0, (86, 62, 0.2), LAWN)
rbox('axis_path', (0, -55, 0.25), 0, (8, 62, 0.1), PATH)
FX, FY = 0.0, -50.0
def orbit(a, e, z, angle):
    b = a*math.sqrt(1 - e*e); cx = FX + a*e
    pts = lambda da: [(cx + (a + da)*math.cos(2*math.pi*i/72), FY + (b + da)*math.sin(2*math.pi*i/72), z) for i in range(72)]
    o, i_ = pts(1.1), pts(-1.1)
    obj('orbit', o + i_, [(k, (k+1) % 72, (k+1) % 72 + 72, k + 72) for k in range(72)], PATH)
    for da in (1.35, -1.35):
        p = pts(da); tube('hedge', p + [p[0]], 0.3, HEDGE, 6)
    t = math.radians(angle); px, py = cx + a*math.cos(t), FY + b*math.sin(t)
    lathe('pedestal', (px, py, 0.2), [(1.0, 0), (0.7, 0.4), (0.5, 1.6), (0.8, 1.9)], STONE, 10)
    r = 0.7 + a*0.04
    lathe('planet', (px, py, 2.1), [(r*math.sin(math.pi*i/8) + 0.02, r - r*math.cos(math.pi*i/8)) for i in range(9)], BRASS, 16)
for a, e, z, ang in ((8.5, 0.2, 0.34, 130), (14.5, 0.22, 0.38, 320), (21.0, 0.25, 0.42, 205), (28.0, 0.27, 0.46, 40)):
    orbit(a, e, z, ang)
lathe('mound', (FX, FY, 0.2), [(5.2, 0), (5.2, 0.9), (4.4, 1.0)], STONE, 32, False)
lathe('soil', (FX, FY, 1.1), [(4.2, 0), (3.0, 0.5)], LAWN, 24)
tube('trunk', [(FX, FY, 1.2), (FX + 0.3, FY, 4.5), (FX - 0.2, FY, 7.0)], 0.9, BARK, 10)
for dx, dy, dz in ((2.8, 0.5, 9.0), (-3.0, -0.4, 9.4), (0.4, 2.6, 9.6), (0.0, -2.8, 9.2)):
    tube('limb', [(FX, FY, 5.5), (FX + dx*0.7, FY + dy*0.7, dz - 1.0)], 0.35, BARK, 7)
def ball(x, y, z, r, m, seg=12):
    lathe('ball', (x, y, z - r), [(r*math.sin(math.pi*i/7) + 0.02, r - r*math.cos(math.pi*i/7)) for i in range(8)], m, seg, False)
crown = [(3.2, 0.5, 9.6, 2.9), (-3.3, -0.4, 10.0, 3.0), (0.4, 3.0, 10.4, 2.8), (0.0, -3.0, 9.8, 2.8), (0.0, 0.0, 12.2, 3.6)]
for dx, dy, dz, r in crown: ball(FX + dx, FY + dy, dz, r, LEAF, 10)
for i in range(46):
    dx, dy, dz, r = crown[i % 5]; t = i*2.399; h = -0.75 + 1.3*((i*7) % 10)/10
    ball(FX + dx + r*0.98*math.sqrt(1 - h*h)*math.cos(t), FY + dy + r*0.98*math.sqrt(1 - h*h)*math.sin(t), dz + r*h, 0.42, APPLE, 8)
ball(FX + 3.4, FY - 3.0, 1.6, 0.45, APPLE, 8)          # 떨어진 사과

# 정원을 감싸는 곡선 열주
def arm(sx):
    pts = []
    for i in range(13):
        t = math.radians(52 - 104*i/12)
        pts.append((sx*(44 + 9*math.cos(t) - 4), -48 + 34*math.sin(t)))
    for x, y in pts: column(x, y, 0.2, 9.0, 0.6)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
        rbox('arch_beam', ((x0 + x1)/2, (y0 + y1)/2, 9.9), math.atan2(dy, dx), (L + 0.6, 2.4, 1.3), STONE, 0.1)
        rbox('arch_cap', ((x0 + x1)/2, (y0 + y1)/2, 10.8), math.atan2(dy, dx), (L + 0.8, 3.0, 0.45), SHADE)
    for x, y in pts[::2]: ball(x, y, 11.9, 0.7, STONE)
arm(-1); arm(1)

# ═════ 서쪽: 빗면 회랑(갈릴레이) — 교각 간격이 1·3·5·7 ═════
X0, X1, IY = -52.0, -132.0, 6.0
def top_z(x): return 30.0 - 28.0*(X0 - x)/(X0 - X1)          # 일정한 기울기
unit = (X0 - X1)/16.0
xs = [X0 - unit*k*k for k in range(5)]                          # 0,1,4,9,16
wing(X0 + 4.0, IY - 0.0, 8, 12, 1, 2)
lathe('gtower', (X0, IY, 0), [(6.0, 0), (5.4, 33.0)], BRICK, 8, False)
for h in (2.0, 16.0, 30.0, 33.0): lathe('gtower_band', (X0, IY, h), [(6.4, 0), (6.4, 0.8)], STONE, 8, False)
lathe('gtower_roof', (X0, IY, 33.8), [(6.2, 0), (4.2, 3.0), (0.3, 5.6), (0.25, 7.6)], COPPER, 8, False)
for h in (8.0, 22.0): sash((X0, IY - 5.85, h), 0, 2.0, 4.0, True)
n = 60
for i in range(n):
    a = X0 - (X0 - X1)*i/n; b = X0 - (X0 - X1)*(i + 1)/n
    za, zb = top_z(a), top_z(b)
    v = [(a, IY - 3.5, za - 1.2), (b, IY - 3.5, zb - 1.2), (b, IY + 3.5, zb - 1.2), (a, IY + 3.5, za - 1.2),
         (a, IY - 3.5, za), (b, IY - 3.5, zb), (b, IY + 3.5, zb), (a, IY + 3.5, za)]
    obj('ramp', v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], STONE)
for s in (-3.2, 3.2):
    tube('ramp_rail', [(X0, IY + s, top_z(X0) + 1.6), (X1, IY + s, top_z(X1) + 1.6)], 0.22, BRASS, 6)
    for i in range(41):
        x = X0 - (X0 - X1)*i/40
        tube('ramp_post', [(x, IY + s, top_z(x)), (x, IY + s, top_z(x) + 1.6)], 0.14, BRASS, 4)
tube('groove', [(X0, IY, top_z(X0) + 0.05), (X1, IY, top_z(X1) + 0.05)], 0.35, BRASS, 6)
for k, x in enumerate(xs[1:], 1):
    h = top_z(x) - 1.2
    rbox('pier', (x, IY, h/2), 0, (2.4, 6.4, h), BRICK, 0.1)
    rbox('pier_cap', (x, IY, h - 0.5), 0, (3.2, 7.4, 0.8), STONE, 0.1)
    rbox('pier_base', (x, IY, 0.6), 0, (3.6, 7.6, 1.2), SHADE, 0.1)
    lathe('lamp', (x, IY - 3.6, top_z(x)), [(0.5, 0), (0.35, 3.0), (0.8, 3.4), (0.5, 4.4), (0.05, 5.0)], BRASS, 10)
for k in range(4):                                             # 교각 사이 아치
    a, b = xs[k], xs[k + 1]; m = (a + b)/2; r = (a - b)/2 - 1.2
    hz = top_z(b) - 2.0
    rise = min(r, hz*0.8)
    for s in (-3.0, 3.0):
        tube('arc', [(m + r*math.cos(math.pi*i/20), IY + s, max(0.3, hz - rise + rise*math.sin(math.pi*i/20))) for i in range(21)], 0.45, STONE, 6)
ball(X1 - 1.5, IY, 2.6, 1.3, BRASS, 16)                      # 굴러 내려온 구
rbox('end', (X1 - 2.0, IY, 0.6), 0, (7, 9, 1.2), SHADE, 0.2)

# ═════ 동쪽: 용수철 탑(훅) ═════
SX, SY = 74.0, 6.0
rbox('passage', (60.0, SY, 5.0), 0, (18, 8, 8.0), BRICK, 0.1)
rbox('passage_cap', (60.0, SY, 9.3), 0, (18.4, 8.8, 0.7), STONE, 0.1)
for x in (55.0, 60.0, 65.0): sash((x, SY - 4.1, 3.0), 0, 2.0, 3.8)
lathe('s_base', (SX, SY, 0), [(11.5, 0), (11.5, 2.0), (10.5, 2.4), (10.5, 9.0), (11.5, 9.6), (11.5, 10.6)], STONE, 16, False)
for i in range(8):
    a = 2*math.pi*i/8 + math.pi/8
    sash((SX + 10.55*math.cos(a), SY + 10.55*math.sin(a), 3.4), a + math.pi/2, 1.9, 4.0, True)
lathe('s_core', (SX, SY, 10.6), [(3.2, 0), (3.2, 34.0)], BRICK, 16)
for k in range(8): sash((SX, SY - 3.25, 13.0 + 4.0*k), 0, 1.1, 2.0)
turns, H = 5.0, 34.0
coil = [(SX + 8.0*math.cos(2*math.pi*turns*i/240), SY + 8.0*math.sin(2*math.pi*turns*i/240), 11.8 + H*i/240 - (0 if 0 < i < 240 else 0)) for i in range(241)]
tube('spring', coil, 1.25, STONE, 12)                         # 탑 몸통인 용수철
tube('spring_line', [(SX + 9.3*math.cos(2*math.pi*turns*i/240), SY + 9.3*math.sin(2*math.pi*turns*i/240), 11.8 + H*i/240) for i in range(241)], 0.22, BRASS, 6)
for i in range(10, 240, 12):
    x, y, z = coil[i]
    tube('spoke', [(SX + 3.0*(x - SX)/8.0, SY + 3.0*(y - SY)/8.0, z - 0.8), (x, y, z)], 0.3, BRASS, 5)
lathe('s_top', (SX, SY, 45.8), [(9.6, 0), (10.6, 1.0), (10.6, 2.0)], STONE, 32, False)
for i in range(8):
    a = 2*math.pi*i/8
    column(SX + 8.2*math.cos(a), SY + 8.2*math.sin(a), 47.8, 8.0, 0.65)
lathe('s_entab', (SX, SY, 55.8), [(9.4, 0), (9.8, 0.8), (9.8, 1.4)], STONE, 32, False)
lathe('s_dome', (SX, SY, 57.2), [(8.8, 0), (8.0, 3.4), (5.6, 5.8), (2.4, 7.2), (0.6, 7.6), (0.3, 11.0)], COPPER, 32)

args = sys.argv[sys.argv.index('--')+1:]
export_and_render('GravityPalace', args[0], args[1], [
    ('quarter', (150, -300, 160), (-22, -12, 8)),
    ('front', (-22, -370, 70), (-22, 0, 20)),
    ('ground', (13, -112, 7), (-3, -10, 26))], lens=55, ground='#7E9A5A')
