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

Parameters (2026-11-29, 「修改參數, 增加報酬率」): a grid over entry / exit 10-90% (`param_study()`)
found no pair that beats buy-and-hold on average; the best are trend-following (enter on a rise
through ~50-55%, exit on a fall through ~35-40%), a plateau rather than one spike. 55 / 40 sits
in it. It was picked with the whole sample in view; picking on 2015-2021 alone gives 35 / 30,
which did worse afterwards — the page shows the whole grid so that is visible.
Once the signal became the 13-week average (「站上 40 週均線比例取13週平均」) the grid was re-run
(「配合13週平均重新挑門檻」): its top pairs all exit at 10% and hold 92-95% of the time (≈ buy-and-
hold); among pairs that really exit, 40 / 25 has the best excess return (-2.3 a year), nearly the
same before and after 2021 (-2.3 / -2.2), decent neighbours, ~6 points less drawdown.

In use (2026-11-29, 「採用進 55%／出 40%最適參數, 強調回檔幅度」): raw weekly share, 55 / 40. Each run also
lists the buy-and-hold pullbacks of 15% or more and what the strategy lost in each (`_episodes`).

`backtest()` returns the signals (chart markers), round trips, both equity curves and summary
statistics; the report wording is generated from these. Used by build_report_data.py (section 03
panels) and sox_review.py (^SOX, on the S&P 500 semiconductor names' breadth).
"""

from __future__ import annotations

import pandas as pd

ENTER, EXIT = 55.0, 40.0   # adopted by the user 2026-11-29 (「採用進 55%／出 40%最適參數, 強調回檔幅度」), raw weekly share —
                           # the grid's 2nd-best pair on the raw signal; tried before it the same day: 20 / 50 (first ask),
                           # 55 / 40, 40 / 25 and 20 / 65 (13-week signal), 50 / 60 (raw)
ORIGINAL = (20.0, 50.0)    # the user's first thresholds, marked on the sensitivity map
GRID = list(range(10, 95, 5))
SPLIT = "2021-12-31"       # train / test split for the sensitivity study
SMOOTH = 1                 # weeks of averaging on %>40-week MA (1 = the raw weekly share; was 13, dropped 2026-11-29)
                           # (asked 2026-11-29: 「站上 40 週均線比例取13週平均, 再計算一次」)


def signal_line(breadth: pd.Series) -> pd.Series:
    """the line the thresholds are read on: the SMOOTH-week average of the breadth share"""
    return breadth.rolling(SMOOTH, min_periods=SMOOTH).mean()
WHIPSAW = 8          # a round trip this short (weeks) counts as a whipsaw
PULLBACK = -15.0     # buy-and-hold falls at least this deep (%) are listed as pullback episodes


def _rebuy(s: pd.Series, hold: pd.Series, ex) -> dict:
    """after an exit: the next entry, and the index's change from the exit close to it
    (negative = bought back lower than it sold)"""
    if ex is None:
        return {"rebuy": None, "rebuy_vs_exit": None}
    after = hold[hold.index > ex]
    nxt = next((d for d, p in zip(after.index, hold.shift(1)[after.index]) if hold[d] == 1 and p == 0), None)
    if nxt is None:
        return {"rebuy": None, "rebuy_vs_exit": round(100 * (float(s.iloc[-1]) / float(s[ex]) - 1), 1)}
    return {"rebuy": nxt.date().isoformat(), "rebuy_vs_exit": round(100 * (float(s[nxt]) / float(s[ex]) - 1), 1)}


def _episodes(s: pd.Series, strat: pd.Series, pos: pd.Series, hold: pd.Series) -> list:
    """Every buy-and-hold fall of PULLBACK or deeper, peak → trough → recovery (None while it
    lasts), with what the strategy lost over the same weeks (its own level at the index's peak to
    its lowest point before the index recovered), whether it held at the peak and at the trough,
    and its first exit inside the fall with the index's distance from the peak then."""
    iso = lambda d: d.date().isoformat()
    out, peak_i, n = [], 0, len(s)
    v = s.values
    i = 1
    while i < n:
        if v[i] >= v[peak_i]:
            peak_i = i; i += 1; continue
        j = i
        while j < n and v[j] < v[peak_i]:
            j += 1
        seg = s.iloc[peak_i:j]                       # peak … last week below it
        tr = seg.idxmin()
        depth = 100 * (float(seg.min()) / float(v[peak_i]) - 1)
        if depth <= PULLBACK:
            pk = s.index[peak_i]
            st = strat.iloc[peak_i:j]
            sdd = 100 * (float(st.min()) / float(strat.iloc[peak_i]) - 1)
            ex = next((d for d in hold.index[peak_i + 1:j] if hold[d] == 0 and hold.shift(1)[d] == 1), None)
            out.append({
                "peak": iso(pk), "trough": iso(tr), "rec": iso(s.index[j]) if j < n else None,
                "depth": round(depth, 1), "s_dd": round(sdd, 1),
                "w_fall": int(round((tr - pk).days / 7)),
                "w_rec": int(round((s.index[j] - tr).days / 7)) if j < n else None,
                "held_pk": bool(pos.iloc[peak_i] == 1), "held_tr": bool(pos[tr] == 1),
                "exit": iso(ex) if ex is not None else None,
                "exit_dd": round(100 * (float(s[ex]) / float(v[peak_i]) - 1), 1) if ex is not None else None,
                "saved": round(sdd - depth, 1),
                **_rebuy(s, hold, ex),
            })
        peak_i = j; i = j + 1
    return out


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
    df = pd.concat({"s": level, "p": signal_line(breadth)}, axis=1).dropna().astype(float)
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
    eps = _episodes(s, strat, pos, hold)
    ratio = lambda c, m: round(c / -m, 2) if m < 0 else None
    return {
        "enter": enter, "exit": exit_, "smooth": SMOOTH, "start": iso(s.index[0]), "end": iso(s.index[-1]), "weeks": int(len(s)),
        "years": round(yrs, 1),
        "strat": round(100 * (float(strat.iloc[-1]) - 1), 1), "bh": round(100 * (float(bh.iloc[-1]) - 1), 1),
        "strat_cagr": round(cagr(strat), 1), "bh_cagr": round(cagr(bh), 1),
        "strat_mdd": round(100 * _mdd(strat), 1), "bh_mdd": round(100 * _mdd(bh), 1),
        "exposure": round(100 * float(pos.mean()), 0),
        "strat_dd_now": round(100 * float(strat.iloc[-1] / strat.cummax().iloc[-1] - 1), 1),
        "bh_dd_now": round(100 * float(dd.iloc[-1]), 1),
        "strat_ratio": ratio(cagr(strat), 100 * _mdd(strat)), "bh_ratio": ratio(cagr(bh), 100 * _mdd(bh)),
        "pullback": PULLBACK, "episodes": eps,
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


def _run(level: pd.Series, p: pd.Series, enter: float, exit_: float):
    """weekly strategy and buy-and-hold returns and position for one parameter pair"""
    hold = _state(p, enter, exit_)
    r = level.pct_change().fillna(0.0)
    pos = hold.shift(1).fillna(0)
    return pos * r, r, pos


def _stats(sr: pd.Series, r: pd.Series):
    yrs = max((sr.index[-1] - sr.index[0]).days / 365.25, 1e-9)
    eq, bh = (1 + sr).cumprod(), (1 + r).cumprod()
    cg = lambda x: 100 * (float(x.iloc[-1]) ** (1 / yrs) - 1)
    return cg(eq), cg(bh), 100 * _mdd(eq)


def param_study(series: dict) -> dict:
    """Sensitivity of the threshold rule: every entry / exit pair on GRID, for each series
    {key: (level, breadth)}; annual return, max drawdown, and the excess over buy-and-hold in the
    whole sample, before SPLIT (train) and after it (test). The averages across series pick out
    the best pair overall and the pair one would have picked from the train years alone."""
    out, avg = {"enters": GRID, "exits": GRID, "chosen": [ENTER, EXIT], "original": list(ORIGINAL),
                "split": SPLIT, "smooth": SMOOTH, "series": {}}, {}
    data = {k: pd.concat({"s": lv, "p": signal_line(p)}, axis=1).dropna().astype(float) for k, (lv, p) in series.items()}
    for k, df in data.items():
        cag, mdd = [], []
        bh_full = None
        bh_mdd = 100 * _mdd(df["s"] / df["s"].iloc[0])
        for en in GRID:
            rc, rm = [], []
            for ex in GRID:
                if en == ex:
                    rc.append(None); rm.append(None); continue
                sr, r, _ = _run(df["s"], df["p"], en, ex)
                c, b, m = _stats(sr, r)
                tr = _stats(sr[:SPLIT], r[:SPLIT]); te = _stats(sr[SPLIT:], r[SPLIT:])
                bh_full = b
                rc.append(round(c, 1)); rm.append(round(m, 1))
                a = avg.setdefault((en, ex), {"x": [], "tr": [], "te": [], "exp": [], "mdd": []})
                a["mdd"].append(m)
                a["x"].append(c - b); a["tr"].append(tr[0] - tr[1]); a["te"].append(te[0] - te[1])
                a["exp"].append(100 * float(_run(df["s"], df["p"], en, ex)[2].mean()))
            cag.append(rc); mdd.append(rm)
        out["series"][k] = {"cagr": cag, "mdd": mdd, "bh": round(bh_full, 1), "bh_mdd": round(bh_mdd, 1),
                            "start": df.index[0].date().isoformat(), "end": df.index[-1].date().isoformat()}
    mean = {pr: {m: sum(v[m]) / len(v[m]) for m in ("x", "tr", "te", "exp", "mdd")} for pr, v in avg.items()}
    pick = lambda m: max(mean, key=lambda pr: mean[pr][m])
    row = lambda pr: {"enter": pr[0], "exit": pr[1], **{m: round(mean[pr][m], 1) for m in ("x", "tr", "te", "exp", "mdd")},
                      "rank": 1 + sorted(mean, key=lambda q: -mean[q]["x"]).index(pr)}
    out.update({"n_pairs": len(mean), "best_full": row(pick("x")), "best_train": row(pick("tr")),
                "chosen_row": row((ENTER, EXIT)), "original_row": row(ORIGINAL),
                "beats_bh": sum(1 for v in mean.values() if v["x"] > 0),
                "bh_mdd_avg": round(sum(s["bh_mdd"] for s in out["series"].values()) / len(out["series"]), 1),
                "mdd_rank": 1 + sorted(mean, key=lambda q: -mean[q]["mdd"]).index((ENTER, EXIT))})
    return out
