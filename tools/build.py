#!/usr/bin/env python3
"""Build the site from the Google Doc's "Web page (.html, zipped)" export.

    python3 -I tools/build.py "/path/to/export folder"

This OVERWRITES the .html pages. The author's text comes straight from the
export; only the page layout, image placement and navigation are defined here.
macOS only (uses `sips` to resize new screenshots).
"""
import html
import os
import re
import runpy
import subprocess
import sys
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlparse

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TITLE = "HarroweD's EHT Progression Guide"

# Pages in reading order. Each starts at the first heading whose text is given.
PAGES = [
    ("index.html", None),
    ("difficulty-climbing.html", "Difficulty Climbing Strategy"),
    ("torment.html", "Torment 1-3+"),
    ("boosted.html", "Boosted Modes"),
    ("super-boosted.html", "Super Boosted Preparation"),
    ("hunter-building.html", "Hunter Building"),
    ("runes.html", "Runes"),
    ("front-yard.html", "5. Specific Strategies"),
    ("molar.html", "Guild Raid: Molar"),
    ("tools.html", "Additional Tools"),
]

# Anchors already in use, kept so links stay the same.
SLUGS = {
    "Resetting": "reset",
    "Starting The Game": "early",
    "Efficient Farming Technique": "efficient-farming",
}

# Paragraphs the Doc splits mid-sentence that the author has agreed to join.
JOINS = ["making your carry Ultimate is so beneficial."]

# Asked for by the author: the Doc's opening Discord plug comes out, and this note
# goes at the very end of the guide in its place.
DROP = "WE HAVE A DISCORD NOW!"
CLOSING = "The community Discord server still exists, but it hasn’t been active for quite a while."
DISCORD = "https://discord.gg/NWJU8f9DZh"

# Approved by the author: pointers to Discord information that is gone (the bot that
# posted it no longer runs). Each is cut from the one paragraph that holds it.
CUTS = [
    " (check the Discord for current codes)",
    "Every time a new code is released, it is posted in the #coupons channel of my Discord "
    "for everyone, along with the reward, and a direct link (with code already entered) so "
    "you can just type in your user code and claim it.",
    " which are all listed on the Discord,",
    "The Discord shows what level runes drop from which stages, and their potential "
    "attribute ranges. ",
    "the Discord or ",
    " (the stages they drop, and all their bonuses, are listed on the Discord)",
]

# Approved: whole paragraphs that only made sense when the guide was a Google Doc.
GONE = ["STOP ", "For proper viewing, on PC", "For Mobile, please use the Google Docs app"]

# source file: (site file, alt text, max display width in px or None)
IMAGES = {
    "image21.png": ("invites.jpg", "Hunter Invitation tab in the gem shop", None),
    "image2.png": ("crystal.png", "", None),
    "image34.png": ("legendary.jpg", "Legendary hunter buffs", None),
    "image11.png": ("ultimate.jpg", "Ultimate hunter buffs", None),
    "image13.png": ("pets.jpg", "Town pets", None),
    "image20.jpg": ("goldrune.jpg", "Gold rune", None),
    "image42.jpg": ("matrune.jpg", "Material rune", None),
    "image43.png": ("hunting-grounds-button.jpg", "The Place the Hunting Grounds button", None),
    "image5.png": ("zone-signpost.jpg", "Zone signpost showing enemy density", 260),
    "image8.jpg": ("bounties.jpg", "Grand bounties, labelled by what each one is for", None),
    "image25.png": ("gabriels-ring.jpg", "Supreme Gabriel's Ring", None),
    "image36.png": ("set-effects.jpg", "Set Attribute list", None),
    "image31.png": ("place-all-town.jpg", "The Place all Town button, circled", None),
    "image24.png": ("boss-battle-button.jpg", "The Boss Battle button, circled", None),
    "image30.png": ("field-boss-fight.jpg", "Hunters fighting the Field Boss away from its adds", None),
    "image16.jpg": ("legendary-buff-farming.jpg", "Legendary Hunter Buff list", None),
    "image1.jpg": ("ultimate-buff-farming.jpg", "Ultimate Hunter Buff list", None),
    "image39.jpg": ("tax-rate.jpg", "Tax rate table", None),
    "image37.jpg": ("bov-buff.jpg", "Guild BoV buff for placing #21-50", None),
    "image40.jpg": ("hunter-gold.jpg", "A hunter holding 46,808,798,242 gold", 260),
    "image22.jpg": ("enhancement-result.jpg", "Enhancement Result screen", 300),
    "image15.jpg": ("paladin-skills.jpg", "Paladin skills at maximum", None),
    "image19.jpg": ("templar-skill.jpg", "Templar second class skill at Lv.30", None),
    "image23.jpg": ("inquisitor-skill.jpg", "Inquisitor third class skill", None),
    "image38.jpg": ("traits.jpg", "The four reincarnation traits", None),
    "image28.jpg": ("secret-tech.jpg", "Secret tech with six skills mastered", None),
    "image3.jpg": ("mjolnir-shop.jpg", "Mjolnir in the Colosseum shop", 220),
    "image6.jpg": ("atkspd-line.jpg", "Gear line: Increase ATK SPD by 12%", None),
    "image10.jpg": ("atkspd-rune.jpg", "ATK SPD Rune Lv.9", 260),
    "image12.jpg": ("guild-buff.jpg", "Guild Buff list", None),
    "image27.jpg": ("ultimate-atkspd.jpg", "Ultimate ATK SPD skill colour", None),
    "image26.jpg": ("heroic-name.jpg", "A hunter with the Heroic characteristic", 220),
    "image44.jpg": ("stat-sheet-button.jpg", "The i button on a hunter's display", 220),
    "image35.jpg": ("gladiator-stones.jpg", "Gladiator's Growth Stone package", 220),
    "image32.jpg": ("mjolnir-stats.jpg", "Supreme Mjolnir base stats", None),
    "image33.jpg": ("greaves-3of3.jpg", "Supreme Primal Greaves", None),
    "image18.jpg": ("armor-3of3.jpg", "Supreme Primal Armor", None),
    "image29.png": ("growth-chart.jpg", "Chart of which item needs which growth material", None),
    "image14.jpg": ("tank-gloves-240.jpg", "Tank gloves, item level 240", None),
    "image41.jpg": ("tank-gloves-180.jpg", "Tank gloves, item level 180", None),
    "image9.jpg": ("primate-greaves.jpg", "Primal Greaves with Primate damage", None),
    "image17.jpg": ("pvp-greatsword.jpg", "Supreme Primal Greatsword with Demon Lord", None),
    "image4.jpg": ("stat-colour-points.jpg", "Points each stat colour is worth", 140),
    "image7.jpg": ("rank-points.jpg", "Point range for each hunter rank", 140),
}

# The Doc's screenshots are mostly floating, so some are anchored away from the
# text they illustrate. (image, start of the paragraph it belongs after), in order.
PLACE_AFTER = [
    ("image5.png", "It can be set to 1, 2 or 3."),
    ("image8.jpg", "Here are what the individual bounties are for:"),
    ("image25.png", "Once you reach Torment 3, however"),
    ("image36.png", "Once you reach Torment 3, however"),
    ("image31.png", "First, open your hunter menu"),
    ("image24.png", "First, open your hunter menu"),
    ("image16.jpg", "Hunter Quality Buffs"),
    ("image1.jpg", "Hunter Quality Buffs"),
    ("image39.jpg", "Raising Your Tax Rate"),
    ("image40.jpg", "At this point, you are among an elite class"),
    ("image15.jpg", "First, you will want to raise"),
    ("image19.jpg", "Second, if the hunter has reincarnated"),
    ("image23.jpg", "Third is the 3rd Class change"),
    ("image38.jpg", "You get up to 15 Reincarnation Points"),
    ("image3.jpg", "Mjolnir. This is the item"),
    ("image35.jpg", "To reach full potential"),
    ("image32.jpg", "Here’s what the base stats of a Mjolnir"),
    ("image18.jpg", "OR"),
    ("image17.jpg", "Weapon - For your first PVP SS"),
    ("image4.jpg", "First, let's review how to determine"),
    ("image7.jpg", "First, let's review how to determine"),
]

BLOCKS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6"}


class Doc(HTMLParser):
    """Flatten the export into blocks of styled text runs and images."""

    def __init__(self, styles):
        super().__init__()
        self.styles = styles
        self.blocks = []
        self.cur = None
        self.stack = []   # formatting of each open inline element
        self.list = None
        self.in_body = False

    def fmt(self, attrs):
        found = set()
        for name in attrs.get("class", "").split():
            found |= self.styles.get(name, set())
        return found

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "body":
            self.in_body = True
        if not self.in_body:
            return
        if tag in ("ul", "ol"):
            self.list = {"tag": tag, "next": int(a.get("start") or 1)}
        if tag in BLOCKS:
            self.cur = {"tag": tag, "runs": [], "id": a.get("id"),
                        "indent": "indent" in self.fmt(a), "list": None}
            if tag == "li":
                self.cur["list"] = self.list
                self.cur["num"] = self.list["next"]
                self.list["next"] += 1
            self.blocks.append(self.cur)
        elif tag == "br" and self.cur:
            self.cur["runs"].append(("br",))
        elif tag == "img" and self.cur:
            self.cur["runs"].append(("img", a["src"].split("/")[-1]))
        elif tag == "a":
            href = a.get("href")
            if href and "google.com/url" in href:
                href = parse_qs(urlparse(href).query)["q"][0]
            self.stack.append(("a", self.fmt(a), href))
        elif tag == "span":
            self.stack.append(("span", self.fmt(a), None))

    def handle_endtag(self, tag):
        if tag in BLOCKS:
            self.cur = None
            self.stack = []
        elif tag in ("a", "span") and self.stack:
            self.stack.pop()

    def handle_data(self, data):
        if not self.cur:
            return
        fmt, href = set(), None
        for _, f, h in self.stack:
            fmt |= f
            href = h or href
        if href:
            fmt -= {"u", "red"}
        self.cur["runs"].append(
            ("text", data.replace("\xa0", " "), frozenset(fmt), href))


def css_styles(source):
    """Which export classes carry formatting the author chose."""
    css = re.search(r"<style[^>]*>(.*?)</style>", source, re.S).group(1)
    styles = {}
    for name, body in re.findall(r"\.(c\d+)\{([^}]*)\}", css):
        props = dict(p.split(":", 1) for p in body.split(";") if ":" in p)
        found = set()
        if props.get("font-weight") == "700":
            found.add("b")
        if props.get("font-style") == "italic":
            found.add("i")
        if props.get("text-decoration") == "underline":
            found.add("u")
        if props.get("text-decoration") == "line-through":
            found.add("s")
        if props.get("color") in ("#ff0000", "#980000", "#cc0000"):
            found.add("red")
        if props.get("margin-left") in ("36pt", "72pt"):
            found.add("indent")
        styles[name] = found
    return styles


def plain(block):
    return "".join(r[1] for r in block["runs"] if r[0] == "text")


def norm(text):
    return " ".join(text.split())


def slugify(text):
    text = re.sub(r"[’']", "", text.lower())
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def inline(runs, links):
    """Runs -> HTML, merging neighbours that share formatting."""
    merged = []
    for run in runs:
        if (run[0] == "text" and merged and merged[-1][0] == "text"
                and merged[-1][2:] == run[2:]):
            merged[-1] = ("text", merged[-1][1] + run[1]) + run[2:]
        else:
            merged.append(run)
    while merged and merged[0][0] == "br":
        merged.pop(0)
    while merged and (merged[-1][0] == "br"
                      or (merged[-1][0] == "text" and not merged[-1][1].strip())):
        merged.pop()
    out = []
    for run in merged:
        if run[0] == "br":
            out.append("<br>")
        elif run[0] == "img":
            out.append('<img class="icon" src="img/%s" alt="Awakening Crystal icon">'
                       % IMAGES[run[1]][0])
        else:
            _, text, fmt, href = run
            piece = html.escape(text, quote=False)
            for tag in ("b", "i", "u", "s"):
                if tag in fmt and piece.strip():
                    piece = "<%s>%s</%s>" % (tag, piece, tag)
            if "red" in fmt and piece.strip():
                piece = '<span class="red">%s</span>' % piece
            if href:
                if href.startswith("#"):
                    href = links[href[1:]]
                piece = '<a href="%s">%s</a>' % (html.escape(href), piece)
            out.append(piece)
    return "".join(out).strip()


def cut(blocks, phrase):
    """Delete a phrase from the one block containing it, across formatting runs."""
    hits = [b for b in blocks if phrase in plain(b)]
    if len(hits) != 1:
        raise SystemExit("cut %r matched %d" % (phrase, len(hits)))
    start = plain(hits[0]).index(phrase)
    end, seen, runs = start + len(phrase), 0, []
    for run in hits[0]["runs"]:
        if run[0] == "text":
            text = run[1]
            keep = text[:max(0, start - seen)] + text[max(0, end - seen):]
            seen += len(text)
            if not keep:
                continue
            run = ("text", keep) + run[2:]
        runs.append(run)
    hits[0]["runs"] = runs


def items(doc):
    """Blocks -> ordered list of headings, text and figures."""
    blocks = doc.blocks

    for phrase in CUTS:
        cut(blocks, phrase)

    for start in GONE:
        hits = [b for b in blocks if norm(plain(b)).startswith(start)]
        if len(hits) != 1:
            raise SystemExit("paragraph %r matched %d" % (start, len(hits)))
        blocks.remove(hits[0])

    plug = [b for b in blocks if norm(plain(b)).startswith(DROP)]
    if len(plug) != 1:
        raise SystemExit("Discord paragraph: matched %d" % len(plug))
    blocks.remove(plug[0])
    blocks.append({"tag": "p", "id": None, "indent": False, "list": None, "closing": True,
                   "runs": [("text", CLOSING + " ", frozenset(), None), ("br",),
                            ("text", DISCORD, frozenset(), DISCORD)]})

    # Join agreed mid-sentence splits.
    i = 1
    while i < len(blocks):
        if norm(plain(blocks[i])) in JOINS:
            previous = i - 1
            while not norm(plain(blocks[previous])):
                previous -= 1
            tail = blocks.pop(i)
            head = blocks[previous]
            head["runs"] += tail["runs"]
        else:
            i += 1

    moved = {name for name, _ in PLACE_AFTER}
    out = []
    for block in blocks:
        runs = block["runs"]
        # The inline crystal icon floats at the end of its paragraph; put it
        # back in the gap the Doc leaves for it.
        if any(r[:2] == ("img", "image2.png") for r in runs):
            runs = [r for r in runs if r[:2] != ("img", "image2.png")]
            for n, run in enumerate(runs):
                if run[0] == "text" and "With only 4" in run[1]:
                    before, after = run[1].split("With only 4", 1)
                    runs[n:n + 1] = [
                        ("text", before + "With only 4 ") + run[2:],
                        ("img", "image2.png"),
                        ("text", " " + after.lstrip()) + run[2:]]
                    break
            else:
                raise SystemExit("crystal icon: anchor text not found")
        first_text = next((n for n, r in enumerate(runs)
                           if r[0] == "text" and r[1].strip()), None)
        leading, trailing, body = [], [], []
        for n, run in enumerate(runs):
            if run[0] == "img" and run[1] != "image2.png":
                if run[1] in moved:
                    continue
                if first_text is not None and n < first_text:
                    leading.append(run[1])
                else:
                    trailing.append(run[1])
            else:
                body.append(run)
        out += [{"kind": "img", "src": s} for s in leading]
        if norm(plain(block)):
            kind = "heading" if block["tag"][0] == "h" else block["tag"]
            out.append(dict(block, kind=kind, runs=body))
        out += [{"kind": "img", "src": s} for s in trailing]

    last = {}  # where the previous image for each anchor went
    for src, anchor in PLACE_AFTER:
        if anchor not in last:
            hits = [n for n, it in enumerate(out) if it["kind"] != "img" and (
                norm(plain(it)) == anchor if anchor == "OR"
                else norm(plain(it)).startswith(anchor))]
            if len(hits) != 1:
                raise SystemExit("placement anchor %r matched %d" % (anchor, len(hits)))
            target = out[hits[0]]
        else:
            target = last[anchor]
        figure = {"kind": "img", "src": src}
        out.insert(next(n for n, it in enumerate(out) if it is target) + 1, figure)
        last[anchor] = figure
    return out


def size(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path],
                         capture_output=True, text=True, check=True).stdout
    return [int(x) for x in re.findall(r"pixel\w+: (\d+)", out)]


def strip_metadata(path):
    """Drop a JPEG's Exif/XMP blocks, which record when and where-ish it was taken."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:2] != b"\xff\xd8":
        return
    out, i = bytearray(data[:2]), 2
    while data[i] == 0xFF and data[i + 1] != 0xDA:
        length = 2 + int.from_bytes(data[i + 2:i + 4], "big")
        if data[i + 1] not in (0xE1, 0xED):
            out += data[i:i + length]
        i += length
    with open(path, "wb") as f:
        f.write(out + data[i:])


def figure(src, export, sizes):
    name, alt, width = IMAGES[src]
    target = os.path.join(SITE, "img", name)
    if not os.path.exists(target):
        source = os.path.join(export, "images", src)
        cmd = ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82"]
        if size(source)[0] > 720:
            cmd += ["--resampleWidth", "720"]
        subprocess.run(cmd + [source, "--out", target], capture_output=True, check=True)
        strip_metadata(target)
    if name not in sizes:
        sizes[name] = size(target)
    style = ' style="max-width:%dpx"' % width if width else ""
    return ('<figure%s><img src="img/%s" width="%d" height="%d" loading="lazy" alt="%s"></figure>'
            % (style, name, sizes[name][0], sizes[name][1], html.escape(alt)))


def paragraph(item, links):
    text = inline(item["runs"], links)
    # Two side-by-side captions that the Doc separates with a long run of spaces.
    if norm(plain(item)) == "Attack Speed Runes Your Guild Buff":
        text = re.sub(r" {10,}", "<br>", text)
    cls = ' class="indent"' if item["indent"] else ""
    if item.get("closing"):
        cls = ' class="closing"'
    return "<p%s>%s</p>" % (cls, text)


def render(page_items, links, export, sizes):
    """One page's items -> headings and searchable cards."""
    levels = [int(i["tag"][1]) for i in page_items
              if i["kind"] == "heading" and i["tag"] != "h1"]
    shift = 2 - min(levels) if levels else 0

    groups = [{"heading": None, "body": []}]
    for item in page_items:
        if item["kind"] == "heading":
            groups.append({"heading": item, "body": []})
        else:
            groups[-1]["body"].append(item)

    out = []
    for group in groups:
        body, open_list = [], None
        for item in group["body"]:
            if item["kind"] == "li":
                tag = item["list"]["tag"]
                if open_list is not item["list"]:
                    if open_list:
                        body.append("</%s>" % open_list["tag"])
                    start = (' start="%d"' % item["num"]
                             if tag == "ol" and item["num"] != 1 else "")
                    body.append("<%s%s>" % (tag, start))
                    open_list = item["list"]
                body.append("<li>%s</li>" % inline(item["runs"], links))
                continue
            if open_list:
                body.append("</%s>" % open_list["tag"])
                open_list = None
            if item["kind"] == "img":
                body.append(figure(item["src"], export, sizes))
            else:
                body.append(paragraph(item, links))
        if open_list:
            body.append("</%s>" % open_list["tag"])

        heading = ""
        if group["heading"]:
            h = group["heading"]
            level = min(6, int(h["tag"][1]) + shift)
            heading = '<h%d id="%s">%s</h%d>' % (level, h["slug"], inline(
                [("text", norm(plain(h)), frozenset(), None)], links), level)
            if level == 2 or not body:
                out.append(heading)
                heading = ""
        # The two small point charts sit side by side.
        body = "\n".join(body)
        body = re.sub(r'(<figure[^\n]*stat-colour-points[^\n]*)\n(<figure[^\n]*rank-points[^\n]*)',
                      r'<div class="pair">\1\2</div>', body)
        body = [body] if body else []
        if body:
            out.append('<section class="card">%s\n</section>' % "\n".join(
                ([heading] if heading else []) + body))
    return "\n".join(out)


DESCRIPTION = ("HarroweD's strategy guide for Evil Hunter Tycoon, "
               "from resetting to Super Boosted.")

# Each stage takes the colour of a hunter rank, lowest to highest.
STAGES = {"difficulty-climbing.html": "climbing", "torment.html": "torment",
          "boosted.html": "boosted", "super-boosted.html": "super"}

HEAD = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title}</title>
<meta name="description" content="{description}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta name="theme-color" content="#1a1816">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<link href="https://fonts.googleapis.com/css2?family=Jersey+15&family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400;1,700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
<script>try{{var t=localStorage.getItem('eht-theme');if(t)document.documentElement.dataset.theme=t}}catch(e){{}}</script>
</head><body data-stage="{stage}">
<a data-ui class="skip" href="#main">Skip to the text</a>
<header data-ui class="bar">
<button type="button" id="menu" aria-label="Contents" aria-expanded="false" aria-controls="contents"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h10"/></svg></button>
<button type="button" id="where">{short}</button>
<button type="button" id="find" aria-label="Search the guide"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg></button>
<button type="button" id="theme" aria-label="Switch between light and dark"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8"/><path class="fill" d="M12 4a8 8 0 0 1 0 16z"/></svg></button>
<span id="progress"></span>
</header>
<div class="layout">
<nav data-ui id="contents" aria-label="Contents"></nav>
<main id="main">
"""

FOOT = """</main>
</div>
<script src="contents.js"></script>
<script src="guide.js"></script></body></html>
"""

HERO = """<p data-ui class="disclaimer"><b>Disclaimer:</b> this guide was written 3 years ago, so the information and strategy in it may be out of date.</p>
<div data-ui class="hero-actions">
<a class="button primary" href="#stages">Pick your stage</a>
<a class="button" id="resume" href="#" hidden></a>
</div>
"""

MENU = """<div data-ui id="stages">
<h2>Where are you?</h2>
<ol class="path">
<li data-stage="reset"><a href="#reset">Brand new: get a strong start</a></li>
<li data-stage="early"><a href="#early">Early game: just started</a></li>
<li data-stage="climbing"><a href="difficulty-climbing.html">Difficulty climbing: Easy to Nightmare</a></li>
<li data-stage="torment"><a href="torment.html">Torment</a></li>
<li data-stage="boosted"><a href="boosted.html">Boosted</a></li>
<li data-stage="super"><a href="super-boosted.html">Super Boosted</a></li>
</ol>
<h2>Guides</h2>
<nav class="guides"><a href="hunter-building.html">Hunter Building</a><a href="runes.html">Runes</a><a href="front-yard.html">Darkness Front Yard</a><a href="molar.html">Guild Raid: Molar</a><a href="costume-chests.html">Shiny Costume Chests</a><a href="tools.html">Additional Tools</a></nav>
</div>
"""


# Added at the author's request, after the Doc: a reference list, not their writing.
# Adapted from the Evil Hunter Tycoon Wiki (CC BY-SA). Careless and Stingy are swapped
# between groups to match what the official help center says they do. Don't copy from
# ehtmanager.com: it forbids it.
CHARACTERISTICS = [
    ("Positive", [
        ("Charismatic", "+5% to party stats in the Dungeon and Colosseum"),
        ("Energetic", "uses 20% less stamina"),
        ("Fast Runner", "+10% movement speed"),
        ("Gambler", "+5% enchantment success rate"),
        ("Heroic", "+7% ATK SPD, ATK and movement speed"),
        ("Man of Steel", "takes 10% less damage"),
        ("Nimble", "+3% evasion"),
        ("Optimistic", "uses 20% less mood"),
        ("Rich", "finds 20% more gold when hunting"),
        ("Sharp", "+3% crit"),
        ("Skinny", "eats 20% less food"),
        ("Stingy", "sells items for 20% more"),
        ("Strong", "+10% ATK"),
        ("Swift", "+10% ATK SPD"),
    ]),
    ("Negative", [
        ("Baggy Eyes", "uses 20% more stamina"),
        ("Careless", "sells items for 20% less"),
        ("Coward", "runs away after just a few hits"),
        ("Dead Weight", "-5% to party stats in the Dungeon and Colosseum"),
        ("Dull", "-3% crit"),
        ("Fragile", "-10% ATK"),
        ("Laggard", "-10% EXP gain"),
        ("Overweight", "eats 20% more food"),
        ("Pessimistic", "uses 20% more mood"),
        ("Slow", "-10% movement speed"),
        ("Sluggish", "-3% evasion"),
        ("Thickheaded", "-10% ATK SPD"),
    ]),
    ("Neutral", [
        ("Addict", "makes a weird noise when drinking a potion"),
        ("Fearless", "never runs away from battle"),
        ("Internet Troll", "no effect"),
        ("Naughty", "no effect"),
        ("Ordinary", "no effect"),
        ("Rude", "no effect"),
        ("Scared of Hospital", "afraid of the Infirmary, and always leaves hunting with low HP"),
        ("YOLO", "never runs away"),
    ]),
]


def characteristics(body):
    """Put the list at the end of the page, with a link where the author raises it."""
    at = body.find("The last factor is their characteristic")
    if at < 0:
        raise SystemExit("characteristics paragraph not found")
    at = body.index("</p>", at) + len("</p>")
    body = (body[:at] + '\n<p data-ui class="see"><a href="#hunter-characteristics">'
            "See every characteristic and what it does</a></p>" + body[at:])
    # data-added: searchable and in the contents, but not checked against the Doc.
    out = ['<section data-added class="card"><h3 id="hunter-characteristics">Hunter Characteristics</h3>\n'
           "<p>A reference list added after the guide was written, adapted from the "
           '<a href="https://evil-hunter-tycoon.fandom.com/wiki/Hunter_Characteristics">Evil Hunter Tycoon Wiki</a> '
           '(<a href="https://creativecommons.org/licenses/by-sa/3.0/">CC BY-SA</a>).</p>\n</section>']
    for group, rows in CHARACTERISTICS:
        out.append('<section data-added class="card"><h4 id="%s-characteristics">%s</h4>\n<ul>\n%s\n</ul>\n</section>' % (
            group.lower(), group,
            "\n".join("<li><b>%s:</b> %s</li>" % row for row in rows)))
    return body + "\n" + "\n".join(out)


# Added at the author's request, after the Doc: what's in the two Shiny Costume Chests.
# The data is in chests.py. It gets its own page, just before Additional Tools.
CHEST_PAGE, CHEST_TITLE = "costume-chests.html", "Shiny Costume Chests"
# Where the author mentions Shiny Chests; a link to the lists goes after each.
CHEST_MENTIONS = {"super-boosted.html": "Crank those Shiny Chests",
                  "molar.html": "reaching that next Shiny Chest"}


def chest_page():
    chests = runpy.run_path(os.path.join(SITE, "tools", "chests.py"))["CHESTS"]
    out = ['<h2 data-added id="shiny-costume-chests">%s</h2>' % CHEST_TITLE,
           '<section data-added class="card"><p>A reference list added after the guide was written, '
           "from version 1.419 of the game. "
           "Each line gives the drop rate, what a hunter gets from wearing the costume, "
           "and the collection bonus.</p>\n</section>"]
    for letter, groups in chests:
        out.append('<h3 data-added id="chest-%s">Chest %s</h3>' % (letter.lower(), letter))
        for group, rows in groups:
            items = []
            for name, rate, only, wearing, collection in rows:
                who = ", %s only" % only if only else ""
                bonus = ". Collection: %s" % collection if collection else ""
                items.append('<li><img src="img/chest/%s.png" width="24" height="24" loading="lazy" alt="">'
                             "<span><b>%s</b> (%g%%%s): %s%s</span></li>" % (
                                 slugify(name), html.escape(name, quote=False), rate, who, wearing, bonus))
            out.append('<section data-added class="card"><h4 id="chest-%s-%s">Chest %s: %s</h4>\n<ul class="items">\n%s\n</ul>\n</section>' % (
                letter.lower(), slugify(group), letter, group, "\n".join(items)))
    return "\n".join(out)


def chest_link(body, phrase):
    at = body.find(phrase)
    if at < 0:
        raise SystemExit("chest mention not found: %s" % phrase)
    ends = [(body.find(tag, at), tag) for tag in ("</p>", "</li>")]
    end, tag = min(e for e in ends if e[0] >= 0)
    see = '<a href="%s">See what is in the Shiny Costume Chests</a>' % CHEST_PAGE
    if tag == "</p>":
        end += len(tag)
        see = '\n<p data-ui class="see">%s</p>' % see
    else:
        see = '<span data-ui class="see"><br>%s</span>' % see
    return body[:end] + see + body[end:]


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    export = sys.argv[1]
    name = next(f for f in os.listdir(export) if f.endswith(".html"))
    with open(os.path.join(export, name), encoding="utf-8") as f:
        source = f.read()
    doc = Doc(css_styles(source))
    doc.feed(source)
    content = items(doc)

    # Split into pages and give every heading an address.
    pages = [[] for _ in PAGES]
    links, used, page = {}, set(), 0
    for item in content:
        if item["kind"] == "heading":
            text = norm(plain(item))
            if page + 1 < len(PAGES) and text == PAGES[page + 1][1]:
                page += 1
            if item["tag"] != "h1":
                slug = SLUGS.get(text, slugify(text))
                while slug in used:
                    slug += "-2"
                used.add(slug)
                item["slug"] = slug
                if item["id"]:
                    links[item["id"]] = PAGES[page][0] + "#" + slug
        pages[page].append(item)
    if page != len(PAGES) - 1:
        raise SystemExit("page break heading not found: %s" % PAGES[page + 1][1])

    sizes = {}
    titles = [TITLE] + [next(norm(plain(i)) for i in p if i["kind"] == "heading")
                        for p in pages[1:]]
    order = [filename for filename, _ in PAGES]
    names = dict(zip(order, titles))
    content_of = dict(zip(order, pages))
    order.insert(order.index("tools.html"), CHEST_PAGE)
    names[CHEST_PAGE] = CHEST_TITLE
    for n, filename in enumerate(order):
        here = content_of.get(filename)
        if filename == CHEST_PAGE:
            top = '<p data-ui class="home"><a href="index.html">%s</a></p>\n' % TITLE
            body = chest_page()
            page_title, short = "%s · %s" % (CHEST_TITLE, TITLE), CHEST_TITLE
        elif n == 0:
            title_item, rest = here[0], here[1:]
            first = next(k for k, i in enumerate(rest) if i["kind"] == "heading")
            top = ('<img data-ui class="mark" src="icon.svg" alt="" width="56" height="56">\n'
                   "<h1>%s</h1>\n" % html.escape(norm(plain(title_item)), quote=False))
            top += HERO + render(rest[:first], links, export, sizes) + "\n" + MENU
            body = render(rest[first:], links, export, sizes)
            page_title, short = TITLE, "Home"
        else:
            top = '<p data-ui class="home"><a href="index.html">%s</a></p>\n' % TITLE
            body = render(here, links, export, sizes)
            if filename == "hunter-building.html":
                body = characteristics(body)
            if filename in CHEST_MENTIONS:
                body = chest_link(body, CHEST_MENTIONS[filename])
            page_title, short = "%s · %s" % (names[filename], TITLE), names[filename]

        pager = []
        if n > 0:
            pager.append('<a class="prev" href="%s"><small>Previous</small>%s</a>' % (
                order[n - 1], "Start" if n == 1 else html.escape(names[order[n - 1]])))
        if n + 1 < len(order):
            pager.append('<a class="next" href="%s"><small>Next</small>%s</a>' % (
                order[n + 1], html.escape(names[order[n + 1]])))
        head = HEAD.format(title=html.escape(page_title), description=html.escape(DESCRIPTION),
                           stage=STAGES.get(filename, "home" if n == 0 else "guide"),
                           short=html.escape(short))
        out = (head + top + body
               + '\n<nav data-ui class="pager">%s</nav>\n' % "".join(pager) + FOOT)
        # Links to a section of the same page stay on the page.
        out = out.replace('href="%s#' % filename, 'href="#')
        with open(os.path.join(SITE, filename), "w", encoding="utf-8") as f:
            f.write(out)
        print(filename, len(out))
    runpy.run_path(os.path.join(SITE, "tools", "search_index.py"))["write"]()


if __name__ == "__main__":
    main()
