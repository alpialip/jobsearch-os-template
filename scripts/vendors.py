"""Pure parsers for free ATS vendor feeds → the common job dict.

Common keys every parser emits: source, company, ext_id, title, location,
url, posted_at, jd. A record missing a title or url is skipped; other fields
default to "". No network here — parsers take already-fetched data so they
are unit-tested against fixtures.
"""
import html
import re
import xml.etree.ElementTree as ET  # ParseError type only

import defusedxml.ElementTree as DET  # safe parse: no XXE / entity expansion
import requests
from defusedxml.common import DefusedXmlException

_TAG = re.compile(r"<[^>]+>")
_UA = {"User-Agent": "jobsearch-os/0.2 (personal job search; contact via application form)"}


def strip_html(s):
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub(" ", s or "")).replace("\xa0", " ")).strip()


def _job(source, company, ext_id, title, location, url, posted_at, jd):
    return {
        "source": source, "company": company, "ext_id": str(ext_id or ""),
        "title": title or "", "location": location or "", "url": url or "",
        "posted_at": (posted_at or "")[:10], "jd": jd or "",
    }


def _label(d):
    return d.get("label") if isinstance(d, dict) else None


def parse_smartrecruiters(data, company):
    out = []
    for c in (data or {}).get("content") or []:
        title = c.get("name")
        jid = c.get("id")
        if not title or not jid:
            continue
        loc = c.get("location") or {}
        locstr = ", ".join(x for x in (loc.get("city"), loc.get("country")) if x)
        if loc.get("remote"):
            locstr += " (Remote)"
        ident = (c.get("company") or {}).get("identifier") or company
        url = f"https://jobs.smartrecruiters.com/{ident}/{jid}"
        # the postings-list endpoint has no description; compose a minimal jd from
        # the labelled fields it does return so scoring/filtering has some text.
        jd = ". ".join(x for x in (
            title, _label(c.get("function")), _label(c.get("industry")),
            _label(c.get("experienceLevel")), _label(c.get("typeOfEmployment")),
        ) if x)
        out.append(_job("smartrecruiters", company, jid, title, locstr, url, c.get("releasedDate"), jd))
    return out


def parse_recruitee(data, company):
    out = []
    for o in (data or {}).get("offers") or []:
        title = o.get("title")
        url = o.get("careers_url") or o.get("careers_apply_url")
        if not title or not url:
            continue
        loc = o.get("location") or ", ".join(x for x in (o.get("city"), o.get("country")) if x)
        posted = o.get("published_at") or o.get("created_at")
        out.append(_job("recruitee", company, o.get("id") or o.get("guid"), title, loc, url, posted,
                        strip_html(o.get("description"))))
    return out


def parse_workable(data, company):
    out = []
    for j in (data or {}).get("jobs") or []:
        title = j.get("title") or j.get("full_title")
        url = j.get("url") or j.get("application_url")
        if not title or not url:
            continue
        loc = j.get("location") or {}
        locstr = ", ".join(x for x in (loc.get("city"), loc.get("country")) if x)
        if loc.get("telecommuting"):
            locstr += " (Remote)"
        posted = j.get("published_on") or j.get("created_at")
        out.append(_job("workable", company, j.get("shortcode") or j.get("id"), title, locstr, url, posted,
                        strip_html(j.get("description"))))
    return out


def parse_personio(xml_text, company, subdomain=None):
    out = []
    try:
        root = DET.fromstring(xml_text)
    except (ET.ParseError, DefusedXmlException):
        return out
    for p in root.findall(".//position"):
        pid = p.findtext("id")
        title = p.findtext("name")
        if not title or not pid:
            continue
        jd_el = p.find("jobDescriptions")
        parts = []
        if jd_el is not None:
            for d in jd_el:
                parts.append((d.findtext("name") or "") + " " + (d.findtext("value") or ""))
        url = f"https://{subdomain}.jobs.personio.de/job/{pid}" if subdomain else ""
        out.append(_job("personio", company, pid, title, p.findtext("office"), url,
                        p.findtext("createdAt"), strip_html(" ".join(parts))))
    return out


# Per-vendor board URL + how to count postings from the response. The single
# source of truth for discovery/verification (verify_board) and the dev probe
# (verify_boards.py), so endpoints never drift between them.
BOARD = {
    "greenhouse": {"url": lambda t: f"https://boards-api.greenhouse.io/v1/boards/{t}/jobs",
                   "count": lambda d, t: len((d or {}).get("jobs", [])), "xml": False},
    "ashby": {"url": lambda t: f"https://api.ashbyhq.com/posting-api/job-board/{t}",
              "count": lambda d, t: len((d or {}).get("jobs", [])), "xml": False},
    "lever": {"url": lambda t: f"https://api.lever.co/v0/postings/{t}?mode=json",
              "count": lambda d, t: len(d) if isinstance(d, list) else 0, "xml": False},
    "workable": {"url": lambda t: f"https://apply.workable.com/api/v1/widget/accounts/{t}?details=true",
                 "count": lambda d, t: len(parse_workable(d, "x")), "xml": False},
    "recruitee": {"url": lambda t: f"https://{t}.recruitee.com/api/offers/",
                  "count": lambda d, t: len(parse_recruitee(d, "x")), "xml": False},
    "smartrecruiters": {"url": lambda t: f"https://api.smartrecruiters.com/v1/companies/{t}/postings",
                        "count": lambda d, t: len(parse_smartrecruiters(d, "x")), "xml": False},
    "personio": {"url": lambda t: f"https://{t}.jobs.personio.de/xml",
                 "count": lambda txt, t: len(parse_personio(txt, "x", t)), "xml": True},
}


def verify_board(vendor, token, requester=requests.get, timeout=15):
    """Probe a board. Returns {ok, count, status}: ok=True iff the endpoint is
    reachable (200) and has >=1 posting. 404/empty/error -> ok=False. The
    deterministic backbone behind the agent-run /discover command."""
    spec = BOARD.get(vendor)
    if spec is None:
        return {"ok": False, "count": 0, "status": None}
    try:
        resp = requester(spec["url"](token), headers=_UA, timeout=timeout)
        status = resp.status_code
        if status != 200:
            return {"ok": False, "count": 0, "status": status}
        body = resp.text if spec["xml"] else resp.json()
        count = spec["count"](body, token)
        return {"ok": count > 0, "count": count, "status": status}
    except Exception:  # noqa: BLE001 - unreachable/bad body -> not ok
        return {"ok": False, "count": 0, "status": None}
