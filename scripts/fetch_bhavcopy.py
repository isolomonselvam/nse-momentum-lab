#!/usr/bin/env python3
"""Fetch NSE daily bhavcopy files for a date range.

NSE's terms do not permit using their files for simulated trading. This script
exists so the repository can stay data-free; how you use the output is your
call and your responsibility.

Usage:
    python3 scripts/fetch_bhavcopy.py --from 2024-01-01 --to 2024-01-31 --out data/
"""
import argparse
import datetime as dt
import os
import subprocess
import sys

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

NEW = "https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{d}_F_0000.csv.zip"
OLD = ("https://nsearchives.nseindia.com/content/historical/EQUITIES/{y}/{m}/"
       "cm{d}{m}{y}bhav.csv.zip")


def urls(day):
    d = day.strftime("%Y%m%d")
    mon = day.strftime("%b").upper()
    return [NEW.format(d=d), OLD.format(y=day.year, m=mon, d=day.strftime("%d"))]


def fetch(day, out_dir):
    target = os.path.join(out_dir, f"{day.isoformat()}.zip")
    if os.path.exists(target):
        return True
    for url in urls(day):
        r = subprocess.run(["curl", "-s", "--http1.1", "-m", "25", "-A", UA,
                            "-o", target, "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        if r.stdout.strip() == "200" and os.path.getsize(target) > 1000:
            return True
        if os.path.exists(target):
            os.remove(target)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--to", dest="end", required=True)
    ap.add_argument("--out", default="data")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    d = dt.date.fromisoformat(a.start)
    end = dt.date.fromisoformat(a.end)
    ok = miss = 0
    while d <= end:
        if d.weekday() < 5:
            if fetch(d, a.out):
                ok += 1
            else:
                miss += 1          # holidays land here, which is expected
        d += dt.timedelta(days=1)
    print(f"fetched {ok}, missing {miss} (holidays are expected in the missing count)")


if __name__ == "__main__":
    sys.exit(main())
