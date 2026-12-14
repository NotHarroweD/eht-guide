#!/usr/bin/env python3
"""Check that the site still says exactly what the Google Doc says.

    python3 -I tools/check.py                              compare with tools/source.txt
    python3 -I tools/check.py --update "/path/to/export"   refresh source.txt from a new export

Every paragraph, heading and list item must appear once, unchanged and in the
Doc's order. Anything on a page that isn't the author's text is marked data-ui.
Sections added since the Doc are marked data-added.
Only spacing is ignored. Deliberately separate from build.py, so a converter
mistake can't hide itself.
"""
import difflib
import os
import re
import runpy
import sys
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlparse

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT = os.path.join(SITE, "tools", "source.txt")
PAGES = ["index.html", "difficulty-climbing.html", "torment.html", "boosted.html",
         "super-boosted.html", "hunter-building.html", "runes.html",
         "front-yard.html", "molar.html", "costume-chests.html", "tools.html"]

# Approved changes: (first paragraph, second paragraph) that are joined on the site.
JOINS = [("The way", "making your carry Ultimate is so beneficial.")]

# Approved: this paragraph is taken out, and the note is added at the very end.
DROPPED = "WE HAVE A DISCORD NOW!"
ADDED = ("The community Discord server still exists, but it hasn’t been active for "
         "quite a while. https://discord.gg/NWJU8f9DZh")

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

BLOCKS = {"p", "li", "h1", "h2", "h3", "h4", "h5", "h6"}
VOID = {"img", "br", "meta", "link", "input", "hr"}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks, self.links, self.images = [], [], []
        self.open = None     # text of the block being read
        self.ui = []         # open tags inside a data-ui subtree
        self.in_body = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "body":
            self.in_body = True
        if self.ui or "data-ui" in a or "data-added" in a:
            if tag not in VOID:
                self.ui.append(tag)
            return
        if not self.in_body:
            return
        if tag in BLOCKS:
            self.open = []
        elif tag == "br" and self.open is not None:
            self.open.append(" ")
        elif tag == "img":
            self.images.append(a.get("src", ""))
        elif tag == "a" and a.get("href", "").startswith("http"):
            href = a["href"]
            if "google.com/url" in href:
                href = parse_qs(urlparse(href).query)["q"][0]
            self.links.append(href)

    def handle_endtag(self, tag):
        if self.ui:
            if tag == self.ui[-1]:
                self.ui.pop()
        elif tag in BLOCKS and self.open is not None:
            text = " ".join("".join(self.open).replace("\xa0", " ").split())
            if text:
                self.blocks.append(text)
            self.open = None

    def handle_data(self, data):
        if not self.ui and self.open is not None:
            self.open.append(data)


def read(path):
    parser = Text()
    with open(path, encoding="utf-8") as f:
        parser.feed(f.read())
    return parser


def update(export):
    name = next(f for f in os.listdir(export) if f.endswith(".html"))
    doc = read(os.path.join(export, name))
    with open(SNAPSHOT, "w", encoding="utf-8") as f:
        f.write("IMAGES %d\n" % len(doc.images))
        f.writelines("LINK %s\n" % u for u in sorted(set(doc.links)))
        f.writelines("TEXT %s\n" % t for t in doc.blocks)
    print("source.txt: %d paragraphs, %d images" % (len(doc.blocks), len(doc.images)))


def check():
    images, links, want = 0, [], []
    with open(SNAPSHOT, encoding="utf-8") as f:
        for line in f.read().splitlines():
            kind, _, value = line.partition(" ")
            if kind == "IMAGES":
                images = int(value)
            elif kind == "LINK":
                links.append(value)
            else:
                want.append(value)

    plug = [t for t in want if t.startswith(DROPPED)]
    assert len(plug) == 1, "Discord paragraph not found in source.txt"
    want.remove(plug[0])
    want.append(ADDED)

    for phrase in CUTS:
        hits = [n for n, t in enumerate(want) if phrase in t]
        assert len(hits) == 1, "cut %r matched %d" % (phrase, len(hits))
        want[hits[0]] = " ".join(want[hits[0]].replace(phrase, "").split())

    for start in GONE:
        hits = [t for t in want if t.startswith(start)]
        assert len(hits) == 1, "paragraph %r matched %d" % (start, len(hits))
        want.remove(hits[0])

    for _, second in JOINS:
        n = want.index(second)
        want[n - 1] += " " + want.pop(n)

    pages = [read(os.path.join(SITE, p)) for p in PAGES]
    have = [t for p in pages for t in p.blocks]
    problems = list(difflib.unified_diff(want, have, "Doc", "site", n=0, lineterm=""))

    found = {u for p in pages for u in p.links}
    problems += ["missing link: " + u for u in links if u not in found]
    srcs = [s for p in pages for s in p.images]
    if len(srcs) != images:
        problems.append("images: Doc has %d, site has %d" % (images, len(srcs)))
    problems += ["missing file: " + s for s in sorted(set(srcs))
                 if not os.path.exists(os.path.join(SITE, s))]

    # Links between pages must land on a heading that exists.
    ids = {}
    for name in PAGES:
        with open(os.path.join(SITE, name), encoding="utf-8") as f:
            html = f.read()
        ids[name] = (set(re.findall(r' id="([^"]+)"', html)),
                     re.findall(r' href="([^"]+)"', html))
    for name, (_, hrefs) in ids.items():
        for href in hrefs:
            if href.startswith("http") or href.endswith((".css", ".svg")):
                continue
            page, _, anchor = href.partition("#")
            page = page or name
            if page not in ids or (anchor and anchor not in ids[page][0]):
                problems.append("%s: broken link %s" % (name, href))

    generated = runpy.run_path(os.path.join(SITE, "tools", "search_index.py"))["build"]()
    for path, text in generated.items():
        with open(path, encoding="utf-8") as f:
            if f.read() != text:
                problems.append("%s is out of date: run tools/search_index.py"
                                % os.path.basename(path))

    if problems:
        print("\n".join(problems))
        raise SystemExit("FAILED")
    print("OK: %d paragraphs unchanged and in order, %d images, %d links"
          % (len(want), images, len(links)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--update"] and len(sys.argv) == 3:
        update(sys.argv[2])
    elif len(sys.argv) == 1:
        check()
    else:
        raise SystemExit(__doc__)
