---
name: msci-quarterly-adjustment
description: Extract and classify MSCI季度调整名单 for MSCI HONG KONG INDEX and MSCI CHINA INDEX from official MSCI index-review PDFs. Use when user asks for constituent changes by booklet (Standard/SmallCap/Micro/OVC/China A), Additions vs Deletions, and wants Chinese names plus exchange codes.
---

# MSCI Quarterly Adjustment

## Overview

Pull official MSCI quarterly review PDFs, extract only `MSCI HONG KONG INDEX` and `MSCI CHINA INDEX`, classify by booklet and change direction, then enrich stock Chinese names and exchange codes.

## Workflow

1. Resolve review code.
   - If user specifies (e.g., `Feb26`), use it.
   - If user does not specify, auto-fetch latest review from MSCI official index-review page.
2. Download target booklets from official MSCI URLs.
3. Parse only two index sections:
   - `MSCI HONG KONG INDEX`
   - `MSCI CHINA INDEX`
4. Classify each constituent into:
   - `booklet`: `Standard | SmallCap | Micro | OVC | ChinaA`
   - `change_type`: `Additions | Deletions`
5. Enrich `english_name` into `chinese_name` and `exchange_code`.
   - No local mapping is required.
   - Use backend LLM + web search to resolve Chinese name and exchange code in batch.
6. Output CSV/Markdown table.

## Commands

Run from workspace root.

### 1) Download booklet files (auto latest when `--review` omitted)

```bash
python3 skills/msci-quarterly-adjustment/scripts/download_review_pdfs.py
```

or with explicit review:

```bash
python3 skills/msci-quarterly-adjustment/scripts/download_review_pdfs.py --review Feb26
```

### 2) Parse and classify HK/China index changes

```bash
python3 skills/msci-quarterly-adjustment/scripts/extract_hk_china_changes.py \
  --review Feb26 \
  --input-dir skills/msci-quarterly-adjustment/data/Feb26 \
  --out-csv skills/msci-quarterly-adjustment/data/Feb26/hk_china_changes.csv
```

### 3) Print quick summary

```bash
python3 skills/msci-quarterly-adjustment/scripts/print_summary.py \
  --csv skills/msci-quarterly-adjustment/data/Feb26/hk_china_changes.csv
```

## Enrichment instructions (Chinese name + exchange code)

For rows missing `chinese_name` / `exchange_code`:

1. Batch names by 10-20 rows.
2. Ask backend LLM to return:
   - `english_name`
   - `chinese_name`
   - `exchange_code` (format like `HKEX:00656`, `SZSE:200596`, `SSE:900905`, `NYSE:XXXX`, `NASDAQ:XXXX`)
3. Cross-check with official exchange/company pages when uncertain.
4. Mark low-confidence rows with an internal note before final delivery.

## Output schema

Required columns:

- `review`
- `booklet`
- `index_name`
- `change_type`
- `english_name`
- `chinese_name`
- `exchange_code`
- `source_file`

## Data quality rules

- Keep only rows under the exact two index headings.
- Do not infer change direction from position; use explicit `Additions`/`Deletions` blocks.
- Preserve MSCI original English constituent text in `english_name`.
- Include page snippet evidence during verification when disputed.

## References

- MSCI URL patterns: `references/url_patterns.md`
