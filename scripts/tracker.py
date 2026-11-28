#!/usr/bin/env python3
"""SQLite tracker — single source of truth for jobs and applications.

Usage:
  python scripts/tracker.py init
  python scripts/tracker.py upsert-job  <job.json>
  python scripts/tracker.py set-score   <job_id> <score> <decision> "<why>"
  python scripts/tracker.py set-score   <job_id> --from-score-json   # reads applications/<job_id>/score.json
  python scripts/tracker.py set-status  <job_id> <status> ["note"]
  python scripts/tracker.py list [--status STATUS] [--min-score N]
  python scripts/tracker.py digest
  python scripts/tracker.py followups [--days 7]
  python scripts/tracker.py mark-followed-up <job_id>
  python scripts/tracker.py already-applied "<company>" [--days 180]
  python scripts/tracker.py set-status  <job_id> <status> ["note"] --only-if-to-review
  python scripts/tracker.py status      <job_id>
  python scripts/tracker.py morning-queue
  python scripts/tracker.py unscored                       # new jobs with no score yet (not history imports)
  python scripts/tracker.py queue-done  <job_id>
  python scripts/tracker.py repeat-check <job_id> [--days 180]   # already-applied for that job's company

Statuses: new → scored → tailored → screened → ready → submitted → screening → interview → offer
          | rejected | withdrawn | skipped
"""
import argparse, json, os, re, sqlite3, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "tracker.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  job_id TEXT PRIMARY KEY,
  source TEXT, company TEXT, title TEXT, url TEXT, location TEXT,
  posted_at TEXT, first_seen TEXT, last_seen TEXT, seen_count INTEGER DEFAULT 1,
  score INTEGER, decision TEXT, why TEXT,
  status TEXT DEFAULT 'new', status_updated TEXT, note TEXT
);
CREATE TABLE IF NOT EXISTS applications (
  job_id TEXT PRIMARY KEY REFERENCES jobs(job_id),
  cv_path TEXT, submitted_at TEXT, followup_due TEXT, followed_up_at TEXT,
  response TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, at TEXT, kind TEXT, detail TEXT
);
CREATE TABLE IF NOT EXISTS tailor_queue (job_id TEXT PRIMARY KEY, queued_at TEXT NOT NULL, processed_at TEXT);
"""

# Statuses the unattended morning run may still act on. Anything else means the user moved the job.
TO_REVIEW = ("new", "scored", "tailored", "screened")
MORNING_PICK = ("new", "scored", "tailored")
MORNING_STATUSES = ("tailored", "screened")      # the only statuses the morning run may set
DECISIONS = ("apply", "maybe", "skip", "reject")
JOB_ID_RE = re.compile(r"[a-z0-9-]{1,40}")        # always used with fullmatch

class ScoreFileError(Exception):
    pass

def read_score_json(job_id):
    """(score, decision, why) from applications/<job_id>/score.json, validated."""
    if not JOB_ID_RE.fullmatch(job_id or ""):
        raise ScoreFileError(f"invalid job id {job_id!r}")
    path = Path(DB).parent / "applications" / job_id / "score.json"
    try:
        data = json.loads(path.read_text())
    except FileNotFoundError:
        raise ScoreFileError(f"missing {path}")
    except (OSError, ValueError) as e:
        raise ScoreFileError(f"unreadable {path}: {e}")
    if not isinstance(data, dict):
        raise ScoreFileError(f"{path}: not a JSON object")
    score, decision, why = data.get("score"), data.get("decision"), data.get("why")
    if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 100:
        raise ScoreFileError(f"{path}: score must be an integer 0-100, got {score!r}")
    if decision not in DECISIONS:
        raise ScoreFileError(f"{path}: decision must be one of {'|'.join(DECISIONS)}, got {decision!r}")
    if not isinstance(why, str) or not why.strip():
        raise ScoreFileError(f"{path}: why must be a non-empty string")
    return score, decision, why.strip()

def now(): return dt.datetime.now().isoformat(timespec="seconds")
def today(): return dt.date.today().isoformat()

def init_db(path):
    """Connect to the SQLite file at `path`, apply SCHEMA (idempotent via
    CREATE TABLE IF NOT EXISTS), and return the connection with a Row factory."""
    c = sqlite3.connect(path); c.row_factory = sqlite3.Row
    c.executescript(SCHEMA); return c

def conn():
    return init_db(DB)

def log(c, job_id, kind, detail=""):
    c.execute("INSERT INTO events(job_id, at, kind, detail) VALUES (?,?,?,?)", (job_id, now(), kind, detail))

def upsert_job(c, j):
    row = c.execute("SELECT job_id, seen_count FROM jobs WHERE job_id=?", (j["job_id"],)).fetchone()
    if row:
        c.execute("UPDATE jobs SET last_seen=?, seen_count=seen_count+1 WHERE job_id=?", (today(), j["job_id"]))
        return False
    c.execute("""INSERT INTO jobs(job_id, source, company, title, url, location, posted_at, first_seen, last_seen, status, status_updated)
                 VALUES (?,?,?,?,?,?,?,?,?,'new',?)""",
              (j["job_id"], j.get("source"), j.get("company"), j.get("title"), j.get("url"),
               j.get("location"), j.get("posted_at"), today(), today(), now()))
    log(c, j["job_id"], "seen", j.get("url", ""))
    return True

def set_score(c, job_id, score, decision, why, only_if=None):
    """Moves the job to 'scored'. With only_if, the UPDATE only applies while the job's status is in
    only_if (checked atomically in the same statement); returns False when it did not apply."""
    q = "UPDATE jobs SET score=?, decision=?, why=?, status='scored', status_updated=? WHERE job_id=?"
    p = [int(score), decision, why, now(), job_id]
    if only_if:
        q += f" AND status IN ({','.join('?' * len(only_if))})"; p += list(only_if)
    cur = c.execute(q, p)
    if only_if and cur.rowcount == 0:
        return False
    log(c, job_id, "scored", f"{score} {decision}: {why}")
    return True

def set_status(c, job_id, status, note="", only_if_to_review=False):
    """Returns False only when only_if_to_review is set and the job has left TO_REVIEW (or is unknown)."""
    q = "UPDATE jobs SET status=?, status_updated=?, note=COALESCE(?, note) WHERE job_id=?"
    p = [status, now(), note or None, job_id]
    if only_if_to_review:
        q += f" AND status IN ({','.join('?' * len(TO_REVIEW))})"; p += TO_REVIEW
    cur = c.execute(q, p)
    if only_if_to_review and cur.rowcount == 0:
        return False
    if status == "submitted":
        due = (dt.date.today() + dt.timedelta(days=7)).isoformat()
        c.execute("""INSERT INTO applications(job_id, submitted_at, followup_due) VALUES (?,?,?)
                     ON CONFLICT(job_id) DO NOTHING""",
                  (job_id, now(), due))
    log(c, job_id, "status", f"{status} {note}".strip())
    return True

def get_status(c, job_id):
    row = c.execute("SELECT status FROM jobs WHERE job_id=?", (job_id,)).fetchone()
    return row["status"] if row else None

def morning_queue(c):
    """Job ids the morning run should tailor, best score first. applications/ sits next to the DB."""
    apps = Path(DB).parent / "applications"
    rows = c.execute(f"""SELECT job_id FROM jobs
                         WHERE status IN ({','.join('?' * len(MORNING_PICK))})
                           AND (decision='apply'
                                OR job_id IN (SELECT job_id FROM tailor_queue WHERE processed_at IS NULL))
                         ORDER BY score DESC, job_id""", MORNING_PICK).fetchall()
    return [r["job_id"] for r in rows if not (apps / r["job_id"] / "screen.md").exists()]

def unscored(c):
    """Jobs still waiting for a score: status 'new', no score, not a history import. Covers the backlog
    and jobs a failed morning run left unscored."""
    rows = c.execute("""SELECT job_id FROM jobs
                        WHERE status='new' AND score IS NULL AND COALESCE(source, '') <> 'email-history'
                        ORDER BY first_seen, job_id""").fetchall()
    return [r["job_id"] for r in rows]

def queue_done(c, job_id):
    cur = c.execute("UPDATE tailor_queue SET processed_at=? WHERE job_id=? AND processed_at IS NULL", (now(), job_id))
    return cur.rowcount > 0

def mark_followed_up(c, job_id):
    cur = c.execute("UPDATE applications SET followed_up_at=? WHERE job_id=?", (now(), job_id))
    if cur.rowcount == 0: return False
    log(c, job_id, "followed-up"); return True

def followups(c, days=7, today_=None):
    # Local date from Python (sqlite's 'now' is UTC); submitted_at is a local naive timestamp.
    cutoff = ((today_ or dt.date.today()) - dt.timedelta(days=days)).isoformat()
    return c.execute("""SELECT j.company, j.title, j.job_id, a.submitted_at FROM applications a JOIN jobs j USING(job_id)
                        WHERE j.status='submitted' AND a.followed_up_at IS NULL AND a.response IS NULL
                          AND date(a.submitted_at) <= ?""", (cutoff,)).fetchall()

def already_applied(c, company, days=180):
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    return c.execute("""SELECT j.job_id, j.title, a.submitted_at FROM jobs j JOIN applications a USING(job_id)
                        WHERE lower(trim(j.company))=lower(trim(?)) AND a.submitted_at >= ?""", (company, since)).fetchall()

def list_jobs(c, status=None, min_score=None):
    q, p = "SELECT job_id, company, title, score, decision, status, first_seen, url FROM jobs WHERE 1=1", []
    if status: q += " AND status=?"; p.append(status)
    if min_score is not None: q += " AND score>=?"; p.append(min_score)
    q += " ORDER BY score DESC, first_seen DESC"
    return c.execute(q, p).fetchall()

def digest(c):
    out = []
    new = c.execute("SELECT * FROM jobs WHERE status='scored' AND decision='apply' ORDER BY score DESC").fetchall()
    out.append(f"## Ready to tailor ({len(new)})")
    for r in new: out.append(f"- {r['score']:>3}  {r['company']} — {r['title']}  [{r['job_id']}]  {r['why'] or ''}")
    pend = c.execute("SELECT * FROM jobs WHERE status='ready' ORDER BY score DESC").fetchall()
    out.append(f"\n## Awaiting your approval to submit ({len(pend)})")
    for r in pend: out.append(f"- {r['score']:>3}  {r['company']} — {r['title']}  [{r['job_id']}]")
    fu = c.execute("""SELECT j.company, j.title, j.job_id, a.followup_due FROM applications a JOIN jobs j USING(job_id)
                      WHERE j.status='submitted' AND a.followed_up_at IS NULL AND a.response IS NULL AND a.followup_due <= ?""", (today(),)).fetchall()
    out.append(f"\n## Follow-ups due ({len(fu)})")
    for r in fu: out.append(f"- {r['company']} — {r['title']}  [{r['job_id']}]  due {r['followup_due']}")
    maybe = c.execute("SELECT count(*) n FROM jobs WHERE decision='maybe'").fetchone()["n"]
    counts = c.execute("SELECT status, count(*) n FROM jobs GROUP BY status").fetchall()
    out.append(f"\n## Pipeline: " + ", ".join(f"{r['status']} {r['n']}" for r in counts) + f"; maybe-band {maybe}")
    return "\n".join(out)

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    s = sub.add_parser("upsert-job"); s.add_argument("path")
    s = sub.add_parser("set-score"); s.add_argument("job_id")
    s.add_argument("score", nargs="?"); s.add_argument("decision", nargs="?"); s.add_argument("why", nargs="?")
    s.add_argument("--from-score-json", action="store_true")
    s = sub.add_parser("set-status"); s.add_argument("job_id"); s.add_argument("status"); s.add_argument("note", nargs="?", default="")
    s.add_argument("--only-if-to-review", action="store_true")
    s = sub.add_parser("list"); s.add_argument("--status"); s.add_argument("--min-score", type=int)
    sub.add_parser("digest")
    s = sub.add_parser("followups"); s.add_argument("--days", type=int, default=7)
    s = sub.add_parser("mark-followed-up"); s.add_argument("job_id")
    s = sub.add_parser("already-applied"); s.add_argument("company"); s.add_argument("--days", type=int, default=180)
    s = sub.add_parser("status"); s.add_argument("job_id")
    sub.add_parser("morning-queue")
    sub.add_parser("unscored")
    s = sub.add_parser("queue-done"); s.add_argument("job_id")
    s = sub.add_parser("repeat-check"); s.add_argument("job_id"); s.add_argument("--days", type=int, default=180)
    a = ap.parse_args()
    # The unattended morning run (MORNING_RUN=1, set by ops/morning.sh) may only move jobs that are
    # still in review, and never records submissions/follow-ups or hand-imports jobs.
    if a.cmd == "set-score":
        if a.from_score_json and any(x is not None for x in (a.score, a.decision, a.why)):
            ap.error("set-score: give either --from-score-json or <score> <decision> <why>, not both")
        if not a.from_score_json and None in (a.score, a.decision, a.why):
            ap.error("set-score: needs <score> <decision> <why> (or --from-score-json)")
    if os.environ.get("MORNING_RUN") == "1":
        refused = None
        if a.cmd in ("mark-followed-up", "upsert-job"):
            refused = f"'{a.cmd}' is not allowed in the morning run"
        elif a.cmd == "set-status" and not a.only_if_to_review:
            refused = "'set-status' needs --only-if-to-review in the morning run"
        elif a.cmd == "set-status" and a.status not in MORNING_STATUSES:
            refused = f"the morning run may only set status {' or '.join(MORNING_STATUSES)}, not {a.status!r}"
        elif a.cmd == "set-score" and not a.from_score_json:
            refused = "the morning run must use 'set-score <job_id> --from-score-json'"
        if refused:
            print(f"tracker: {refused}", file=sys.stderr); sys.exit(2)
    c = conn()
    if a.cmd == "init": print(f"ok {DB}")
    elif a.cmd == "upsert-job":
        j = json.loads(Path(a.path).read_text()); print("inserted" if upsert_job(c, j) else "seen-again", j["job_id"])
    elif a.cmd == "set-score":
        if a.from_score_json:
            try:
                score, decision, why = read_score_json(a.job_id)
            except ScoreFileError as e:
                print(f"tracker: {e}", file=sys.stderr); sys.exit(1)
            if get_status(c, a.job_id) is None:
                print(f"tracker: unknown job {a.job_id}", file=sys.stderr); sys.exit(1)
            # set_score moves the job to 'scored'; the morning run must not pull back a job the user moved.
            # The status check is part of the UPDATE, so a dashboard change in between cannot slip through.
            guard = ("new", "scored") if os.environ.get("MORNING_RUN") == "1" else None
            if not set_score(c, a.job_id, score, decision, why, only_if=guard):
                print("skipped"); c.commit(); return
        else:
            set_score(c, a.job_id, a.score, a.decision, a.why)
        print("ok")
    elif a.cmd == "set-status":
        print("ok" if set_status(c, a.job_id, a.status, a.note, a.only_if_to_review) else "skipped")
    elif a.cmd == "status":
        st = get_status(c, a.job_id)
        if st is None: print(f"unknown job {a.job_id}"); sys.exit(1)
        print(st)
    elif a.cmd == "morning-queue":
        for jid in morning_queue(c): print(jid)
    elif a.cmd == "unscored":
        for jid in unscored(c): print(jid)
    elif a.cmd == "queue-done": print("ok" if queue_done(c, a.job_id) else "none")
    elif a.cmd == "repeat-check":
        row = c.execute("SELECT company FROM jobs WHERE job_id=?", (a.job_id,)).fetchone()
        if row is None: print(f"unknown job {a.job_id}"); sys.exit(1)
        rows = [r for r in already_applied(c, row["company"] or "", a.days) if r["job_id"] != a.job_id]
        print("\n".join(f"{r['title']} on {r['submitted_at'][:10]} [{r['job_id']}]" for r in rows) or "none")
    elif a.cmd == "list":
        for r in list_jobs(c, a.status, a.min_score):
            print(f"{r['score'] if r['score'] is not None else '  -':>3}  {r['status']:<9} {r['company']} — {r['title']}  [{r['job_id']}]")
    elif a.cmd == "digest": print(digest(c))
    elif a.cmd == "mark-followed-up":
        if mark_followed_up(c, a.job_id): print("ok")
        else: print(f"no application for {a.job_id}"); sys.exit(1)
    elif a.cmd == "followups":
        for r in followups(c, a.days):
            print(f"- {r['company']} — {r['title']} [{r['job_id']}] submitted {r['submitted_at'][:10]}")
    elif a.cmd == "already-applied":
        rows = already_applied(c, a.company, a.days)
        print("\n".join(f"{r['title']} on {r['submitted_at'][:10]} [{r['job_id']}]" for r in rows) or "none")
    c.commit()

if __name__ == "__main__": main()
