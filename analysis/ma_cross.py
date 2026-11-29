"""Breadth threshold strategy: buy a cap-weighted index when the share of members above their
40-week average climbs back through a low level, sell when it falls back through a high one.

History of the ask (2026-11-29): 「模擬各指數10週均線突破40週均線買, 反之賣出…」 (first built on the
index's own MAs), 「策略是站上均線比例, 重算報酬」 (then %>10w vs %>40w), and the rule now in use:
「站上40 均線比例下往上穿越 20% 的當週收盤出現進場訊號、下週起持有加權指數；由上往下跌破 50% 的當週收盤
出現出場訊號」.

Rule, on weekly closes (W-FRI), with p = % of members above their 40-week MA:
    entry  p crosses up through ENTER (last week < ENTER, this week >= ENTER) while in cash;
    exit   p crosses down through EXIT (last week >= EXIT, this week < EXIT) while holding;
    otherwise the state carries on. The signal is read at a week's close and the index is held
    from the next week's return; cash earns 0% (no interest, costs or taxes).
The test starts in cash at the first week the index and p both exist, so the first holding needs
a real entry; buy-and-hold covers the same weeks. Note what the rule implies: after an entry at
20% the position is kept until p has been at or above 50% and falls back through it.

`backtest()` returns the signals (chart markers), round trips, both equity curves and summary
statistics; the report wording is generated from these. Used by build_report_data.py (section 03
panels) and sox_review.py (^SOX, on the S&P 500 semiconductor names' breadth).
"""

from __future__ import annotations

import pandas as pd

ENTER, EXIT = 20.0, 50.0
WHIPSAW = 8          # a round trip this short (weeks) counts as a whipsaw


def _mdd(x: pd.Series) -> float:
    return float((x / x.cummax() - 1).min())


def _state(p: pd.Series, enter: float, exit_: float) -> pd.Series:
    out, st, prev = [], 0, None
    for v in p:
        if prev is not None:
            if st == 0 and prev < enter <= v:
                st = 1
            elif st == 1 and prev >= exit_ > v:
                st = 0
        out.append(st)
        prev = v
    return pd.Series(out, index=p.index)


def backtest(level: pd.Series, breadth: pd.Series, enter: float = ENTER, exit_: float = EXIT) -> dict | None:
    """level: weekly index closes; breadth: % of members above their 40-week MA."""
    df = pd.concat({"s": level, "p": breadth}, axis=1).dropna().astype(float)
    if len(df) < 52:
        return None
    s = df["s"]
    hold = _state(df["p"], enter, exit_)
    r = s.pct_change().fillna(0.0)
    pos = hold.shift(1).fillna(0)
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
        "enter": enter, "exit": exit_, "start": iso(s.index[0]), "end": iso(s.index[-1]), "weeks": int(len(s)),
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
