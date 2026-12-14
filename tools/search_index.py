#!/usr/bin/env python3
"""Write contents.js (the outline) and search-index.js (site-wide search).

    python3 -I tools/search_index.py

build.py runs this for you. Run it yourself after editing a page by hand.
It's a script file, not JSON, so search also works when the pages are opened
straight from a folder.
"""
import json
import os
from html.parser import HTMLParser

SITE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["index.html", "difficulty-climbing.html", "torment.html", "boosted.html",
         "super-boosted.html", "hunter-building.html", "runes.html",
         "front-yard.html", "molar.html", "costume-chests.html", "tools.html"]
HEADINGS = {"h2", "h3", "h4", "h5", "h6"}
VOID = {"img", "br", "meta", "link", "input", "hr"}


class Sections(HTMLParser):
    """One record per card: its heading (or the one above it) and its text."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.records = []
        self.outline = []
        self.title = None      # the page's first heading
        self.anchor = ""
        self.heading = ""
        self.in_heading = False
        self.card = None
        self.skip = []         # open tags inside data-ui or <head>

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.skip or "data-ui" in a or tag == "head":
            if tag not in VOID:
                self.skip.append(tag)
            return
        if tag in HEADINGS:
            self.in_heading = True
            self.anchor, self.heading = a.get("id", ""), ""
        elif tag == "section":
            self.card = []
        elif self.card is not None and tag in ("p", "li", "br"):
            self.card.append(" ")

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag in HEADINGS:
            self.in_heading = False
            self.title = self.title or self.heading
            if self.anchor:
                self.outline.append([self.anchor, self.heading, int(tag[1])])
        elif tag == "section" and self.card is not None:
            url = self.page + ("#" + self.anchor if self.anchor else "")
            text = " ".join("".join(self.card).split())
            self.records.append({"u": url, "h": self.heading, "t": text})
            self.card = None

    def handle_data(self, data):
        if self.skip:
            return
        if self.in_heading:
            self.heading += data
        elif self.card is not None:
            self.card.append(data)


def build():
    """Both files' contents, worked out from the pages as they are now."""
    records, outline = [], []
    for name in PAGES:
        parser = Sections(name)
        with open(os.path.join(SITE, name), encoding="utf-8") as f:
            parser.feed(f.read())
        title = "Home" if name == "index.html" else parser.title
        for record in parser.records:
            record["p"] = title
            record["h"] = record["h"] or title
        records += parser.records
        outline.append({"u": name, "t": title, "s": parser.outline})
    return {
        os.path.join(SITE, "contents.js"): script("GUIDE_PAGES", outline),
        os.path.join(SITE, "search-index.js"): script("GUIDE_INDEX", records),
    }


def script(name, data):
    return "window.%s=%s;\n" % (name, json.dumps(
        data, ensure_ascii=False, separators=(",", ":")))


def write():
    for path, text in build().items():
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(os.path.basename(path), len(text))


if __name__ == "__main__":
    write()
