"""Rank ^SOX members + the AI-hardware list by strength, with technicals for every name.

Universe: data/tableau/sox_members_soxq.csv (fetch_symbol) united with AIhardware_en.csv.
Order: daily alignment (bull > neither > bear, trend_regime.classify), then distance from the
52-week closing high, then the 1-month return. Everything is computed from our own OHLC.

Writes <out-dir>/strength_<asof>.csv (one row per name, rank 1 = strongest) and prints the
top / bottom 5 and what changed against the previous dated file. Used by the weekly
"strongest and weakest five" doc; see CLAUDE.md.

Usage: python analysis/strength_rank.py [--data-dir DIR] [--out-dir DIR] [--n 5]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from breadth_sector import CORP_ACTION_DROP, ENC, drop_empty_sessions, pivot
from trend_regime import DAILY_MA, WEEKLY_MA, classify

REPO = Path(__file__).resolve().parent.parent
LABEL = {1.0: "多頭", 0.0: "整理", -1.0: "空頭"}
YEAR, M1, M3 = 252, 21, 63


def rsi(c: pd.Series, n: int = 14) -> pd.Series:
    """Wilder's RSI."""
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn)


def macd_hist(c: pd.Series) -> pd.Series:
    line = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    return line - line.ewm(span=9, adjust=False).mean()


def kd(h: pd.Series, l: pd.Series, c: pd.Series, n: int = 9) -> tuple[pd.Series, pd.Series]:
    """KD(9,3,3), Taiwan convention, seeded at 50 (same as kd_signals.py)."""
    lo, hi = l.rolling(n).min(), h.rolling(n).max()
    rsv = (100 * (c - lo) / (hi - lo).replace(0, np.nan)).dropna()
    k = d = 50.0
    ks, ds = [], []
    for v in rsv:
        k = 2 / 3 * k + v / 3
        d = 2 / 3 * d + k / 3
        ks.append(k)
        ds.append(d)
    return pd.Series(ks, rsv.index), pd.Series(ds, rsv.index)


def universe() -> dict[str, str]:
    t = REPO / "data" / "tableau"
    sox = pd.read_csv(t / "sox_members_soxq.csv", encoding=ENC)["fetch_symbol"].dropna()
    ai = pd.read_csv(t / "AIhardware_en.csv", encoding=ENC)["stock"].dropna()
    sox, ai = set(sox), set(ai)
    return {s: "重疊" if s in sox & ai else "費半" if s in sox else "AI 硬體" for s in sorted(sox | ai)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(REPO / "data" / "weekly_reutin"))
    ap.add_argument("--out-dir", default=str(REPO / "data" / "strength"))
    ap.add_argument("--n", type=int, default=5)
    a = ap.parse_args()
    group = universe()

    raw, stocks = [], []
    for f in ("sp500", "sox_extra"):
        o = pd.read_csv(Path(a.data_dir) / f"{f}_ohlc.csv", encoding=ENC)
        raw.append(o[o["Ticker"].isin(group)])
        stocks.append(pd.read_csv(Path(a.data_dir) / f"{f}_stocks.csv", encoding=ENC))
    o = pd.concat(raw)
    o["Date"] = pd.to_datetime(o["Date"])
    o = o.drop_duplicates(["Ticker", "Date", "Interval"])
    fund = pd.concat(stocks).drop_duplicates("Ticker").set_index("Ticker")

    close, dropped = drop_empty_sessions(pivot(o, "1d", "Close"))
    if len(dropped):
        print("dropped sessions:", dropped)
    asof = close.index[-1]
    dly = {c: pivot(o, "1d", c).reindex(close.index) for c in ("High", "Low", "Volume")}
    old = {c: pivot(o, "1wk", c) for c in ("High", "Low", "Close")}
    how = {"High": "max", "Low": "min", "Close": "last"}
    wk = {}
    for c, h in how.items():
        src = close if c == "Close" else dly[c]
        past = old[c][old[c].index < close.index[0]].resample("W-FRI").agg(h)
        w = pd.concat([past, src.resample("W-FRI").agg(h)])
        wk[c] = w[~w.index.duplicated(keep="last")]

    ds, ws = classify(close, *DAILY_MA), classify(wk["Close"], *WEEKLY_MA)
    rows, skipped = [], []
    for t, g in group.items():
        c = close[t].dropna() if t in close else pd.Series(dtype=float)
        if len(c) < DAILY_MA[1] or c.index[-1] != asof or pd.isna(ds[t].iloc[-1]):
            skipped.append(t)
            continue
        if (c.pct_change().iloc[-YEAR:] <= CORP_ACTION_DROP).any():
            print(f"check {t}: a one-day fall past the corporate-action threshold in the last year")
        ma = {n: c.rolling(n).mean().iloc[-1] for n in (20, 50, 200)}
        last = c.iloc[-1]
        hist = macd_hist(c)
        k, d = kd(dly["High"][t].reindex(c.index), dly["Low"][t].reindex(c.index), c)
        wc = wk["Close"][t].dropna()
        wkk, wkd = kd(wk["High"][t].reindex(wc.index), wk["Low"][t].reindex(wc.index), wc)
        v = dly["Volume"][t].dropna()
        f = fund.loc[t] if t in fund.index else {}
        rows.append({
            "ticker": t, "group": g, "state": ds[t].iloc[-1], "align_d": LABEL[ds[t].iloc[-1]],
            "align_w": LABEL.get(ws[t].iloc[-1], "未查到"), "close": last,
            "ma20": ma[20], "ma50": ma[50], "ma200": ma[200],
            "vs50_pct": 100 * (last / ma[50] - 1), "vs200_pct": 100 * (last / ma[200] - 1),
            "ret_5d": 100 * (last / c.iloc[-6] - 1), "ret_1m": 100 * (last / c.iloc[-1 - M1] - 1),
            "ret_3m": 100 * (last / c.iloc[-1 - M3] - 1),
            "high_52w": c.iloc[-YEAR:].max(), "high_date": c.iloc[-YEAR:].idxmax().date(),
            "from_high_pct": 100 * (last / c.iloc[-YEAR:].max() - 1),
            "rsi14": rsi(c).iloc[-1], "macd_hist": hist.iloc[-1], "macd_hist_prev": hist.iloc[-2],
            "k_d": k.iloc[-1], "d_d": d.iloc[-1], "k_w": wkk.iloc[-1], "d_w": wkd.iloc[-1],
            "vol": v.iloc[-1] if len(v) else np.nan,
            "vol20_50": v.iloc[-20:].mean() / v.iloc[-50:].mean() if len(v) >= 50 else np.nan,
            "mktcap": f.get("Market Cap"),
            "pe": f.get("PE Ratio") or np.nan,          # Yahoo gives 0 when there is no trailing P/E
            "fwd_pe": f.get("Forward P/E Ratio") or np.nan,
        })
    r = pd.DataFrame(rows).sort_values(["state", "from_high_pct", "ret_1m"], ascending=False).reset_index(drop=True)
    r.insert(0, "rank", r.index + 1)
    r = r.drop(columns="state")

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    name = f"strength_{asof.date()}.csv"
    r.round(4).to_csv(out / name, index=False, encoding=ENC)
    print(f"asof {asof.date()}  {len(r)} of {len(group)} ranked; skipped: {skipped or 'none'}; "
          f"alignment: {r['align_d'].value_counts().to_dict()}")
    top, bot = list(r["ticker"][:a.n]), list(r["ticker"][-a.n:][::-1])
    print("strongest:", top, "\nweakest:  ", bot)
    prev = [p for p in sorted(out.glob("strength_*.csv")) if p.name < name]
    if prev:
        p = pd.read_csv(prev[-1], encoding=ENC)
        for lab, now, was in (("strongest", top, list(p["ticker"][:a.n])), ("weakest", bot, list(p["ticker"][-a.n:]))):
            print(f"{lab} vs {prev[-1].stem[9:]}: in {[t for t in now if t not in was]}, out {[t for t in was if t not in now]}")
    show = pd.concat([r.head(a.n), r.tail(a.n).iloc[::-1]]).set_index("ticker").T
    print(show.to_string(float_format=lambda x: f"{x:.2f}"))


if __name__ == "__main__":
    main()
