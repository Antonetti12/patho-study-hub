#!/usr/bin/env python3
"""Pick the best candidate per slug (heuristic) -> selection.json; apply overrides.json (slug -> file title or null)."""
import json, re, collections
GENERIC = set("diagram photo type types disease syndrome and of the in x ray xray chest anatomy".split())
BADT = re.compile(r"\b(map|poster|flag|logo|stamp|portrait|book|page|IA|pdf|cover|screenshot|graph|chart of|table|signature|statue|painting|engraving|lithograph|plate|fig\b)\b|\.pdf|\(IA |Wellcome|1[5-8]\d\d", re.I)
GOOD = re.compile(r"openstax|blausen|cdc|niaid|nci|nih|phil|public health image|national cancer|wikiversity|servier|wikimedia commons|medical gallery", re.I)
sel_prev = {}
def score(q, c, used):
    toks = [t.lower() for t in re.findall(r"[A-Za-z0-9ée']+", q) if t.lower() not in GENERIC and len(t) > 2]
    title = c["title"].lower(); body = (c["obj"] + " " + c["desc"] + " " + c["cats"]).lower()
    s = sum(3 for t in toks if t in title) + sum(1 for t in toks if t in body)
    if BADT.search(c["title"]): s -= 6
    if GOOD.search(c["credit"] + c["author"] + c["cats"] + c["desc"]): s += 1.5
    if c["w"] and c["w"] >= 700: s += 1
    ar = (c["w"] or 1) / (c["h"] or 1)
    if ar > 2.6 or ar < 0.4: s -= 3
    if c["title"] in used: s -= 2
    if "wp_idx" in c: s += (6 if c["wp_idx"] == 0 else 4 if c["wp_idx"] == 1 else 3 - 0.2 * c["wp_idx"])
    return s - 0.05 * (c.get("rank") or 0)
WPT = dict(l.rstrip("\n").split("\t") for l in open("wp_all.tsv"))
def main():
    cand = json.load(open("candidates.json")); ov = json.load(open("overrides.json")) if __import__("os").path.exists("overrides.json") else {}
    used = collections.Counter(); sel = {}
    for line in open("queries.tsv"):
        slug, q = line.rstrip("\n").split("\t")
        cs = list(cand.get(q) or [])
        if slug in WPT:
            for i, c in enumerate(cand.get("WP:" + WPT[slug]) or []): cs.append(dict(c, wp_idx=i))
        if slug in ov:
            if ov[slug] is None: sel[slug] = None; continue
            c = next((x for cc in cand.values() for x in cc if x["title"] == ov[slug]), None)
            if c: sel[slug] = c; used[c["title"]] += 1; continue
        if not cs: sel[slug] = None; continue
        best = max(cs, key=lambda c: score(q, c, used))
        sc = score(q, best, used)
        sel[slug] = dict(best, score=sc) if sc >= 1.5 else None
        if sel[slug]: used[best["title"]] += 1
    json.dump(sel, open("selection.json", "w"), indent=1)
    print(sum(1 for v in sel.values() if v), "of", len(sel), "selected")
main()
