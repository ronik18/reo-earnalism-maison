import json,sys,subprocess,hashlib,os
R="/home/user/reo-earnalism-maison/production/audiovisual/bharat-crossroads/series-ch01"
S="/home/user/reo-earnalism-maison/skills/earnalism-audiovisual/software/scripts/sketch_reveal.py"
T=json.load(open("table.json"))   # list of {scene,n,dur,person,photo,crop,seed,cx?}
only=sys.argv[1:]
for t in T:
    sid=t["scene"]
    if only and sid not in only: continue
    d=f"{R}/sketches/film-01/{sid}"; os.makedirs(d,exist_ok=True)
    out=f"{d}/s{t['n']}.mp4"
    label=f"{t['person']}|pencil illustration"
    cmd=["python3",S,f"ph/{t['photo']}.jpg",out,"--photo","--crop",t["crop"],"--seconds",str(round(t["dur"]+1.0,2)),"--label",label,"--seed",str(t.get("seed",7))]
    if t.get("cx") is not None: cmd+=["--cx",str(t["cx"])]
    print(" ".join(cmd[-9:]),flush=True)
    subprocess.run(cmd,check=True,stdout=subprocess.DEVNULL)
    sha=hashlib.sha256(open(out,"rb").read()).hexdigest()
    m=json.load(open(f"ph/{t['photo']}.json"))
    lic="CC0" if m["licence_short"].upper().startswith("CC0") else "Public domain"
    spec={"schema":"eav.sketch-clips/1","scene":sid,"clips":[{"shot":t["n"],"person":t["person"],"label":label,"seed":t.get("seed",7),"file":f"s{t['n']}.mp4","sha256":sha,
      "photo":{"title":m["title"].replace("File:",""),"author":(m["artist"].replace("&amp;","&") or m["credit"] or "unknown")[:160],"source_url":m["file_page_url"],"licence":lic,"retrieved_at":m["retrieved_at"],"sha256":m["sha256"]}}]}
    json.dump(spec,open(f"{d}/sketch.json","w"),indent=1,ensure_ascii=False)
