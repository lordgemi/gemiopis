"""When is each word spoken? Lines the script up with the recording, letter by letter, for the subtitles.
The answers are stored in voices/times.json, so rendering needs no model. Making new ones needs onnxruntime and the model in ALIGN_DIR."""
import os, re, json, glob
import numpy as np
SR=24000; ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DIR=os.environ.get("ALIGN_DIR") or os.path.join(ROOT,"models","align"); STORE=os.path.join(ROOT,"voices","times.json")
_m={}
def model():
    if not _m:
        import onnxruntime as o
        f=glob.glob(os.path.join(DIR,"**","model*.onnx"),recursive=True)
        if not f: return None
        q=o.SessionOptions(); q.intra_op_num_threads=min(4,os.cpu_count() or 1); _m["s"]=o.InferenceSession(f[0],q); _m["t"]={}
        for L in open(os.path.join(os.path.dirname(f[0]),"tokens.txt"),encoding="utf8"): k,_,n=L.rstrip("\n").rpartition(" "); _m["t"][k]=int(n)
    return _m
def letters(w): return [c for c in w.lower().replace("ñ","n") if "a"<=c<="z"]
def logp(a):
    x=np.interp(np.arange(0,len(a),1.5),np.arange(len(a)),a).astype("f"); x=(x-x.mean())/(x.std()+1e-5); y=_m["s"].run(None,{"x":x[None]})[0][0]; y=y-y.max(1,keepdims=True); return y-np.log(np.exp(y).sum(1,keepdims=True))
def starts(a,text,blank=0,space=4):
    """start of every word in seconds, and how sure we are (average log probability per letter)"""
    m=model(); W=text.split(); seq=[]; own=[]
    for i,w in enumerate(W):
        for c in letters(w): seq.append(m["t"][c]); own.append(i)
    pad=np.zeros(int(.3*SR),"f"); P=logp(np.concatenate([pad,a,pad])); T=len(P); sec=(len(a)+2*len(pad))/SR/T; N=len(seq)
    if not N or T<N: return None,-99.
    B=np.maximum(P[:,blank],P[:,space]); S=2*N+1; em=np.empty((T,S),"f"); em[:,0::2]=B[:,None]; em[:,1::2]=P[:,seq]
    D=np.full(S,-1e9); D[0]=em[0,0]; D[1]=em[0,1]; bk=np.zeros((T,S),np.int8); rep=np.array([False]*S); rep[3::2]=[seq[i]==seq[i+1] for i in range(N-1)]; let=np.arange(S)%2==1
    for t in range(1,T):
        o1=np.r_[-1e9,D[:-1]]; o2=np.r_[-1e9,-1e9,D[:-2]]; o2=np.where(let&~rep,o2,-1e9); C=np.stack([D,o1,o2]); k=C.argmax(0); bk[t]=k; D=C[k,np.arange(S)]+em[t]
    s=S-1 if D[S-1]>=D[S-2] else S-2; path=np.empty(T,int)
    for t in range(T-1,-1,-1): path[t]=s; s-=bk[t,s]
    first={}; last={}; tot=0.
    for t,s in enumerate(path):
        if s%2: i=s//2; first.setdefault(i,t); last[i]=t
    sure=float(np.mean([P[first[i]:last[i]+1,seq[i]].max() for i in range(N)]))
    n=240; k=len(a)//n; e=np.sqrt((a[:k*n].reshape(k,n)**2).mean(1)); e=np.convolve(e,np.ones(3)/3,"same"); out=[None]*len(W)
    for i in range(N):
        w=own[i]
        if out[w] is not None: continue
        t=first[i]*sec-.3; lo=max(0.,last[i-1]*sec-.3+.03) if i else 0.; p,q=int(lo*100),max(int(lo*100)+1,int(t*100)+1); z=e[p:q]
        if len(z) and i: j=p+int(len(z)-1-np.argmin(z[::-1])); t=min(t,j/100+.01)   # the quietest moment before the first letter is where the word begins
        elif not i: t=0.
        out[w]=round(max(0.,min(t,len(a)/SR)),3)
    for w in range(len(W)):   # a word without letters (a dash) belongs to the next one
        if out[w] is None: out[w]=next((x for x in out[w+1:] if x is not None),round(len(a)/SR,3))
    return [float(x) for x in np.maximum.accumulate(out)],sure
def load():
    try: return json.load(open(STORE,encoding="utf8"))
    except FileNotFoundError: return {}
def fill(items,cast_file,log=print):
    """measure every approved line that has no times yet"""
    import voice, soundfile as sf
    S=load(); n=bad=0
    if not model(): log("no alignment model, subtitles use estimates"); return
    for x in items:
        f=voice.line_file(*x,cast_file); p=next((q for d in ("voices","out/voices") for q in [os.path.join(ROOT,d,f)] if os.path.exists(q)),None)
        if not p: continue
        a=voice.tighten(sf.read(p,dtype="float32")[0]); size=len(a)
        if f in S and S[f]["n"]==size: continue
        t,sure=starts(a,x[0]); n+=1
        if t is None or sure<-6: bad+=1; S[f]=dict(n=size,t=None,sure=round(sure,2))
        else: S[f]=dict(n=size,t=t,sure=round(sure,2))
    json.dump(S,open(STORE,"w",encoding="utf8"),separators=(",",":")); log(f"word times: {n} lines measured, {bad} uncertain")
