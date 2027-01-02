"""python run.py make            next episode -> site/NNN.mp4
python run.py post check|test|post [platforms] [episode]   connections only / upload without publishing / publish
python run.py render 002       re-render one episode"""
import sys, os, json, glob
R=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(R,"engine"))
load=lambda *p: json.load(open(os.path.join(R,*p),encoding="utf8"))
def next_ep():
    done=load("posted.json")
    for f in sorted(glob.glob(os.path.join(R,"episodes","*.json"))):
        if os.path.basename(f)[:-5] not in done: return load("episodes",os.path.basename(f))
def render(ep,folder):
    import render as r
    os.makedirs(os.path.join(R,folder),exist_ok=True); out=os.path.join(R,folder,ep.get("file",ep["id"])+".mp4"); s=r.build(ep,load("cast.json"),out); print(f"{out} {s:.1f}s {os.path.getsize(out)/1e6:.1f} MB")
def short(n):
    """the tighter cut for YouTube: without the scenes and lines marked "long" """
    ep=load("episodes",n+".json"); S=ep["scenes"]
    if not any(x.get("long") for s in S for x in [s]+s["lines"]): return
    ep["scenes"]=[dict(s,lines=[l for l in s["lines"] if not l.get("long")]) for s in S if not s.get("long")]; ep["end"]=1.5; ep["file"]=n+".short"; return ep
cmd=sys.argv[1] if len(sys.argv)>1 else ""
if cmd=="make":
    ep=next_ep()
    if not ep: import write; ep=write.new_episode()
    render(ep,"site")
elif cmd=="live": print("live="+str(bool(load("cast.json").get("live"))).lower())
elif cmd=="due": import post; print("true" if post.any_due() else "false")
elif cmd=="post": import post; a=sys.argv[2:]+["","",""]; post.run(a[0] or "check",a[1],a[2],"daily" in sys.argv)
elif cmd=="video":   # python run.py video [NNN] FOLDER: the video TikTok gets next
    import post, shutil; h=post.finished(); q=[sys.argv[2]] if sys.argv[2] else post.queue("TikTok",post.load(),h)
    shutil.copy(os.path.join(post.R,"brand","Profile_picture_all_platforms.png"),sys.argv[3])
    if q: shutil.copy(post.fetch(q[0])[0],sys.argv[3])
elif cmd=="render":
    ep=load("episodes",sys.argv[2]+".json"); render(ep,"out")
    ep=short(sys.argv[2])
    if ep: render(ep,"out")
elif cmd=="voices":   # record what is missing for these episodes, listen to every line, make bad ones again
    import voice, write
    N=sys.argv[2:]; E=[load("episodes",n+".json") for n in N]; wrong={e["id"]:b for e in E for b in [write.check(e)] if b}
    if wrong: sys.exit(f"Script problems, nothing recorded: {wrong}")
    rep,stop,used=voice.record([(l["text"],l["who"],l) for e in E for s in e["scenes"] for l in s["lines"] if l.get("text")],load("cast.json"),int(os.environ.get("LINES_PER_REQUEST") or 5)); json.dump(dict(lines=rep,stopped=stop,requests=used),open(os.path.join(R,"out","voices","report.json"),"w",encoding="utf8"),ensure_ascii=False,indent=1)
elif cmd=="qa":
    import qa; o=os.path.join(R,"out",sys.argv[2]); q=qa.video(o+".mp4",o+".jpg"); json.dump(q,open(o+".json","w")); print(sys.argv[2],q)
    o+=".short"
    if os.path.exists(o+".mp4"): q=qa.video(o+".mp4",o+".jpg",25,58); json.dump(q,open(o+".json","w")); print("short",q)
elif cmd=="report":   # python run.py report FOLDER: one page with everything a person still has to look at
    D=sys.argv[2]; g=lambda f: json.load(open(f,encoding="utf8")) if os.path.exists(f) else {}; v=g(os.path.join(D,"voices","report.json")); L=v.get("lines",[]); out=["# Preview report","",f"Voice requests used: {v.get('requests',0)}. Lines recorded: {sum(l['status']=='ok' for l in L)}."]
    if v.get("stopped"): out+=["",f"Stopped early: {v['stopped']} The rest is recorded by itself after the next reset (4 PM in Manila)."]
    for k,t in (("listen","Please listen to these"),("missing","Still to record")):
        X=[l for l in L if l["status"]==k]
        if X: out+=["",f"## {t} ({len(X)})",""]+[f"- **{l['who']}**: {l['text']}"+(f" (heard: {l['heard']})" if k=="listen" else "") for l in X]
    out+=["","## Videos",""]
    for f in sorted(glob.glob(os.path.join(D,"ep-*","*.json"))): q=g(f); out.append(f"- **{os.path.basename(f)[:-5]}**: {q['seconds']} s, "+("; ".join(q["problems"]) or "all checks passed"))
    print("\n".join(out))
elif cmd=="join":   # python run.py join NAME 001 002 003: one long video, no quality loss
    import subprocess; t=os.path.join(R,"out","join.txt"); open(t,"w").write("".join(f"file '{os.path.join(R,'out',n+'.mp4')}'\n" for n in sys.argv[3:])); subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",t,"-c","copy",os.path.join(R,"out",sys.argv[2]+".mp4")],check=True)
elif cmd=="times":   # measure when every word is spoken, for the subtitles (all episodes, or the ones named)
    import times; N=sys.argv[2:] or sorted(os.path.basename(f)[:3] for f in glob.glob(os.path.join(R,"episodes","*.json"))); times.fill([(l["text"],l["who"],l) for n in N for s in load("episodes",n+".json")["scenes"] for l in s["lines"] if l.get("text")],load("cast.json"))
elif cmd=="ready":   # exit 0 when every line of this episode is recorded
    import voice; ok=voice.ready([(l["text"],l["who"],l) for s in load("episodes",sys.argv[2]+".json")["scenes"] for l in s["lines"] if l.get("text")],load("cast.json")); print(sys.argv[2],"ready" if ok else "still needs voices",file=sys.stderr); sys.exit(0 if ok else 1)
else: print(__doc__)
