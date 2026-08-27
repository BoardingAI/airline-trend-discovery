#!/usr/bin/env python3
"""Rebuild the "ours" section of domains.json from the official network list.

Usage:
    python make_domains.py network-domains.txt

network-domains.txt is a plain text file, one blog per line, in either form:

    onemileatatime.com
    onemileatatime.com | One Mile at a Time | OMAAT

Lines starting with # and blank lines are ignored. The first field is the
domain, the optional second field is the display name (used for uncited brand
mention detection), and any further fields are extra aliases. Bare
boardingarea.com subdomains are fine (e.g. frequentmiler.boardingarea.com).

Competitor buckets and the *.boardingarea.com wildcard rule are preserved from
the existing domains.json.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOMAINS_PATH = HERE / "domains.json"


def titleize(domain: str) -> str:
    labels = [l for l in domain.split(".") if l not in {"www", "blog"}]
    stem = labels[0] if labels else domain.split(".")[0]
    return stem.replace("-", " ").replace("_", " ").title()


def main() -> None:
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)

    src = Path(sys.argv[1])
    data = json.loads(DOMAINS_PATH.read_text())

    ours = {}
    for raw in src.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|") if p.strip()]
        domain = (
            parts[0]
            .lower()
            .removeprefix("https://")
            .removeprefix("http://")
            .removeprefix("www.")
            .rstrip("/")
        )
        name = parts[1] if len(parts) > 1 else titleize(domain)
        aliases = [name] + parts[2:]
        ours[domain] = {"name": name, "aliases": aliases}

    if not ours:
        print(f"No domains found in {src}; domains.json left unchanged.")
        sys.exit(1)

    data["ours"] = ours
    data["_meta"]["ours_is_placeholder"] = False
    data["_meta"]["version"] = data["_meta"].get("version", 1) + 1
    DOMAINS_PATH.write_text(json.dumps(data, indent=2) + "\n")
    print(f"Wrote {len(ours)} network domains to {DOMAINS_PATH}.")
    print("The starter placeholder list has been replaced by the official roster.")


if __name__ == "__main__":
    main()
