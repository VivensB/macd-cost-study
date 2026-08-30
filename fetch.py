"""Pull Binance USDT-M futures klines. Paginates back as far as asked."""
import sys, time, json, urllib.request, pandas as pd

BASE = "https://fapi.binance.com/fapi/v1/klines"
COLS = ["open_time","open","high","low","close","volume","close_time",
        "quote_volume","trades","taker_base","taker_quote","ignore"]

def fetch(symbol="BTCUSDT", interval="1h", bars=8000):
    out, end = [], None
    while len(out) < bars:
        url = f"{BASE}?symbol={symbol}&interval={interval}&limit=1500"
        if end: url += f"&endTime={end}"
        with urllib.request.urlopen(url, timeout=30) as r:
            batch = json.load(r)
        if not batch: break
        out = batch + out
        end = batch[0][0] - 1
        time.sleep(0.25)
    df = pd.DataFrame(out[-bars:], columns=COLS)
    for c in ["open","high","low","close","volume"]:
        df[c] = df[c].astype(float)
    df["time"] = pd.to_datetime(df["open_time"], unit="ms")
    return df[["time","open","high","low","close","volume"]].reset_index(drop=True)

if __name__ == "__main__":
    sym = sys.argv[1] if len(sys.argv) > 1 else "BTCUSDT"
    iv  = sys.argv[2] if len(sys.argv) > 2 else "1h"
    n   = int(sys.argv[3]) if len(sys.argv) > 3 else 8000
    df = fetch(sym, iv, n)
    path = f"data_{sym}_{iv}.parquet"
    df.to_parquet(path)
    print(f"  {len(df)} bars  {df.time.iloc[0]} -> {df.time.iloc[-1]}  saved {path}")
