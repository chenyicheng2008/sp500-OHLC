"""10-week / 40-week moving-average crossover on a weekly index level.

Asked 2026-11-29: 「模擬各指數10週均線突破40週均線買, 反之賣出之加權指數報酬分析, 並圖示於相關章節」.

Rule, on weekly closes (W-FRI):
    hold  while MA10 > MA40, decided at a week's close and applied from the next week's return
          (the trade is taken at the close of the week the cross shows up);
    cash  otherwise, at 0% (no interest, no costs, no taxes).
The test starts at the first week both averages exist, in the state the rule gives that week,
so strategy and buy-and-hold cover exactly the same weeks.

`backtest()` returns the crosses (for the chart markers), the round-trip trades and the summary
statistics; the report wording is generated from these. Used by build_report_data.py (section 03
panels) and sox_review.py (^SOX).
"""

from __future__ import annotations

import pandas as pd

FAST, SLOW = 10, 40
WHIPSAW = 8          # a round trip this short (weeks) counts as a whipsaw


def _mdd(x: pd.Series) -> float:
    return float((x / x.cummax() - 1).min())


def backtest(level: pd.Series, fast: int = FAST, slow: int = SLOW) -> dict | None:
    s = level.dropna().astype(float)
    if len(s) < slow + 26:
        return None
    f, l = s.rolling(fast).mean(), s.rolling(slow).mean()
    ok = l.notna()
    s, f, l = s[ok], f[ok], l[ok]
    hold = (f > l).astype(int)
    r = s.pct_change().fillna(0.0)
    pos = hold.shift(1).fillna(hold.iloc[0])
    strat = (1 + pos * r).cumprod()
    bh = s / s.iloc[0]
    yrs = max((s.index[-1] - s.index[0]).days / 365.25, 1e-9)
    cagr = lambda x: 100 * (float(x.iloc[-1]) ** (1 / yrs) - 1)
    iso = lambda d: d.date().isoformat()

    dd = s / s.cummax() - 1                       # distance from the running high at each week
    crosses, trades, cur = [], [], None
    if hold.iloc[0] == 1:
        cur = {"entry": iso(s.index[0]), "entry_lvl": float(s.iloc[0]), "initial": True}
    for d, ch in hold.diff().items():
        if ch == 1:
            crosses.append({"d": iso(d), "k": "buy", "dd": round(100 * float(dd[d]), 1)})
            cur = {"entry": iso(d), "entry_lvl": float(s[d]), "initial": False}
        elif ch == -1:
            crosses.append({"d": iso(d), "k": "sell", "dd": round(100 * float(dd[d]), 1)})
            if cur:
                trades.append({**cur, "exit": iso(d), "ret": round(100 * (s[d] / cur["entry_lvl"] - 1), 1),
                               "weeks": int(round((d - pd.Timestamp(cur["entry"])).days / 7))})
                cur = None
    open_trade = None
    if cur:
        open_trade = {**cur, "exit": None, "ret": round(100 * (s.iloc[-1] / cur["entry_lvl"] - 1), 1),
                      "weeks": int(round((s.index[-1] - pd.Timestamp(cur["entry"])).days / 7))}
    for t in trades + ([open_trade] if open_trade else []):
        t.pop("entry_lvl", None)
    done = [t["ret"] for t in trades]
    wins = [x for x in done if x > 0]
    last = crosses[-1] if crosses else None
    return {
        "fast": fast, "slow": slow, "start": iso(s.index[0]), "end": iso(s.index[-1]), "weeks": int(len(s)),
        "years": round(yrs, 1),
        "strat": round(100 * (float(strat.iloc[-1]) - 1), 1), "bh": round(100 * (float(bh.iloc[-1]) - 1), 1),
        "strat_cagr": round(cagr(strat), 1), "bh_cagr": round(cagr(bh), 1),
        "strat_mdd": round(100 * _mdd(strat), 1), "bh_mdd": round(100 * _mdd(bh), 1),
        "exposure": round(100 * float(pos.mean()), 0),
        "n_trades": len(trades), "wins": len(wins),
        "med_trade": round(float(pd.Series(done).median()), 1) if done else None,
        "best": max(done) if done else None, "worst": min(done) if done else None,
        "whipsaws": sum(1 for t in trades if t["weeks"] <= WHIPSAW), "whipsaw_weeks": WHIPSAW,
        "holding": bool(hold.iloc[-1] == 1), "last_cross": last,
        "crosses": crosses, "trades": trades, "open": open_trade,
        "hold": [int(v) for v in hold],          # rule state per week, aligned with `dates`
        "eq_s": [round(100 * float(v), 2) for v in strat],   # strategy and buy-and-hold, start = 100
        "eq_b": [round(100 * float(v), 2) for v in bh],
        "dates": [iso(d) for d in s.index],
    }
