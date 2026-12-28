"""The automatic ear. Listens to a recording of several lines, finds each line by its words (not only by the silences),
and scores how well it matches the script. Needs sherpa-onnx and the whisper-small model in WHISPER_DIR."""
import os, re, difflib
import numpy as np
SR=24000; DIR=os.environ.get("WHISPER_DIR") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"models","sherpa-onnx-whisper-small")
_r={}
def available():
    try: import sherpa_onnx
    except ImportError: return False
    return os.path.exists(os.path.join(DIR,"small-tokens.txt"))
def say(x,lang="tl"):
    import sherpa_onnx as so
    if lang not in _r: d=os.path.join(DIR,"small-"); _r[lang]=so.OfflineRecognizer.from_whisper(encoder=d+"encoder.int8.onnx",decoder=d+"decoder.int8.onnx",tokens=d+"tokens.txt",language=lang,num_threads=max(1,min(4,os.cpu_count() or 1)))
    st=_r[lang].create_stream(); st.accept_waveform(SR,np.concatenate([np.zeros(6000,"f"),x*(.12/(np.sqrt((x**2).mean())+1e-5)),np.zeros(9000,"f")]).astype("f")); _r[lang].decode_stream(st); return st.result.text
ONES="zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); TENS="x x twenty thirty forty fifty sixty seventy eighty ninety".split()
def number(n):
    if n<20: return ONES[n]
    if n<100: return TENS[n//10]+(" "+ONES[n%10] if n%10 else "")
    if n<1000: return ONES[n//100]+" hundred"+(" "+number(n%100) if n%100 else "")
    if 2000<n<2100 and n>2009: return "twenty "+number(n%100)
    if n<100000: return number(n//1000)+" thousand"+(" "+number(n%1000) if n%1000 else "")
    return str(n)
def norm(s):
    s=re.sub(r"\[.*?\]|\(.*?\)|<.*?>","",s.lower()).replace(",000"," thousand").replace("%"," percent"); s=re.sub(r"\d+",lambda m: number(int(m.group(0))) if len(m.group(0))<6 else "",s); s=re.sub(r"[^a-z]","",s.replace("ñ","n"))
    for a,b in (("ck","k"),("c","k"),("ph","f"),("f","p"),("v","b"),("z","s"),("oo","u"),("ee","i"),("iy","y"),("uw","w")): s=s.replace(a,b)   # the same sound spelled two ways is not a mistake
    return re.sub(r"(.)\1+",r"\1",s).replace("o","u").replace("e","i")
def sim(a,b): return difflib.SequenceMatcher(None,a,b,autojunk=False).ratio() if a and b else 0.
def pieces(a):
    """cut at every short silence"""
    n=240; k=len(a)//n; out=[]
    if k<4: return out
    e=np.sqrt((a[:k*n].reshape(k,n)**2).mean(1)); i=np.flatnonzero(e>max(.004,np.percentile(e,95)*.045))
    if not len(i): return out
    st=pv=i[0]
    for q in list(i[1:])+[None]:
        if q is None or q-pv>13:
            if pv-st>5: out.append((max(0,st*n-900),min(len(a),(pv+1)*n+1500)))
            st=q
        pv=q
    return out
def fits(sec,text):
    """is this a believable length for the line?"""
    return len(text)/27<=sec<=len(text)/8+1.8
def score(x,text):
    w=norm(text); h=say(x); s=sim(norm(h),w)
    if s<.72:
        h2=say(x,"en"); s2=sim(norm(h2),w)
        if s2>s: h,s=h2,s2
    if len(norm(h))>len(w)*1.28+4: s=min(s,.49)   # it says more than the script: words of another line, or made-up talk
    return round(s,2),h
def good(s,sec,text): return fits(sec,text) and (s>=.70 or s>=.62 and len(norm(text))<14 or s>=.5 and len(norm(text))<7)
def align(a,texts):
    """[(audio or None, score, what it heard)] for each text, in order; talk that is not in the script is dropped"""
    P=pieces(a); K=len(P); N=len(texts); W=[norm(t) for t in texts]; T=[norm(say(a[u:v])) for u,v in P]
    dp=np.full((N+1,K+1),-1e9); dp[0,0]=0; bk={}
    for i in range(N+1):
        for j in range(K+1):
            b=dp[i,j]
            if b<-1e8: continue
            if j<K and b-.04-.006*len(T[j])>dp[i,j+1]: dp[i,j+1]=b-.04-.006*len(T[j]); bk[i,j+1]=(i,j,0)
            if i<N:
                if b-.6>dp[i+1,j]: dp[i+1,j]=b-.6; bk[i+1,j]=(i,j,0)
                for k in range(j+1,min(K,j+7)+1):
                    v=b+sim("".join(T[j:k]),W[i])*1.6-.02*(k-j)
                    if v>dp[i+1,k]: dp[i+1,k]=v; bk[i+1,k]=(i,j,1)
    i,j=N,K; use={}
    while (i,j)!=(0,0):
        p,q,u=bk[i,j]
        if u: use[p]=(q,j)
        i,j=p,q
    out=[]; taken={m for q,k in use.values() for m in range(q,k)}
    for i,t in enumerate(texts):
        if i not in use: out.append((None,0.,"")); continue
        q,k=use[i]; cut=lambda q,k: a[P[q][0]:P[k-1][1]]; s,h=score(cut(q,k),t)
        for side in(0,1,0,1):  # a gasp, a laugh or a short word right next to the line belongs to it
            n=q-1 if side==0 else k
            if n<0 or n>=K or n in taken: continue
            gap=(P[q][0]-P[n][1] if side==0 else P[n][0]-P[k-1][1])/SR+.1
            z=T[n]; like=len(z)>1 and sim(z,W[i][:len(z)] if side==0 else W[i][-len(z):])>=.6   # it sounds like the start (or end) of this line
            if P[n][1]-P[n][0]>1.3*SR or not (like and gap<1.1 or len(z)<=2 and gap<.42): continue
            q2,k2=(n,k) if side==0 else (q,n+1); s2,h2=score(cut(q2,k2),t)
            if s2>=s-.07: q,k,s,h=q2,k2,s2,h2; taken.add(n)
        x=cut(q,k).copy(); x[:200]*=np.linspace(0,1,200); x[-200:]*=np.linspace(1,0,200); out.append((x,s,h))
    return out
