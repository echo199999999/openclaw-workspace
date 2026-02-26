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

### A) First-pass batch enrichment

For rows missing `chinese_name` / `exchange_code`:

1. Batch names by 10-20 rows.
2. Ask backend LLM to return:
   - `english_name`
   - `chinese_name`
   - `exchange_code` (format like `HKEX:00656`, `SZSE:200596`, `SSE:900905`, `NYSE:XXXX`, `NASDAQ:XXXX`)
3. Cross-check with official exchange/company pages when uncertain.
4. Write two files:
   - `hk_china_changes_enriched.csv`
   - `hk_china_unresolved.csv` (rows still missing Chinese name and/or code)

### B) Fallback for unresolved rows (Chrome + Grok)

When unresolved count is small (e.g., 1-10 rows), do targeted lookup via browser:

1. Ensure Chrome Relay is connected (`profile="chrome"`).
2. Open `grok.com` and query each unresolved English name with ticker hints.
3. For each unresolved row, capture:
   - final Chinese name (if no standard Chinese name exists, keep English and add note)
   - exchange code
4. Example queries:
   - `GENFLEET THERAPEUTICS H 对应中文名称和交易所代码`
   - `SUPERX AI TECHNOLOGY ticker SUPX 中文名和交易所代码`
5. Update `hk_china_changes_enriched.csv`, regenerate `hk_china_unresolved.csv`, and target unresolved=0 when possible.

### C) Final user delivery step (mandatory)

After enrichment completes:

1. Paste final results to user in chat (not only file path).
2. If list is long, paste by grouped sections.
3. Always include summary:
   - total rows
   - enriched rows
   - unresolved rows
4. If unresolved remains, list unresolved rows explicitly with reason.

### D) Output formatting standard (user-facing)

Use this exact header/body style for readability:

```text
--------------------------------------------Nov25,SmallCap,MSCI HONG KONG INDEX,Additions--------------------------------------------
HBM HOLDINGS,和铂医药-B,HKEX:02142
DICKSON CONCEPTS INTL,迪生创建,HKEX:00113
```

Formatting rules:

1. Header format must be exactly:
   - `--------------------------------------------{review},{booklet},{index_name},{change_type}--------------------------------------------`
2. Do **not** repeat booklet twice in header.
   - Correct: `Nov25,SmallCap,MSCI HONG KONG INDEX,Additions`
   - Wrong: `SmallCap,Nov25,SmallCap,MSCI HONG KONG INDEX,Additions`
3. Body row format must be exactly:
   - `{english_name},{chinese_name},{exchange_code}`
4. One security per line, no markdown table.
5. Group order preference:
   - `Standard -> SmallCap -> Micro -> OVC -> ChinaA`
   - Inside each booklet: `MSCI CHINA INDEX` then `MSCI HONG KONG INDEX`
   - Inside each index: `Additions` then `Deletions`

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
