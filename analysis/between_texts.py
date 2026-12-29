"""Step 2: fetch the release texts of these repositories from the open catalogue ecosyste.ms.

Usage: python3 between_texts.py     Output: ../data/between_releases.json (large, on Zenodo)
"""
import json,urllib.request,urllib.parse,time,collections
from concurrent.futures import ThreadPoolExecutor
S="../data/"
W=[o for o in json.load(open(S+"between.json")) if o["between"]]
repos=sorted({o["repository"] for o in W if o["repository"]}); print(len(W),"cases",len(repos),"repositories")
def pages(repo):
    out=[]
    for p in range(1,11):
        u=f"https://repos.ecosyste.ms/api/v1/hosts/GitHub/repositories/{urllib.parse.quote(repo,safe='')}/releases?per_page=100&page={p}"
        for t in range(3):
            try:
                d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"research-fetch/1.0"}),timeout=40).read()); break
            except Exception as e: d=str(e); time.sleep(2)
        if isinstance(d,str): return repo,out,d
        out+=[{k:x.get(k) for k in("tag_name","name","body","published_at")} for x in d]
        if len(d)<100: break
    return repo,out,""
with ThreadPoolExecutor(3) as p: R={r:(o,e) for r,o,e in p.map(pages,repos)}
json.dump(R,open(S+"between_releases.json","w"))
print("errors",[(r,e) for r,(o,e) in R.items() if e][:10],"empty",[r for r,(o,e) in R.items() if not o][:15],"total",sum(len(o) for o,_ in R.values()))
