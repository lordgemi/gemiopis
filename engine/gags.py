"""Full-screen meme moments and game-style overlays: splash, versus, phone chat, patience meter, boss warning."""
import math, random
import cairocffi as cairo
import draw as D, act
W,H=D.W,D.H; TAU=2*math.pi
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def back(x): x=max(0,min(1,x)); return 1+2.4*(x-1)**3+1.4*(x-1)**2
def comic(c,s,x,y,size,col="#ffffff",maxw=980,out=30):
    c.select_font_face("Bangers",cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size); w=c.text_extents(s)[4]; D.text(c,s,x,y,min(size,size*maxw/max(1,w)),col,font="Bangers",bold=False,outline=out)
def burst(c,a,b,t,cx=540,cy=820,n=22):
    c.set_source_rgb(*D.rgb(a)); c.paint(); c.save(); c.translate(cx,cy); c.rotate(t*.16)
    for i in range(n): c.move_to(0,0); c.line_to(math.cos(i*TAU/n)*2400,math.sin(i*TAU/n)*2400); c.line_to(math.cos((i+.5)*TAU/n)*2400,math.sin((i+.5)*TAU/n)*2400); c.close_path()
    c.set_source_rgb(*D.rgb(b)); c.fill(); c.restore()
    for y in range(0,H+40,40):   # printed dots, bigger towards the bottom
        r=max(0,(y-760)/1160)*15
        if r>1:
            for x in range(0,W+40,40): c.new_sub_path(); c.arc(x+(20 if (y//40)%2 else 0),y,r,0,7)
    c.set_source_rgba(*D.INK,.16); c.fill()
PAL={"migs":("#1FA39A","#35C2B6"),"bea":("#F0544F","#FF7A6B"),"dan":("#8E3B46","#A9505A"),"rico":("#F2A900","#FFC83D"),"jopay":("#E0567A","#F27F9A")}
def bust(c,k,x,y,z,t,face,m=0,tk=0,yaw=0):
    """character cut out like a sticker"""
    c.push_group(); act.character(c,k,x,y,z,t,face,m,.6,tk,(0,0),yaw); p=c.pop_group()
    for r,col in((24,(1,1,1)),(0,None)):
        if col:
            c.set_source_rgb(*D.INK)
            for i in range(12): c.save(); c.translate(math.cos(i*TAU/12)*(r+9),math.sin(i*TAU/12)*(r+9)); c.mask(p); c.restore()
            c.set_source_rgb(*col)
            for i in range(12): c.save(); c.translate(math.cos(i*TAU/12)*r,math.sin(i*TAU/12)*r); c.mask(p); c.restore()
        else: c.set_source(p); c.paint()
def splash(c,g,line,u,t,F,m,tk):
    k=g.get("who",line["who"]); a,b=PAL[k]; burst(c,a,b,t); e=back(u/.30); sh=10*math.exp(-u*7)*math.sin(u*70)
    bust(c,k,540+sh,900+(1-e)*1100,1.62*(1+.05*m),t,F,m,tk)
    R=g["text"].split("|"); e2=back((u-.12)/.25)
    if u>.12:
        c.save(); c.translate(540,g.get("y",300+(3-len(R))*20)); c.rotate(-.05); c.scale(e2,e2)
        for i,s in enumerate(R): comic(c,s,0,i*150,170,"#FFD84D" if i==len(R)-1 and k!="rico" else "#ffffff")
        c.restore()
def versus(c,g,u,t):
    a,b=g["vs"]; e=ease(u/.22)
    for k,sg in((a,-1),(b,1)):
        c.save(); D.poly(c,*(((0,0),(W,0),(W,760),(0,1160)) if sg<0 else ((0,1160),(W,760),(W,H),(0,H)))); c.clip(); burst(c,*PAL[k],t*sg,540,560 if sg<0 else 1440)
        bust(c,k,540+sg*(1-e)*1100+sg*-90,(610 if sg<0 else 1330),1.28,t,act.FACE[g.get("faces",["excited","camera"])[0 if sg<0 else 1]],yaw=.35*-sg); c.restore()
        n=g.get("names",["",""])[0 if sg<0 else 1]; c.save(); c.translate(0,0); comic(c,n,790 if sg<0 else 300,(330 if sg<0 else 1700),92,"#ffffff",520,24); c.restore()
    c.set_line_width(34); c.set_source_rgb(*D.INK); c.move_to(-20,1168); c.line_to(W+20,752); c.stroke(); c.set_line_width(16); c.set_source_rgb(1,1,1); c.move_to(-20,1168); c.line_to(W+20,752); c.stroke()
    if u>.2: z=back((u-.2)/.22); c.save(); c.translate(540,1030); c.rotate(-.08); c.scale(max(.01,z),max(.01,z)); comic(c,"VS",0,0,300,"#FFD84D",out=44); c.restore()
def chat(c,g,cast,u,t):
    """phone in front of the lens; messages pop in one by one, then the dots nobody trusts"""
    c.set_source_rgba(.06,.05,.14,.62); c.paint(); e=back(u/.28); c.save(); c.translate(0,(1-e)*1500)
    D.rr(c,130,220,820,1230,80); D.fill(c,"#22192B",10); D.rr(c,162,252,756,1166,56); D.fill(c,"#F3F1F7",0); D.rr(c,162,252,756,150,50); D.fill(c,cast[g["with"]]["color"],0); c.rectangle(162,330,756,72); D.fill(c,cast[g["with"]]["color"],0)
    c.save(); D.ell(c,246,332,50,50); D.fill(c,"#ffffff",0); D.ell(c,246,332,46,46); c.clip(); act.character(c,g["with"],246,346,.30,t,act.FACE["happy"],props=False); c.restore()
    D.text(c,cast[g["with"]]["name"].title(),320,326,46,"#ffffff",anchor="l"); D.text(c,g.get("status","online"),320,370,30,"#ffffff",bold=False,anchor="l"); y=460
    for i,(who,txt,at) in enumerate(g["msgs"]):
        if u<at: break
        z=back((u-at)/.2); me=who!=g["with"]; c.select_font_face("Poppins",cairo.FONT_SLANT_NORMAL,cairo.FONT_WEIGHT_NORMAL); c.set_font_size(50); w=c.text_extents(txt)[4]+70; x=(880-w) if me else 200
        c.save(); c.translate(880 if me else 200,y+50); c.scale(max(.01,z),max(.01,z)); c.translate(-(880 if me else 200),-(y+50)); D.rr(c,x,y,w,100,44); D.fill(c,"#24406F" if me else "#ffffff",0 if me else 4); D.text(c,txt,x+35,y+67,50,"#ffffff" if me else "#22192B",bold=False,anchor="l"); c.restore(); y+=126
    if g.get("typing") and u>g["typing"]:
        D.rr(c,200,y,190,96,44); D.fill(c,"#ffffff",4)
        for i in range(3): D.ell(c,250+i*45,y+48-max(0,math.sin(t*8-i*.9))*16,14,14); D.fill(c,"#9a93ab",0)
        D.text(c,"is typing...",410,y+62,36,"#9a93ab",bold=False,anchor="l"); y+=120
    if g.get("seen") and u>g["seen"]: D.text(c,"Seen",850,y+30,34,"#9a93ab",bold=False)
    c.restore()
def meter(c,h,v,hurt):
    """how much of this person is left"""
    x,y=60,176; sh=math.sin(hurt*60)*9*hurt; c.save(); c.translate(sh,0); col="#5BD68A" if v>55 else "#FFC83D" if v>25 else "#F0445F"
    D.rr(c,x,y,470,92,26); D.fill(c,"#22192B",0); D.text(c,h["label"],x+26,y+36,30,"#ffffff",anchor="l"); D.text(c,f"{int(round(v))}%",x+392,y+36,30,col)
    D.rr(c,x+22,y+50,426,26,13); D.fill(c,"#4b4260",0); w=426*max(2,v)/100; D.rr(c,x+22,y+50,max(26,w),26,13); D.fill(c,col,0); c.restore()
def warning(c,txt,u,d):
    e=ease(u/.16)*(1-ease((u-d+.15)/.15))
    if e<=0: return
    c.set_source_rgba(.94,.20,.25,.16*e*(1 if int(u*9)%2 else .3)); c.paint()
    for y0,sg in((0,-1),(H,1)):
        yy=y0+(-1 if sg>0 else 0)*150*e if sg>0 else -150+150*e; c.save(); c.rectangle(0,yy,W,150); c.clip(); c.set_source_rgb(*D.rgb("#FFC83D")); c.paint()
        for i in range(-3,16): x=i*110+(u*260%110); D.poly(c,(x,yy),(x+55,yy),(x-20,yy+150),(x-75,yy+150)); D.fill(c,"#22192B",0)
        c.restore()
    c.save(); c.translate(540,820); c.scale(back(u/.2),e); D.rr(c,-560,-130,1120,250,1); D.fill(c,"#22192B",0); comic(c,"! WARNING !",0,-28,96,"#F0445F",900,10); comic(c,txt,0,78,92,"#FFD84D",940,10); c.restore()
def air(c,t,light):
    """sun rays and floating dust"""
    if light=="night": return
    col=(1,.97,.82) if light=="day" else (1,.74,.42)
    for i in range(4):
        x=-260+i*330+math.sin(t*.12+i)*30; g=cairo.LinearGradient(x,0,x+760,1500); g.add_color_stop_rgba(0,*col,.15); g.add_color_stop_rgba(1,*col,0); c.move_to(x,-20); c.line_to(x+150,-20); c.line_to(x+980,1700); c.line_to(x+640,1700); c.close_path(); c.set_source(g); c.fill()
    r=random.Random(5)
    for i in range(34):
        x=(r.random()*W+t*r.uniform(-14,22))%W; y=(r.random()*H-t*r.uniform(4,20))%H; z=r.uniform(2,7); c.new_sub_path(); c.arc(x,y,z,0,7); c.set_source_rgba(*col,.10+.30*max(0,math.sin(t*r.uniform(.6,1.6)+i))); c.fill()
