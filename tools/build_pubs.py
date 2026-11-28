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
OUTS = {
    "en": (os.path.join(ROOT, "publications.html"), ""),
    "pt": (os.path.join(ROOT, "pt", "publications.html"), "../"),
}
# nav labels, page copy and the language switch, per language
L10N = {
    "en": dict(nav=["Home", "Research", "Publications", "People", "Contact"],
               contact="index.html#contact", title="Publications",
               lede=('%d articles, numbered from the earliest. A continuously updated list, '
                     'with citation counts, is on '
                     '<a href="https://scholar.google.com/citations?user=3HhHtg0AAAAJ">Google Scholar</a>.'),
               foot="Structure images rendered from public Protein Data Bank entries.",
               etal="et al. (%d authors)", switch='<strong>EN</strong> &middot; <a href="pt/publications.html" hreflang="pt-BR">PT</a>',
               alt='<link rel="alternate" hreflang="pt-BR" href="pt/publications.html">'),
    "pt": dict(nav=["In&iacute;cio", "Pesquisa", "Publica&ccedil;&otilde;es", "Equipe", "Contato"],
               contact="index.html#contato", title="Publica&ccedil;&otilde;es",
               lede=('%d artigos, numerados a partir do mais antigo. Uma lista continuamente '
                     'atualizada, com contagem de cita&ccedil;&otilde;es, est&aacute; no '
                     '<a href="https://scholar.google.com/citations?user=3HhHtg0AAAAJ">Google Acad&ecirc;mico</a>.'),
               foot="Imagens estruturais geradas a partir de entradas p&uacute;blicas do Protein Data Bank.",
               etal="et al. (%d autores)", switch='<a href="../publications.html" hreflang="en">EN</a> &middot; <strong>PT</strong>',
               alt='<link rel="alternate" hreflang="en" href="../publications.html">'),
}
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


def fmt_authors(raw, etal="et al. (%d authors)"):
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
        return ", ".join(shown) + " " + etal % len(out)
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
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} &middot; Lundquist Lab</title>
{alt}
<link rel="icon" href="{up}assets/img/favicon.png">
<link rel="stylesheet" href="{up}assets/style.css">
</head>
<body>

<header class="site">
  <div class="wrap">
    <a class="brand" href="index.html"><img src="{up}assets/img/mark.png" alt=""> Lundquist Lab</a>
    <nav class="site">
      <a href="index.html">{n0}</a>
      <a href="research.html">{n1}</a>
      <a href="publications.html" aria-current="page">{n2}</a>
      <a href="people.html">{n3}</a>
      <a href="{contact}">{n4}</a>
      <span class="lang">{switch}</span>
    </nav>
  </div>
</header>

<main>
  <div class="wrap">
    <h1>{title}</h1>
    <p class="lead">{lede}</p>
"""

FOOT = """  </div>
</main>

<footer class="site">
  <div class="wrap">
    Lundquist Lab, UNIFESP &middot;
    <a href="https://github.com/lundquist-lab-br">GitHub</a> &middot;
    {foot}
  </div>
</footer>

</body>
</html>
"""


def render(entries, lang, out_path, up):
    cfg = L10N[lang]
    parts = [HEAD.format(lang="pt-BR" if lang == "pt" else "en", up=up,
                         title=cfg["title"], alt=cfg["alt"], contact=cfg["contact"],
                         switch=cfg["switch"], lede=cfg["lede"] % len(entries),
                         **{f"n{i}": n for i, n in enumerate(cfg["nav"])})]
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
            % (number, title, fmt_authors(e.get("author", ""), cfg["etal"]),
               ", ".join(b for b in bits if b)))
    parts.append("    </ol>\n")
    parts.append(FOOT.format(foot=cfg["foot"]))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write("".join(parts))
    return out_path


def main():
    with open(BIB, encoding="utf-8") as fh:
        entries = parse_bib(fh.read())
    if not entries:
        sys.exit("no entries parsed from " + BIB)
    entries.sort(key=lambda e: (int(e.get("year", 0) or 0), e.get("title", "")), reverse=True)
    for lang, (out_path, up) in OUTS.items():
        render(entries, lang, out_path, up)
        print(f"wrote {out_path} with {len(entries)} entries")


if __name__ == "__main__":
    main()
