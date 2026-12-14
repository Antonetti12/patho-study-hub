#!/usr/bin/env python3
"""Download 800px thumbs for selection.json to raw/ and build labelled contact sheets in sheets/."""
import json, os, sys, urllib.request, hashlib, time, re
from PIL import Image, ImageDraw, ImageFont
os.makedirs("raw", exist_ok=True); os.makedirs("sheets", exist_ok=True)
UA = "PathoStudyHub-ImageCredits/1.0 (study site; contact via GitHub Antonetti12/patho-study-hub)"
def rawpath(c): return "raw/" + hashlib.md5(c["title"].encode()).hexdigest()[:12] + ".img"
def fetch(c):
    p = rawpath(c)
    if os.path.exists(p): return p
    for i in range(6):
        try:
            data = urllib.request.urlopen(urllib.request.Request(c["thumb"] or c["url"], headers={"User-Agent": UA}), timeout=60).read()
            open(p, "wb").write(data); time.sleep(0.3); return p
        except Exception as e:
            time.sleep(3 + 4 * i)
    return None
if __name__ == "__main__":
    sel = json.load(open("selection.json")); only = sys.argv[1:] 
    items = [(s, c) for s, c in sel.items() if c and (not only or s in only)]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex: list(ex.map(lambda sc: fetch(sc[1]), items))
    font = ImageFont.load_default()
    W, H, cols, rows = 300, 250, 6, 5
    for k in range(0, len(items), cols * rows):
        sheet = Image.new("RGB", (cols * W, rows * H), "white"); d = ImageDraw.Draw(sheet)
        for j, (s, c) in enumerate(items[k:k + cols * rows]):
            x, y = (j % cols) * W, (j // cols) * H
            try:
                im = Image.open(rawpath(c)).convert("RGBA"); bg = Image.new("RGBA", im.size, "white"); bg.alpha_composite(im); im = bg.convert("RGB"); im.thumbnail((W - 6, H - 52)); sheet.paste(im, (x + 3, y + 3))
            except Exception as e: d.text((x + 5, y + 5), "ERR " + str(e)[:30], fill="red")
            d.text((x + 3, y + H - 48), s[:48], fill="blue"); d.text((x + 3, y + H - 36), c["title"][5:60], fill="black"); d.text((x + 3, y + H - 24), c["title"][60:110], fill="black"); d.text((x + 3, y + H - 12), (c["license"] + " | " + c["author"][:28]), fill="gray")
        sheet.save(f"sheets/sheet{k // (cols * rows) + 1:02d}.png")
    print(len(items), "items")
