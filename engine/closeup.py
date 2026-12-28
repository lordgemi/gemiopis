"""Dramatic close-up faces for the big reactions. Hair, glasses, headset and clothes come straight from draw.py,
so everyone stays the same person; this file adds the acting, the light and the detail."""
import math, random
import cairocffi as cairo
import draw as D
from draw import SPEC, HAIR, INK, rgb, mix, ell, rr
W, H = 1080, 1920
BG = {"migs": ("#7FF0DF", "#0E7C78", "#04292F"), "bea": ("#FFD0BE", "#E0414A", "#4A0A22"), "dan": ("#F6C9A0", "#9A3C4B", "#2B0A18"),
      "rico": ("#BFE0FF", "#2F5DA8", "#0B1740"), "jopay": ("#FFF0A8", "#F0A020", "#6B2A08")}

def src(c, h, a=1.):
    r = rgb(h) if isinstance(h, str) else h; c.set_source_rgba(*r, a)
def sm(c, P, close=True):
    """smooth curve; a third value makes that point a sharp corner"""
    n = len(P); q = lambda i: P[i % n] if close else P[max(0, min(n-1, i))]
    c.move_to(*P[0][:2])
    for i in range(n if close else n-1):
        a, b, d, e = q(i-1), q(i), q(i+1), q(i+2)
        k1 = b[:2] if len(b) > 2 else (b[0]+(d[0]-a[0])/6, b[1]+(d[1]-a[1])/6)
        k2 = d[:2] if len(d) > 2 else (d[0]-(e[0]-b[0])/6, d[1]-(e[1]-b[1])/6)
        c.curve_to(*k1, *k2, *d[:2])
    if close: c.close_path()
def shape(c, P, col, a=1., lw=0):
    sm(c, P); src(c, col, a)
    if lw: c.fill_preserve(); src(c, INK); c.set_line_width(lw); c.stroke()
    else: c.fill()
def taper(c, P, w, col=INK, a=1.):
    """ink line, thick in the middle, thin at the ends"""
    Q = []
    for i in range(len(P)-1):
        p0, p1, p2, p3 = P[max(0, i-1)], P[i], P[i+1], P[min(len(P)-1, i+2)]
        for j in range(8):
            t = j/8; Q.append(tuple(.5*(2*p1[z]+(p2[z]-p0[z])*t+(2*p0[z]-5*p1[z]+4*p2[z]-p3[z])*t*t+(3*p1[z]-p0[z]-3*p2[z]+p3[z])*t**3) for z in (0, 1)))
    Q.append(P[-1][:2]); L, R, n = [], [], len(Q)
    for i, p in enumerate(Q):
        u, v = Q[max(0, i-1)], Q[min(n-1, i+1)]; d = math.hypot(v[0]-u[0], v[1]-u[1]) or 1
        k = w*math.sin(math.pi*(i+.3)/(n-.4))**.7/2; nx, ny = -(v[1]-u[1])/d, (v[0]-u[0])/d
        L.append((p[0]+nx*k, p[1]+ny*k)); R.append((p[0]-nx*k, p[1]-ny*k))
    D.poly(c, *(L+R[::-1])); src(c, col, a); c.fill()
def glow(c, x, y, r, col, a, sy=1.):
    c.save(); c.translate(x, y); c.scale(1, sy); g = cairo.RadialGradient(0, 0, 0, 0, 0, r); q = rgb(col) if isinstance(col, str) else col
    g.add_color_stop_rgba(0, *q, a); g.add_color_stop_rgba(.5, *q, a*.45); g.add_color_stop_rgba(1, *q, 0); c.set_source(g); c.rectangle(-r, -r, 2*r, 2*r); c.fill(); c.restore()
def dots(c, x0, y0, x1, y1, col, a, step=8.5, big=3.2):
    """printed-comic dots, growing towards the right (the shadow side)"""
    src(c, col, a); j = 0; y = y0
    while y < y1:
        x = x0+(step/2 if j % 2 else 0)
        while x < x1: c.new_sub_path(); c.arc(x, y, big*(x-x0)/(x1-x0), 0, 7); x += step
        y += step*.86; j += 1
    c.fill()

class thin:
    """draw.py's parts with a finer outline, because the camera is much closer"""
    def __enter__(s):
        s.f, s.s = D.fill, D.stroke
        D.fill = lambda c, col, lw=7: s.f(c, col, lw*.62)
        D.stroke = lambda c, lw=7, col=INK: s.s(c, lw*.62 if col == INK and lw < 9 else lw, col)
    def __exit__(s, *a): D.fill, D.stroke = s.f, s.s
def part(c, draw, light):
    """draw a part, then paint light only where that part is"""
    c.push_group()
    with thin(): draw()
    c.set_operator(cairo.OPERATOR_ATOP); light(); c.set_operator(cairo.OPERATOR_OVER); c.pop_group_to_source(); c.paint()

def burst(c, k, seed):
    a, b, d = M["bg"] or BG[k]; cx, cy = 540, 900; g = cairo.RadialGradient(cx, cy, 120, cx, cy, 1150)
    g.add_color_stop_rgb(0, *rgb(a)); g.add_color_stop_rgb(.52, *rgb(b)); g.add_color_stop_rgb(1, *rgb(d)); c.set_source(g); c.paint(); R = random.Random(seed)
    for i in range(210):
        q = R.random()*math.tau; r = R.uniform(470, 880); w = R.uniform(.002, .013); src(c, d if i % 3 else "#ffffff", .8 if i % 3 else .75)
        D.poly(c, (cx+r*math.cos(q), cy+r*1.25*math.sin(q)), (cx+1500*math.cos(q-w), cy+1500*math.sin(q-w)), (cx+1500*math.cos(q+w), cy+1500*math.sin(q+w))); c.fill()

FACE = {  # drop = how far the jaw falls, eye = size, ex/ey = place, mouth = y, half width, half height
 "migs":  dict(drop=52, eye=36, ex=51, ey=-12, mouth=(132, 40, 52), z=3.25, y=900, tilt=-.05),
 "bea":   dict(drop=44, eye=37, ex=51, ey=-6, mouth=(122, 33, 43), z=3.3, y=880, tilt=.06),
 "rico":  dict(drop=46, eye=36, ex=52, ey=-10, mouth=(126, 54, 46), z=2.95, y=960, tilt=.05),
 "dan":   dict(drop=44, eye=37, ex=60, ey=-16, mouth=(128, 42, 34), z=2.75, y=900, tilt=-.04),
 "jopay": dict(drop=36, eye=43, ex=59, ey=2, mouth=(110, 31, 38), z=3.0, y=960, tilt=.05),
}
MOOD = {  # drop = jaw, eye = size, lid = how far the upper lid is down, low = lower lid up, pup = pupil size, look = where to, red = tiny veins, brow = (inner, outer, lift) left and right
 "shocked": dict(drop=1., eye=1., lid=0, low=0, pup=.34, look=(0, 0), red=11, brow=((1, 7, 0), (1, 7, -7)), bg=None),
 "ako":     dict(drop=.45, eye=.92, lid=0, low=0, pup=.44, look=(0, 0), red=3, brow=((10, 2, 14), (-8, 6, -14)), bg=None),
 "dead":    dict(drop=0, eye=.84, lid=.50, low=.12, pup=.40, look=(0, .22), red=8, brow=((-3, 7, 12), (-3, 7, 12)), bg=("#C9D2DE", "#59667E", "#171C2E")),
 "fake":    dict(drop=.12, eye=.90, lid=.06, low=.24, pup=.30, look=(0, 0), red=9, brow=((-12, 10, -4), (-12, 10, -9)), bg=("#FFF3C4", "#E8A63A", "#7A3312")),
 "cry":     dict(drop=.42, eye=.94, lid=.10, low=.14, pup=.60, look=(0, -.12), red=6, brow=((-17, 12, 2), (-17, 12, 2)), bg=("#BFE3FF", "#3B63B5", "#0E1A4A")),
 "rage":    dict(drop=.62, eye=.92, lid=.20, low=.18, pup=.26, look=(0, .05), red=12, brow=((21, -10, 13), (21, -10, 13)), bg=("#FFE27A", "#EE4A1E", "#4A0610")),
 "side":    dict(drop=0, eye=.86, lid=.42, low=.16, pup=.46, look=(.98, 0), red=0, brow=((8, 1, 13), (-6, 6, -9)), bg=None),
 "smug":    dict(drop=0, eye=.86, lid=.40, low=.28, pup=.50, look=(-.25, .05), red=0, brow=((4, 6, 9), (-4, 9, -10)), bg=("#FFD9F0", "#B357C9", "#3A1160")),
}
M = dict(MOOD["shocked"]); NOW = ["shocked"]
def fall(k): return FACE[k]["drop"]*M["drop"]
def jaw(k):
    s = SPEC[k]; w, h, j, d = s["hw"], s["hh"], s["jaw"], fall(k)
    R = [(w*.62, -h*.72), (w*.97, -h*.35), (w, -h*.02), (w*.985, h*.3), (w*(.55+.4*j), h*.62+d*.35), (w*(.30+.42*j), h*.88+d*.75), (w*.3*j+8, h*.99+d)]
    return [(0, -h*.84)]+R+[(0, h*1.01+d)]+[(-x, y) for x, y in R[::-1]]

def mouthbox(k):
    y, w, h = FACE[k]["mouth"]; rest = {"dan": 98, "jopay": 74, "migs": 88, "bea": 82, "rico": 84}[k]; q = NOW[0]
    return {"shocked": (y, w, h), "ako": (rest+(y-rest)*.55, w*.80, h*.62), "cry": (rest+(y-rest)*.5, w*1.12, h*.60), "rage": (rest+(y-rest)*.62, w*1.22, h*.66),
            "fake": (rest+2, w*1.34, h*.46)}.get(q, (rest, w*.9, 12))
def skin(c, k):
    s, f = SPEC[k], FACE[k]; sk = rgb(s["skin"]); w, h = s["hw"], s["hh"]; P = jaw(k); bot = h+fall(k)
    sh, dk, hi = mix(sk, rgb("#8E3A4E"), .36), mix(sk, rgb("#4A1B35"), .62), mix(sk, (1, .95, .84), .55); L = (.13, .10, .17)
    for q in (-1, 1):   # ears
        def ear(): ell(c, q*(w+5), 6, 24, 35); D.fill(c, s["skin"])
        def el(): (glow(c, q*(w+5), 14, 40, sh, .9) if q < 0 else (src(c, sh, .8), c.paint())); taper(c, [(q*(w+4), -18), (q*(w+18), -10), (q*(w+15), 16), (q*(w+6), 26)], 5, dk, .9)
        part(c, ear, el)
    sm(c, P); src(c, sk); c.fill(); c.save(); sm(c, P); c.clip()
    glow(c, -w*.45, -h*.1, w*1.3, hi, .55, 1.3); glow(c, w*1.0, h*.2, w*1.15, sh, .95, 1.7); glow(c, 0, bot, w*.9, sh, .6, .55)
    shape(c, [(w*1.1, -h), (w*.78, -h*.5), (w*.70, -h*.05), (w*.83, h*.18), (w*.60, h*.5), (w*.50, bot*.8), (w*.18, bot*.97), (0, bot+20), (w*1.2, bot+20)], sh, .92)
    c.save(); sm(c, [(w*.86, -h), (w*.55, -h*.45), (w*.5, 0), (w*.62, h*.2), (w*.4, h*.5), (w*.3, bot*.86), (0, bot+20), (w*1.2, bot+20)]); c.clip(); dots(c, w*.25, -h, w*1.05, bot+10, dk, .2); c.restore()
    hot = {"rage": .95, "cry": .7, "dead": .0, "smug": .55}.get(NOW[0], .34)
    for q in (-1, 1): glow(c, q*w*.56, h*.32, w*(.5 if NOW[0] == "rage" else .34), "#F0463C", hot, .7)
    if NOW[0] == "rage": glow(c, 0, -h*.45, w*1.2, "#E8281E", .55, .7)
    if NOW[0] == "dead": src(c, "#7F90B4", .26); c.paint()
    # cool light from behind
    c.save(); c.rectangle(w*.45, -h*.2, w, bot); c.clip(); sm(c, P); src(c, "#BDF3FF", .85); c.set_line_width(13); c.stroke(); c.restore()
    # hollow cheeks and stretched skin
    y, mw, mh = mouthbox(k)
    for q in (-1, 1):
        taper(c, [(q*(mw*.55+8), y-mh-22), (q*(mw+15), y-mh*.55), (q*(mw+21), y+mh*.3), (q*(mw+11), y+mh*.8)], 5, dk, .85)
        taper(c, [(q*w*.80, h*.30), (q*w*.66, h*.46), (q*w*.61, h*.68)], 4, dk, .6)
    c.restore(); sm(c, P); src(c, L); c.set_line_width(5.2); c.stroke()
    # nose
    ny = {"jopay": 40, "dan": 40, "bea": 40}.get(k, 44); nw = {"dan": 25, "bea": 13, "jopay": 16}.get(k, 18)
    shape(c, [(5, ny-44, 1), (nw*.95, ny-8), (nw+4, ny+4), (nw*.4, ny+11), (2, ny+4)], sh, .95); glow(c, -3, ny-10, 15, hi, .95, 1.6)
    taper(c, [(-nw, ny-2), (-nw-1, ny+6), (-nw*.5, ny+9), (0, ny+13), (nw*.5, ny+9), (nw+1, ny+6), (nw, ny-2)], 5, dk)
    for q in (-1, 1): ell(c, q*nw*.5, ny+6, 4.2, 2.6); src(c, L); c.fill()
    return sh, dk, hi

def eye(c, k, q, dk, t):
    f = FACE[k]; m = NOW[0]; x, y, r = q*f["ex"], f["ey"], f["eye"]*M["eye"]*(.80 if k == "dan" and m not in SLID else 1); sk = rgb(SPEC[k]["skin"])
    if m == "shocked": r *= 1.08 if (k == "migs" and q == 1) or (k == "rico" and q == -1) else 1.
    lid, low = M["lid"], M["low"]
    if m == "fake" and q == 1: lid += .42*max(0, math.sin(t*23))*(math.sin(t*5) > -.3)      # the eye that gives it away
    if m == "ako" and q == -1: lid += .14
    ry = r*1.14
    if k == "migs" or m == "dead": shape(c, [(x-r-4, y+ry*.45), (x, y+ry*.9), (x+r+4, y+ry*.45), (x+r*.8, y+ry+15), (x, y+ry+(25 if k == "migs" else 17)), (x-r*.8, y+ry+15)], "#6D3A66", .55 if k == "migs" else .38)
    glow(c, x, y, r*1.55, dk, .55, 1.1)
    c.save(); ell(c, x, y, r, ry); src(c, "#FFFDF8"); c.fill_preserve(); c.clip(); glow(c, x, y-ry*1.15, r*1.35, "#6B6FA0", .75, .75); glow(c, x, y+ry*1.2, r*1.0, "#F2A0A0", .6, .6)
    if m in ("cry", "rage"): src(c, "#F29A9A", .20); c.paint()
    R = random.Random(q*7+len(k))
    for i in range(M["red"]):   # tiny red veins
        a = R.random()*math.tau; p = [(x+math.cos(a+R.uniform(-.13, .13))*r*v, y+math.sin(a+R.uniform(-.13, .13))*ry*v) for v in (1.02, .86, .72, .62)]; taper(c, p, 2.1, "#D8324A", .75)
    lx, ly = M["look"]; ir = r*M["pup"]; jx = math.sin(t*41)*.8 if m in ("shocked", "rage", "fake") else 0
    if m == "side": lx *= smooth(t/.22)
    ix, iy = x-(q*r*.13 if m in ("shocked", "rage") else 0)+lx*(r-ir)*.92+jx, y+1+ly*ry
    g = cairo.RadialGradient(ix, iy+ir*.3, 1, ix, iy, ir); g.add_color_stop_rgb(0, *rgb("#C07A44" if m != "dead" else "#6A5A5A")); g.add_color_stop_rgb(1, *rgb("#3A1A14" if m != "dead" else "#322A30")); c.arc(ix, iy, ir, 0, 7); c.set_source(g); c.fill_preserve(); src(c, INK); c.set_line_width(2.6); c.stroke()
    c.arc(ix, iy, ir*(.36 if m != "cry" else .5), 0, 7); src(c, "#080408"); c.fill()
    if m != "dead":
        c.arc(ix-ir*.4, iy-ir*.45, ir*(.3 if m != "cry" else .34), 0, 7); src(c, "#ffffff"); c.fill()
    if m == "cry":
        c.arc(ix+ir*.42, iy+ir*.35, ir*.2, 0, 7); src(c, "#ffffff"); c.fill(); w = y+ry*(.62+.05*math.sin(t*9+q)); shape(c, [(x-r*1.1, w), (x-r*.4, w-5), (x+r*.4, w+3), (x+r*1.1, w-2), (x+r*1.1, y+ry*1.2, 1), (x-r*1.1, y+ry*1.2, 1)], "#A9E4FF", .85)
    # lids
    tilt = {"rage": 13, "cry": 9, "side": 0}.get(m, 0)*q; yl = y-ry+2*ry*lid; yb = y+ry-2*ry*low
    if lid > .02:
        L = [(x-r-3, yl+tilt*-1+(5 if m not in ("rage",) else 0)), (x, yl-(3 if m != "rage" else 0)), (x+r+3, yl+tilt*1*1+(5 if m not in ("rage",) else 0))]
        if m == "rage": L = [(x-r-3, yl-q*-1*0+(-tilt)), (x, yl), (x+r+3, yl+tilt)][::1]; L = [(px, yl+(py-yl)*-1) for px, py in L]
        D.poly(c, *([(x-r-8, y-ry-8)]+[(px, py+9) for px, py in L]+[(x+r+8, y-ry-8)])); src(c, dk, .45); c.fill()
        D.poly(c, *([(x-r-8, y-ry-8)]+L+[(x+r+8, y-ry-8)])); src(c, mix(sk, rgb("#8E3A4E"), .20 if m != "dead" else .34)); c.fill(); lidline = L
    if low > .02:
        B = [(x-r-3, yb+4), (x, yb-7), (x+r+3, yb+4)]; sm(c, B, False); c.line_to(x+r+8, y+ry+8); c.line_to(x-r-8, y+ry+8); c.close_path(); src(c, mix(sk, rgb("#8E3A4E"), .14)); c.fill()
    c.restore()
    if lid > .02: taper(c, [(lidline[0][0]-3, lidline[0][1]+2), lidline[1], (lidline[2][0]+3, lidline[2][1]+2)], 11, INK)
    if low > .02: taper(c, [(x-r+2, yb+3), (x, yb-6), (x+r-2, yb+3)], 5.5, INK)
    yt = y-ry; top = [(x+r*1.03*math.cos(a), y+ry*1.03*math.sin(a)) for a in [math.pi*(1.0+i/8) for i in range(9)]]; lw = [(x+r*1.02*math.cos(a), y+ry*1.02*math.sin(a)) for a in [math.pi*i/8 for i in range(9)]]
    if lid < .3: taper(c, [(top[0][0]-2, y+7)]+top+[(top[-1][0]+2, y+7)], 9 if k in ("bea", "jopay") else 7.5)
    else: taper(c, top, 3.6, dk, .9)
    if low < .1: taper(c, [(lw[0][0], y-3)]+lw+[(lw[-1][0], y-3)], 4.6)
    else: taper(c, lw, 3.4, dk, .8)
    if lid < .3: taper(c, [(x-r*.85, y-ry-5), (x, y-ry-13), (x+r*.85, y-ry-5)], 3.6, dk)
    taper(c, [(x-r*.7, y+ry+8), (x, y+ry+14), (x+r*.7, y+ry+8)], 3.2, dk, .8)
    if k in ("bea", "jopay"):
        e = -.18 if lid < .3 else .02-(lid-.5)*1.2
        for a, l in ((e, 18), (e-.30 if lid < .3 else e-.12, 20), (e-.62 if lid < .3 else e-.26, 17)): px, py = x+q*r*math.cos(a), y+ry*math.sin(a); taper(c, [(px-q*3, py+3), (px+q*l*.6, py-l*.3), (px+q*l*1.05, py-l*.95)], 6)
    if m == "smug": taper(c, [(x+q*(r+4), y+6), (x+q*(r+14), y+2)], 4, dk)

SLID = ("shocked", "cry", "rage", "ako")
def smooth(x): x = max(0., min(1., x)); return x*x*(3-2*x)
def brows(c, k):
    f = FACE[k]; col = {"dan": "#4d4852", "bea": "#3E2019"}.get(k, HAIR[k]); th = {"dan": 17, "rico": 15, "migs": 13}.get(k, 9)
    for i, q in enumerate((-1, 1)):
        a, b, up = M["brow"][i]; e = f["eye"]*M["eye"]*(.86 if k == "dan" and NOW[0] not in SLID else 1); x, y = q*f["ex"], f["ey"]-e*1.14-{"dan": 26, "jopay": 17}.get(k, 21)+up+(2*e*M["lid"]*.35 if NOW[0] in ("rage",) else 0)
        P = [(x-q*31, y+a), (x-q*8, y-12+a*.55), (x+q*14, y-10+b*.4), (x+q*35, y+b)]; taper(c, P, th+3, INK); taper(c, P, th-2, col)
    if NOW[0] == "rage":
        dk = mix(rgb(SPEC[k]["skin"]), rgb("#4A1B35"), .62)
        for q in (-1, 1): taper(c, [(q*7, f["ey"]-46), (q*10, f["ey"]-32), (q*7, f["ey"]-18)], 5, dk)

def mouth(c, k, sh, dk, t=0.):
    y, w, h = mouthbox(k); m = NOW[0]; P = [(-w*.62, y-h*.93), (0, y-h), (w*.62, y-h*.93), (w, y-h*.35), (w*.93, y+h*.45), (w*.5, y+h*.95), (0, y+h), (-w*.5, y+h*.95), (-w*.93, y+h*.45), (-w, y-h*.35)]
    if k == "dan":
        def g(): sm(c, [(-58, y-20), (-62, y+22), (-46, y+56), (0, y+74), (46, y+56), (62, y+22), (58, y-20)]); D.fill(c, "#6B6570")
        def gl():
            glow(c, 50, y+30, 60, "#2A2436", .75)
            for i in range(-6, 7): taper(c, [(i*8, y+26), (i*8.6, y+46), (i*7, y+66)], 3, "#A8A3B0" if i < 1 else "#453F4E", .9)
        part(c, g, gl)
    if m == "ako": P = [(-w*.5, y-h*.95), (w*.2, y-h*1.1), (w*.85, y-h*1.0), (w*1.15, y-h*.2), (w*.75, y+h*.7), (0, y+h), (-w*.6, y+h*.7), (-w*.9, y-h*.1)]
    if m == "cry": z = math.sin(t*38)*2.2; P = [(-w*.45, y-h*.75), (0, y-h*.95+z), (w*.45, y-h*.75), (w*.95, y+h*.15), (w*1.12, y+h*.95, 1), (w*.6, y+h*.62-z), (0, y+h*.80+z), (-w*.6, y+h*.62-z), (-w*1.12, y+h*.95, 1), (-w*.95, y+h*.15)]
    if m == "rage": P = [(-w*.55, y-h*.7), (0, y-h*.55), (w*.55, y-h*.7), (w*1.02, y-h*.55, 1), (w*1.05, y+h*.35), (w*.8, y+h*.95, 1), (0, y+h*.8), (-w*.8, y+h*.95, 1), (-w*1.05, y+h*.35), (-w*1.02, y-h*.55, 1)]
    if m == "fake": P = [(-w*1.05, y-h*1.0, 1), (-w*.5, y-h*.42), (0, y-h*.30), (w*.5, y-h*.42), (w*1.05, y-h*1.0, 1), (w*.86, y+h*.35), (w*.42, y+h*.9), (0, y+h), (-w*.42, y+h*.9), (-w*.86, y+h*.35)]
    lip = "#C22F47" if k == "bea" else mix(rgb(SPEC[k]["skin"]), rgb("#8E2A3A"), .5)
    if m in ("shocked", "ako", "cry"):
        lip = "#C22F47" if k == "bea" else mix(rgb(SPEC[k]["skin"]), rgb("#8E2A3A"), .5); sm(c, P); src(c, INK); c.set_line_width(21 if k == "bea" else 15); c.stroke(); sm(c, P); src(c, lip); c.set_line_width(14 if k == "bea" else 8); c.stroke()
        c.save(); sm(c, P); c.clip(); g = cairo.LinearGradient(0, y-h, 0, y+h); g.add_color_stop_rgb(0, *rgb("#25040F")); g.add_color_stop_rgb(1, *rgb("#7A1830")); c.set_source(g); c.paint()
        shape(c, [(-w*.78, y+h*1.2), (-w*.66, y+h*.5), (-w*.2, y+h*.34), (0, y+h*.42), (w*.2, y+h*.34), (w*.66, y+h*.5), (w*.78, y+h*1.2)], "#E2637A"); glow(c, -w*.3, y+h*.58, w*.42, "#FFC2C6", .8, .5); taper(c, [(0, y+h*.44), (2, y+h*.7), (0, y+h)], 4, "#A83250")
        taper(c, [(-5, y-h*.32), (-7, y-h*.1), (0, y+h*.08), (7, y-h*.1), (5, y-h*.32)], 6, "#B23A55")   # the dangly bit
        shape(c, [(-w*1.1, y-h*1.2, 1), (w*1.1, y-h*1.2, 1), (w*.85, y-h*.62), (0, y-h*.56), (-w*.85, y-h*.62)], "#FFFDF4"); shape(c, [(w*.15, y-h*1.2), (w*1.1, y-h*1.2), (w*.9, y-h*.62), (w*.2, y-h*.56)], "#C9C6DA", .7)
        for i in (-2, -1, 0, 1, 2): taper(c, [(i*w*.31, y-h*1.05), (i*w*.30, y-h*.6)], 2.4, "#8D86A0")
        shape(c, [(-w*.7, y+h*1.2, 1), (w*.7, y+h*1.2, 1), (w*.52, y+h*.86), (0, y+h*.82), (-w*.52, y+h*.86)], "#F1ECE4"); c.restore()
        if k == "bea": taper(c, [(-w*.45, y+h+6), (-w*.1, y+h+8), (w*.12, y+h+7)], 4.5, "#FFB3B8")
    elif m in ("rage", "fake"):   # all the teeth
        sm(c, P); src(c, INK); c.set_line_width(19 if k == "bea" else 13); c.stroke(); sm(c, P); src(c, lip); c.set_line_width(12 if k == "bea" else 6); c.stroke()
        c.save(); sm(c, P); c.clip(); src(c, "#FFFDF4"); c.paint(); c.rectangle(w*.25, y-h*2, w*2, h*4); src(c, "#C9C6DA", .7); c.fill(); mid = (lambda x: y+h*.10) if m == "rage" else (lambda x: y+h*.34-(x/w)**2*h*.62)
        taper(c, [(-w*1.15, mid(-w*1.15)), (-w*.5, mid(-w*.5)), (0, mid(0)), (w*.5, mid(w*.5)), (w*1.15, mid(w*1.15))], 5, "#4A2A3A")
        for i in range(-4, 5): x = i*w*.235; taper(c, [(x*1.02, y-h*1.2), (x, mid(x)), (x*.96, y+h*1.15)], 3, "#8D86A0")
        glow(c, 0, y-h, w, "#7A1830", .35, .3); c.restore()
        if m == "rage": taper(c, [(-w*.5, y+h+9), (0, y+h+5), (w*.5, y+h+9)], 4.5, dk)
        else: [taper(c, [(q*(w*1.05+3), y-h*1.0-9), (q*(w*1.05+11), y-h*.75), (q*(w*1.05+8), y-h*.35)], 5, dk) for q in (-1, 1)]
    else:
        L = {"dead": [(-w*.85, y+3), (-w*.3, y), (w*.3, y+1), (w*.9, y+4)], "side": [(-w*.7, y+3), (-w*.1, y+5), (w*.4, y+1), (w*.95, y-7)], "smug": [(-w*.75, y+2), (-w*.2, y+12), (w*.5, y+5), (w*1.15, y-17)]}[m]
        if k in ("bea", "jopay") or m != "dead": shape(c, [(L[0][0]+4, L[0][1]), (L[1][0], L[1][1]+(13 if k == "bea" else 9)), (L[2][0], L[2][1]+(14 if k == "bea" else 9)), (L[3][0]-6, L[3][1]+3), (L[2][0], L[2][1]-(8 if k == "bea" else 3)), (L[1][0], L[1][1]-(8 if k == "bea" else 3))], lip, .95 if k == "bea" else .55)
        taper(c, [(L[0][0]-3, L[0][1]+1)]+L+[(L[3][0]+3, L[3][1]-1)], 8.5, INK); taper(c, [(-14, y+22), (0, y+25), (14, y+22)], 4, dk, .8)
        if m == "smug": taper(c, [(L[3][0]+1, L[3][1]-9), (L[3][0]+9, L[3][1]), (L[3][0]+5, L[3][1]+10)], 5, dk)
        if m == "dead":   # a little drool
            z = min(1, t/1.1); shape(c, [(w*.72, y+4), (w*.86, y+4), (w*.88, y+10+z*22), (w*.80, y+18+z*28), (w*.70, y+10+z*22)], "#BFE9FF", .95, 2.6)
    if k == "dan":
        def mo():
            c.move_to(0, 50); c.curve_to(-34, 40, -88, 52, -106, 26); c.curve_to(-104, 88, -50, 92, 0, 78); c.curve_to(50, 92, 104, 88, 106, 26); c.curve_to(88, 52, 34, 40, 0, 50); c.close_path(); D.fill(c, "#6B6570")
        def ml():
            glow(c, 70, 74, 60, "#2A2436", .7)
            for q in (-1, 1):
                for i in range(7): taper(c, [(q*(6+i*9), 54+i*.6), (q*(20+i*11), 68-i), (q*(40+i*10), 74-i*3.4)], 2.8, "#B5B0BD" if q < 0 else "#48424F", .9)
        part(c, mo, ml)

def hairlight(c, k):
    """strands, shine and a cool edge, kept inside the same hair shape as always"""
    hl = {"migs": "#5A5689", "bea": "#B4654A", "rico": "#8A5A48", "jopay": "#8B5A3A", "dan": "#A8A3B0"}[k]; lo = {"migs": "#0E0B16", "bea": "#27110F", "rico": "#120908", "jopay": "#170D09", "dan": "#3A3542"}[k]
    glow(c, 130, -60, 170, lo, .85, 1.3)
    if k == "migs":
        for P in ([(-104, -100), (-86, -138), (-60, -146), (-76, -104)], [(-50, -140), (-44, -176), (-34, -140), (-40, -98)], [(20, -140), (34, -186), (46, -142), (34, -92)], [(70, -138), (94, -158), (92, -122), (78, -92)]): shape(c, P, hl, .9)
        for a, b, d in (((-58, -146), (-66, -110), (-62, -62)), ((-8, -158), (0, -116), (4, -66)), ((50, -156), (52, -112), (62, -68)), ((-112, -110), (-108, -76), (-116, -36)), ((106, -124), (104, -80), (116, -34)), ((-30, -130), (-28, -108), (-34, -100))): taper(c, [a, b, d], 5, lo)
    if k == "bea":
        shape(c, [(-108, -48), (-84, -104), (-20, -136), (34, -138), (-24, -112), (-78, -62)], hl, .9); shape(c, [(70, -118), (100, -84), (114, -40), (92, -78)], hl, .6)
        for a, b, d in (((40, -112), (-30, -88), (-104, -22)), ((44, -122), (-40, -112), (-116, -34)), ((52, -112), (92, -78), (114, -10)), ((24, -96), (-30, -68), (-92, -18)), ((-10, -146), (-80, -112), (-122, -20))): taper(c, [a, b, d], 4.5, lo)
    if k == "rico":
        for i in range(7): taper(c, [(-78+i*4, -170+i*9), (10+i*6, -226+i*13), (122-i*1, -176+i*12)], 5.5 if i % 2 else 9, hl if i % 2 == 0 else lo, .85)
        for i in range(5): taper(c, [(-122+i*9, -34-i*9), (-114+i*10, -84-i*4), (-92+i*12, -104)], 4, lo); taper(c, [(122-i*8, -34-i*9), (112-i*10, -80-i*5), (88-i*8, -106)], 4, lo)
    if k == "jopay":
        for x, y, r in ((-104, -62, 34), (-66, -92, 38), (-20, -104, 40), (28, -104, 40), (72, -90, 38), (106, -60, 33)):
            for z, col, w in ((.72, hl, 7), (.42, lo, 5)): taper(c, [(x+r*z*math.cos(a), y+r*z*math.sin(a)) for a in (2.9, 3.7, 4.5, 5.3)], w, col, .95 if x < 60 else .6)
    if k == "dan":
        for q in (-1, 1):
            for i in range(6): taper(c, [(q*(122+i*7), -100+i*13), (q*(134+i*6), -58+i*10), (q*(134+i*4), 16)], 4, hl if (q < 0) == (i % 2 == 0) else lo, .9)
    c.save(); c.rectangle(70, -300, 200, 400); c.clip(); glow(c, 190, -90, 90, "#BDF3FF", .55, 1.6); c.restore()

def drop(c, x, y, r, a=.0):
    c.save(); c.translate(x, y); c.rotate(a); sm(c, [(0, -r*1.9, 1), (r*.8, -r*.2), (r*.72, r*.72), (0, r), (-r*.72, r*.72), (-r*.8, -r*.2)]); src(c, "#9FE2FF"); c.fill_preserve(); src(c, INK); c.set_line_width(3.6); c.stroke()
    ell(c, -r*.25, r*.2, r*.22, r*.36, .3); src(c, "#ffffff"); c.fill(); c.restore()
def cheekhand(c, k, q, dk, sh):
    """a palm squeezing the cheek"""
    s = SPEC[k]; w = s["hw"]; y0 = 112
    def h():
        rr(c, -34, 60, 74, 260, 20); D.fill(c, D.SLEEVE[k]); sm(c, [(-40, 0), (-46, 50), (-32, 104), (30, 108), (48, 50), (42, 0), (0, -14)]); D.fill(c, s["skin"])
        for i, (x, l) in enumerate(((-31, 78), (-10, 96), (12, 92), (33, 72))): rr(c, x-11.5, -l, 23, l+20, 11.5); D.fill(c, s["skin"])
        c.move_to(-40, 6); c.line_to(42, 6); c.line_to(42, 34); c.line_to(-40, 34); c.close_path(); src(c, s["skin"]); c.fill()
    def l():
        c.save(); sm(c, [(-40, 0), (-46, 50), (-32, 104), (30, 108), (48, 50), (42, 0), (0, -14)]); c.clip(); shape(c, [(30, -20), (20, 40), (2, 120), (70, 130), (70, -20)], sh, .75); c.restore(); glow(c, -16, 40, 50, "#FFE9CF", .35, 1.4)
        for x, ln in ((-31, 78), (-10, 96), (12, 92), (33, 72)): rr(c, x-7, -ln+5, 14, 15, 6); src(c, "#FFD9CF", .95); c.fill(); taper(c, [(x-7, -ln*.45), (x, -ln*.45+4), (x+7, -ln*.45)], 3, dk, .8)
    c.save(); c.translate(q*(w-2), y0); c.scale(-q, 1); c.rotate(.20); part(c, h, l); c.restore()

def rain(c, t, col, n=46, al=.5):
    R = random.Random(5); src(c, col, al)
    for i in range(n): x = R.random()*W; y = (R.random()*H+t*R.uniform(900, 1500)) % (H+300)-150; ln = R.uniform(60, 170); D.poly(c, (x, y), (x+5, y), (x+2.5, y+ln)); c.fill()
def vein(c, x, y, z):
    c.save(); c.translate(x, y); c.scale(z, z)
    for lw, col in ((15, INK), (8, "#F0243C")):
        for a in (-1, 1):
            for b in (-1, 1): c.move_to(a*7, b*27); c.curve_to(a*7, b*8, a*8, b*7, a*27, b*7); src(c, col); c.set_line_width(lw); c.stroke()
    c.restore()
def sparkle(c, x, y, r):
    if r < 2: return
    c.move_to(x, y-r); [c.curve_to(*q) for q in ((x+r*.1, y-r*.1, x+r*.1, y-r*.1, x+r, y), (x+r*.1, y+r*.1, x+r*.1, y+r*.1, x, y+r), (x-r*.1, y+r*.1, x-r*.1, y+r*.1, x-r, y), (x-r*.1, y-r*.1, x-r*.1, y-r*.1, x, y-r))]; c.close_path(); src(c, "#ffffff", .95); c.fill()
def tears(c, k, q, t):
    """two waterfalls"""
    f = FACE[k]; e = f["eye"]*M["eye"]; x, y = q*f["ex"], f["ey"]+e*.86; w = e*.46; n = SPEC[k]["hh"]+60; g = min(1, .35+t/.35); y1 = y+(n-y)*g; o = lambda v: math.sin(v*.09-t*26)*2.4
    L = [(x-w*(.8+.2*i/8)+o(y+(y1-y)*i/8)+q*i*1.6, y+(y1-y)*i/8) for i in range(9)]; Q = [(x+w*(.8+.2*i/8)+o(y+30+(y1-y)*i/8)+q*i*1.6, y+(y1-y)*i/8) for i in range(9)]
    P = L+[(x+q*13, y1+15)]+Q[::-1]; sm(c, P); src(c, "#8FDBFF", .88); c.fill_preserve(); src(c, INK); c.set_line_width(4); c.stroke()
    for d in (-.35, .25): taper(c, [(x+d*w+o(y+(y1-y)*i/6)+q*i*2, y+10+(y1-y-18)*i/6) for i in range(7)], 5, "#ffffff", .9)
def show(c, line, u):
    """used by the renderer: punch in on a silent beat, with its hand-written label if it has one"""
    closeup(c, line["who"], u, zoom=1+.28*math.exp(-u*16)*math.cos(u*30)+.03*u, mood=line["closeup"]["face"])
    lab = line.get("label")
    if lab and u > .03:
        e = min(1, (u-.03)/.10); c.save(); c.translate(540, 1500); c.rotate(-.04); c.scale(e, e); L = lab.split("|"); c.set_line_join(1)
        for i, z in enumerate(L): D.text(c, z, 0, i*108, 108, "#ffffff", font="Patrick Hand", bold=False, outline=28)
        c.restore()
    if u < .07: src(c, "#ffffff", .75-u*8); c.paint()
def closeup(c, k, t=0., bg=True, zoom=1., seed=3, mood="shocked"):
    """one full 1080x1920 close-up; mood is one of MOOD"""
    s, f = SPEC[k], FACE[k]; NOW[0] = mood; M.clear(); M.update(MOOD[mood]); calm = mood in ("dead", "side", "smug")
    if bg: burst(c, k, seed+(0 if calm else int(t*12)))
    if mood == "cry": rain(c, t, "#D8F0FF")
    if mood == "dead":
        for i in range(30): x = (i+.5)*W/30; c.rectangle(x, 0, 6, 380+300*math.sin(i*1.7)**2); src(c, "#0E1224", .55); c.fill()
    if mood == "smug":
        for i, (x, y, z) in enumerate(((130, 330, 70), (930, 260, 90), (70, 1010, 50), (1000, 1080, 64), (300, 170, 44), (780, 420, 38))): sparkle(c, x, y, z*abs(math.sin(t*4+i*1.3)))
    amp = 0 if calm else {"rage": 9, "cry": 4, "fake": 1.5}.get(mood, 5)
    c.save(); c.translate(540+math.sin(t*47)*amp, f["y"]+math.cos(t*53)*amp+(26 if mood == "rage" else 0)); z = f["z"]*zoom*(1.05 if calm else 1); c.scale(z, z); c.rotate(f["tilt"]*{"rage": 0, "dead": 1.7, "smug": -1.4}.get(mood, 1)); c.set_line_cap(1); c.set_line_join(1)
    dk = mix(rgb(s["skin"]), rgb("#4A1B35"), .62); sh = mix(rgb(s["skin"]), rgb("#8E3A4E"), .36); drp = fall(k)
    def backlight():
        src(c, "#12060E", .35); c.paint()
        for i in range(9): taper(c, [(-150+i*2, -40+i*30), (-152, 90+i*20), (-140+i*4, 250)], 4, "#7A4030", .5)
        glow(c, 190, 60, 120, "#BDF3FF", .4, 2)
        if k == "jopay":
            for q in (-1, 1):
                for z, col, w in ((.74, "#8B5A3A", 9), (.5, "#120907", 6), (.26, "#6B432C", 6)): taper(c, [(q*112+66*z*math.cos(a), -138+62*z*math.sin(a)) for a in (2.7, 3.5, 4.3, 5.1)], w, col, .95)
        if k == "bea":
            for q in (-1, 1): taper(c, [(q*138, 20), (q*150, 120), (q*138, 240)], 12, "#A4583F", .7)
    part(c, lambda: D.hair_back(c, k), backlight)
    def bodylight():
        shape(c, [(-s["hw"]*.75, 120), (-s["hw"]*.62, 196), (-s["hw"]*.2, 232), (s["hw"]*.4, 250), (s["hw"]*.95, 226), (s["hw"]*1.1, 120)], "#1A0A30", .42); c.rectangle(60, 150, 500, 900); src(c, "#1A0A30", .30); c.fill(); c.save(); c.rectangle(-500, 150, 1000, 900); c.clip(); dots(c, -40, 200, 330, 560, "#12061E", .28, 11, 4.4); c.restore(); glow(c, s["sh"]+20, 260, 90, "#BDF3FF", .5, 2); glow(c, -s["sh"]*.8, 250, 110, "#FFF6D8", .3, .8)
    c.save(); c.translate(0, drp*.75); part(c, lambda: D.body(c, k, s), bodylight); c.restore()
    if k == "bea":
        for q in (-1, 1): ell(c, q*(s["hw"]+9)+q*7, 56, 11, 15); src(c, "#FFD166"); c.fill_preserve(); src(c, INK); c.set_line_width(4); c.stroke(); ell(c, q*(s["hw"]+9)+q*5, 51, 3.4, 5); src(c, "#ffffff"); c.fill()
    skin(c, k); mouth(c, k, sh, dk, t)
    for q in (-1, 1): eye(c, k, q, dk, t)
    # shadow the hair drops on the forehead
    c.save(); sm(c, jaw(k)); c.clip(); c.push_group(); c.save(); c.translate(5, 13); 
    if k != "dan":
        c.push_group(); D.hair_front(c, k); c.set_operator(cairo.OPERATOR_IN); src(c, dk); c.paint(); c.set_operator(cairo.OPERATOR_OVER); c.pop_group_to_source(); c.paint()
    c.restore(); c.pop_group_to_source(); c.paint_with_alpha(.6); c.restore()
    brows(c, k)
    if mood == "cry":
        for q in (-1, 1): tears(c, k, q, t)
    if k == "dan":   # bald shine, forehead lines
        ell(c, -46, -107, 27, 8, -.25); src(c, "#FFF3DC", .8); c.fill(); ell(c, -4, -115, 6, 3, -.1); src(c, "#FFF3DC", .8); c.fill()
    if k in ("dan", "rico"):
        for i in range(3 if k == "dan" else 1): taper(c, [(-52+i*5, -88-i*11+(9 if k == "rico" else 0)), (0, -94-i*11+(9 if k == "rico" else 0)), (52-i*5, -88-i*11+(9 if k == "rico" else 0))], 3.6, dk, .8)
    part(c, lambda: D.hair_front(c, k), lambda: hairlight(c, k))
    if k == "dan":   # glasses slid down and crooked
        c.save(); c.translate(3, 30) if mood in SLID else c.translate(0, -15); c.rotate(.10 if mood in SLID else 0)
        for q in (-1, 1):
            rr(c, q*60-44, -31, 88, 64, 18); src(c, "#D8F4FF", .20); c.fill(); D.poly(c, (q*60-24, -29), (q*60-4, -29), (q*60-26, 31), (q*60-40, 24)); src(c, "#ffffff", .35); c.fill()
            rr(c, q*60-44, -31, 88, 64, 18); src(c, INK); c.set_line_width(8); c.stroke(); c.move_to(q*104, -10); c.line_to(q*150, -30); c.stroke()
            taper(c, [(q*60-38, -20), (q*60-28, -30), (q*60-4, -31)], 3, "#8E8AA0")
        c.move_to(-16, -6); c.curve_to(-6, -14, 6, -14, 16, -6); src(c, INK); c.set_line_width(8); c.stroke(); c.restore()
    if k == "jopay":
        for q in (-1, 1):
            ell(c, q*59, 2, 54, 54); src(c, "#D8F4FF", .14); c.fill(); ell(c, q*59, 2, 54, 54); src(c, INK); c.set_line_width(13); c.stroke(); ell(c, q*59, 2, 54, 54); src(c, "#C2415F"); c.set_line_width(8); c.stroke()
            taper(c, [(q*59+50*math.cos(a), 2+50*math.sin(a)) for a in (3.5, 3.9, 4.3)], 4, "#FFB0C2"); taper(c, [(q*59-38, -16), (q*59-26, -32), (q*59-10, -41)], 7, "#ffffff", .9)
        c.move_to(-5, -2); c.line_to(5, -2); src(c, "#C2415F"); c.set_line_width(8); c.stroke()
        if mood == "shocked": [cheekhand(c, k, q, dk, sh) for q in (-1, 1)]
    if k == "rico":   # headset knocked sideways
        def hs():
            c.new_sub_path(); c.arc(0, -40, 158, math.pi*1.02, math.pi*1.98); D.stroke(c, 24); c.new_sub_path(); c.arc(0, -40, 158, math.pi*1.02, math.pi*1.98); src(c, "#5B6478"); c.set_line_width(15); c.stroke()
            for q in (-1, 1): rr(c, q*142-28, -48, 56, 94, 22); D.fill(c, "#5B6478"); rr(c, q*142-14, -30, 28, 58, 12); D.fill(c, "#343A4C")
        def hl(): c.new_sub_path(); c.arc(0, -40, 162, math.pi*1.12, math.pi*1.45); src(c, "#D5DCEC", .9); c.set_line_width(4); c.stroke(); glow(c, 160, 0, 90, "#10142A", .6, 2); glow(c, -160, -26, 26, "#E8EEFA", .8)
        c.save(); c.rotate(0 if calm else .07); part(c, hs, hl); taper(c, [(-146, 40), (-140, 104), (-108, 128), (-84, 124)], 9); ell(c, -80, 122, 18, 13, -.2); src(c, "#33303D"); c.fill_preserve(); src(c, INK); c.set_line_width(4); c.stroke(); ell(c, -85, 118, 6, 3, -.2); src(c, "#9AA0B4"); c.fill(); c.restore()
    w = s["hw"]
    if mood == "rage": vein(c, w*.62, -s["hh"]*(.62 if k == "dan" else 1.02), 1.0+.16*math.sin(t*22)); k == "dan" or vein(c, -w*.9, -s["hh"]*.80, .7+.1*math.sin(t*22+1))
    if mood == "fake": vein(c, w*.80, -s["hh"]*(.55 if k == "dan" else .92), .72+.12*math.sin(t*18))
    if mood == "smug": sparkle(c, w*.62, 40, 30*abs(math.sin(min(1.6, t*3))))
    if mood == "rage":
        for q in (-1, 1):   # steam from the ears
            for i in range(5): u = (t*1.5+i/5) % 1; px, py, pr = q*(w+30+u*110), -6-u*60+math.sin(u*7+i)*7, 9+24*u; ell(c, px, py, pr+2.4, pr+2.4); src(c, INK, .6*(1-u)); c.fill(); ell(c, px, py, pr, pr); src(c, "#ffffff", 1-u*.7); c.fill()
    if mood in ("shocked", "ako", "fake"):
      for x, y, r, a in {"migs": ((-84, -34, 9, .2), (92, 40, 12, -.1), (128, -150, 15, -.6), (-158, -150, 13, .6)), "bea": ((-86, 34, 9, .1), (150, -140, 14, -.7), (-160, -120, 13, .7)), "rico": ((-84, -58, 11, .1), (80, 44, 13, -.1), (-92, 50, 9, .1), (186, -170, 16, -.7), (-184, -180, 14, .7)),
                     "dan": ((-104, -72, 12, .3), (112, -60, 14, -.2), (70, -172, 14, -.5), (-90, -176, 13, .6)), "jopay": ((-198, -90, 14, .8), (200, -70, 15, -.8))}[k][:2 if mood == "ako" else 4]: drop(c, x, y+math.sin(t*9+x)*3, r, a)
    c.restore()
