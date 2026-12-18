"""Rule checks for Dutch bol.com product listings.

Pure functions, no network. The rules summarise bol.com's public content
guidelines (title = brand + product type + key specs; no prices, delivery
promises, web addresses or unproven claims) plus common machine-translation
mistakes. They are a checklist, not bol's own content score, which is not public.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict

ERROR, WARNING, TIP = "error", "warning", "tip"
PENALTY = {ERROR: 20, WARNING: 8, TIP: 3}

# (rule id, severity, pattern, message). Patterns are matched case-insensitively.
TEXT_RULES: list[tuple[str, str, str, str]] = [
    ("price", ERROR, r"€|\beuro\b|\bkorting\b|\baanbieding\b|\bgoedkoopste?\b|\bsale\b|\bgratis\b",
     "Prices, discounts and 'gratis' do not belong in product content."),
    ("delivery", ERROR, r"\blevering\b|\bverzending\b|\bverzonden\b|\bmorgen in huis\b|\bsnel geleverd\b|\bop voorraad\b",
     "Delivery and stock promises do not belong in product content."),
    ("web", ERROR, r"https?://|www\.|\b[\w-]+\.(?:nl|com|be|de)\b",
     "No web addresses or shop names with a domain."),
    ("superlative", WARNING, r"\bbeste\b|\bnummer ?1\b|#1\b|\btop ?kwaliteit\b|\bperfect(?:e)?\b|\bongelooflijk\b",
     "Superlatives read as unproven claims. Show the spec instead."),
    ("eco", WARNING, r"\bmilieuvriendelijk\b|\bduurzaam\b|\becologisch\b|\bgroen(?:e)? keuze\b|\beco[- ]?friendly\b",
     "Green claims need proof (a certificate or material). Name the material instead."),
    ("label", WARNING, r"\bproductnaam\s*:|\bproduct ?titel\s*:|\btitle\s*:",
     "Remove field labels like 'Productnaam:' from the text."),
    ("brackets", WARNING, r"[【】〖〗「」]",
     "Asian-style brackets look like an unedited import."),
    ("inch", WARNING, r"\d\s*(?:inch|inches|ft|feet|\")",
     "Use metric units for Dutch buyers (cm, m), not inches or feet."),
    ("shouting", TIP, r"!{2,}|\?{2,}",
     "Repeated punctuation looks like spam."),
]

# Words that often survive a machine translation into Dutch.
NOT_DUTCH = {
    "with", "for", "and", "the", "pcs", "piece", "pieces", "waterproof", "remote",
    "striscia", "luce", "lampe", "telecomando", "impermeabile",
    "mit", "und", "für", "fernbedienung", "con", "para", "luz", "tira",
}

EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
ALLOWED_TAGS = {"h3", "b", "strong", "i", "em", "ul", "ol", "li", "p", "br"}


@dataclass
class Issue:
    rule: str
    severity: str
    where: str
    found: str
    message: str


def _text_issues(text: str, where: str) -> list[Issue]:
    out: list[Issue] = []
    for rule, sev, pat, msg in TEXT_RULES:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            out.append(Issue(rule, sev, where, m.group(0), msg))
    if EMOJI.search(text):
        out.append(Issue("emoji", WARNING, where, EMOJI.search(text).group(0), "No emoji in product content."))
    words = re.findall(r"[^\W\d_]+", text.lower())
    foreign = sorted({w for w in words if w in NOT_DUTCH})
    if foreign:
        out.append(Issue("language", ERROR, where, ", ".join(foreign),
                         "Words that are not Dutch, often left by machine translation."))
    caps = [w for w in re.findall(r"\b[A-Z]{4,}\b", text) if w not in {"LED", "USB", "HDMI", "RGBW"}]
    if caps:
        out.append(Issue("caps", TIP, where, ", ".join(caps[:3]), "Avoid words in capitals, except brand names and units."))
    return out


def check_title(title: str, brand: str = "") -> list[Issue]:
    t = title.strip()
    out = _text_issues(t, "title")
    if not t:
        return [Issue("empty", ERROR, "title", "", "The title is empty.")]
    if len(t) > 150:
        out.append(Issue("length", WARNING, "title", f"{len(t)} characters",
                         "Long titles get cut off in search. Aim for under 150 characters."))
    if len(t) < 25:
        out.append(Issue("short", TIP, "title", f"{len(t)} characters",
                         "Very short. Add product type and one or two key specs."))
    if brand:
        b = brand.strip().lower()
        if b not in t.lower():
            out.append(Issue("brand_missing", ERROR, "title", "", f"The brand ({brand}) is missing from the title."))
        elif not t.lower().startswith(b):
            out.append(Issue("brand_first", WARNING, "title", t.split()[0], f"Start the title with the brand ({brand})."))
        if t.lower().count(b) > 1:
            out.append(Issue("brand_twice", WARNING, "title", brand, "The brand appears more than once."))
    return out


def check_description(description: str) -> list[Issue]:
    d = description.strip()
    if not d:
        return []
    out = _text_issues(re.sub(r"<[^>]+>", " ", d), "description")
    bad_tags = sorted({tag.lower() for tag in re.findall(r"</?\s*([a-zA-Z0-9]+)", d)} - ALLOWED_TAGS)
    if bad_tags:
        out.append(Issue("html", WARNING, "description", ", ".join(bad_tags),
                         "Keep to simple formatting: h3, bold, italic, lists, paragraphs."))
    plain = re.sub(r"<[^>]+>", "", d)
    if len(plain) < 300:
        out.append(Issue("thin", TIP, "description", f"{len(plain)} characters",
                         "Thin description. Add use, size, material and what is in the box."))
    return out


def check_listing(title: str, description: str = "", brand: str = "") -> dict:
    issues = check_title(title, brand) + check_description(description)
    score = max(0, 100 - sum(PENALTY[i.severity] for i in issues))
    return {
        "score": score,
        "verdict": "ready" if score >= 85 else "needs work" if score >= 50 else "rewrite",
        "issues": [asdict(i) for i in issues],
        "note": "Checklist based on bol.com's public content guidelines. Not bol's own content score.",
    }


def rules() -> list[dict]:
    listed = [{"rule": r, "severity": s, "message": m} for r, s, _, m in TEXT_RULES]
    listed += [
        {"rule": "language", "severity": ERROR, "message": "Words that are not Dutch, often left by machine translation."},
        {"rule": "emoji", "severity": WARNING, "message": "No emoji in product content."},
        {"rule": "brand_first", "severity": WARNING, "message": "Title starts with the brand."},
        {"rule": "length", "severity": WARNING, "message": "Title under 150 characters."},
        {"rule": "html", "severity": WARNING, "message": "Only simple formatting in descriptions."},
    ]
    return listed
