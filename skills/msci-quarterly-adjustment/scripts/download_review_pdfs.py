#!/usr/bin/env python3
import argparse
import re
from pathlib import Path
import urllib.request

BOOKLETS = {
    "Standard": "https://app2.msci.com/eqb/gimi/stdindex/MSCI_{r}_STPublicList.pdf",
    "SmallCap": "https://app2.msci.com/eqb/gimi/smallcap/MSCI_{r}_SCPublicList.pdf",
    "Micro": "https://app2.msci.com/eqb/gimi/stdindex/MSCI_{r}_MicroPublicList.pdf",
    "OVC": "https://app2.msci.com/eqb/gimi/stdindex/MSCI_{r}_OVCPublicList.pdf",
    "OVCSmallCap": "https://app2.msci.com/eqb/gimi/smallcap/MSCI_{r}_OVCSCPublicList.pdf",
    "ChinaA": "https://app2.msci.com/eqb/gimi/stdindex/MSCI_{r}_ChinaAPublicList_EN.pdf",
}

MONTH_MAP = {
    "january": "Jan", "february": "Feb", "march": "Mar", "april": "Apr",
    "may": "May", "june": "Jun", "july": "Jul", "august": "Aug",
    "september": "Sep", "october": "Oct", "november": "Nov", "december": "Dec",
}


def fetch_bytes(url: str) -> bytes:
    with urllib.request.urlopen(url) as r:
        return r.read()


def fetch(url: str, out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(fetch_bytes(url))


def parse_review_label_to_code(label: str) -> str:
    # Example label: "February 2026 Index Review"
    m = re.search(r"([A-Za-z]+)\s+(\d{4})", label)
    if not m:
        raise ValueError(f"Cannot parse review label: {label}")
    mon = MONTH_MAP[m.group(1).lower()]
    yy = m.group(2)[-2:]
    return f"{mon}{yy}"


def resolve_latest_review_code() -> str:
    url = "https://www.msci.com/indexes/index-resources/index-review"
    html = fetch_bytes(url).decode("utf-8", errors="ignore")

    # Prefer selected option
    m = re.search(r"<option[^>]*selected[^>]*>([^<]+)</option>", html, re.I)
    if not m:
        # fallback to first option in dropdown list
        m = re.search(r"<option[^>]*>([^<]+Index Review[^<]*)</option>", html, re.I)
    if not m:
        raise RuntimeError("Cannot resolve latest review from MSCI page")

    label = re.sub(r"\s+", " ", m.group(1)).strip()
    return parse_review_label_to_code(label)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", required=False, help="e.g. Feb26; if omitted, fetch latest")
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    review = args.review or resolve_latest_review_code()
    out_dir = Path(args.out_dir or f"skills/msci-quarterly-adjustment/data/{review}")
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Review: {review}")
    for name, tpl in BOOKLETS.items():
        url = tpl.format(r=review)
        out = out_dir / f"{name}.pdf"
        try:
            fetch(url, out)
            print(f"OK {name}: {out}")
        except Exception as e:
            print(f"FAIL {name}: {url} -> {e}")


if __name__ == "__main__":
    main()
