#!/usr/bin/env python3
"""Fetch PM postings from the company boards in config/companies.yaml (+ aggregators),
pre-filter by title/location/language, write jobs/<job_id>.json, upsert into tracker.db.

Scoring is NOT done here — that is Claude's job (prompts/score.md) in the /scan command.
This script only does the cheap, deterministic part.

  python scripts/scan.py              # fetch + filter + write + tracker upsert
  python scripts/scan.py --dry-run    # fetch + filter, print only
  python scripts/scan.py --days 30    # keep postings up to N days old (default: config backlog_days)
  python scripts/scan.py --only greenhouse
"""
import argparse, hashlib, html, json, re, sys, datetime as dt
from pathlib import Path
import requests, yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import tracker  # noqa: E402
from filters import title_ok, location_ok, language_ok, lang_required_flag  # noqa: E402
from fetching import fetch_json, fetch_text  # noqa: E402
from vendors import (  # noqa: E402
    parse_workable, parse_recruitee, parse_personio, parse_smartrecruiters,
)
from progress import load_done, mark_done, reset  # noqa: E402
from targeting import load_targeting  # noqa: E402

PROGRESS = ROOT / ".crawl_progress.json"

CFG = load_targeting(ROOT / "config/targeting.yaml")
BOARDS = yaml.safe_load((ROOT / "config/companies.yaml").read_text()) or {}

# Built-in aggregator endpoint (fixed public JSON API, no key). Used when
# companies.yaml omits the `aggregators` block — e.g. a fresh template — so the
# first /scan still has a zero-config source instead of a KeyError.
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"


def arbeitnow_url(boards):
    """arbeitnow aggregator URL from companies.yaml, else the built-in default."""
    return ((boards or {}).get("aggregators") or {}).get("arbeitnow") or ARBEITNOW_URL
UA = {"User-Agent": "jobsearch-os/0.1 (personal job search; contact via application form)"}
TIMEOUT = 20

TAG_RE = re.compile(r"<[^>]+>")
def strip_html(s): return html.unescape(TAG_RE.sub(" ", s or "")).replace("\xa0", " ")
def squash(s): return re.sub(r"\s+", " ", s or "").strip()

def job_id(source, company, ext_id, url):
    base = f"{source}|{company}|{ext_id or url}".lower()
    return hashlib.sha1(base.encode()).hexdigest()[:10]

# ---------- fetchers ----------
def fetch_greenhouse(company, token):
    r = requests.get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs", params={"content": "true"}, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    for j in r.json().get("jobs", []):
        yield dict(source="greenhouse", company=company, ext_id=str(j.get("id")), title=j.get("title", ""),
                   location=(j.get("location") or {}).get("name", ""), url=j.get("absolute_url"),
                   posted_at=(j.get("updated_at") or "")[:10], jd=squash(strip_html(j.get("content", ""))))

def fetch_ashby(company, token):
    r = requests.get(f"https://api.ashbyhq.com/posting-api/job-board/{token}", params={"includeCompensation": "true"}, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    for j in r.json().get("jobs", []):
        loc = j.get("location") or ""
        if j.get("isRemote"): loc += " (Remote)"
        yield dict(source="ashby", company=company, ext_id=j.get("id"), title=j.get("title", ""), location=loc,
                   url=j.get("jobUrl") or j.get("applyUrl"), posted_at=(j.get("publishedAt") or "")[:10],
                   jd=squash(j.get("descriptionPlain") or strip_html(j.get("descriptionHtml", ""))))

def fetch_lever(company, token):
    r = requests.get(f"https://api.lever.co/v0/postings/{token}", params={"mode": "json"}, headers=UA, timeout=TIMEOUT)
    r.raise_for_status()
    for j in r.json():
        cats = j.get("categories") or {}
        ts = j.get("createdAt"); posted = dt.datetime.fromtimestamp(ts / 1000, dt.timezone.utc).date().isoformat() if ts else ""
        yield dict(source="lever", company=company, ext_id=j.get("id"), title=j.get("text", ""),
                   location=cats.get("location", ""), url=j.get("hostedUrl"), posted_at=posted,
                   jd=squash(j.get("descriptionPlain") or strip_html(j.get("description", ""))))

def fetch_arbeitnow(url):
    page = 1
    while page <= 5:
        r = requests.get(url, params={"page": page}, headers=UA, timeout=TIMEOUT); r.raise_for_status()
        data = r.json(); items = data.get("data", [])
        if not items: break
        for j in items:
            yield dict(source="arbeitnow", company=j.get("company_name", ""), ext_id=j.get("slug"), title=j.get("title", ""),
                       location=j.get("location", ""), url=j.get("url"),
                       posted_at=dt.datetime.fromtimestamp(j["created_at"], dt.timezone.utc).date().isoformat() if j.get("created_at") else "",
                       jd=squash(strip_html(j.get("description", ""))))
        if not (data.get("links") or {}).get("next"): break
        page += 1

def fetch_workable(company, token):
    data = fetch_json(f"https://apply.workable.com/api/v1/widget/accounts/{token}", params={"details": "true"})
    return parse_workable(data, company)

def fetch_recruitee(company, token):
    data = fetch_json(f"https://{token}.recruitee.com/api/offers/")
    return parse_recruitee(data, company)

def fetch_smartrecruiters(company, token):
    # SmartRecruiters paginates (offset/limit/totalFound); page through all of it.
    out, offset = [], 0
    for _ in range(50):  # hard cap ~5000 postings per board
        data = fetch_json(f"https://api.smartrecruiters.com/v1/companies/{token}/postings",
                          params={"limit": 100, "offset": offset})
        out.extend(parse_smartrecruiters(data, company))
        content = (data or {}).get("content") or []
        offset += len(content)
        if not content or offset >= ((data or {}).get("totalFound") or 0):
            break
    return out

def fetch_personio(company, token):
    xml = fetch_text(f"https://{token}.jobs.personio.de/xml")
    return parse_personio(xml, company, token)

FETCHERS = {
    "greenhouse": fetch_greenhouse, "ashby": fetch_ashby, "lever": fetch_lever,
    "workable": fetch_workable, "recruitee": fetch_recruitee,
    "personio": fetch_personio, "smartrecruiters": fetch_smartrecruiters,
}

# ---------- main ----------
def shortlist(jobs, cap):
    """Return at most `cap` jobs, newest posted_at first (stable); cap <= 0 means
    no cap. Bounds how many the agent deep-scores per run so a big backlog does
    not blow a lower-tier subscription's rate limit."""
    ordered = sorted(jobs, key=lambda j: j.get("posted_at") or "", reverse=True)
    return ordered if cap <= 0 else ordered[:cap]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--days", type=int, default=CFG["thresholds"]["backlog_days"])
    ap.add_argument("--only", choices=list(FETCHERS) + ["arbeitnow"])
    ap.add_argument("--resume", action="store_true", help="skip boards already fetched (progress in .crawl_progress.json)")
    a = ap.parse_args()
    done = load_done(PROGRESS) if a.resume else set()
    if a.resume and done:
        print(f"resume: skipping {len(done)} boards already fetched; delete {PROGRESS.name} for a fresh crawl")
    cutoff = (dt.date.today() - dt.timedelta(days=a.days)).isoformat()
    excluded = {c.lower() for c in CFG["exclusions"]["companies"]}
    kept, errors, raw_count = [], [], 0

    def consider(j):
        nonlocal raw_count
        raw_count += 1
        if j["company"].lower() in excluded: return
        if not title_ok(j["title"], CFG): return
        if not location_ok(j["location"], CFG, jd=j["jd"]): return
        if j["posted_at"] and j["posted_at"] < cutoff: return
        if not language_ok(j["title"] + " " + j["jd"], CFG): return
        j["german_required_flag"] = lang_required_flag(j["jd"], CFG)
        j["job_id"] = job_id(j["source"], j["company"], j["ext_id"], j["url"])
        kept.append(j)

    for vendor, fn in FETCHERS.items():
        if a.only and a.only != vendor: continue
        for b in BOARDS.get(vendor, []) or []:
            key = f"{vendor}:{b['token']}"
            if a.resume and key in done: continue
            try:
                for j in fn(b["company"], b["token"]): consider(j)
                if a.resume: mark_done(PROGRESS, key)
            except Exception as e:
                errors.append(f"{vendor}/{b['company']}: {type(e).__name__} {str(e)[:80]}")
    if not a.only or a.only == "arbeitnow":
        try:
            for j in fetch_arbeitnow(arbeitnow_url(BOARDS)): consider(j)
        except Exception as e:
            errors.append(f"arbeitnow: {type(e).__name__} {str(e)[:80]}")

    # the crawl reached the end: clear resume state so the next run is a full
    # fresh crawl (the progress file only exists to finish an interrupted one).
    if a.resume:
        reset(PROGRESS)

    # dedupe by (company, title) keeping the newest
    seen, uniq = {}, []
    for j in sorted(kept, key=lambda x: x["posted_at"], reverse=True):
        k = (j["company"].lower().strip(), re.sub(r"\s+", " ", j["title"]).lower().strip())
        if k in seen: continue
        seen[k] = 1; uniq.append(j)

    new_ids = []
    if not a.dry_run:
        (ROOT / "jobs").mkdir(exist_ok=True); c = tracker.conn()
        for j in uniq:
            p = ROOT / "jobs" / f"{j['job_id']}.json"
            if not p.exists(): p.write_text(json.dumps(j, ensure_ascii=False, indent=2))
            if tracker.upsert_job(c, j): new_ids.append(j["job_id"])
        c.commit()

    print(f"fetched {raw_count} postings, kept {len(uniq)} matching target, new {len(new_ids) if not a.dry_run else '(dry)'}")
    for j in uniq:
        flag = " [DE?]" if j["german_required_flag"] else ""
        mark = "*" if j["job_id"] in new_ids else " "
        print(f"{mark} {j['posted_at'] or '????-??-??'}  {j['company'][:22]:<22} {j['title'][:60]:<60} {j['job_id']}{flag}")
    if errors:
        print("\nerrors:"); print("\n".join(" - " + e for e in errors))
    if new_ids:
        print("\nNEW_JOB_IDS=" + ",".join(new_ids))

    # Bound how many the agent deep-scores this run (lower-tier rate limits).
    cap = CFG["thresholds"].get("score_cap_per_run", 25)
    pool = uniq if a.dry_run else [j for j in uniq if j["job_id"] in new_ids]
    picked = shortlist(pool, cap)
    if picked:
        print(f"\nSCORE_NOW ({len(picked)} of {len(pool)}, cap {cap}): " + ",".join(j["job_id"] for j in picked))

if __name__ == "__main__": main()
