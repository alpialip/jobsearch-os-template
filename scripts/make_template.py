#!/usr/bin/env python3
"""Build a clean, shareable template tree from this repo — NON-DESTRUCTIVELY.

The owner's real ``profile/*.yaml``/``master_cv.md``, ``config/targeting.yaml``,
``config/companies.yaml``, the tracker database, scraped ``jobs/`` and
``applications/`` folders are NEVER read into the output. Only an explicit
allowlist is copied — the shared engine, prompts, commands, CV templates, CI, and
the fictional sample — and the per-user files are written as empty stubs (filled
later by ``/onboard``). The output is what a fresh public template repo is built
from; this repo and its git history are left untouched. See design spec 6.9.

Usage: python scripts/make_template.py [dest]   # default: out/template
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUBS = ROOT / "templates" / "stubs"

# Directories copied wholesale: (rel, suffix allowlist or None, dir names to skip).
_DIR_COPIES = [
    ("scripts", (".py",), {"__pycache__"}),
    ("prompts", None, set()),
    (".claude/commands", None, set()),
    (".github", None, set()),
    ("profile/example", None, set()),
]
# Single files copied as-is (only the de-personalised, data-free ones).
_FILES = [
    "CLAUDE.md", "AGENTS.md", "README.md", "requirements.txt",
    ".env.example", ".gitignore",
    "config/settings.yaml", "templates/cv.css", "templates/cv_template.md",
]
# Per-user files written as empty-but-shaped stubs instead of the owner's data.
_STUBS = [
    "profile/identity.yaml", "profile/evidence.yaml", "profile/master_cv.md",
    "config/targeting.yaml", "config/companies.yaml",
]
# Shared files replaced with a template-appropriate version (copied from templates/stubs,
# overwriting the owner's copy). /morning ships portable + on-demand, without the owner's
# unattended cron apparatus (ops/, the tool-fence, .venv paths) — see spec 8.1.
_OVERRIDES = [".claude/commands/morning.md"]
# Empty tracked runtime dirs.
_KEEP = ["jobs/.gitkeep", "applications/.gitkeep"]


def _copy_file(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def _copy_dir(src, dst, suffixes, skip):
    for p in src.rglob("*"):
        if any(part in skip for part in p.relative_to(src).parts):
            continue
        if p.is_file() and (suffixes is None or p.suffix in suffixes):
            _copy_file(p, dst / p.relative_to(src))


def build_template(dest):
    """Assemble the clean template tree under `dest` (replacing it if present)."""
    dest = Path(dest)
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    for rel, suffixes, skip in _DIR_COPIES:
        src = ROOT / rel
        if src.exists():
            _copy_dir(src, dest / rel, suffixes, skip)
    for rel in _FILES:
        src = ROOT / rel
        if src.exists():
            _copy_file(src, dest / rel)
    for rel in _STUBS + _OVERRIDES:
        _copy_file(STUBS / rel, dest / rel)
    for rel in _KEEP:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        (dest / rel).write_text("")
    return dest


def main():
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "out" / "template"
    out = build_template(dest)
    print(f"template built at {out}")


if __name__ == "__main__":
    main()
