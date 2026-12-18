"""GPSR data checks for bol.com, based on bol's partner pages (checked 2026-12-18).

bol asks per item for the manufacturer's name, postal address (street plus house number,
postcode, city, country) and an electronic address: an e-mail address or a direct link to a
contact page; a general website is not enough. For a manufacturer outside the EU, an EU
responsible economic operator with name, trade name or trademark, postal and electronic
address is needed as well. Warnings must be in Dutch (or French for Belgium).
"""

from __future__ import annotations

import re

EU = {
    "austria", "oostenrijk", "belgium", "belgie", "belgië", "bulgaria", "croatia", "cyprus", "czech republic",
    "czechia", "denmark", "estonia", "finland", "france", "frankrijk", "germany", "deutschland", "duitsland",
    "greece", "hungary", "ireland", "italy", "italie", "italië", "latvia", "lithuania", "luxembourg", "malta",
    "netherlands", "nederland", "poland", "polen", "portugal", "romania", "slovakia", "slovenia", "spain",
    "spanje", "sweden", "zweden",
}
NON_EU = {"china", "prc", "hong kong", "taiwan", "vietnam", "india", "turkey", "turkije", "united kingdom", "uk",
          "usa", "united states", "korea", "japan", "thailand", "indonesia", "pakistan", "bangladesh"}
CONTACT_PATH = re.compile(r"/[^\s]*(contact|support|service|klantenservice|kontakt|help)", re.I)
EMAIL = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _country(address: str) -> str | None:
    low = address.lower()
    for c in sorted(EU | NON_EU, key=len, reverse=True):
        if re.search(rf"\b{re.escape(c)}\b", low):
            return c
    return None


def check_party(name: str, address: str, contact: str, role: str) -> list[dict]:
    out = []
    def add(ok: bool, what: str, fix: str):
        out.append({"role": role, "check": what, "ok": ok, "fix": "" if ok else fix})

    add(len(name.strip()) > 1, "name", "Add the registered name or trademark.")
    add(bool(re.search(r"[^\W\d_]{2,}.*\d|\d+.*[^\W\d_]{3,}", address)), "street and house number",
        "Add the street with house or building number.")
    add(bool(re.search(r"\b\d{4}\s?[A-Z]{2}\b|\b\d{5,6}\b|\b[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}\b", address, re.I)),
        "postcode", "Add the postcode.")
    parts = [p for p in re.split(r"[\n,]", address) if re.search(r"[^\W\d_]{3,}", p)]
    add(len(parts) >= 2, "city", "Add the city on its own line or after a comma.")
    add(_country(address) is not None, "country", "Write the country in full.")
    c = contact.strip()
    if EMAIL.match(c) or (c.startswith("http") and CONTACT_PATH.search(c)):
        add(True, "electronic address", "")
    elif re.match(r"^(https?://)?(www\.)?[^\s/]+\.[a-z]{2,}/?$", c, re.I):
        add(False, "electronic address", "A general website is not enough: give an e-mail or a direct contact-page link.")
    else:
        add(False, "electronic address", "Add an e-mail address or a direct link to a contact page.")
    return out


def check_gpsr(manufacturer_name: str, manufacturer_address: str, manufacturer_contact: str,
               rep_name: str = "", rep_address: str = "", rep_contact: str = "",
               warnings_nl: str = "") -> dict:
    checks = check_party(manufacturer_name, manufacturer_address, manufacturer_contact, "manufacturer")
    country = _country(manufacturer_address)
    in_eu = country in EU if country else None
    if in_eu is False or rep_name or rep_address:
        checks += check_party(rep_name, rep_address, rep_contact, "eu_responsible_operator")
        if rep_address and _country(rep_address) not in EU:
            checks.append({"role": "eu_responsible_operator", "check": "based in the EU", "ok": False,
                           "fix": "The responsible operator must be established in the EU."})
    if in_eu is None:
        checks.append({"role": "manufacturer", "check": "EU or not", "ok": False,
                       "fix": "Country unknown, so it is unclear whether an EU responsible operator is needed."})
    if warnings_nl:
        english = re.findall(r"\b(warning|keep away|do not|children|caution|hazard)\b", warnings_nl, re.I)
        checks.append({"role": "warnings", "check": "Dutch", "ok": not english,
                       "fix": "" if not english else "Translate into Dutch: " + ", ".join(sorted(set(english)))})
    missing = [c for c in checks if not c["ok"]]
    return {
        "ready": not missing,
        "manufacturer_in_eu": in_eu,
        "missing": len(missing),
        "checks": checks,
        "note": "Based on bol.com's published requirements. Not legal advice; the seller stays responsible.",
    }
