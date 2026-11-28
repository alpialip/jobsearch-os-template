#!/usr/bin/env python3
"""Validate that a user's profile is well-formed and consumable by the
scoring and tailoring prompts.

`validate_profile(identity, evidence)` returns a list of human-readable error
strings (empty means valid). `load_profile(root)` reads `identity.yaml` and
`evidence.yaml` from `root` and validates them, turning a missing or unparseable
file into an error string rather than an exception. This is the gate `/onboard`
must pass before it can declare success: a profile that fails here would make
`/tailor` produce a broken or empty CV.
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def _nonempty_str(v):
    return isinstance(v, str) and v.strip() != ""


def validate_profile(identity, evidence):
    """Return a list of error strings; empty list means the profile is valid."""
    errors = []

    # --- identity ---
    if not isinstance(identity, dict):
        errors.append("identity: must be a mapping")
        identity = {}
    name = identity.get("name")
    has_name = False
    if _nonempty_str(name):
        has_name = True
    elif isinstance(name, dict):
        if _nonempty_str(name.get("full")):
            has_name = True
        elif _nonempty_str(name.get("first")) and _nonempty_str(name.get("last")):
            has_name = True
    if not has_name:
        errors.append("identity.name: need name.full, or name.first and name.last")

    contact = identity.get("contact")
    if not isinstance(contact, dict):
        errors.append("identity.contact: must be a mapping with email, city, country")
        contact = {}
    for field in ("email", "city", "country"):
        if not _nonempty_str(contact.get(field)):
            errors.append(f"identity.contact.{field}: missing or empty")

    if not _nonempty_str(identity.get("headline")):
        errors.append("identity.headline: missing or empty")

    # --- evidence ---
    if not isinstance(evidence, dict):
        errors.append("evidence: must be a mapping")
        return errors

    variants = evidence.get("summary_variants")
    if not isinstance(variants, dict) or not variants:
        errors.append("evidence.summary_variants: must be a non-empty mapping")

    employers = evidence.get("employers")
    employer_ids = set()
    if not isinstance(employers, list) or not employers:
        errors.append("evidence.employers: must be a non-empty list")
    else:
        for i, emp in enumerate(employers):
            if not isinstance(emp, dict):
                errors.append(f"evidence.employers[{i}]: must be a mapping")
                continue
            eid = emp.get("id")
            if not _nonempty_str(eid):
                errors.append(f"evidence.employers[{i}]: missing id")
            elif eid in employer_ids:
                errors.append(
                    f"evidence.employers[{i}]: duplicate id '{eid}' — each employer needs a unique id"
                )
            else:
                employer_ids.add(eid)
            if not _nonempty_str(emp.get("name")):
                errors.append(f"evidence.employers[{i}] ({emp.get('id', '?')}): missing name")

    achievements = evidence.get("achievements")
    if not isinstance(achievements, list) or not achievements:
        errors.append("evidence.achievements: must be a non-empty list")
    else:
        for i, ach in enumerate(achievements):
            if not isinstance(ach, dict):
                errors.append(f"evidence.achievements[{i}]: must be a mapping")
                continue
            aid = ach.get("id") if _nonempty_str(ach.get("id")) else f"index {i}"
            if not _nonempty_str(ach.get("id")):
                errors.append(f"evidence.achievements[{i}]: missing id")
            emp_ref = ach.get("employer")
            if not _nonempty_str(emp_ref):
                errors.append(f"evidence.achievements[{aid}]: missing employer")
            elif employer_ids and emp_ref not in employer_ids:
                errors.append(
                    f"evidence.achievements[{aid}]: employer '{emp_ref}' matches no employers[].id"
                )
            strength = ach.get("strength")
            if isinstance(strength, bool) or not isinstance(strength, int) or not 1 <= strength <= 5:
                errors.append(f"evidence.achievements[{aid}]: strength must be an int 1..5, got {strength!r}")
            for field in ("situation", "action", "result"):
                if not _nonempty_str(ach.get(field)):
                    errors.append(f"evidence.achievements[{aid}]: {field} missing or empty")

    return errors


def _read_yaml(path):
    """Return (data, error_or_None). A missing or unparseable file becomes an error string."""
    try:
        with open(path) as fh:
            return yaml.safe_load(fh), None
    except (OSError, yaml.YAMLError) as e:
        return None, f"{path.name}: cannot read or parse ({e})"


def load_profile(root):
    """Read identity.yaml + evidence.yaml under `root`, validate, and return
    (identity, evidence, errors). File problems become error strings, not exceptions."""
    root = Path(root)
    errors = []
    identity, err = _read_yaml(root / "identity.yaml")
    if err:
        errors.append(err)
        identity = {}
    evidence, err = _read_yaml(root / "evidence.yaml")
    if err:
        errors.append(err)
        evidence = {}
    errors.extend(validate_profile(identity, evidence))
    return identity, evidence, errors


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "profile"
    _, _, errors = load_profile(root)
    if errors:
        print(f"Profile at {root} has {len(errors)} problem(s):")
        for e in errors:
            print(f"  - {e}")
        sys.exit(1)
    print(f"Profile at {root} is valid.")


if __name__ == "__main__":
    main()
