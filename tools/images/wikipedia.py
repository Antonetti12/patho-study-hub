#!/usr/bin/env python3
"""Candidates from English-Wikipedia article images (Commons-hosted only). Reads wp_all.tsv, merges into candidates.json under key 'WP:<title>'."""
import json, re, time, urllib.parse, urllib.request
import search
SKIP = re.compile(r"icon|logo|symbol|commons-|question|wiki|crystal|oojs|ambox|edit-|flag|text_document|portal|padlock|gnome|nuvola|lock-|stub|Merge|Decrease|Increase|Steady|Pictogram|Red_Pencil|Disambig|Searchtool|Speaker|Ambox|Nuvola|P_vip|Cscr|Blue_book|Stethoscope|Fairytale|Mergefrom|\.ogg|\.ogv|\.webm|\.tif", re.I)
def wp(params):
    url = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(dict(params, format="json", formatversion="2"))
    for i in range(5):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": search.UA}), timeout=40))
            if "error" not in d: return d
        except Exception: pass
        time.sleep(3 + 4 * i)
    return None
def files_for(title):
    d = wp(dict(action="query", titles=title, redirects=1, prop="pageimages|images", piprop="name", imlimit=60))
    if not d: return None
    out = []
    for p in d["query"]["pages"]:
        if p.get("pageimage"): out.append("File:" + p["pageimage"].replace("_", " "))
        for im in p.get("images", []):
            t = im["title"]
            if not SKIP.search(t) and t not in out and re.search(r"\.(jpe?g|png|svg|gif)$", t, re.I): out.append(t)
    return out[:25]
if __name__ == "__main__":
    cache = json.load(open("candidates.json"))
    for line in open("wp_all.tsv"):
        slug, t = line.rstrip("\n").split("\t"); key = "WP:" + t
        if cache.get(key): continue
        fs = files_for(t)
        if fs is None: print("fail", t); continue
        search.meta_for(fs)
        cache[key] = [search.META[f] for f in fs if search.META.get(f)]
        # keep lead image first
        print(t, len(fs), "->", len(cache[key]), flush=True)
        json.dump(cache, open("candidates.json", "w"))
