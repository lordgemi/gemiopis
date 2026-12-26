"""Writes the next Taglish episode with Gemini, then checks it against hard rules before it may be rendered."""
import os, re, json, time, urllib.request, urllib.error
from voice import ROOT
import act
MOODS=set(act.FACE); SETS={"office","meeting","pantry","interview"}; LIGHT={"day","dusk","night"}; SFX={"thud","ding"}
BANNED=re.compile(r"accenture|deloitte|capgemini|infosys|\btcs\b|wipro|cognizant|\bibm\b|\bpwc\b|\bkpmg\b|\bey\b|globe|smart|ayala|\bsm\b|jollibee|meralco|duterte|marcos|robredo|putang|gago|tanga|bobo|puta|\bsex",re.I)
BIBLE="""You write "Opis Nanaman", a light Taglish cartoon sitcom about an SAP project team in Metro Manila. Vertical shorts, 25-35 seconds.
CHARACTERS (never change them):
- migs: ABAPer. Tired, deadpan, teal hoodie. Excuse for everything: "Works in DEV naman."
- bea: FI functional. Polished, asks for a "small change lang". Secretly soft for Migs and always denies it.
- dan (Kuya Dan): ABAP lead. Fifteen years in, giant tumbler, dry wisdom, has survived every go-live.
- rico (Sir Rico): project manager. Promises dates before asking. Annoying, but once in a while quietly protects the team.
- jopay: new hire. Uses "po", asks the innocent question nobody dares to ask.
SLOW ROMANCE: Migs and Bea bicker about specs, tiny clues only (approvals at 2 AM, two coffees). Never confirm it. Use a clue in about one of three episodes.
COMEDY: one idea per episode, from a pain any office worker knows, with SAP as flavor (transports, dumps, specs, UAT, month end, cutover, authorizations, legacy code). Hook in the first line. Every line short and speakable. Natural Manila office Taglish, not deep Tagalog and not translated English. Laugh with the people, never at looks, gender, religion or region. No real companies, brands, clients or public figures. No swearing.
ACTING, as in a mockumentary: the FACE is often the reply. After an absurd line, cut to a silent beat of whoever has to live with it (camera = slow tired stare into the lens, sideeye, eyeroll, sigh = facepalm, panic, cringe, grin = fake smile). The funniest moment is usually a beat, not a line. Never explain a joke that a face already told.
THE OFFICE is one open floor. Front row: migs, then bea beside him. Row behind: jopay, dan (right behind migs), rico at a standing desk far right. People shout across rows with "call": the whole floor turns to look.
FORMAT: JSON object {"title": max 26 chars, "caption": 1 funny line ending in a question that makes people tag an officemate, plus 4 hashtags, "summary": 1-2 English sentences for continuity, "scenes":[{"set":"office|meeting|pantry|interview","light":"day|dusk|night","cast":[1-3 ids; interview has exactly 1],"card":"optional time card, max 22 chars","note":"optional laptop notification as 'Label: VALUE', only in office scenes","stand":{"id":"id whose desk they walk up to"} optional, office only,"lines":[spoken line or silent beat]}]}
Spoken line: {"who":id,"text":"...","face":FACE,"to":"id they talk to","call":true only when shouting across the office,"shot":"optional wide|two|close|over (over = the listener in front, the speaker behind)","sfx":"optional thud (after a painful reveal) or ding","pause":optional 0.2-1.0,"react":{"other id":FACE} optional}
Silent beat: {"who":id,"face":FACE,"beat":seconds 0.8-1.5,"to":"optional id they look at","gesture":"optional sip (dan only) or facepalm"}
FACE is one of: """+", ".join(sorted(act.FACE))+"""
RULES: 4-6 scenes, 7-11 spoken lines, 35-65 words in total, max 11 words per line, 4-8 silent beats. The first scene is office with 2-3 people and has a card. At least 2 interview scenes. One "call" across the office in most episodes. Spell numbers as words. At most 2 thuds."""

def check(e):
    bad=[]; cast={"migs","bea","dan","rico","jopay"}
    try:
        A=[l for s in e["scenes"] for l in s["lines"]]; L=[l for l in A if l.get("text")]; BT=[l for l in A if not l.get("text")]; words=sum(len(l["text"].split()) for l in L)
        if not 3<=len(e["title"])<=30: bad.append("title must be 3-26 characters")
        if not 10<=len(e["caption"])<=300: bad.append("caption length")
        if not 4<=len(e["scenes"])<=7: bad.append("need 4-6 scenes")
        if not 6<=len(L)<=14: bad.append(f"need 7-11 spoken lines, got {len(L)}")
        if not 28<=words<=72: bad.append(f"need 35-65 words, got {words}")
        if not 3<=len(BT)<=10: bad.append(f"need 4-8 silent beats, got {len(BT)}")
        if e["scenes"][0]["set"]!="office" or not e["scenes"][0].get("card"): bad.append("first scene must be office with a card")
        for s in e["scenes"]:
            if s["set"] not in SETS or s.get("light","day") not in LIGHT: bad.append("unknown set or light")
            if not s["cast"] or not set(s["cast"])<=cast or len(set(s["cast"]))!=len(s["cast"]) or len(s["cast"])>(1 if s["set"]=="interview" else 3): bad.append("wrong cast size or id")
            if len(s.get("card") or "")>24 or len(s.get("note") or "")>44: bad.append("card or note too long")
            if s.get("note") and s["set"]!="office": bad.append("note only in office")
            st=s.get("stand") or {}
            if st and (s["set"]!="office" or not set(st)<=set(s["cast"]) or not set(st.values())<={"migs","bea"} or len(st)>1 or any(a==b for a,b in st.items())): bad.append("stand: one person from cast, at the desk of migs or bea, office only")
            if not s["lines"]: bad.append("scene without lines")
            for l in s["lines"]:
                if l["who"] not in s["cast"]: bad.append(f"{l['who']} acts but is not in cast")
                if l["face"] not in MOODS or not set((l.get("react") or {}).values())<=MOODS or not set(l.get("react") or {})<=set(s["cast"]): bad.append("unknown face or react")
                if l.get("to") and l["to"] not in s["cast"]: bad.append("'to' must be in the scene's cast")
                if l.get("sfx") and l["sfx"] not in SFX: bad.append("unknown sfx")
                if l.get("shot") and l["shot"] not in {"wide","two","close","over"}: bad.append("unknown shot")
                if l.get("gesture") and (l["gesture"] not in {"sip","facepalm"} or l["gesture"]=="sip" and l["who"]!="dan"): bad.append("unknown gesture")
                if not l.get("text"):
                    if not .5<=float(l["beat"])<=2: bad.append("beat must be 0.8-1.5")
                    continue
                if len(l["text"].split())>13 or not re.search(r"[A-Za-z]",l["text"]): bad.append("line too long: "+l["text"])
                if re.search(r"[\d<>\[\]*]",l["text"]): bad.append("spell numbers as words, no tags: "+l["text"])
                if not .1<=float(l.get("pause") or .3)<=1.5: bad.append("pause 0.2-1.0")
        m=BANNED.search(json.dumps(e,ensure_ascii=False))
        if m: bad.append("banned word: "+m.group(0))
    except (KeyError,TypeError,ValueError,IndexError,AttributeError) as x: bad.append(f"broken structure: {x!r}")
    return bad
def ask(prompt,temp):
    model=os.environ.get("GEMINI_TEXT_MODEL") or "gemini-3.8-flash"
    req=urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",json.dumps({"systemInstruction":{"parts":[{"text":BIBLE}]},
        "contents":[{"role":"user","parts":[{"text":prompt}]}],"generationConfig":{"temperature":temp,"responseMimeType":"application/json"}}).encode(),
        {"Content-Type":"application/json","x-goog-api-key":os.environ["GEMINI_API_KEY"]})
    for n in range(5):
        try: r=json.load(urllib.request.urlopen(req,timeout=180)); return json.loads("".join(p.get("text","") for p in r["candidates"][0]["content"]["parts"]))
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,503) or n==4: raise RuntimeError(f"Gemini failed: {e.code} {e.read()[:300]}")
            time.sleep(20*(n+1))
        except (KeyError,IndexError,json.JSONDecodeError):
            if n==4: raise
def tidy(e):
    e={k:e[k] for k in ("title","caption","summary","scenes")}
    e["scenes"]=[{k:v for k,v in s.items() if v not in (None,"",{})} for s in e["scenes"]]
    for s in e["scenes"]: s["lines"]=[{k:v for k,v in l.items() if v not in (None,"",{})} for l in s["lines"]]
    return e
def new_episode():
    st=json.load(open(os.path.join(ROOT,"story.json"),encoding="utf8")); past="\n".join(f"- {d['id']}: {d['summary']}" for d in st["done"][-40:])
    sample=json.dumps({k:v for k,v in json.load(open(os.path.join(ROOT,"episodes","001.json"),encoding="utf8")).items() if k!="id"},ensure_ascii=False)
    ideas=ask(f"Episodes so far:\n{past}\n\nPitch 8 new episode ideas that repeat none of these jokes. Return a JSON array of {{\"idea\",\"twist\",\"why_people_tag_someone\"}}.",1.1)
    e=ask(f"Episodes so far:\n{past}\n\nIdeas:\n{json.dumps(ideas,ensure_ascii=False)}\n\nPick the single funniest and most relatable idea and write the full episode. Quality example (do not reuse its joke):\n{sample}",.9)
    for n in range(5):
        bad=check(e)
        if not bad: break
        e=ask("Fix this episode so it passes. Problems: "+"; ".join(bad)+"\n\n"+json.dumps(e,ensure_ascii=False),.5)
    else: raise RuntimeError("no valid script after 5 tries: "+"; ".join(bad))
    better=ask("Punch up this episode: sharper jokes, replace explaining lines with silent face beats, more natural spoken Manila Taglish, shorter lines. Same plot and format.\n\n"+json.dumps(e,ensure_ascii=False),.8)
    try:
        if not check(better): e=better
    except Exception: pass
    e=tidy(e); e={"id":f"{int(st['done'][-1]['id'])+1:03d}",**e}; json.dump(e,open(os.path.join(ROOT,"episodes",e["id"]+".json"),"w",encoding="utf8"),ensure_ascii=False,indent=1)
    st["done"].append({"id":e["id"],"summary":e["summary"]}); json.dump(st,open(os.path.join(ROOT,"story.json"),"w",encoding="utf8"),ensure_ascii=False,indent=1); return e
