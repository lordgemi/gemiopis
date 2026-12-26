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
def style(l): return ACTING.get(l.get("face") or l.get("mood") or "neutral","relaxed")+(", shouting across a big office" if l.get("call") else "")+", casual Manila Taglish"
def call(path,key,body=None):
    req=urllib.request.Request(API+path,json.dumps(body).encode() if body else None,{"Content-Type":"application/json","x-goog-api-key":key})
    for n in range(6):
        try: return json.load(urllib.request.urlopen(req,timeout=120))
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,503) or n==5: raise RuntimeError(f"Gemini failed: {e.code} {e.read()[:300]}")
            time.sleep(20*(n+1))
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
def gemini_line(text,l,ch,key,model):
    r=None
    for n in range(4):
        try:
            r=call(f"models/{model}:generateContent",key,{"contents":[{"role":"user","parts":[{"text":TAG.get(l.get("face"),"")+text,"speech_metadata":{"style":style(l)}}]}],
              "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"voice":ch["gemini"]}}}}); raw=base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]); break
        except (KeyError,IndexError): time.sleep(5)
    else: raise RuntimeError("Gemini returned no audio: "+text)
    if raw[:4]==b"RIFF": a,sr=sf.read(io.BytesIO(raw),dtype="float32")
    else: a,sr=np.frombuffer(raw,"<i2").astype(np.float32)/32768,SR
    if a.ndim>1: a=a.mean(1)
    return a if sr==SR else np.interp(np.arange(0,len(a),sr/SR),np.arange(len(a)),a).astype(np.float32)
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
    miss=[x for x in items if not os.path.exists(path(*x))]
    if miss and eng=="gemini":
        for t,w,l in miss: sf.write(path(t,w,l),trim(gemini_line(t,l,ch[w],os.environ["GEMINI_API_KEY"],model)),SR)
    elif miss:
        for x,a in zip(miss,offline_batch([(t,ch[w]["kokoro"],ch[w]["speed"]) for t,w,l in miss])): sf.write(path(*x),trim(a),SR)
    return [tighten(sf.read(path(*x),dtype="float32")[0]) for x in items]
