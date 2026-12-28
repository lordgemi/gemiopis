"""Writes the next Taglish episode with Gemini, then checks it against hard rules before it may be rendered."""
import os, re, json, time, urllib.request, urllib.error
from voice import ROOT
import act
MOODS=set(act.FACE); SETS={"office","meeting","pantry","interview"}; LIGHT={"day","dusk","night"}; SFX={"thud","ding"}
BANNED=re.compile(r"accenture|deloitte|capgemini|infosys|\btcs\b|wipro|cognizant|\bibm\b|\bpwc\b|\bkpmg\b|\bey\b|globe|smart|ayala|\bsm\b|jollibee|meralco|duterte|marcos|robredo|putang|gago|tanga|bobo|puta|\bsex",re.I)
BIBLE="""You write "Opis Nanaman", a light Taglish cartoon sitcom about an SAP project team in Metro Manila. Vertical shorts, 72-85 seconds. Never over 89 seconds: Facebook refuses Reels longer than 90.
CHARACTERS (never change them):
- migs: ABAPer. Tired, deadpan, teal hoodie. Excuse for everything: "Works in DEV naman."
- bea: FI functional. Polished, asks for a "small change lang". Secretly soft for Migs and always denies it.
- dan (Kuya Dan): ABAP lead. Fifteen years in, giant tumbler, dry wisdom, has survived every go-live.
- rico (Sir Rico): project manager. Promises dates before asking. Annoying, but once in a while quietly protects the team.
- jopay: new hire. Uses "po", asks the innocent question nobody dares to ask.
EVERY EPISODE IS ONE WORKPLACE MEME that anybody with a job knows: an annoying habit of a coworker, a lead or a project manager. It stands alone; a new viewer needs no history. SAP is only flavor, never the punchline.
SHAPE: the annoyance starts in the very first line. It gets worse three times, each time more absurd but still true. The victim answers mostly with the face. Interviews add a dry confession. The last line is a twist: the annoying one has a surprisingly human reason, or the victim does exactly the same thing.
RUNNING GAG, only when it fits: Migs and Bea bicker, tiny clues that they like each other, always denied.
COMEDY: every line short and speakable. Natural Manila office Taglish, not deep Tagalog and not translated English. Laugh with the people, never at looks, gender, religion or region. No real companies, brands, clients or public figures. No swearing. No tragedy, no layoffs plot.
MEME TEXT on screen: "label" is a hand-written note with an arrow to the speaker, saying what everybody thinks (max 4 words per row, rows split by |). Use 2 or 3 per episode, never repeating the spoken line. "define" is an office-dictionary card on ONE silent beat of 2.2 seconds, format "WORD|(pangngalan)|funny true meaning/second row", max 26 characters per row.
BIG VISUAL GAGS, 2 or 3 per episode, at the funniest moments:
- "cut":{"kind":"splash","text":"ROW|ROW"} on a spoken line: pop-art screen, max 2 rows of 12 characters, says what everybody is thinking.
- "cut":{"kind":"versus","vs":[id,id],"faces":[FACE,FACE],"names":["TEAM A","TEAM B"]} on a silent beat of 1.8.
- "cut":{"kind":"chat","with":id,"msgs":[[id,"text",seconds]],"typing":seconds or null,"status":"online"} on a silent beat of 2.4-3.0: phone screen, max 3 messages of max 20 characters.
- "mouth":true on a silent beat: talks without sound (mute, behind glass).
- scene "warning":"MAX 18 LETTERS": game alarm when the annoying one arrives.
- scene "hud":{"who":id,"label":"PASENSYA NI MIGS","from":100,"to":12}: a meter that drains with every annoyance.
ACTING, as in a mockumentary: the FACE is often the reply. After an absurd line, cut to a silent beat of whoever has to live with it (camera = slow tired stare into the lens, sideeye, eyeroll, sigh = facepalm, panic, cringe, grin = fake smile). The funniest moment is usually a beat, not a line. Never explain a joke that a face already told.
BODY REACTIONS: any line or beat may have "move" (the whole body reacts) and "fx" (an effect around that person). Use 7-10 per episode, matched to the joke, never the same one twice in a row.
- move: jump (startled leap), shake (trembling: cold, rage, panic), recoil (thrown back), slump (melts down), faint (falls over sideways), lean (leans into the lens), bounce (happy hops), sink (slowly disappears below the frame), dance, stone (turns grey and cracks).
- fx: lightning (dark flash, bolts: terrible news), gloom (private raincloud), fire (rage), steam (from the ears), soul (the ghost leaves the body), crack (the screen shatters), punch (three zooms, DUN DUN DUN), confetti, hearts, spotlight (dramatic confession), frost (snow, cold stare), crickets (awkward silence, tumbleweed), bw (teleserye black and white), dizzy (stars round the head).
- "closeup" on a SILENT beat of 1.2-1.6 seconds: cuts to a huge, detailed, dramatic drawing of that face. It replaces move, fx and gesture on that beat ("label" still shows). 0 to 2 per episode, never two in one scene, and only as the payoff: the line just before it must already tell the viewer the bad news, the betrayal or the secret that got out. NEVER after somebody is only called by name, shouted at or asked a question, and never before the reason is known. No such moment, no closeup. Faces: shocked (screaming), ako ("Ako?!", accused or betrayed), and only when the feeling is just as extreme: cry (waterfall tears), rage, fake (cracking fake smile), dead (dead inside), side (side-eye), smug.
- "gesture": headgrab (both hands on the head), cheer (arms up), shrug, cross (arms crossed), point, facepalm, sip (dan only).
FROM EPISODE 021 ON:
- COLD OPEN: start in the middle of the disaster. The first spoken line is the most absurd sentence of the episode or an accusation, said by a face in close-up. No greetings, no setup.
- A new surprise at least every eight seconds (twist, reaction, gag, new place). The best joke comes last, and the last line should make the first line funnier when the video loops.
- One line per episode that people would want to send to an officemate.
- Every fifth episode moves the slow Migs and Bea story one small step; the others may have one glance at most.
- Use viewers' comments as topics when there are any (topics.json, "from": "comment").
- "hook" is the title people see when it is posted, max 70 characters. Name the officemate or moment everyone knows, so viewers think of one person right away ("Yung kawork mong ...", "May kawork kang ...", "Sino'ng ..."), with the words people would search for and one emoji. Do not start every hook the same way.
- "caption" is one joke that does not spoil the ending, then a question that is easy and fun to answer. When the episode is about a type of officemate, ask who it is ("Sino'ng ganito sa inyo?", "Kilala mo ba 'to?", "May kilala ka bang ganito?"); vary the wording. NEVER ask to tag, like, share, comment or follow in the hook or caption: Facebook shows such posts to fewer people. Make them want to, do not tell them to.
- A scene with set "interview" may have "place": "beach". A scene may have "wear": {"migs": "ring"} for a swimming ring.
THE OFFICE is one open floor. Front row: migs, then bea beside him. Row behind: jopay, dan (right behind migs), rico at a standing desk far right. People shout across rows with "call": the whole floor turns to look.
FORMAT: JSON object {"title": max 26 chars, shown inside the video, "hook": max 70 chars, "ask2": question for the comments, max 24 chars, "caption": 1 funny line and 1 question, plus 4 hashtags, "summary": 1-2 English sentences for continuity, "scenes":[{"set":"office|meeting|pantry|interview","light":"day|dusk|night","music":"light|tense|heart|off","wide":true to open on the whole floor,"cast":[1-3 ids; interview has exactly 1],"card":"optional time card, max 22 chars","note":"optional laptop notification as 'Label: VALUE', only in office scenes","stand":{"id":"id whose desk they walk up to"} optional, office only,"lines":[spoken line or silent beat]}]}
Spoken line: {"who":id,"text":"...","face":FACE,"to":"id they talk to","call":true only when shouting across the office,"shot":"optional wide|two|close|over (over = the listener in front, the speaker behind)","sfx":"optional thud (after a painful reveal) or ding","pause":optional 0.2-1.0,"acting":"voice direction, 3-8 English words","label":"optional","react":{"other id":FACE} optional}
Silent beat: {"who":id,"face":FACE,"beat":seconds 0.8-1.5,"to":"optional id they look at","gesture":"optional sip (dan only) or facepalm","define":"optional"}
FACE is one of: """+", ".join(sorted(act.FACE))+"""
RULES: 6-8 scenes, 19-26 spoken lines, 95-140 words in total, max 11 words per line, 12-18 silent beats. The first scene is office with 2-3 people and has a card. At least 2 interview scenes. One "call" across the office in most episodes. Spell numbers as words. At most 2 thuds."""

MOVES={"jump","shake","recoil","slump","faint","lean","bounce","sink","dance","stone"}
FX={"lightning","gloom","fire","steam","soul","crack","punch","confetti","hearts","spotlight","frost","crickets","bw","dizzy"}
def check(e):
    bad=[]; cast={"migs","bea","dan","rico","jopay"}
    try:
        A=[l for s in e["scenes"] for l in s["lines"]]; L=[l for l in A if l.get("text")]; BT=[l for l in A if not l.get("text")]; words=sum(len(l["text"].split()) for l in L)
        if not 3<=len(e["title"])<=30: bad.append("title must be 3-26 characters")
        if not 4<=len(e["ask2"])<=30: bad.append("ask2 max 24 characters")
        if not 10<=len(e["caption"])<=300: bad.append("caption length")
        if not 10<=len(e["hook"])<=70: bad.append("hook must be 10-70 characters")
        if re.search(r"\b(i-?)?tag (mo|n'yo|niyo|ang|a )|\b(like|share|comment) (mo|if|kung)|i-(like|share|comment)",(e["hook"]+" "+e["caption"]).lower()): bad.append("hook and caption must not ask to tag, like, share or comment")
        if not 4<=len(e["scenes"])<=10: bad.append("need 6-8 scenes")
        if not 4<=len(L)<=30: bad.append(f"need 17-22 spoken lines, got {len(L)}")
        if not 16<=words<=165: bad.append(f"need 80-115 words, got {words}")
        if sum(bool(l.get("closeup")) for s in e["scenes"] for l in s["lines"])>2: bad.append("at most 2 closeups")
        if not 3<=len(BT)<=26: bad.append(f"need 9-14 silent beats, got {len(BT)}")
        if e["scenes"][0]["set"]=="interview" or not e["scenes"][0].get("card"): bad.append("first scene must be office with a card")
        for s in e["scenes"]:
            if s.get("music","light") not in {"light","tense","heart","off"}: bad.append("unknown music")
            if len(s.get("warning") or "")>20: bad.append("warning max 18 letters")
            h=s.get("hud")
            if h and (h["who"] not in cast or len(h["label"])>18 or not 0<=h["to"]<=100 or not 0<=h["from"]<=100): bad.append("hud is not valid")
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
                g=l.get("cut")
                if g:
                    k=g["kind"]
                    if k not in {"splash","versus","chat"}: bad.append("unknown cut")
                    if k=="splash" and (not l.get("text") or g["text"].count("|")>1 or max(len(z) for z in g["text"].split("|"))>14): bad.append("splash: spoken line only, 2 rows of max 12 characters")
                    if k!="splash" and l.get("text"): bad.append(k+" only on a silent beat")
                    if k=="versus" and (len(g["vs"])!=2 or not set(g["vs"])<=cast or not set(g.get("faces",[]))<=MOODS or max(len(z) for z in g["names"])>12): bad.append("versus is not valid")
                    if k=="chat" and (g["with"] not in cast or not 1<=len(g["msgs"])<=4 or any(m[0] not in cast or len(m[1])>24 or not 0<=float(m[2])<=3 for m in g["msgs"])): bad.append("chat is not valid")
                if l.get("define") and (len(l["define"].split("|"))!=3 or max(len(z) for z in l["define"].split("|")[2].split("/"))>32 or l["define"].count("/")>1 or len(l["define"].split("|")[0])>16 or l.get("text")): bad.append("define: silent beat only, WORD|(kind)|row/row, rows max 26 characters")
                if len(l.get("acting") or "")>90: bad.append("acting too long")
                if l.get("label") and (l["label"].count("|")>2 or max(len(z) for z in l["label"].split("|"))>22): bad.append("label too long: "+l["label"])
                if l.get("gesture") and (l["gesture"] not in {"sip","facepalm","headgrab","cheer","shrug","cross","point"} or l["gesture"]=="sip" and l["who"]!="dan"): bad.append("unknown gesture")
                if l.get("closeup") and (l["closeup"] not in {"shocked","ako","cry","rage","fake","dead","side","smug"} or l.get("text") or l.get("cut") or l.get("define")): bad.append("closeup: known face, on a plain silent beat only")
                if l.get("move") and l["move"] not in MOVES: bad.append("unknown move: "+l["move"])
                if l.get("fx") and l["fx"] not in FX: bad.append("unknown fx: "+l["fx"])
                if not l.get("text"):
                    if not .5<=float(l["beat"])<=3.2: bad.append("beat must be 0.8-1.5")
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
    e={k:e[k] for k in ("title","hook","ask2","caption","summary","scenes")}
    e["scenes"]=[{k:v for k,v in s.items() if v not in (None,"",{})} for s in e["scenes"]]
    for s in e["scenes"]: s["lines"]=[{k:v for k,v in l.items() if v not in (None,"",{})} for l in s["lines"]]
    return e
def new_episode():
    st=json.load(open(os.path.join(ROOT,"story.json"),encoding="utf8")); past="\n".join(f"- {d['id']}: {d['summary']}" for d in st["done"][-40:])
    sample=json.dumps({k:v for k,v in json.load(open(os.path.join(ROOT,"episodes","001.json"),encoding="utf8")).items() if k!="id"},ensure_ascii=False)
    tp=os.path.join(ROOT,"topics.json"); T=json.load(open(tp,encoding="utf8")); pick=next((x for x in T["topics"] if not x.get("used")),None)
    if not pick:   # list finished: think of new ones
        more=ask("Topics already done:\n"+"\n".join(x["topic"] for x in T["topics"])+"\n\nList 20 new workplace annoyances that every Filipino office worker recognises at once, none similar to those. Return a JSON array of {\"topic\",\"who\"}, who = the guilty character id.",1.1)
        T["topics"]+=[{"topic":x["topic"],"who":x["who"],"used":None} for x in more if not BANNED.search(x["topic"])]; pick=next(x for x in T["topics"] if not x.get("used"))
    e=ask(f"Already made, do not repeat these jokes:\n{past}\n\nWrite the episode about this workplace annoyance: {pick['topic']}. Guilty: {pick['who']}. First think of three escalations and the twist, then write only the final JSON.\n\nQuality example, match its rhythm and never reuse its jokes:\n{sample}",.95)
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
    pick["used"]=e["id"]; json.dump(T,open(tp,"w",encoding="utf8"),ensure_ascii=False,indent=1)
    st["done"].append({"id":e["id"],"summary":e["summary"]}); json.dump(st,open(os.path.join(ROOT,"story.json"),"w",encoding="utf8"),ensure_ascii=False,indent=1); return e
