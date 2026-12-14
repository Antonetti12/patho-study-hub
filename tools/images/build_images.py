#!/usr/bin/env python3
"""selection.json (slug -> Commons candidate) -> /workspace/patho_site/images/*.jpg (<=800px, <=150KB) + data/image_credits.json (maps section).
Existing 'guides' / 'questions' sections of image_credits.json are preserved. Re-runnable."""
import json, re, os, hashlib, io, html
from pathlib import Path
from PIL import Image
import sheets as H
SITE = Path("/workspace/patho_site"); IMG = SITE / "images"; DATA = SITE / "data" / "image_credits.json"
SENSITIVE = set("""ch08-acute-necrotizing-fasciitis ch08-squamous-cell-carcinoma-scc ch08-malignant-melanoma ch08-kaposi-sarcoma ch09-fracture-complications-compartment-syndrome-fat
ch25-decubitus-pressure-ulcers ch12-peripheral-vascular-disease-iliac-femoral-athero ch11-elephantiasis-filariasis ch17-malnutrition ch13-pneumoconioses-silicosis-asbestosis-coal-worker
ch13-cor-pulmonale-copd-right-heart-failure ch13-emphysema ch17-cirrhosis-portal-hypertension ch17-hepatocellular-carcinoma-liver-cancer ch12-rheumatic-fever-rheumatic-heart-disease
ch12-infective-endocarditis-subacute-acute ch18-adult-polycystic-kidney-disease ch18-acute-renal-failure-arf-aki ch18-chronic-renal-failure-crf-uremia ch26-stress-induced-acute-renal-failure
ch16-pheochromocytoma ch16-goiter-endemic-goitrogen-toxic ch09-infectious-septic-arthritis ch08-cellulitis-erysipelas ch08-leprosy-hansen-disease ch07-anaphylaxis-anaphylactic-shock
ch08-basal-cell-carcinoma-bcc ch20-skin-cancer-basal-cell-carcinoma-malignant-melan ch06-candidiasis-thrush-vaginitis ch05-scar-complications-contractures-adhesions-stenos ch08-pemphigus ch14-poliomyelitis-post-polio-syndrome
ch14-brain-abscess ch17-jaundice-physiologic-newborn-post-hepatic-obstru ch15-trachoma ch09-gout-gouty-arthritis ch08-furuncles-boils-and-carbuncles ch08-impetigo""".split())
def clean_author(a):
    a = html.unescape(re.sub(r"<[^>]+>", " ", a or "")); a = re.sub(r"\s+", " ", a).strip()
    for pat in ("Unknown authorUnknown author", "Unknown author Unknown author"): a = a.replace(pat, "Unknown author")
    a = re.sub(r"^(Photo credit|Credit|Source):?\s*", "", a, flags=re.I)
    a = re.sub(r"\S+@\S+", "", a).strip(" ,;")
    a = re.sub(r"\s*\(Original text:.*?\)", "", a)
    m = re.match(r"The original uploader was (.+?) at (?:the )?[A-Za-z ]*Wikipedia\.?", a)
    if m: a = m.group(1).strip()
    return (a[:110].rsplit(" ", 1)[0] + "…") if len(a) > 112 else a
LICURL = {"CC0": "https://creativecommons.org/publicdomain/zero/1.0/"}
def lic_url(c):
    if c["license_url"]: return c["license_url"].replace("http://", "https://")
    l = c["license"]
    if l == "CC0": return LICURL["CC0"]
    m = re.match(r"CC (BY(?:-SA)?) (\d\.\d)$", l)
    if m: return f"https://creativecommons.org/licenses/{m.group(1).lower()}/{m.group(2)}/"
    return c["page"]  # public domain: the file page documents the PD status
def make_id(title, used):
    s = re.sub(r"\.[A-Za-z]+$", "", title[5:]); s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:48].strip("-") or "img"
    i = s
    if used.get(i, title) != title: i = s + "-" + hashlib.md5(title.encode()).hexdigest()[:4]
    used[i] = title; return i
def save_jpg(src, dst, maxw=800):
    im = Image.open(src)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg
    im = im.convert("RGB")
    if im.width > maxw: im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)
    if im.height > 900: im = im.resize((round(im.width * 900 / im.height), 900), Image.LANCZOS)
    q = 84
    while True:
        buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
        if buf.tell() <= 150_000: break
        q -= 6
        if q < 52: im = im.resize((round(im.width * .85), round(im.height * .85)), Image.LANCZOS); q = 80
    dst.write_bytes(buf.getvalue()); return im.size, buf.tell()
def main():
    sel = json.load(open("selection.json")); IMG.mkdir(exist_ok=True)
    data = json.load(open(DATA)) if DATA.exists() else {}
    images = data.get("images", {}); maps = {}; used = {}; drop = []
    for i, c in images.items(): used[i] = c["commons_title"]
    for slug, c in sel.items():
        if not c: continue
        author = clean_author(c["author"]) or clean_author(c["credit"])
        if not author and c["license"] != "Public domain": drop.append((slug, c["title"], "no author")); continue
        iid = make_id(c["title"], used)
        if iid not in images:
            raw = H.fetch(c)
            if not raw: drop.append((slug, c["title"], "download failed")); continue
            (w, h), size = save_jpg(raw, IMG / f"{iid}.jpg")
            mods = "Resized and compressed to JPEG" + ("; rendered from SVG" if c["mime"] == "image/svg+xml" else "") + ("; first frame of animated GIF" if c["mime"] == "image/gif" else "")
            images[iid] = dict(file=f"images/{iid}.jpg", commons_title=c["title"], title=re.sub(r"\.[A-Za-z]+$", "", c["title"][5:]).replace("_", " "),
                author=author or "Unknown author", license=c["license"], license_url=lic_url(c), source_url=c["page"], original_url=c["url"],
                modifications=mods + ".", w=w, h=h, bytes=size, sensitive=False)
        maps[slug] = iid
        if slug in SENSITIVE: images[iid]["sensitive"] = True
    data["images"] = images; data["maps"] = maps
    DATA.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    print(len(maps), "maps ->", len(images), "images;", "dropped:", drop)
    big = [i for i, c in images.items() if c["bytes"] > 150_000]; print("over 150KB:", big)
main()
