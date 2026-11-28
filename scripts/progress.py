"""Resumable crawl progress: the set of board keys already fetched this run.

A board key is "<vendor>:<token>". Stored as a JSON list. A missing or corrupt
file reads as an empty set (never raises), so a crashed crawl can simply re-run
and skip what it already did.
"""
import json
from pathlib import Path


def load_done(path):
    try:
        return set(json.loads(Path(path).read_text()))
    except Exception:  # noqa: BLE001 - missing/corrupt/unreadable -> start fresh
        return set()


def mark_done(path, key):
    done = load_done(path)
    done.add(key)
    Path(path).write_text(json.dumps(sorted(done)))


def reset(path):
    p = Path(path)
    if p.exists():
        p.unlink()
