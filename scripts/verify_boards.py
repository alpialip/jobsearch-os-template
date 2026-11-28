#!/usr/bin/env python3
"""Check every board token in config/companies.yaml via vendors.verify_board.
Prints OK / BAD and posting counts. Run after setup and whenever you add boards.

  python scripts/verify_boards.py
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from vendors import BOARD, verify_board  # noqa: E402


def main():
    boards = yaml.safe_load((ROOT / "config/companies.yaml").read_text())
    bad = []
    for vendor in BOARD:
        for b in boards.get(vendor, []) or []:
            res = verify_board(vendor, b["token"])
            if res["ok"]:
                print(f"OK   {vendor:<15} {b['company']:<18} {res['count']} postings")
            else:
                print(f"BAD  {vendor:<15} {b['company']:<18} status={res['status']} token={b['token']}")
                bad.append((vendor, b["company"]))
    print(f"\n{len(bad)} boards need attention:" if bad else "\nall boards OK")
    for v, c in bad:
        print(f" - {v}/{c}: find the real token (careers page / network tab) and fix config/companies.yaml, or /discover it")


if __name__ == "__main__":
    main()
