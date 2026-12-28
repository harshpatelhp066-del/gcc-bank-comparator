# GCC Bank Earnings Comparator

**[Live comparator](https://harshpatelhp066-del.github.io/gcc-bank-comparator/)** · SQLite + CSV + JSON · a PDF-to-data extraction engine whose output matches the database exactly on **64 of 64 fields**.

Pulls audited financial statements for three DFM/ADX-listed UAE banks out of
individual PDF filings — the way they're actually published, since neither
exchange has anything like SEC EDGAR — and puts them into one comparable
dataset, a working dashboard, and an automated parser that reads the PDFs
itself instead of relying on manual transcription. See `extractor/README.md`
for how the parser works, the bugs found while building it, and exactly
which fields it can and can't extract yet.

## What's in here

- **`docs/index.html`** — the comparator ([live version](https://harshpatelhp066-del.github.io/gcc-bank-comparator/)).
  Pick one of eight questions (who earns most on equity, who runs leanest, and so
  on) to compare the banks, see the FY2025 scorecard, add another bank's figures
  alongside, or download the data. No server or libraries needed.
  `dashboard.html` is an identical copy.
- **`extractor/`** — the automated PDF extraction engine. Regexes financial
  line items directly out of real filing text; validated field-by-field
  against the manually verified data below.
- **`gcc_banks.db`** — SQLite database with two tables (`banks`, `financials`)
  holding the same data behind the dashboard.
- **`financials.csv`** — flat export of the same data, for opening in Excel
  or re-importing elsewhere.
- **`data.json`** — the same data as JSON.
- **`build_db.py`** — the single source of truth. Running it rebuilds the
  database, CSV and JSON, checks that every balance sheet balances, and embeds
  the data in both HTML pages.

## Scope

**Banks:** Emirates NBD (DFM), Abu Dhabi Commercial Bank (ADX), Dubai Islamic
Bank (DFM). Chosen because all three publish accessible, machine-readable PDF
text (confirmed by direct extraction, not assumed) — as opposed to First Abu
Dhabi Bank, whose own site blocks automated fetching via `robots.txt`.

**Period:** FY2025 vs FY2024, from each bank's audited annual consolidated
financial statements. This is a deliberate scope change from the original
"3 banks / 4 quarters" plan: UAE banks report interim periods cumulatively
(Q1, H1, 9M, FY) rather than as discrete quarters, so getting genuinely
quarterly figures means subtracting cumulative periods from each other — a
real parsing step that was out of scope for this pass. Annual audited figures
are the cleanest, most defensible numbers available and are what's here.

**Metrics:** total assets, total liabilities, total equity, operating
income, operating expenses, impairment charge, profit before tax, net
profit, EPS, net loans/financing, customer deposits. All in AED million.

## Data quality

Every figure comes from the audited FY2025 statements. None are estimates.

- **Emirates NBD and ADCB**: read from the text of the statement of financial
  position and income statement.
- **Dubai Islamic Bank**: the income statement is text. The statement of
  financial position (page 7) is a scanned image, so it was read by eye and
  matched against note 47.3.3 (pages 85 and 86), which repeats the same carrying
  values as text. Total liabilities appears only on the scanned page.

**Corrections, December 2026.** Earlier versions used DIB's press release for its
balance sheet, and its gross income line. In AED million:

| DIB figure | Before | Now | Why |
|---|---|---|---|
| Operating income FY2025 / FY2024 | 23,827 / 23,341 | 13,251 / 12,837 | Was before depositors' and sukuk holders' share of profit; the other banks are shown after funding costs |
| Net financing FY2025 / FY2024 | 353,000 / 295,000 | 262,055 / 212,427 | Was close to financing plus sukuk investments |
| Customer deposits FY2025 / FY2024 | 320,000 / 267,000 | 320,184 / 248,546 | FY2024 did not match the filing |
| Total assets FY2025 / FY2024 | 416,000 / 343,800 | 415,948 / 344,687 | Rounded |

## To verify any figure yourself

Every number traces back to one of these three source documents (also linked
in the dashboard's "Source ledger" section):

- Emirates NBD FY2025: https://cdn.emiratesnbd.com/en/assets/file/ir/quarterly/2025/emirates_nbd_financial_statements_q4_2025_english.pdf
- ADCB FY2025: https://apigateway.adx.ae/adx/cdn/1.0/content/download/4676640
- DIB FY2025: https://www.dib.ae/docs/default-source/financial-reports/dib-fs-ye-2025-en.pdf

## Extending this

To add a quarter, a bank, or a metric:

1. Find the filing PDF (bank's own IR page first — cleanest text; ADX's
   `apigateway.adx.ae/.../content/download/<id>` links as fallback if the
   bank's own site blocks bots, which FAB's does and ADCB's now does too).
2. Pull the relevant figures by hand or by extracting the PDF text.
3. Add a row in `build_db.py`'s `rows` list, or insert directly into
   `gcc_banks.db` with any SQLite client.
4. Re-run `python build_db.py`, then `python extractor/validate.py`.

## Known limitations / what's not done

- No quarterly (non-cumulative) breakdown — see Scope above.
- No USD convenience columns, even though ADCB's filing includes them.
- Only 3 banks / 1 sector — matches the "scope it small" advice from the
  planning thread, not a broader index.
- Not investment research or advice — this is a portfolio/CV proof point,
  built to be checkable, not a trading tool.
