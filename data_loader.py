import json
import os
import time
import urllib.parse
from datetime import datetime, timedelta

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("UPSTOX_API_TOKEN", "").strip().strip('"')
if not TOKEN or TOKEN == "YOUR_TOKEN_HERE":
    raise ValueError(
        "\n\n  ❌  UPSTOX_API_TOKEN not set!\n"
        "  → Open .env and paste your Upstox token, then retry.\n"
    )

with open("instrument_map.json") as f:
    INSTRUMENT_MAP = json.load(f)

BASE_URL  = "https://api.upstox.com/v3/historical-candle"
TO_DATE   = datetime.today().strftime("%Y-%m-%d")
FROM_DATE = (datetime.today() - timedelta(days=365 * 2)).strftime("%Y-%m-%d")
HEADERS   = {"Authorization": f"Bearer {TOKEN}", "Accept": "application/json"}

os.makedirs("data/daily", exist_ok=True)


def fetch(symbol: str, instrument_key: str) -> pd.DataFrame:
    encoded_key = urllib.parse.quote(instrument_key, safe="")
    url = f"{BASE_URL}/{encoded_key}/day/{TO_DATE}/{FROM_DATE}"
    r = requests.get(url, headers=HEADERS, timeout=30)
    if r.status_code == 401:
        raise PermissionError("401 Unauthorized — check your UPSTOX_API_TOKEN.")
    if r.status_code == 400:
        raise ValueError(f"400 Bad Request for {symbol} — {r.text}")
    r.raise_for_status()
    candles = r.json()["data"]["candles"]
    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume", "oi"]
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)
    df[["open", "high", "low", "close", "oi"]] = \
        df[["open", "high", "low", "close", "oi"]].astype(float)
    df["volume"] = df["volume"].astype(int)
    return df


print(f"\nFetching {len(INSTRUMENT_MAP)} stocks | {FROM_DATE} → {TO_DATE}\n")

for symbol, key in INSTRUMENT_MAP.items():
    try:
        df = fetch(symbol, key)
        df.to_csv(f"data/daily/{symbol}.csv")
        print(f"[OK]  {symbol:12s} → {df.shape[0]} candles | "
              f"{df.index[0].date()} → {df.index[-1].date()}")
    except Exception as e:
        print(f"[ERR] {symbol:12s} → {e}")
    time.sleep(0.5)

print("\n✓ Done. CSVs saved in data/daily/")
