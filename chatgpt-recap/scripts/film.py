"""Portrait motion graphics. Loaded by render.py in an isolated build directory."""
import cairo as ca
import subprocess as sp, os, json, sys
from pathlib import Path
from math import sin, cos, pi, sqrt, exp, atan2
from contextlib import contextmanager
from functools import lru_cache
TAU = pi * 2

def sat(x):
    return min(1, max(0, x))

def ease(x):
    x = sat(x)
    return x * x * (3 - 2 * x)

def fast(x):
    return 1 - (1 - sat(x)) ** 4

def mix(x, y, t):
    return x + (y - x) * t

@lru_cache(None)
def rgb(col):
    return tuple((int(col[i:i + 2], 16) / 255 for i in [0, 2, 4]))

def color(col, al=1):
    c.set_source_rgba(*rgb(col), al)

def fill(col):
    color(col)
    c.fill()

def bg(col):
    color(col)
    c.paint()

def stroke(col, w):
    color(col)
    c.set_line_width(w)
    c.stroke()

def path(points, close=True):
    c.new_path()
    c.move_to(*points[0])
    for p in points[1:]:
        if len(p) == 2:
            c.line_to(*p)
        else:
            c.curve_to(*p)
    if close:
        c.close_path()

def line(points, col, w):
    path(points, False)
    stroke(col, w)

def circle(x, y, r, col=None, w=0):
    c.new_path()
    c.arc(x, y, max(0.001, r), 0, TAU)
    if col:
        if w:
            stroke(col, w)
        else:
            fill(col)

def rect(x, y, w, h, col=None, r=0):
    c.new_path()
    if r:
        r = min(r, h / 2, w / 2)
        for i, (x1, y1) in enumerate([(x + w - r, y + r), (x + w - r, y + h - r), (x + r, y + h - r), (x + r, y + r)]):
            c.arc(x1, y1, r, (i - 1) * pi / 2, i * pi / 2)
        c.close_path()
    else:
        c.rectangle(x, y, w, h)
    if col:
        fill(col)

@contextmanager
def tf(x=0, y=0, a=0, s=1, sy=None):
    c.save()
    c.translate(x, y)
    c.rotate(a)
    c.scale(max(0.0001, s), max(0.0001, s if sy == None else sy))
    yield
    c.restore()
import ctypes as ct

def ptr(s):
    s.flush()
    return ct.c_void_p(ct.addressof(ct.c_ubyte.from_buffer(s.get_data())))

def fl(*a):
    return [ct.c_float(x) for x in a]

def start():
    global c, sf
    sf = ca.ImageSurface(ca.FORMAT_RGB24, 1080, 1920)
    c = ca.Context(sf)
    c.set_line_join(1)
    c.set_line_cap(1)
    opts = ca.FontOptions()
    opts.set_hint_metrics(ca.HINT_METRICS_OFF)
    opts.set_hint_style(ca.HINT_STYLE_NONE)
    c.set_font_options(opts)

def typeface(m, x, y, h, col, wide, align=0, bold=1, slant=0, stroke=0.009, spacing=None, font=None):
    fam = font or face_for(m)
    c.select_font_face(fam, slant, bold)
    c.set_font_size(240)
    sp = (spacing if spacing != None else -0.047 if m.isascii() else -0.03) * 240
    aa = [c.text_extents(ch) for ch in m]
    top = min((a.y_bearing for a in aa))
    bot = max((a.y_bearing + a.height for a in aa))
    wi = sum((a.x_advance + sp for a in aa)) - sp - aa[0].x_bearing - (aa[-1].x_advance - aa[-1].width - aa[-1].x_bearing)
    with tf(x - wide * (align + 1) * 0.5, y, 0, wide / max(wi, 1), h / max(1, bot - top)):
        c.new_path()
        xx = -aa[0].x_bearing
        for a, ch in zip(aa, m):
            c.move_to(xx, -(top + bot) * 0.5)
            c.text_path(ch)
            xx += a.x_advance + sp
        color(col)
        if stroke:
            c.set_line_width(stroke * 240)
            c.stroke_preserve()
        c.fill()

def ink(m, x, y, h, col, w, t=3, al=0, st=0.02, spacing=None, bold=1, sl=0, font=None, drift=0):
    if t <= 0:
        return
    v = fast(t / 0.91)
    with tf(x, y):
        rect(-1700, -h * 0.68, 3400, h * 1.34)
        c.clip()
        with tf(drift * (1 - v), h * 1.25 * (1 - v), 0, 1, 0.56 + 0.44 * v):
            typeface(m, 0, 0, h, col, w, al, bold, sl, st, spacing, font)

def blend(a, b, v):
    return ''.join(('%02x' % round(255 * mix(x, y, sat(v))) for x, y in zip(rgb(a), rgb(b))))

def petal_path(cx, cy, r, ang, curl):
    """One curved blade swept from the center outward (pinwheel motif)."""
    ux, uy = cos(ang), sin(ang)
    vx, vy = -uy, ux
    def P(t, side):
        rad = r * t
        bend = curl * r * sin(pi * t)
        return (cx + ux * rad + vx * bend * side, cy + uy * rad + vy * bend * side)
    pts = []
    for i in range(13):
        pts.append(P(i / 12, 1))
    for i in range(12, -1, -1):
        pts.append(P(i / 12, -1))
    return pts

# Brand presets: key = normalized brand/mark, value = motif used for the
# corner brand mark. ChatGPT is the default and the fallback.
BRANDS = {
    'chatgpt': 'knot',
    'knot': 'knot',
    'claude': 'claude',
    'gemini': 'gemini',
    'doubao': 'doubao',
    '豆包': 'doubao',
    'kimi': 'kimi',
    'deepseek': 'deepseek',
    'flower': 'flower',
    'spark': 'spark',
}

def brand_key():
    return (str(D.get('brand', '')) + '|' + str(D.get('mark', ''))).strip().lower()

def brand_mark():
    """Resolve the corner brand mark, defaulting to the ChatGPT knot."""
    b = str(D.get('brand', '')).strip().lower()
    m = str(D.get('mark', '')).strip().lower()
    if m in BRANDS:
        return BRANDS[m]
    return BRANDS.get(b, 'knot')

def draw_brand_motif(kind, t, col, r, w):
    """Draw a non-ChatGPT brand mark at the origin, scaled by r."""
    if kind == 'claude':
        # 8-blade sunburst pinwheel.
        for i in range(8):
            pts = petal_path(0, 0, r * 0.52, i * TAU / 8 + t * 0.05, 0.30)
            line(pts, col, w * 11.45 / r * 1.15)
    elif kind == 'gemini':
        # Concave 4-point sparkle with a small echo sparkle.
        pts = []
        for i in range(41):
            a = i / 40 * TAU
            rr = r * 0.5 * (abs(cos(a)) ** 0.7 + abs(sin(a)) ** 0.7) * (0.55 + 0.45 * abs(cos(2 * a)))
            pts.append((rr * cos(a), rr * sin(a)))
        line(pts, col, w * 11.45 / r * 1.1)
        with tf(r * 0.32, -r * 0.32):
            pts2 = [(x * 0.34, y * 0.34) for x, y in pts]
            line(pts2, col, w * 11.45 / r * 0.8)
    elif kind == 'doubao':
        # Friendly rounded blob / sprout.
        pts = []
        for i in range(49):
            a = i / 48 * TAU
            rr = r * 0.46 * (1 + 0.12 * sin(3 * a + t * 0.4))
            pts.append((rr * cos(a), rr * sin(a) * 1.06))
        line(pts, col, w * 11.45 / r * 1.3)
        line([(0, -r * 0.46), (0, -r * 0.60)], col, w * 11.45 / r * 1.1)
    elif kind == 'kimi':
        # Crescent moon with a companion dot.
        pts = []
        for i in range(49):
            a = i / 48 * TAU
            pts.append((r * 0.46 * cos(a), r * 0.46 * sin(a)))
        line(pts, col, w * 11.45 / r * 1.2)
        with tf(r * 0.10, 0):
            bg_pts = []
            for i in range(49):
                a = i / 48 * TAU
                bg_pts.append((r * 0.40 * cos(a), r * 0.40 * sin(a)))
            line(bg_pts, col, w * 11.45 / r * 1.0)
        circle(r * 0.34, -r * 0.30, r * 0.05, col)
    elif kind == 'deepseek':
        # Ascending fin / wave.
        pts = []
        for i in range(41):
            tt = i / 40
            x = -r * 0.5 + r * tt
            y = r * 0.35 - r * 0.7 * sin(tt * pi * 0.85)
            pts.append((x, y))
        line(pts, col, w * 11.45 / r * 1.25)
        line([(r * 0.18, -r * 0.20), (r * 0.5, -r * 0.42)], col, w * 11.45 / r * 1.0)
    else:  # spark — neutral six-point star
        pts = []
        for i in range(97):
            a = i / 96 * TAU
            rr = r * 0.42 * (0.7 + 0.3 * abs(sin(3 * a)))
            pts.append((rr * cos(a), rr * sin(a)))
        line(pts, col, w * 11.45 / r * 1.1)


def knotpath(z, kind, p):
    if kind == 0 and D['mark'] == 'flower':
        kind = 2
    if kind == 0:
        d = z * 25.8
        if d < 8.66025:
            return (-3, 1.73205 - d)
        if d < 13.279:
            return (-3 + (d - 8.66025) * 0.866025, -6.9282 - (d - 8.66025) * 0.5)
        a = -2 * pi / 3 + (d - 13.279) / 12.521 * (2 * pi / 3 + 0.1835)
        return (3.75 + 5.5 * cos(a), -4.4745 + 5.5 * sin(a))
    z = 1 - z
    u = TAU * z
    if kind == 1:
        a = u + 0.43
        return (4.14 * cos(a), -4.87 - 6.09 * sin(a))
    if kind == 2:
        d = sin(pi * z)
        return (sin(u) * (3.4 + 0.59 * p) * d ** 0.55, -1.15 - 9.68 * d ** 1.5)
    if kind == 3:
        a = u + 0.19 * p
        x = cos(a)
        y = sin(a)
        return (3.26 * (1 if x >= 0 else -1) * abs(x) ** 0.61, -5.96 + 4.72 * (1 if y >= 0 else -1) * abs(y) ** 0.61)
    if kind == 4:
        return ((2.53 + 0.3 * p) * sin(u * 2), -5.31 + 5.45 * cos(u))
    if kind == 5:
        d = sin(pi * z)
        return (4.05 * sin(u) * d ** 1.31, -9.97 * d ** 0.78 + 0.53 * sin(2 * u))
    if kind == 6:
        a = pi * z
        return (-4 + 8 * z, 0.35 - 11 * sin(a) ** 0.95)
    if kind == 7:
        return (2.9 * sin(u), -6.55 - 4.25 * cos(u))
    if kind == 8:
        return (sin(u) * (4.9 + 0.4 * p), -5.3 - 4.86 * cos(u))
    if kind == 9:
        return (0, -3.24 - 7.51 * z)

def shape(t, x, y, r, col, a=0, b=None, m=0, rot=0, spin=0, apart=0, w=5, show=1, chaos=0, echo=0):
    # The corner brand mark (shape type 0 with no motion) swaps to the
    # viewer's assistant. ChatGPT stays the default knot.
    if a == 0 and m == 0 and (b in (None, 0)) and chaos == 0 and echo == 0 and apart == 0 and spin == 0:
        mark = brand_mark()
        if mark == 'knot':
            pass  # native six-stroke knot below
        elif mark == 'flower':
            a = 2
        else:
            with tf(x, y, rot):
                draw_brand_motif(mark, t, col, r, w)
            return
    m = sat(m)
    b = b if b != None else a
    pts = []
    for j in range(169):
        z = j / 168
        x0, y0 = knotpath(z, a, sin(t * 0.75))
        xx, yy = knotpath(z, b, sin(t * 0.75)) if a != b else (x0, y0)
        pts.append((mix(x0, xx, m), mix(y0, yy, m)))
    count = max(2, int(show * 168) + 1)
    with tf(x, y, rot, r / 11.45):
        for i in range(6):
            with tf(a=i * pi / 3):
                with tf(chaos * 3 * cos(t + i * 3), -apart - 3 * chaos * sin(t + i * 1.75), spin + chaos * 0.75 * cos(i + t * 0.5)):
                    if echo:
                        for k in range(1, echo + 1):
                            with tf(a=k * 0.049, s=1 - k * 0.064):
                                line(pts[:count], col, w * 11.45 / r * 0.58)
                    line(pts[:count], col, w * 11.45 / r)
K = '0C0A10'
W = 'FAF9F5'
LA = 'C6B1FF'
PI = 'FF04BC'
LI = 'ADFF00'
BL = '243BFA'
PINK = 'FFD8F6'
BK = '141315'

def platen(mode, swatch, fn=None, adj=0, qshift=0):
    global c
    old = c
    m = ca.ImageSurface(ca.FORMAT_A8, 432, 768)
    c = ca.Context(m)
    c.scale(0.4, 0.4)
    c.set_line_cap(1)
    c.set_line_join(1)
    if fn:
        fn()
    c = old
    b = ca.ImageSurface(ca.FORMAT_RGB24, 432, 768)
    lib.render(ptr(b), ptr(m), *[int(l, 16) for l in swatch], mode, *fl(cue[0] + qshift, *cue[1:], adj))
    b.mark_dirty()
    with tf(s=2.5):
        c.set_source_surface(b)
        c.get_source().set_extend(ca.EXTEND_PAD)
        c.paint()
FONT = 'DM Sans' if 'DM Sans' in sp.check_output(['fc-match', 'DM Sans', '-f', '%{family}'], text=True) else 'Liberation Sans'
lib = ct.CDLL('./prism.so')
lib.render.restype = lib.grain.restype = None
D = json.loads(Path('story.json').read_text(encoding='utf-8'))
cues = json.loads(Path('cues.json').read_text())

def face_for(text):
    return 'Noto Sans CJK SC' if any(ord(ch) >= 0x3000 for ch in text) else FONT

CHINESE = any(face_for(text) != FONT for text in D['theme'] + D['identity'] + D['closing'])
LABELS = ['年度关键词','你的多重身份','这一年你在探索什么','你的偏好','年度表达','隐藏天赋','年度人格','在我眼里的你','写给明年'] if CHINESE else ['Keywords','Your roles','Questions','Your taste','Refrains','Hidden talent','Archetype','Through my eyes','Up next']

def word(m,x,y,height,width=950,col=K,t=4,bold=0,right=False,italic=0,stretch=False):
    """Fit one display line to its cell, measuring the installed face."""
    if face_for(m) != FONT:
        italic=0
    c.select_font_face(face_for(m),italic,bold)
    c.set_font_size(240)
    box=c.text_extents(m)
    tracking=-.062 if height>80 and face_for(m)==FONT else -.03
    natural=height*(box.width+240*tracking*(len(m)-1))/max(1,box.height)
    width=width if stretch else min(natural,width)
    height=min(height, height*width*1.63/max(1,natural))
    ink(m,x,y,height,col,width,t,1 if right else -1,.004,tracking,bold,italic,drift=67 if right else -67)

def tag(number,col=K):
    shape(0,85,112,35,col,w=4.3)
    word(D['brand'],137,113,41,408,col,bold=1)
    word(LABELS[number-1],891,112,34,325,col,right=True)
    word('(%02d)'%number,1023,113,40,95,col,right=True)

def footer(col=K):
    word(D['title'],58,1803,40,370,col,bold=1)
    word(D['year'],1021,1803,40,212,col,right=True)

def intro(t):
    q,b,h,_=cue
    def mask():
        a=ease((t-1.55)/1.56)-ease((t-5.1)/1.85)
        shape(t,547,955,433+47*b+71*a,W,0,1,a,rot=.22*q,spin=.41*a,w=64+16*h-19*a)
    platen(0,(LA,LI,'72EF42'),mask,qshift=.24)
    shape(0,87,110,35,K,w=4.3)
    word(D['brand'],137,113,43,450,bold=1)
    word('年度记忆报告' if CHINESE else 'Year in review',1019,113,39,388,right=True)
    word(D['title'],54,381,353,964-50*(1-fast(t/1.36)),bold=1,stretch=True)
    word(D['year'],49,1531,354,975,stretch=True)
    for i,line in enumerate(D['closing']):
        word(line,1022 if i else 58,1810,38,453,right=bool(i))

def theme(t):
    q,b,h,_=cue
    def mask():
        shape(t,740-160*ease(t/6),958,566+b*133,W,6,1,ease((t-2)/5),rot=q*.33,spin=.42,w=200+32*h)
    platen(1,('151315','FF00BB','7A12AC'),mask)
    for i,m in enumerate(D['theme']):
        word(m,1010 if i%2 else 54,[440,743,1121,1418][i],262,[827,896,711,930][i],W,t+.25-[0,.64,2.02,2.74][i],i%2,i%2,italic=int(i==2))
    footer(W)

def keywords(t):
    q,b,h,_=cue
    z=sum(ease((t-step+.31)/.68) for step in (1,2.26,3.74,5,6.5,8,9.52,10.53))
    def mask():
        with tf(574+130*sin(q*.84),917+132*cos(q),q*.21):
            for j in range(6):
                with tf(a=j*pi/3):
                    circle(392+41*sin(q+j),0,278+73*b,W)
            c.set_operator(ca.OPERATOR_CLEAR)
            for j in range(6):
                with tf(a=j*pi/3+.24):
                    circle(391+56*cos(q*.7+j),0,147+14*h,W)
            circle(0,0,108+33*h,W)
    platen(2,('D5C5FF','9CFF05','B0FA4D'),mask)
    tag(1)
    for j,m in enumerate(D['keywords']):
        d=j-z
        if abs(d)>=3.93:continue
        f=exp(-3.2*d*d)
        y=954+d*173+86*max(-1,min(1,d))
        units=len(m) if face_for(m)==FONT else 1.58*len(m)
        w=mix(min(717,82*units+100),min(926,158*units+172),f)
        x=540+(-1)**j*(480-w*.5)*(1-f)
        with tf(x,y,0,1-ease((abs(d)-3)/.93)):
            typeface(m,0,0,137+128*f,K,w,0,0,0,.008+.037*ease(f),-.049)
    footer()

def identity(t):
    j=int(t/4)
    u=t%4
    q,b,h,_=cue
    colors=[(LA,PI,'FF58C8'),('9AFF06','FF27B9','37E89C'),('151519','3254FF','CC2EDB'),('FFD8F6','FF512B','FF0ABC'),('A6ECFF','2850FF','6273FF')]
    co=W if j==2 else K
    def mask():
        types=[1,2,3,4,5,0]
        shape(t,575+65*cos(q),982,428+43*b,W,types[j],types[j+1],ease((u-2.82)/1.18),rot=q*.32,spin=.49*sin(q*.63),w=66+26*h)
    platen([0,1,4,0,2][j],colors[j],mask,qshift=j*.52)
    tag(2,co)
    a,banner,title,caption=D['features'][j]
    word(a,51,302,180,927,co,u+.33)
    word(banner,1009,521,216,927,co,u+.04,right=True,italic=1)
    word(title,53,1557,170,966,co,u+.23,1)
    word(caption,58,1757,47,953,co,u-.21)

def questions(t):
    j=int(t/6)
    u=t%6
    q,b,h,_=cue
    co=[W,K,K,W][j]
    if j==0:platen(6,('09175A','5732E4','2C88B6'),adj=.5)
    if j==1:platen(7,('D5B8FF','FF7ACC','6C8DFF'))
    if j==2:
        def mask():
            shape(t,468,1067,522+44*b,W,3,6,ease((u-1)/4.5),rot=q*.4,spin=.51,w=179+38*h)
        platen(2,('FCD8F1','FF4528','FF17BB'),mask)
    if j==3:platen(8,('100D17','064EB2','712BBC'),adj=.91)
    tag(3,co)
    topic,*lines=D['questions'][j]
    word('Q.0%d'%(j+1),57,335,54,257,co)
    for i,line_text in enumerate(lines):
        word(line_text,1008 if i==1 else 56,655+291*i,[292,259,233][i],956,co,u+.22-i*.68,i%2,i%2,italic=int(i==0))
    word('('+topic+')',59,1768,59,793,co)

def dna(t):
    if t<9:
        platen(6,('191238','47348F','005F83'),adj=-1.46)
        tag(4,W)
        z=sum(ease((t-.92*i+.22)/.64) for i in range(1,7))
        for i,m in enumerate(D['mix']):
            a=exp(-(i-z)**2*3.55)
            x=mix([59,277,153,84,222,313,97][i],52,a)
            word(m,x,350+i*198,142+29*a,1017-x,blend('E1D8FF',LI,ease(a)),t+.62-i*.092,int(a>.6))
        footer(W)
    else:
        platen(9,('110F14','C10886','6946E7'),qshift=1.4)
        tag(4,W)
        for i,m in enumerate(D['statement']):
            word(m,1017 if i==2 else 55,[480,794,1065,1338][i],[80,251,220,256][i],949,W,t-8.7-i*.62,i%2,i==2)

def quotes(t):
    if t<12:
        def mark():
            typeface('“',524,743+49*sin(cue[0]),900,W,1050,0,1,0,.005,-.03)
        platen(0,('FFBFEA','FF0AA9','FF572C'),mark,qshift=-.7)
        tag(5)
        word('On',49,366,200,395)
        word('repeat',1011,601,252,810,right=True,italic=1)
        z=sum(ease((t-i*2+.26)/.64) for i in range(1,6))
        for j,m in enumerate(D['refrains']):
            a=exp(-(z-j)**2*2.4)
            y=950+145*j+max(-1,min(1,j-z))*20
            word('%02d'%(j+1),61,y,35+8*a,57)
            word(m,156,y,71+54*a,858,bold=int(a>.5))
    else:
        bg('B3FF00')
        tag(5)
        for i,m in enumerate(D['aside']):
            word(m,1014 if i==1 else 53,597+i*309,267,931,K,t-11.75-i*.49,int(i==2),i==1)
        footer()

def talent(t):
    z=ease((t-.83)/4.38)
    def parts():
        shape(t,540,812,382+49*(1-z),W,6,0,z,rot=-.9*(1-z),spin=1.03*(1-z),apart=(1-z)*1.83,w=53+80*(1-z),chaos=.59*(1-z))
    platen(3,('FBFAF7','111113','8E5EFF'),parts,adj=(1-z)*.88)
    tag(6)
    for i,m in enumerate(D['transformation']):
        word(m,58,1400+i*175,[143,151,47][i],961,K,t+.2-[0,4.9,5.65][i],int(i==1))

def selfcard(t):
    q,b,h,_=cue
    z=ease((t-.12)/2.9)-ease((t-12.44)/3.47)
    def flower():
        shape(t,651+109*cos(q*.51),895,500+77*b,W,0,7,z,rot=q*.183,spin=.31*sin(.44*q)*z,w=119+44*h)
    platen(1,('101010','6636FE','1F4AAD'),flower)
    tag(7,LI)
    for i,m in enumerate(D['identity'][:5]):
        word(m,1013 if i in (2,4) else 54,[309,509,752,1211,1460][i],[145,218,230,182,239][i],932,W,t+.32-.35*i,int(i==4),i in (2,4),int(i==1))
    if t>=4:word(D['identity'][4+int(t/4)],58,1768,59,955,LI,t%4+.19)

def eyes(t):
    j=int(t/6)
    u=t%6
    if j==0:platen(8,('161519','2ED9C4','EE1560'),adj=1.48)
    elif j==1:platen(7,('D5BEFF','FF78D9','7388FE'),qshift=.4)
    else:bg('141316')
    co=[W,K,LI][j]
    tag(8,co)
    for i,m in enumerate(D['reflection'][j]):
        word(m,57,[333,592,865][i] if j<2 else 748+286*i,[78,241,246][i] if j<2 else 263,961,co,u+.23-i*.56,i%2)

def wish(t):
    q,b,h,_=cue
    def mask():
        shape(t,737,841,522+69*b,W,1,5,ease(t/10),rot=q*.39,spin=.31,w=136+h*24)
    platen(0,('FFC9F1','FF19B9','FF5375'),mask)
    tag(9)
    year=str(int(D['year'])+1)
    typeface(year[:2],48,479,493,K,827,-1,0,0,.006,-.054)
    typeface(year[2:],1018,982,489,K,811,1,0,0,.006,-.054)
    for j,m in enumerate(D['next']):
        word(m,59,1437+124*j,72,945,K,t-.66-j*2.56,int(j==2))

def end(t):
    def mask():
        z=ease((t+.7)/5.8)
        shape(t,540,920,508+37*cue[1],W,1,0,z,rot=.38*(1-z),spin=.26*(1-z),w=101)
    platen(5,(LA,LI,'ACFD11'),mask,0,2.16)
    shape(0,106,134,51,K,w=6)
    word(D['brand'],176,135,59,796,bold=1)
    footer()
    c.select_font_face(face_for(''.join(D['closing'])),0,1)
    c.set_font_size(160)
    longest=max(c.text_extents(m).x_advance for m in D['closing'])
    c.set_font_size(160*min(1,958/longest))
    for i,m in enumerate(D['closing']):
        with tf(52,870+i*182):
            rect(-21,-99,1050,194)
            c.clip()
            box=c.text_extents(m)
            c.move_to(0,-box.y_bearing-box.height*.5+194*(1-fast((t+.19-.67*i)/.92)))
            c.text_path(m)
            fill(K)

scenes = [(0, intro), (8, theme), (16, keywords), (28, identity), (48, questions), (72, dna), (88, quotes), (104, talent), (116, selfcard), (132, eyes), (148, wish), (160, end)]

def draw(n, grain=1):
    global cue
    cue = cues[int(n)]
    beat = n / 14
    j = max((i for i, (b, m) in enumerate(scenes) if beat >= b))
    b, fn = scenes[j]
    c.save()
    fn(beat - b)
    c.restore()
    for cut, direction, baseco, inkco in [(28, 1, K, W), (72, -1, W, K), (104, 1, K, W), (116, -1, K, LI), (160, 1, LI, K)]:
        d = beat - cut
        if -0.84 < d < 0.63:
            p = ease((d + 0.84) / 0.84) if d < 0 else 1 - ease(d / 0.63)
            with tf(540, 960, 0.15 * direction):
                rect(-775, -1100 if d < 0 else 1100 - 2200 * p, 1550, 2200 * p)
                c.clip()
                bg(baseco)
                shape(0, 56, 0, 1145 + 295 * d, inkco, 0, rot=direction * (0.46 + 0.49 * d), spin=0.05 * d, w=222 + 45 * d)
    if grain:
        lib.grain(ptr(sf), 1)
        sf.mark_dirty()
