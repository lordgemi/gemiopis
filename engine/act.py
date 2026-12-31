"""Acting: expressions, head turns and gestures for the fixed cast, plus the background officemates."""
import math
import draw as D
from draw import INK, SPEC, HAIR, rgb, mix, fill, stroke, ell, rr, poly, hand, arm
import cairocffi as cairo
# eo eye openness L/R, br brow raise, bt brow angle (+ angry, - worried), ll lower lid, pu pupil size, lx/ly look,
# yaw/pit head turn, tilt, mw mouth width, mc smile curve, mo open, mt teeth, ma lopsided, ck blush, sw sweat, sh shoulders down
BASE=dict(eoL=1.,eoR=1.,brL=0.,brR=0.,btL=0.,btR=0.,ll=0.,pu=.56,lx=0.,ly=0.,own=0.,yaw=0.,pit=0.,tilt=0.,mw=1.,mc=4.,mo=0.,mt=0.,ma=0.,ck=0.,sw=0.,sh=0.)
def X(**k):
    d=dict(BASE)
    for a,v in k.items():
        if a in("eo","br","bt"): d[a+"L"]=d[a+"R"]=float(v)
        else: d[a]=float(v)
    return d
FACE={
 "neutral":X(eo=.9), "happy":X(eo=.95,br=9,ll=.35,mc=30,mw=1.2,tilt=.03), "excited":X(eo=1.2,br=24,mc=34,mw=1.35,mo=.55,mt=1,ll=.1,pit=-.2),
 "grin":X(eo=1.18,br=20,bt=-9,pu=.4,mc=16,mw=1.5,mt=1,mo=.32,sw=1), "smug":X(eoL=.55,eoR=.62,brR=26,brL=-4,ll=.4,mc=15,ma=15,tilt=.07),
 "shy":X(eo=.72,br=6,bt=-10,ll=.35,lx=.8,ly=.45,own=1,mc=18,mw=.75,ck=1,tilt=.12,yaw=.25), "worried":X(eo=1.08,br=12,bt=-19,mc=-16,mw=.85,sw=1,pu=.5),
 "panic":X(eo=1.42,br=34,bt=-20,pu=.26,mc=-10,mw=1.25,mo=.35,mt=1,sw=1,sh=-16,pit=-.1), "shocked":X(eo=1.5,br=42,pu=.3,mo=1.15,mw=.62,mc=0,sh=-12,pit=-.25),
 "angry":X(eo=.78,br=-14,bt=24,ll=.35,mc=-22,mw=.95,pit=.15), "deadpan":X(eo=.5,br=-5,mc=-1,mw=.85), "camera":X(eo=.6,br=-2,lx=0,ly=0,own=1,mc=-5,mw=.8,ll=.12),
 "sideeye":X(eo=.6,brL=16,brR=-6,lx=1,own=1,mc=-7,mw=.7,ma=7), "eyeroll":X(eo=.92,br=12,lx=.35,ly=-1,own=1,mc=-10,mw=.75,ma=-8,tilt=-.09,pit=-.25),
 "suspicious":X(eoL=.36,eoR=.52,brL=-12,brR=16,btL=12,ll=.5,mc=-7,mw=.72,ma=-6,pit=.12,tilt=-.06), "cringe":X(eoL=.4,eoR=.55,br=5,bt=-14,ll=.55,mc=-8,mw=1.45,mt=1,mo=.42,sh=-14,yaw=-.2),
 "sigh":X(eo=.06,br=5,bt=-13,mc=-10,mw=.55,mo=.2,sh=20,pit=.4), "sad":X(eo=.78,br=12,bt=-24,ly=.4,mc=-24,mw=.75,sh=14,pit=.25,ll=.2), "proud":X(eo=.42,br=20,ll=.5,mc=26,mw=1.25,pit=-.45,sh=-8,tilt=-.04)}
def lerp(a,b,e): return {k:a[k]+(b[k]-a[k])*e for k in a}

def shine(c,k):
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for x0,y0,x1,y1,x2,y2,w,q in {"migs":[(-86,-128,-70,-140,-56,-138,9,"#5A5070"),(20,-150,34,-160,44,-150,9,"#5A5070")],"bea":[(-88,-84,-70,-128,-34,-142,10,"#8A5A48")],"dan":[(-70,-104,-40,-126,-4,-130,12,"#E8B98C")],"rico":[(30,-216,70,-222,104,-196,10,"#7A5548")],"jopay":[(-140,-168,-126,-188,-104,-192,9,"#6B4A3E"),(84,-168,96,-186,116,-190,9,"#6B4A3E"),(-60,-108,-20,-126,30,-122,8,"#6B4A3E")]}[k]: c.move_to(x0,y0); c.curve_to(x1,y1,x1,y1,x2,y2); stroke(c,w,q)
IRIS={"migs":"#4F3A2A","bea":"#6A4A2C","dan":"#43352B","rico":"#4A382A","jopay":"#5E4630"}
def eyes(c,k,s,F,blink,look,yaw):
    ex={"dan":60,"jopay":58}.get(k,50); ey={"jopay":8}.get(k,-8); R={"migs":27,"bea":29,"dan":25,"rico":28,"jopay":34}[k]; skin=rgb(s["skin"])
    for q,n in((-1,"L"),(1,"R")):
        far=1-.28*max(0,q*yaw); r=R*far; x=q*ex*(1-.1*abs(yaw)); op=F["eo"+n]*(.9 if k=="migs" else 1)*(1-blink)
        if k=="migs": ell(c,x,ey+29,31*far,17); fill(c,mix(skin,rgb("#4E5678"),.42),0)
        ry=r*1.12*max(op,.05)
        if op<.14:
            c.move_to(x-r,ey+4); c.curve_to(x-r*.4,ey+15,x+r*.4,ey+15,x+r,ey+4); stroke(c,9)
        else:
            ry=min(ry,r*1.6); c.save(); ell(c,x,ey,r*(1+.08*max(0,op-1)),max(ry,r*.55)); c.clip()
            top=ey-ry; ell(c,x,ey,r*(1+.08*max(0,op-1)),max(ry,r*.55)); fill(c,"#ffffff",0)
            pr=r*F["pu"]; px=x+look[0]*r*.52; py=ey+look[1]*r*.5; ell(c,px,py,pr*1.12,pr*1.12); fill(c,INK,0); ell(c,px,py+pr*.08,pr*.92,pr*.92); fill(c,IRIS[k],0); ell(c,px,py,pr*.56,pr*.56); fill(c,INK,0); ell(c,px+pr*.38,py-pr*.40,max(3,pr*.34),max(3,pr*.34)); fill(c,"#ffffff",0); ell(c,px-pr*.36,py+pr*.44,max(2,pr*.17),max(2,pr*.17)); fill(c,"#ffffff",0)
            if op<.95: c.rectangle(x-r*2,ey-r*3,r*4,r*3-r*1.12*op); c.set_source_rgb(*mix(skin,INK,.10)); c.fill()  # upper lid
            if F["ll"]>.03: c.save(); ell(c,x,ey+r*(2.05-F["ll"]*1.15),r*1.7,r*1.15); c.set_source_rgb(*skin); c.fill(); c.restore()
            c.restore(); ell(c,x,ey,r*(1+.08*max(0,op-1)),max(ry,r*.55)); stroke(c,6)
            if op<.95: yl=ey-r*1.12*op; c.move_to(x-r*.98,yl); c.line_to(x+r*.98,yl); stroke(c,9)
        if k in("bea","jopay"): t=ey-r*min(op,1.2)*1.02; c.move_to(x+q*r*.75,t+8); c.line_to(x+q*(r+15),t-7); stroke(c,7)
        by=ey-R*1.12-19-F["br"+n]; tl=F["bt"+n]; c.move_to(x-q*25*far,by+tl); c.curve_to(x,by-8,x,by-8,x+q*27*far,by-tl*.55)
        stroke(c,{"dan":16,"rico":14,"migs":12}.get(k,9),{"dan":"#4d4852"}.get(k,HAIR[k]))
        if k=="dan": rr(c,x-44*far,ey-34,88*far,70,18); stroke(c,7)
        if k=="jopay": ell(c,x,ey,48*far,48); stroke(c,8,"#C2415F")
        if F["ck"]>.05: ell(c,x+q*20,ey+54,30,16); c.set_source_rgba(*rgb("#F0445F"),.55*F["ck"]); c.fill()
    if k=="dan": c.move_to(-14,ey-4); c.line_to(14,ey-4); stroke(c,7)
    if k=="jopay": c.move_to(-10,ey-4); c.line_to(10,ey-4); stroke(c,8,"#C2415F")

def mouth(c,k,F,m,wide):
    y={"dan":80,"jopay":70,"migs":84,"bea":78,"rico":80}[k]; w={"rico":46,"dan":42,"bea":34,"migs":37,"jopay":34}[k]*F["mw"]; lip="#C22F47" if k=="bea" else None
    if k=="dan": c.move_to(-54,92); c.curve_to(-52,164,52,164,54,92); c.close_path(); fill(c,"#6B6570",6)
    talk=m>.05; o=F["mo"]*(.35 if talk else 1)+m*.95; mc=F["mc"]; a=F["ma"]
    if talk: w*=.78+.38*wide
    yl,yr=y-mc*.45+a*.6,y-mc*.45-a
    if o>.07:
        up=y-o*13+mc*.12; lo=y+o*44+mc*.55
        def path(): c.move_to(-w,yl); c.curve_to(-w*.5,up-4,w*.5,up-4,w,yr); c.curve_to(w*.78,lo+4,-w*.78,lo+4,-w,yl); c.close_path()
        c.save(); path(); c.clip()
        if F["mt"]>.5 and not talk:
            c.set_source_rgb(1,1,1); c.paint(); c.move_to(-w,(yl+yr)/2+o*15+mc*.1); c.line_to(w,(yl+yr)/2+o*15+mc*.1); stroke(c,4)
            for i in range(-3,4): c.move_to(i*w/3.6,y-60); c.line_to(i*w/3.6,y+80); stroke(c,3,(.55,.55,.6))
        else:
            c.set_source_rgb(*rgb("#5A1626")); c.paint(); c.rectangle(-w,up-20,2*w,20+o*13); c.set_source_rgb(1,1,1); c.fill(); ell(c,0,lo+2,w*.6,o*20); fill(c,"#E8627A",0)
        c.restore(); path(); stroke(c,8 if not lip else 9,lip or INK)
    else:
        c.move_to(-w*.82,yl); c.curve_to(-w*.3,y+mc*.75,w*.3,y+mc*.75,w*.82,yr); stroke(c,11 if lip else 9,lip or INK)
        if abs(a)>4: q=1 if a>0 else -1; ye=yr if a>0 else yl; c.move_to(q*(w*.82+3),ye-9); c.line_to(q*(w*.82+6),ye+7); stroke(c,6)
    if k=="dan": c.move_to(0,46); c.curve_to(-34,36,-74,54,-80,86); c.curve_to(-50,68,-20,68,0,64); c.curve_to(20,68,50,68,80,86); c.curve_to(74,54,34,36,0,46); c.close_path(); fill(c,"#6B6570",6)

NEW={"headgrab","cheer","shrug","cross","point"}
def tumbler(c,s,hx,hy,rot,lips):
    """Kuya Dan's giant tumbler; lips = (x,y,how much) bends the straw into his mouth"""
    arm(c,"dan",s,240,330,hx+20,hy+60); c.save(); c.translate(hx,hy); c.rotate(rot); lx,ly=-8,-172; tx,ty=-22,-250
    if lips: q=lips[2]; dx,dy=lips[0]-hx,lips[1]-hy; tx,ty=tx+(dx*math.cos(-rot)-dy*math.sin(-rot)-tx)*q,ty+(dx*math.sin(-rot)+dy*math.cos(-rot)-ty)*q
    for lw,col in((14,INK),(8,"#F25F5C")): c.move_to(lx,ly); c.curve_to(lx,ly-34,(lx+tx)/2,(ly+ty)/2,tx,ty); stroke(c,lw,col)
    rr(c,-56,-150,112,250,22); fill(c,"#3FA7D6"); rr(c,-64,-172,128,40,14); fill(c,"#1D3557"); hand(c,34,10,s,1.5); c.restore()

def character(c,k,x,y,scale,t,F,m=0.,wide=.5,talking=0.,look=(0,0),yaw=0.,pit=0.,blink=0.,pop=0.,gesture=None,g=0.,props=True,seed=None):
    """x,y = head centre at rest; yaw -1..1 turns the head; pop = quick surprise bounce; gesture g = 0..1"""
    s=SPEC[k]; seed=sum(map(ord,k)) if seed is None else seed; yaw=max(-1.15,min(1.15,yaw+F["yaw"])); pit=max(-1,min(1,pit+F["pit"]))
    if F["own"]>0: look=(look[0]*(1-F["own"])+F["lx"]*F["own"],look[1]*(1-F["own"])+F["ly"]*F["own"])
    c.save(); c.translate(x,y-s["up"]*scale); c.scale(scale,scale); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    br=math.sin(t*2.1+seed)*4; amp={"rico":1.7,"bea":1.1,"jopay":1.2,"migs":.7,"dan":.55}[k]
    bob=talking*math.sin(t*7.3+seed)*7*amp-m*8*amp-pop*26+F["sh"]*.5+pit*8; tilt=talking*math.sin(t*3.7+seed)*.05*amp+math.sin(t*.9+seed)*.012+F["tilt"]+yaw*.05
    c.save(); c.translate(0,br+bob); c.rotate(tilt); c.translate(-yaw*13,0); D.hair_back(c,k); c.restore()
    c.save(); c.translate(0,br*.6+F["sh"]-pop*12); D.body(c,k,s)
    sip=(g*g*(3-2*g))*(1-.75*min(1,talking*1.6)) if k=="dan" and gesture=="sip" else 0
    if props and k=="dan" and gesture not in NEW and gesture!="sip": tumbler(c,s,205,400,0,None)
    if props and k=="jopay" and gesture not in("call","facepalm") and gesture not in NEW:
        rr(c,-112,470,224,190,14); fill(c,"#7BC8A4"); rr(c,-78,500,156,44,8); fill(c,"#ffffff",5); hand(c,-96,590,s,1.4); hand(c,96,590,s,-1.4)
    if gesture is None and props and talking>.03 and k in("rico","bea","migs"):
        gg=math.sin(t*6.1)*24*talking; yy=590-talking*(230 if k=="rico" else 150 if k=="bea" else 90); xx=s["sh"]+(30 if k!="rico" else 45)
        arm(c,k,s,s["sh"]*.86,330,xx,yy+gg); hand(c,xx+4,yy-8+gg,s,.35)
        if k=="rico": arm(c,k,s,-s["sh"]*.86,330,-xx,yy+40-gg); hand(c,-xx-4,yy+30-gg,s,-.35)
    c.restore()
    if sip>.45: F=dict(F,mw=.34,mo=.22,mc=0,ma=0,mt=0); m=0; pit=pit*.4   # lips around the straw
    _head(c,k,s,t,F,m,wide,look,yaw,pit,blink,br+bob,tilt)
    if props and k=="dan" and gesture=="sip":   # in front of the face, straw in the mouth
        mx,my=yaw*34+math.sin(tilt)*-86,88+br+bob; tumbler(c,s,205-sip*128,400-sip*(30+4*math.sin(t*9))+br*.6,-.09*sip,(mx,my,sip))
    if gesture and g>.02:   # hands in front of the face
        e=g*g*(3-2*g)
        if gesture=="call":
            for q in((1,-1) if k!="dan" else(-1,)): hx,hy=q*(s["hw"]*.62)+yaw*24,112+(1-e)*380+bob; arm(c,k,s,q*s["sh"]*.86,340,q*abs(hx)*1.1,hy+20); hand(c,hx,hy,s,-q*.5)
        low=(1-e)*420
        if gesture=="headgrab":
            for q in(1,-1): hx,hy=q*(s["hw"]*.98)+math.sin(t*30+q)*3,-78+low+bob; arm(c,k,s,q*s["sh"]*.86,340,q*abs(hx)*1.55,hy+70); c.save(); c.translate(hx,hy); c.scale(1.25,1.25); hand(c,0,0,s,-q*.55); c.restore()
        if gesture=="cheer":
            for q in(1,-1): hx,hy=q*(s["hw"]+130)+math.sin(t*13)*16,-130+low+math.cos(t*13+q)*18; arm(c,k,s,q*s["sh"]*.86,350,hx,hy+40); c.save(); c.translate(hx,hy); c.scale(1.2,1.2); hand(c,0,0,s,q*.3); c.restore()
        if gesture=="shrug":
            for q in(1,-1): hx,hy=q*(s["sh"]+105),250+low*.5-abs(math.sin(t*4))*10; arm(c,k,s,q*s["sh"]*.86,350,hx-q*20,hy+30); c.save(); c.translate(hx,hy); c.scale(1.25,1.25); hand(c,0,0,s,q*1.25); c.restore()
        if gesture=="cross":
            for q in(-1,1):
                yy=low*.6; hx=-q*s["sh"]*.52; hy=430+yy+(24 if q>0 else 0)
                for lw,col in((94,INK),(78,D.SLEEVE[k])): c.move_to(q*s["sh"]*.90,335+yy); c.curve_to(q*s["sh"]*1.28,560+yy,q*s["sh"]*.9,540+yy,hx,hy); stroke(c,lw,col)
                hand(c,hx-q*14,hy-8,s,-q*1.3)
        if gesture=="point":
            hx,hy=150,265+low+math.sin(t*9)*6; arm(c,k,s,s["sh"]*.86,350,hx+50,hy+50); c.save(); c.translate(hx,hy); c.scale(1.5,1.5); rr(c,-70,-26,64,27,13); fill(c,s["skin"]); hand(c,14,0,s,1.45); c.restore()
        if gesture=="facepalm": hx,hy=(-34 if k=="dan" else 34),-2+(1-e)*430+bob; q=-1 if k=="dan" else 1; arm(c,k,s,q*s["sh"]*.86,340,q*110,hy+110); c.save(); c.translate(hx,hy); c.scale(1.35,1.35); hand(c,0,0,s,-q*.35); c.restore()
    c.restore()

def _head(c,k,s,t,F,m,wide,look,yaw,pit,blink,dy,tilt):
    c.save(); c.translate(0,dy); c.rotate(tilt)
    for q in(-1,1):
        ew=24*(1-.95*max(0,q*yaw)); 
        if ew>4: ell(c,q*(s["hw"]+4)-yaw*12,4+pit*-8,ew,34); fill(c,s["skin"])
        if k=="bea" and ew>8: ell(c,q*(s["hw"]+8)-yaw*12,50,11,15); fill(c,"#FFD166",5)
    D.head_path(c,s); fill(c,s["skin"])
    c.save(); D.head_path(c,s,-3); c.clip(); py=pit*20
    c.save(); c.translate(yaw*40,py*1.15); c.move_to(2,22); q=1 if yaw>=0 else -1; c.curve_to(q*20,32,q*18,46,-q*4,44); stroke(c,6,mix(rgb(s["skin"]),INK,.6)); c.restore()
    c.save(); c.translate(yaw*30,py); c.scale(1-.1*abs(yaw),1); mouth(c,k,F,m,wide); c.restore(); c.restore()
    c.save(); c.translate(yaw*33,py*.9); eyes(c,k,s,F,blink,look,yaw); c.restore()
    c.save(); c.translate(yaw*8,py*.25-max(0,F["brL"]-20)*.25); D.hair_front(c,k); shine(c,k); c.restore()
    if k=="rico":
        for lw,col in((24,INK),(11,rgb("#5B6478"))): c.new_sub_path(); c.arc(-yaw*8,-40,158,math.pi*1.02,math.pi*1.98); stroke(c,lw,col)
        for q in(-1,1): rr(c,q*(140-12*max(0,q*yaw))-26,-48,52,88,22); fill(c,"#5B6478")
        c.move_to(-140,36); c.curve_to(-140,110,-100+yaw*20,122,-62+yaw*26,112); stroke(c,9); ell(c,-58+yaw*26,110,17,13); fill(c,"#33303D")
    if F["sw"]>.4:
        for q,ph in((1,0),(-1,.5)):
            u=(t*.8+ph)%1; c.save(); c.translate(q*(s["hw"]-10),-80+u*90); c.move_to(0,-20); c.curve_to(15,4,12,16,0,17); c.curve_to(-12,16,-15,4,0,-20); c.close_path(); fill(c,"#8ED3F7",5); c.restore()
    c.restore()
def head_only(c,k,t,F,m,wide,talking,look,yaw,pit,blink,pop,seed):
    s=SPEC[k]; amp={"rico":1.7,"bea":1.1,"jopay":1.2,"migs":.7,"dan":.55}[k]; yaw=max(-1.15,min(1.15,yaw+F["yaw"])); pit=max(-1,min(1,pit+F["pit"]))
    if F["own"]>0: look=(look[0]*(1-F["own"])+F["lx"]*F["own"],look[1]*(1-F["own"])+F["ly"]*F["own"])
    _head(c,k,s,t,F,m,wide,look,yaw,pit,blink,math.sin(t*2.1+seed)*4+talking*math.sin(t*7.3+seed)*7*amp-m*8*amp-pop*26+F["sh"]*.5+pit*8,talking*math.sin(t*3.7+seed)*.05*amp+F["tilt"]+yaw*.05)

SHIRT=["#6C8EBF","#E8A33D","#7BA05B","#B0699B","#D9D4C7","#4F9DA6","#C96F53","#8A7FB8","#5B6478","#D98FA3"]; HC=["#241C22","#3B2A24","#1E1B26","#57402F","#2B2228"]; SK=["#E2A878","#C98D5E","#EDB98C","#B97F52","#F2C49B"]
def extra(c,x,y,s,i,t,yaw=0.,awake=1.):
    """a background officemate; same person at the same desk in every episode"""
    c.save(); c.translate(x,y+20*s); c.scale(s,s); sk=SK[(i*3)%5]; hc=HC[(i*2)%5]; st=i%5; br=math.sin(t*1.9+i*2)*4; nod=math.sin(t*(1.1+i*.13)+i)*.05; yw=max(-1,min(1,yaw+math.sin(t*.35+i*1.7)*.35*(1-abs(yaw))))
    if st in(1,3): c.move_to(-118,-60); c.curve_to(-150,80,-140,170,-128,220); c.line_to(128,220); c.curve_to(140,170,150,80,118,-60); c.close_path(); fill(c,hc)
    c.translate(0,br); rr(c,-42,70,84,150,20); fill(c,mix(rgb(sk),(.45,.2,.15),.18))
    c.move_to(-60,170); c.curve_to(-150,190,-200,220,-205,330); c.line_to(-215,900); c.line_to(215,900); c.line_to(205,330); c.curve_to(200,220,150,190,60,170); c.close_path(); fill(c,SHIRT[i%10])
    c.rotate(nod); ell(c,0,0,112,134); fill(c,sk); c.translate(yw*34,0)
    for q in(-1,1): ell(c,q*42,-4,10,14 if (t*.31+i*.37)%1>.03 else 2); fill(c,INK,0); c.move_to(q*42-18,-38); c.line_to(q*42+18,-38); stroke(c,8,hc)
    c.move_to(-20,64); c.curve_to(-8,70,8,70,20,64); stroke(c,7)
    if st==2:
        for q in(-1,1): ell(c,q*42,-4,32,30); stroke(c,7)
    c.translate(-yw*26,0)
    if st==0: c.move_to(-118,-10); c.curve_to(-130,-175,130,-175,118,-10); c.curve_to(90,-80,-60,-60,-118,-10)
    elif st in(1,3): c.move_to(-120,20); c.curve_to(-140,-185,140,-185,120,20); c.curve_to(96,-70,20,-96,0,-98); c.curve_to(-30,-90,-96,-60,-120,20)
    elif st==2: c.move_to(-116,-40); c.curve_to(-110,-165,110,-165,116,-40); c.curve_to(60,-90,-60,-90,-116,-40)
    else: poly(c,(-116,-20),(-128,-90),(-84,-120),(-60,-168),(-10,-140),(40,-172),(70,-128),(122,-110),(116,-20),(70,-78),(0,-66),(-70,-84))
    c.close_path(); fill(c,hc); c.restore()
