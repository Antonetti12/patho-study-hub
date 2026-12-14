"""Shared helpers: load data/image_credits.json and render a credited <figure> (used by the concept-map, quiz-review and guide builders)."""
import json, html
from pathlib import Path
SITE = Path(__file__).resolve().parents[2]
DATA = SITE / "data" / "image_credits.json"
def load():
    return json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"images": {}, "maps": {}}
def credit_line(c):
    """'Image: "Title" by Author, LICENSE (linked), via Wikimedia Commons (linked).' plus a modification note."""
    a = html.escape(c["author"]); t = html.escape(c["title"])
    return (f'Image: “{t}” by {a}, <a href="{html.escape(c["license_url"])}" target="_blank" rel="noopener">{html.escape(c["license"])}</a>, '
            f'via <a href="{html.escape(c["source_url"])}" target="_blank" rel="noopener">Wikimedia Commons</a>. '
            f'<span class="fig-mod">{html.escape(c["modifications"])}</span>')
def figure_html(c, rel, cls="cm-fig", alt="", toggle_label="Show clinical photo"):
    """rel = path prefix from the page to the site root ('../')."""
    if not c: return ""
    img = f'<img src="{rel}{c["file"]}" alt="{html.escape(alt or c["title"])}" width="{c["w"]}" height="{c["h"]}" loading="lazy" decoding="async">'
    cap = f'<figcaption>{credit_line(c)} <a class="fig-all" href="{rel}credits/index.html">All image credits</a></figcaption>'
    fig = f'<figure class="{cls}">{img}{cap}</figure>'
    if c.get("sensitive"):
        return (f'<details class="{cls}-toggle"><summary>{toggle_label}</summary>{fig}</details>')
    return fig

def compact(c):
    """Short keys for embedding in quiz JSON: f=file t=title a=author l=license lu=license url s=source url m=modifications w,h."""
    return dict(f=c["file"], t=c["title"], a=c["author"], l=c["license"], lu=c["license_url"], s=c["source_url"], m=c["modifications"], w=c["w"], h=c["h"])
