"""Our own poster: YouTube, Facebook Page and Instagram directly, TikTok through Buffer.
Each platform has its own queue: it gets the first finished episode it has not had yet.
Keys come from GitHub secrets. A platform without a key is skipped."""
import os, json, time, datetime, subprocess, urllib.request, urllib.parse, urllib.error
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); E=os.environ.get
YT=E("YT_API","https://www.googleapis.com"); GO=E("GO_API","https://oauth2.googleapis.com"); FB=E("FB_API","https://graph.facebook.com/v26.0"); UP=E("UP_API","https://rupload.facebook.com"); BU=E("BU_API","https://api.buffer.com")
RAW=E("RAW_URL",f"https://raw.githubusercontent.com/{E('GITHUB_REPOSITORY','lordgemi/gemiopis')}/preview")
WAIT=float(E("POLL","15")); FB_MAX=90.; SECRET=set(); NOTES=[]
class Refused(Exception): "the platform said no, so nothing was posted"
def hide(s):
    s=str(s)
    for k in SECRET: s=s.replace(k,"***")
    return s
def secret(v):
    if v and v not in SECRET:
        SECRET.add(v)
        if E("GITHUB_ACTIONS"): print("::add-mask::"+v,flush=True)
    return v
def note(s): s=hide(s); NOTES.append(s); print("!!",s,flush=True)
def call(url,data=None,head=None,method=None,timeout=600):
    h=dict(head or {})
    if isinstance(data,dict): data=urllib.parse.urlencode(data).encode()
    try:
        r=urllib.request.urlopen(urllib.request.Request(url,data,h,method=method),timeout=timeout); b=r.read(); return (json.loads(b) if b.strip() else {}),r.headers
    except urllib.error.HTTPError as e:
        t=e.read().decode("utf8","replace"); 
        try: j=json.loads(t); j=j.get("error_description") or j.get("error") or j; t=j.get("error_user_msg") or j.get("message") or str(j) if isinstance(j,dict) else str(j)
        except ValueError: pass
        t=hide(f"{e.code}: {t[:400]}")
        if e.code<500: raise Refused(t) from None
        raise RuntimeError(t) from None

# ---- YouTube
class YouTube:
    name="YouTube"
    def on(s): return all(E(k) for k in ("YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN"))
    def login(s,show):
        for k in ("YT_CLIENT_SECRET","YT_REFRESH_TOKEN"): secret(E(k).strip())
        j,_=call(GO+"/token",dict(client_id=E("YT_CLIENT_ID").strip(),client_secret=E("YT_CLIENT_SECRET").strip(),refresh_token=E("YT_REFRESH_TOKEN").strip(),grant_type="refresh_token")); s.h={"Authorization":"Bearer "+secret(j["access_token"])}
        c=call(YT+"/youtube/v3/channels?part=snippet&mine=true",head=s.h)[0].get("items") or []; t=c[0]["snippet"]["title"] if c else "no channel"
        if show.lower() not in t.lower(): raise Refused(f"the key belongs to '{t}', not to a channel named '{show}'. Nothing is posted there.")
        return t
    def send(s,ep,f,secs,test,sure):
        d=open(f,"rb").read(); n=len(d); title=("[TEST] " if test else "")+ep["hook"]+" | Opis Nanaman"
        body={"snippet":{"title":title[:100],"description":ep["text"].replace("<","").replace(">",""),"tags":[w[1:] for w in ep["caption"].split() if w.startswith("#")],"categoryId":"23","defaultLanguage":"fil","defaultAudioLanguage":"fil"},"status":{"privacyStatus":"private" if test else "public","selfDeclaredMadeForKids":False,"containsSyntheticMedia":True}}
        _,h=call(YT+"/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",json.dumps(body).encode(),{**s.h,"Content-Type":"application/json; charset=UTF-8","X-Upload-Content-Length":str(n),"X-Upload-Content-Type":"video/mp4"}); u=h["Location"]; at=0; sure()
        for i in range(5):   # a broken upload goes on where it stopped, so it can never be posted twice
            try: v,_=call(u,d[at:],{**s.h,"Content-Type":"video/mp4","Content-Range":f"bytes {at}-{n-1}/{n}"},"PUT"); break
            except Refused: raise
            except Exception as e:
                if i==4: raise
                print("  upload interrupted, continuing:",hide(e)); time.sleep(WAIT*(i+1)/3)
                try: v,_=call(u,b"",{**s.h,"Content-Range":f"bytes */{n}"},"PUT"); break
                except Refused as q:
                    if not str(q).startswith("308"): raise
                    at=s.got
                except Exception: pass
        st=v.get("status",{}).get("privacyStatus")
        if not test and st and st!="public": note(f"YouTube accepted episode {ep['id']} but set it to {st}. Check it in YouTube Studio.")
        return "https://youtube.com/shorts/"+v["id"]
class _R(urllib.request.HTTPErrorProcessor):   # YouTube answers 308 with the number of bytes it already has
    def http_response(s,req,r):
        if r.status==308 and "bytes */" in (req.get_header("Content-range") or ""): g=r.headers.get("Range"); YouTube.got=int(g.split("-")[1])+1 if g else 0
        return super().http_response(req,r)
    https_response=http_response
urllib.request.install_opener(urllib.request.build_opener(_R))

# ---- Facebook and Instagram share one key
class Meta:
    page=None
    def on(s): return bool(E("META_TOKEN"))
    def login(s,show):
        if not Meta.page:
            t=secret(E("META_TOKEN").strip()); h={"Authorization":"Bearer "+t}; F="id,name,access_token,instagram_business_account{id,username}"
            try: P=call(FB+"/me/accounts?limit=100&fields="+F,head=h)[0].get("data") or []
            except Refused: P=[]                            # a Page key has no list of Pages
            if not P: P=[{**call(FB+"/me?fields=id,name,instagram_business_account{id,username}",head=h)[0],"access_token":t}]
            P=[p for p in P if show.lower() in p.get("name","").lower()]
            if len(P)!=1: raise Refused(f"the key gives access to {len(P)} Pages named '{show}', I need exactly one.")
            Meta.page=P[0]; Meta.t=secret(P[0]["access_token"]); Meta.h={"Authorization":"Bearer "+Meta.t}
            try:
                d=call(FB+"/debug_token?input_token="+urllib.parse.quote(Meta.t),head=Meta.h)[0]["data"]; x=[v for v in (d.get("expires_at"),d.get("data_access_expires_at")) if v]; Meta.days=round((min(x)-time.time())/86400) if x else None
            except Exception: Meta.days=None
            if Meta.days is not None and Meta.days<8: note(f"The Facebook and Instagram key stops working in {Meta.days} day(s). Make a new one, see docs/posting-setup.md, part 3.")
        return s.who()
    def upload(s,url,f):
        r,_=call(url,open(f,"rb").read(),{"Authorization":"OAuth "+Meta.t,"offset":"0","file_size":str(os.path.getsize(f)),"Content-Type":"application/octet-stream"})
        if not r.get("success"): raise Refused(f"upload not accepted: {r}")
class Facebook(Meta):
    name="Facebook"
    def who(s): return Meta.page["name"]
    def send(s,ep,f,secs,test,sure):
        if secs>FB_MAX-.1:   # Reels stop at 90 s; what is cut is the last moment of the end card
            if secs>FB_MAX+2.3: raise Refused(f"{secs:.0f} s is too long for a Reel (90 s)")
            g=f[:-4]+"-fb.mp4"; subprocess.run(["ffmpeg","-v","error","-y","-i",f,"-t",str(FB_MAX-.4),"-c","copy","-movflags","+faststart",g],check=True); f=g
        u=f"{FB}/{Meta.page['id']}/video_reels"; r,_=call(u,{"upload_phase":"start"},Meta.h); v=r["video_id"]; s.upload(r.get("upload_url") or f"{UP}/video-upload/v26.0/{v}",f); sure()
        call(u,{"upload_phase":"finish","video_id":v,"video_state":"DRAFT" if test else "PUBLISHED","title":ep["hook"],"description":ep["text"],"is_ai_generated":"true"},Meta.h)
        for i in range(40):
            try: q=call(f"{FB}/{v}?fields=status,permalink_url",head=Meta.h)[0]
            except Exception: q={}
            st=q.get("status",{}); bad=[p for p in ("uploading_phase","processing_phase","publishing_phase") if st.get(p,{}).get("status")=="error"]
            if bad: raise Refused(f"Facebook could not finish the video: {st[bad[0]]}")
            if st.get("publishing_phase",{}).get("status")=="complete" or test and st.get("processing_phase",{}).get("status")=="complete": break
            time.sleep(WAIT)
        else: note(f"Facebook took episode {ep['id']} but was still working on it after 10 minutes. Check the Page.")
        return "https://www.facebook.com"+q["permalink_url"] if q.get("permalink_url","").startswith("/") else f"https://www.facebook.com/reel/{v}"
class Instagram(Meta):
    name="Instagram"
    def wait(s,c):
        for k in range(60):
            q=call(f"{FB}/{c}?fields=status_code,status",head=Meta.h)[0]; st=q.get("status_code")
            if st=="FINISHED": return
            if st in ("ERROR","EXPIRED"): raise Refused(f"Instagram could not read the video: {q.get('status')}")
            time.sleep(WAIT)
        raise Refused("Instagram was still working on the video after 15 minutes")
    def who(s):
        i=Meta.page.get("instagram_business_account")
        if not i: raise Refused("no Instagram professional account is linked to the Page yet.")
        return "@"+i.get("username","?")
    def send(s,ep,f,secs,test,sure):
        """Instagram fetches the video from its public address. Direct upload fails for longer Reels, so it is only the second try."""
        i=Meta.page["instagram_business_account"]["id"]; base={"media_type":"REELS","caption":ep["text"],"share_to_feed":"true","is_ai_generated":"true"}; url=RAW+"/"+ep["id"]+".mp4"
        try: c=call(f"{FB}/{i}/media",{**base,"video_url":url},Meta.h)[0]["id"]; s.wait(c)
        except Refused as e:
            print("  by address:",hide(e),"- trying a direct upload"); r,_=call(f"{FB}/{i}/media",{**base,"upload_type":"resumable"},Meta.h); c=r["id"]; s.upload(r.get("uri") or f"{UP}/ig-api-upload/v26.0/{c}",f); s.wait(c)
        if test: return "accepted by Instagram, not published"
        sure(); m=call(f"{FB}/{i}/media_publish",{"creation_id":c},Meta.h)[0]["id"]
        try: return call(f"{FB}/{m}?fields=permalink",head=Meta.h)[0]["permalink"]
        except Exception: return "media "+m

# ---- TikTok allows public posts only from approved companies, so this one goes through Buffer
def five(x):
    """TikTok: reach grows with relevant hashtags up to five, so fill up to five"""
    for h in ("#pinoycomedy","#pinoyanimation"):
        if len([w for w in x.split() if w.startswith("#")])<5 and h not in x:
            L=x.split("\n"); i=max(j for j,l in enumerate(L) if "#" in l) if "#" in x else len(L)-1; L[i]+=" "+h; x="\n".join(L)
    return x
class TikTok:
    name="TikTok"
    def on(s): return bool(E("BUFFER_API_KEY"))
    def gql(s,q,v=None):
        d=call(BU,json.dumps({"query":q,"variables":v or {}}).encode(),{"Content-Type":"application/json","Authorization":"Bearer "+secret(E("BUFFER_API_KEY").strip())})[0]
        if d.get("errors"): raise Refused(d["errors"])
        return d["data"]
    def login(s,show):
        C=[c for o in s.gql("query { account { organizations { id } } }")["account"]["organizations"] for c in s.gql("query { channels(input: { organizationId: %s }) { id name service } }"%json.dumps(o["id"]))["channels"] if c["service"]=="tiktok"]
        if len(C)!=1: raise Refused(f"Buffer has {len(C)} TikTok accounts connected, I need exactly one.")
        s.ch=C[0]; return s.ch["name"]
    def send(s,ep,f,secs,test,sure):
        url=(E("SITE_URL") or RAW).rstrip("/")+f"/{ep['id']}.mp4"   # our page, or the same file straight from GitHub
        for k in range(8):   # a new file on Pages needs a moment
            try: call(url,method="HEAD"); break
            except Exception as e:
                if k==7: raise Refused(f"the video is not reachable for Buffer at {url} ({hide(e)})")
                time.sleep(WAIT)
        due=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%S.000Z"); when={"mode":"addToQueue","saveToDraft":True} if test else {"mode":"customScheduled","dueAt":due}
        sure()
        r=s.gql("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename ... on PostActionSuccess { post { id } } ... on MutationError { message } } }",{"i":{"text":five(ep["text"]),"channelId":s.ch["id"],"schedulingType":"automatic",**when,"metadata":{"tiktok":{"isAiGenerated":True}},"assets":[{"video":{"url":url}}]}})["createPost"]
        if "post" not in r: raise Refused(r.get("message") or r)
        return "saved as a draft in Buffer" if test else "given to Buffer"

ALL=[YouTube(),Facebook(),Instagram(),TikTok()]
# ---- the queue
def git(*a): return subprocess.run(["git","-C",R,*a],check=True,capture_output=True).stdout
def finished():
    """episodes with a script and a finished video on the preview branch"""
    d=E("VIDEOS"); have=os.listdir(d) if d else git("ls-tree","--name-only","origin/preview").decode().split(); return sorted(x[:-4] for x in have if x.endswith(".mp4") and x[:-4].isdigit() and os.path.exists(os.path.join(R,"episodes",x[:-4]+".json")))
def fetch(n,short=False):
    """short = the tighter cut (NNN.short.mp4), when this episode has one"""
    d=E("VIDEOS"); n+=".short" if short and n+".short.mp4" in (os.listdir(d) if d else git("ls-tree","--name-only","origin/preview").decode().split()) else ""
    f=os.path.join(R,"out","post",n+".mp4"); os.makedirs(os.path.dirname(f),exist_ok=True)
    if not os.path.exists(f):
        d=E("VIDEOS"); b=open(os.path.join(d,n+".mp4"),"rb").read() if d else git("show",f"origin/preview:{n}.mp4"); open(f,"wb").write(b)
    s=float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f],check=True,capture_output=True,text=True).stdout); return f,s
def episode(n):
    e=json.load(open(os.path.join(R,"episodes",n+".json"),encoding="utf8")); e.setdefault("hook",e["title"]); e["text"]=e["hook"]+"\n\n"+e["caption"]+"\n\nAI-generated cartoon. Fictional team, real pain."; return e
PF=E("POSTED") or os.path.join(R,"posted.json")
def load(): return json.load(open(PF,encoding="utf8")) if os.path.exists(PF) else {}
def queue(name,done,have,today=None):
    """in order of number; an episode with "on": "2027-01-04" waits for that day and then goes before the others;
    "hold": true waits until the owner has approved it"""
    today=today or datetime.datetime.now(PH).date().isoformat(); J={n:json.load(open(os.path.join(R,"episodes",n+".json"),encoding="utf8")) for n in have}; have=[n for n in have if not J[n].get("hold")]; on={n:J[n].get("on","") for n in have}
    return sorted((n for n in have if name not in done.get(n,{}) and on[n]<=today),key=lambda n:(not on[n],on[n],n))
PH=datetime.timezone(datetime.timedelta(hours=8))
def due(name,done,cast,now=None):
    """Is it this platform's turn? Launch day has several times, every other day has one (hours in Manila, see "plan" in cast.json).
    A late or missed run catches up, but two episodes are never closer than 45 minutes."""
    now=now or datetime.datetime.now(PH); P=cast["plan"]; L=P["launch"]
    if now.date().isoformat()<L["date"]: return False
    H=L["hours"] if now.date().isoformat()==L["date"] else P["daily"]; W=[datetime.datetime.fromisoformat(v[name]["when"]).astimezone(PH) for v in done.values() if name in v]
    return sum(w.date()==now.date() for w in W)<sum(h<=now.hour for h in H) and (not W or now-max(W)>datetime.timedelta(minutes=45))
def any_due(cast=None):
    cast=cast or json.load(open(os.path.join(R,"cast.json"),encoding="utf8")); N=[x for x in E("CONNECTED","YouTube,Facebook,Instagram").split(",") if x]; return bool(cast.get("live")) and any(due(n,load(),cast) for n in N)
def numbers(p,done):
    """how the posted episodes are doing (reads only)"""
    I={u.rstrip("/").split("/")[-1]:n for n,v in sorted(done.items()) for u in [v.get(p.name,{}).get("link","")] if u.startswith("http")}; say=lambda *a: print("   #",p.name,*a)
    if p.name=="YouTube" and I:
        for v in call(YT+"/youtube/v3/videos?part=snippet,statistics,status,contentDetails&id="+",".join(I),head=p.h)[0].get("items",[]):
            s=v.get("statistics",{}); q=v.get("status",{}); c=v.get("contentDetails",{}); say(I[v["id"]],"views",s.get("viewCount"),"likes",s.get("likeCount"),"comments",s.get("commentCount"),"|",q.get("privacyStatus"),q.get("uploadStatus"),"kids",q.get("madeForKids"),"blocked",c.get("regionRestriction"),"rating",c.get("contentRating"),c.get("duration"),v["snippet"]["publishedAt"])
        c=call(YT+"/youtube/v3/channels?part=statistics,status&mine=true",head=p.h)[0]["items"][0]; say("channel",c.get("statistics"),c.get("status"))
    if p.name=="Facebook":
        for i,n in I.items(): j=call(FB+f"/{i}?fields=views,likes.summary(true).limit(0),comments.summary(true).limit(0)",head=Meta.h)[0]; say(n,"views",j.get("views"),"likes",j.get("likes",{}).get("summary",{}).get("total_count"),"comments",j.get("comments",{}).get("summary",{}).get("total_count"))
    if p.name=="Instagram":
        for v in call(FB+f"/{Meta.page['instagram_business_account']['id']}/media?fields=permalink,like_count,comments_count&limit=30",head=Meta.h)[0].get("data",[]): say(I.get(v.get("permalink","").rstrip("/").split("/")[-1],"?"),"likes",v.get("like_count"),"comments",v.get("comments_count"))
def run(what,only="",want="",daily=False):
    """what: check (connections only), test (uploads, nothing public), post"""
    cast=json.load(open(E("CAST") or os.path.join(R,"cast.json"),encoding="utf8")); show=cast["show"]; have=finished(); done=load(); out=[]; ids=[x.strip().lower() for x in only.split(",") if x.strip()]
    if what=="post" and not cast.get("live"): print('Posting is locked ("live" is false in cast.json). Nothing was sent.'); return
    if want and want not in have: raise SystemExit(f"Episode {want} has no finished video. Finished: {' '.join(have)}")
    for p in ALL:
        if ids and p.name.lower() not in ids: continue
        if not p.on(): out.append(f"- **{p.name}**: not connected yet"); print(out[-1]); continue
        n=None
        try:
            who=p.login(show)
            if what=="check":
                try: numbers(p,done)
                except Exception as e: print("   no numbers:",hide(e))
            if what=="check": left=len(queue(p.name,done,have)); out.append(f"- **{p.name}**: connected as {who}, {left} episodes waiting"); print(out[-1]); continue
            if daily and not due(p.name,done,cast): out.append(f"- **{p.name}**: not its turn yet"); print(out[-1]); continue
            q=[want] if want else (have if what=="test" else queue(p.name,done,have))
            if not q: out.append(f"- **{p.name}**: no finished episode left"); print(out[-1]); continue
            n=q[0]
            if what=="post" and p.name in done.get(n,{}): out.append(f"- **{p.name}**: already has episode {n}"); print(out[-1]); continue
            f,secs=fetch(n,p.name=="YouTube"); ep=episode(n); print(f"{p.name} ({who}): episode {n}, {secs:.1f} s",flush=True)
            def sure():   # from here on the platform may publish it, so write that down first
                if what=="post": done.setdefault(n,{})[p.name]={"when":datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),"link":"not confirmed"}; save(done)
            link=p.send(ep,f,secs,what=="test",sure)
            if what=="post": done[n][p.name]["link"]=link; save(done)
            out.append(f"- **{p.name}** ({who}): episode {n} {'test ok' if what=='test' else 'posted'}, {link}"); print(out[-1],flush=True)
            left=len(queue(p.name,done,have))
            if what=="post" and left in (3,0): note(f"{p.name} has {left} finished episodes left.")
        except Refused as e:
            if what=="post" and done.get(n,{}).get(p.name,{}).get("link")=="not confirmed": del done[n][p.name]; save(done)
            note(f"{p.name}: {e}"); out.append(f"- **{p.name}**: failed, {hide(e)}")
        except Exception as e:
            m="It may or may not be online, so I won't send it again by myself. Please look." if what=="post" and done.get(n,{}).get(p.name,{}).get("link")=="not confirmed" else "Nothing was posted. The next run tries again."
            note(f"{p.name}: {type(e).__name__} {e}. {m}"); out.append(f"- **{p.name}**: problem, {hide(e)}")
    o=os.path.join(R,"out","post"); os.makedirs(o,exist_ok=True); open(os.path.join(o,"summary.md"),"w",encoding="utf8").write("\n".join(out)+"\n")
    if NOTES: open(os.path.join(o,"notes.md"),"w",encoding="utf8").write("\n".join("- "+x for x in NOTES)+"\n")
def save(d): json.dump(d,open(PF,"w",encoding="utf8"),indent=1,ensure_ascii=False)
