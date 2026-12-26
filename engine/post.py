"""Sends one finished video to every YouTube, TikTok and Facebook channel connected in Buffer."""
import os, json, datetime, urllib.request
from voice import ROOT
def gql(q,v=None):
    r=urllib.request.Request("https://api.buffer.com",json.dumps({"query":q,"variables":v or {}}).encode(),{"Content-Type":"application/json","Authorization":"Bearer "+os.environ["BUFFER_API_KEY"]})
    d=json.load(urllib.request.urlopen(r,timeout=60))
    if d.get("errors"): raise RuntimeError(d["errors"])
    return d["data"]
def post(ep,url):
    pf=os.path.join(ROOT,"posted.json"); done=json.load(open(pf)); mine=done.setdefault(ep["id"],{"channels":[],"complete":False}); fails=[]; n=0
    due=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%S.000Z"); text=ep["caption"]+"\n\nAI-generated cartoon. Fictional team, real pain."
    for o in gql("query { account { organizations { id } } }")["account"]["organizations"]:
        for ch in gql("query { channels(input: { organizationId: %s }) { id name service } }" % json.dumps(o["id"]))["channels"]:
            meta={"youtube":{"youtube":{"title":f"{ep['title']} | Opis Nanaman #shorts","categoryId":"23","isAiGenerated":True}},"facebook":{"facebook":{"type":"reel"}},"tiktok":{}}.get(ch["service"])
            if meta is None: continue
            n+=1
            if ch["id"] in mine["channels"]: continue
            i={"text":text,"channelId":ch["id"],"schedulingType":"automatic","mode":"customScheduled","dueAt":due,"assets":[{"video":{"url":url}}]}
            if meta: i["metadata"]=meta
            try:
                r=gql("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename ... on PostActionSuccess { post { id } } ... on MutationError { message } } }",{"i":i})["createPost"]
                if "post" not in r: raise RuntimeError(r.get("message") or r)
                mine["channels"].append(ch["id"]); print("queued:",ch["service"],ch["name"])
            except Exception as e: fails.append(f"{ch['service']}: {e}")
            json.dump(done,open(pf,"w"),indent=1)
    mine["complete"]=n>0 and not fails; json.dump(done,open(pf,"w"),indent=1)
    if not n: raise SystemExit("No YouTube, TikTok or Facebook channel is connected in Buffer.")
    if fails: raise SystemExit("Some posts failed, the next run retries them: "+" | ".join(fails))
