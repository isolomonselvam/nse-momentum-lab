"""Price and turnover panel, keyed on ISIN.

ISIN, not symbol: a rename splits a symbol's history in two, and a symbol can
be reused by a different company. ISIN survives renames.
"""
from dataclasses import dataclass
import csv
import numpy as np


@dataclass
class Panel:
    dates: list          # list[str] 'YYYY-MM-DD', ascending
    isins: list          # list[str]
    close: np.ndarray    # float, shape (n_dates, n_isins), nan where absent
    turnover: np.ndarray # float, shape (n_dates, n_isins), rupees traded

    @property
    def shape(self):
        return self.close.shape

    def index_of(self, isin):
        return self.isins.index(isin)

    def slice_dates(self, start=None, end=None):
        lo = 0 if start is None else self.dates.index(start)
        hi = len(self.dates) if end is None else self.dates.index(end) + 1
        return lo, hi


def read_bhavcopy_csv(path):
    """Read one NSE bhavcopy CSV into (date, isin, symbol, series, close, prevclose, volume, turnover).

    Handles both the unified format (2024 onward) and the older ISIN-bearing
    format. Only the EQ series is kept.
    """
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames or []
        rows = []
        if "TckrSymb" in cols:      # unified format
            for r in reader:
                if r.get("SctySrs") != "EQ":
                    continue
                rows.append((
                    r["TradDt"][:10], r.get("ISIN", ""), r["TckrSymb"], r["SctySrs"],
                    _f(r.get("ClsPric")), _f(r.get("PrvsClsgPric")),
                    _f(r.get("TtlTradgVol")), _f(r.get("TtlTrfVal")),
                ))
        else:                        # legacy format
            for r in reader:
                if r.get("SERIES") != "EQ":
                    continue
                rows.append((
                    _legacy_date(r.get("TIMESTAMP", "")), r.get("ISIN", ""), r.get("SYMBOL", ""), "EQ",
                    _f(r.get("CLOSE")), _f(r.get("PREVCLOSE")),
                    _f(r.get("TOTTRDQTY")), _f(r.get("TOTTRDVAL")),
                ))
    return rows


def build_panel(frames):
    """frames: iterable of row lists from read_bhavcopy_csv, any date order."""
    dates = sorted({r[0] for r in frames})
    isins = sorted({r[1] for r in frames if r[1]})
    di = {d: i for i, d in enumerate(dates)}
    ii = {s: j for j, s in enumerate(isins)}
    close = np.full((len(dates), len(isins)), np.nan, dtype=np.float64)
    turnover = np.zeros((len(dates), len(isins)), dtype=np.float64)
    for d, isin, _sym, _series, c, _pc, _vol, tv in frames:
        if not isin:
            continue
        i, j = di[d], ii[isin]
        close[i, j] = c
        turnover[i, j] = tv
    return Panel(dates, isins, close, turnover)


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _legacy_date(s):
    # '02-DEC-2016'
    months = {m: i for i, m in enumerate(
        ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], start=1)}
    d, m, y = s.split("-")
    return f"{y}-{months[m]:02d}-{int(d):02d}"
