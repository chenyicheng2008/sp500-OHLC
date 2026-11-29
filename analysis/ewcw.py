"""Equal weight vs cap weight: which sectors and stocks made the gap.

Asked 2026-11-29 (「加入報告，等權重與加權拆解」, after 「2026年9月至高點, SP500等權重拉升個股?」).
The page picks a start month-end and an end (latest close, the equal-weight high or the
cap-weight high after the start, or a later month-end) and splits both returns by stock
and sector itself, so this module only ships closes on the dates the page can choose.

Attribution is buy-and-hold from the start close:
    equal weight   r_EW = mean(r_i)                    stock i contributes r_i / N
    cap weight     r_CW = sum(w_i r_i)                 w_i = shares_i * P_i(start), normalised
    gap            r_EW - r_CW = sum((1/N - w_i) r_i)
Shares are constant (latest market cap / latest close), the repo-wide convention. A name
enters a window only when it has a close on both dates; a name without a market cap stays
in the equal-weight figures and drops out of the cap-weighted ones.

The highs come from the official ^SPXEW / ^GSPC (yfinance, index_ohlc.csv) for the S&P 500
when present, else from the rebuilt daily indices in breadth_daily.csv; the AI-hardware
list has no official index and always uses breadth_daily_aihw.csv.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from breadth_sector import ENC, SECTOR_OVERRIDES, drop_empty_sessions, pivot

MONTHS = 12          # month-ends offered as a start


def _closes(data_dir: Path) -> pd.DataFrame:
    o = pd.read_csv(data_dir / "sp500_ohlc.csv", encoding=ENC, usecols=["Ticker", "Date", "Close", "Interval"])
    o["Date"] = pd.to_datetime(o["Date"])
    daily, _ = drop_empty_sessions(pivot(o, "1d", "Close"))
    return daily


def _official(data_dir: Path, last) -> pd.DataFrame | None:
    p = data_dir / "index_ohlc.csv"
    if not p.exists():
        return None
    i = pd.read_csv(p, encoding=ENC)
    i = i[i["Interval"] == "1d"]
    i["Date"] = pd.to_datetime(i["Date"])
    w = i.pivot_table(index="Date", columns="Ticker", values="Close").sort_index()
    w = w[w.index <= last]
    need = ["^SPXEW", "^GSPC"]
    if not all(s in w.columns and w[s].notna().sum() > 260 for s in need):
        return None
    return w[need]


def study(data_dir: Path, analysis_dir: Path, ai_list: Path) -> dict | None:
    px = _closes(data_dir)
    last = px.index[-1]
    fund = pd.read_csv(data_dir / "sp500_stocks.csv", encoding=ENC).drop_duplicates("Ticker").set_index("Ticker")
    for t, (sec, ind) in SECTOR_OVERRIDES.items():          # the same patches breadth_sector.load() applies
        if t in fund.index and not isinstance(fund.at[t, "Sector"], str):
            fund.at[t, "Sector"], fund.at[t, "Industry"] = sec, ind

    # month-ends (last session of each month) before the latest month, newest last
    me = px.groupby(px.index.to_period("M")).apply(lambda g: g.index[-1])
    me = [d for d in me if d.to_period("M") < last.to_period("M")][-MONTHS:]
    if len(me) < 2:
        return None

    # the index levels the highs are read from
    off = _official(data_dir, last)
    bd = pd.read_csv(analysis_dir / "breadth_daily.csv", index_col=0, parse_dates=True)
    lv = {"sp": (off.rename(columns={"^SPXEW": "ew", "^GSPC": "cw"}) if off is not None
                 else bd[["equal_weighted", "cap_weighted"]].rename(columns={"equal_weighted": "ew", "cap_weighted": "cw"}))}
    src = {"sp": "official" if off is not None else "rebuilt"}
    ai_p = analysis_dir / "breadth_daily_aihw.csv"
    if ai_p.exists():
        a = pd.read_csv(ai_p, index_col=0, parse_dates=True)
        lv["ai"] = a[["equal_weighted", "cap_weighted"]].rename(columns={"equal_weighted": "ew", "cap_weighted": "cw"})
        src["ai"] = "rebuilt"

    highs, dates = {}, set(me) | {last}
    for k, L in lv.items():
        L = L[L.index <= last].dropna()
        highs[k] = {}
        for s in me:
            seg = L[L.index > s]
            if seg.empty:
                continue
            h = {c: seg[c].idxmax() for c in ("ew", "cw")}
            highs[k][s.date().isoformat()] = {c: d.date().isoformat() for c, d in h.items()}
            dates |= set(h.values())
    dates = sorted(d for d in dates if d in px.index)

    tick = [t for t in px.columns if px.loc[dates, t].notna().any()]
    last_close = px[tick].ffill().iloc[-1]
    cap = fund["Market Cap"].reindex(tick)
    shares = (cap / last_close).where(cap > 0)
    r2 = lambda v: None if pd.isna(v) else round(float(v), 2)

    ai = None
    if ai_list.exists():
        L = pd.read_csv(ai_list, encoding=ENC)
        L = L[L["ethnic_group"].fillna("") != "INDEX"]
        ai = {t: g for t, g in zip(L["stock"], L["ethnic_group"]) if t in tick}

    return {
        "asof": last.date().isoformat(),
        "months": [d.date().isoformat() for d in me],
        "dates": [d.date().isoformat() for d in dates],
        "tickers": tick,
        "name": [fund["Short Name"].get(t) if t in fund.index else None for t in tick],
        "sector": [fund["Sector"].get(t) if t in fund.index and isinstance(fund["Sector"].get(t), str) else "unknown" for t in tick],
        "shares": [None if pd.isna(v) else float(f"{v:.6g}") for v in shares],
        "px": [[r2(px.at[d, t]) for t in tick] for d in dates],
        "highs": highs, "src": src,
        # index levels on the offered dates, for the reference returns beside the rebuilt ones
        "idx": {k: {c: [r2(L[c].get(d)) if d in L.index else None for d in dates] for c in ("ew", "cw")} for k, L in lv.items()},
        "ai": ai,
    }
