"""Cartoon drawing: five fixed characters and four fixed sets, all in code, so they never drift."""
import math, random
import cairocffi as cairo
W, H = 1080, 1920
INK = (0.13, 0.10, 0.17)

def rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i+2], 16)/255 for i in (0, 2, 4))
def mix(a, b, t): return tuple(x+(y-x)*t for x, y in zip(a, b))
def fill(c, col, lw=7):
    if isinstance(col, str): col = rgb(col)
    c.set_source_rgb(*col)
    if lw: c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(lw); c.stroke()
    else: c.fill()
def stroke(c, lw=7, col=INK):
    if isinstance(col, str): col = rgb(col)
    c.set_source_rgb(*col); c.set_line_width(lw); c.stroke()
def ell(c, x, y, rx, ry, rot=0):
    c.new_sub_path(); c.save(); c.translate(x, y); c.rotate(rot); c.scale(rx, ry); c.arc(0, 0, 1, 0, 2*math.pi); c.restore(); c.close_path()
def rr(c, x, y, w, h, r):
    c.new_sub_path(); c.arc(x+w-r, y+r, r, -math.pi/2, 0); c.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    c.arc(x+r, y+h-r, r, math.pi/2, math.pi); c.arc(x+r, y+r, r, math.pi, 1.5*math.pi); c.close_path()
def poly(c, *p, close=True):
    c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]
    if close: c.close_path()
def text(c, s, x, y, size, col="#ffffff", font="Poppins", bold=True, anchor="c", outline=0):
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); w = c.text_extents(s)[4]
    x0 = x-w/2 if anchor == "c" else x; c.move_to(x0, y); c.text_path(s)
    if outline: c.set_source_rgb(*INK); c.set_line_width(outline); c.stroke_preserve()
    c.set_source_rgb(*rgb(col)); c.fill(); return w

# ---------------------------------------------------------------- characters
# proportions: hw/hh head half-size, sh shoulder half-width, up = how tall the head sits
SPEC = {
 "migs":  dict(skin="#E2A878", hw=112, hh=150, jaw=.80, sh=205, up=60),
 "bea":   dict(skin="#F2C49B", hw=116, hh=140, jaw=.70, sh=178, up=20),
 "dan":   dict(skin="#C98D5E", hw=150, hh=142, jaw=1.0, sh=285, up=-10),
 "rico":  dict(skin="#EDB98C", hw=122, hh=150, jaw=.88, sh=262, up=70),
 "jopay": dict(skin="#D9A06F", hw=134, hh=126, jaw=.92, sh=165, up=-110),
}
HAIR = {"migs": "#26202E", "bea": "#4A2A22", "dan": "#6B6570", "rico": "#2B1B17", "jopay": "#33211C"}

def head_path(c, s, grow=0):
    w, h, j = s["hw"]+grow, s["hh"]+grow, s["jaw"]
    c.move_to(-w, -h*.15)
    c.curve_to(-w, -h*1.05, w, -h*1.05, w, -h*.15)
    c.curve_to(w, h*.45, w*j*.85, h*.98, 0, h)
    c.curve_to(-w*j*.85, h*.98, -w, h*.45, -w, -h*.15); c.close_path()

def hair_back(c, k):
    col = HAIR[k]
    if k == "bea":
        c.move_to(-128, -70); c.curve_to(-165, 60, -170, 190, -150, 262); c.curve_to(-60, 300, 60, 300, 150, 262)
        c.curve_to(170, 190, 165, 60, 128, -70); c.close_path(); fill(c, col)
    if k == "jopay":
        for sx in (-1, 1): ell(c, sx*112, -138, 66, 62); fill(c, col)
        for sx in (-1, 1): ell(c, sx*120, -10, 42, 80); fill(c, col)

def hair_front(c, k):
    col = HAIR[k]
    if k == "migs":  # messy spikes
        poly(c, (-122, -20), (-138, -95), (-112, -112), (-122, -168), (-70, -152), (-52, -208), (-8, -162), (34, -212), (52, -158),
             (108, -178), (100, -122), (138, -98), (120, -18), (102, -72), (66, -58), (40, -98), (4, -54), (-34, -96), (-62, -50), (-98, -78)); fill(c, col)
    if k == "bea":   # side-swept fringe
        c.move_to(-120, 20); c.curve_to(-150, -190, 150, -210, 124, 30); c.curve_to(112, -40, 80, -80, 34, -98)
        c.curve_to(-10, -60, -80, -50, -120, 20); c.close_path(); fill(c, col)
        c.move_to(-60, -120); c.curve_to(-30, -145, 20, -150, 50, -135); stroke(c, 7, "#7A4A3A")
    if k == "dan":   # balding, grey sides
        for s in (-1, 1):
            c.move_to(s*150, 28); c.curve_to(s*182, -30, s*165, -100, s*118, -112); c.curve_to(s*124, -70, s*128, -30, s*132, 24); c.close_path(); fill(c, col)
        c.move_to(-34, -128); c.curve_to(-20, -168, 6, -160, 4, -130); stroke(c, 6, "#6B6570")
        c.move_to(2, -130); c.curve_to(14, -172, 40, -158, 32, -126); stroke(c, 6, "#6B6570")
    if k == "rico":  # tall slick pompadour
        c.move_to(-126, -10); c.curve_to(-150, -120, -120, -160, -90, -170); c.curve_to(-70, -262, 120, -262, 142, -172)
        c.curve_to(150, -110, 134, -60, 124, -10); c.curve_to(112, -70, 96, -96, 60, -100); c.curve_to(10, -84, -60, -84, -96, -92); c.curve_to(-112, -70, -118, -40, -126, -10); c.close_path(); fill(c, col)
        c.move_to(-50, -190); c.curve_to(0, -228, 70, -226, 104, -190); stroke(c, 8, "#6A473C")
    if k == "jopay": # curly fringe
        for x, y, r in ((-104, -62, 34), (-66, -92, 38), (-20, -104, 40), (28, -104, 40), (72, -90, 38), (106, -60, 33)): ell(c, x, y, r, r); fill(c, col, 6)
        c.move_to(-100, -80); c.curve_to(-50, -140, 60, -140, 102, -80); stroke(c, 34, HAIR[k])

def body(c, k, s):
    sh = s["sh"]; T = 190  # shoulder line
    def torso(col, bw=1.06):
        c.move_to(-62, T-22); c.curve_to(-sh*.7, T, -sh, T+20, -sh, T+110); c.line_to(-sh*bw, 900); c.line_to(sh*bw, 900); c.line_to(sh, T+110)
        c.curve_to(sh, T+20, sh*.7, T, 62, T-22); c.close_path(); fill(c, col)
    def sleeves(x):
        for q in (-1, 1): c.move_to(q*x, T+190); c.line_to(q*(x+6), 900); stroke(c, 6)
    def lanyard(col, y=420):
        poly(c, (-58, T), (0, y), (58, T), close=False); stroke(c, 14, col)
        rr(c, -42, y, 84, 108, 10); fill(c, "#ffffff", 6); ell(c, 0, y+38, 17, 19); fill(c, s["skin"], 4)
        c.move_to(-24, y+76); c.line_to(24, y+76); c.move_to(-24, y+90); c.line_to(10, y+90); stroke(c, 5, "#9aa0ad")
    def neck(w=46): rr(c, -w, 70, 2*w, 160, 20); fill(c, mix(rgb(s["skin"]), (0.45, .2, .15), .18))
    if k == "migs":
        c.move_to(-150, T+30); c.curve_to(-170, 70, 170, 70, 150, T+30); c.close_path(); fill(c, "#167C76")  # hood
        neck(); torso("#1FA39A"); sleeves(130)
        c.move_to(-78, T-14); c.curve_to(-50, T+80, 50, T+80, 78, T-14); stroke(c, 20, "#167C76")
        for q in (-1, 1): c.move_to(q*34, T+54); c.line_to(q*38, T+180); stroke(c, 8, "#F4F1E8")
        rr(c, -96, 520, 192, 130, 30); fill(c, "#1B938B", 6)
        c.move_to(-92, 175); c.curve_to(-70, 262, 70, 262, 92, 175); stroke(c, 16, "#33303D")  # headphones round neck
        for q in (-1, 1): rr(c, q*96-30, 128, 60, 82, 24); fill(c, "#FF8A3D")
        text(c, "</>", 0, 400, 64, "#F4F1E8")
    if k == "bea":
        neck(38); torso("#F0544F"); sleeves(112)
        poly(c, (-50, T-16), (0, 420), (50, T-16)); fill(c, "#ffffff")
        for q in (-1, 1): poly(c, (q*52, T-24), (q*104, T+60), (q*70, T+92), (q*4, 430), (q*22, T+120)); fill(c, "#D63F3C")
        ell(c, 0, 480, 13, 13); fill(c, "#FFD166", 5)
        ell(c, 0, 262, 10, 10); fill(c, "#FFD166", 4)
    if k == "dan":
        neck(66); torso("#8E3B46"); sleeves(190)
        for q in (-1, 1): poly(c, (0, T+56), (q*80, T-28), (q*112, T+34), (q*44, T+100)); fill(c, "#74303A")
        lanyard("#2F5DA8", 440)
    if k == "rico":
        neck(50); torso("#BFD9F5"); sleeves(180)
        c.move_to(-92, T-4); c.curve_to(-170, T+100, -176, 600, -172, 900); c.line_to(172, 900); c.curve_to(176, 600, 170, T+100, 92, T-4); c.line_to(0, 470); c.close_path(); fill(c, "#24406F")
        c.move_to(0, 470); c.line_to(0, 900); stroke(c, 6)
        for q in (-1, 1): poly(c, (0, T+40), (q*62, T-30), (q*88, T+24), (q*34, T+92)); fill(c, "#DCEBFB")
        poly(c, (-20, T+40), (20, T+40), (30, 440), (0, 466), (-30, 440)); fill(c, "#F2B632")
    if k == "jopay":
        neck(36); torso("#F2B632"); sleeves(104)
        poly(c, (-58, T-16), (-46, 900), (46, 900), (58, T-16)); fill(c, "#FFF6E3")
        lanyard("#E0567A", 400)

def eyes(c, k, s, mood, blink, look, t):
    ex = {"dan": 60, "jopay": 58}.get(k, 50); ey = {"jopay": 8}.get(k, -8)
    R = {"migs": 26, "bea": 28, "dan": 23, "rico": 27, "jopay": 34}[k]
    op = {"deadpan": .52, "shocked": 1.25, "smug": .6, "angry": .72, "happy": 1.0, "worried": 1.08, "shy": .8}.get(mood, 1.0)
    if k == "migs": op = min(op, 1.1)*.88
    op *= (1-blink)
    if k == "migs":  # eyebags
        for q in (-1, 1): ell(c, q*ex, ey+27, 30, 17); fill(c, mix(rgb(s["skin"]), rgb("#6D4A6B"), .45), 0)
    for q in (-1, 1):
        x = q*ex
        if op < .12: c.move_to(x-R, ey); c.curve_to(x-R*.4, ey+10, x+R*.4, ey+10, x+R, ey); stroke(c, 8)
        else:
            c.save(); ell(c, x, ey, R, R*1.12*max(op, .2)); fill(c, "#ffffff", 6); ell(c, x, ey, R, R*1.12*max(op, .2)); c.clip()
            lx, ly = look; pr = R*(.42 if mood == "shocked" else .56)
            ell(c, x+lx*R*.42, ey+ly*R*.4, pr, pr); fill(c, INK, 0); ell(c, x+lx*R*.42+pr*.35, ey+ly*R*.4-pr*.35, pr*.3, pr*.3); fill(c, "#ffffff", 0)
            c.restore()
            if op < .8: c.move_to(x-R-3, ey-R*1.12*op); c.line_to(x+R+3, ey-R*1.12*op); stroke(c, 8)
        if k == "bea" or k == "jopay":
            top = ey-R*1.05*max(op, .1); c.move_to(x+q*R*.75, top+8); c.line_to(x+q*(R+14), top-6); stroke(c, 7)
    # brows
    by = ey-R*1.15-20; tilt = {"angry": 16, "worried": -15, "shocked": -6, "smug": 0, "shy": -10}.get(mood, 0); lift = {"shocked": -20, "happy": -7, "worried": -5, "angry": 10}.get(mood, 0)
    for q in (-1, 1):
        L = lift-(16 if mood == "smug" and q == 1 else 0)
        c.move_to(q*(ex-24), by+L+tilt); c.curve_to(q*ex, by+L-6, q*ex, by+L-6, q*(ex+26), by+L-tilt*.5)
        stroke(c, {"dan": 15, "rico": 13, "migs": 11}.get(k, 8), {"dan": "#4d4852"}.get(k, HAIR[k]))
    if k == "dan":
        for q in (-1, 1): rr(c, q*ex-42, ey-32, 84, 66, 18); stroke(c, 7)
        c.move_to(-ex+42, ey-4); c.line_to(ex-42, ey-4); stroke(c, 7)
    if k == "jopay":
        for q in (-1, 1): ell(c, q*ex, ey, 47, 47); stroke(c, 8, "#C2415F")
        c.move_to(-ex+47, ey-4); c.line_to(ex-47, ey-4); stroke(c, 8, "#C2415F")
    if mood in ("shy",):
        for q in (-1, 1): ell(c, q*(ex+22), ey+52, 28, 15); fill(c, mix(rgb(s["skin"]), rgb("#F0445F"), .55), 0)

def mouth(c, k, s, mood, m, wide):
    y = {"dan": 78, "jopay": 68, "migs": 82, "bea": 76, "rico": 78}[k]; w = {"rico": 50, "dan": 42, "bea": 34, "migs": 36, "jopay": 34}[k]
    if k == "dan":  # goatee
        c.move_to(-52, 92); c.curve_to(-50, 160, 50, 160, 52, 92); c.close_path(); fill(c, "#6B6570", 6)
    if m > .08:
        w2 = w*(.72+.4*wide); h2 = 8+m*44
        c.save(); ell(c, 0, y, w2, h2*.62); fill(c, "#5A1626", 7); ell(c, 0, y, w2-3, h2*.62-3); c.clip()
        rr(c, -w2, y-h2, w2*2, h2*.62, 4); fill(c, "#ffffff", 0); ell(c, 0, y+h2*.62, w2*.7, h2*.42); fill(c, "#E8627A", 0); c.restore()
        if k == "bea": ell(c, 0, y, w2, h2*.62); stroke(c, 9, "#C22F47")
    else:
        d = {"happy": 22, "smug": 14, "worried": -14, "angry": -14, "shy": 12, "deadpan": 0, "shocked": 0}.get(mood, 4)
        if mood == "shocked": ell(c, 0, y+4, 17, 23); fill(c, "#5A1626")
        elif k == "rico" and mood == "happy":
            c.move_to(-56, y-12); c.curve_to(-30, y+46, 30, y+46, 56, y-12); c.close_path(); fill(c, "#ffffff")
        else:
            a = 10 if mood == "smug" else 0
            c.move_to(-w*.8, y+(a if d > 0 else 0)); c.curve_to(-w*.3, y+d, w*.3, y+d, w*.8, y-a); stroke(c, 9 if k != "bea" else 11, INK if k != "bea" else "#C22F47")
    if k == "dan":  # moustache over mouth
        c.move_to(0, 44); c.curve_to(-34, 34, -74, 52, -78, 84); c.curve_to(-50, 66, -20, 66, 0, 62); c.curve_to(20, 66, 50, 66, 78, 84); c.curve_to(74, 52, 34, 34, 0, 44); c.close_path(); fill(c, "#6B6570", 6)

def hand(c, x, y, s, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot); rr(c, -36, -34, 72, 76, 30); fill(c, s["skin"])
    for i in (-14, 6): c.move_to(i, -30); c.line_to(i, -4); stroke(c, 5)
    c.restore()

SLEEVE = {"migs": "#1FA39A", "bea": "#F0544F", "dan": "#8E3B46", "rico": "#BFD9F5", "jopay": "#F2B632"}
def arm(c, k, s, x0, y0, x1, y1):
    ex, ey = (x0+x1)/2+(60 if x1 > 0 else -60), max(y0, y1)+70
    for lw, col in ((92, INK), (78, SLEEVE[k])):
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.move_to(x0, y0); c.curve_to(ex, ey, ex, ey, x1, y1+34); stroke(c, lw, col)
    c.set_line_cap(cairo.LINE_CAP_ROUND)

def character(c, k, x, y, scale, t, mood="deadpan", m=0., wide=.5, talking=0., look=(0, 0), blink=0., seed=0, props=True):
    """x,y = centre of head at rest"""
    s = SPEC[k]; c.save(); c.translate(x, y-s["up"]*scale); c.scale(scale, scale)
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    br = math.sin(t*2.1+seed)*4; jolt = -14 if mood == "shocked" else 0
    amp = {"rico": 1.7, "bea": 1.1, "jopay": 1.2, "migs": .7, "dan": .55}[k]
    bob = talking*math.sin(t*7.3+seed)*7*amp-m*7*amp+jolt; tilt = (talking*math.sin(t*3.7+seed)*.045*amp)+math.sin(t*.9+seed)*.012+(.05 if mood == "shy" else 0)
    c.save(); c.translate(0, br+bob*.3)
    c.save(); c.translate(0, bob*.6); c.rotate(tilt); hair_back(c, k); c.restore()
    body(c, k, s)
    if props:
        if k == "dan":   # giant tumbler, always
            sip = max(0, math.sin(t*.9+1.2))**6*(1-talking); hx, hy = 205, 400-sip*70
            arm(c, k, s, 240, 330, hx, hy+60)
            rr(c, hx-56, hy-150, 112, 250, 22); fill(c, "#3FA7D6"); rr(c, hx-64, hy-172, 128, 40, 14); fill(c, "#1D3557"); c.move_to(hx+16, hy-172); c.line_to(hx+36, hy-250); stroke(c, 13); c.move_to(hx+16, hy-172); c.line_to(hx+36, hy-250); stroke(c, 7, "#F25F5C")
            hand(c, hx+34, hy+10, s, 1.5)
        if k == "rico":  # both hands sell the dream
            a = talking; g = math.sin(t*6.1)*26*a; yy = 470-a*130
            arm(c, k, s, 225, 330, 285, yy+g); hand(c, 290, yy-10+g, s, .3)
            arm(c, k, s, -225, 330, -285, yy-g+30); hand(c, -290, yy+20-g, s, -.3)
        if k == "bea" and talking > .05:
            yy = 560-talking*190+math.sin(t*5)*12*talking; arm(c, k, s, 150, 340, 215, yy); hand(c, 218, yy-6, s, .35)
        if k == "jopay":  # hugs her notebook
            rr(c, -112, 470, 224, 190, 14); fill(c, "#7BC8A4"); rr(c, -78, 500, 156, 44, 8); fill(c, "#ffffff", 5); hand(c, -96, 590, s, 1.4); hand(c, 96, 590, s, -1.4)
    c.restore()
    # head
    c.translate(0, br+bob); c.rotate(tilt)
    for q in (-1, 1): ell(c, q*(s["hw"]+4), 4, 24, 34); fill(c, s["skin"])
    if k == "bea":
        for q in (-1, 1): ell(c, q*(s["hw"]+8), 50, 11, 15); fill(c, "#FFD166", 5)
    head_path(c, s); fill(c, s["skin"])
    c.move_to(2, 22); c.curve_to(20, 32, 18, 46, -4, 44); stroke(c, 6, mix(rgb(s["skin"]), INK, .6))
    mouth(c, k, s, mood, m, wide); eyes(c, k, s, mood, blink, look, t); hair_front(c, k)
    if k == "rico":  # headset
        c.new_sub_path(); c.arc(0, -40, 158, math.pi*1.02, math.pi*1.98); stroke(c, 24); c.new_sub_path(); c.arc(0, -40, 158, math.pi*1.02, math.pi*1.98); stroke(c, 11, "#5B6478")
        for q in (-1, 1): rr(c, q*140-26, -48, 52, 88, 22); fill(c, "#5B6478")
        c.move_to(-140, 36); c.curve_to(-140, 110, -100, 122, -62, 112); stroke(c, 9); ell(c, -58, 110, 17, 13); fill(c, "#33303D")
    if mood == "worried":
        yy = -60+((t*60) % 70); ell(c, s["hw"]-6, yy, 11, 17); fill(c, "#8ED3F7", 5)
    c.restore()

# ---------------------------------------------------------------- sets
SKY = {"day": ("#8FD3F4", "#E8F7FF"), "dusk": ("#F2765A", "#FFD58A"), "night": ("#141B3C", "#33406F")}
def grad(c, x, y, w, h, a, b):
    g = cairo.LinearGradient(0, y, 0, y+h); g.add_color_stop_rgb(0, *rgb(a)); g.add_color_stop_rgb(1, *rgb(b)); c.rectangle(x, y, w, h); c.set_source(g); c.fill()
def window(c, x, y, w, h, light):
    c.save(); c.rectangle(x, y, w, h); c.clip(); grad(c, x, y, w, h, *SKY[light]); r = random.Random(7)
    if light != "day": ell(c, x+w*.78, y+h*(.62 if light == "dusk" else .22), 42, 42); fill(c, "#FFF1C9", 0)
    col = {"day": "#7FA6C4", "dusk": "#8A4660", "night": "#0D1230"}[light]; bx = x-20
    while bx < x+w:
        bw = r.randint(60, 120); bh = r.randint(int(h*.25), int(h*.72)); c.rectangle(bx, y+h-bh, bw, bh); fill(c, mix(rgb(col), (1, 1, 1), r.random()*.1), 0)
        for wy in range(int(y+h-bh+18), int(y+h), 34):
            for wx in range(int(bx+12), int(bx+bw-14), 26):
                if r.random() < {"day": .3, "dusk": .5, "night": .45}[light]: c.rectangle(wx, wy, 11, 16); fill(c, "#FFE08A" if light != "day" else "#CFE6F5", 0)
        bx += bw+r.randint(4, 18)
    c.restore(); c.rectangle(x, y, w, h); stroke(c, 14, "#F4F1E8"); c.move_to(x+w/2, y); c.line_to(x+w/2, y+h); stroke(c, 10, "#F4F1E8"); c.rectangle(x-7, y-7, w+14, h+14); stroke(c, 5)

def background(c, kind, light="day"):
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    night = light == "night"
    wall = {"office": "#BFD8D2", "meeting": "#CBD3EA", "pantry": "#F6D9B8", "interview": "#D9CBB5"}[kind]
    c.set_source_rgb(*mix(rgb(wall), rgb("#1C2347"), .55 if night else (.06 if light == "dusk" else 0))); c.paint()
    if kind == "office":
        window(c, 70, 330, 560, 520, light)
        c.save(); c.translate(0, -95)
        rr(c, 690, 380, 330, 400, 10); fill(c, "#ffffff" if not night else "#C5CBE0", 8)
        text(c, "GO-LIVE", 855, 455, 54, "#D63F3C"); text(c, "IN 3 DAYS", 855, 515, 42, "#33303D")
        c.move_to(725, 535); c.line_to(985, 535); stroke(c, 5, "#D63F3C")
        for i, (l, on) in enumerate((("Specs", 0), ("Testing", 0), ("Panic", 1))):
            c.rectangle(730, 575+i*62, 34, 34); stroke(c, 5); text(c, l, 785, 604+i*62, 38, "#33303D", anchor="l")
            if on: poly(c, (736, 716), (747, 728), (770, 690), close=False); stroke(c, 8, "#1FA39A")
        c.restore()
        c.move_to(0, 960); c.line_to(W, 960); stroke(c, 6, mix(rgb(wall), INK, .5))
    if kind == "meeting":
        rr(c, 130, 330, 820, 480, 16); fill(c, "#22263B", 9); rr(c, 156, 356, 768, 428, 6); fill(c, "#F7F8FC", 0)
        text(c, "PROJECT STATUS", 540, 430, 50, "#24406F"); text(c, "on track*", 540, 478, 34, "#1FA39A")
        poly(c, (220, 520), (360, 540), (500, 530), (620, 610), (740, 660), (860, 745), close=False); stroke(c, 13, "#D63F3C"); c.move_to(205, 500); c.line_to(205, 755); c.line_to(880, 755); stroke(c, 6)
        text(c, "*hindi", 285, 735, 26, "#8b90a0")
        if night: window(c, 20, 900, 200, 220, "night")
    if kind == "pantry":
        for y in (420, 620): c.rectangle(90, y, 520, 22); fill(c, "#A8703F", 6)
        r = random.Random(3)
        for y in (420, 620):
            for i in range(6): rr(c, 115+i*80, y-68, 52, 66, 10); fill(c, r.choice(["#F0544F", "#1FA39A", "#F2B632", "#3FA7D6", "#ffffff"]), 6)
        rr(c, 700, 380, 300, 640, 26); fill(c, "#E9EEF4" if not night else "#AEB6CF", 8); c.move_to(700, 600); c.line_to(1000, 600); stroke(c, 7); c.move_to(740, 470); c.line_to(740, 550); c.move_to(740, 640); c.line_to(740, 760); stroke(c, 14, "#7b8496")
        rr(c, 800, 430, 160, 110, 6); fill(c, "#FFF1A8", 5); text(c, "HUWAG", 880, 480, 32, "#33303D"); text(c, "NAKAWIN", 880, 516, 28, "#33303D")
    if kind == "interview":
        for i in range(24):
            y = 60+i*58; c.rectangle(0, y, W, 44); fill(c, mix(rgb("#EADFCB"), rgb("#CDBB9C"), (i % 2)*.35), 0); c.move_to(0, y+44); c.line_to(W, y+44); stroke(c, 4, "#B7A482")
        for x in (250, 830): c.move_to(x, 0); c.line_to(x, 1500); stroke(c, 6, "#B7A482")
        rr(c, 880, 760, 130, 330, 20); fill(c, "#B5653B");
        for a in range(-3, 4): c.move_to(945, 770); c.curve_to(945+a*20, 640, 945+a*50, 600, 945+a*62, 590+abs(a)*32); stroke(c, 26); c.move_to(945, 770); c.curve_to(945+a*20, 640, 945+a*50, 600, 945+a*62, 590+abs(a)*32); stroke(c, 15, "#3E8E5A")

def laptop(c, x, y, sc=1., tag=""):
    c.save(); c.translate(x, y); c.scale(sc, sc); rr(c, -150, -190, 300, 200, 16); fill(c, "#8C93A6"); rr(c, -175, 4, 350, 24, 10); fill(c, "#6C7286"); ell(c, 0, -92, 24, 24); fill(c, "#E9EEF4", 5); c.restore()
def foreground(c, kind, light="day", n=1):
    if kind == "interview": return
    wood = {"office": "#C98F56", "meeting": "#8A5A3B", "pantry": "#EDE6DA"}[kind]
    top = {"office": 1440, "meeting": 1440, "pantry": 1440}[kind]; col = mix(rgb(wood), rgb("#1C2347"), .35 if light == "night" else 0)
    c.rectangle(-10, top, W+20, 60); fill(c, mix(col, (1, 1, 1), .18)); c.rectangle(-10, top+60, W+20, H-top); fill(c, col)
    if kind == "office":
        for x in ((300, 790) if n > 1 else (540,)): laptop(c, x, top+14, .95)
        rr(c, 960, top-64, 60, 70, 10); fill(c, "#ffffff"); c.new_sub_path(); c.arc(1022, top-30, 18, -1.5, 1.5); stroke(c, 8)
    if kind == "meeting":
        for x in (150, 930): rr(c, x-60, top+4, 120, 20, 6); fill(c, "#ffffff", 5)
        rr(c, 480, top-34, 120, 44, 20); fill(c, "#33303D"); ell(c, 540, top-14, 9, 6); fill(c, "#F0544F", 0)
    if kind == "pantry":
        rr(c, 60, top-210, 190, 214, 18); fill(c, "#33303D"); rr(c, 92, top-110, 126, 100, 8); fill(c, "#6C7286", 5); ell(c, 200, top-170, 12, 12); fill(c, "#F0544F", 4)
        for x in (700, 830):
            rr(c, x, top-92, 78, 96, 12); fill(c, "#ffffff"); c.new_sub_path(); c.arc(x+80, top-46, 22, -1.5, 1.5); stroke(c, 9); c.rectangle(x+18, top-62, 42, 12); fill(c, "#F0544F" if x < 800 else "#1FA39A", 0)
