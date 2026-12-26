"""Things on desks, walls and shelves. Every prop says something about its owner. Drawn 1000 units = 1 metre, standing on (0,0)."""
import math, datetime
import cairocffi as cairo
import draw as D
from draw import rr, ell, fill, stroke, poly, text, INK
XMAS = datetime.date.today().month >= 9   # ber months na
def noodles(c):
    poly(c,(-52,-110),(52,-110),(38,0),(-38,0)); fill(c,"#F25F4C",8); c.rectangle(-46,-74,92,34); fill(c,"#FFE9A8",0); rr(c,-58,-122,116,18,8); fill(c,"#ffffff",7)
    c.move_to(16,-118); c.line_to(52,-210); stroke(c,15); c.move_to(16,-118); c.line_to(52,-210); stroke(c,8,"#E9EEF4")
def can(c,col="#5BE06A",word="GISING"):
    rr(c,-32,-128,64,128,12); fill(c,"#2A2738",8); c.rectangle(-28,-92,56,52); fill(c,col,0); text(c,word,0,-58,17,"#22192B"); rr(c,-26,-138,52,14,5); fill(c,"#C9CEDA",6)
def milktea(c):
    c.move_to(12,-150); c.line_to(26,-236); stroke(c,18); c.move_to(12,-150); c.line_to(26,-236); stroke(c,11,"#F0544F")
    poly(c,(-48,-160),(48,-160),(36,0),(-36,0)); fill(c,"#E3B98A",8)
    for x,y in((-20,-16),(2,-20),(22,-15),(-10,-38),(14,-40),(-26,-42)): ell(c,x,y,10,10); fill(c,"#3A241C",0)
    rr(c,-54,-172,108,18,8); fill(c,"#F9F4EA",7)
def frame(c,kind="fam"):
    poly(c,(-70,-160),(70,-160),(70,0),(-70,0)); fill(c,"#A8703F",8); c.rectangle(-54,-144,108,128); fill(c,"#BFE3F5",5)
    if kind=="cat": ell(c,0,-64,34,30); fill(c,"#F2A65A",6); poly(c,(-30,-84),(-24,-112),(-8,-92)); fill(c,"#F2A65A",6); poly(c,(30,-84),(24,-112),(8,-92)); fill(c,"#F2A65A",6); ell(c,-12,-68,4,6); fill(c,INK,0); ell(c,12,-68,4,6); fill(c,INK,0)
    else:
        for x,h,q in((-26,1,"#F0544F"),(4,1.15,"#24406F"),(32,.75,"#F2B632")): rr(c,x-14,-62*h,28,50*h,10); fill(c,q,4); ell(c,x,-76*h,13,14); fill(c,"#D9A06F",4)
def robot(c):
    rr(c,-34,-92,68,60,10); fill(c,"#8E9BC4",8); rr(c,-28,-146,56,48,12); fill(c,"#FF8A3D",8); ell(c,-11,-122,7,8); fill(c,"#ffffff",4); ell(c,11,-122,7,8); fill(c,"#ffffff",4); c.move_to(0,-146); c.line_to(0,-168); stroke(c,7); ell(c,0,-172,8,8); fill(c,"#F0544F",4)
    for q in(-1,1): rr(c,q*22-10,-34,20,34,6); fill(c,"#5B6478",6); rr(c,q*44-9,-90,18,46,8); fill(c,"#5B6478",6)
def trophy(c,word="BEST IN CALLS"):
    rr(c,-62,-44,124,44,6); fill(c,"#5A3A2A",8); text(c,word,0,-16,15,"#FFD84D"); c.rectangle(-10,-80,20,38); fill(c,"#F2B632",6)
    for q in(-1,1): c.new_sub_path(); c.arc(q*46,-136,24,0,2*math.pi); stroke(c,11,"#F2B632")
    c.move_to(-48,-176); c.line_to(48,-176); c.curve_to(48,-104,24,-80,0,-80); c.curve_to(-24,-80,-48,-104,-48,-176); c.close_path(); fill(c,"#FFD166",8)
def fan(c,t=0):
    rr(c,-56,-18,112,18,8); fill(c,"#5B6478",7); c.rectangle(-9,-96,18,80); fill(c,"#8C93A6",6); ell(c,0,-160,82,82); fill(c,"#DCEBF2",9)
    for i in range(3): a=t*17+i*2.094; ell(c,math.cos(a)*36,-160+math.sin(a)*36,36,17,a); fill(c,"#3FA7D6",5)
    for r in(34,58): ell(c,0,-160,r,r); stroke(c,3,"#8C93A6")
    ell(c,0,-160,14,14); fill(c,"#33303D",0)
def pens(c):
    for x,q,h in((-16,"#F0544F",96),(2,"#24406F",112),(18,"#F2B632",90)): c.move_to(x*.6,-50); c.line_to(x*1.5,-h-20); stroke(c,15); c.move_to(x*.6,-50); c.line_to(x*1.5,-h-20); stroke(c,8,q)
    rr(c,-32,-74,64,74,8); fill(c,"#ffffff",7)
def tissue(c): poly(c,(-20,-62),(-34,-120),(0,-100),(30,-128),(22,-62)); fill(c,"#ffffff",6); rr(c,-74,-64,148,64,8); fill(c,"#8FD3F4",8); ell(c,0,-60,30,7); fill(c,INK,0)
def balloon(c,t=0):
    x=math.sin(t*1.1)*16; c.move_to(0,0); c.curve_to(-20,-180,30+x,-300,x,-430); stroke(c,5); ell(c,x,-520,78,92); fill(c,"#F2B632",9); ell(c,x-26,-556,15,24,.5); fill(c,"#FFF1C9",0); text(c,"WELCOME",x,-510,28,"#22192B")
def bear(c):
    ell(c,0,-46,44,46); fill(c,"#C98D5E",8); ell(c,0,-44,24,28); fill(c,"#F2D3AE",0)
    for q in(-1,1): ell(c,q*30,-142,15,15); fill(c,"#C98D5E",7); ell(c,q*42,-56,15,24,q*.5); fill(c,"#C98D5E",7)
    ell(c,0,-114,40,36); fill(c,"#C98D5E",8); ell(c,0,-104,17,13); fill(c,"#F2D3AE",0); [ (ell(c,q*14,-122,5,6),fill(c,INK,0)) for q in(-1,1)]; ell(c,0,-110,6,4); fill(c,INK,0)
def mug(c,word,col="#ffffff"): rr(c,-44,-98,88,98,12); fill(c,col,8); c.new_sub_path(); c.arc(50,-50,22,-1.5,1.5); stroke(c,10); [text(c,w,0,-62+i*20,18,"#22192B" if col!="#22192B" else "#ffffff") for i,w in enumerate(word.split())]
def bottle(c,col="#7BD0EC"): rr(c,-30,-150,60,150,16); fill(c,col,8); c.rectangle(-26,-70,52,34); fill(c,"#ffffff",0); rr(c,-16,-176,32,28,6); fill(c,"#24406F",7)
def papers(c,n=6):
    for i in range(n): rr(c,-80+(i*37%13),-14*(i+1),150,13,2); fill(c,"#ffffff" if i%3 else "#FFF1A8",4)
def donuts(c):
    poly(c,(-150,-30),(150,-30),(170,0),(-170,0)); fill(c,"#F7A8C0",8)
    for i,q in enumerate(("#F0544F","#5A3A2A","#F2B632","#F7A8C0")): ell(c,-105+i*70,-42,34,20); fill(c,q,6); ell(c,-105+i*70,-44,9,5); fill(c,"#FFF1C9",4)
def laptopback(c): rr(c,-170,-210,340,206,14); fill(c,"#9AA1B5",9); ell(c,0,-105,24,24); fill(c,"#E9EEF4",5); rr(c,-190,-10,380,18,8); fill(c,"#6C7286",7)
def parol(c,t=0):
    c.move_to(0,-400); c.line_to(0,-300); stroke(c,6); P=[(math.sin(i*math.pi/5)*(150 if i%2==0 else 64),-170-math.cos(i*math.pi/5)*(150 if i%2==0 else 64)) for i in range(10)]
    for q in(-60,60): c.move_to(q*.9,-60); c.line_to(q*1.15,60); stroke(c,16); c.move_to(q*.9,-60); c.line_to(q*1.15,60); stroke(c,9,"#F0544F")
    poly(c,*P); fill(c,"#FFD84D",10); on=int(t*3)%2
    for i in range(5): a=P[2*i]; b=P[(2*i+1)%10]; e=P[(2*i-1)%10]; poly(c,(0,-170),b,a); fill(c,("#F0544F","#1FA39A")[(i+on)%2],5); 
    ell(c,0,-170,30,30); fill(c,"#ffffff" if on else "#FFF1A8",6)
def bin_(c):
    for x,y,r in((-40,-300,46),(30,-316,52),(-4,-344,44)): ell(c,x,y,r,r*.8); fill(c,"#ffffff",7)
    poly(c,(-120,-290),(120,-290),(92,0),(-92,0)); fill(c,"#5B6478",10); [(c.move_to(x,-280),c.line_to(x*.8,-10),stroke(c,4)) for x in(-60,0,60)]; ell(c,170,-24,34,24); fill(c,"#ffffff",7)
def printer(c,t=0):
    rr(c,-260,-560,520,560,16); fill(c,"#8C93A6",10); rr(c,-290,-860,580,310,26); fill(c,"#E9EEF4",11); rr(c,-210,-700,420,60,10); fill(c,"#33303D",7); w=math.sin(t*9)*5
    poly(c,(-170,-660),(170,-660),(190+w,-470),(60,-520),(-40,-450+w),(-190,-500)); fill(c,"#ffffff",7); rr(c,130,-830,110,60,8); fill(c,"#F0544F" if int(t*2)%2 else "#7a2a2a",6)
    c.save(); c.rotate(-.05); rr(c,-190,-830,290,110,6); fill(c,"#FFF1A8",7); text(c,"SIRA NA NAMAN",-45,-785,32,"#22192B"); text(c,"- IT",-45,-745,28,"#22192B"); c.restore()
def dispenser(c):
    rr(c,-150,-900,300,900,20); fill(c,"#E9EEF4",10); rr(c,-110,-1260,220,370,50); fill(c,"#9ADBF2",10); rr(c,-80,-1120,160,60,14); fill(c,"#ffffff",0); rr(c,-100,-760,200,150,10); fill(c,"#33303D",6)
    for x,q in((-45,"#F0544F"),(45,"#3FA7D6")): rr(c,x-20,-750,40,40,6); fill(c,q,6)
def poster(kind):
    A={"team":("#1FA39A","TEAMWORK","para lahat may kasalanan"),"hang":("#F0544F","KAPIT LANG","malapit na ang sweldo"),"asap":("#24406F","ASAP","As Soon As Panic"),"fam":("#F2B632","PAMILYA TAYO DITO","kaya walang OT pay")}[kind]
    def f(q):
        rr(q,-500,-640,1000,1280,18); fill(q,"#ffffff",22); q.rectangle(-440,-580,880,760); fill(q,A[0],10)
        if kind=="team": [(ell(q,x,-130,95,95),fill(q,k,14),poly(q,(x-120,180),(x-70,-30),(x+70,-30),(x+120,180)),fill(q,k,14)) for x,k in((-230,"#F2B632"),(0,"#F0544F"),(230,"#ffffff"))]; q.move_to(-230,60); q.line_to(230,60); stroke(q,26)
        elif kind=="hang": q.move_to(-440,-420); q.line_to(440,-420); stroke(q,30); ell(q,0,-60,130,110); fill(q,"#F2A65A",16); [(poly(q,(s*110,-120),(s*90,-230),(s*30,-160)),fill(q,"#F2A65A",14),q.move_to(s*70,-140),q.line_to(s*60,-410),stroke(q,44),q.move_to(s*70,-140),q.line_to(s*60,-410),stroke(q,24,"#F2A65A"),ell(q,s*45,-80,16,22),fill(q,INK,0)) for s in(-1,1)]
        elif kind=="asap": poly(q,(-40,-520),(180,-520),(50,-250),(200,-250),(-140,140),(-30,-160),(-190,-160)); fill(q,"#FFD84D",20)
        else: poly(q,(-300,-160),(0,-440),(300,-160)); fill(q,"#F0544F",18); q.rectangle(-230,-160,460,300); fill(q,"#ffffff",18); q.rectangle(-60,-20,120,160); fill(q,"#33303D",12)
        text(q,A[1],0,330,min(150,1500/len(A[1])),"#22192B"); text(q,A[2],0,470,min(74,1650/len(A[2])),"#5B6478")
    return f
