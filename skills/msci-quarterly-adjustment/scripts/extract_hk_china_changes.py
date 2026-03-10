#!/usr/bin/env python3
import argparse
import csv
import re
from pathlib import Path

import fitz

TARGET_INDEXES = ["MSCI HONG KONG INDEX", "MSCI CHINA INDEX"]
# (booklet_label, local_pdf_name)
BOOKLET_FILES = [
    ("Standard", "Standard.pdf"),
    ("SmallCap", "SmallCap.pdf"),
    ("Micro", "Micro.pdf"),
    ("OVC", "OVC.pdf"),
    ("OVC", "OVCSmallCap.pdf"),
    ("ChinaA", "ChinaA.pdf"),
]


def load_map(path: Path | None):
    m = {}
    if not path or not path.exists():
        return m
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            k = (row.get("english_name") or "").strip().upper()
            if not k:
                continue
            m[k] = {
                "chinese_name": (row.get("chinese_name") or "").strip(),
                "exchange_code": (row.get("exchange_code") or "").strip(),
            }
    return m


def clean_line(s: str):
    return re.sub(r"\s+", " ", s).strip()


def split_section_blocks(section_text: str):
    add_marker = section_text.find("Additions")
    del_marker = section_text.find("Deletions")
    if add_marker == -1 and del_marker == -1:
        return [], []

    if add_marker != -1 and del_marker != -1 and add_marker < del_marker:
        add_block = section_text[add_marker + len("Additions"):del_marker]
        del_block = section_text[del_marker + len("Deletions"):]
    elif del_marker != -1 and add_marker != -1:
        del_block = section_text[del_marker + len("Deletions"):add_marker]
        add_block = section_text[add_marker + len("Additions"):]
    elif add_marker != -1:
        add_block, del_block = section_text[add_marker + len("Additions"):], ""
    else:
        add_block, del_block = "", section_text[del_marker + len("Deletions"):]

    def to_items(block):
        items = []
        noise_exact = {
            "ASIA PACIFIC",
            "AMERICAS",
            "EUROPE, MIDDLE EAST AND AFRICA",
        }
        for ln in block.splitlines():
            t = clean_line(ln)
            if not t or t.lower() == "none":
                continue
            if t.startswith("MSCI ") and t.endswith(" INDEX"):
                break
            if t.startswith("Page ") or "All rights reserved" in t:
                continue
            if t in noise_exact:
                continue
            if t.startswith("MSCI Global "):
                continue
            items.append(t)
        return items

    return to_items(add_block), to_items(del_block)


def extract_from_pdf(pdf_path: Path):
    rows = []
    doc = fitz.open(pdf_path)
    full = "\n".join((p.get_text("text") or "") for p in doc)

    heading_re = re.compile(r"^MSCI [A-Z ]+ INDEX$", re.M)
    heads = [(m.group(0), m.start()) for m in heading_re.finditer(full)]

    for i, (name, start) in enumerate(heads):
        if name not in TARGET_INDEXES:
            continue
        end = heads[i + 1][1] if i + 1 < len(heads) else len(full)
        section = full[start:end]
        adds, dels = split_section_blocks(section)
        for a in adds:
            rows.append((name, "Additions", a))
        for d in dels:
            rows.append((name, "Deletions", d))

    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", required=True)
    ap.add_argument("--input-dir", required=True)
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--map-file", required=False, default=None)
    args = ap.parse_args()

    name_map = load_map(Path(args.map_file) if args.map_file else None)
    out_rows = []

    for booklet, fname in BOOKLET_FILES:
        pdf = Path(args.input_dir) / fname
        if not pdf.exists():
            continue
        for index_name, change_type, en_name in extract_from_pdf(pdf):
            mapped = name_map.get(en_name.upper(), {})
            out_rows.append({
                "review": args.review,
                "booklet": booklet,
                "index_name": index_name,
                "change_type": change_type,
                "english_name": en_name,
                "chinese_name": mapped.get("chinese_name", ""),
                "exchange_code": mapped.get("exchange_code", ""),
                "source_file": str(pdf),
            })

    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "review", "booklet", "index_name", "change_type",
        "english_name", "chinese_name", "exchange_code", "source_file"
    ]
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)

    print(f"Wrote {len(out_rows)} rows -> {out_csv}")


if __name__ == "__main__":
    main()
