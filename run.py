"""python run.py make            next episode -> site/NNN.mp4
python run.py post BASE_URL    queue it on all channels
python run.py render 002       re-render one episode"""
import sys, os, json, glob
R=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(R,"engine"))
load=lambda *p: json.load(open(os.path.join(R,*p),encoding="utf8"))
def next_ep():
    done=load("posted.json")
    for f in sorted(glob.glob(os.path.join(R,"episodes","*.json"))):
        if not done.get(os.path.basename(f)[:-5],{}).get("complete"): return load("episodes",os.path.basename(f))
def render(ep,folder):
    import render as r
    os.makedirs(os.path.join(R,folder),exist_ok=True); out=os.path.join(R,folder,ep["id"]+".mp4"); s=r.build(ep,load("cast.json"),out); print(f"{out} {s:.1f}s {os.path.getsize(out)/1e6:.1f} MB")
cmd=sys.argv[1] if len(sys.argv)>1 else ""
if cmd=="make":
    ep=next_ep()
    if not ep: import write; ep=write.new_episode()
    render(ep,"site")
elif cmd=="live": print("live="+str(bool(load("cast.json").get("live"))).lower())
elif cmd=="post": import post; ep=next_ep(); post.post(ep,sys.argv[2].rstrip("/")+f"/{ep['id']}.mp4")
elif cmd=="render": render(load("episodes",sys.argv[2]+".json"),"out")
elif cmd=="voices":   # all lines of several episodes at once: one request per character, not one per character per episode
    import voice; voice.speak([(l["text"],l["who"],l) for n in sys.argv[2:] for s in load("episodes",n+".json")["scenes"] for l in s["lines"] if l.get("text")],load("cast.json"))
elif cmd=="ready":   # exit 0 when every line of this episode is recorded
    import voice; ok=voice.ready([(l["text"],l["who"],l) for s in load("episodes",sys.argv[2]+".json")["scenes"] for l in s["lines"] if l.get("text")],load("cast.json")); print(sys.argv[2],"ready" if ok else "still needs voices",file=sys.stderr); sys.exit(0 if ok else 1)
else: print(__doc__)
