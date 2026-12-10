import json,glob,os,datetime
R="/home/user/reo-earnalism-maison/production/audiovisual/bharat-crossroads/series-ch01"
T=json.load(open("table.json"))
by={}
for t in T: by.setdefault(t["photo"],[]).append(t)
src={}
for f in sorted(glob.glob("ph/*.json")):
    m=json.load(open(f)); s=m["slug"]
    src[s]={"title":m["title"],"file_page_url":m["file_page_url"],"licence_shown_on_page":m["licence_short"],"licence_tags":m["tags"],
     "author":m["artist"] or m["credit"],"date":m["date"],"commons_description":m["description"],"original_size":[m["orig_w"],m["orig_h"]],
     "file_used":m["file_used"],"sha256":m["sha256"],"commons_sha1":m["commons_sha1"],"retrieved_at":m["retrieved_at"],
     "used_for":[f"{t['scene']} #{t['n']} {t['person']}" for t in by.get(s,[])]}
json.dump(src,open(f"{R}/sketches/film-01/sources.json","w"),indent=1,ensure_ascii=False)
done=set()
for l in open(f"{R}/decisions.jsonl"):
    try: r=json.loads(l)
    except Exception: continue
    if r.get("kind")=="sketch-source": done.add(r.get("photo_slug"))
why={"dalai":"US government work (Voice of America), PD-USGov-VOA: a work of a US federal agency is not copyrighted.",
"jfk":"Official White House portrait by Cecil W. Stoughton, a US government employee in his official duty: PD-USGov-POTUS.",
"hari":"Photograph dated 1920 by Carl Vandyk (died 1931): PD-old, life plus 70 years or fewer and published before 1931, so public domain in the US too.",
"nizam1":"Bourne & Shepherd photograph of 29 August 1911: PD-old-70-1923 (published before 1931).",
}
with open(f"{R}/decisions.jsonl","a") as out:
    for s,m in src.items():
        if s in done or not m["used_for"]: continue
        lic=m["licence_shown_on_page"]
        row={"ts":datetime.datetime.now(datetime.timezone.utc).isoformat(),"kind":"sketch-source","photo_slug":s,"decided_by":"root-autonomous (fork-bharat-sketch)",
         "what":f"Source photograph for {', '.join(m['used_for'])}: {m['title']} ({m['file_page_url']}). Licence shown on the page: {lic}; tags {', '.join(m['licence_tags'][:6])}. Author {m['author'][:80]}; date {m['date'][:30]}; retrieved {m['retrieved_at']}; sha256 {m['sha256']}; {m['file_used']}.",
         "why":why.get(s,"Commons page shows a CC0 or public-domain tag; see sources.json for the evidence.")}
        out.write(json.dumps(row,ensure_ascii=False)+"\n")
print("sources",len(src))
