#!/usr/bin/env python3
"""Search Wikimedia Commons for each query in queries.tsv; keep only openly licensed candidates; cache to candidates.json."""
import json, re, sys, time, html, urllib.parse, urllib.request
UA = "PathoStudyHub-ImageCredits/1.0 (study site; contact via GitHub Antonetti12/patho-study-hub)"
API = "https://commons.wikimedia.org/w/api.php"
OK = [r"^CC0", r"^Public domain", r"^PD\b", r"^CC BY(-SA)? [1-4]\.\d", r"^CC BY(-SA)? \d\.\d", r"^Attribution", r"^No restrictions"]
BAD = re.compile(r"\bNC\b|-NC|\bND\b|-ND|non-?commercial|no derivat|fair use|GFDL only|unknown", re.I)
def api(params, tries=6):
    params = dict(params, format="json", formatversion="2")
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40))
            if "error" in d: raise RuntimeError(d["error"].get("code"))
            return d
        except Exception as e:
            time.sleep(3 + 5 * i)
    return None
def strip(s): return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()
def license_ok(m):
    lic = strip(m.get("LicenseShortName", {}).get("value", ""))
    if not lic or BAD.search(lic): return None
    if m.get("NonFree", {}).get("value", "").lower() == "true": return None
    return lic if any(re.search(p, lic) for p in OK) else None
META = {}
def meta_for(titles):
    need = [t for t in titles if t not in META]
    for i in range(0, len(need), 40):
        chunk = need[i:i+40]
        d = api(dict(action="query", titles="|".join(chunk), prop="imageinfo", iiprop="url|size|mime|extmetadata", iiurlwidth=800))
        if d is None: continue
        for p in d.get("query", {}).get("pages", []):
            ii = (p.get("imageinfo") or [None])[0]
            META[p["title"]] = None
            if not ii or ii.get("mime") not in ("image/jpeg", "image/png", "image/svg+xml", "image/gif", "image/webp"): continue
            m = ii.get("extmetadata", {}); lic = license_ok(m)
            if not lic: continue
            if ii.get("width", 0) < 350 and ii.get("mime") != "image/svg+xml": continue
            META[p["title"]] = dict(title=p["title"], license=lic,
                license_url=strip(m.get("LicenseUrl", {}).get("value", "")),
                author=strip(m.get("Artist", {}).get("value", "")) or strip(m.get("Credit", {}).get("value", "")),
                obj=strip(m.get("ObjectName", {}).get("value", "")),
                desc=strip(m.get("ImageDescription", {}).get("value", ""))[:300],
                credit=strip(m.get("Credit", {}).get("value", ""))[:200],
                cats=strip(m.get("Categories", {}).get("value", ""))[:300],
                page=ii.get("descriptionurl"), thumb=ii.get("thumburl"), url=ii.get("url"), w=ii.get("width"), h=ii.get("height"),
                mime=ii.get("mime"), size=ii.get("size"))
def titles_for(q, n=40):
    d = api(dict(action="query", list="search", srsearch=q, srnamespace=6, srlimit=n, srprop=""))
    if d is None: return None
    return [r["title"] for r in d.get("query", {}).get("search", [])]
def search_multi(q):
    toks = q.split(); seen = []
    while toks:
        qq = " ".join(toks)
        for ft in ("bitmap", "drawing"):
            t = titles_for(qq + " filetype:" + ft)
            if t is None: return None
            seen += [x for x in t if x not in seen]
        meta_for(seen)
        good = [META[t] for t in seen if META.get(t)]
        if len(good) >= 4 or len(toks) <= 1: return good
        toks = toks[:-1]
    return []
if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    qs = {}
    for line in open("queries.tsv"):
        s_, q = line.rstrip("\n").split("\t"); qs.setdefault(q, []).append(s_)
    try: cache = json.load(open("candidates.json"))
    except Exception: cache = {}
    todo = [q for q in qs if not cache.get(q)]
    with ThreadPoolExecutor(2) as ex:
        for q, r in zip(todo, ex.map(search_multi, todo)):
            if r is None: continue
            cache[q] = r
            json.dump(cache, open("candidates.json", "w"))
    json.dump(cache, open("candidates.json", "w"))
    print(len(cache), sum(1 for v in cache.values() if not v), "queries empty")
