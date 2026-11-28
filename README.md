# lundquist-lab-br.github.io

Source of the Lundquist Lab website, served by GitHub Pages from the `main` branch at
<https://lundquist-lab-br.github.io>.

Plain HTML and CSS with no build step and no dependencies. Push to `main` and the change is
live in under a minute. There is no Jekyll processing (`.nojekyll`), so files are served
exactly as they appear here.

## Layout

```
index.html          home: hero, the problem, research summary, contact
research.html       the T3SS work in depth, the pipeline, the DNA-organisation work
publications.html   GENERATED from data/publications.bib, do not edit by hand
people.html         lab members and the invitation to join
assets/style.css    the whole stylesheet
assets/img/         structure renders, header mark, favicon
data/publications.bib   the publication list, single source of truth
tools/build_pubs.py     regenerates publications.html from the .bib
```

## Editing

**Text.** Open the relevant `.html` file and edit the prose. The pages share one stylesheet
and the same header and footer markup, so copy an existing block when adding a section.

**Publications.** Add the BibTeX entry to `data/publications.bib`, then:

```bash
python3 tools/build_pubs.py
```

That rewrites `publications.html`, sorted newest first and grouped by year, with the surname
in `HIGHLIGHT` (top of the script) shown in bold. It understands `doi` and `url` fields and
links the title when either is present. Nothing else is required: no Hugo, no npm, no CI.

**People.** Duplicate the `<div class="person">` block in `people.html` and drop a square
portrait in `assets/img/`. 118 px is the displayed size, so 240 px or larger is plenty.

**Images.** The structure renders are produced in VMD with Tachyon from public Protein Data
Bank entries: 7KHW for the EspA filament and 6DWB for the needle. Keep the navy background
`#0d1b2a` so new panels match the existing ones.

## Colour and type

| Token | Value | Used for |
|---|---|---|
| `--navy` | `#0d1b2a` | header, hero, footer, figure backgrounds |
| `--accent` | `#c0532a` | links, buttons, the active nav underline |
| `--ink` | `#1b2430` | body text |
| `--muted` | `#5b6876` | secondary text and captions |

System font stack throughout, so nothing is fetched from a third party and no visitor is
tracked by a font CDN.

## Local preview

```bash
python3 -m http.server -d . 8000
```

Then open <http://localhost:8000>.
