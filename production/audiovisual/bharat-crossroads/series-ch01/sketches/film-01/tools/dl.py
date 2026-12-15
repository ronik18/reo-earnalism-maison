import sys,json,time,hashlib,urllib.request,urllib.parse,urllib.error,datetime,re,os
H={"User-Agent":"maison-sketch-research/1.0 (editorial book films; public-domain source photos only)"}
LIST0=[("dalai","File:The 14th Dalai Lama with Lillard Hill in 1959.jpg"),
("jfk","File:John F. Kennedy, White House color photo portrait.jpg"),
("hari","File:Sir Hari Singh Bahadur, Maharaja of Jammu and Kashmir, 1920.jpg"),
("ayub","File:Ayub Khan (ex-president Pakistan), Bestanddeelnr 925-3208.jpg"),
("n_b2","File:Nehru in the Netherlands, 1957.jpg"),
("n_a1","File:Photograph of Prime Minister Jawaharlal Nehru of India with Secretary of State Dean Acheson. - NARA - 200157.jpg"),
("n_a2","File:Photograph of President Truman shaking hands with the Prime Minister of India, Jawaharlal Nehru, upon Nehru's arrival... - NARA - 200153.jpg"),
("n_a3","File:Photograph of Prime Minister Jawaharlal Nehru of India, with his sister and daughter, standing outside George... - NARA - 200155.jpg"),
("n_b1","File:Premier Nehroe van India in ons land. Persconferentie Rolzaal Den Haag, Bestanddeelnr 908-7578.jpg"),
("n_b3","File:Nehru in the Netherlands 1957, Bestanddeelnr 908-7533.jpg"),
("n_d1","File:President John F. Kennedy Meets with Prime Minister of India Jawaharlal Nehru (1).jpg"),
("n_d2","File:President John F. Kennedy Meets with Prime Minister of India Jawaharlal Nehru (2).jpg"),
("n_d3","File:President John F. Kennedy Meets with Prime Minister of India Jawaharlal Nehru (3).jpg"),
("nizam1","File:Usman Ali Khan.jpg"),("nizam2","File:Asaf Jah VII - November 10 1915.jpg")]
ORDER=["dalai","jfk","hari","nizam1","n_b2","ayub","n_d1","n_d2","n_d3","n_a1","n_a2","n_a3","n_b1","n_b3","nizam2"]
LIST=sorted(LIST0,key=lambda x:ORDER.index(x[0]))
import hashlib as _h
def thumb(url,w):
    fn=url.rsplit("/",1)[1]; h=_h.md5(urllib.parse.unquote(fn).encode()).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{fn}/{w}px-{fn}"
def get(u,binary=False):
    for _ in range(40):
        try:
            d=urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=90).read();time.sleep(8);return d if binary else json.loads(d)
        except urllib.error.HTTPError as e:
            w=int(e.headers.get("Retry-After") or 10)+10;print("  429/err",e.code,"wait",w,flush=True);time.sleep(w)
    raise SystemExit("gave up: "+u)
for slug,title in LIST:
    if os.path.exists(f"ph/{slug}.json"): continue
    p={"action":"query","format":"json","titles":title,"prop":"imageinfo|templates","tllimit":80,"iiprop":"url|size|sha1|extmetadata|timestamp"}
    r=get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(p))
    pg=list(r["query"]["pages"].values())[0]
    if "imageinfo" not in pg: print(slug,"MISSING",title,flush=True);continue
    ii=pg["imageinfo"][0]; m=ii["extmetadata"]
    val=lambda k:re.sub(r"<[^>]+>","",(m.get(k,{}).get("value","") or "")).strip()
    if ii["size"]>14_000_000: print(slug,"too big",ii["size"],flush=True);continue
    use=ii["url"]; thumbed=False
    if thumbed: use=thumb(ii["url"],1920)
    b=get(use,True); open(f"ph/{slug}.jpg","wb").write(b)
    meta={"slug":slug,"title":pg["title"],"file_page_url":"https://commons.wikimedia.org/wiki/"+pg["title"].replace(" ","_"),
     "licence_short":val("LicenseShortName"),"usage_terms":val("UsageTerms"),"artist":val("Artist"),"credit":val("Credit"),"date":val("DateTimeOriginal"),
     "description":val("ImageDescription")[:240],"orig_w":ii["width"],"orig_h":ii["height"],"commons_sha1":ii["sha1"],"orig_url":ii["url"],
     "file_used":("Commons 1920px rendition of the original" if thumbed else "original file as downloaded"),"file_used_url":use,"sha256":hashlib.sha256(b).hexdigest(),"sha1_local":hashlib.sha1(b).hexdigest(),
     "retrieved_at":datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
     "tags":[t["title"].replace("Template:","") for t in pg.get("templates",[]) if re.search(r"PD|CC|cc-|URAA|public|license",t["title"],re.I)]}
    json.dump(meta,open(f"ph/{slug}.json","w"),indent=1)
    print("OK",slug,meta["licence_short"],"|",meta["date"][:25],"|",meta["artist"][:40],"|",meta["tags"][:6],"|",len(b),"sha1match",meta["sha1_local"]==meta["commons_sha1"],meta["file_used"],flush=True)
print("DONE",flush=True)
