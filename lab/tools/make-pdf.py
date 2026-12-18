#!/usr/bin/env python3
"""Render docs/report-draft.md and docs/summary.md to PDF, with a title page.

    docker build -q -t armv6study-pdf:1 -f lab/tools/Dockerfile.pdf lab/tools
    docker run --rm --network none -u "$(id -u):$(id -g)" -v "$PWD:/w" -w /w \
        armv6study-pdf:1 python3 lab/tools/make-pdf.py --out <dir> \
        --commit "$(git rev-parse --short HEAD)" --date "$(date -u +%F)" [--private | --doi DOI]

The Markdown files stay the source. Each PDF gets a title page (title, author,
ORCID, the commit and date passed in, since the container has no git) and page
numbers; --private adds a notice that the copy is a private draft. The release
copy takes --doi, shown with the copyright and licenses on the title page.
"""

import argparse
import html
import os
import re

import markdown
from weasyprint import HTML

TITLE = "How many arm/v6 container images are quietly broken?"
AUTHOR = "Michael Ugrin"
ORCID = "0009-0006-3909-9644"

CSS = """
@page {
  size: Letter; margin: 1in 0.95in 0.9in;
  @top-left { content: "%SHORT%"; font: 8pt "Liberation Sans"; color: #666; }
  @top-right { content: "%NOTICE%"; font: 8pt "Liberation Sans"; color: #8a1c1c; }
  @bottom-center { content: counter(page) " of " counter(pages); font: 8.5pt "Liberation Sans"; color: #555; }
}
@page :first { @top-left { content: none; } @top-right { content: none; } @bottom-center { content: none; } }
body { font-family: "Liberation Serif", "DejaVu Serif", serif; font-size: 11pt; line-height: 1.42;
       color: #111; hyphens: manual; }
.title-page { page-break-after: always; }
.title-page .kind { font: 11pt "Liberation Sans"; letter-spacing: 0.08em; text-transform: uppercase;
                    color: #555; margin-top: 2.2in; }
.title-page h1.t { font: bold 24pt/1.2 "Liberation Sans"; margin: 0.25in 0 0.35in; }
.title-page .who { font-size: 13pt; margin: 0; }
.title-page .orcid { font-size: 10.5pt; color: #333; margin: 0.05in 0 0.5in; }
.title-page .meta { font-size: 10.5pt; color: #333; margin: 0.03in 0; }
.title-page .box { border: 1px solid #8a1c1c; color: #8a1c1c; padding: 8px 10px; font-size: 9.5pt;
                   margin-top: 2.6in; text-align: left; }
.title-page .lic { font-size: 9pt; color: #555; margin-top: 0.15in; }
h1, h2, h3, h4 { font-family: "Liberation Sans", "DejaVu Sans", sans-serif; page-break-after: avoid;
                 hyphens: none; }
h1 { font-size: 17pt; margin: 0 0 0.4em; }
h2 { font-size: 13.5pt; margin: 1.3em 0 0.4em; border-bottom: 0.6pt solid #999; padding-bottom: 2px; }
h3 { font-size: 11.5pt; margin: 1.1em 0 0.3em; }
h4 { font-size: 10.8pt; font-style: italic; font-weight: normal; margin: 1em 0 0.3em; }
p { margin: 0.45em 0; text-align: left; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.6pt; hyphens: none;
       overflow-wrap: anywhere; }
table { border-collapse: collapse; width: 100%; margin: 0.6em 0 0.9em; font-size: 9pt;
        line-height: 1.3; hyphens: none; }
tr { page-break-inside: avoid; }
th, td { border-top: 0.5pt solid #999; border-bottom: 0.5pt solid #999; padding: 3px 5px;
         vertical-align: top; text-align: left; }
th { border-top: 1pt solid #333; border-bottom: 1pt solid #333; font-family: "Liberation Sans"; font-weight: bold; }
td code, th code { font-size: 7.8pt; }
a { color: #0b4f9c; text-decoration: none; overflow-wrap: anywhere; }
ul, ol { padding-left: 1.4em; } li { margin: 0.18em 0; }
li p { text-align: left; }
"""


def first_h1_and_rest(md):
    lines = md.split("\n")
    i = next(k for k, l in enumerate(lines) if l.startswith("# "))
    return lines[i][2:].strip(), "\n".join(lines[i + 1:])


def colgroups(htm):
    # The data-collection table: a long first column, three short ones.
    return htm.replace("<table>\n<thead>\n<tr>\n<th>Step</th>",
                       '<table><colgroup><col style="width:47%"><col style="width:17%">'
                       '<col style="width:16%"><col style="width:20%"></colgroup>\n<thead>\n<tr>\n<th>Step</th>', 1)


def render(src, out, kind, short, edits, private, version, date, doi=None):
    md = open(src, encoding="utf-8").read()
    _, body = first_h1_and_rest(md)
    for a, b in edits:
        if a not in body:
            raise SystemExit(f"{src}: expected text not found: {a[:60]}")
        body = body.replace(a, b)
    # Python-Markdown nests lists only at 4-space indents; the sources use 2 or 3
    # (valid CommonMark, as GitHub renders it). Doubling indents keeps the nesting.
    body = re.sub(r"(?m)^( +)", lambda m: m.group(1) * 2, body)
    content = colgroups(markdown.markdown(body, extensions=["tables", "sane_lists"]))
    notice = ("Private draft for review. Not for distribution or citation before publication "
              "(planned 2026-12-18).")
    tp = (f'<div class="title-page"><p class="kind">{html.escape(kind)}</p>'
          f'<h1 class="t">{html.escape(TITLE)}</h1>'
          f'<p class="who">{AUTHOR}</p><p class="orcid">ORCID {ORCID}</p>'
          f'<p class="meta">{html.escape(version)}</p><p class="meta">{html.escape(date)}</p>'
          + (f'<div class="box">{notice}</div>' if private else '<div style="margin-top:2.6in"></div>')
          + (f'<p class="lic">DOI {html.escape(doi)}</p>' if doi else '')
          + ('<p class="lic">On publication: text CC BY 4.0, code MIT.</p></div>' if private or not doi else
             f'<p class="lic">\u00a9 2026 {AUTHOR}. Text and data: CC BY 4.0. Code: MIT.</p></div>'))
    css = CSS.replace("%SHORT%", short).replace("%NOTICE%", "Private draft" if private else "")
    doc = (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{html.escape(TITLE)}</title>"
           f"<meta name='author' content='{AUTHOR}'><style>{css}</style></head><body>{tp}{content}</body></html>")
    HTML(string=doc, base_url=os.path.dirname(os.path.abspath(src))).write_pdf(out)
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--commit", required=True, help="git commit the Markdown files are at")
    ap.add_argument("--date", required=True, help="date shown on the title page, YYYY-MM-DD")
    ap.add_argument("--private", action="store_true")
    ap.add_argument("--doi", help="the Zenodo DOI, for the release copy")
    a = ap.parse_args()
    if a.private and a.doi:
        raise SystemExit("--private and --doi do not go together")
    if a.doi and not re.fullmatch(r"10\.\d{4,9}/\S+", a.doi):
        raise SystemExit("--doi must look like 10.5281/zenodo.NNN")
    kind = "Report" if a.doi else "Report, second draft"
    ver = (f"Version 1.0, {a.date}, from commit {a.commit}" if a.doi
           else f"Draft of {a.date}, from commit {a.commit}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.date):
        raise SystemExit("--date must be YYYY-MM-DD")
    os.makedirs(a.out, exist_ok=True)
    render("docs/report-draft.md", os.path.join(a.out, "armv6-study-report.pdf"),
           kind, "arm/v6 image study: report", [("\nMichael Ugrin\n\n## Abstract", "\n## Abstract")], a.private,
           ver, "Times are UTC.", a.doi)
    render("docs/summary.md", os.path.join(a.out, "armv6-study-summary.pdf"),
           "Plain-language summary", "arm/v6 image study: plain-language summary",
           [("**How many arm/v6 container images are quietly broken?** Michael Ugrin\n\n", ""),
            ("[report-draft.md](report-draft.md)", "the accompanying report")], a.private,
           ver, "A companion to the full report.", a.doi)


if __name__ == "__main__":
    main()
