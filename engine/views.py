"""Side and back views of everybody, plus light and shade, so the camera can stand anywhere."""
import math
import cairocffi as cairo
import draw as D, act
from draw import INK, SPEC, HAIR, rgb, mix, fill, stroke, ell, rr, poly, hand
TOP={"migs":"#1FA39A","bea":"#F0544F","dan":"#8E3B46","rico":"#24406F","jopay":"#F2B632"}
SLV={**TOP,"rico":"#BFD9F5"}
def skull(c,w,h,nose=1.):
    c.move_to(w*.50,-h*.80); c.curve_to(w*.80,-h*.58,w*.84,-h*.35,w*.80,-h*.12); c.curve_to(w*.86,h*.02,w*(.92+.2*nose),h*.12,w*(.90+.24*nose),h*.22); c.curve_to(w*1.0,h*.32,w*.84,h*.30,w*.80,h*.34)
    c.curve_to(w*.92,h*.42,w*.90,h*.52,w*.80,h*.58); c.curve_to(w*.86,h*.70,w*.80,h*.94,w*.48,h*.96); c.curve_to(w*.12,h*.94,-w*.20,h*.74,-w*.42,h*.56); c.curve_to(-w*1.12,h*.40,-w*1.16,-h*.92,-w*.10,-h*1.0); c.curve_to(w*.16,-h*1.02,w*.36,-h*.95,w*.50,-h*.80); c.close_path()
def side_eye(c,k,F,blink,lookx,w,h):
    x,y=w*.44,(-8 if k!="jopay" else 6); R={"migs":25,"bea":27,"dan":24,"rico":26,"jopay":31}[k]; op=(F["eoL"]+F["eoR"])/2*(1-blink); rx=R*(.68+.22*max(0,min(1,op-1)*2))
    if k=="migs": ell(c,x,y+27,24,14); fill(c,mix(rgb(SPEC[k]["skin"]),rgb("#4E5678"),.42),0)
    if op<.16: c.move_to(x-rx,y+4); c.curve_to(x,y+14,x,y+14,x+rx,y+4); stroke(c,8)
    else:
        ry=R*1.12*min(op,1.5); c.save(); ell(c,x,y,rx,max(ry,R*.55)); fill(c,"#ffffff",0); ell(c,x,y,rx,max(ry,R*.55)); c.clip()
        ex=x+6+lookx*8; ey_=y+F["ly"]*8*F["own"]; pp=R*F["pu"]; ell(c,ex,ey_,pp*.80,pp*1.1); fill(c,INK,0); ell(c,ex,ey_+2,pp*.64,pp*.90); fill(c,act.IRIS[k],0); ell(c,ex+1,ey_,pp*.40,pp*.55); fill(c,INK,0); ell(c,ex+pp*.25,ey_-pp*.4,max(3,pp*.24),max(3,pp*.3)); fill(c,"#ffffff",0)
        if op<.95: c.rectangle(x-R*2,y-R*3,R*4,R*3-R*1.12*op); fill(c,mix(rgb(SPEC[k]["skin"]),INK,.1),0)
        c.restore(); ell(c,x,y,rx,max(ry,R*.55)); stroke(c,6)
        if op<.95: yl=y-R*1.12*op; c.move_to(x-rx,yl); c.line_to(x+rx,yl); stroke(c,8)
    if k in("bea","jopay"): c.move_to(x+rx*.6,y-R*min(op,1.2)*.8); c.line_to(x+rx+13,y-R*min(op,1.2)-6); stroke(c,7)
    by=y-R*1.1-18-(F["brL"]+F["brR"])/2; tl=(F["btL"]+F["btR"])/2; c.move_to(x-26,by-tl*.6); c.curve_to(x,by-8,x+6,by-6,x+27,by+tl); stroke(c,{"dan":15,"rico":13,"migs":12}.get(k,9),{"dan":"#4d4852"}.get(k,HAIR[k]))
    if k=="dan": rr(c,x-30,y-33,62,68,16); stroke(c,7); c.move_to(x-30,y-6); c.line_to(-w*.05,y); stroke(c,7)
    if k=="jopay": ell(c,x+3,y,36,46); stroke(c,8,"#C2415F"); c.move_to(x-33,y-4); c.line_to(-w*.05,y+2); stroke(c,7,"#C2415F")
def side_mouth(c,k,F,m,w,h):
    x1,y=w*.80,h*.52; L=w*.42*F["mw"]; o=F["mo"]*(.4 if m>.05 else 1)+m*.9; mc=F["mc"]; lip="#C22F47" if k=="bea" else INK
    if o>.07:
        c.save(); skull(c,w,h); c.clip(); c.move_to(x1+14,y-6-o*8); c.curve_to(x1-L*.5,y-4-o*8,x1-L,y-mc*.3,x1-L,y-mc*.3); c.curve_to(x1-L*.8,y+o*34+mc*.4,x1-6,y+o*40+mc*.3,x1+14,y+o*36); c.close_path()
        fill(c,"#ffffff" if F["mt"]>.5 and m<.05 else "#5A1626",0); c.restore(); c.move_to(x1+4,y-6-o*8); c.curve_to(x1-L*.5,y-4-o*8,x1-L,y-mc*.3,x1-L,y-mc*.3); c.curve_to(x1-L*.8,y+o*34+mc*.4,x1-6,y+o*40+mc*.3,x1-2,y+o*36); stroke(c,8,lip)
    else: c.move_to(x1+1,y); c.curve_to(x1-L*.4,y+mc*.3,x1-L*.8,y,x1-L,y-mc*.55); stroke(c,9,lip)
def side_hair(c,k,w,h):
    col=HAIR[k]
    if k=="migs": poly(c,(w*.70,-h*.42),(w*.98,-h*.72),(w*.66,-h*.80),(w*.80,-h*1.18),(w*.30,-h*1.05),(w*.12,-h*1.42),(-w*.16,-h*1.10),(-w*.55,-h*1.32),(-w*.62,-h*.98),(-w*1.12,-h*1.0),(-w*.98,-h*.62),(-w*1.36,-h*.40),(-w*1.02,-h*.18),(-w*1.16,h*.12),(-w*.86,h*.20),(-w*.50,h*.40),(-w*.34,h*.02),(-w*.14,-h*.28),(w*.12,-h*.30),(w*.22,-h*.52),(w*.44,-h*.36)); fill(c,col)
    if k=="bea":
        c.move_to(w*.78,-h*.30); c.curve_to(w*.70,-h*1.18,-w*.2,-h*1.32,-w*.80,-h*.86); c.curve_to(-w*1.55,-h*.2,-w*1.35,h*1.2,-w*1.42,h*1.86); c.line_to(-w*.30,h*1.92); c.curve_to(-w*.16,h*1.1,-w*.30,h*.6,-w*.10,h*.1); c.curve_to(w*.06,-h*.3,w*.5,-h*.5,w*.78,-h*.30); c.close_path(); fill(c,col)
        c.move_to(-w*.55,-h*.70); c.curve_to(-w*.2,-h*1.0,w*.2,-h*.98,w*.42,-h*.80); stroke(c,7,"#7A4A3A")
    if k=="dan":
        c.move_to(-w*.02,-h*.18); c.curve_to(-w*.3,-h*.62,-w*.8,-h*.70,-w*.98,-h*.42); c.curve_to(-w*1.10,0,-w*.95,h*.36,-w*.55,h*.52); c.curve_to(-w*.35,h*.40,-w*.30,h*.10,-w*.02,-h*.18); c.close_path(); fill(c,col)
        c.move_to(-w*.1,-h*.97); c.curve_to(-w*.05,-h*1.25,w*.15,-h*1.2,w*.1,-h*.98); stroke(c,6,col)
    if k=="rico":
        c.move_to(w*.70,-h*.40); c.curve_to(w*1.10,-h*.70,w*1.05,-h*1.35,w*.40,-h*1.42); c.curve_to(-w*.3,-h*1.45,-w*1.15,-h*1.12,-w*1.08,-h*.3); c.curve_to(-w*1.05,h*.1,-w*.9,h*.35,-w*.6,h*.42); c.curve_to(-w*.4,h*.2,-w*.36,-h*.1,-w*.18,-h*.34); c.curve_to(w*.1,-h*.5,w*.45,-h*.55,w*.70,-h*.40); c.close_path(); fill(c,col)
        c.move_to(-w*.5,-h*1.10); c.curve_to(0,-h*1.32,w*.4,-h*1.3,w*.66,-h*1.12); stroke(c,8,"#6A473C")
    if k=="jopay":
        ell(c,-w*.78,-h*1.02,62,60); fill(c,col)
        c.move_to(w*.66,-h*.42); c.curve_to(w*.5,-h*1.2,-w*.4,-h*1.3,-w*.9,-h*.75); c.curve_to(-w*1.25,-h*.1,-w*1.0,h*.35,-w*.6,h*.5); c.curve_to(-w*.35,h*.3,-w*.35,-h*.05,-w*.1,-h*.3); c.close_path(); fill(c,col)
        for x,y in((.62,-.46),(.36,-.66),(.06,-.70)): ell(c,w*x,h*y,32,32); fill(c,col,6)
def head_side(c,k,F,m,blink,lookx):
    s=SPEC[k]; w,h=s["hw"]*1.02,s["hh"]; skull(c,w,h,{'dan':.75,'migs':.55}.get(k,.4)); fill(c,s["skin"])
    side_mouth(c,k,F,m,w,h)
    if k=="dan":
        c.move_to(w*.84,h*.70); c.curve_to(w*.86,h*1.10,w*.45,h*1.12,w*.40,h*.80); c.close_path(); fill(c,"#6B6570",6); c.move_to(w*.90,h*.33); c.curve_to(w*.6,h*.28,w*.36,h*.42,w*.32,h*.60); c.curve_to(w*.5,h*.48,w*.7,h*.46,w*.92,h*.46); c.close_path(); fill(c,"#6B6570",6)
    side_eye(c,k,F,blink,lookx,w,h)
    if F["ck"]>.05: ell(c,w*.36,h*.32,26,15); c.set_source_rgba(*rgb("#F0445F"),.55*F["ck"]); c.fill()
    side_hair(c,k,w,h)
    if k!="bea": ell(c,-w*.16,h*.06,25,34); fill(c,s["skin"]); c.move_to(-w*.20,-h*.05); c.curve_to(-w*.05,-h*.02,-w*.08,h*.12,-w*.18,h*.14); stroke(c,5,mix(rgb(s["skin"]),INK,.5))
    else: ell(c,-w*.02,h*.36,11,15); fill(c,"#FFD166",5)
    if k=="rico":
        for lw,col in((24,INK),(11,rgb("#5B6478"))): c.move_to(-w*.16,0); c.curve_to(-w*.3,-h*.8,-w*.1,-h*1.5,w*.12,-h*1.45); stroke(c,lw,col)
        ell(c,-w*.16,h*.02,42,50); fill(c,"#5B6478"); c.move_to(-w*.1,h*.3); c.curve_to(w*.1,h*.8,w*.5,h*.80,w*.80,h*.72); stroke(c,9); ell(c,w*.86,h*.70,17,13); fill(c,"#33303D")
    if F["sw"]>.4: c.save(); c.translate(w*.1,-h*.35); c.move_to(0,-20); c.curve_to(15,4,12,16,0,17); c.curve_to(-12,16,-15,4,0,-20); c.close_path(); fill(c,"#8ED3F7",5); c.restore()
def head_back(c,k,yaw=0.):
    s=SPEC[k]; w,h=s["hw"],s["hh"]; col=HAIR[k]
    for q in(-1,1): ell(c,q*(w+4)-yaw*10,6,22,34); fill(c,s["skin"])
    D.head_path(c,s); fill(c,s["skin"])
    if k=="dan":
        c.move_to(-w*1.02,-h*.35); c.curve_to(-w*.5,-h*.05,w*.5,-h*.05,w*1.02,-h*.35); c.curve_to(w*1.05,h*.4,w*.8,h*.9,w*.5,h*.98); c.line_to(-w*.5,h*.98); c.curve_to(-w*.8,h*.9,-w*1.05,h*.3,-w*1.02,-h*.35); c.close_path(); fill(c,col); c.move_to(-20,-h*.95); c.curve_to(-10,-h*1.25,20,-h*1.2,10,-h*.95); stroke(c,6,col); return
    if k=="migs": poly(c,(-w*1.05,h*.35),(-w*1.25,-h*.35),(-w*1.08,-h*.6),(-w*1.12,-h*1.05),(-w*.62,-h*1.02),(-w*.45,-h*1.4),(-w*.05,-h*1.1),(w*.32,-h*1.42),(w*.5,-h*1.05),(w*1.0,-h*1.18),(w*.95,-h*.75),(w*1.25,-h*.6),(w*1.05,h*.35),(w*.75,h*.85),(w*.45,h*.72),(w*.2,h*1.0),(-w*.1,h*.78),(-w*.4,h*1.0),(-w*.75,h*.8)); fill(c,col)
    if k=="bea": c.move_to(-w*1.1,-h*.1); c.curve_to(-w*1.15,-h*1.35,w*1.15,-h*1.35,w*1.1,-h*.1); c.curve_to(w*1.35,h*.8,w*1.25,h*1.5,w*1.3,h*1.95); c.curve_to(w*.4,h*2.1,-w*.4,h*2.1,-w*1.3,h*1.95); c.curve_to(-w*1.25,h*1.5,-w*1.35,h*.8,-w*1.1,-h*.1); c.close_path(); fill(c,col); [(c.move_to(q*w*.5,-h*.7),c.curve_to(q*w*.75,h*.2,q*w*.6,h*1.1,q*w*.7,h*1.8),stroke(c,6,"#7A4A3A")) for q in(-1,1)]
    if k in("rico","jopay"):
        if k=="jopay": [(ell(c,q*106,-138,66,62),fill(c,col)) for q in(-1,1)]
        top=1.55 if k=="rico" else 1.3; c.move_to(-w*1.05,h*.2); c.curve_to(-w*1.2,-h*top,w*1.2,-h*top,w*1.05,h*.2); c.curve_to(w*.9,h*1.12,-w*.9,h*1.12,-w*1.05,h*.2); c.close_path(); fill(c,col)
    if k=="rico":
        for lw,cc in((24,INK),(11,rgb("#5B6478"))): c.new_sub_path(); c.arc(0,-40,158,math.pi*1.02,math.pi*1.98); stroke(c,lw,cc)
        for q in(-1,1): rr(c,q*140-26,-48,52,88,22); fill(c,"#5B6478")
def torso_side(c,k,s,reach,lift=0.,standing=False):
    sh=s["sh"]*.64; T=190; rr(c,-46,70,88,170,20); fill(c,mix(rgb(s["skin"]),(.45,.2,.15),.18))
    if k=="migs": c.move_to(-sh*1.1,T+60); c.curve_to(-sh*1.6,T-40,-sh*.7,T-90,-10,T-40); c.line_to(0,T+60); c.close_path(); fill(c,"#167C76")
    c.move_to(-34,T-24); c.curve_to(-sh*1.05,T,-sh*1.15,T+90,-sh*1.05,T+260); c.line_to(-sh*.95,900); c.line_to(sh*.85,900); c.curve_to(sh*1.15,T+360,sh*1.05,T+90,40,T-20); c.close_path(); fill(c,TOP[k])
    if k=="bea": poly(c,(38,T-18),(sh*.95,T+150),(sh*.98,T+330),(20,T+70)); fill(c,"#D63F3C",6)
    if k=="rico": poly(c,(-30,T-22),(46,T-18),(sh*.6,T+40),(-10,T+20)); fill(c,"#DCEBFB",6); poly(c,(sh*.62,T+44),(sh*.98,T+160),(sh*1.0,T+300),(sh*.78,T+200)); fill(c,"#F2B632",6)
    if k in("dan","jopay"): c.move_to(-20,T-14); c.curve_to(sh*.6,T+40,sh*.95,T+160,sh*.92,T+250); stroke(c,13,"#2F5DA8" if k=="dan" else "#E0567A"); rr(c,sh*.72,T+250,54,84,8); fill(c,"#ffffff",6)
    if k=="migs":
        c.new_sub_path(); c.arc(-4,T-26,72,.1,math.pi*.95); stroke(c,18,"#33303D"); rr(c,18,T-64,58,78,24); fill(c,"#FF8A3D")
    # near arm: elbow back, hand on the keyboard or up when talking
    hx,hy=sh+reach,T+330-lift
    for lw,cc in((98,INK),(84,rgb(SLV[k]))): c.move_to(-sh*.15,T+105); c.curve_to(-sh*.25,T+300,sh*.1,T+400-lift*.6,hx,hy); stroke(c,lw,cc)
    hand(c,hx+34,hy-2,s,1.1)
def torso_back(c,k,s):
    sh=s["sh"]; T=190; rr(c,-48,70,96,160,20); fill(c,mix(rgb(s["skin"]),(.45,.2,.15),.25))
    c.move_to(-62,T-22); c.curve_to(-sh*.7,T,-sh,T+20,-sh,T+110); c.line_to(-sh*1.06,900); c.line_to(sh*1.06,900); c.line_to(sh,T+110); c.curve_to(sh,T+20,sh*.7,T,62,T-22); c.close_path(); fill(c,TOP[k] if k!="rico" else "#24406F")
    if k=="rico":
        for q in(-1,1): c.move_to(q*sh*.72,T+6); c.curve_to(q*sh*.98,T+20,q*sh,T+80,q*sh,T+110); c.line_to(q*sh*1.06,900); c.line_to(q*sh*.72,900); c.close_path(); fill(c,"#BFD9F5")
        rr(c,-70,T-46,140,44,14); fill(c,"#DCEBFB")
    else: [ (c.move_to(q*sh*.66,T+190),c.line_to(q*sh*.68,900),stroke(c,6)) for q in(-1,1)]
    if k=="migs": c.move_to(-120,T-8); c.curve_to(-140,T+190,140,T+190,120,T-8); c.curve_to(60,T-60,-60,T-60,-120,T-8); c.close_path(); fill(c,"#167C76"); c.new_sub_path(); c.arc(0,T-70,98,math.pi*.12,math.pi*.88); stroke(c,18,"#33303D")
    if k=="dan": rr(c,-86,T-44,172,46,18); fill(c,"#74303A")
def legs(c,k,side):
    col={"rico":"#3A4256"}.get(k,"#33384A"); w=62
    for x in((-38,30) if side else(-88,30)): rr(c,x,860,w,800,16); fill(c,col); rr(c,x-6,1630,w+(46 if side else 14),52,20); fill(c,"#241C22")
def lap(c,k,view,sb=1):
    col={"rico":"#3A4256","bea":"#3B2E3E"}.get(k,"#33384A")
    if view=="f":
        for q in(-1,1): x=q*92; rr(c,x-54,880,108,330,30); fill(c,col); rr(c,x-66,1196,132,50,22); fill(c,"#241C22"); rr(c,x-82,770,164,170,66); fill(c,mix(rgb(col),(1,1,1),.08))
    elif view=="s": c.save(); c.scale(sb,1); rr(c,190,840,104,370,34); fill(c,col); rr(c,186,1192,168,52,22); fill(c,"#241C22"); rr(c,-130,770,430,140,66); fill(c,mix(rgb(col),(1,1,1),.08)); c.restore()
def extra_view(c,i,t,rel,look_front):
    """background officemate from the side or back, facing right"""
    sk=act.SK[(i*3)%5]; hc=act.HC[(i*2)%5]; st=i%5; sh=act.SHIRT[i%10]; long=st in(1,3)
    if abs(rel)>2.2:
        rr(c,-42,70,84,150,20); fill(c,mix(rgb(sk),(.45,.2,.15),.2)); c.move_to(-60,170); c.curve_to(-150,190,-200,220,-205,330); c.line_to(-215,900); c.line_to(215,900); c.line_to(205,330); c.curve_to(200,220,150,190,60,170); c.close_path(); fill(c,sh)
        ell(c,0,0,114,134); fill(c,sk); c.move_to(-118,30); c.curve_to(-140,-190,140,-190,118,30); c.curve_to(120,230 if long else 100,-120,230 if long else 100,-118,30); c.close_path(); fill(c,hc); return
    rr(c,-40,70,78,150,20); fill(c,mix(rgb(sk),(.45,.2,.15),.2)); c.move_to(-30,170); c.curve_to(-140,190,-150,300,-140,900); c.line_to(120,900); c.curve_to(150,500,140,230,36,172); c.close_path(); fill(c,sh)
    for lw,cc in((88,INK),(74,rgb(sh))): c.move_to(-20,300); c.curve_to(-40,500,40,560,180,520); stroke(c,lw,cc)
    skull(c,110,132,.8); fill(c,sk); ell(c,48,-6,8,14 if (t*.31+i*.37)%1>.03 else 2); fill(c,INK,0); c.move_to(30,-42); c.line_to(68,-40); stroke(c,8,hc); c.move_to(88,68); c.line_to(56,72); stroke(c,7)
    c.move_to(72,-52); c.curve_to(60,-175,-60,-180,-104,-90); c.curve_to(-140,20,-120,200 if long else 60,-100,230 if long else 80); c.line_to(-34,230 if long else 60); c.curve_to(-30,60,-20,-30,72,-52); c.close_path(); fill(c,hc); ell(c,-14,10,20,28); fill(c,sk,5)

def person(c,k,sx,sy,sc,t,F,relh,relb,camp,m=0.,wide=.5,talk=0.,look=(0,0),pit=0.,blink=0.,pop=0.,ges=None,g=0.,standing=False,roll=0.,seed=0):
    """k at screen point sx,sy (head centre); relh / relb = head and body turn seen from this camera, radians"""
    if ges in act.NEW: w=min(1,g*1.4); relh+=(max(-.55,min(.55,relh))-relh)*w; relb+=(max(-.4,min(.4,relb))-relb)*w   # both hands are only drawn from the front
    s=SPEC[k]; amp={"rico":1.7,"bea":1.1,"jopay":1.2,"migs":.7,"dan":.55}[k]; br=math.sin(t*2.1+seed)*4
    ah,ab=abs(relh),abs(relb); sg=1 if relh>=0 else -1; sb=1 if relb>=0 else -1; vh="f" if ah<1.02 else "s" if ah<2.2 else "b"; vb="f" if ab<.80 else "s" if ab<2.25 else "b"
    c.save(); c.translate(sx,sy); c.rotate(roll); c.scale(sc,sc); c.translate(0,520); c.scale(1-.045*pop,1+.06*pop); c.translate(0,-520); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    if vh=="f" and vb=="f":
        if standing: legs(c,k,False)
        c.scale(1-.10*min(1,ab/.8),1); act.character(c,k,0,s["up"],1,t,F,m,wide,talk,look,relh/.86,pit,blink,pop,ges,g,seed=seed); standing or lap(c,k,"f"); c.restore(); return
    bob=talk*math.sin(t*7.3+seed)*7*amp-m*8*amp-pop*26+F["sh"]*.5; tilt=talk*math.sin(t*3.7+seed)*.045*amp+math.sin(t*.9+seed)*.012
    if k in("bea","jopay") and vh=="f": c.save(); c.translate(0,bob); D.hair_back(c,k); c.restore()
    if standing: legs(c,k,vb=="s")
    c.save(); c.translate(0,br*.6+F["sh"]-pop*10)
    if vb=="s": c.scale(sb,1); torso_side(c,k,s,60+(30 if talk>.05 else 0)*amp,(150*talk*amp+math.sin(t*6)*20*talk) if k!="dan" else 40)
    elif vb=="b": torso_back(c,k,s)
    else: c.scale(.92,1); D.body(c,k,s)
    c.restore(); standing or lap(c,k,vb,sb); c.save(); c.translate(0,br+bob); c.rotate(tilt*sg+F["tilt"]*.6)
    if vh=="f": c.restore(); c.save(); act.head_only(c,k,t,F,m,wide,talk,look,relh/.86,pit,blink,pop,seed)
    elif vh=="s": c.rotate(sg*pit*.16); c.scale(sg*(1 if ah<1.75 else .97),1); head_side(c,k,F,m,blink,max(-1,min(1,look[0]*sg)))
    else: head_back(c,k,0)
    c.restore()
    if ges and g>.05 and vh=="s":
        e=g*g*(3-2*g); c.save(); c.scale(sg,1); hx,hy=((s["hw"]*.95,95) if ges=="call" else (s["hw"]*.62,10)) if ges in("call","facepalm") else (0,0)
        if ges in("call","facepalm"): act.arm(c,k,s,20,360,hx*.7,hy+40+(1-e)*380); hand(c,hx,hy+(1-e)*380,s,-.5)
        c.restore()
    c.restore()
