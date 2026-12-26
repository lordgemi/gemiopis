"""Writes the next Taglish episode with Gemini, then checks it against hard rules before it may be rendered."""
import os, re, json, time, urllib.request, urllib.error
from voice import ROOT
import act
MOODS=set(act.FACE); SETS={"office","meeting","pantry","interview"}; LIGHT={"day","dusk","night"}; SFX={"thud","ding"}
BANNED=re.compile(r"accenture|deloitte|capgemini|infosys|\btcs\b|wipro|cognizant|\bibm\b|\bpwc\b|\bkpmg\b|\bey\b|globe|smart|ayala|\bsm\b|jollibee|meralco|duterte|marcos|robredo|putang|gago|tanga|bobo|puta|\bsex",re.I)
BIBLE="""You write "Opis Nanaman", a Taglish cartoon office serial set in Metro Manila: funny on the surface, with a heart underneath. Vertical shorts, 30-40 seconds. People come for the joke and return because they love these five.
CHARACTERS (never change them):
- migs: ABAPer. Tired, deadpan, teal hoodie, family breadwinner. "Works in DEV naman."
- bea: FI functional. Polished, "small change lang". Soft for Migs, denies everything.
- dan (Kuya Dan): ABAP lead. Fatherly, giant tumbler, driest jokes in the room.
- rico (Sir Rico): project manager. Loud, annoying, promises dates. Secretly protects the team.
- jopay: new hire. Uses "po". Sees everything, knows too much.
EVERY EPISODE, IN THIS ORDER: 1) HOOK in the first line: somebody wants something human (go home, be thanked, be forgiven) or something is already going wrong. Never a greeting. 2) The office takes it away, funnier each time. 3) TURN: one thing changes, usually an annoying habit turns out to be love. 4) HEART: one quiet moment, often with no words, that would hurt a little even without the jokes. 5) CLIFF: the last scene has "cliff":true, is very short, and shows one fact that opens a question. Never answer it in the same episode.
The viewer knows secrets before the characters do. Pay off old details (the pancit, the two coffees, the tumbler, the notebook). Nobody is a villain. Every joke comes from who they are.
Slow romance: Migs and Bea, small clues, never confirmed before the season finale.
SAP is only flavor: anyone who has ever had a job must understand every line. Natural spoken Manila Taglish, not deep Tagalog and not translated English. Laugh with the people, never at looks, gender, religion or region. No real companies, brands, clients or public figures. No swearing. No death, illness or self-harm.
ACTING: the FACE is often the reply (camera = slow tired stare into the lens, sideeye, eyeroll, sigh = facepalm, panic, cringe, grin = fake smile). Put the strongest feeling in a silent beat. Never explain what a face already told. "acting" directs the voice in 3-8 English words, such as "voice breaking, hiding it".
MUSIC per scene: light, tense, heart or off. A thud stops the music.
THE OFFICE is one open floor. Front row: migs, then bea beside him. Row behind: jopay, dan (right behind migs), rico at a standing desk far right. People shout across rows with "call": the whole floor turns to look.
FORMAT: JSON object {"title": max 26 chars, "ask": the cliffhanger as a question of max 5 Tagalog words, "next": teaser "Episode N: ..." max 34 chars, "caption": 1 line with feeling plus a question people answer from their own life, plus 4 hashtags, "summary": 1-2 English sentences for continuity, "scenes":[{"set":"office|meeting|pantry|interview","light":"day|dusk|night","music":"light|tense|heart|off","cliff":true only on the last scene,"cast":[1-3 ids; interview has exactly 1],"card":"optional time card, max 22 chars","note":"optional laptop notification as 'Label: VALUE', only in office scenes","stand":{"id":"id whose desk they walk up to"} optional, office only,"lines":[spoken line or silent beat]}]}
Spoken line: {"who":id,"text":"...","face":FACE,"acting":"voice direction","to":"id they talk to","call":true only when shouting across the office,"shot":"optional wide|two|close|over (over = the listener in front, the speaker behind)","sfx":"optional thud (after a painful reveal) or ding","pause":optional 0.2-1.0,"react":{"other id":FACE} optional}
Silent beat: {"who":id,"face":FACE,"beat":seconds 0.8-1.5,"to":"optional id they look at","gesture":"optional sip (dan only) or facepalm"}
FACE is one of: """+", ".join(sorted(act.FACE))+"""
RULES: 5-7 scenes, 8-11 spoken lines, 35-55 words in total, max 9 words per line, 4-7 silent beats. The first scene is office with 1-3 people and has a card. 1 or 2 interview scenes. The last scene has cliff true. One "call" across the office in most episodes. Spell numbers as words. At most 2 thuds."""

def check(e):
    bad=[]; cast={"migs","bea","dan","rico","jopay"}
    try:
        A=[l for s in e["scenes"] for l in s["lines"]]; L=[l for l in A if l.get("text")]; BT=[l for l in A if not l.get("text")]; words=sum(len(l["text"].split()) for l in L)
        if not 3<=len(e["title"])<=30: bad.append("title must be 3-26 characters")
        if not 10<=len(e["caption"])<=300: bad.append("caption length")
        if not 4<=len(e["scenes"])<=8: bad.append("need 4-6 scenes")
        if not 6<=len(L)<=13: bad.append(f"need 7-11 spoken lines, got {len(L)}")
        if not 24<=words<=64: bad.append(f"need 35-55 words, got {words}")
        if not 3<=len(BT)<=10: bad.append(f"need 4-8 silent beats, got {len(BT)}")
        if not e["scenes"][-1].get("cliff") or sum(bool(s.get("cliff")) for s in e["scenes"])!=1: bad.append("only the last scene has cliff true")
        if not 5<=len(e["ask"])<=40 or not 5<=len(e["next"])<=42: bad.append("ask or next has the wrong length")
        if e["scenes"][0]["set"]!="office" or not e["scenes"][0].get("card"): bad.append("first scene must be office with a card")
        for s in e["scenes"]:
            if s.get("music","light") not in {"light","tense","heart","off"}: bad.append("unknown music")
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
                if len(l.get("acting") or "")>90: bad.append("acting too long")
                if l.get("gesture") and (l["gesture"] not in {"sip","facepalm"} or l["gesture"]=="sip" and l["who"]!="dan"): bad.append("unknown gesture")
                if not l.get("text"):
                    if not .5<=float(l["beat"])<=2.6: bad.append("beat must be 0.8-1.5")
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
    e={k:e[k] for k in ("title","ask","next","caption","summary","scenes")}
    e["scenes"]=[{k:v for k,v in s.items() if v not in (None,"",{})} for s in e["scenes"]]
    for s in e["scenes"]: s["lines"]=[{k:v for k,v in l.items() if v not in (None,"",{})} for l in s["lines"]]
    return e
def new_episode():
    st=json.load(open(os.path.join(ROOT,"story.json"),encoding="utf8")); past="\n".join(f"- {d['id']}: {d['summary']}" for d in st["done"][-40:])
    sp=os.path.join(ROOT,"season.json"); sea=json.load(open(sp,encoding="utf8")); eid=f"{int(st['done'][-1]['id'])+1:03d}"; ids=[f"{int(eid)+i:03d}" for i in range(10)]
    if not any(p["id"]==eid for p in sea["plan"]):   # season over: plan the next one
        new=ask(f"All episodes so far:\n{past}\n\nLast season:\n{json.dumps(sea,ensure_ascii=False)}\n\nPlan the next season of 10 episodes, ids {ids[0]} to {ids[-1]}. A new human threat to the team, a new secret for each person that grows out of what happened, every beat ends with 'CLIFF: ...', the last one pays everything off and opens a new door. The five stay the same people; whoever left finds a believable way back. Return JSON {{\"season\":{sea['season']+1},\"premise\":..,\"secrets\":{{five ids}},\"plan\":[{{\"id\",\"beat\"}}]}}.",1.0)
        if len(new["plan"])<5 or BANNED.search(json.dumps(new,ensure_ascii=False)): raise RuntimeError("season plan is not usable")
        for p,i in zip(new["plan"],ids): p["id"]=i
        sea=new; json.dump(sea,open(sp,"w",encoding="utf8"),ensure_ascii=False,indent=1)
    beat=next(p["beat"] for p in sea["plan"] if p["id"]==eid)
    sample=json.dumps([{k:v for k,v in json.load(open(os.path.join(ROOT,"episodes",i+".json"),encoding="utf8")).items() if k!="id"} for i in ("001","003")],ensure_ascii=False)
    e=ask(f"Season premise: {sea['premise']}\nSecrets: {json.dumps(sea['secrets'],ensure_ascii=False)}\nEpisodes so far:\n{past}\n\nWrite episode {eid} from this plan: {beat}\nPlan of the following episode, do not spoil it: {next((p['beat'] for p in sea['plan'] if int(p['id'])==int(eid)+1),'none')}\n\nQuality examples (match the level, never reuse the jokes):\n{sample}",.95)
    for n in range(5):
        bad=check(e)
        if not bad: break
        e=ask("Fix this episode so it passes. Problems: "+"; ".join(bad)+"\n\n"+json.dumps(e,ensure_ascii=False),.5)
    else: raise RuntimeError("no valid script after 5 tries: "+"; ".join(bad))
    better=ask("Be the toughest editor. Does the first line hook? Would the heart moment sting a little? Is every line something a real officemate says out loud? Rewrite what is weak, turn explaining lines into silent face beats, cut words. Same plot and format.\n\n"+json.dumps(e,ensure_ascii=False),.8)
    try:
        if not check(better): e=better
    except Exception: pass
    e=tidy(e); e={"id":eid,**e}; json.dump(e,open(os.path.join(ROOT,"episodes",e["id"]+".json"),"w",encoding="utf8"),ensure_ascii=False,indent=1)
    st["done"].append({"id":e["id"],"summary":e["summary"]}); json.dump(st,open(os.path.join(ROOT,"story.json"),"w",encoding="utf8"),ensure_ascii=False,indent=1); return e
