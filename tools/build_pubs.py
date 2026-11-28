#!/usr/bin/env python3
"""Regenerate publications.html from data/publications.bib.

Run from the repository root after editing the .bib file:

    python3 tools/build_pubs.py

The .bib is the single source of truth; publications.html is generated and
should not be hand-edited.
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB = os.path.join(ROOT, "data", "publications.bib")
OUT = os.path.join(ROOT, "publications.html")
# surname(s) to highlight in the author list
# surname(s), or a group-author name, to show in bold
HIGHLIGHT = ["Lundquist", "Bits to Binders"]


GREEK = {
    "alpha": "\u03b1", "beta": "\u03b2", "gamma": "\u03b3", "delta": "\u03b4",
    "epsilon": "\u03b5", "kappa": "\u03ba", "lambda": "\u03bb", "mu": "\u03bc",
    "pi": "\u03c0", "sigma": "\u03c3", "tau": "\u03c4", "phi": "\u03c6",
    "psi": "\u03c8", "omega": "\u03c9", "Delta": "\u0394", "Omega": "\u03a9",
}
ACCENT = {"'": "\u0301", "`": "\u0300", '"': "\u0308", "^": "\u0302", "~": "\u0303", "c": "\u0327"}


def tex_clean(s):
    """Turn the LaTeX that survives in .bib fields into plain Unicode."""
    import unicodedata
    s = re.sub(r"\$\\([A-Za-z]+)\$", lambda m: GREEK.get(m.group(1), m.group(1)), s)
    s = re.sub(r"\\([A-Za-z]+)\s*\{(\w)\}", lambda m: GREEK.get(m.group(1), m.group(2)), s)
    # {\'e} / \'{e} / \"o  ->  composed character
    s = re.sub(r"\{?\\(['`\"^~c])\{?(\w)\}?\}?",
               lambda m: unicodedata.normalize("NFC", m.group(2) + ACCENT[m.group(1)]), s)
    s = s.replace("\\&", "&").replace("~", " ").replace("--", "\u2013")
    s = re.sub(r"[{}$]", "", s)
    return " ".join(s.split())


def parse_bib(text):
    """Return a list of field dicts, one per @entry."""
    entries = []
    for chunk in re.finditer(r"@(\w+)\s*\{([^,]*),(.*?)\n\}", text, re.S):
        body = chunk.group(3)
        fields = {}
        for m in re.finditer(r"(\w+)\s*=\s*\{(.*?)\}\s*,?\s*(?=\n\s*\w+\s*=|\s*$)", body, re.S):
            fields[m.group(1).lower()] = " ".join(m.group(2).split())
        fields["_key"] = chunk.group(2).strip()
        fields["_type"] = chunk.group(1).lower()
        entries.append(fields)
    return entries


def fmt_authors(raw):
    """'Lastname, F and Other, G' or 'Smith, J' -> 'J Smith, G Other'."""
    out = []
    for a in re.split(r"\s+and\s+", raw):
        a = tex_clean(a).strip().rstrip(".")
        if not a:
            continue
        if a.lower() in ("others", "et al"):
            out.append("et al.")
            continue
        if "," in a:
            last, first = [p.strip() for p in a.split(",", 1)]
        else:
            bits = a.split()
            last, first = bits[-1], " ".join(bits[:-1])
        plain = f"{first} {last}".strip()
        name = html.escape(plain)
        if any(h in plain for h in HIGHLIGHT):
            name = f"<b class='me'>{name}</b>"
        out.append(name)
    # very long consortium author lists are truncated, but a highlighted
    # name is always kept visible even when it falls past the cap
    cap = 12
    if len(out) > 20:
        head = out[:cap]
        tail = [n for n in out[cap:] if "class='me'" in n]
        shown = head + (["&hellip;"] + tail if tail else [])
        return ", ".join(shown) + " et al. (%d authors)" % len(out)
    return ", ".join(out)


def venue(e):
    for k in ("journal", "booktitle", "publisher", "school", "institution"):
        if e.get(k):
            return e[k]
    return ""


def link(e):
    if e.get("doi"):
        return "https://doi.org/" + e["doi"]
    if e.get("url"):
        return e["url"]
    return ""


HEAD = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Publications &middot; Lundquist Lab</title>
<link rel="icon" href="assets/img/favicon.png">
<link rel="stylesheet" href="assets/style.css">
</head>
<body>

<header class="site">
  <div class="wrap">
    <a class="brand" href="index.html"><img src="assets/img/mark.png" alt=""> Lundquist Lab</a>
    <nav class="site">
      <a href="index.html">Home</a>
      <a href="research.html">Research</a>
      <a href="publications.html" aria-current="page">Publications</a>
      <a href="people.html">People</a>
      <a href="index.html#contact">Contact</a>
    </nav>
  </div>
</header>

<main>
  <div class="wrap">
    <h1>Publications</h1>
    <p class="lead">%d articles, numbered from the earliest. A continuously updated list,
    with citation counts, is on
    <a href="https://scholar.google.com/citations?user=3HhHtg0AAAAJ">Google Scholar</a>.</p>
"""

FOOT = """  </div>
</main>

<footer class="site">
  <div class="wrap">
    Lundquist Lab, UNIFESP &middot;
    <a href="https://github.com/lundquist-lab-br">GitHub</a> &middot;
    Structure images rendered from public Protein Data Bank entries.
  </div>
</footer>

</body>
</html>
"""


def main():
    with open(BIB, encoding="utf-8") as fh:
        entries = parse_bib(fh.read())
    if not entries:
        sys.exit("no entries parsed from " + BIB)
    entries.sort(key=lambda e: (int(e.get("year", 0) or 0), e.get("title", "")), reverse=True)

    parts = [HEAD % len(entries)]
    year = None
    # numbered from the earliest publication, so the list reads newest first
    # while entry 1 stays the oldest paper
    for i, e in enumerate(entries):
        number = len(entries) - i
        y = e.get("year", "n.d.")
        if y != year:
            if year is not None:
                parts.append("    </ol>\n")
            parts.append(f'    <p class="year">{html.escape(y)}</p>\n    <ol class="pubs">\n')
            year = y
        title = html.escape(tex_clean(e.get("title", "Untitled")))
        url = link(e)
        if url:
            title = f'<a href="{html.escape(url)}">{title}</a>'
        bits = [html.escape(tex_clean(venue(e)))]
        if e.get("volume"):
            bits.append(html.escape(e["volume"]) + (f"({html.escape(e['number'])})" if e.get("number") else ""))
        if e.get("pages"):
            bits.append(html.escape(e["pages"].replace("--", "\u2013")))
        parts.append(
            "      <li><span class='n'>%d</span><span class='t'>%s</span>"
            "<span class='a'>%s</span>"
            "<span class='a'><span class='j'>%s</span></span></li>\n"
            % (number, title, fmt_authors(e.get("author", "")), ", ".join(b for b in bits if b))
        )
    parts.append("    </ol>\n")
    parts.append(FOOT)

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("".join(parts))
    print(f"wrote {OUT} with {len(entries)} entries")


if __name__ == "__main__":
    main()
