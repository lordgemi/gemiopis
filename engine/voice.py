"""Voices. Each character keeps one fixed voice forever (see cast.json)."""
import os, re, json, base64, io, time, hashlib, urllib.request, urllib.error
import numpy as np, soundfile as sf
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 24000
KOKORO = os.environ.get("KOKORO_DIR", os.path.join(ROOT, "models", "kokoro-multi-lang-v1_0"))

# ---------- offline voice (Kokoro) with a small Tagalog pronunciation engine ----------
TL = set("""ang ng mga na sa ay at ako ko mo ka ikaw siya kami kayo tayo sila niya nila namin natin ninyo ito iyan iyon yan yon yun yung
lang pa po opo ba may wala walang hindi oo ano sino sinong saan bakit paano kailan kasi pero kaya din rin daw raw naman nga pala sana muna
dito rito diyan doon ate kuya bukas kahapon ngayon mamaya para ah ha uy hay naku ayan ayun dos tres alas uhaw uwian kape isa dalawa tatlo si ni kay kina
nang yata talaga sige tapos baka lahat ibig gusto ayaw puwede pwede mag nag pag naka siyang akong itong kong mong ating aking ulit bago""".split())
LAST = set("""hindi ako akong ito itong wala walang naman pala kasi saan sila kami kayo iyan iyon daw raw muna yata ayan ayun nakita nakitang gusto
diyan dalawa tatlo isa ating opo uhaw kape siya niya nila""".split()) - {"nakita","nakitang","gusto","uhaw"}
SPECIAL = {"ng":"n ˈ a ŋ","mga":"m a ŋ ˈ a","siya":"ʃ ˈ a","siyang":"ʃ ˈ a ŋ","puwede":"p w ˈ ɛ d ɛ","pwede":"p w ˈ ɛ d ɛ","tayo":"t ˈ a j o","niya":"n j ˈ a"}
EN = {"dev":"d ˈ ɛ v","hardcode":"h ˈ ɑ ɹ d k ˌ O d","migs":"m ˈ i ɡ z","rico":"ɹ ˈ i k O","bea":"b ˈ i ə","jopay":"ʤ ˈ o p a j","abap":"ˈ ɑ b æ p"}
V = "aeiou"
def g2p(w):
    if w in SPECIAL: return SPECIAL[w]
    s = w.replace("ng","N").replace("ts","C").replace("sy","S").replace("diy","J").replace("c","k").replace("ñ","ny")
    vs = [i for i,c in enumerate(s) if c in V]
    if not vs: return " ".join(s)
    st = vs[-1] if (w in LAST or len(vs)==1) else vs[-2]
    m = {"e":"ɛ","r":"ɾ","N":"ŋ","C":"ʧ","S":"ʃ","J":"ʤ","j":"ʤ","y":"j","g":"ɡ","q":"k","x":"k s","f":"p","v":"b"}
    out=[]
    for i,c in enumerate(s):
        if i==st: out.append("ˈ")
        if i and c in V and s[i-1] in V: out.append("ʔ") if i!=st else out.insert(-1,"ʔ")
        out.append(m.get(c,c))
    return " ".join(out)
_tts=None; _lex=None
def _base():
    global _lex
    if _lex is None:
        _lex={}
        for l in open(os.path.join(KOKORO,"lexicon-us-en.txt"),encoding="utf8"):
            w,_,p=l.rstrip("\n").partition(" "); _lex[w]=p
    return _lex
def prep(text):
    """Turn Taglish into words the offline voice can say; returns (text, extra lexicon)."""
    lex=_base(); extra={}
    def one(mt):
        raw=mt.group(0); w=raw.lower().strip("'’"); apos=raw[0] in "'’"
        w=w.replace("'","").replace("’","")
        if w in EN: p=EN[w]
        elif apos or w in TL or w not in lex: p=g2p(w)
        else: return w
        key="zq"+"".join(chr(97+int(c,16)) for c in hashlib.md5(w.encode()).hexdigest()[:8]); extra[key]=p
        return key
    return re.sub(r"['’]?[A-Za-zñÑ]+(?:['’][A-Za-z]+)?",one,text.replace("-"," ")), extra
def offline_batch(items):
    """items: [(text, voice id, speed)] -> list of float arrays"""
    import sherpa_onnx as s, tempfile
    pre=[prep(t) for t,_,_ in items]; lex=dict(_base())
    for _,e in pre: lex.update(e)
    f=tempfile.NamedTemporaryFile("w",suffix=".txt",delete=False,encoding="utf8")
    f.write("".join(f"{w} {p}\n" for w,p in lex.items())); f.close(); d=KOKORO+"/"
    tts=s.OfflineTts(s.OfflineTtsConfig(model=s.OfflineTtsModelConfig(kokoro=s.OfflineTtsKokoroModelConfig(
        model=d+"model.onnx",voices=d+"voices.bin",tokens=d+"tokens.txt",data_dir=d+"espeak-ng-data",lexicon=f.name),num_threads=2)))
    out=[]
    for (t,_),(_,sid,sp) in zip(pre,items):
        g=tts.generate(t,sid=sid,speed=sp); out.append(np.array(g.samples,dtype=np.float32))
    os.unlink(f.name); return out

# ---------- Gemini voice: native Filipino voices, acted line by line ----------
API="https://generativelanguage.googleapis.com/v1beta/"
ACTING={"neutral":"relaxed","happy":"cheerful, smiling","excited":"very excited, loud, big energy","grin":"nervous fake cheerfulness","smug":"smug and teasing","shy":"soft, shy, flustered","worried":"worried, hesitant",
 "panic":"panicking, fast, voice cracking","shocked":"shocked, high-pitched disbelief","angry":"angry and fed up","deadpan":"completely flat, tired, dry","camera":"completely flat, defeated","sideeye":"suspicious, slow","eyeroll":"sarcastic, annoyed",
 "suspicious":"suspicious, slow, drawn out","cringe":"embarrassed, wincing","sigh":"exhausted, sighing","sad":"sad, heavy, quiet","proud":"proud, boastful"}
TAG={"shocked":"<gasp> ","sigh":"<sigh> ","cringe":"<exhales> ","sad":"<sigh> "}
def style(l): return (l["acting"]+", casual Manila Taglish") if l.get("acting") else ACTING.get(l.get("face") or l.get("mood") or "neutral","relaxed")+(", shouting across a big office" if l.get("call") else "")+", casual Manila Taglish"
class DailyLimit(RuntimeError): pass
def call(path,key,body=None):
    req=urllib.request.Request(API+path,json.dumps(body).encode() if body else None,{"Content-Type":"application/json","x-goog-api-key":key})
    for n in range(6):
        try: return json.load(urllib.request.urlopen(req,timeout=180))
        except urllib.error.HTTPError as e:
            msg=e.read().decode("utf8","replace")
            if e.code==429 and re.search(r"PerDay|per day",msg): raise DailyLimit("Gemini's daily limit is used up for "+path.split(":")[0]+". It resets at midnight Pacific time; finished lines are kept.")
            if e.code not in (429,500,503) or n==5: raise RuntimeError(f"Gemini failed: {e.code} {msg[:1500]}")
            time.sleep(25*(n+1))
WANT={"migs":("male","medium"),"bea":("female","medium"),"dan":("male","low"),"rico":("male","high"),"jopay":("female","high")}
DESIGN={
 "migs":"A tired, dry-humored Filipino programmer in his late 20s from Quezon City, a native Tagalog speaker with a natural Manila accent, speaking casual Taglish.",
 "bea":"A polished, sweet but sneaky Filipina finance consultant around 30 from Makati, a native Tagalog speaker with a natural Manila accent, speaking casual Taglish.",
 "dan":"A gravelly, calm Filipino man in his mid 50s from Manila, a native Tagalog speaker with a strong natural Filipino accent, world-weary and slow, speaking casual Taglish.",
 "rico":"An energetic, salesy Filipino project manager in his late 30s from Manila, a native Tagalog speaker with a natural Filipino accent, bright and fast, speaking casual Taglish.",
 "jopay":"A young, innocent Filipina fresh graduate in her early 20s from Laguna, a native Tagalog speaker with a natural Filipino accent, light and a little nervous, speaking casual Taglish."}
def cast_voices(cast_file,key):
    """first run only: give everybody a different Filipino voice from Google's library, then keep it forever in cast.json"""
    import urllib.parse
    ch=cast_file["characters"]
    if cast_file.get("voices_locked"): return
    pool=[]
    for code in ("fil-PH","fil","tl-PH"):
        try: pool+=call("voices?"+urllib.parse.urlencode({"language_code":code,"type":"prebuilt","page_size":50}),key).get("voices",[])
        except RuntimeError as e: print("voice list:",code,e)
        if pool: break
    print("Filipino voices found:",[(v.get("id"),v.get("gender"),v.get("pitch"),v.get("description","")[:60]) for v in pool]); used=set()
    for w,(g,p) in WANT.items():
        fit=[v for v in pool if (v.get("gender") or "").lower().startswith(g) and v["id"] not in used]; fit.sort(key=lambda v:(v.get("pitch") or "").lower()!=p)
        if fit: ch[w]["gemini"]=fit[0]["id"]; used.add(fit[0]["id"])
        else:   # the library has few Filipino voices, so design one for this character
            try:
                r=call("voices",key,{"store":True,"voice":{"model":"gemini-3.8-flash-tts","type":"prompted","display_name":"Opis Nanaman - "+ch[w]["name"].title(),"gender":g,"language_code":"fil-PH","prompted":{"input":DESIGN[w]}}})
                ch[w]["gemini"]=(r.get("id") or r["voice"]["id"]); print("designed a Filipino voice for",w,ch[w]["gemini"])
            except (RuntimeError,KeyError,TypeError) as e: print("could not design a voice for",w,"- keeping",ch[w]["gemini"],str(e)[:300])
    cast_file["voices_locked"]=True; json.dump(cast_file,open(os.path.join(ROOT,"cast.json"),"w",encoding="utf8"),ensure_ascii=False,indent=2)
_last=[0.]
def gemini_say(lines,ch,key,model):
    """all lines of one character in one request (the free tier allows few requests); returns one long recording"""
    parts=[{"text":TAG.get(l.get("face"),"")+t+(" <long pause>" if i<len(lines)-1 else ""),"speech_metadata":{"style":style(l)}} for i,(t,l) in enumerate(lines)]
    for n in range(3):
        time.sleep(max(0,21-(time.time()-_last[0]))); _last[0]=time.time()
        try: r=call(f"models/{model}:generateContent",key,{"contents":[{"role":"user","parts":parts}],"generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"voice":ch["gemini"]}}}}); raw=base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]); break
        except (KeyError,IndexError): pass
    else: raise RuntimeError("Gemini returned no audio")
    if raw[:4]==b"RIFF": a,sr=sf.read(io.BytesIO(raw),dtype="float32")
    else: a,sr=np.frombuffer(raw,"<i2").astype(np.float32)/32768,SR
    if a.ndim>1: a=a.mean(1)
    return a if sr==SR else np.interp(np.arange(0,len(a),sr/SR),np.arange(len(a)),a).astype(np.float32)
def split(a,texts):
    """cut one recording back into its lines; None when the pieces do not fit the texts"""
    n=240; k=len(a)//n; e=np.sqrt((a[:k*n].reshape(k,n)**2).mean(1)); on=np.flatnonzero(e>max(.006,np.percentile(e,95)*.05)); need=len(texts)-1
    if not len(on): return None
    if not need: return [a]
    gaps=[(on[i+1]-on[i],on[i],on[i+1]) for i in range(len(on)-1) if on[i+1]-on[i]>18]   # quiet for more than 0.18 s
    size=np.array([len(t)+4 for t in texts],float); goal=np.cumsum(size)/size.sum(); voiced=np.cumsum(e>max(.006,np.percentile(e,95)*.05)); total=voiced[-1]
    if len(gaps)<need: return None
    # choose the cuts that are long and also land where the text lengths say they should
    best=[(0.,[])]+[None]*need
    for g in gaps:
        for j in range(need-1,-1,-1):
            if best[j] is None: continue
            sc=best[j][0]+min(g[0],130)/130-6*abs(voiced[g[1]]/total-goal[j]); 
            if best[j+1] is None or sc>best[j+1][0]: best[j+1]=(sc,best[j][1]+[g])
    cuts=best[need][1]; p=[0]+[(g[1]+g[2])//2 for g in cuts]+[k]; out=[a[p[i]*n:p[i+1]*n] for i in range(len(texts))]
    rate=np.array([len(tighten(o))/SR/z for o,z in zip(out,size)]); mid=np.median(rate)
    return out if (rate<mid*2.4).all() and (rate>mid*.38).all() else None
def trim(a):
    i=np.flatnonzero(np.abs(a)>.012); return a[max(0,i[0]-500):i[-1]+1500] if len(i) else a
def tighten(a,gap=.26):
    """cut the quiet before and after a line, and shorten long pauses inside it"""
    n=240; k=len(a)//n
    if k<4: return a
    e=np.sqrt((a[:k*n].reshape(k,n)**2).mean(1)); on=e>max(.006,np.percentile(e,95)*.045); i=np.flatnonzero(on)
    if not len(i): return a
    keep=np.zeros(k,bool); last=i[0]; keep[max(0,i[0]-4):i[0]+1]=True; m=int(gap/2*SR/n)
    for j in i:
        if j-last>2*m: keep[last:last+m]=True; keep[j-m:j+1]=True
        else: keep[last:j+1]=True
        last=j
    keep[last:last+9]=True; o=a[:k*n].reshape(k,n)[keep].reshape(-1).copy(); f=min(len(o)//2,480); o[:f]*=np.linspace(0,1,f); o[-f:]*=np.linspace(1,0,f); return o
def speak(items,cast_file):
    """items: [(text, who, line)]. Finished lines are cached, so a rerun only makes what is missing."""
    eng=os.environ.get("VOICE_ENGINE") or cast_file["voice_engine"]; cd=os.path.join(ROOT,"out","voices"); os.makedirs(cd,exist_ok=True); ch=cast_file["characters"]
    if eng=="gemini": cast_voices(cast_file,os.environ["GEMINI_API_KEY"])
    model=os.environ.get("GEMINI_TTS_MODEL") or "gemini-3.8-flash-tts"
    path=lambda t,w,l: os.path.join(cd,hashlib.sha1(json.dumps([eng,t,w,style(l),ch[w].get("gemini") if eng=="gemini" else [ch[w]["kokoro"],ch[w]["speed"]]]).encode()).hexdigest()[:16]+".wav")
    for x in items:   # approved recordings live in voices/ and are never made again
        f=os.path.join(ROOT,"voices",os.path.basename(path(*x)))
        if eng=="gemini" and os.path.exists(f): import shutil; shutil.copy(f,path(*x))
    miss=[x for x in items if not os.path.exists(path(*x))]
    if miss and eng=="gemini":
        key=os.environ["GEMINI_API_KEY"]; spare=os.environ.get("GEMINI_TTS_FALLBACK"); lite=lambda x: path(*x)[:-4]+".lite.wav"
        def make(xs,m,name):
            a=gemini_say([(t,l) for t,w,l in xs],ch[xs[0][1]],key,m); got=split(a,[x[0] for x in xs]) if len(xs)>1 else [a]
            if got is None:   # could not tell the lines apart: ask for each half on its own
                print("splitting",xs[0][1],"into smaller requests"); h=len(xs)//2; make(xs[:h],m,name); make(xs[h:],m,name); return
            for x,o in zip(xs,got): sf.write(name(x),trim(o),SR)
        for w in dict.fromkeys(x[1] for x in miss):
            xs=[x for x in miss if x[1]==w]; step=int(os.environ.get("LINES_PER_REQUEST") or 1)
            try:
                for i in range(0,len(xs),step): make(xs[i:i+step],model,lambda x: path(*x)); print("voiced",w,len(xs[i:i+step]),"lines",flush=True)
            except DailyLimit as e:
                if not spare: raise
                xs=[x for x in xs if not os.path.exists(path(*x)) and not os.path.exists(lite(x))]; print(e,"Using the lighter voice model for",w)
                if xs: make(xs,spare,lite)
    elif miss:
        for x,a in zip(miss,offline_batch([(t,ch[w]["kokoro"],ch[w]["speed"]) for t,w,l in miss])): sf.write(path(*x),trim(a),SR)
    pick=lambda x: path(*x) if os.path.exists(path(*x)) else path(*x)[:-4]+".lite.wav"
    return [tighten(sf.read(pick(x),dtype="float32")[0]) for x in items]

def line_file(t,w,l,cast_file): return hashlib.sha1(json.dumps(["gemini",t,w,style(l),cast_file["characters"][w].get("gemini")]).encode()).hexdigest()[:16]+".wav"
def ready(items,cast_file): return all(any(os.path.exists(os.path.join(ROOT,d,line_file(*x,cast_file))) for d in ("voices","out/voices")) for x in items)

def record(items,cast_file,batch=5,takes=2,budget=95):
    """Record what is missing, listen to it, and make bad lines again one by one. Only lines that passed are written to out/voices (names in checked.txt).
    Returns a report: [{file, who, text, score, heard, sec, status}] with status ok, listen (best of several takes, a person should hear it) or missing."""
    import listen
    cd=os.path.join(ROOT,"out","voices"); os.makedirs(cd,exist_ok=True); ok=set(open(cd+"/checked.txt").read().split()) if os.path.exists(cd+"/checked.txt") else set()
    name=lambda x: line_file(*x,cast_file); miss=[]; seen=set(); rep=[]; ch=cast_file["characters"]; model=os.environ.get("GEMINI_TTS_MODEL") or "gemini-3.8-flash-tts"; key=os.environ.get("GEMINI_API_KEY","")
    for f in os.listdir(cd):
        if f.endswith(".wav") and f not in ok: os.remove(os.path.join(cd,f))   # never heard, never used
    for x in items:
        f=name(x)
        if f in seen: continue
        seen.add(f)
        if not os.path.exists(os.path.join(ROOT,"voices",f)) and not (f in ok and os.path.exists(os.path.join(cd,f))): miss.append(x)
    print(len(seen),"lines,",len(miss),"to record",flush=True); left=[budget]; again=[]; best={}
    def ask(xs): left[0]-=1; return gemini_say([(t,l) for t,w,l in xs],ch[xs[0][1]],key,model)
    def keep(x,a,s,h,status):
        f=name(x); a=trim(a); sf.write(os.path.join(cd,f),a,SR); ok.add(f); open(cd+"/checked.txt","w").write("\n".join(sorted(ok))+"\n"); rep.append(dict(file=f,who=x[1],text=x[0],score=s,heard=h.strip(),sec=round(len(a)/SR,2),status=status))
    stop=None
    try:
        for w in dict.fromkeys(x[1] for x in miss):
            xs=[x for x in miss if x[1]==w]
            for i in range(0,len(xs),batch):
                b=xs[i:i+batch]
                if left[0]<=0: raise DailyLimit("the request budget of this run is used up")
                for x,(a,s,h) in zip(b,listen.align(ask(b),[t for t,_,_ in b])):
                    if a is not None and listen.good(s,len(tighten(a))/SR,x[0]): keep(x,a,s,h,"ok")
                    else: again.append(x); best[name(x)]=(a,s,h) if a is not None and listen.fits(len(tighten(a))/SR,x[0]) else (None,-1.,"")
                print("recorded",w,len(b),"lines, retakes so far:",len(again),flush=True)
        for x in list(again):   # one line per request
            a0,s0,h0=best[name(x)]
            for n in range(takes):
                if left[0]<=0: raise DailyLimit("the request budget of this run is used up")
                a=ask([x]); s,h=listen.score(a,x[0]); fit=listen.fits(len(tighten(a))/SR,x[0]); v=s-(0 if fit else .5)
                if v>s0 or a0 is None: a0,s0,h0=a,v,h
                if listen.good(s,len(tighten(a))/SR,x[0]): break
            good=s0>0 and listen.good(s0,len(tighten(a0))/SR,x[0]); keep(x,a0,round(max(s0,0),2),h0,"ok" if good else "listen"); again.remove(x)
    except DailyLimit as e: stop=str(e); print("STOPPED:",e,flush=True)
    have={r["file"] for r in rep}
    for x in miss:
        if name(x) not in have: rep.append(dict(file=name(x),who=x[1],text=x[0],score=0,heard="",sec=0,status="missing"))
    print("requests used:",budget-left[0],"| ok:",sum(r["status"]=="ok" for r in rep),"| listen:",sum(r["status"]=="listen" for r in rep),"| missing:",sum(r["status"]=="missing" for r in rep)); return rep,stop,budget-left[0]
