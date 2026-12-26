#!/usr/bin/env python3
"""Record a checksum line for one day's NSE cash bhavcopy in data/manifest.csv.

This exists to prove, every day, that the data pipeline still works and that the
file we fetch is the file we think it is, without committing any market data.
Only a checksum and a few counts are recorded. The archive is hashed in memory
and never written to disk, so there is nothing here to redistribute.

Manifest columns: date, source_url, sha256, bytes, rows, status

  date        the session date the run asked for
  source_url  the URL that answered, or the first one tried when nothing did
  sha256      SHA-256 of the downloaded zip exactly as served
  bytes       size of that zip
  rows        EQ-series rows in the file. EQ only, because that is what the
              pipeline consumes and a drop towards zero is the first sign that
              the file format has moved again
  status      one of the values below

Status values:

  ok             a bhavcopy was downloaded, read, and the trading date written
                 inside it matches the date asked for
  no_file        no file exists for that date. This is normal: most days on a
                 calendar are weekends or exchange holidays
  error_<code>   the fetch failed with that HTTP code (error_403, error_429,
                 error_500), or error_network when there was no response at all
  bad_format     something downloaded but it is not a readable bhavcopy, for
                 example an HTML block page served with a 200
  date_mismatch  a readable bhavcopy whose own trading date is not the date
                 asked for. The sha256, bytes and rows are still recorded, and
                 both dates are printed to the log

One row per date: a rerun for a date replaces that date's row rather than adding
a second one, so a manual dispatch after the scheduled run cannot leave two
disagreeing lines in the file.

Exit code is 0 whenever a line was written, including when every fetch failed.
A run of error rows is the intended signal for "NSE is refusing this machine",
which is information rather than a build failure. Exit is non-zero only when the
manifest itself cannot be written.

No retries. Two URL shapes, one attempt each, then stop. Hammering the archive
from a shared address range is how ranges get blocked.

Usage:
    python3 scripts/daily_manifest.py                # today, in IST
    python3 scripts/daily_manifest.py --date 2026-12-24
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import os
import sys
import urllib.error
import urllib.request
import zipfile
from zoneinfo import ZoneInfo

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")

NEW = "https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{d}_F_0000.csv.zip"
OLD = ("https://nsearchives.nseindia.com/content/historical/EQUITIES/{y}/{m}/"
       "cm{d}{m}{y}bhav.csv.zip")

TIMEOUT = 30
HEADER = ["date", "source_url", "sha256", "bytes", "rows", "status"]


def urls(day):
    """The two archive shapes, newest first. Same patterns as fetch_bhavcopy.py."""
    d = day.strftime("%Y%m%d")
    mon = day.strftime("%b").upper()
    return [NEW.format(d=d), OLD.format(y=day.year, m=mon, d=day.strftime("%d"))]


def get(url):
    """One attempt. Returns (http_code, body); code is None if there was no response."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": UA, "Accept": "*/*",
                 "Referer": "https://www.nseindia.com/"},
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception:
        return None, b""


def parse_date(value):
    v = value.strip()
    for fmt in ("%Y-%m-%d", "%d-%b-%Y", "%d-%B-%Y", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(v, fmt).date()
        except ValueError:
            continue
    return None


def parse(body):
    """Returns (trading_date, eq_rows) from the zipped bhavcopy, or None."""
    try:
        with zipfile.ZipFile(io.BytesIO(body)) as z:
            names = [n for n in z.namelist() if n.lower().endswith(".csv")]
            if not names:
                return None
            raw = z.read(names[0])
    except (zipfile.BadZipFile, OSError):
        return None

    text = raw.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return None

    fields = {f.strip().lower(): f for f in reader.fieldnames if f}
    if "traddt" in fields and "sctysrs" in fields:          # unified format, 2024 on
        date_col, series_col = fields["traddt"], fields["sctysrs"]
    elif "timestamp" in fields and "series" in fields:      # older ISIN-bearing format
        date_col, series_col = fields["timestamp"], fields["series"]
    else:
        return None

    trading_date = None
    eq_rows = 0
    for row in reader:
        if trading_date is None:
            trading_date = parse_date(row.get(date_col) or "")
        if (row.get(series_col) or "").strip().upper() == "EQ":
            eq_rows += 1

    if trading_date is None:
        return None
    return trading_date, eq_rows


def write_row(path, row):
    """Write the manifest with exactly one row per date, oldest first."""
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    body = []
    if os.path.exists(path):
        with open(path, newline="", encoding="utf-8") as fh:
            existing = [r for r in csv.reader(fh) if r and r[0] != HEADER[0]]
        body = [r for r in existing if r[0] != row[0]]

    body.append(row)
    body.sort(key=lambda r: r[0])

    tmp = path + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(HEADER)
        writer.writerows(body)
    os.replace(tmp, path)


def collect(day):
    """Returns the manifest row for this date. Never raises on a failed fetch."""
    first_url = urls(day)[0]
    row = [day.isoformat(), first_url, "", "", "", "error_network"]

    for url in urls(day):
        code, body = get(url)

        if code == 200 and body:
            digest = hashlib.sha256(body).hexdigest()
            parsed = parse(body)
            if parsed is None:
                print(f"{day} {url} 200 but not a readable bhavcopy")
                return [day.isoformat(), url, digest, str(len(body)), "", "bad_format"]
            trading_date, eq_rows = parsed
            status = "ok" if trading_date == day else "date_mismatch"
            if status == "date_mismatch":
                print(f"{day} asked for {day}, file says {trading_date}")
            if eq_rows == 0:
                print(f"{day} warning: file parsed but has no EQ rows")
            return [day.isoformat(), url, digest, str(len(body)), str(eq_rows), status]

        if code in (404, 410):
            # Keep the first URL in the row: that is the shape we expect to
            # work, and the reader should see it rather than the fallback.
            row = [day.isoformat(), first_url, "", "", "", "no_file"]
            continue

        row = [day.isoformat(), url, "", "", "", f"error_{code if code else 'network'}"]
        print(f"{day} {url} -> {code if code else 'no response'}")
        return row

    return row


def main():
    ap = argparse.ArgumentParser(description="Record one day's bhavcopy checksum.")
    ap.add_argument("--date", help="session date, YYYY-MM-DD; default today in IST")
    ap.add_argument("--manifest", default="data/manifest.csv")
    args = ap.parse_args()

    if args.date:
        day = dt.date.fromisoformat(args.date)
    else:
        day = dt.datetime.now(ZoneInfo("Asia/Kolkata")).date()

    row = collect(day)
    try:
        write_row(args.manifest, row)
    except OSError as exc:
        print(f"could not write {args.manifest}: {exc}", file=sys.stderr)
        return 1

    print(" ".join(f"{k}={v}" for k, v in zip(HEADER, row)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
