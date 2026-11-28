"""Feature-toggle settings loader.

Defaults are off — tuned for the non-technical user; enabling a feature is a
deliberate choice (the agent flips it in plain language). See design spec
section 6.11. Unknown keys in the file are ignored; a bad dashboard.mode is
coerced to the safe default.
"""
import copy
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PATH = ROOT / "config" / "settings.yaml"

DEFAULTS = {
    "apply": {"browser_prefill": False},
    "dashboard": {"enabled": False, "mode": "static"},
}
_MODES = ("static", "live")


def load_settings(path=None):
    """Return DEFAULTS deep-merged with the YAML at `path` (default
    config/settings.yaml). Only keys present in DEFAULTS are honoured;
    everything else is ignored. Missing file -> DEFAULTS."""
    path = Path(path) if path is not None else DEFAULT_PATH
    merged = copy.deepcopy(DEFAULTS)
    try:
        raw = yaml.safe_load(path.read_text()) or {}
    except (OSError, yaml.YAMLError):
        # missing, unreadable, a directory, or malformed YAML -> safe defaults
        return merged
    if not isinstance(raw, dict):
        return merged
    for section, defaults in DEFAULTS.items():
        incoming = raw.get(section)
        if isinstance(incoming, dict):
            for key in defaults:
                if key in incoming:
                    merged[section][key] = incoming[key]
    if merged["dashboard"]["mode"] not in _MODES:
        merged["dashboard"]["mode"] = "static"
    return merged


def main():
    """Print the resolved settings as JSON. A command reads a toggle by running
    `python scripts/settings.py` rather than parsing the YAML itself, so the
    missing/malformed-file fallbacks live in one place. Optional argv[1] = path."""
    path = sys.argv[1] if len(sys.argv) > 1 else None
    print(json.dumps(load_settings(path)))


if __name__ == "__main__":
    main()
