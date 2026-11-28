"""Validated targeting-config loader.

`config/targeting.yaml` is the per-user scoring contract: the title/location/
language filters the engine reads, plus the agent-facing rubric data
(seniority bands, boosts, penalties, company tiers). This loader deep-merges
the user's file over a generic knowledge-work default (so a sparse config
still works and the agent never hits a missing section), and — unlike the
feature-toggle settings loader — raises instead of silently defaulting on a
broken file. A silently-empty scoring config would make every scan score
nothing with no error, the invisible-failure trap we document elsewhere; a
loud TargetingError is the safe failure.
"""
import copy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "config" / "targeting.yaml"

# Generic, non-Product-Manager defaults. Every section the engine (filters,
# scan) or the agent-facing rubric relies on is present here, so a user config
# may omit any of them.
DEFAULTS = {
    "location": {"must_match_any": [], "remote_regions": [], "reject_if_only": [], "hybrid_ok": True},
    "language": {"jd_language": None, "reject_if_requires": [], "tolerate": []},
    "titles": {"include": [], "exclude": []},
    "seniority_bands": [],   # ordered high->low: [{match: [kw], points: int}, ...]
    "default_points": 25,    # base score for a title matching no band
    "boosts": {},            # user-defined domain -> +points (open-ended keys)
    "penalties": {},         # user-defined flag -> -points (open-ended keys)
    "company_tiers": {"A": [], "B": [], "C": [], "D": []},
    "exclusions": {"companies": [], "repeat_window_days": 180},
    "thresholds": {"apply": 65, "maybe": 50, "backlog_days": 30, "score_cap_per_run": 25},
}

_INT_THRESHOLDS = ("apply", "maybe", "backlog_days", "score_cap_per_run")
_LIST_FIELDS = (("titles", "include"), ("titles", "exclude"),
                ("location", "must_match_any"), ("location", "remote_regions"))


class TargetingError(Exception):
    """config/targeting.yaml is missing, unreadable, or malformed."""


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def load_targeting(path=None):
    """Return DEFAULTS deep-merged with the YAML at `path` (default
    config/targeting.yaml). A dict section is merged key-by-key (user keys win,
    defaults fill the rest); a list/scalar section is taken wholesale when
    present. Raises TargetingError on a missing/unreadable file, unparseable
    YAML, a non-mapping document, or a section with the wrong type."""
    path = Path(path) if path is not None else DEFAULT_PATH
    try:
        raw = yaml.safe_load(path.read_text()) or {}
    except (OSError, yaml.YAMLError) as e:
        raise TargetingError(f"could not load targeting config {path}: {e}") from e
    if not isinstance(raw, dict):
        raise TargetingError(f"{path}: top level must be a mapping of sections, got {type(raw).__name__}")

    merged = copy.deepcopy(DEFAULTS)
    for key, default in DEFAULTS.items():
        if key not in raw:
            continue
        incoming = raw[key]
        if isinstance(default, dict):
            if not isinstance(incoming, dict):
                raise TargetingError(f"{path}: section {key!r} must be a mapping, got {type(incoming).__name__}")
            merged[key] = {**default, **incoming}
        else:
            merged[key] = incoming

    for k in _INT_THRESHOLDS:
        if not _is_int(merged["thresholds"].get(k)):
            raise TargetingError(f"{path}: thresholds.{k} must be an integer, got {merged['thresholds'].get(k)!r}")
    for section, field in _LIST_FIELDS:
        if not isinstance(merged[section][field], list):
            raise TargetingError(f"{path}: {section}.{field} must be a list")
    if not isinstance(merged["seniority_bands"], list):
        raise TargetingError(f"{path}: seniority_bands must be a list of {{match, points}} entries")
    for i, band in enumerate(merged["seniority_bands"]):
        if not (isinstance(band, dict) and isinstance(band.get("match"), list) and _is_int(band.get("points"))):
            raise TargetingError(f"{path}: seniority_bands[{i}] must be {{match: list, points: int}}, got {band!r}")
    if not _is_int(merged["default_points"]):
        raise TargetingError(f"{path}: default_points must be an integer, got {merged['default_points']!r}")
    return merged


def main():
    import sys
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PATH
    try:
        load_targeting(path)
    except TargetingError as e:
        print(f"targeting config invalid: {e}")
        sys.exit(1)
    print(f"Targeting config at {path} is valid.")


if __name__ == "__main__":
    main()
