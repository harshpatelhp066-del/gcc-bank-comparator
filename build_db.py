"""Single source of truth for the figures. Running this rebuilds gcc_banks.db,
financials.csv and data.json, and embeds the data in docs/index.html and
dashboard.html (an identical copy for opening offline)."""
import csv
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
conn = sqlite3.connect(ROOT / "gcc_banks.db")
cur = conn.cursor()

cur.executescript('''
DROP TABLE IF EXISTS banks;
DROP TABLE IF EXISTS financials;

CREATE TABLE banks (
    ticker TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    exchange TEXT NOT NULL,
    source_pdf_url TEXT NOT NULL,
    filing_type TEXT NOT NULL
);

CREATE TABLE financials (
    ticker TEXT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    currency TEXT NOT NULL DEFAULT 'AED',
    unit TEXT NOT NULL DEFAULT 'million',
    total_assets REAL,
    total_liabilities REAL,
    total_equity REAL,
    total_operating_income REAL,
    operating_expenses REAL,
    impairment_charge REAL,
    profit_before_tax REAL,
    net_profit REAL,
    eps REAL,
    loans_or_financing_net REAL,
    customer_deposits REAL,
    is_estimated INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(ticker) REFERENCES banks(ticker)
);
''')

banks = [
    ("EMIRATESNBD", "Emirates NBD", "DFM",
     "https://cdn.emiratesnbd.com/en/assets/file/ir/quarterly/2025/emirates_nbd_financial_statements_q4_2025_english.pdf",
     "Audited consolidated financial statements FY2025 (incl. FY2024 comparatives)"),
    ("ADCB", "Abu Dhabi Commercial Bank", "ADX",
     "https://apigateway.adx.ae/adx/cdn/1.0/content/download/4676640",
     "Audited consolidated financial statements FY2025 (incl. FY2024 comparatives)"),
    ("DIB", "Dubai Islamic Bank", "DFM",
     "https://www.dib.ae/docs/default-source/financial-reports/dib-fs-ye-2025-en.pdf",
     "Audited consolidated financial statements FY2025 (incl. FY2024 comparatives)"),
]
cur.executemany("INSERT INTO banks VALUES (?,?,?,?,?)", banks)

# All figures in AED million, read from the audited statements. is_estimated=1 would
# flag a figure that was not; none are at present.
# total_operating_income is net of interest expense and of depositors' and sukuk
# holders' share of profit for every bank. DIB calls that line "Net income"; its
# "Total income" line is gross and is not comparable with the other two.
# loans_or_financing_net excludes investments in sukuk.
rows = [
    # ticker, year, currency, unit, total_assets, total_liabilities, total_equity,
    # total_operating_income, operating_expenses, impairment_charge, profit_before_tax,
    # net_profit, eps, loans_or_financing_net, customer_deposits, is_estimated
    ("EMIRATESNBD", 2025, "AED", "million", 1164442, 1019623, 144819, 49319, 15035, 1468, 29838, 24007, 3.71, 632847, 786024, 0),
    ("EMIRATESNBD", 2024, "AED", "million", 996582, 870368, 126214, 44134, 13751, 106, 27141, 23008, 3.56, 501627, 666777, 0),

    ("ADCB", 2025, "AED", "million", 773654, 684913, 88741, 22183, 6246, 3103, 12843, 11445, 1.45, 405967, 499775, 0),
    ("ADCB", 2024, "AED", "million", 652814, 577247, 75567, 19479, 6031, 2874, 10585, 9419, 1.17, 350638, 421060, 0),

    ("DIB", 2025, "AED", "million", 415948.243, 362812.759, 53135.484, 13250.869, 3762.769, 485.446, 9002.654, 7807.542, 0.98, 262055.139, 320184.425, 0),
    ("DIB", 2024, "AED", "million", 344686.818, 291833.939, 52852.879, 12836.540, 3424.803, 406.813, 9004.924, 8165.038, 1.04, 212426.748, 248545.755, 0),
]
cur.executemany('''INSERT INTO financials
    (ticker, fiscal_year, currency, unit, total_assets, total_liabilities, total_equity,
     total_operating_income, operating_expenses, impairment_charge, profit_before_tax,
     net_profit, eps, loans_or_financing_net, customer_deposits, is_estimated)
    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''', rows)

conn.commit()

# Every balance sheet must balance (1 = rounding in filings reported in AED million).
for ticker, year, residual in cur.execute(
        "SELECT ticker, fiscal_year, total_assets-total_liabilities-total_equity FROM financials"):
    if abs(residual) > 1:
        raise SystemExit(f"{ticker} FY{year} does not balance: off by {residual:,.3f}")

conn.row_factory = sqlite3.Row
data = {
    "banks": [dict(r) for r in conn.execute("SELECT * FROM banks ORDER BY rowid")],
    "financials": [dict(r) for r in conn.execute("SELECT * FROM financials ORDER BY rowid")],
}
(ROOT / "data.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")

with open(ROOT / "financials.csv", "w", encoding="utf-8", newline="") as f:
    names = {b["ticker"]: b for b in data["banks"]}
    fields = ["name", "exchange", *data["financials"][0]]
    writer = csv.DictWriter(f, fields, lineterminator="\n")
    writer.writeheader()
    for row in data["financials"]:
        bank = names[row["ticker"]]
        writer.writerow({"name": bank["name"], "exchange": bank["exchange"], **row})

page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
line = "const DATA = " + json.dumps(data) + ";"
page, count = re.subn(r"^const DATA = .*;$", lambda _: line, page, flags=re.M)
if count != 1:
    raise SystemExit("docs/index.html: expected exactly one 'const DATA = ...;' line")
for target in (ROOT / "docs" / "index.html", ROOT / "dashboard.html"):
    target.write_text(page, encoding="utf-8", newline="\n")

conn.close()
print("Rebuilt gcc_banks.db, financials.csv, data.json, docs/index.html, dashboard.html")
