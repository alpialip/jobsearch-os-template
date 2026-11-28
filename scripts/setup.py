#!/usr/bin/env python3
"""In-repo bootstrap for the job-search pipeline.

`bootstrap(root)` is idempotent: it creates `.env` from `.env.example` only if
`.env` is absent (never overwriting a configured one), ensures `tracker.db`
exists with its schema (existing rows are kept), and reports which optional
Python dependencies are missing. The `/setup` command runs this and walks the
user through the one external step the script cannot do (creating the venv and
installing requirements).
"""
import importlib.util
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

# Optional runtime deps the pipeline uses; reported if missing so /setup can
# tell the user to install requirements. Not imported here, only probed.
OPTIONAL_DEPS = ("yaml", "requests", "defusedxml", "markdown")
MIN_PYTHON = (3, 10)


def bootstrap(root):
    """Bootstrap the repo at `root`. Returns a report dict. Idempotent."""
    root = Path(root)
    env = root / ".env"
    example = root / ".env.example"
    env_created = False
    if not env.exists() and example.exists():
        shutil.copyfile(example, env)
        env_created = True

    import tracker  # noqa: E402  (bare import per repo convention)
    db_path = root / "tracker.db"
    con = tracker.init_db(db_path)
    con.close()

    missing_deps = [m for m in OPTIONAL_DEPS if importlib.util.find_spec(m) is None]

    return {
        "env_created": env_created,
        "db_path": str(db_path),
        "python_ok": sys.version_info >= MIN_PYTHON,
        "missing_deps": missing_deps,
    }


def main():
    rep = bootstrap(ROOT)
    print("Setup report")
    print(f"  .env created:   {rep['env_created']}")
    print(f"  tracker.db:     {rep['db_path']}")
    print(f"  Python >= {'.'.join(map(str, MIN_PYTHON))}:  {rep['python_ok']} (running {sys.version.split()[0]})")
    if rep["missing_deps"]:
        print(f"  Missing deps:   {', '.join(rep['missing_deps'])}")
        print("  -> install them with: pip install -r requirements.txt")
    else:
        print("  Missing deps:   none")


if __name__ == "__main__":
    main()
