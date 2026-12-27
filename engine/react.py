"""Whole-body reactions ("move"), effects around a person ("fx") and their sounds."""
import math
import numpy as np
import cairocffi as cairo
import draw as D
W,H=D.W,D.H; TAU=2*math.pi; SR=24000
clamp=lambda x: max(0.,min(1.,x))
def ease(x): x=clamp(x); return 1-(1-x)**3
def smooth(x): x=clamp(x); return x*x*(3-2*x)
BOTH={"headgrab","cheer","shrug","cross","point"}

def pose(l,u,d,t):
    """(dx, dy, turn, sx, sy, pivot) in head units (1 head = about 280)"""
    k=l.get("move"); out=1-smooth((u-d+.14)/.14)
    if not k or u<0 or u>d+.02: return None
    if k=="jump":
        h=math.sin(math.pi*clamp(u/.5)) if u<.5 else .28*math.sin(math.pi*clamp((u-.5)/.26)); land=max(0,1-abs(u-.52)/.1); pre=max(0,1-u/.07)
        return 0,-230*h,.05*math.sin(u*20)*h,1-.10*h+.12*land+.08*pre,1+.16*h-.16*land-.12*pre,620
    if k=="shake": e=ease(u/.15)*out; return math.sin(t*63)*13*e,math.sin(t*51)*5*e,math.sin(t*57)*.022*e,1,1,620
    if k=="recoil": e=(ease(u/.12)-.35*smooth((u-.2)/.5)+.06*math.sin(u*22)*math.exp(-u*4))*out; z=.25 if l.get('fx')=='punch' else .62; return -95*e*z,26*e,-.24*e*z,1-.05*e,1+.05*e,620
    if k=="slump": e=smooth(u/.7)*out; return 24*e,175*e,.13*e,1+.05*e,1-.13*e,620
    if k=="faint": f0=max(.35,d-.62); e=clamp((u-f0)/.55)**2; w=math.sin(u*9)*.075*clamp(u/.3); return 260*e,120*e,w+1.5*e,1,1,640
    if k=="lean": e=ease(u/.22)*out; return 0,30*e,.04*math.sin(t*2)*e,1+.34*e,1+.34*e,60
    if k=="bounce": h=abs(math.sin(u*8.5))*out; return 0,-95*h,.05*math.sin(u*8.5)*out,1+.07*(1-h)*out,1-.09*(1-h)*out,620
    if k=="sink": e=smooth((u-.25)/max(.6,d-.5)); return 0,760*e,.03*math.sin(u*9)*(1-e),1,1,620
    if k=="dance": e=ease(u/.2)*out; return math.sin(u*7.4)*78*e,-46*abs(math.sin(u*7.4))*e,math.sin(u*7.4)*.15*e,1,1+.04*math.cos(u*14.8)*e,620
    return None
def tint(l,u,d):
    """colour laid over the person"""
    out=1-smooth((u-d+.12)/.12)
    if l.get("move")=="stone": return (.60,.61,.65),.80*ease((u-.12)/.3)*out
    f=l.get("fx")
    if f=="frost": return (.55,.82,1.),.38*ease(u/.4)*out
    if f=="fire": return (1.,.28,.10),.26*ease(u/.3)*out
    if f=="gloom": return (.16,.18,.42),.34*ease(u/.4)*out
    if f=="soul": return (.80,.86,.95),.45*ease((u-.2)/.4)*out
    return None
def cracks(c,u):
    """on a stone person, local coordinates"""
    e=clamp((u-.35)/.4)
    if e<=0: return
    for pts in(((-20,-150),(-44,-90),(-12,-50),(-40,10),(-22,60)),((-44,-90),(-96,-70),(-112,-30)),((60,190),(30,250),(70,310),(44,400),(80,480)),((30,250),(-30,280),(-60,350))):
        n=max(1,int(len(pts)*e+.5)); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:n+1]]; D.stroke(c,8,"#3A3946")

def bolt(c,rn,x,y0,y1,w):
    P=[(x,y0)]; 
    for i in range(1,9): P.append((x+rn.uniform(-90,90)*(1 if i<8 else .3),y0+(y1-y0)*i/8))
    for lw,col in((w*2.6,(.45,.55,1,.55)),(w,(1,1,.92,1))): c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.set_source_rgba(*col); c.set_line_width(lw); c.stroke()
def flames(c,base,ht,t,col,seed,n=7):
    for i in range(n):
        m=(i+.5)*W/n; w=W/n*1.05; edge=.62+.38*abs(m-540)/470; h=ht*edge*(.80+.20*math.sin(t*(8+i%3)+i*2.3+seed)); sw=math.sin(t*7+i*1.7+seed)*46; tip=base-h
        c.move_to(m-w,base+700); c.line_to(m-w,base); c.curve_to(m-w*1.05,base-h*.42,m-w*.05+sw*.2,base-h*.55,m+sw,tip); c.curve_to(m+w*.38+sw*.4,base-h*.62,m+w*1.15,base-h*.40,m+w,base); c.line_to(m+w,base+700); c.close_path()
    c.set_source_rgb(*D.rgb(col)); c.fill()
def behind(c,l,x,y,q,u,d,t):
    """painted over the room but behind the person"""
    f=l.get("fx"); e=ease(u/.14)*(1-smooth((u-d+.14)/.14)); rn=np.random.RandomState(int(t*11)%97)
    if not f or e<=0: return
    if f=="lightning":
        c.set_source_rgba(.07,.06,.20,.88*e); c.paint()
        if u<.10 or .32<u<.40 or .95<u<1.02: c.set_source_rgba(.92,.94,1,.85); c.paint()
        if (u%.62)<.34: [bolt(c,rn,xx+rn.uniform(-60,60),-40,rn.uniform(1000,1500),15) for xx in(150,930)]
    if f=="spotlight":
        c.set_source_rgba(.04,.03,.10,.86*e); c.paint(); c.move_to(x-60,-40); c.line_to(x+60,-40); c.line_to(x+430*q+120,H+40); c.line_to(x-430*q-120,H+40); c.close_path(); g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgba(0,1,.96,.75,.75*e); g.add_color_stop_rgba(1,1,.93,.65,.18*e); c.set_source(g); c.fill()
    if f=="gloom":
        g=cairo.LinearGradient(0,0,0,H); g.add_color_stop_rgba(0,.10,.10,.30,.92*e); g.add_color_stop_rgba(1,.16,.18,.42,.45*e); c.set_source(g); c.paint()
        for i in range(26): xx=(i+.5)*W/26; c.rectangle(xx,0,5,(420+330*math.sin(i*1.7)**2)*e); c.set_source_rgba(.02,.02,.10,.55); c.fill()
    if f=="fire":
        c.set_source_rgba(.45,.05,.03,.55*e); c.paint(); b=1500+(1-e)*1200
        for ht,col,sd in((1450,"#D92B27",0),(1130,"#FF7A1F",2),(780,"#FFD23F",4)): flames(c,b,ht,t,col,sd)
    if f=="frost": c.set_source_rgba(.62,.84,1,.42*e); c.paint()
    if f=="hearts": c.set_source_rgba(1,.62,.74,.38*e); c.paint()
    if f=="punch": c.set_source_rgba(.32,.02,.06,.40*e); c.paint()
def cloud(c,x,y,s):
    for w,col in((9,D.INK),(0,D.rgb("#5D6384"))):
        for dx,dy,r in((-120,10,62),(-50,-30,84),(45,-26,78),(122,12,58),(0,26,80)): D.ell(c,x+dx*s,y+dy*s,(r+w)*s,(r*.8+w)*s); c.set_source_rgb(*col); c.fill()
def star(c,x,y,r,rot,col="#FFD84D"):
    for i in range(10): a=rot+i*math.pi/5; k=r if i%2==0 else r*.45; (c.line_to if i else c.move_to)(x+math.cos(a)*k,y+math.sin(a)*k)
    c.close_path(); D.fill(c,col,6)
def heart(c,x,y,r,al):
    c.move_to(x,y+r); c.curve_to(x-r*1.7,y-r*.1,x-r*.9,y-r*1.25,x,y-r*.35); c.curve_to(x+r*.9,y-r*1.25,x+r*1.7,y-r*.1,x,y+r); c.close_path(); c.set_source_rgba(.94,.27,.40,al); c.fill_preserve(); c.set_source_rgba(*D.INK,al); c.set_line_width(6); c.stroke()
def front(c,l,x,y,q,hw,hh,u,d,t):
    """in front of everybody. x,y = head centre, hw,hh = half head"""
    f=l.get("fx"); e=ease(u/.16)*(1-smooth((u-d+.14)/.14)); big=max(.7,min(1.6,q/1.3))
    if not f or e<=0: return
    if f=="gloom":
        cy=max(150,y-hh-190*big); cloud(c,x+math.sin(t*2)*8,cy-(1-e)*400,1.15*big)
        for i in range(16): k=(t*1.7+i*.377)%1; xx=x-170*big+i*22*big; yy=cy+60*big+k*430*big; c.move_to(xx,yy); c.line_to(xx-5,yy+34*big); c.set_source_rgba(.55,.78,1,.9*(1-k)*e); c.set_line_width(7); c.stroke()
    if f=="steam":
        for sg in(-1,1):
            for i in range(6):
                k=(u*1.5+i/6)%1
                if u*1.5+i/6-1<0 and k>u*1.5: continue
                px=x+sg*(hw+20+k*260*big); py=y-10-k*110*big+math.sin(k*7+i)*14; r=(16+46*k)*big; D.ell(c,px,py,r+6,r+6); c.set_source_rgba(*D.INK,.55*(1-k)*e); c.fill(); D.ell(c,px,py,r,r); c.set_source_rgba(1,1,1,(1-k*.75)*e); c.fill()
    if f=="soul":
        k=ease((u-.2)/.8); sd=1 if x<560 else -1; gx=x+sd*(hw*.3+k*(hw*.75+70*big))+math.sin(t*3)*22*k; gy=y+hh*.45-k*(hh*1.15+90*big); s=(.12+.88*k)*big*1.25; gx=min(930,max(150,gx)); gy=max(230,gy); a=.90*e
        if u>.25:
            c.move_to(x+4,y+hh*.52); c.curve_to(x+hw*.9,y+hh*.3,gx+40*s,gy+230*s,gx,gy+130*s); c.set_source_rgba(1,1,1,.55*a); c.set_line_width(26*s); c.stroke()
            c.save(); c.translate(gx,gy); c.scale(s,s); c.rotate(math.sin(t*3.2)*.10); c.new_path(); c.arc(0,0,105,math.pi,0); c.line_to(105,120)
            for i in range(5): xx=105-42*(i+1); c.curve_to(xx+34,120+(46 if i%2 else 22)+math.sin(t*6+i)*8,xx+10,120+(46 if i%2 else 22),xx,120)
            c.close_path(); c.set_source_rgba(.97,.99,1,a); c.fill_preserve(); c.set_source_rgba(*D.INK,a); c.set_line_width(9); c.stroke()
            for sg in(-1,1): c.move_to(sg*38-16,-14); c.curve_to(sg*38-8,2,sg*38+8,2,sg*38+16,-14); D.stroke(c,8)
            D.ell(c,0,34,15,20); D.fill(c,D.INK,0); D.ell(c,0,-150,62,17); D.stroke(c,20); D.ell(c,0,-150,62,17); D.stroke(c,10,"#FFD84D"); c.restore()
    if f=="crack":
        rn=np.random.RandomState(12); g=clamp(u/.12); cx,cy=x,y+hh*.2
        if u<.07: c.set_source_rgba(1,1,1,.8); c.paint()
        if e>.05:
            for i in range(13):
                a=i*TAU/13+rn.uniform(-.15,.15); P=[(cx,cy)]; r=0
                while r<1500: r+=rn.uniform(120,260); P.append((cx+math.cos(a+rn.uniform(-.09,.09))*r*g,cy+math.sin(a+rn.uniform(-.09,.09))*r*g))
                for lw,col in((13,(.08,.06,.16,.65)),(6,(1,1,1,.95))): c.move_to(*P[0]); [c.line_to(*p) for p in P[1:]]; c.set_source_rgba(*col); c.set_line_width(lw); c.stroke()
            for r in(170,340,600):
                for i in range(13):
                    if rn.rand()<.72: a=i*TAU/13; b=a+TAU/13; c.move_to(cx+math.cos(a)*r*g,cy+math.sin(a)*r*g); c.line_to(cx+math.cos(b)*r*1.06*g,cy+math.sin(b)*r*1.06*g); c.set_source_rgba(1,1,1,.8); c.set_line_width(5); c.stroke()
    if f=="confetti":
        rn=np.random.RandomState(4)
        for i in range(90):
            sg=-1 if i%2 else 1; vx=rn.uniform(150,900)*-sg; vy=rn.uniform(1100,2100); x0=540+sg*560; k=max(0,u-rn.uniform(0,.18)); px=x0+vx*k*.9; py=1350-vy*k+900*k*k; c.save(); c.translate(px,py); c.rotate(t*rn.uniform(-9,9)+i); c.scale(1,abs(math.cos(t*7+i))*.8+.2); c.rectangle(-17,-10,34,20); c.set_source_rgba(*D.rgb(("#F0544F","#FFD84D","#1FA39A","#8FD3F4","#F27F9A","#ffffff")[i%6]),1); c.fill(); c.restore()
    if f=="hearts":
        for i in range(14): k=(u*.6+i*.177)%1; heart(c,(i*197+60)%W+math.sin(t*2+i)*22,H*.88-k*1500,(26+(i*13)%34)*big,(1-k)*e)
    if f=="frost":
        rn=np.random.RandomState(8)
        for i in range(70): z=rn.uniform(5,15); px=(rn.rand()*W+t*rn.uniform(-260,-110))%W; py=(rn.rand()*H+t*rn.uniform(150,420))%H; D.ell(c,px,py,z,z); c.set_source_rgba(1,1,1,.92*e); c.fill()
        for i in range(15): xx=i*78+10; ln=(90+130*((i*37)%10)/10)*e; D.poly(c,(xx-32,-5),(xx+32,-5),(xx,ln)); c.set_source_rgba(.86,.96,1,.95); c.fill_preserve(); c.set_source_rgba(*D.INK,.8); c.set_line_width(5); c.stroke()
        g=cairo.RadialGradient(540,900,560,540,960,1150); g.add_color_stop_rgba(0,1,1,1,0); g.add_color_stop_rgba(1,.88,.96,1,.75*e); c.set_source(g); c.paint()
    if f=="crickets":
        k=u/max(.8,d); px=-140+k*(W+280); py=1330-abs(math.sin(u*6.2))*90; c.save(); c.translate(px,py); c.rotate(u*6)
        for i in range(7): D.ell(c,math.cos(i*.9)*16,math.sin(i*.9)*16,82-i*7,60-i*3); D.stroke(c,11 if i<2 else 6,D.INK if i<2 else "#A87B45")
        c.restore()
        for i in range(3):
            if l.get("face")!="camera" and u>.25+i*.25: D.ell(c,x+(i-1)*52*big,y-hh-80*big,17*big,17*big); D.fill(c,"#ffffff",7)
    if f=="dizzy":
        for i in range(5):
            a=u*5+i*TAU/5; back=math.sin(a)<0; star(c,x+math.cos(a)*(hw+60*big),y-hh*.95+math.sin(a)*36*big,(30 if not back else 21)*big,a,"#FFD84D" if i%2 else "#8FD3F4")
    if f=="bw":
        for yy in(0,H-190): c.rectangle(0,yy,W,190); c.set_source_rgba(0,0,0,e); c.fill()
def colour(a,l,u,d):
    """black and white for the teleserye moment; a = picture as BGRA array"""
    if l.get("fx")!="bw" or u<0 or u>d: return None
    import cv2
    g=cv2.cvtColor(a[:,:,:3],cv2.COLOR_BGR2GRAY); g=cv2.LUT(g,np.clip((np.arange(256)-128)*1.28+118,0,255).astype(np.uint8)); return cv2.merge([cv2.convertScaleAbs(g,alpha=.94),cv2.convertScaleAbs(g,alpha=.97),g,np.full_like(g,255)])
def zoom(l,u,d):
    if l.get("fx")=="punch": return (1. if u<.05 else .80 if u<.42 else .64 if u<.80 else .50)
    if l.get("fx")=="bw": return 1-.22*smooth(u/max(.5,d))
    return 1.

def sound(k):
    n=int(SR*1.7); t=np.arange(n)/SR; r=np.random.RandomState(9); w=r.randn(n); lp=lambda x,m: np.convolve(x,np.ones(m)/m,"same"); S=lambda f: np.sin(TAU*np.cumsum(np.broadcast_to(f,(n,)))/SR)
    x={"lightning":lambda: lp(w,30)*np.exp(-t*2.6)*1.5+w*np.exp(-t*30)*.35+S(55-20*t/1.7)*np.exp(-t*3)*.3,
     "fire":lambda: lp(w,18)*(.55+.45*lp(np.abs(r.randn(n)),900)*1.2)*.42*np.minimum(1,t/.15)*np.exp(-t*1.1)+(r.rand(n)>.9994)*.35,
     "steam":lambda: (w-lp(w,5))*.10*np.minimum(1,t/.06)*np.exp(-t*2.0)+S(1500+260*np.minimum(1,t/.3))*.05*np.exp(-t*2.6),
     "soul":lambda: S(430+190*np.sin(np.minimum(t,1.4)*2.2)+16*np.sin(TAU*6*t))*.13*np.minimum(1,t/.25)*np.exp(-np.maximum(0,t-1)*5),
     "gloom":lambda: sum(S(f)*np.where(t>a,np.exp(-(t-a).clip(0)*3.2),0) for f,a in((233,0),(220,.28),(207,.56),(196,.84)))*.12,
     "crack":lambda: (w-lp(w,3))*np.exp(-t*24)*.40+sum(S(f)*np.where(t>a,np.exp(-(t-a).clip(0)*22),0) for f,a in((3100,.03),(4200,.08),(2600,.14),(3700,.22)))*.09,
     "punch":lambda: sum((S(98)+.6*S(147)+.5*np.sign(S(196)))*np.where(t>=a,np.exp(-(t-a).clip(0)*b),0) for a,b in((0,6.5),(.38,6.5),(.76,3)))*.20,
     "confetti":lambda: w*np.exp(-t*40)*.35+sum(S(f)*np.where(t>a,np.exp(-(t-a).clip(0)*5),0) for f,a in((523,.06),(659,.15),(784,.24),(1047,.33)))*.11,
     "hearts":lambda: sum(S(f)*np.where(t>a,np.exp(-(t-a).clip(0)*4.5),0) for f,a in((784,0),(988,.1),(1175,.2),(1568,.3)))*.09,
     "spotlight":lambda: w*np.exp(-t*70)*.40+S(82)*np.exp(-t*20)*.4,
     "frost":lambda: sum(S(f)*np.where(t>a,np.exp(-(t-a).clip(0)*5),0) for f,a in((2093,0),(2637,.07),(3136,.15),(2349,.24),(3520,.33)))*.045+lp(w,8)*.10*np.exp(-t*1.4),
     "crickets":lambda: S(4300)*(np.sin(TAU*24*t)>0)*((t%.62)<.30)*.055,
     "bw":lambda: sum(S(f)*np.exp(-t*2.0) for f in(131,156,196,247))*.095+S(65)*np.exp(-t*2.4)*.2,
     "dizzy":lambda: S(1750+420*np.sin(TAU*7*t))*.055*np.exp(-t*1.2),
     "jump":lambda: S(230+560*np.minimum(1,t/.22)**1.6)*np.exp(-t*7)*.24, "bounce":lambda: sum(S(260+300*((t-a).clip(0,.16)/.16))*np.where(t>=a,np.exp(-(t-a).clip(0)*13),0) for a in(0,.37,.74))*.17,
     "faint":lambda: S(1050-620*np.minimum(1,t/1.2))*np.where(t<1.2,.12,0)+np.where(t>1.4,S(58)*np.exp(-(t-1.4).clip(0)*12),0)*.7,
     "sink":lambda: S(720-440*np.minimum(1,t/1.2))*np.where(t<1.2,.12,0)*(1+.3*np.sin(TAU*7*t)), "slump":lambda: S(300-120*np.minimum(1,t/.8)+9*np.sin(TAU*6*t))*np.exp(-t*2.6)*.18,
     "recoil":lambda: lp(w,12)*np.sin(np.pi*np.clip(t/.22,0,1))*.30, "stone":lambda: lp(w,24)*np.exp(-((t-.25)/.14)**2)*.9+w*np.exp(-((t-.5)/.03)**2)*.2,
     "shake":lambda: S(170+8*np.sin(TAU*13*t))*(.5+.5*np.sin(TAU*13*t))*.08*np.exp(-t*2), "lean":lambda: lp(w,14)*np.sin(np.pi*np.clip(t/.2,0,1))*.18}.get(k)
    if not x: return np.zeros(10,np.float32)
    x=x(); x=x*np.minimum(1,(n-np.arange(n))/2400); return x.astype(np.float32)
