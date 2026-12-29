"""Step 3: add the texts published in between to ../data/notes_LANGUAGE.jsonl, except those that appeared after the new release.

Usage: python3 between_notes.py     (once, after collect_notes.py; a change can be announced in a release that could not be measured)
"""
import json,re,csv,collections
S="../data/"
W=[o for o in json.load(open(S+"between.json")) if o["between"]]; REL=json.load(open(S+"between_releases.json"))
norm=lambda s:re.sub(r"\W+"," ",s or "").strip().lower()
got={}; c=collections.Counter()
for o in W:
    rels={r["tag_name"]:r for r in REL.get(o["repository"],[[],""])[0]}
    dates={r["new"]:r["date"] for r in csv.DictReader(open(f"../data/visibility_{o['language']}.csv")) if r["library"]==o["library"]}
    day=dates[o["new"]]; tag=o["tag"] or ""; ver=o["new"].replace("+incompatible","").removesuffix(".RELEASE")
    core=ver.lstrip("v") if ver.lstrip("v") in tag else None
    parts=[]
    for v in o["between"]:
        x=v.replace("+incompatible","").removesuffix(".RELEASE").lstrip("v"); pre,_,post=tag.partition(core) if core else ("v","","")
        r=rels.get(pre+x+post) or rels.get(pre+x) or (rels.get(x) if not core else None)
        if r and (r["body"] or "").strip() and (r["published_at"] or "")[:10]<=day: parts.append((r["tag_name"],r["body"]))
    if parts: got[o["language"],o["library"],o["from"],o["new"]]=parts; c["with text"]+=1; c["texts"]+=len(parts)
    else: c["nothing published in between"]+=1
print(dict(c))
changed={}
for l in("python","node","java","go"):
    R=[json.loads(x) for x in open(f"../data/notes_{l}.jsonl")]
    for r in R:
        p=got.get((l,r["library"],r["from"],r["new"]))
        if r["kind"]!="change" or not p or r.get("between"): continue
        have=norm(r.get("release_text"))+norm(str(r.get("change_log")))
        new=[(t,b) for t,b in p if norm(b)[:200] not in have]
        r["between"]=[t for t,_ in p]
        if new:
            r["release_text"]=(r.get("release_text") or "")+"".join(f"\n\n## Published in between: {t}\n{b}" for t,b in new); changed.setdefault(l,[]).append((r["library"],r["new"]))
    open(f"../data/notes_{l}.jsonl","w").writelines(json.dumps(r)+"\n" for r in R)
print({l:len(v) for l,v in changed.items()})
