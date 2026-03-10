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
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
        },
    )
    with urllib.request.urlopen(req) as r:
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


def url_exists(url: str) -> bool:
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
            },
        )
        with urllib.request.urlopen(req) as r:
            return (r.status or 200) < 400
    except Exception:
        return False


def resolve_latest_review_code() -> str:
    # Try parsing MSCI page first
    try:
        url = "https://www.msci.com/indexes/index-resources/index-review"
        html = fetch_bytes(url).decode("utf-8", errors="ignore")

        m = re.search(r"<option[^>]*selected[^>]*>([^<]+)</option>", html, re.I)
        if not m:
            m = re.search(r"<option[^>]*>([^<]+Index Review[^<]*)</option>", html, re.I)
        if m:
            label = re.sub(r"\s+", " ", m.group(1)).strip()
            return parse_review_label_to_code(label)
    except Exception:
        pass

    # Fallback: probe likely quarterly review codes, newest first
    from datetime import datetime

    now = datetime.now()
    years = [now.year, now.year - 1, now.year - 2]
    months = ["Nov", "Aug", "May", "Feb"]

    for y in years:
        yy = str(y)[-2:]
        for mon in months:
            code = f"{mon}{yy}"
            st_url = BOOKLETS["Standard"].format(r=code)
            if url_exists(st_url):
                return code

    raise RuntimeError("Cannot resolve latest review from MSCI page or URL probing")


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
