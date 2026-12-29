"""Step 1: which versions were published between the last old and the first new release? Registries only.

Usage: python3 between_versions.py     Output: ../data/between.json
"""
import collections
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
H={"User-Agent":"research-fetch/1.0"}
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=40).read().decode()
def key(v):
    v=v.lstrip("v").replace("+incompatible",""); m=re.match(r"(\d+(?:\.\d+)*)(.*)",v)
    if not m: return None
    nums=[int(x) for x in m[1].split(".")]; nums+= [0]*(4-len(nums)); rest=m[2].strip(".-").lower()
    final=rest in("","release","final","ga","jre","jre8") or rest.startswith("post")
    return (tuple(nums[:4]),1 if final else 0,[int(x) if x.isdigit() else 0 for x in re.findall(r"\d+",rest)] if not final else [])
def versions(l,lib,module):
    if l=="python": return [v for v,f in json.loads(get(f"https://pypi.org/pypi/{lib}/json"))["releases"].items() if f]
    if l=="node": return list(json.loads(get("https://registry.npmjs.org/"+urllib.parse.quote(lib,safe="@")))["versions"])
    if l=="java":
        g,a=lib.split(":"); return re.findall(r"<version>([^<]+)",get(f"https://repo1.maven.org/maven2/{g.replace('.','/')}/{a}/maven-metadata.xml"))
    e=re.sub("[A-Z]",lambda m:"!"+m[0].lower(),module); return get(f"https://proxy.golang.org/{e}/@v/list").split()
def work(x):
    l,r=x
    try: V=versions(l,r["library"],r["_m"])
    except Exception as e: return l,r,None,str(e)[:80]
    a,b=key(r["from"]),key(r["new"])
    return l,r,sorted((v for v in set(V) if key(v) and a<key(v)<b and key(v)!=a and key(v)!=b),key=key),""
jobs=[]
for l in("python","node","java","go"):
    mod={}
    if l=="go":
        for v in map(json.loads,open("../languages/data/versions_go.jsonl")): mod[v["library"],v["version"]]=v["module"]
    for r in map(json.loads,open(f"../data/notes_{l}.jsonl")):
        if r["kind"]=="change":
            m=[mod.get((r["library"],r["new"])),mod.get((r["library"],r["from"]))]; r["_m"]=next((x for x in m if x),r["library"]); jobs.append((l,r))
out=[]
with ThreadPoolExecutor(12) as p:
    for l,r,v,e in p.map(work,jobs):
        out.append({"language":l,"library":r["library"],"from":r["from"],"new":r["new"],"repository":r["repository"],"tag":r["tag_to"],"tag_from":r["tag_from"],"between":v,"problem":e})
json.dump(out,open("../data/between.json","w"),indent=1)
print("problems",[(o["library"],o["problem"]) for o in out if o["problem"]][:20])
W=[o for o in out if o["between"]]
print(len(out),"with something between",len(W),"releases between",sum(len(o["between"]) for o in W)); print(sorted((len(o["between"]) for o in W),reverse=True)[:20])
stable=[o for o in W if any(key(v)[1] for v in o["between"])]; print("stable between:",len(stable)); print([(o["library"],o["from"],o["new"],o["between"][:6]) for o in stable][:14])
