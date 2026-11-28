#!/usr/bin/env python3
"""Render applications/<job_id>/cv.md → cv.pdf (and cv.html). Strips <!-- ev: --> traces.

  python scripts/render_cv.py <job_id>            # uses applications/<job_id>/cv.md
  python scripts/render_cv.py --file profile/master_cv.md --out out/cv.pdf

Needs: pip install markdown weasyprint   (weasyprint needs pango/cairo on the OS; on macOS:
brew install pango; on Ubuntu: apt install libpango-1.0-0 libpangoft2-1.0-0).
Fallback: if weasyprint is missing, writes cv.html only and tells you to print-to-PDF in Chrome.

Safety (cv.md can be written by the unattended morning run, which reads untrusted JD text):
  * the rendered HTML is reduced to a fixed tag/attribute allowlist (no img, style, script,
    iframe, link, object, inline style=...), so nothing in cv.md can reference a resource;
  * weasyprint gets a url_fetcher that only serves data: URLs and files under templates/,
    so the PDF render never touches the network or other local files;
  * job ids must match ^[a-z0-9-]{1,40}$; with MORNING_RUN=1, --out and --file are refused.
"""
import argparse, html, os, re, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import markdown

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = (ROOT / "templates").resolve()
CSS = (TEMPLATES / "cv.css").read_text()
JOB_ID_RE = re.compile(r"[a-z0-9-]{1,40}")   # always used with fullmatch

ALLOWED_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6", "p", "br", "hr", "ul", "ol", "li", "strong", "em", "b", "i",
    "u", "a", "code", "pre", "blockquote", "span", "div", "table", "thead", "tbody", "tfoot", "tr",
    "th", "td", "dl", "dt", "dd", "sup", "sub", "abbr", "del", "ins",
}
VOID_TAGS = {"br", "hr"}
DROP_WITH_CONTENT = {"script", "style", "template", "noscript", "svg", "math", "iframe", "object", "title"}
ALLOWED_ATTRS = {"class", "id", "colspan", "rowspan", "title"}
SAFE_HREF = re.compile(r"^(https?:|mailto:|tel:|#)", re.I)


class _Sanitiser(HTMLParser):
    """Rebuilds HTML keeping only allowlisted tags and attributes; all text is re-escaped."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def _attrs(self, tag, attrs):
        keep = []
        for k, v in attrs:
            v = v or ""
            if k in ALLOWED_ATTRS or (tag == "a" and k == "href" and SAFE_HREF.match(v.strip())):
                keep.append(f' {k}="{html.escape(v, quote=True)}"')
        return "".join(keep)

    def handle_starttag(self, tag, attrs):
        if tag in DROP_WITH_CONTENT:
            self.skip += 1
        elif not self.skip and tag in ALLOWED_TAGS:
            self.out.append(f"<{tag}{self._attrs(tag, attrs)}>")

    def handle_startendtag(self, tag, attrs):
        if not self.skip and tag in ALLOWED_TAGS:
            self.out.append(f"<{tag}{self._attrs(tag, attrs)}>" if tag in VOID_TAGS else
                            f"<{tag}{self._attrs(tag, attrs)}></{tag}>")

    def handle_endtag(self, tag):
        if tag in DROP_WITH_CONTENT:
            self.skip = max(0, self.skip - 1)
        elif not self.skip and tag in ALLOWED_TAGS and tag not in VOID_TAGS:
            self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(html.escape(data, quote=False))


def sanitise_html(fragment: str) -> str:
    s = _Sanitiser(); s.feed(fragment); s.close()
    return "".join(s.out)


def make_url_fetcher():
    """weasyprint URLFetcher that only serves data: URLs and files inside templates/.
    Everything else (http, https, ftp, other file paths) raises, which weasyprint logs and skips.
    `fetcher.blocked` records refused URLs (used by tests)."""
    from weasyprint.urls import URLFetcher

    class SafeURLFetcher(URLFetcher):
        def __init__(self):
            super().__init__(allowed_protocols={"file", "data"}, allow_redirects=False)
            self.blocked = []

        def fetch(self, url, headers=None):
            parsed = urlparse(url); scheme = parsed.scheme.lower()
            ok = scheme == "data"
            if scheme == "file":
                path = Path(unquote(parsed.path)).resolve()
                ok = path == TEMPLATES or TEMPLATES in path.parents
            if not ok:
                self.blocked.append(url)
                raise ValueError(f"render_cv: blocked resource fetch: {url[:200]}")
            return super().fetch(url, headers)

    return SafeURLFetcher()


LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s")


def normalise_md(md: str) -> str:
    """Make CV markdown parse the same however it was typed.

    Python-Markdown only starts a list after a blank line, so bullets written straight under an
    employer's date line were merged into one paragraph. Also gives the date line under each
    "### Employer" heading its own paragraph, separate from the scope line that may follow it.
    """
    out: list[str] = []
    prev = ""
    after_h3 = 0          # 1 = this line is the date/location line under a ### heading
    for line in md.split("\n"):
        is_item = bool(LIST_ITEM.match(line))
        if line.strip() and prev.strip():
            if is_item and not LIST_ITEM.match(prev):
                out.append("")
            elif after_h3 == 2 and not is_item:
                out.append("")
        out.append(line)
        after_h3 = 1 if line.startswith("### ") else (2 if after_h3 == 1 and line.strip() else 0)
        prev = line
    return "\n".join(out)


def build_html(md: str) -> str:
    md = re.sub(r"<!--.*?-->", "", md, flags=re.S)                 # strip traces + changelog
    md = normalise_md(md)
    body = sanitise_html(markdown.markdown(md, extensions=["extra", "sane_lists", "nl2br"]))
    return f"<!doctype html><html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>"


def render(md_path: Path, out_pdf: Path):
    page = build_html(md_path.read_text())
    out_html = out_pdf.with_suffix(".html"); out_html.write_text(page)
    try:
        from weasyprint import HTML
        fetcher = make_url_fetcher()
        HTML(string=page, base_url=str(TEMPLATES) + "/", url_fetcher=fetcher).write_pdf(str(out_pdf))
        if fetcher.blocked:
            print(f"render_cv: blocked {len(fetcher.blocked)} external resource(s)", file=sys.stderr)
        print(f"wrote {out_pdf}")
    except ImportError:
        print(f"weasyprint not installed; wrote {out_html}. Open it in Chrome → Print → Save as PDF (A4, no margins/headers).")


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("job_id", nargs="?"); ap.add_argument("--file"); ap.add_argument("--out")
    a = ap.parse_args(argv)
    if os.environ.get("MORNING_RUN") == "1" and (a.file or a.out):
        print("render_cv: --out/--file are not allowed in the morning run", file=sys.stderr); sys.exit(2)
    if a.job_id:
        if not JOB_ID_RE.fullmatch(a.job_id):
            print(f"render_cv: invalid job id {a.job_id!r}", file=sys.stderr); sys.exit(2)
        d = ROOT / "applications" / a.job_id; src = d / "cv.md"; out = Path(a.out) if a.out else d / "cv.pdf"
    elif a.file:
        src = Path(a.file); out = Path(a.out or src.with_suffix(".pdf"))
    else:
        sys.exit("give a job_id or --file")
    out.parent.mkdir(parents=True, exist_ok=True); render(src, out)

if __name__ == "__main__": main()
