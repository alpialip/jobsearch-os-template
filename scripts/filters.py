"""Pure, config-driven scan predicates.

Each predicate takes a targeting-config dict (as loaded from
config/targeting.yaml) so the engine carries no role/city/language
assumptions in code — a user's config decides what matches.
"""
import re
import unicodedata


def _fold(s):
    """Lowercase and strip diacritics so 'Düsseldorf' matches 'Dusseldorf'."""
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def title_ok(title, cfg):
    """True when `title` contains any configured include phrase and no
    exclude phrase (case-insensitive substring). Empty/missing include or
    a falsy title match nothing."""
    if not title:
        return False
    t = title.lower()
    titles = (cfg or {}).get("titles") or {}
    excludes = titles.get("exclude") or []
    includes = titles.get("include") or []
    if any(x.lower() in t for x in excludes):
        return False
    return any(x.lower() in t for x in includes)


def location_ok(location, cfg, jd=None):
    """True when `location` matches any configured must_match_any phrase, or is
    remote within a configured remote_region, or (fallback) any must_match_any
    phrase appears in the first 3000 chars of `jd`. Case/diacritic-insensitive."""
    loc = (cfg or {}).get("location") or {}
    must = [_fold(x) for x in (loc.get("must_match_any") or [])]
    regions = [_fold(x) for x in (loc.get("remote_regions") or [])]
    l = _fold(location)
    if any(m in l for m in must):
        return True
    # regions are short codes (EU, UK, EMEA) — match whole words, not substrings,
    # so "EU" matches "Remote - EU" but not "Neukölln" and "UK" not "Ukraine".
    if "remote" in l and any(re.search(r"\b" + re.escape(r) + r"\b", l) for r in regions):
        return True
    if jd:
        j = _fold(jd)[:3000]
        if any(m in j for m in must):
            return True
    return False


def lang_required_flag(text, cfg):
    """True if `text` requires a language the user wants to avoid
    (cfg['language']['reject_if_requires'])."""
    t = (text or "").lower()
    rejects = ((cfg or {}).get("language") or {}).get("reject_if_requires") or []
    return any(x.lower() in t for x in rejects)


def language_ok(text, cfg):
    """False if a rejected language is required. Otherwise, only when
    jd_language == 'en' apply the crude English-vs-German heuristic; for any
    other (or missing) jd_language, do not second-guess the language."""
    if lang_required_flag(text, cfg):
        return False
    lang = ((cfg or {}).get("language") or {}).get("jd_language")
    if lang == "en":
        t = (text or "").lower()
        de_hits = sum(t.count(w) for w in [" und ", " wir ", " die ", " der ", " mit ", " für ", " dein", " deine "])
        en_hits = sum(t.count(w) for w in [" and ", " we ", " the ", " with ", " you ", " your "])
        return en_hits >= de_hits
    return True
