"""Downloads the inputs that aren't in the repo.

    python scripts/download_data.py prices        # ~505 price histories from Yahoo Finance -> data/raw/prices.zip (~15 min)
    python scripts/download_data.py sec           # SEC insider data sets 2016 Q1 - 2026 Q3 -> data/raw/sec/ (~450 MB)
    python scripts/download_data.py constituents  # current S&P 500 list -> data/raw/sp500_constituents.csv

The SEC wants scripts to identify themselves, so set SEC_USER_AGENT="Your Name your@email" first.
Prices aren't committed because of Yahoo's terms.
"""

import io
import os
import sys
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
WEB_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}


def constituents():
    url = "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/main/data/constituents.csv"
    r = requests.get(url, headers=WEB_UA, timeout=60)
    r.raise_for_status()
    (RAW / "sp500_constituents.csv").write_bytes(r.content)
    print("saved sp500_constituents.csv")


def prices():
    cons = pd.read_csv(RAW / "sp500_constituents.csv")
    symbols = ["SPY", "RSP"] + [s.replace(".", "-") for s in cons["Symbol"]]
    p1 = int(datetime(2015, 6, 1, tzinfo=timezone.utc).timestamp())
    p2 = int(time.time())
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for i, s in enumerate(symbols, 1):
            url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1={p1}&period2={p2}"
                   "&interval=1d&events=div%2Csplit")
            for attempt in range(4):
                r = requests.get(url, headers=WEB_UA, timeout=60)
                if r.status_code == 200 and len(r.content) > 500:
                    z.writestr(f"{s}.json", r.content)
                    break
                time.sleep(10 * (attempt + 1))  # Yahoo throttles fast clients, wait and retry
            else:
                print(f"  FAILED {s}")
            if i % 50 == 0:
                print(f"  {i}/{len(symbols)}")
            time.sleep(0.9)
    (RAW / "prices.zip").write_bytes(buf.getvalue())
    print("saved prices.zip")


def sec():
    ua = os.getenv("SEC_USER_AGENT")
    if not ua:
        sys.exit('Set SEC_USER_AGENT first, e.g. SEC_USER_AGENT="Jane Doe jane@example.com"')
    out = RAW / "sec"
    out.mkdir(parents=True, exist_ok=True)
    for y in range(2016, 2027):
        for q in range(1, 5):
            if (y, q) > (2026, 3):
                break
            name = f"{y}q{q}_form345.zip"
            if (out / name).exists():
                continue
            for folder in ("structureddata", "datastandardsinnovation"):
                url = f"https://www.sec.gov/files/{folder}/data/insider-transactions-data-sets/{name}"
                r = requests.get(url, headers={"User-Agent": ua}, timeout=300)
                if r.status_code == 200:
                    (out / name).write_bytes(r.content)
                    print(f"saved {name}")
                    break
            else:
                print(f"FAILED {name}")
            time.sleep(0.5)
    print("next: python run.py --sec-raw data/raw/sec")


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "prices"
    {"prices": prices, "sec": sec, "constituents": constituents}[what]()
