"""Turns one episode JSON into a finished vertical video: acting, camera, voices, captions and sound."""
import os, sys, re, json, math, subprocess
import numpy as np, soundfile as sf, cairocffi as cairo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2; cv2.setNumThreads(1)   # worker processes are forked, so no thread pools
import draw as D, voice, act, views as V, world as G, props as P, gags
import react as RX, places as PL, closeup as CU
ROOT = voice.ROOT; FPS = 30; SR = 24000; W, H = D.W, D.H
def ease(x): x = max(0, min(1, x)); return 1-(1-x)**3
def smooth(x): x = max(0, min(1, x)); return x*x*(3-2*x)
def sfx(kind):
    n = int(SR*.9); t = np.arange(n)/SR
    if kind == "thud": return (np.sin(2*np.pi*(48*t+18*(1-np.exp(-t*14))))*np.exp(-t*5)*.75).astype(np.float32)
    if kind == "ding": return ((np.sin(2*np.pi*1175*t)+.6*np.sin(2*np.pi*1760*np.maximum(t-.09, 0)))*np.exp(-t*7)*.17).astype(np.float32)
    if kind == "alarm": return (np.sign(np.sin(2*np.pi*(620 if True else 0)*t))*np.exp(-t*16)*.07+np.sin(2*np.pi*930*t)*np.exp(-t*14)*.08).astype(np.float32)
    if kind == "pop": return (np.sin(2*np.pi*(520*t+900*t*t))*np.exp(-t*34)*.22).astype(np.float32)
    if kind == "pow": return (np.random.RandomState(6).randn(n)*np.exp(-t*26)*.16+np.sin(2*np.pi*(90*t+20*(1-np.exp(-t*20))))*np.exp(-t*9)*.5).astype(np.float32)
    if kind == "whoosh":
        x = np.random.RandomState(1).randn(n); x = np.convolve(x, np.ones(12)/12, "same"); return (x*np.sin(np.pi*np.clip(t/.28, 0, 1))*.22).astype(np.float32)
def moment(sc, who, t):
    """the line or beat in which this person has a body reaction or an effect right now"""
    for l in sc["lines"]:
        if l["who"] == who and (l.get("move") or l.get("fx")) and l["t0"] <= t < l["t1"]+l["gap"]: return l, t-l["t0"], l["t1"]-l["t0"]+l["gap"]
def sting():
    """short original theme for the end card"""
    out = np.zeros(int(SR*2.0), np.float32)
    for i, (f, at) in enumerate(((392, 0), (494, .14), (587, .28), (494, .42), (659, .56), (784, .84))):
        n = int(SR*.7); t = np.arange(n)/SR; s = int(at*SR); out[s:s+n] += (np.sin(2*np.pi*f*t)+.35*np.sin(2*np.pi*f*4*t)*np.exp(-t*20))*np.exp(-t*7)*.2
    return out

def score(scenes, total):
    """original background music, made here: light = plucky office comedy, tense = clock and low pulse, heart = soft piano"""
    out = np.zeros(int((total+3)*SR), np.float32); hz = lambda m: 440*2**((m-69)/12)
    def note(at, m, d, v, kind):
        n = int(d*SR); i = int(at*SR)
        if i < 0 or i+n > len(out): return
        t = np.arange(n)/SR; f = hz(m)
        if kind == "pluck": x = (np.sin(2*np.pi*f*t)+.5*np.sin(4*np.pi*f*t)*np.exp(-t*9)+.2*np.sin(6*np.pi*f*t)*np.exp(-t*16))*np.exp(-t*7)
        elif kind == "keys": x = (np.sin(2*np.pi*f*t)+.28*np.sin(4*np.pi*f*t)*np.exp(-t*3)+.08*np.sin(8*np.pi*f*t)*np.exp(-t*7))*np.exp(-t*1.5)*np.minimum(1, t/.012)
        elif kind == "low": x = (np.sin(2*np.pi*f*t)+.4*np.sin(4*np.pi*f*t))*np.sin(np.pi*np.minimum(1, t/d))**.6
        else: x = np.random.RandomState(3).randn(n)*np.exp(-t*160)
        x = x*np.minimum(1, (n-np.arange(n))/600); out[i:i+n] += (v*x).astype(np.float32)
    k = 0
    while k < len(scenes):   # neighbouring scenes with the same mood play through
        j = k; mood = scenes[k].get("music", "light")
        while j+1 < len(scenes) and scenes[j+1].get("music", "light") == mood: j += 1
        a, b = scenes[k]["t0"], scenes[j]["t1"]; t = a
        if mood == "light":
            st = 60/112/2; bar = 0
            for q in range(int((b-a)/st)):
                r = (43, 43, 48, 50)[(q//8) % 4]; p = q % 8; at = a+q*st+(.04 if p % 2 else 0)
                if p in (0, 3, 6): note(at, r, .5, .10, "pluck")
                if p in (2, 5): [note(at, r+m, .35, .034, "pluck") for m in (12, 16, 19)]
                if p in (1, 4, 7) and (q//8) % 2: note(at, r+24+(0, 4, 7, 9)[(q*3) % 4], .3, .030, "pluck")
        if mood == "tense":
            for q in range(int((b-a)/.5)): note(a+q*.5, 60, .04, .05 if q % 2 else .08, "tick"); q % 2 or note(a+q*.5, 33, .42, .16, "low")
            for q in range(int((b-a)/3)+1): note(a+q*3, 45, min(3.2, b-a-q*3), .05, "low"); note(a+q*3, 46+(q % 2)*2, min(3.2, b-a-q*3), .035, "low")
        if mood == "heart":
            ch = ((48, 55, 64, 71), (45, 52, 60, 67), (41, 48, 57, 64), (43, 50, 59, 62))
            for q in range(int((b-a)/.42)): c = ch[(q//6) % 4]; note(a+q*.42, c[(0, 1, 2, 3, 2, 1)[q % 6]]+(12 if q % 6 == 3 else 0), 2.2, .062, "keys")
        i0, i1 = int(a*SR), int(min(b+.25, total)*SR); f = min(4800, (i1-i0)//3); out[i0:i0+f//4] *= np.linspace(0, 1, f//4); out[i1-f:i1] *= np.linspace(1, 0, f); out[i1:] = 0; k = j+1
    duck = np.ones(len(out), np.float32)
    for sc in scenes:
        for l in sc["lines"]:
            u, v = int(l["t0"]*SR), int(l["t1"]*SR)
            if not is_beat(l): duck[u:v] = .42
            if l.get("sfx") == "thud": w = v if not is_beat(l) else u; duck[w:w+int(.8*SR)] = 0   # the music stops when it hurts
    n = 1800; duck = np.convolve(duck, np.ones(n)/n, "same").astype(np.float32); return out*duck
def riser(d=1.5):
    n = int(d*SR); t = np.arange(n)/SR; x = np.convolve(np.random.RandomState(4).randn(n), np.ones(5)/5, "same"); return ((x*.10+np.sin(2*np.pi*(70*t+60*t*t))*.12)*(t/d)**2.2).astype(np.float32)
def keys(d):
    """soft keyboards in the background"""
    r = np.random.RandomState(5); out = np.zeros(int(d*SR)+2000, np.float32)
    for at in np.cumsum(r.exponential(.11, int(d*8))):
        if at < d: n = 500; i = int(at*SR); out[i:i+n] += (r.randn(n)*np.exp(-np.arange(n)/70)*r.uniform(.006, .02)).astype(np.float32)
    return out

def is_beat(l): return not l.get("text")
def face_of(l): return l.get("face") or l.get("mood") or "neutral"

def plan(ep, cast, clips):
    """timeline: every scene, spoken line and silent beat gets a start and an end"""
    t = 0; scenes = []; i = 0
    for si, sc in enumerate(ep["scenes"]):
        s0 = t; t += .25 if not si and str(ep.get("id", "")) >= "011" else (.95 if sc.get("wide") or sc.get("card") and not si else .6) if sc["set"] == "office" else .45 if sc.get("card") or sc.get("note") else .2; lines = []
        for l in sc["lines"]:
            if is_beat(l):
                d = float(l.get("beat", 1.1)); f = int(d*FPS)+2; q = np.arange(f)/FPS; mv = bool(l.get("mouth")); lines.append(dict(l, gap=0, t0=t, t1=t+d, env=np.abs(np.sin(q*13)*np.sin(q*5+1))*mv, zc=.2+.2*np.sin(q*9), audio=None)); t += d; continue
            a = clips[i]; i += 1; d = len(a)/SR; f = int(d*FPS)+2; cut = lambda j: a[int(j*SR/FPS):int((j+1)*SR/FPS)+2]
            env = np.array([np.sqrt((cut(j)**2).mean()) if len(cut(j)) > 2 else 0 for j in range(f)]); env = env/(np.percentile(env, 92)+1e-6)
            zc = np.array([np.mean(np.abs(np.diff(np.sign(cut(j))))) if len(cut(j)) > 2 else 0 for j in range(f)])
            gap = l.get("pause", .16); lines.append(dict(l, gap=gap, t0=t, t1=t+d, env=np.clip(env, 0, 1.1), zc=zc, audio=a)); t += d+gap
        t += .1; scenes.append(dict(sc, t0=s0, t1=t, lines=lines))
    return scenes, t
def caption_chunks(l):
    ch = []
    for sent in re.findall(r"[^.!?]+[.!?]*", l["text"]):
        w = sent.split(); n = max(1, math.ceil(len(" ".join(w))/19)); goal = len(" ".join(w))/n; cur = []
        for i, x in enumerate(w):
            cur.append(x)
            if len(" ".join(cur)) >= goal-2 and len(" ".join(w[i+1:])) > 5: ch.append(" ".join(cur)); cur = []
        if cur: ch.append(" ".join(cur))
    if l.get("words") and len(l["words"]) == len(l["text"].split()) == sum(len(x.split()) for x in ch):   # measured on the recording
        out = []; i = 0
        for x in ch: n = len(x.split()); W = [l["t0"]+w for w in l["words"][i:i+n]]; i += n; out.append((l["t0"] if not out else W[0]-.05, 0, x, W))
        end = l["t1"]+min(l["gap"], .5); return [(a, out[j+1][0] if j+1 < len(out) else end, x, W) for j, (a, _, x, W) in enumerate(out)]
    tot = sum(len(x)+3 for x in ch); t = l["t0"]; out = []
    for x in ch:
        d = (l["t1"]-l["t0"])*(len(x)+3)/tot; out.append((t, t+d, x, None)); t += d
    out[-1] = (out[-1][0], l["t1"]+min(l["gap"], .5), out[-1][2], None); return out


def sc_x(sc): return INT[sc['cast'][0]][0]
GEST = {"sigh": "facepalm"}; HERO = {"proud", "excited", "angry", "smug"}; LOW = {"panic", "sad", "sigh", "cringe", "worried", "shocked"}
INT = {"migs": (-.9, .42), "bea": (1.2, -.45), "dan": (.3, .38), "rico": (2.5, -.40), "jopay": (-1.9, .46)}   # where each interview happens, and from which side it is filmed
ang = lambda a, b: math.atan2(b[0]-a[0], -(b[2]-a[2]))
wrap = lambda a: (a+math.pi) % (2*math.pi)-math.pi
clip = lambda x, m: max(-m, min(m, x))

def saturate(k): return np.array([[k+(1-k)*w if i == j else (1-k)*w for j, w in enumerate((.114, .587, .299))]+[0] for i in range(3)]+[[0, 0, 0, 1]], np.float32)
MIX = saturate(1.17)
def star(c, x, y, r, col):
    if r < 1: return
    for i in range(8): a = i*math.pi/4-math.pi/2; q = r if i % 2 == 0 else r*.36; (c.move_to if not i else c.line_to)(x+math.cos(a)*q, y+math.sin(a)*q)
    c.close_path(); D.fill(c, col, 6)
def heart(c, x, y, r, al):
    c.move_to(x, y+r); c.curve_to(x-r*1.7, y-r*.1, x-r*.9, y-r*1.25, x, y-r*.35); c.curve_to(x+r*.9, y-r*1.25, x+r*1.7, y-r*.1, x, y+r); c.close_path(); c.set_source_rgba(.94, .27, .40, al); c.fill_preserve(); c.set_source_rgba(*D.INK, al); c.set_line_width(5); c.stroke()

class Renderer:
    def __init__(s, ep, cast, scenes, total):
        s.ep, s.cast, s.sc, s.total = ep, cast, scenes, total; s.cache = {}
        for k, sc in enumerate(scenes): s.direct(sc, k)
    # ---- where people are (metres) and which way they sit
    def pos(s, sc, who, t=None):
        """(x, y, z) of the head, resting direction, standing?"""
        if sc["set"] == "interview": return (INT[who][0], G.HEADY, -3.7), INT[who][1]*.45, False
        if sc["set"] == "meeting": i = sc["cast"].index(who); return [((6.55, G.HEADY, 3.35), 0, False), ((5.50, G.HEADY, 1.75), math.pi/2, False), ((7.60, G.HEADY, 1.35), -math.pi/2, False)][i]
        if sc["set"] == "pantry": i = sc["cast"].index(who); return ([(-20.55, 1.60, -.02), (-19.45, 1.63, .02), (-20.0, 1.6, .85)][i], 0, True)
        at = (sc.get("stand") or {}).get(who)
        if at in G.SEAT and at != who:
            sd = -1 if at == "migs" else 1; x, z = G.SEAT[at][0]+sd*.86, G.SEAT[at][1]+.22
            if t is not None and sc["lines"][0]["who"] == who: z += (1-smooth((t-sc["t0"])/1.1))*2.6
            return (x, G.STANDY, z), -sd*1.0, True
        x, z = G.SEAT[who]; return (x, G.STANDY if who == "rico" else G.HEADY, z), 0, who == "rico"
    def room(s, sc): return {"office": (-5, 4.35, -6, 6.3), "interview": (-5, 4.35, -6, 6), "meeting": (4.75, 8.4, -1.1, 4.2), "pantry": (-22.2, -17.8, -2.45, 1.4)}[sc["set"]]
    # ---- the director: picks where the camera stands for every line
    def direct(s, sc, k):
        L = sc["lines"]; out = []; x0, x1, z0, z1 = s.room(sc); P = {w: s.pos(sc, w)[0] for w in sc["cast"]}; prev = None
        others = [] if sc["set"] != "office" else [(x, G.HEADY, z) for w, (x, z) in G.SEAT.items() if w not in sc["cast"]]+[(x, G.HEADY, z) for x, z in G.EXTRA]
        if sc.get("light") == "night": others = []
        def ok(p, tgt, keep=()):
            if not (x0 < p[0] < x1 and z0 < p[2] < z1): return False
            for q in others+[P[w] for w in P if w not in keep]:
                if math.dist((p[0], p[2]), (q[0], q[2])) < .48: return False
                d = (tgt[0]-p[0], tgt[2]-p[2]); n = math.hypot(*d); u = ((q[0]-p[0])*d[0]+(q[2]-p[2])*d[1])/n
                if .1 < u < n-.35 and abs((q[0]-p[0])*d[1]-(q[2]-p[2])*d[0])/n < .34: return False
            return True
        def heading(l):
            w = l["who"]; p, base, st = s.pos(sc, w); to = l.get("to") or next((x for x in sc["cast"] if x != w), None); f = face_of(l)
            if to and f not in ("camera", "sad", "sigh") and sc["set"] != "interview": return base+clip(wrap(ang(p, P[to])-base), 1.15)*.8
            return base
        def around(w, h, offs, dist, hgt, dy, fov=38, roll=0.):
            p = P[w]
            for o in offs+[.2, -.2, .5, -.5, .8, -.8, 1.1, -1.1, 0, 1.4, -1.4]:
                for dd in (dist, dist*.86):
                    a = h+o; q = (p[0]+math.sin(a)*dd, p[1]+hgt, p[2]-math.cos(a)*dd)
                    if ok(q, p, (w,)): return G.Cam(q, (p[0], p[1]-dy, p[2]), fov, roll*(1 if o > 0 else -1), dd)
            return G.Cam((p[0]+.3, p[1]+hgt, p[2]-dist), (p[0], p[1]-dy, p[2]), fov, roll, dist)
        def over(sp, li):
            a, b = P[li], P[sp]; d = (a[0]-b[0], a[2]-b[2]); n = math.hypot(*d); u = (d[0]/n, d[1]/n)
            for sd in ((1, -1) if u[0] < 0 else (-1, 1)):
                for back, side in ((.72, .40), (.85, .5), (.6, .55)):
                    q = (a[0]+u[0]*back-u[1]*side*sd, max(a[1], b[1])+.10, a[2]+u[1]*back+u[0]*side*sd)
                    if q[2] > a[2]+.9 and sc["set"] == "office": continue
                    if ok(q, b, (sp, li)): c = G.Cam(q, (b[0]*.80+a[0]*.20, b[1]-.14, b[2]*.80+a[2]*.20), max(25, min(44, 2*math.degrees(math.atan(960/(410*math.dist(q, b)/.3))))), 0, math.dist(q, b)); return c
            return None
        def deep(fr, bk):
            """fr close to the lens, bk behind them, both readable"""
            a, b = P[fr], P[bk]; d = (a[0]-b[0], a[2]-b[2]); n = math.hypot(*d); u = (d[0]/n, d[1]/n)
            for sd in (1, -1):
                for th in (.20, .32, .45, .1):
                    v = (u[0]*math.cos(th)-u[1]*math.sin(th)*sd, u[1]*math.cos(th)+u[0]*math.sin(th)*sd)
                    for r in (1.75, 1.5):
                        q = (a[0]+v[0]*r, a[1]+.06, a[2]+v[1]*r)
                        if ok(q, a, (fr, bk)): return G.Cam(q, (a[0]*.60+b[0]*.40, a[1]-.12, a[2]*.60+b[2]*.40), 44, 0, r)
            return None
        def wide(side=1):
            if sc["set"] == "meeting": return G.Cam((6.25 if side > 0 else 6.85, 1.9, -2.9), (6.55, 1.32, 1.9), 52, 0, 9)
            if sc["set"] == "pantry": return G.Cam((-18.6 if side > 0 else -21.4, 1.85, -3.6), (-20.0, 1.28, .1), 46, 0, 9)
            cx = sum(p[0] for p in P.values())/len(P); cz = sum(p[2] for p in P.values())/len(P); span = max(p[0] for p in P.values())-min(p[0] for p in P.values()); cx = (max(p[0] for p in P.values())+min(p[0] for p in P.values()))/2; D_ = max(4.2, (span/2+.42)/.275); return G.Cam((clip(cx+side*D_*.42, 4.2), 1.95, min(p[2] for p in P.values())-D_*.91), (cx, 1.36, cz), 50, 0, 9)
        def push(c, amt, dx=0.): return G.Cam((c.p[0]+(c.at[0]-c.p[0])*amt+c.rt[0]*dx, c.p[1]+(c.at[1]-c.p[1])*amt, c.p[2]+(c.at[2]-c.p[2])*amt+c.rt[2]*dx), c.at, c.fov, c.roll, c.focus*(1-amt) if c.focus < 8 else 9)
        side = 1 if k % 2 == 0 else -1
        if sc["set"] == "office" and L[0]["t0"]-sc["t0"] > .6: c = wide(side); out.append(dict(t=sc["t0"], a=c, b=push(c, .10, -.35*side), d=1.2, kind="wide", keep=set(sc["cast"])))
        for i, l in enumerate(L):
            w, f = l["who"], face_of(l); h = heading(l); to = l.get("to") if l.get("to") in sc["cast"] else next((x for x in sc["cast"] if x != w), None); kind = "close" if not i and sc is s.sc[0] and str(s.ep.get("id", "")) >= "011" else l.get("shot"); beat = is_beat(l); c = None; keep = {w}
            hgt, dy, roll = (-.26, .10, .035) if f in HERO else (.34, .13, 0) if f in LOW else (.05, .13, 0)
            if sc["set"] == "interview":
                a = INT[w][1]; big = (i % 2 == 1) or beat; p = P[w]; dd = 1.42 if big else 1.85; a2 = a*(1.0 if i % 2 == 0 else 1.35); q = (p[0]+math.sin(a2)*dd, p[1]+(.02 if not beat else -.05), p[2]-math.cos(a2)*dd); r = (math.cos(a2), math.sin(a2)); off = (-.10 if a > 0 else .10)*(.45 if big else 1)
                c = G.Cam(q, (p[0]+r[0]*off, p[1]-(.16 if not big else .12), p[2]+r[1]*off), 38, 0, dd)
                if i and not beat and not prev["beat"] and prev["kind"] == "int0": pass
                kind = "int"
            else:
                if not kind: kind = "deep" if l.get("call") else "close" if beat or not to else "over" if (prev is None or prev["who"] != w) and i % 3 != 1 else "close"
                if kind == "two": kind = "over" if i % 2 else "deep"
                if to and kind == "over": c = over(w, to); keep = {w, to}
                if to and (kind == "deep" or (kind == "over" and c is None)): c = deep(to, w) or deep(w, to); keep = {w, to}; kind = "deep"
                if kind == "wide": c = wide(-side); c = push(c, .06); keep = set(sc["cast"])
                if c is None:
                    kind = "close"; sg = 1 if (i+k) % 2 else -1
                    if prev and prev.get("sg") == sg and prev["who"] == w: sg = -sg
                    offs = {"camera": [.42*sg, .30*sg, -.42*sg], "sideeye": [.62*sg, -.62*sg], "suspicious": [.55*sg, -.55*sg]}.get(f, [.58*sg, .40*sg, -.55*sg]); c = around(w, h, offs, 1.42 if beat else 1.6, hgt, dy, 38, roll); prevsg = sg
            slow = push(c, (.24 if sc.get("cliff") else .13) if beat else .06, .05*side) if kind != "wide" else push(c, .10, .3*side)
            whip = bool(prev and prev["call"]); crash = bool(prev and prev["thud"] and beat)
            t = l["t0"]-.06 if i or out else sc["t0"]
            out.append(dict(t=t, a=c, b=slow, d=max(.9, l["t1"]-t), whip=whip, crash=crash, kind=kind, keep=keep)); prev = dict(who=w, call=l.get("call"), thud=l.get("sfx") == "thud", beat=beat, kind=kind, sg=locals().get("prevsg"))
        # anybody standing between the lens and the actor steps out of the picture
        for q in out:
            c = q["a"]; q["hide"] = set()
            for i, (x, z) in enumerate(G.EXTRA): s.block(c, (x, G.HEADY, z), q["kind"]) and q["hide"].add(i)
            for w, (x, z) in G.SEAT.items():
                if w not in sc["cast"] and s.block(c, (x, G.HEADY, z), q["kind"]): q["hide"].add(w)
        sc["shots"] = out
    def block(s, c, p, kind):
        v = c.v(p)
        if v[2] < (.5 if kind != "wide" else 1.0): return True
        if kind == "wide" or v[2] > c.focus-.3: return False
        x, y = c.scr(v); return abs(x-540) < 330*c.f/v[2]/1000+60
    def camera(s, sc, t):
        S = sc["shots"]; i = max(j for j, q in enumerate(S) if t >= q["t"] or j == 0); q = S[i]; u = t-q["t"]; c = G.lerp_cam(q["a"], q["b"], smooth(u/q["d"]) if q["d"] > 1.6 else min(1, u/q["d"])); blur = 0
        if q.get("whip") and i and u < .22: p = S[i-1]["b"]; e = smooth(u/.22); c = G.lerp_cam(p, c, e); blur = math.sin(math.pi*u/.22)*(1 if q["a"].at[0] > p.at[0] else -1)
        fl = next((l for l in reversed(sc["lines"]) if t >= l["t0"]), None); zz = RX.zoom(fl, t-fl["t0"], fl["t1"]-fl["t0"]+fl["gap"]) if fl else 1
        fov = c.fov*zz+(14*(1-ease(u/.22)) if q.get("crash") and u < .22 else 0); j = lambda a, b, k: (math.sin(t*a+k)*.6+math.sin(t*b+k*2)*.4)*.0045*math.dist(c.p, c.at)   # documentary hand-held feel
        return G.Cam(c.p, (c.at[0]+j(1.3, 2.9, 0), c.at[1]+j(1.7, 3.3, 2), c.at[2]), fov, c.roll+math.sin(t*.8)*.004, c.focus), blur, q
    # ---- the actors
    def state(s, sc, who, t):
        """(expression, where the attention goes) now and before, so faces and heads move instead of snapping"""
        inter = sc["set"] == "interview"; rest = "int" if inter else "lap"; ev = [(sc["t0"]-1, face_of(sc["lines"][0]) if inter else "deadpan" if who in ("migs", "dan") else "neutral", rest)]
        for l in sc["lines"]:
            other = l.get("to") if l.get("to") in sc["cast"] else next((x for x in sc["cast"] if x != l["who"]), None); f = face_of(l)
            if l["who"] == who: ev.append((l["t0"]-.08, f, "cam" if f == "camera" or l.get("look") == "cam" else rest if inter or not other else other))
            else:
                r = (l.get("react") or {}).get(who); pf = ev[-1][1]
                if is_beat(l): ev.append((l["t0"], r or pf, ev[-1][2]))
                else: ev.append((l["t0"]+.18, "neutral" if pf in ("camera", "sideeye", "eyeroll", "shocked", "panic", "sigh") and not r else pf, l["who"])); r and ev.append((l["t0"]+(l["t1"]-l["t0"])*.55, r, l["who"]))
        i = max(j for j, e in enumerate(ev) if t >= e[0]); return ev[i], ev[max(0, i-1)], t-ev[i][0]
    def actor(s, S, c, sc, who, t):
        cam = S.cam; (t0, face, tg), (_, pface, ptg), u = s.state(sc, who, t); p, base, stand = s.pos(sc, who, t); tocam = ang(p, cam.p); e = smooth(u/.26); inter = sc["set"] == "interview"
        F = act.lerp(act.FACE[pface], act.FACE[face], smooth(u/.2))
        def aim(k):
            """(head direction, body direction, up/down)"""
            if k == "cam": h = base+clip(wrap(tocam-base), 1.5); return h, base+clip(wrap(h-base), .8)*.35, 0
            if k == "int": return tocam-(.34 if INT[who][1] > 0 else -.34), base, 0
            if k == "lap" or k not in sc["cast"]: return base, base, .32
            q = s.pos(sc, k, t)[0]; d = wrap(ang(p, q)-base); d = d if abs(d) < 2.9 else abs(d); b = clip(d, 1.5)*.5; return base+b+clip(d-b, 1.15), base+b, clip((p[1]-q[1])*1.1, .5)
        A, B = aim(ptg), aim(tg)
        if face == "sideeye": B = (A[0], A[1], 0)
        if face == "camera": e = smooth((u-.12)/.42); F = act.lerp(act.FACE[pface], act.FACE["camera"], e)
        h = A[0]+wrap(B[0]-A[0])*e; b = A[1]+wrap(B[1]-A[1])*e; pit = A[2]+(B[2]-A[2])*e; relh, relb = wrap(h-tocam), wrap(b-tocam); lead = clip(wrap(B[0]-h)/.5, 1); look = [lead, pit*.9]
        if face == "sideeye":
            q = s.pos(sc, tg, t)[0] if tg in sc["cast"] else cam.p; sgn = 1 if wrap(ang(p, q)-h) >= 0 else -1
            if inter: sgn = -1 if INT[who][1] > 0 else 1
            F["lx"] = sgn*smooth((u-.08)/.25)*(-1 if u > .75 and inter else 1)
        if face == "eyeroll": F["lx"] = math.cos(min(1, u/.7)*math.pi)*-.8; F["ly"] = -math.sin(min(1, .2+u/.8)*math.pi)
        if face == "grin": F["mw"] += math.sin(t*31)*.03
        if face == "panic": look[0] += math.sin(t*9)*.7
        pop = math.sin(min(1, u/.35)*math.pi)*(1 if face in ("shocked", "panic") else .4) if t0 > sc["t0"] and face != pface else 0; m, wide, tk, ges, g = 0, .5, 0, None, 0
        for l in sc["lines"]:
            if l["who"] != who or not l["t0"]-.35 <= t < l["t1"]+.35: continue
            env = min(1, (t-l["t0"]+.35)/.3, (l["t1"]+.35-t)/.3)
            if l["t0"] <= t < l["t1"] and (not is_beat(l) or l.get("mouth")): j = int((t-l["t0"])*FPS); m = float(l["env"][min(j, len(l["env"])-1)]); m = 0 if m < .12 else m*(1.2 if l.get("call") or face_of(l) in ("angry", "excited", "shocked") else 1); wide = min(1, float(l["zc"][min(j, len(l["zc"])-1)])*3); tk = max(0, min(1, (t-l["t0"])/.15, (l["t1"]-t)/.15))
            gn = l.get("gesture") or ("call" if l.get("call") else GEST.get(face_of(l)))
            if gn: ges, g = gn, max(g, env)
        sd = sum(map(ord, who)); ph = (t+sd*.37) % 3.1; blink = 1 if ph < .1 and face not in ("camera", "shocked") or face == "camera" and 1.0 < u < 1.12 else 0
        if stand and u < 9 and (sc.get("stand") or {}).get(who) and t-sc["t0"] < 1.1 and sc["lines"][0]["who"] == who: p = (p[0], p[1]+abs(math.sin((t-sc["t0"])*8))*.035, p[2])
        mom = moment(sc, who, t)
        if mom: wq = smooth(mom[1]/.2); relh += (clip(relh, .8)-relh)*wq; relb += (clip(relb, .7)-relb)*wq   # a reaction is always seen from the front
        s.put(S, c, who, p, t, F, relh, relb, m, wide, tk, look, pit-cam.pitch*.9, blink, pop, ges, g, stand, sd, mom=mom)
    def put(s, S, c, k, p, t, F, relh, relb, m=0, wide=.5, tk=0, look=(0, 0), pit=0, blink=0, pop=0, ges=None, g=0, stand=False, sd=0, extra=None, mom=None):
        """draw one person into the 3D scene with light and shade on them"""
        cam = S.cam; v = cam.v(p)
        if v[2] < .3: return
        x, y = cam.scr(v); q = cam.f/v[2]/1000; R = 460*q; po = RX.pose(*mom, t) if mom else None; R *= 2.2 if po else 1.35 if ges in RX.BOTH else 1; hx, hy = x, y
        if x < -R or x > W+R or y < -900*q or y > H+420*q: return
        c.save(); c.rectangle(max(-20, x-R), max(-20, y-(760 if po or ges in RX.BOTH else 420)*q), min(W+40, 2*R), min(H+40, (2560 if stand else 2100 if po else 1680 if ges in RX.BOTH else 1320)*q)); c.clip(); c.push_group()
        if po:
            dx, dy, a, sx, sy, pv = po; c.translate(x+dx*q, y+(dy+pv)*q); c.rotate(a); c.scale(sx, sy); c.translate(-x, -y-pv*q); hx, hy = x+(dx+math.sin(a)*pv*sy)*q, y+(dy+pv-math.cos(a)*pv*sy)*q
        if extra is not None:
            c.translate(x, y); c.rotate(cam.roll); c.scale(q, q)
            if abs(relh) < 1.0: act.extra(c, 0, -20, 1, extra, t, clip(relh/.9, 1))
            else: c.scale(1 if relh > 0 else -1, 1); V.extra_view(c, extra, t, relh, 0); c.scale(1 if relh > 0 else -1, 1)
        else: V.person(c, k, x, y, q, t, F, relh, relb, cam.pitch, m, wide, tk, look, pit, blink, pop, ges, g, stand, cam.roll, sd); c.translate(x, y); c.scale(q, q); s.wear.get(k) == "ring" and PL.ring(c, t)
        c.set_operator(cairo.OPERATOR_ATOP); tn = RX.tint(*mom) if mom else None
        if tn: c.set_source_rgba(*tn[0], tn[1]); c.paint(); mom[0].get("move") == "stone" and RX.cracks(c, mom[1]); c.set_operator(cairo.OPERATOR_ATOP)
        lx = -(G.LIGHT[0]*cam.rt[0]+G.LIGHT[2]*cam.rt[2]); sg = 1 if lx >= 0 else -1; gr = cairo.LinearGradient(-300*sg, -120, 300*sg, 160); shade = (.10, .06, .28)
        for o, a in ((0, 0), (.555, 0), (.575, .11), (.80, .15), (1, .24)): gr.add_color_stop_rgba(o, *shade, a)
        c.set_source(gr); c.paint(); gr = cairo.LinearGradient(0, 130, 0, 300)
        gr.add_color_stop_rgba(0, *shade, 0); gr.add_color_stop_rgba(.25, *shade, .15); gr.add_color_stop_rgba(1, *shade, 0); c.set_source(gr); c.paint(); gr = cairo.LinearGradient(-300*sg, -60, -40*sg, 0); gr.add_color_stop_rgba(0, 1, .97, .85, .26); gr.add_color_stop_rgba(.45, 1, .97, .85, .07); gr.add_color_stop_rgba(1, 1, 1, 1, 0); c.set_source(gr); c.paint()
        if S.light == "dusk": c.set_source_rgba(1, .55, .25, .07); c.paint()
        if S.light == "night":
            c.set_source_rgba(.06, .09, .30, .12 if S.lit else .40); c.paint(); gr = cairo.RadialGradient(0, 330, 20, 0, 200, 430); gr.add_color_stop_rgba(0, .65, .88, 1, .06 if S.lit else .40); gr.add_color_stop_rgba(1, .65, .88, 1, 0); c.set_source(gr); c.paint()
        hz = min(.42, max(0, (v[2]-2.6)*.045))
        if hz: c.set_source_rgba(*S.haze, hz); c.paint()
        c.set_operator(cairo.OPERATOR_OVER); pat = c.pop_group()
        if mom: c.save(); c.reset_clip(); RX.behind(c, mom[0], hx, hy, q, mom[1], mom[2], t); c.restore()
        if extra is None and v[2] < 3.4:
            c.set_source_rgb(*D.INK); o = 6.5
            for dx, dy in ((o, 0), (-o, 0), (0, o), (0, -o), (.7*o, .7*o), (-.7*o, .7*o), (.7*o, -.7*o), (-.7*o, -.7*o)): c.save(); c.translate(dx, dy); c.mask(pat); c.restore()
        c.set_source(pat); c.paint(); c.restore()
        if extra is None: s.heads[k] = (hx, hy, q)
    # ---- one picture
    def stage(s, c, sc, t, cam, shot):
        light = sc.get("light", "day"); real = light; kind = sc["set"]
        if kind == "interview" and light == "night": light = "dusk"
        S = G.Scene(cam, light, lit=light == 'night' and kind in ('meeting', 'pantry')); S.t = t; s.wear = sc.get("wear", {}); s.heads = {}; hide = shot["hide"]; tag = lambda p, fn, bias=0: S.add(p, fn, bias)
        def bystander(w, p, stand, face_to=None):
            sd = sum(map(ord, w)); h = math.sin(t*.4+sd)*.22; pt = .3
            if face_to: h = clip(wrap(ang(p, face_to[0])), 1.9)*face_to[1]+h*(1-face_to[1]); pt = .3*(1-face_to[1])
            tc = ang(p, cam.p); tag((p[0], .8, p[2]), lambda q, a=(w, p, wrap(h-tc), wrap(-tc), pt, sd, stand): s.put(S, q, a[0], a[1], t, act.FACE["neutral"], a[2], a[3], look=(0, .6), pit=a[4]-cam.pitch*.9, blink=1 if (t+a[5]*.3) % 3.4 < .1 else 0, stand=a[6], sd=a[5]), .05)
        if sc.get("place") == "beach":
            hp = s.pos(sc, sc["cast"][0])[0]; shell = lambda q: (PL.beach(q, -540*math.sin(ang(hp, cam.p))*.5, t),)
            def chair(q): v = cam.v(hp); PL.deckchair(q, *cam.scr(v), cam.f/v[2]/1000)
            tag((hp[0], .8, hp[2]+.4), chair, -.2)
        elif kind in ("office", "interview"):
            call = next((l for l in sc["lines"] if l.get("call") and l["t0"]+.2 <= t < l["t1"]+1.8), None); att = (s.pos(sc, call["who"])[0], smooth((t-call["t0"]-.2)/.3)) if call else None
            for i, (x, z) in enumerate(G.EXTRA):
                full = light != "night" or i == 6
                if math.dist((x, z-.56), (cam.p[0], cam.p[2])) > .75:
                    tag((x, .7, z-.56), lambda q, x=x, z=z, i=i: G.desk(S, q, x, z, None, i))
                    if math.dist((x, z-.56), (cam.p[0], cam.p[2])) > 1.1: tag((x, .8, z-.56), lambda q, x=x, z=z, i=i: G.deskstuff(S, q, x, z, None, i), .03)
                if i in hide or (kind == "interview" and z < .5 and abs(x-sc_x(sc)) < 0): continue
                tag((x, .6, z+.05), lambda q, x=x, z=z: G.chair(S, q, x, z)); tag((x, .8, z+.30), lambda q, x=x, z=z: G.chairback(S, q, x, z))
                if full:
                    p = (x, G.HEADY, z); tc = ang(p, cam.p); h = math.sin(t*.35+i*1.7)*.3
                    if att: h = h*(1-att[1])+clip(wrap(ang(p, att[0])), 2.0)*att[1]
                    tag((x, .8, z), lambda q, p=p, i=i, r=wrap(h-tc): s.put(S, q, None, p, t, None, r, r, extra=i), .05)
            for w, (x, z) in G.SEAT.items():
                st = w == "rico"; tag((x, .7, z-.56), lambda q, x=x, z=z, w=w, st=st: G.desk(S, q, x, z, w, 0, st)); tag((x, .8, z-.56), lambda q, x=x, z=z, w=w, st=st: G.deskstuff(S, q, x, z, w, 0, st), .03)
                if not st: tag((x, .6, z+.05), lambda q, x=x, z=z: G.chair(S, q, x, z)); (w in hide) or tag((x, .8, z+.30), lambda q, x=x, z=z: G.chairback(S, q, x, z))
                if w not in sc["cast"] and w not in hide and light != "night": bystander(w, (x, G.STANDY if st else G.HEADY, z), st, att)
            G.signs(S)
            tag((-4.5, .5, 5.9), lambda q: G.sprite(S, q, (-4.5, 0, 5.9), lambda k: G.plant(k, 3.2))); tag((4.1, .5, -2.4), lambda q: G.sprite(S, q, (4.1, 0, -2.4), lambda k: G.plant(k, 3.2)))
            shell = lambda q: G.office_shell(S, q)
            if kind == "interview":
                def pane(q):
                    S.poly(q, [(-5.2, 0, -2.75), (4.5, 0, -2.75), (4.5, 2.9, -2.75), (-5.2, 2.9, -2.75)], "#EAF3F7", (0, 0, -1), 0, cull=False, alpha=.20, tone=False)
                    for x in (-4.2, -2.6, -1.0, .6, 2.2, 3.8): S.box(q, x+.12, 0, -2.75, .05, 2.9, .05, "#5B6478", 1.6)
                    for y in (.9, 2.3): S.box(q, -.3, y, -2.75, 9.6, .05, .05, "#5B6478", 1.4)
                    for i in range(7): S.box(q, -.3, 2.33+i*.075, -2.80, 9.4, .05, .02, "#EADFCB", 1.0)
                tag((sc_x(sc), .8, -2.75), pane); x = sc_x(sc); a = INT[sc["cast"][0]][1]; tag((x-math.copysign(.95, a), .5, -3.05), lambda q: G.sprite(S, q, (x-math.copysign(.95, a), .0, -3.05), lambda k: G.plant(k, 2.6)))
                yb = s.pos(sc, sc["cast"][0])[1]; tag((x, .8, -3.43), lambda q: G.chairback(S, q, x, -3.7, 0, "#8A4B3A")); tag((x, .6, -3.65), lambda q: G.chair(S, q, x, -3.7, "#8A4B3A"))
        elif kind == "meeting":
            shell = lambda q: G.warroom(S, q)
            tag((4.55, .8, 1.5), lambda q: (S.poly(q, [(4.55, 0, -1.3), (4.55, 0, 4.4), (4.55, 2.9, 4.4), (4.55, 2.9, -1.3)], "#BFD3E8" if light != "night" else "#1D2756", (1, 0, 0), 2), [S.poly(q, [(4.56, 0, z-.03), (4.56, 0, z+.03), (4.56, 2.9, z+.03), (4.56, 2.9, z-.03)], "#5B6478", (1, 0, 0), 1.4) for z in (-1.2, .1, 1.5, 2.9, 4.3)], [S.poly(q, [(4.56, .95+i*.17, -1.2), (4.56, .95+i*.17, 4.3), (4.56, 1.03+i*.17, 4.3), (4.56, 1.03+i*.17, -1.2)], "#E3E9F4", (1, 0, 0), .8) for i in range(9)]), -9)
            def table(q):
                S.shadow(q, 6.55, 1.4, .95, 1.75); S.box(q, 6.55, 0, 1.4, .5, .66, 1.9, "#6B432C"); S.box(q, 6.55, .66, 1.4, 1.35, .07, 3.0, "#A06A45")
                S.box(q, 6.55, .73, 1.6, .30, .05, .22, "#33303D"); [S.poly(q, [(x-.13, .735, z-.18), (x+.13, .735, z-.18), (x+.13, .735, z+.18), (x-.13, .735, z+.18)], "#ffffff", (0, 1, 0), 1.5) for x, z in ((6.15, 1.8), (6.95, 1.3), (6.5, 2.55))]
            tag((6.55, .8, 1.4), table, -.2); [tag((x, .8, z), lambda q, x=x, z=z, cc=cc: G.sprite(S, q, (x, .73, z), lambda k: G.cup(k, cc)), .1) for x, z, cc in ((6.2, 2.25, "#F0544F"), (7.0, 1.75, "#1FA39A"), (6.85, .2, "#ffffff"))]
            for x, z, fn in ((6.75, 2.35, P.laptopback), (6.1, .75, P.donuts), (6.98, 2.1, P.bottle), (6.12, 1.95, P.bottle), (6.05, 1.15, P.milktea), (7.02, .8, lambda k: P.papers(k, 9)), (7.0, 1.25, lambda k: P.can(k, "#FFD84D", "GISING"))): tag((x, .8, z), lambda q, x=x, z=z, fn=fn: G.sprite(S, q, (x, .73, z), fn), .1)
            for i in range(9): tag((8.5, .8, -.6+i*.01), lambda q, i=i: S.label(q, (8.56, 1.95-(i//3)*.22, -.05-(i % 3)*.22), (0, 0, -1), (0, 1, 0), (-1, 0, 0), .16, .16, lambda g: (D.rr(g, -500, -500, 1000, 1000, 20), D.fill(g, ("#FFF1A8", "#F7A8C0", "#9ADBF2")[i % 3], 40), [(D.rr(g, -340, -250+j*220, 640-j*120, 70, 10), D.fill(g, "#33303D", 0)) for j in range(3)])), 0)
            for x, z, a in ((6.55, 3.35, 0), (5.5, 1.75, math.pi/2), (7.6, 1.35, -math.pi/2), (5.5, .55, math.pi/2), (7.6, 2.6, -math.pi/2)): tag((x-math.sin(a)*.27, .8, z+math.cos(a)*.27), lambda q, x=x, z=z, a=a: G.chairback(S, q, x, z, a))
        else:
            shell = lambda q: G.pantry(S, q); tag((-20, .8, -.75), lambda q: G.island(S, q))
            def wave(g): D.rr(g, -250, -270, 500, 270, 18); D.fill(g, "#E9EEF4", 10); D.rr(g, -225, -240, 320, 205, 10); D.fill(g, "#FFD98A" if int(t*2) % 2 else "#33303D", 7); D.ell(g, 170, -190, 26, 26); D.fill(g, "#33303D", 0); D.rr(g, -210, -225, 290, 60, 6); D.fill(g, "#FFF1A8", 5); D.text(g, "BAWAL ISDA", -65, -183, 40, "#D63F3C")
            tag((-20.35, .8, 1.5), lambda q: G.sprite(S, q, (-20.35, .93, 1.5), wave)); tag((-17.95, .8, 1.2), lambda q: G.sprite(S, q, (-17.95, 0, .9), P.dispenser))
            for x, fn in ((-20.95, P.donuts), (-20.45, P.noodles), (-19.1, P.bottle), (-18.95, P.tissue)): tag((x, .95, -.7), lambda q, x=x, fn=fn: G.sprite(S, q, (x, .95, -.72), fn), .05)
            [tag((x, .95, -.7), lambda q, x=x, cc=cc: G.sprite(S, q, (x, .95, -.72), lambda k: (G.cup(k, "#ffffff"), k.rectangle(-22, -62, 44, 14), D.fill(k, cc, 0))), .05) for x, cc in ((-19.62, "#F0544F"), (-19.42, "#1FA39A"))]
        for w in sc["cast"]:
            p = s.pos(sc, w, t)[0]; tag((p[0], .8, p[2]), lambda q, w=w: s.actor(S, q, sc, w, t), .06)
        S.render(c, shell)
        if sc.get("cliff"):   # last scene: the room closes in
            e = smooth((t-sc["t0"])/max(1, sc["t1"]-sc["t0"])); gr = cairo.RadialGradient(540, 760, 260, 540, 860, 1050); gr.add_color_stop_rgba(0, .02, .01, .10, 0); gr.add_color_stop_rgba(1, .02, .01, .10, .35+.45*e); c.set_source(gr); c.paint()
        # air: window glow, vignette
        if light != "night": gr = cairo.LinearGradient(W*.1, 0, W*.75, H*.8); a = .10 if light == "day" else .15; gr.add_color_stop_rgba(0, *((1, .98, .88) if light == "day" else (1, .68, .36)), a); gr.add_color_stop_rgba(1, 1, .8, .6, 0); c.set_source(gr); c.paint()
        gr = cairo.RadialGradient(540, 820, 520, 540, 960, 1250); gr.add_color_stop_rgba(0, 0, 0, .1, 0); gr.add_color_stop_rgba(1, .04, .02, .16, .26 if light != "night" or S.lit else .5); c.set_source(gr); c.paint()
    def frame(s, t):
        im = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(im); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        if t >= s.total: s.end(c, t-s.total); return im
        k = next(i for i, x in enumerate(s.sc) if t < x["t1"]); sc = s.sc[k]; line = next((l for l in reversed(sc["lines"]) if t >= l["t0"]), None); cut = line and line.get("cut")
        if cut and cut["kind"] in ("splash", "versus"):
            u = t-line["t0"]
            if cut["kind"] == "versus": gags.versus(c, cut, u, t)
            else:
                j = min(int(u*FPS), len(line["env"])-1); m = float(line["env"][j]) if t < line["t1"] else 0; F = dict(act.FACE[face_of(line)]); gags.splash(c, cut, line, u, t, F, 0 if m < .12 else m, min(1, u/.15) if t < line["t1"] else 0)
            s.overlay(c, sc, line, t, t-sc["t0"], k, True); return im
        near = next((l for l in reversed(sc["lines"]) if t >= l["t0"]-.12), None); near = near if near and is_beat(near) and near.get("closeup") else line
        cu = near and is_beat(near) and near.get("closeup")
        if cu:   # a frozen moment first, then the big face, then (sometimes) back to the room
            u = t-near["t0"]; d = near["t1"]-near["t0"]+near["gap"]; stop = d-(.16 if near.get("fx") == "soul" else .02)
            if cu["at"] <= u < cu["to"]: CU.show(c, near, u-cu["at"]); s.overlay(c, sc, near, t, t-sc["t0"], k, True); return im
            if u >= cu["to"] and u > stop+.001: return s.frame(near["t0"]+stop)   # hold the last pose until the scene ends
            if u < cu["at"]:
                old = dict(near); near["face"] = cu.get("pre", "deadpan"); [near.pop(q, None) for q in ("move", "fx", "gesture", "closeup", "label")]
                try: return s.frame(t)
                finally: near.clear(); near.update(old)
        cam, blur, shot = s.camera(sc, t); s.stage(c, sc, t, cam, shot)
        if abs(blur) > .1:   # whip-pan streaks
            im.flush(); a = np.frombuffer(im.get_data(), np.uint8).reshape(H, W, 4); n = int(abs(blur)*150) | 1; b = cv2.blur(a, (n, 1)); c.save(); c.set_source_surface(cairo.ImageSurface(cairo.FORMAT_RGB24, W, H, data=bytearray(b.tobytes()), stride=W*4)); c.paint(); c.restore()
        s.grade(im)
        if line and line.get("fx") == "bw":
            im.flush(); a = np.frombuffer(im.get_data(), np.uint8).reshape(H, W, 4); b = RX.colour(a, line, t-line["t0"], line["t1"]-line["t0"]+line["gap"])
            if b is not None: np.copyto(a, b); im.mark_dirty()
        line = next((l for l in reversed(sc["lines"]) if t >= l["t0"]), None); sc["set"] in ("office", "interview", "pantry") and gags.air(c, t, light if (light := sc.get("light", "day")) != "night" or sc["set"] != "interview" else "dusk"); s.fx(c, sc, line, t)
        if cut and cut["kind"] == "chat": gags.chat(c, cut, s.cast, t-line["t0"], t)
        s.overlay(c, sc, line, t, t-sc["t0"], k)
        if os.environ.get("MUTE_VOICES"): D.text(c, "VISUAL TEST: WALA PANG BOSES", 540, 1880, 30, "#ffffff", outline=8)
        return im
    LUT = np.clip(255*(lambda x: x+.15*(x-.5)*(1-(2*x-1)**2)+.012)(np.arange(256)/255.), 0, 255).astype(np.uint8)
    MIX = MIX
    def grade(s, im):
        """richer colour, a little contrast, glow around bright windows"""
        im.flush(); a = np.frombuffer(im.get_data(), np.uint8).reshape(H, W, 4); b = cv2.LUT(cv2.transform(a, s.MIX), s.LUT)
        g = cv2.resize(b, (W//8, H//8), interpolation=cv2.INTER_AREA); g = cv2.subtract(g, np.full_like(g, 196)); g = cv2.GaussianBlur(g, (0, 0), 7); b = cv2.addWeighted(b, 1, cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR), 1.0, 0)
        np.copyto(np.frombuffer(im.get_data(), np.uint8).reshape(H, W, 4), b); im.mark_dirty()
    def dots(s, c):
        for y in range(0, H+30, 26):
            for x in range(0, W+30, 26):
                xx = x+(13 if (y//26) % 2 else 0); d = max(0, math.hypot((xx-540)/760, (y-900)/1180)-.80)
                if d > 0: c.new_sub_path(); c.arc(xx, y, min(10, 26*d), 0, 7)
        c.set_source_rgba(.13, .08, .30, .20); c.fill()
    def fx(s, c, sc, line, t):
        """comic-book reactions around the head: speed lines, veins, dots, sparkles, and hand-written labels"""
        if "dots" not in s.cache: s.cache["dots"] = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); s.dots(cairo.Context(s.cache["dots"]))
        c.set_source_surface(s.cache["dots"]); c.paint()
        if not line: return
        w = line["who"]; f = face_of(line); u = t-line["t0"]; dur = line["t1"]-line["t0"]+line["gap"]; h = s.heads.get(w); boil = int(t*9); rn = np.random.RandomState(boil % 7+3); TAU = 2*math.pi
        hit = next((l for l in sc["lines"] if l.get("sfx") == "thud" and 0 <= t-(l["t0"] if is_beat(l) else l["t1"]-.05) < .30), None)
        if hit:   # impact frame
            e = t-(hit["t0"] if is_beat(hit) else hit["t1"]-.05); hx, hy = (h[0], h[1]) if h else (540, 800); s.lines(c, hx, hy, 330, rn, "#ffffff", .95*(1-e/.30), 34)
            if e < .07: c.set_source_rgba(1, 1, 1, .55); c.paint()
        if h:
            x, y, q = h; hw = D.SPEC[w]["hw"]*q; hh = D.SPEC[w]["hh"]*q; pop = max(.01, min(1, u/.14)); pop = pop*(1+.35*math.sin(min(1, u/.28)*math.pi)); big = max(.55, min(1.5, q/1.35)); side = 1 if x < 600 else -1; ax, ay = x+side*(hw+70*big), y-hh*.95
            def at(px, py, fn, rot=0.): c.save(); c.translate(px+rn.uniform(-2, 2), py+rn.uniform(-2, 2)); c.rotate(rot+rn.uniform(-.03, .03)); c.scale(pop*big, pop*big); fn(); c.restore()
            bang = lambda z, col="#FFD84D", size=150: (D.text(c, z, 0, 0, size, col, font="Bangers", bold=False, outline=26))
            if q > .5:
                if f in ("shocked", "panic"):
                    s.lines(c, x, y, hh*1.75, rn, "#22192B", .55*max(0, 1-u/.7), 40); at(ax, ay, lambda: bang("!!" if f == "panic" else "!?", "#F0544F"), .16*side)
                if f == "angry": at(x-side*hw*.72, y-hh*.86, lambda: [(c.move_to(a*8, b*30), c.curve_to(a*8, b*9, a*9, b*8, a*30, b*8), D.stroke(c, 17), c.move_to(a*8, b*30), c.curve_to(a*8, b*9, a*9, b*8, a*30, b*8), D.stroke(c, 9, "#F0344F")) for a in (-1, 1) for b in (-1, 1)])
                if f == "camera" and is_beat(line):
                    for i in range(3):
                        if u > .28+i*.22: D.ell(c, ax-side*10+(i-1)*44*big, ay, 15*big, 15*big); D.fill(c, "#ffffff", 7)
                if f == "suspicious": at(ax, ay, lambda: bang("?", "#8FD3F4", 140), .14*side)
                if f in ("excited", "proud"):
                    for i in range(6): a = i*1.047+.3; rr = hh*(1.45+.10*math.sin(t*6+i)); star(c, x+math.cos(a)*rr*.92, y-hh*.15+math.sin(a)*rr, (26 if i % 2 else 18)*big*pop, "#FFD84D")
                if f == "shy" and not line.get("label"):
                    for i in range(3): k = (u*.55+i*.33) % 1; heart(c, x+side*(hw*.95+i*26*big)+math.sin(k*6+i)*12, y-hh*.35-k*230*big, (30-k*8)*big, 1-k)
                if f in ("sigh", "eyeroll") and u > .15: k = min(1, (u-.15)/.8); [(D.ell(c, x+side*(hw*.9+60*k*big+i*34*big), y+hh*.35-i*14*big, (24-i*5)*big*(.6+k), (19-i*4)*big*(.6+k)), c.set_source_rgba(1, 1, 1, .85*(1-k)), c.fill()) for i in range(3)]
            if line.get("fx"): RX.front(c, line, x, y, q, hw, hh, u, dur, t)
            lab = line.get("label"); k0 = sc is s.sc[0] and t < 2.6
            if lab and u > .35:
                e = max(.01, min(1, (u-.35)/.16)*min(1, max(0, (dur-u)/.12))); L = lab.split("|"); size = 74; c.select_font_face("Patrick Hand", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size); wd = max(c.text_extents(z)[4] for z in L)
                lx = min(W-wd/2-50, max(wd/2+50, x+side*(hw+150))); ly = max(480 if k0 else 375 if sc.get("card") and t-sc["t0"] < 2 else 250, y-hh-150-(len(L)-1)*70); c.save(); c.translate(lx, ly); c.rotate(-.05*side); c.scale(e*(1+.12*math.sin(e*math.pi)), e*(1+.12*math.sin(e*math.pi)))
                for i, z in enumerate(L): D.text(c, z, 0, i*72, size, "#ffffff", font="Patrick Hand", bold=False, outline=20)
                c.restore()
                if e > .9:
                    a0 = (lx-side*20, ly+(len(L)-1)*72+34); a1 = (x+side*hw*.72, y-hh*1.02); mx, my = a0[0]+side*30, (a0[1]+a1[1])/2+14; an = math.atan2(a1[1]-my, a1[0]-mx)
                    for lw, col in ((19, D.INK), (9, (1, 1, 1))):
                        c.move_to(*a0); c.curve_to(mx, my, mx, my, *a1)
                        for d in (2.6, -2.6): c.move_to(*a1); c.line_to(a1[0]+math.cos(an+d)*30, a1[1]+math.sin(an+d)*30)
                        D.stroke(c, lw, col)
        df = line.get("define")
        if df:   # the office dictionary
            word, kind, mean = df.split("|"); e = max(.01, ease(u/.22)*(1-ease((u-dur+.16)/.14))); c.save(); c.translate(540, 1262+(1-e)*760); c.rotate(-.018)
            D.rr(c, -440+12, -150+14, 880, 300, 22); D.fill(c, D.INK, 0); D.rr(c, -440, -150, 880, 300, 22); D.fill(c, "#FFF9EA", 9); D.rr(c, -440, -150, 26, 300, 10); D.fill(c, s.cast[w]["color"], 6)
            n = D.text(c, word, -385, -62, 78, "#22192B", font="Bangers", bold=False, anchor="l"); D.text(c, kind, -385+n+22, -66, 40, "#7b7488", font="Patrick Hand", bold=False, anchor="l")
            for i, z in enumerate(mean.split("/")): D.text(c, z.strip(), -385, 18+i*70, 64, "#D63F3C" if i else "#22192B", font="Patrick Hand", bold=False, anchor="l")
            c.restore()
    def lines(s, c, x, y, r0, rn, col, al, n):
        if al <= .02: return
        for i in range(n):
            a = (i+rn.uniform(-.35, .35))/n*2*math.pi; r1 = r0*rn.uniform(1.0, 1.35); wd = rn.uniform(.012, .034); c.move_to(x+math.cos(a)*r1, y+math.sin(a)*r1); c.line_to(x+math.cos(a-wd)*2300, y+math.sin(a-wd)*2300); c.line_to(x+math.cos(a+wd)*2300, y+math.sin(a+wd)*2300); c.close_path()
        c.set_source_rgba(*D.rgb(col), al); c.fill()
    def overlay(s, c, sc, line, t, lt, k, cut=False):
        if sc.get("warning"): gags.warning(c, sc["warning"], lt, max(.7, sc["lines"][0]["t0"]-sc["t0"]))
        h = sc.get("hud")
        if h and not cut and not (line and line.get("cut")) and not (k == 0 and t < 2.6) and not (sc.get("card") and lt < 2):
            pts = [l["t0"] for l in sc["lines"] if l["who"] != h["who"] or is_beat(l)]; n = len(pts); a, b = h["from"], h["to"]; v = float(a); hurt = 0
            for i, p in enumerate(pts):
                if t >= p: x0, x1 = a+(b-a)*i/n, a+(b-a)*(i+1)/n; v = x0+(x1-x0)*ease((t-p)/.35); hurt = max(0, 1-(t-p)/.45)
            gags.meter(c, h, v, hurt)
        if k == 0 and t < 2.6:  # hook title
            e = ease(t/.2) if t < 2.3 else 1-ease((t-2.3)/.25); c.save(); c.translate(540, 235); c.scale(e+1e-3, e+1e-3); c.rotate(-.025)
            q = s.ep["title"].upper(); c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(66); w = c.text_extents(q)[4]; f = min(1, 860/w)
            D.rr(c, -w*f/2-44, -72, w*f+88, 124, 22); D.fill(c, "#FFD84D", 8); D.text(c, q, 0, 16, 66*f, "#22192B"); c.restore()
        elif sc.get("card") and lt < 2.0:
            s.pill(c, sc["card"], 112 if cut or any((l.get("cut") or {}).get("kind") == "chat" and l["t0"]-.3 <= t < l["t1"]+l["gap"]+.3 for l in sc["lines"]) else 250, "#22192B", "#ffffff", min(ease(lt/.18), 1-ease((lt-1.75)/.25)))
        if k == 0 and sc.get("card") and t < 2.6: s.pill(c, sc["card"], 345, "#22192B", "#ffffff", ease((t-.15)/.2)*(1-ease((t-2.3)/.25)), 40)
        if sc.get("note") and lt > (2.7 if k == 0 else .5):  # laptop notification
            e = ease((lt-.5)/.25); c.save(); c.translate(0, (1-e)*-260-190*smooth((lt-2.1)/.3)); D.rr(c, 110, 330, 860, 150, 28); D.fill(c, "#ffffff", 8); D.ell(c, 190, 405, 42, 42); D.fill(c, "#1FA39A", 6)
            D.poly(c, (170, 406), (185, 423), (212, 387), close=False); D.stroke(c, 10, "#ffffff"); a, _, b = sc["note"].partition(": ")
            D.text(c, a, 256, 392, 38, "#6b7080", anchor="l"); c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(54); D.text(c, b, 256, 450, 54*min(1, 680/c.text_extents(b)[4]), "#22192B", anchor="l"); c.restore()
        if sc["set"] == "interview" and not cut:
            p = s.cast[sc["cast"][0]]; e = ease((lt-.1)/.3); c.save(); c.translate((1-e)*-700, 0); D.rr(c, -30, 1330, 520, 128, 20); D.fill(c, p["color"], 7)
            D.text(c, p["name"], 60, 1392, 56, "#ffffff", anchor="l", outline=8); D.text(c, p["role"], 60, 1438, 36, "#ffffff", anchor="l", outline=6); c.restore()
        if line and line.get('text'):
            for a, b, x, wt in caption_chunks(line):
                if a <= t < b:
                    e = .86+.14*ease((t-a)/.1); col = s.cast[line["who"]]["color"]; big = 1.28 if line.get("call") else 1; e *= big; c.save(); c.translate(540, 1548); c.scale(e, e); size = 78 if len(x) < 20 else 64
                    c.set_line_join(cairo.LINE_JOIN_ROUND); words = x.split(); c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size); sp = c.text_extents("n n")[4]-c.text_extents("nn")[4]; ww = [c.text_extents(q)[4] for q in words]; x0 = -(sum(ww)+sp*(len(words)-1))/2
                    tot = sum(len(q)+1 for q in words); now = max(0, min(.999, (t-a)/max(.05, min(b, line["t1"])-a)))*tot; acc = 0; D.text(c, x, 0, 0, size, "#ffffff", outline=22)
                    for j, (q, wq) in enumerate(zip(words, ww)): on = wt[j]-.03 <= t < (wt[j+1]-.03 if j+1 < len(wt) else 1e9) if wt else acc <= now < acc+len(q)+1; acc += len(q)+1; on and D.text(c, q, x0, 0, size, "#FFD84D", anchor="l"); x0 += wq+sp
                    c.restore()
                    D.rr(c, 470, 1580, 140, 12, 6); D.fill(c, col, 0)
    def pill(s, c, q, y, bg, fg, e, size=52):
        if e <= .005: return
        c.save(); c.translate(540, y); c.scale(e, e); c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size); w = c.text_extents(q)[4]
        D.rr(c, -w/2-36, -size, w+72, size*1.5, size*.6); D.fill(c, bg, 0); D.text(c, q, 0, 0, size, fg); c.restore()
    def end(s, c, t):
        """cut to black on a cliffhanger, then the question people answer in the comments"""
        if s.sc[-1].get("cliff"):
            if t < .5: c.set_source_rgb(0, 0, 0); c.paint(); return
            t -= .5
        ask = " ".join(s.show); c.set_source_rgb(*D.rgb("#FFD84D")); c.paint(); c.set_line_join(cairo.LINE_JOIN_ROUND)
        for i, (k, x, y, z) in enumerate((("rico", 330, 1070, .68), ("dan", 770, 1095, .68), ("migs", 545, 1130, .70), ("bea", 215, 1280, .68), ("jopay", 880, 1250, .68))):
            e = ease((t-.05*i)/.25); act.character(c, k, x, y+(1-e)*900, z, t, act.FACE[(s.ep.get("faces") or {}).get(k, {"rico": "excited", "bea": "smug", "jopay": "happy", "migs": "camera", "dan": "deadpan"}[k])], props=False)
        D.rr(c, -20, 1440, W+40, 600, 1); D.fill(c, "#22192B", 0); e = ease(t/.18); c.save(); c.translate(540, 330); c.scale(e+1e-3, e+1e-3); c.rotate(-.025)
        c.select_font_face("Poppins", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(116); words = ask.upper().split(); L = [""]
        for w in words:
            if c.text_extents((L[-1]+" "+w).strip())[4] > 900 and L[-1]: L.append(w)
            else: L[-1] = (L[-1]+" "+w).strip()
        for i, q in enumerate(L[:3]): D.text(c, q, 0, i*128-(len(L)-1)*40, min(116, 116*920/max(1, c.text_extents(q)[4])), "#F0544F" if i == len(L)-1 else "#ffffff", outline=28); c.set_font_size(116)
        c.restore(); D.text(c, s.ep.get("ask2") or "Comment mo na.", 540, 1545, 66, "#ffffff"); D.text(c, "Follow para sa next na hugot", 540, 1618, 42, "#FFD84D")


def build(ep, cast_file, out, stills=None):
    cast = cast_file["characters"]; items = [(l["text"], l["who"], l) for s in ep["scenes"] for l in s["lines"] if not is_beat(l)]
    clips = voice.speak(items, cast_file)
    import times; S = times.load()
    for x, a in zip(items, clips):   # when each word is spoken, for the subtitles
        w = S.get(voice.line_file(*x, cast_file)); x[2].pop("words", None)
        if w and w["t"] and w["n"] == len(a): x[2]["words"] = w["t"]
    scenes, total = plan(ep, cast, clips); R = Renderer(ep, cast, scenes, total)
    a, _, b = cast_file["show"].rpartition(" "); R.show = (a, b); END = max(1.3, min(2.9, 89.3-total))   # the end card gets shorter before a video passes Facebook's 90 s
    if stills:
        for i, t in enumerate(stills): R.frame(min(t, total+END-.1)).write_to_png(out.replace(".mp4", f"_{i}.png"))
        return total+END
    n = int((total+END)*FPS); mixb = np.zeros(int((total+END+1)*SR), np.float32)
    def add(x, at): p = int(at*SR); x = x[:len(mixb)-p]; mixb[p:p+len(x)] += x
    rs = np.random.RandomState(2); hum = np.convolve(rs.randn(int(total*SR)), np.ones(60)/60, "same").astype(np.float32); add(hum*.035, 0)
    for s in scenes:
        for q in s['shots']:
            if q.get('whip'): add(sfx('whoosh'), q['t'])
        if s['set'] in ('office','interview'): add(keys(s['t1']-s['t0']), s['t0'])
    music = score(scenes, total)*.7; add(music[:len(mixb)], 0)
    if scenes[-1].get("cliff"): add(riser(), total-1.5); add(sfx("thud")*1.25, total)
    for i, s in enumerate(scenes):
        if i and not s.get("cliff"): add(sfx("whoosh")*.6, s["t0"]-.05)
        if s.get("warning"): [add(sfx("alarm"), s["t0"]+.02+q*.26) for q in range(3)]
        for l in s["lines"]:
            g = l.get("cut") or {}
            if g.get("kind") in ("splash", "versus"): add(sfx("pow"), l["t0"]-.03)
            for q in g.get("msgs", []): add(sfx("pop"), l["t0"]+q[2])
        if s.get("note"): add(sfx("ding"), s["t0"]+(2.7 if s["t0"] == 0 else .5))
        for l in s["lines"]:
            cu = is_beat(l) and l.get("closeup")
            if cu: add(sfx("whoosh")*.4, l["t0"]+cu["at"]-.16); add(sfx("thud")*.62, l["t0"]+cu["at"]-.01); add(RX.sound("lightning")*.30, l["t0"]+cu["at"])
            for q in ("move", "fx"):
                if cu and not (cu["to"] < 5 and l.get(q) in ("faint", "soul")): continue
                if l.get(q): add(RX.sound(l[q])*(.75 if not is_beat(l) else 1), l["t0"]+(.04 if q == "fx" else 0))
            if is_beat(l):
                if l.get("sfx"): add(sfx(l["sfx"]), l["t0"])
                continue
            if not os.environ.get("MUTE_VOICES"): add(l["audio"]/(np.sqrt((l["audio"]**2).mean())+1e-6)*(.15 if l.get("call") else .11), l["t0"])
            if l.get("sfx"): add(sfx(l["sfx"]), l["t1"]-.05 if l["sfx"] == "thud" else l["t1"]+.1 if s["set"] == "interview" else max(0, l["t0"]-.35))
    add(sting(), total+(.55 if scenes[-1].get('cliff') else 0)); wav = out+".wav"; sf.write(wav, np.clip(mixb[:int(n/FPS*SR)], -.98, .98), SR)
    N = os.cpu_count() or 2; cuts = [round(n*i/N) for i in range(N+1)]; parts = [f"{out}.{i}.mp4" for i in range(N)]
    def work(i):
        pid = os.fork()
        if pid: return pid
        import faulthandler; faulthandler.enable()
        try:
            p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-threads", "1", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", parts[i]], stdin=subprocess.PIPE)
            for f in range(cuts[i], cuts[i+1]): im = R.frame(f/FPS); im.flush(); p.stdin.write(bytes(im.get_data()))   # keep the picture alive until it is written
            p.stdin.close(); os._exit(p.wait())
        except BaseException:
            import traceback; traceback.print_exc(); sys.stderr.flush(); os._exit(1)
    pids = {i: work(i) for i in range(N)}; bad = [i for i, p in pids.items() if (st := os.waitpid(p, 0)[1]) and (print(f"part {i} stopped with status {st}, retrying", flush=True) or True)]
    for i in bad:   # once more, one at a time
        st = os.waitpid(work(i), 0)[1]
        if st: raise RuntimeError(f"render failed, status {st}")
    lst = out+".txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(p)}'\n" for p in parts)); tmp = out+".tmp.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-15:TP=-1.5", "-ar", "48000", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", tmp], check=True)
    os.replace(tmp, out); [os.remove(p) for p in parts+[lst, wav]]; return n/FPS

