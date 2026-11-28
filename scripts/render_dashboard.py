#!/usr/bin/env python3
"""Generate a self-contained static HTML dashboard (``dashboard.html``) from the
tracker.

Zero-install: all CSS is inline, there are no external scripts, stylesheets,
fonts or CDN assets, so the page opens in any browser and works offline — which
keeps the project's "the only thing you install is your agent" promise. Dark
theme. Enabled via ``config/settings.yaml`` (``dashboard.enabled`` +
``dashboard.mode: static``); see design spec section 6.11.
"""
import html as _html
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import tracker  # noqa: E402


def load_jobs(conn):
    """Return the tracked jobs, best scores first (unscored last)."""
    return conn.execute(
        "SELECT job_id, company, title, url, status, score FROM jobs "
        "ORDER BY (score IS NULL), score DESC, company"
    ).fetchall()


def _safe_link(url, text):
    """Render `text` as a link only for an http(s) URL. Job URLs come from
    scraped postings (untrusted); HTML-escaping alone would not stop a
    `javascript:`/`data:` scheme in an href, so the scheme is validated here."""
    if url and urlparse(url).scheme in ("http", "https"):
        return f'<a href="{_html.escape(url)}">{text}</a>'
    return text


def _row_html(job):
    company = _html.escape(job["company"] or "")
    title = _html.escape(job["title"] or "")
    status = _html.escape(job["status"] or "")
    score = "" if job["score"] is None else str(job["score"])
    title_cell = _safe_link(job["url"], title)
    return (f"<tr><td>{company}</td><td>{title_cell}</td>"
            f'<td><span class="status">{status}</span></td>'
            f'<td class="score">{score}</td></tr>')


def render_dashboard(jobs):
    """Return a complete, self-contained dark-theme HTML document for `jobs`."""
    jobs = list(jobs)
    if jobs:
        rows = "\n".join(_row_html(j) for j in jobs)
        body = (
            f'<p class="count">{len(jobs)} job(s) tracked</p>'
            "<table><thead><tr><th>Company</th><th>Role</th>"
            "<th>Status</th><th>Score</th></tr></thead>"
            f"<tbody>{rows}</tbody></table>"
        )
    else:
        body = '<p class="empty">No jobs yet — run /scan to populate your pipeline.</p>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>jobsearch-os — pipeline</title>
<style>
  :root {{ color-scheme: dark; }}
  body {{ background:#0e1116; color:#e6e6e6; margin:0; padding:2rem;
         font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
  h1 {{ font-size:1.3rem; margin:0 0 1rem; }}
  .count,.empty {{ color:#9aa4b2; }}
  table {{ width:100%; border-collapse:collapse; margin-top:1rem; }}
  th,td {{ text-align:left; padding:.5rem .75rem; border-bottom:1px solid #222a35; }}
  th {{ color:#9aa4b2; font-weight:600; font-size:.8rem;
       text-transform:uppercase; letter-spacing:.04em; }}
  a {{ color:#6ea8fe; text-decoration:none; }}
  a:hover {{ text-decoration:underline; }}
  .status {{ font-size:.85rem; color:#cdd6e4; }}
  .score {{ text-align:right; font-variant-numeric:tabular-nums; }}
</style>
</head>
<body>
<h1>jobsearch-os — pipeline</h1>
{body}
</body>
</html>
"""


def build_dashboard(db_path, out_path):
    """Query the tracker at `db_path`, render, write to `out_path`; return it."""
    conn = tracker.init_db(Path(db_path))
    try:
        jobs = load_jobs(conn)
    finally:
        conn.close()
    out = Path(out_path)
    out.write_text(render_dashboard(jobs))
    return out


def main():
    out = build_dashboard(tracker.DB, ROOT / "dashboard.html")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
