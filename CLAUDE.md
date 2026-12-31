# CLAUDE.md

Project memory for this repo. Read this before starting work here.

## What this repo is

A data pipeline + analysis layer for S&P 500 (plus Memory-concept and AI-software
concept) stocks. `fetch_sp500_memory_software.py` pulls fundamentals and OHLC from
`yfinance`; `.github/workflows/daily-fetch.yml` runs it daily (21:30 UTC / 05:30
Taipei) and commits the refreshed CSVs back.

## Layout

```
fetch_sp500_memory_software.py   fetch step (yfinance -> data/weekly_reutin/*.csv, incl. index_ohlc.csv)
data/weekly_reutin/              fetched CSVs (sp500_ohlc.csv, sp500_stocks.csv, ...)
data/tableau/                    ticker lists (AIhardware_en.csv is hand-made, see below)
analysis/breadth_sector.py       breadth + sector/industry analysis -> data/analysis/*.csv
analysis/kd_signals.py           weekly/monthly KD(9,3,3) crosses + their factors -> kd_crosses.csv, kd_bundle.json
analysis/trend_regime.py         bull/bear share over time (default: AI hardware list) -> trend_regime_*.csv/json
analysis/regime_backtest.py      does that net warn of falls in rebuilt tech / semi indices? -> regime_backtest*.csv/json
data/events/market_events.csv    hand-curated, sourced market events (the only non-computed input)
analysis/market_week.py          is the last weekly bar final? (NYSE holidays included)
analysis/build_report_data.py    condenses those CSVs -> data/analysis/report_data.json
analysis/build_report.py         bakes the JSON into the template -> analysis/reports/*.html (two files, see below)
analysis/report_template.html    report page; `__REPORT_DATA__` is the data placeholder
analysis/reports/                dated standalone reports (one file per data date)
```

## Data sources (rule, set by the user 2026-11-24: 「個股及指數資料採用 yfinance 或 Alpha Vantage」)

- **Stock and index prices come only from yfinance or Alpha Vantage.** yfinance runs in the
  daily GitHub Action (`fetch_sp500_memory_software.py`); this container cannot reach Yahoo
  directly (proxy 403), so a session gets yfinance data by `git checkout origin/main --
  data/weekly_reutin data/tableau`. Alpha Vantage is reachable only through its MCP tools.
  Never take a price, close or index level from an article, a recap site or model knowledge;
  event rows cite articles for *what happened*, never for the move (that is computed).
- **Alpha Vantage index data is not available on this account**: `INDEX_DATA` (SPX, …) returned
  「not yet entitled to index data access」 (premium only) on 2026-11-24. Its catalog would map
  SPX → ^GSPC and SPEQX (S&P 500 Equal Weight *Reduced Value 1/10th*: same returns, level ÷ 10)
  → ^SPXEW, and has **no ^SOX and no ^SP500-45** (SIXT is the Technology Select Sector index —
  not a substitute). Recent US stock prices also need premium. So the indices stay on yfinance
  (`index_ohlc.csv`). If premium access appears, AV can fill only those two; it cannot run in
  the Action (no key there), so it would be a committed snapshot, labelled with its source.
- Alpha Vantage tools that do work here: `ETF_PROFILE` (SOXQ holdings), `SYMBOL_SEARCH`
  (TSEM), `INDEX_CATALOG`.
- The project skill `.claude/skills/sp500-refresh/SKILL.md` carries the same rule and the
  refresh steps.

## Running the analysis

Always in this order — each step consumes the previous one's output:

```bash
python analysis/breadth_sector.py        # data/analysis/*.csv + analysis_bundle.json + index_ohlc_daily.csv
python analysis/kd_signals.py            # data/analysis/kd_crosses.csv + kd_bundle.json (reads market_events.csv)
python analysis/trend_regime.py          # data/analysis/trend_regime_{daily,weekly,groups}.csv + trend_regime_bundle.json
python analysis/regime_backtest.py       # data/analysis/regime_backtest_weekly.csv + regime_backtest.json
python analysis/build_report_data.py     # data/analysis/report_data.json
python analysis/build_report.py          # analysis/reports/sp500_internals_<asof>.html + ai_spread_<asof>.html
```

Needs `pandas` and `numpy` (not in `requirements.txt`, which covers only the fetch step).
Install with `python3 -m pip install pandas numpy`: on these containers bare `pip` can
belong to a different interpreter than `python3` (seen 2026-10-19: pip on 3.13, python3
on 3.11), so it reports "already satisfied" while the import still fails.

## Report conventions

- **Offline and self-contained.** The generated report inlines its data, CSS and JS
  into one HTML file. No server, no network, no sibling data files — it must open
  from the local filesystem. Fonts are the only external reference and every face
  has a real fallback stack, so the page is fully legible without them.
- **Date-stamped, always, in two places.** The filename carries the data date
  (`sp500_internals_2026-09-11.html`), and the page itself prints both `資料日`
  (last trading day in the data) and `報告產出` (build date) in the masthead and in
  the method section. Never ship a report where you cannot tell those two apart.
- **Never overwrite an older dated report.** Each run writes a new file; the
  directory is the archive.
- **No figure is ever typed into the template.** Every number, ticker, sector name
  and date in the prose and chart captions is derived from `report_data.json` at
  render time. Prose baked into `report_template.html` goes stale silently and then
  ships, dated and wrong, on the next daily rebuild. If a caption needs a figure the
  payload lacks, add it to `build_report_data.py` — do not hardcode it. The same goes for
  connective words: a clause like 「20 日更只有」 or 「仍站在」 asserts an ordering or a
  state, so it must be chosen from the data too, not written once. **Direction counts as
  a state.** The original headline 「指數在高點附近，內部卻在退潮」 was hardcoded and turned
  false on 2026-10-16, when the index fell 2% on the week while 72% of stocks rose.
  `breadthDirection()` (four-week change in %>50DMA plus the McClellan sign, and whether
  the index is within 5% of its high) is the single source every headline, subtitle and
  caption reads from — add new prose through it, never with a fixed adjective. Level bands
  need it too: 「長線結構正在鬆動」 for any %>200DMA in 45-60 read wrong on 2026-10-23 when
  the reading was 58% and climbing from 41%; the same band now says 「正在修復」 when
  improving. **Section subtitles count too**: as of 2026-11-03 the static lines 「平均報酬
  遠高於中位數」, 「指數只差高點不到 2%」 (a figure typed in since 09-11), 「它的高點比指數高點
  早到」 and 「廣度和指數…走了不同方向」 were all filled from data (`renderSubtitles()`), as
  were the counts 「11 個類股」「70 個產業」「各 15 檔」. The verdict body's 「但…只有」「僅」
  「就吃掉了」 flipped wrong that day — the 12-month median stock (+14.7%) beat the index
  (+10.8%) and the top ten supplied only 17% of the gain — and now follow the readings.
  Branches must agree with each other too: on 2026-11-06 the headline said 「內部原地踏步」
  (neither improving nor deteriorating) while the body's off-the-high branch still said
  「內外同步轉弱」; and 「20 日更只有 61%」 called an above-average reading weak just because
  it was below the 50-day one. Both now key off `deteriorating` / an absolute level.
- Prose, labels and tables are Traditional Chinese. Metric names keep their standard
  English term in parentheses on first use (例如「騰落線（A/D Line）」).
- Charts are hand-built inline SVG re-rendered on resize and on theme change; there
  is no chart library and the CSP on published artifacts would block one anyway.

## Event timeline (`data/events/market_events.csv`)

The two-week K-line section annotates economic / industry / stock events. These cannot
be computed, so they live in a hand-maintained CSV — and it is the one place where the
"no figure typed in" rule bends, so it has stricter rules of its own:

- **Every row needs a `source_url`** that says what the row says. Model knowledge does
  not cover the current period; never add an event from memory or inference.
- `detail` restates the source. Price moves are **not** copied from articles: the report
  shows each listed ticker's move as computed from our own closes (`event_moves` in
  `kd_bundle.json`). When they disagree, ours is what the page prints — e.g. GS was
  reported "rising" on 2026-10-13 in early trading but closed -0.2%.
- List in `tickers` only the names the source itself ties to the event. Same-day moves in
  other names are shown as 「同日」 co-occurrence, never as a cause.
- A headline that contradicts our data is about a different date (one result claimed LRCX
  +20% on its October 2026 report; our data shows -11.8% that day) — drop it.
- Add the new two weeks of events on each refresh; rows dated after the data date render
  as 「即將」 automatically — never type 「（即將）」 into a title, it goes stale. When a
  previewed event happens (e.g. E12, the 10-28 FOMC), rewrite its row with the outcome.
- Date an earnings event to the **session the market reacted**, not the after-hours release
  (Alphabet reported 10-28 after the close → row dated 10-29), so the measured move lines up.
- No source, no row: the 11-02 optical drop (LITE -18.6%) had no coverage, so it appears
  only as a data move. Same for a preview whose outcome can't be found — the Lumentum
  11-05 earnings row was deleted rather than left as a stale preview.
- Commentary is labelled as commentary: E20's "fear of Democratic AI regulation" is an
  FXStreet market-wrap opinion and the row says 「屬評論觀點」.
- Sources reachable from this container: WebSearch works. Yahoo (`yfinance` direct) is
  blocked by the proxy (403), Alpha Vantage needs a premium plan for recent US prices, and
  some recap sites fail WebFetch DNS — so the candles are built from our own data.

**Window widened to 40 weeks** (user, 2026-12-01: 「近兩週K線與大事記: 改為近40週」): `build_report_data.CANDLE_WEEKS = 40`
(was `CANDLE_DAYS = 10`), payload `candles.weeks`; the h2 (`#ev-h2`), subtitle and caption read it — the section's
「兩週」 is no longer typed anywhere (toc label 「K線大事」, `data-q` without a span). The chart now takes ~194 sessions:
candles and wicks thin with the band, date labels every ceil(44/band) sessions counted back from the last, and event
badges sit in rows above the plot (first row with room at that x; 9 rows on desktop, 4 on phones, the overflow as
ticks on the plot's top edge — the bar tooltip still names every event). The split-day sentence lists dates only
up to five, else a count plus the latest three. Events in the CSV only start in October 2026, so the first ~30 weeks
of the window carry no badges — adding them would need sourced rows for 2026-02..10.
**Filled in 2026-12-05** (user: 「補 2 月到 9 月的事件; 更新」): E42-E61 cover March-September (the big ^GSPC / ^SOX
days and every FOMC decision: Iran-war oil shock 03-03 / 03-12 / 03-26, rally on war-end hopes 03-31, ceasefire 04-08,
Fed holds 03-18 / 04-29 (8-4, Powell's last) / 06-17 (Warsh's first) / 07-29 (9-3, three for a hike), first hike since
2023 on 09-16 to 3.75-4.00%, Broadcom-led chip selloff 06-04/05, Korea-led memory selloff 06-23, chip rebound 07-30,
Palantir record day 08-04, AI-safety cyber rally 09-14 (cause labelled commentary), Meta MUSE 09-21), E62-E66 the week of
12-01..12-04. Every listed ticker's move was checked against our closes before writing. February (window starts 03-02)
needed none. fool.com / finance.yahoo.com rows were written from search results quoting them (WebFetch DNS fails).

## KD crosses (`kd_signals.py`)

KD(9,3,3), Taiwan convention: RSV over 9 bars, K = 2/3·K' + 1/3·RSV, D = 2/3·D' + 1/3·K,
seeded at 50. Weekly and monthly bars are resampled from the daily slice with the older
`1wk` bars spliced in front, so the monthly KD has years of warm-up.

- 「同步」 = the monthly KD crosses on the current month's bar **and** the weekly KD crosses
  the same way on a week ending in that month. The stricter "both on the latest bar"
  test found nothing on 2026-10-23 (a month holds four weekly bars, so it almost never
  lines up), which is why the same-month reading is used.
- Zone is checked on the bar **before** the cross, in both timeframes: ≥80 / ≤20 is the
  main list, ≥70 / ≤30 the watch list.
- **Confirmed vs provisional months.** While the current month is unfinished, the script
  scans the previous (finished) month as the confirmed list and the current month as a
  provisional one; every row carries `month` and `month_complete`, and `primary_month` in
  the bundle is what the main tables, factors and read-out use. The current weekly bar can
  be partial too (`week_complete`): `W-FRI` labels it with the coming Friday, e.g. a week
  labelled 2026-11-06 when the data ended 2026-11-03. October 2026 confirmed after
  month-end: ANET/DELL/KEYS and AZO/ZTS/FIS/OTIS/POOL held from the mid-month list; STZ and
  NDSN dropped out; LULU, NVDA, FFIV, AON, KKR joined.
- Event links: a crossed name links only to events naming it **dated in its cross month or
  later**, and a large one-day move is shown as 「與同類股的 Exx 同日」 only when the event's
  own tickers share the name's sector (`event_sectors` in the bundle). Without the sector
  filter, KEYS's 10-22 drop was listed beside Moderna and Pool. A move on a different day
  from the name's own event is shown separately, never fused into that event.
- Group read-outs are generated: "concentrated in one sector" needs ≥50% of the group
  *and* ≥2× that sector's universe share (3 of 10 industrials at 2× is not concentration).

## AI-hardware bull / bear regime (`trend_regime.py`)

Every name is classified each session: **bull** = close > MA50 > MA200, **bear** =
close < MA50 < MA200, **neither** otherwise. The universe's three shares, and net = bull −
bear, form the time series; the whole S&P 500 is computed the same way as the baseline.

On the page `net` is called **多空排列差（Bull–Bear Spread）** = 多頭排列占比 − 空頭排列占比,
in percentage points, −100…+100. It was 「淨值」 until 2026-11-09; the user asked for a name
that says what it is (淨值 reads as NAV / book value). Code and CSV columns keep `net`;
every page label says 多空排列差 — don't reintroduce 淨值.

- **Universe** (since 2026-11-09, second change that day): AI **hardware** only, per the
  user ("AI概念股先排除軟體"). `data/tableau/AIhardware_en.csv` is a list Claude proposed and
  the user accepted — the 22 "core" names: compute chips NVDA/AVGO/AMD; memory & storage
  MU/SNDK/WDC/STX; servers & networking ANET/DELL/SMCI/HPE; optical LITE/CIEN/COHR/GLW;
  connectors APH/TEL; semi equipment AMAT/LRCX/KLAC/TER; DC power & cooling VRT. Its
  business descriptions are generic, written from model knowledge, not sourced. Offered
  but **not** added (the user's call): CSCO, MPWR, JBL, NTAP, ETN, GEV, CEG, VST, and
  Samsung / SK hynix / Kioxia (priced in `Memory_ohlc.csv`, different exchange holidays).
  All 22 are S&P 500 members with full daily history; no split/spin-off cliffs as of
  2026-11-06 (largest one-day drop SMCI -33%).
- `--universe aisoft` gives the software list (`AIsoftware_en.csv`, INDEX rows dropped):
  only 15 of 44 names are priced — the fetch step saves OHLC for S&P 500 members only —
  and the page then lists the 29 unpriced names by group in a note. Do not drop that note.
  `--universe sector:technology` gives the Yahoo-sector view, grouped by industry. All
  page wording (h2, captions, read-out) follows `bundle.universe` (`label`, `source`,
  `group_kind`); zh group names live in `GRP_TC` in the template.
- Daily series starts only once MA200 exists (~2025-08 with the current file). The long
  run uses 10/40-week averages on the spliced weekly bars from 2015 — with **today's**
  list, so it carries survivorship bias (early years read too bullish; for a hand-picked
  theme list it is worse than for an index); the page says so, and the percentile it
  reports is a lower bound on the true one. Weeks with fewer than 60% of members warmed
  up are dropped (`min_n`; the old fixed `>= 10` was sized for 83 tech names).
- The transition matrix (state 21 sessions ago → now) explains *why* the ratio moved;
  the read-out's "單日衝擊" line names the session with the largest one-day fall in net
  and the events catalogued that day.
- Read-out verbs come from signs: on 2026-11-06 all three ≥3-name groups fell, and the
  first draft still said 「上升最多的是 CSP（+67 → +33）」. 「只剩 N 檔維持」 only when
  fewer than half held; a single new bull is named, not 「1 檔以…為主」.
- Extremes are said in words: a percentile of 0 reads 「為近一年最低」, not 「第 0 百分位」
  (`pctTxt()`), and zero counts read 「沒有一檔維持」/「同期沒有新進多頭」.
- The weekly series feeds section 「預警檢驗」 (see below) — change `trend_regime_weekly.csv`
  and that section changes with it.
- As of 2026-11-06, AI hardware: bull 0%, neither 68%, bear 32%, net -31.8 (lowest of the
  daily year) vs market +18.9; a month earlier +59.1 vs -5.1. All 14 bulls left (13 to
  neither, KLAC to bear); the largest one-day fall was 10-14 (E03 CPI, E04 Barclays AI
  hardware downgrade). The software list on the same date: net -6.7.
- As of 2026-11-12: AI hardware bull 14%, neither 46%, bear 41%, net -27.3 vs market +26.4;
  tech -11.1% / semi -21.5% from their highs. Events that week: E22 hot October CPI, E23
  Nvidia probe worries, E24 CoreWeave lifting memory, E25 Jensen Huang stepping down as
  Nvidia CEO (Kress interim; the release gives no reason — do not supply one), E26
  Corteva -24.3% on earnings (real, under the -60% cliff threshold), E27 Nvidia Q3 on
  11-18 (previewed, rewrite with the outcome next refresh). SMCI -11.3% and GPN -12% on
  11-12 found no source — data moves only.
- **SNDK 8-for-1 split, confirmed by our own data (2026-11-21 refresh):** the 11-12 close
  was 937.46 unadjusted and 117.18 after Yahoo back-adjusted the whole history (exactly 8×),
  so no cliff reached the analysis and all 22 names stayed in. Market cap ÷ close (~955M
  shares) fits the post-split price.
- As of 2026-11-27 (half-day Black Friday session; 11-26 closed): AI hardware bull 5%,
  neither 33%, bear 62%, net -57.1 (lowest of the daily year), weekly -57.1; market +19.3. The
  week: 11-24 ^SOX -7.88% (ADI -17.4%, HPE -16.3%), 11-25 -0.65%, 11-27 +4.69% (COHR +14.1%).
  Events: E31 rewritten with the outcome (Benzinga: Q3 GDP second estimate 4.3% vs 3.4%
  advance; October PCE 3.8% y/y, core 3.3%), E36 11-24 chip give-back (Quantisnow), E37 HPE
  after its report, E38 ADI despite a record quarter, E39 11-27 early close with chips leading
  (Yahoo), E40 11-27 optical rebound (24/7 Wall St.). HPQ +11.5% (11-25) and VRTX -5.2%
  (11-27) were not searched — data moves only. **Top-ten share went negative** (-8.4%: the
  ten largest lost cap over 12 months while the index rose 7.7%); 「只貢獻了 -8%」 read wrong,
  so all three places that word `top10_share_of_12m_gain` now branch on its sign.
- As of 2026-12-31 (refresh the same day, 22:43 UTC; last session of 2026, 01-01 is a holiday, so the week labelled
  2027-01-01 and December are both complete): fourth straight down day, ^GSPC 7,265.61 (-0.90%), 62 of 491 up. AI hardware
  bull 9%, neither 32%, bear 59%, net -50.0 (1y 4th percentile), weekly -50.0; market -6.3 (from +0.2). ^SOX 9,339.92
  (-1.60%, -36.2% from 06-22). %>40-week: S&P 51%, tech 52%, semis 28%, AI hardware 18%; rebuilt S&P -7.5% / equal weight
  -3.8% from the high; McClellan -30 (from +89 on 12-24). Strategy unchanged: S&P 500 (2025-05-16) and tech (12-18)
  holding, semis / AI hardware in cash since 10-23; nothing provisional. December KD confirmed: KO, VTRS cross down from
  the high zone, no low-zone cross up. Events E121-E129: NYT report (anonymous officials) that the US weighs new Iran strikes, oil
  and yields up, airlines / cruise lines down, XOM / CVX up; 15% refined-copper tariff (FCX +12.5%); NVDA (Singapore
  Megaspeed case), MU (ninth straight fall), BG, CHRW, CARR. ARE, LYV, IBKR found no source for a cause. WebFetch DNS
  fails, so rows rest on search results. Wording fixed in the template: %>20-day read 「反彈到 39%（短線止跌）」 because it sat
  above the 50-day reading, though it had fallen from 66% within five sessions -- now branches on `latest.bounce.ma20`; and
  `relapsing` in `breadthDirection()` (deteriorating with a McClellan peak ≥ +30 in the last five sessions) says
  「內部反彈後再度退潮」 instead of 「持續退潮」. ^SOX 「今年以來」 (+31.9%) and 「近 1 年」 (+30.3%) differ at year-end because
  the latter counts 252 sessions (from 2025-12-30); both are right.
- As of 2026-12-30 (refresh 2026-12-31; Wednesday, so the last weekly bar is labelled 2027-01-01 and unfinished): three
  down days after the Christmas rally (^GSPC -0.16 / -0.34 / -0.84% to 7,331.44; 65 of 492 up on 12-30). AI hardware bull
  18%, neither 23%, bear 59%, net -40.9 (1y 6th percentile), weekly -31.8; market +0.2. ^SOX 9,491.35 (-1.49%, -35.1% from
  06-22). %>40-week: S&P 54%, tech 53%, semis 28%, AI hardware 23%; rebuilt S&P -6.7% / equal weight -3.0% from the high;
  McClellan +10 (from +89 on 12-24). Strategy: S&P 500 (2025-05-16) and tech (12-18) holding, semis / AI hardware in cash
  since 10-23; no provisional signal. Events E100-E120: Cuba strikes (12-28), Trump leaves the chip export bill unsigned so
  it becomes law 01-01 (E99 updated), CXMT off the Pentagon list (MU -1.8 / -4.5 / -2.0%), Gemini code theft and the cyber
  rally, Moderna's appeal win, Fed minutes (12-30). LEN, FICO, FIS (12-30) and the refiners (12-29) found no dated source.
  **Again recovered from the live artifacts**: a run on 12-30 22:50 UTC published 12-30 pages without its commit reaching
  this branch (cause: the scheduled task had no
  repository attached; attached 2026-12-31, and the test run's push, 0dd480a, reached the branch). Events and code were ported and the rows re-checked by search (WebFetch DNS fails for every
  source): E119 lost an inventory figure no search confirmed and E114 now cites Pomegra. Code: `latest.bounce` (McClellan
  peak and best %>20-day of the last five sessions) and `latest.down_streak` in build_report_data.py feed the `fading` state
  in `breadthDirection()` (four-week fall, McClellan still > 0 but under half its five-session peak: 「反彈後又轉弱」);
  majority-bear wording that names the remaining bulls; all-bulls-held wording; mismatch sectors split by 3-month breadth;
  strategy caption dated by the data date on an unfinished week. `index_ohlc.csv` now also has ^NDX (unused); ^SP500-45
  still has only 7 bars. Method text no longer says there is no volume data, nor guesses why names were excluded.
- As of 2026-12-24 (refresh 2026-12-25; early close, 12-25 a holiday): AI hardware bull 18%, neither 32%, bear 50%, net
  -31.8 (1y 9th percentile; -45.5 on 12-22); market +11.4. ^GSPC 7,430.93 (+0.71%), ^SOX 9,743.25 (-0.90%, -33.4% from
  06-22). %>40-week: S&P 60%, tech 55%, semis 33%, AI hardware 27%; rebuilt S&P -5.2% / equal weight -1.9% from the high;
  McClellan +89. Strategy: S&P 500 and tech (bought 12-18) holding, semis / AI hardware in cash. Events E87-E99: chip
  export bill through Congress (12-21) and the 12-22 selloff (CDNS -13.9%, COHR -12.6%), Trump's reservations (12-23) then
  「will sign」 (12-24; no report of a signature yet), core PCE 3.4%, the six-month US-China truce extension.
  **These rows, and a batch of code fixes, were recovered from the live artifacts**: a scheduled run had published 12-24
  pages but its commit never reached this branch. Before a refresh, compare the live page's data date with the branch; if
  the page is ahead, read_file it, diff against a local rebuild and port both events (`events_all`) and code. Recovered:
  the `rebounding` state in `breadthDirection()` (fell over four weeks, McClellan now > 0), exact-half wording in the
  spread read-out, no-bulls-a-month-ago wording, ^SOX caption when the dates match. `analysis/market_week.py` (rewritten
  here; the original was not on the page) decides whether a weekly bar is final, holidays included, for kd_signals,
  regime_backtest, build_report_data and sox_review: the week labelled 12-25 is complete, so nothing is 「暫定」. Its
  calendar matches all 3,017 ^GSPC sessions except the two days of mourning (2018-12-05, 2025-01-09).
  Event `tickers` are separated by `|`: 17 older rows used commas, so their moves never showed; fixed.
- As of 2026-12-18 (refresh 2026-12-20; the session moved to a new container mid-refresh, so the uncommitted event rows
  and every scratchpad script — including the deck tooling (render.js, make_pptx.py, cap*.js, bchart.py, deck_study.py)
  — were lost; the events were rewritten from the conversation, the deck tooling was not recreated): rebound week, ^GSPC
  +3.19% on 12-17 and +1.46% on 12-18, ^SOX +8.65% on 12-17. AI hardware bull 18%, neither 41%, bear 41%, net -22.7 (from
  -68.2 on 12-10); market +0.8. %>40-week: S&P 52%, tech 57%, semis 33%, AI hardware 27%; rebuilt S&P -7.1% from the high;
  ^SOX 10,194.41, -30.3% from 06-22. **Tech strategy bought on the 12-18 week** (complete week, not provisional); S&P 500
  still holding, semis / AI hardware in cash. Events E78-E86: 12-10 Broadcom Q4 (released 12-09 after the close; AVGO
  +2.0% on a -2.9% day — its +8.7% on 12-11 had no dated source), 12-11 Dell -8.8% on Nvidia keeping ownership of AI
  systems for regional clouds, 12-14 BMY milvexian miss and TTWO on an AI video model (reported attribution), 12-15
  Oracle +9.9% on results and $42B Google/Meta contracts, 12-16 Jabil +21%, 12-17 Nvidia-led chip rally (Anthropic
  purchase report, export policy), 12-18 Nike's miss and quadruple witching. E74 (Micron) moved to its reaction session
  12-18 and rewritten with the outcome: beat and guided above consensus, HBM sold out for next year, MU -6.2%.
- As of 2026-12-10 (refresh 2026-12-11; the scheduled fetch had not run since 12-10 10:25 UTC, so the user had it
  triggered by hand — `gh workflow run daily-fetch.yml --ref main`, run 48756441906, committed 09:45 UTC): broad selloff,
  ^GSPC -2.91% (largest since 11-20), ^SOX -4.69%, only 27 of 492 up. AI hardware bull 0%, neither 32%, bear 68%, net
  -68.2 (lowest of the daily year); market -0.6 (first time below 0 in this run of refreshes). %>40-week: S&P 52%, tech
  45%, semis 11%, AI hardware 5%; rebuilt S&P -10.4% from the high; ^SOX 8,794.95, -39.9% from 06-22. The provisional
  tech buy shown on 12-09 (week labelled 12-11) did not hold — tech is back in cash since 11-20, which is what the 「暫定」
  wording was for. Events: E75 November CPI 3.7% the day after the hike (BNN Bloomberg), E76 Nscale paused its West
  Virginia data-center build over financing (CAT -7.8%; Motley Fool), E77 Ciena's inventory charge and target cuts
  (CIEN -11.6%; AlphaStreet). URI -10.2% had no company cause in coverage — data move only.
- As of 2026-12-09 (refresh 2026-12-10; Wednesday, so the last weekly bar is labelled 12-11 and unfinished): AI hardware
  bull 5%, neither 27%, bear 68%, net -63.6 (lowest of the daily year); market +14.9. ^SOX 9,228.14 (+3.29% on 12-09,
  -36.9% from the 06-22 high). Rebuilt S&P -7.6% / equal weight -2.0% from the high; %>40-week: S&P 59%, tech 55%, semis
  22%, AI hardware 18%. Events E67-E74: 12-07 Tesla-SpaceX merger talks ended (TSLA -10.4%) and chip selloff (NVDA -5.7%,
  SNDK -11.4%, MU -6.7%); 12-08 Charter on Cox synergies / AT&T's weak broadband outlook (+11.5%), AutoZone fell on a beat
  (-6.7%), AppLovin +11.4% despite Culper's short report; 12-09 Micron +11.1% as its CHIPS Act buyback restriction
  expired, and the Fed's 25 bp hike to 4.00-4.25% (12-0, dots imply two 2027 hikes); E74 previews Micron's 12-17
  earnings. KVUE and WBD are among the 9 one-bar exclusions this fetch. **Two fixes:** the verdict title said
  「中短線廣度走平」 while the headline said 「內部持續退潮」 — %>50-day fell 73→59 over four chart points with McClellan
  -8.5, so `deteriorating` was true but the verdict had no branch for it; it now says 「正在轉弱」. And the tech strategy
  showed a buy dated 2026-12-11, the unfinished week's Friday label: `ma_cross_view.js` now takes `o.asof` (both pages
  pass it) and marks a signal on an unfinished final week 「暫定」 in the table, with a sentence that it is only confirmed
  at Friday's close.
- As of 2026-12-04 (refresh 2026-12-05): AI hardware bull 9%, neither 27%, bear 64%, net -54.5 (1y 1st percentile),
  weekly -50.0; market +20.4. ^SOX 9,362.48 (-6.40% on 12-04, -36.0% from the 06-22 high); its 50-day fell below the
  200-day on 12-03. Week: 12-01 chips' best December start in ~30 years (E62), 12-02 SWKS -8.4% (E63), 12-03 cyber
  rally on an NSA warning + Biogen lupus data (E64/E65), 12-04 Nvidia missed its 10-Q deadline (material weakness) and a
  WSJ report on OpenAI revenue (E66; NVDA -7.8%, ORCL -9.4%). Top ten's 12-month cap change negative again (-23% of the
  gain). Strategy 55/40: S&P 500 holding, tech / semis / AI hardware in cash. **AES and TECH came back with one bar** in
  this fetch and were excluded (like EA / EQR / AVB) — no cause looked up; check the next fetch.
- As of 2026-11-30 (refresh 2026-12-01): AI hardware bull 5%, neither 32%, bear 64%, net -59.1 (lowest of the
  daily year), weekly -54.5; market +17.9. **SNDK resumed daily bars** (priced through 11-30), so all 22 count
  again and the 11-27 net reads -59.1 on 22 names (it was -57.1 on 21 in the 11-27 report). 11-30: ^GSPC +0.65%,
  ^SOX +2.74%, but only 183 of 493 rose; storage led (STX +10.6%, WDC +10.1%). Event E41 (Kalkine: storage-led
  month-end rebound, narrow — decliners ~1.6× advancers; Seagate CFO at UBS on demand and buybacks). GOOG/GOOGL
  +7%, PANW +10%, CRWD +8% and LULU -6.4% found no dated source — data moves only. Strategy 55/40: S&P 500
  holding; tech, semis and AI hardware in cash. Wording fix: the signal-board line 「%>200日均線卻只在第 N
  百分位」 was fixed text and read wrong when breadth's percentile (41) was above the index's (10); it now picks
  卻只在 / 反而在 / 也在 from the gap (≥10 points).
- As of 2026-11-23 (refresh asked as 「更新資料日至11-20」; main already had 11-23 and the
  user chose it): AI hardware bull 0%, neither 48%, bear 52%, net -52.4 (lowest of the daily
  year), weekly -57.1; market +7.3. 11-20 crash (^GSPC -3.70%, ^SOX -10.73%, NVDA -14.0%) and
  11-23 rebound (^GSPC +4.73%, ^SOX +14.03%, NVDA +31.5%, 410 of 492 up). Events: E33 (11-20,
  Reuters via Business Recorder: SEC probing Nvidia's accounting — anonymous sources, labelled),
  E34 (11-23, CNBC: board reinstates Huang as CEO, Kress stays CFO — no reason given, don't
  supply one), E35 (11-23, Yahoo Finance: best day since April 2025). fool.com and
  finance.yahoo.com fail WebFetch DNS here — rows were written from search results that
  quote the sources; CRWD -8.9% on 11-23 found no source (data move only). ^SOX page: after
  the rebound the current distance (-34.5%) is no longer the episode's low (-42.5%, 11-20);
  the episode now ranks by its own low (`ep_low`, `ep_trough`) and the headline names both.
- As of 2026-11-19: AI hardware bull 0%, neither 59%, bear 41%, net -40.9 daily (1y
  percentile ~1) / -54.5 weekly vs market +4.7; tech -16.5% / semi -30.0% from their highs.
  The 11-20 crash (^GSPC -3.70%, ^SOX -10.73%) is **not** in this report: the constituent
  data end 11-19, so no event row was added for it (a row dated after the data date would
  render as 「即將」). Add it next refresh. Events: E27 rewritten with the outcome (Q3 revenue
  $115.8B, Q4 guide $130B ±3% excluding China data-center compute; NVDA -2.9% on 11-18),
  E28 11-13 tech-led fall, E29 11-16 chip slide (source's own attribution, labelled),
  E30 11-19 six-day losing streak (WSM -15.2%), E31 11-25 GDP + PCE preview. nvidianews.
  nvidia.com does not resolve from these containers — E27 cites StockTitan's copy of the
  release. Event categories are only macro / industry / stock; a market-wide wrap goes
  under macro.

## Official index (`index_ohlc.csv`, asked 2026-11-13: 「加抓 ^SP500-45 官方指數並列比較」)

- The fetch step's `fetch_indices()` saves `INDEX_SYMBOLS` (`^SP500-45` S&P 500 Information
  Technology, `^GSPC` S&P 500, `^SPXEW` S&P 500 Equal Weight, `^SOX` PHLX Semiconductor) as
  **daily** bars for 12 years to
  `data/weekly_reutin/index_ohlc.csv` (same columns as `sp500_ohlc.csv`). It runs last, in
  its own try, so a Yahoo failure cannot cost the constituent files.
- `regime_backtest.py` (`OFFICIAL`, `official_weekly`, `compare_official`) resamples it to
  W-FRI, rebases it onto the rebuilt tech level at the first common week (`tech_off`,
  `tech_off_dd`) and writes `official.tech` in the JSON: total / 52w / 13w return, distance
  from high, max drawdown, peak, weekly-return correlation, annualised tracking error, beta,
  and `lags` when the official series ends before our data. Every statistic still uses the
  rebuilt index — the official one is drawn (dashed, same blue) and tabled (`t-bt-off`)
  beside it, and is in the xlsx 週線 sheet as cols P/Q when present.
- Missing file → `available: false`; the page says the data aren't in yet. Never fill the
  gap with another series: Alpha Vantage has no ^SP500-45, and its `SIXT` is the capped
  Technology *Select Sector* index (XLK's), a different index.
- The scheduled job runs **main's** fetch script, so the file only appears once the fetch
  change is on main. Pushed to main on 2026-11-13 at the user's request (469a898 with the
  first three symbols, then 9c0834e adding ^SOX — that file only each time); the first scheduled run after that should commit `index_ohlc.csv` — bring it in
  with the usual `git checkout origin/main -- data/weekly_reutin` and check the official
  lines/table replaced the "not in yet" note. **First data (2026-11-21):** ^GSPC, ^SPXEW and
  ^SOX came back with daily history from 2014-11; ^SP500-45 with **one bar** (11-20) — Yahoo
  gave no history for it. Series with fewer than 52 weekly bars are not drawn or compared
  (`MIN_OFFICIAL_WEEKS`); the page says how many bars there are instead of 「not in yet」.
  Official series are **clipped to our data date** (`last=daily.index[-1]`): the index file
  can run a session ahead (it had 11-20 while members ended 11-19), and an unclipped final
  week would compare a crash day against a week without it. Rebuilt S&P vs ^GSPC daily:
  -0.34/-0.40, -1.97/-1.92, -1.06/-1.03, -2.09/-2.02 (11-13..11-19). Survivorship measured:
  2015-08 → 2026-11 rebuilt cap-weighted +434% vs ^GSPC +264%, rebuilt equal weight +487%
  vs ^SPXEW +177%; rebuilt semi +2254% vs ^SOX +1528% (different index, so only partly bias —
  `offProxy` makes the caption say 「有一部分來自」 for ^SOX and ^SP500-45). Our 83-name "technology" uses Yahoo's sector, not GICS, so expect a
  gap; why exactly (which names differ) has not been checked against S&P's list.

## ^SOX review page (`analysis/sox_review.py`, asked 2026-11-21: 「費城半導體指數檢視並發佈」)

`python analysis/sox_review.py` (after `regime_backtest.py`) → `analysis/reports/sox_review_<asof>.html`,
its own artifact. Reads ^SOX from `index_ohlc.csv`, so its data date can be a session
**ahead** of the constituent reports (2026-11-20 vs 11-19). CSS is copied from
`report_template.html` at build time (same look, nothing forked by hand); the payload and all
prose follow the same no-typed-figure rule. Sections: masthead (close, distance from the
high, YTD / 1y / 3m, vs 50/200-day), weekly log chart + drawdown with ≥20% episodes shaded
and the rebuilt S&P semiconductor index dashed (presets 1/3/5 years / all), the episode
table, 130-session daily K-line with MA50/200 and event IDs (labels stacked in rows above
the plot; on phones numbers only, max 5 rows, the rest as ticks), the events table with
^SOX's own move, ≥5% down days per year, the ten worst days, and ^SOX vs the rebuilt index
on common weeks only (cut at the members' data date, so its ^SOX figures differ from the
masthead and the caption says so). First run 2026-11-20: 8,408.59, -42.5% from 14,634.72
(2026-06-22), 2nd-deepest of 6 ≥20% episodes since 2014-11 (2021-12 peak: -46.5%);
11-20 -10.73% (4th-worst day of 3,017); 13 days ≤ -5% in 2026 vs a previous yearly max of
10 (2020); weekly correlation with the rebuilt index 0.96. E32 (11-20, BNN Bloomberg) was
added for this page; the constituent reports will show it from the next refresh on.

## McClellan oscillator panel (both pages, asked 2026-11-21: 「SP500及費城半導體指數兩篇, 加入麥克連擺盪指標圖及分析」)

One implementation for both pages: `analysis/mcclellan.py` (`study()`: chart series, current
reading, declustered extreme readings and their 10/20-session index returns against every
day as the base, divergence of the last 20 sessions vs the 40 before) and
`analysis/mcclellan_view.js` (three stacked panels — index, oscillator bars with thresholds,
summation index — plus the read-out; inlined at build time through `__MCC_JS__` by
`build_report.py` and `sox_review.py`). Never copy it into either page. The oscillator is
`advance_decline()`'s ratio-adjusted 19/39 EMA spread; the first 39 sessions are dropped as
warm-up, so the history is ~2 years (2025-01 on). Thresholds: S&P 500 ±60 (the signal
board's); a small group uses its own 10th/90th percentiles (semis -80/+80). Divergence needs
a 5-point difference in the oscillator (`DIV_TOL`) — on 2026-11-19 the S&P lows were -79.1
vs -79.0, which must read 「看不出背離」, not 「同步創低」. 2026-11-19: S&P -79.1 (1st
percentile, oversold); after past ≤-60 readings the 20-day median was +2.18% vs +1.30% for
all days (5 done — 相差不大). Semis -84.9, positive divergence (^SOX lower low, oscillator
-84.9 vs -127.2). `daily_group()` now also writes each group's A/D line, McClellan and new
highs/lows (tech, semi, AI-hardware daily files).

The comparison section lists the rebuilt index's members (asked 2026-11-24: 「和 S&P 500 半導體
成分股比較..列出個股」): `regime_backtest`'s `constituents.semi` (cap, weight, MA alignment,
1-month, from 52-week high, AI-hardware group) plus 3-month, 1-year and since-^SOX-high
returns and 50/200-day position computed in `sox_review.py` from our closes, cut at the
members' data date. Sortable by any column; the summary line is generated (top-3 weight,
alignment counts, median since the high, worst and most resilient names). 2026-11-19: top
three NVDA/AVGO/AMD 68% of the weight; 1 bull, 7 bear, 10 neither; since 2026-06-22 median
-35.3%, worst INTC -60.5%, best SWKS +3.3%.

^SOX's own members (asked 2026-11-24: 「費城半導體指數, 成份股比較」, then 「SOXQ 持股 查alpha
vantage」): `data/tableau/sox_members_soxq.csv` is a **sourced snapshot** — Invesco SOXQ
(tracks the PHLX Semiconductor Sector Index) holdings from Alpha Vantage `ETF_PROFILE`,
last_updated 2026-11-20, 30 names + cash/securities lending (dropped); one row has no
ticker in the source (Tower Semiconductor) and is left blank, never filled in. Invesco and
Nasdaq's index pages were refused by the network policy; the user approved adding
www.invesco.com and indexes.nasdaqomx.com to the environment, but the download itself was
then refused by the permission check — Alpha Vantage is the route that worked. Refresh the
snapshot by calling ETF_PROFILE for SOXQ again; the page prints its as-of date. Overlap on
2026-11-20: 17 of the 30 are in our 18 (76.0% of the weight), COHR is S&P 500 but Yahoo
puts it in scientific instruments (2.2%), 12 are not S&P 500 and unpriced (21.8%: TSM,
ASML, MRVL …); SWKS is in our 18 but not in ^SOX. The priced 18 as a **buy-and-hold basket
from the ^SOX high** (weights at the high backed out as w / (1 + r)) fell -33.4% vs ^SOX
-35.6% to 11-19 — 相差不大. Weighting since-peak returns by *today's* weights gave -29.5%
and the wrong conclusion (it under-counts the names that fell most); keep the basket form.

**Non-S&P 500 ^SOX members are fetched** (asked 2026-11-24: 「12 檔非 S&P 500 成分股加入抓取，推到
main」): `fetch_sox_extra()` (pushed to main as 2a795aa with the members CSV) reads
`data/tableau/sox_members_soxq.csv`, keeps members not in `SP500.csv` (TSM, ASML, MRVL, ALAB, ARM,
CRDO, GFS, ENTG, MTSI, LSCC, TSEM, SITM) and writes `sox_extra_stocks.csv` + `sox_extra_ohlc.csv`
(same mixed 1wk/1d layout), last in the run and in its own try. The CSV now has `fetch_symbol`:
the source's `symbol`, except Tower Semiconductor (blank in the holdings) → **TSEM, from Alpha
Vantage SYMBOL_SEARCH**, recorded in `fetch_symbol_source` and marked 「*」 on the page. The S&P
500 breadth never reads the extra file. Until the first scheduled run after 2a795aa commits it,
the page says the names were added to the fetch and shows 「無價格資料」; bring it in with
`git checkout origin/main -- data/weekly_reutin`. Mock-tested with a fake yfinance (an empty
download is skipped) and with a placeholder extra file (29 of 30 priced; wording switches).

**多空排列差 on the ^SOX page** (asked the same day: 「費半分析加入多空排列差分析」): section
「成分股多空排列差」, `spread_study()` in `sox_review.py`, on ^SOX's **own** members (SOXQ list,
priced from `sp500_ohlc.csv` + `sox_extra_ohlc.csv` via `member_closes()`), same rule and
helpers as `trend_regime.py` (`classify`, `shares`) and the same forward test as
`regime_backtest.py` (`fwd_max_dd`, `rank_corr`, `declustered`, H=13, -10%, split at +20).
Daily (MA50/200) and weekly (10/40-week, from the first week ≥60% of priced members are warm)
against ^SOX, with the AI-hardware and whole-market spreads from `trend_regime_*.csv`; a
weight-weighted reading (SOXQ weights); state now vs a month ago per member. 2026-11-19, 18
priced (78.2% of weight): net -38.9 (1 bull / 9 neither / 8 bear; 1y percentile 1), weighted
-18.1, AI hardware -40.9, market +4.7; weekly -44.4 (10th percentile since 2015-08). Weekly net
vs ^SOX: rank corr with past 13w 0.77, with forward 13w max drawdown 0.06 — confirms, doesn't
warn; ≤ +20 → 37% chance of a ≥10% fall in 13w vs 17% above, median forward return 7.2% vs
8.4%. Latest daily fall through 0 on 2026-10-30, ~19 weeks after the ^SOX high (06-22), ^SOX
then -27.0%. The member table's wording (「沒有價格」 / 「已加入每日抓取」 / 「價格來自
sox_extra_ohlc.csv」) follows `extra_file` and each row's `priced` — the old fixed line
「每日抓取程式沒有抓價格」 went false the moment the fetch change landed.

**First extra-member data (2026-11-28 fetch, data to 11-27):** `sox_extra_ohlc.csv` arrived
with all 12 names, 503 daily bars each, weekly history from 2014 for most (ALAB 2024-03, ARM
2023-09, CRDO 2022-01, GFS 2021-10, SITM 2019-11); no cliffs (CRDO's +48% / -31% days are
below the break threshold). All 30 ^SOX members are now priced: spread -60 (1 bull / 10
neither / 19 bear), weighted -49.4, weekly -63.3 (6th percentile since 2015-08, 24 names warm
then); the 30-name basket from the ^SOX high -37.7% vs ^SOX -37.2% — a check that the weights
and prices line up.

The ^SOX page's breadth and McClellan sections still use the 18 S&P 500 semiconductor names
(their long series come from `breadth_sector.py`). While ^SOX's own members were unpriced the
caption said they were not in our data; once all are priced (`spread.n == spread.n_list`)
it says the section keeps the 18 and points to the spread section by its live h2. No member
count of ^SOX is typed. Its section numbers are generated from the visible sections.

## Share above moving averages, long run (section 03 first chart, asked 2026-11-13)

「站上均線的成分股比例 模倣加SP500指數/等權重指數之比較, 拉長時間序列, 加Slide bar」.
`breadth_sector.long_weekly()` → `breadth_long_weekly.csv`: spliced weekly closes (1wk bars
before the daily slice + daily resampled W-FRI), % above the 4/10/40-week MA (≈20/50/200
days), and S&P 500 cap-weighted (chain-linked, constant shares) and equal-weight indices,
from the first week 60% of today's names have a 40-week MA (2015-08). If `index_ohlc.csv`
holds `^GSPC` / `^SPXEW` they are added (`official_cw`/`official_ew`), started on the
rebuilt lines at the first common week. Payload `ma_long` (+ `ma_long.daily`, the full
daily breadth since MA20 exists — the old 1-year chart arrays are thinned to ~55 points).
`drawMaPanel()` / `twoPanel()`: indices (log) over shares (0-100%), a 週線/日線 toggle, a
`rangeBar` per basis, end labels give the change over the window shown. **Survivorship is
large here**: rebuilt 2015-08 → 2026-11 cap-weighted +442%, equal-weight +481% — equal
weight beating cap weight is the opposite of what the real indices did, so it is bias, and
the caption says so; the dashed official lines will show its size once fetched.

Tech alone (asked 2026-11-13: 「單獨加上科技股站上均線比例與指數/等權重比較」): the second
panel in section 03 (`f-mt`), same `drawMaPanel(cfg)` with `id: "mt"`. Data:
`breadth_long_weekly_tech.csv` (long_weekly on the 83 Yahoo-technology names) and
`breadth_daily_tech.csv` (`daily_group()`: 20/50/200-day shares + chain-linked daily
indices). Its cap-weighted line equals regime_backtest's rebuilt tech exactly (×12.01 since
2015-08). Official overlay: `^SP500-45` only (no official tech equal weight). The subtitle
compares each tech share with the whole market, choosing 高於/低於/差不多 (<3 points) from
the numbers. 2026-11-12: tech above 200/50/20-day 59/46/48% vs market 65/72/68%.

Semiconductors alone (asked 2026-11-13: 「半導體也單獨加上站上均線比例與指數比較」): third
panel (`f-ms`, `id: "ms"`), `breadth_long_weekly_semi.csv` / `breadth_daily_semi.csv`, the
18 names of `SEMI_INDUSTRIES` (= regime_backtest's semi index, ×25.09 since 2015-08).
Official overlay: `^SOX` (added at the user's request the same day). It is the PHLX index,
not S&P — different members (non-S&P 500 names) and weighting — so the caption says the gap
is not all survivorship. With 18 names one stock is ~6 points; the caption says so.

AI hardware alone (asked 2026-11-19: 「AI 硬體也單獨加上站上均線比例與指數比較」): fourth
panel (`f-mh`, `id: "mh"`), `breadth_long_weekly_aihw.csv` / `breadth_daily_aihw.csv`, the
22 names of `AIhardware_en.csv` (17 with a 40-week MA in 2015-08). Its equal-weight line
ends where regime_backtest's `aihw` does (5255.07 on 2026-11-12). No official line — it is
a hand-picked list; the caption says so, and that its survivorship is the worst of the four.
The caption also separates this measure (close above one MA) from the 多空排列差 (close >
MA50 > MA200). It names that section by its live h2, never by a typed 「第 07 節」. 2026-11-12:
above 200/50/20-day 32/18/36% vs market 65/72/68%; 40-week 32% (14th percentile).
Rebuilt on pandas 3.1.1 (new container): outputs matched the pandas-2 files to 1e-13 except
two weeks of %>4-week (one name each, a close sitting exactly on its average).

## Equal weight vs cap weight, split by stock (section 「等權重與市值加權拆解」, asked 2026-11-29)

Asked after two chat questions (「9月起AI等權重漲超加權指數, 是那些個股造成」, 「2026年9月至高點, SP500等權重拉升
個股?」): 「加入報告，等權重與加權拆解」. `analysis/ewcw.py` (`study()`, called by
`build_report_data.py` → payload `ewcw`, ~87 KB) ships our closes on the dates the page can pick —
the last 12 month-ends, the latest close, and for each start the equal-weight and cap-weight highs
after it — plus constant shares (latest cap / latest close), sector (with `SECTOR_OVERRIDES`)
and the AI-hardware groups. The page (`renderEwcw()`, called from `renderCharts()`) does the
attribution itself, buy-and-hold from the start close: stock i adds r_i/N to equal weight and
w_i·r_i to cap weight, gap = Σ(1/N − w_i)·r_i. Controls: universe (S&P 500 / AI-hardware list),
start month-end (default three month-ends back), end (latest / 等權重高點 / 市值加權高點 /
later month-ends; same-date choices merged). Highs: official ^SPXEW / ^GSPC for the S&P 500 when
`index_ohlc.csv` has them, else the rebuilt daily lines; AI hardware always rebuilt. A name
enters a window only with a close on both dates (SNDK drops out of windows ending after 11-19);
no market cap → equal weight only. Every read-out clause is chosen from the numbers: the three
stocks pushing the gap most in its own direction, 「比整體差距還大…抵銷了大部分/一部分」 vs
「占整體差距的 x%」, 「遠大於」 only when each weight is ≥ 2× 1/N, 漲勢/跌勢 from the sign, 「分散在
多數股票」 only when the top name is <10% of its side and >55% of names moved that way.
2026-08-31 → 11-04 (^SPXEW high): S&P 500 equal weight +2.2% vs cap weight -0.7% (official
+1.9% / +0.0%); 310 up / 183 down; gap driven by GOOGL/GOOG/NVDA falling (+2.27 of +2.93 points);
equal-weight gain led by healthcare (+1.31 of +2.18). AI hardware 08-31 → 11-27: -25.5% vs
-26.7%; NVDA alone +13.0 points of the gap, the other 18 small names -14.9. Hidden in the
spread view like every section but ai / bt / method.

## Breadth threshold strategy traded on the index (section 03 panels + ^SOX page, 2026-11-29)

Three asks the same day; the third is the rule in use: 「站上40 均線比例下往上穿越 20% 的當週收盤出現進場訊號、
下週起持有加權指數 ^TWII；由上往下跌破 50% 的當週收盤出現出場訊號」. With p = % of members above their
40-week MA: **enter** when p crosses up through 20% (last week < 20, this week ≥ 20) while in
cash, **exit** when p crosses down through 50% (last week ≥ 50, this week < 50) while holding,
otherwise keep the state; read at the week's close, held from the next week's return; cash 0%,
no costs; starts **in cash** at the first week index and p exist (the first holding needs a
real entry). Asymmetry the page states: after a 20% entry the position stays until p has been
≥ 50% and falls back through it. Earlier versions, now gone (don't bring back unasked): the
index's own 10/40-week MAs, then %>10w vs %>40w. **^TWII** (Taiwan TAIEX) is not in our data —
the rule is run on each panel's own cap-weighted index (rebuilt + ^GSPC / ^SOX) until the user
says what ^TWII was meant to be. `analysis/ma_cross.py` `backtest(level, breadth, enter=20,
exit_=50)` → signals (with distance from the running high), round trips, open trade, `eq_s` /
`eq_b`, total / annual / max drawdown, exposure, whipsaws, `hold`, `enter` / `exit`. Payload
`ma_long*.xo.{cw,off_cw}` (p = the panel's `pct_above_40w`); the ^SOX page's `xo` trades ^SOX on
the 18 S&P 500 semiconductor names' p, cut at the members' date. One view,
`analysis/ma_cross_view.js` (strategy named 「廣度策略」; rule text, legends and the dashed 20% / 50%
lines on the breadth panels all come from `enter` / `exit`), inlined through `__XO_JS__` — never
copy it into a page.
2026-11-27 (2015-08 →, 11.2 years): S&P 500 rebuilt +55% vs +447% (holds 17%, 4 trades, mdd
-12.5 vs -31.4; in cash since 2023-03-10); ^GSPC +44% vs +267%; tech +306% vs +1063% (cash since
2026-01-30); semis +312% vs +2137% (mdd -45.5 vs -48.3 — held through 2022) and ^SOX +367% vs
+1396%, both **entered on 2026-11-27**; AI hardware +454% vs +4048%, entered 2026-11-13 (-10.4%
since). For the record: index-MA rule lagged 4-7 points a year (4-6 trades); %>10w vs %>40w held
26-27% of the time with 31-42 trades (S&P +62%). The S&P report's title became 「美股指數市場內部
檢視」 on 2026-11-29 (another session republished the artifact with it; the template carries it).

**Parameters changed to enter 55% / exit 40%** (asked 2026-11-29: 「修改參數, 增加報酬率」).
`param_study()` runs every entry / exit pair on 10-90% step 5 (272 pairs) for the four rebuilt
panels, with a 2021-12-31 train / test split; payload `xo_grid`, drawn as 「廣度策略的參數敏感度」
heatmap after the four panels (`drawXoGrid()`: average or one index, excess annual return or
max drawdown, chosen pair solid box, the user's original 20/50 dashed, hover per index; caption
fully generated). Findings: **no pair beats buy-and-hold on average** (best -3.0 points a year);
trend-following pairs (entry above exit, ~50-55 / 35-40) form a plateau; 55/35 ranks 1st and
55/40 2nd (-3.0, train -6.5, test +1.4); the original 20/50 ranks 171st (-16.2); picking on
2015-2021 alone gives 35/30 (test -2.9). 55/40 was chosen with the whole sample in view — the
caption says so. With 55/40 (2026-11-27): S&P 500 rebuilt +235% vs +447% (mdd -20.2 vs -31.4,
holding since 2025-05-16); tech +577% vs +1063% (sold 11-20); semis +2126% vs +2137% (mdd -22.5 vs
-48.3, sold 10-23); AI hardware +3629% vs +4048% (sold 10-23); ^SOX +1268% vs +1396%. The rule
sentence branches on enter < exit (mean-reversion wording) vs enter > exit (「介於兩者之間時維持
原狀態」). Don't re-tune per refresh — keep 55/40 fixed unless the user asks.

**Signal smoothed to a 13-week average** (asked 2026-11-29: 「美股指數即可，不用 ^TWII; 站上 40 週均線比例取
13週平均, 再計算一次」). ^TWII is dropped — US indices only. `ma_cross.SMOOTH = 13`, `signal_line()`
(13-week rolling mean of %>40-week MA, min 13 weeks) feeds both `backtest()` and `param_study()`;
thresholds stay 55 / 40. The smoothed line is drawn black dashed on the breadth panels
(`ml.p40s`, ^SOX page `breadth.p40s`) and every label names the 13-week average. Start moves to
2015-11-20 (warm-up). 2026-11-27 vs the raw signal: S&P 500 12.0%/y (raw 11.4, b&h 16.0, mdd
-31.4 = b&h), tech 19.6 (18.5, b&h 23.9), semis 27.6 (31.8, b&h 31.4; mdd -38.8 vs -48.3), AI
hardware 25.7 (37.9, b&h 39.9), ^SOX 23.7 (26.2, b&h 26.9); 3-4 trades each, all holding (semis
and ^SOX since 2025-08-01). Smoothing lags, so it helps the broad indices a little and costs the
volatile ones. On the smoothed line the grid's best is 40/10 (-1.2, nearly always invested),
55/40 ranks 66th (-6.6), train-only pick 60/10 (test -3.6); still no pair beats buy-and-hold.
Thresholds were not re-tuned for the smoothing — the user only asked to recompute.

**Thresholds re-picked on the 13-week signal: enter 40% / exit 25%** (asked 2026-11-29:
「配合13週平均重新挑門檻」). On the smoothed line the grid's top pairs (40/10, 60/10, 55/10 …) all exit
at 10% and hold 92-95% of the time — close to buy-and-hold; among pairs that really exit, 40/25
ranks 6th (-2.3 a year), train -2.3 / test -2.2 (the most stable), ~6 points less drawdown, 90%
holding. `param_study()` now also records mean exposure (`exp`), and the caption says when the
best pair is ≥ 90% invested. 2026-11-27 with 40/25: S&P 500 rebuilt 15.3%/y vs 16.0 (1 trade,
same mdd), tech **25.0 vs 23.9** (mdd -30.0 vs -34.2) — the only one ahead of buy-and-hold, semis
28.5 vs 31.4 (mdd -38.8 vs -48.3), AI hardware 33.5 vs 39.9 (-39.3 vs -50.8), ^SOX 24.5 vs 26.9
(-41.4 vs -45.2); 1-3 trades each, all holding. Keep 40/25 fixed unless the user asks.

**Thresholds set by the user to enter 20% / exit 65%** (2026-11-29: 「更新參數為入場20%, 出場65%」),
still on the 13-week signal; 40/25 and 55/40 before. It ranks 243rd of 272 on the grid (-20.1 a
year, 18% invested). 2026-11-27: **S&P 500 and ^GSPC never trade** — the 13-week average never
crossed up through 20% after 2015-11 — so the strategy is 0% vs +412% (the view has a
no-signal branch: 「訊號線從未由下往上穿越…全程空手」, 「期間沒有交易」, flat equity caption);
tech 1.1%/y vs 23.9 (1 trade, 2022-09 → 2023-05); semis 11.7 vs 31.4 (3 trades, sold 2026-11-06);
AI hardware 18.0 vs 39.9 (2 trades, sold 2026-11-20); ^SOX 10.0 vs 26.9. All in cash now. The user
set these values; keep them unless asked, and don't re-tune.

**Raw weekly signal again, thresholds enter 50% / exit 60%** (user, 2026-11-29: 「40週均線不取13週平均, 且
更新參數為入場50%, 出場60%; 試算一次」). `SMOOTH = 1` (no averaging); every label drops 「13 週平均」 when
`smooth == 1` and the black signal line is not drawn. Grid rank 187 of 272 (-17.8 a year, 43%
invested). 2026-11-27: S&P 500 rebuilt 2.3%/y vs 16.3 (12 trades, 7 whipsaws, just bought 11-27);
^GSPC 1.2 vs 12.2; tech 7.8 vs 24.4 (bought 11-13); semis 13.9 vs 31.8 (mdd -51.8, worse than
b&h -48.3; cash since 2026-03-20); AI hardware 16.5 vs 39.3 (mdd -25.4 vs -50.8; sold 10-16); ^SOX
12.4 vs 27.2. User-set; keep unless asked.

**Adopted: raw weekly signal, enter 55% / exit 40%, drawdown first** (user, 2026-11-29: 「採用進 55%／出
40%最適參數, 強調回檔幅度, 重寫各報告」). This is the setting in use; keep it unless asked. `backtest()` adds
`episodes` (every buy-and-hold fall ≥ `PULLBACK` = 15%: peak → trough → recovery, the strategy's loss
over the same weeks from its own level at the index peak, held at peak / trough, first exit inside
the fall with the index's distance then, next re-entry vs the exit close), `strat_dd_now` /
`bh_dd_now`, and `strat_ratio` / `bh_ratio` (annual return ÷ |max drawdown|); `param_study()` adds
mean `mdd` per pair, `bh_mdd_avg`, `mdd_rank`. The view leads with 「回檔幅度」 (max drawdown, distance
from the high now, the episodes sentence — 「谷底前已經空手」 vs 「谷底時仍持有…跟著跌滿」, and
「甚至跌得更深…訊號在谷底才賣出」 when the strategy lost more), then 「報酬」 (「這是少跌的代價」 only
when it lagged *and* fell ≥3 points less); stats table opens with drawdown rows; an episode table
follows the chart; the drawdown panel is taller, with both max drawdowns as dotted lines and
「持有/策略」 depths at each trough. The heatmap opens on 最大跌幅 with a drawdown sentence first.
2026-11-27: grid rank 2 (-3.0 a year), average mdd -22.6 vs -41.2 (27th shallowest of 272).
S&P 500 rebuilt mdd -20.2 vs -31.4, 11.4%/y vs 16.3, 4 pullbacks, out before the trough in 3 (the
2025-04 one it sold at the trough, -20.2 vs -18.3), holding since 2025-05-16; tech -22.8 vs -34.2,
sold 11-20; semis -22.5 vs -48.3 at the same 31.8%/y, 9 pullbacks, out in 6 (2022: -21.6 vs -48.3),
sold 10-23, now -14.1 vs -31.9 from the highs; AI hardware -25.0 vs -50.8; ^SOX -24.8 vs -45.2,
26.2%/y vs 27.2. Re-entries mostly bought back above the exit (median +6-8%).

## Briefing deck (asked 2026-11-29: 「…為主題生簡報用HTML 及PPT」)

A one-off 27-slide deck, titled 「美股指數與 AI 硬體股廣度分析」 (renamed by the user 2026-11-29), on the topics the user listed (趨勢與背離, 廣度策略 55/40 and its heatmap, 集中度,
類股, 領導地圖, AI 硬體多空結構, and (added 2026-11-29 as slides 3-6) one breadth page per index — S&P 500, tech, semis with ^SOX, AI hardware — showing only %>40-week MA and its 13-week average, drawn by a one-off script from `breadth_long_weekly*.csv`, 多空排列差 daily/weekly, 時間序列, 預警, 背離定義, 成分股名單). HTML: a Slides
artifact, https://claude.ai/artifact/2YQ932Wf3n9qpvuSWuwGVZ (its own export also gives an editable .pptx).
PPT: `analysis/reports/briefing_2026-11-27.pptx`, one full-slide picture per slide plus speaker notes
(not editable). Charts are screenshots of the 2026-11-27 report; the slide text is typed from that
report's generated read-outs, so the deck is dated and is **not** rebuilt by the pipeline. A new data
date needs a new deck. 2026-12-01 revision (user): larger type (p 30px, labels 28px, h2 58px), charts re-captured
at a 760 px page width so their own labels scale up; slide 2 retitled 「近 1 年指數背離廣度」 using the
report's own chart with its range control set to 「1 年」 — Slides embeds cannot be clicked, so the slide
links to the report artifact for the draggable range; new slide 3 「指數與廣度背離：定義與現象解析」 (near-high
weeks with <60% above the 40-week MA: 18 since 2015, 6% followed by a ≥10% fall in 26 weeks vs 19% for
broad highs); S&P breadth page adds the tech / semis distortion (9.7 of +14.6 points to the 10-09 high came from tech, 5.9 of those from semis, which are a subset of tech —
never add the two;
 ex-tech -3.0% vs -7.1% from the high); tech page 「背離明顯，AI 相關股領先」 (AI-hardware 20 names
gave 33 of 47 points from the 2025-07 breadth peak to the 10-02 high); new slide 「2025 年以來領漲個股解析」.
The one-off numbers came from a scratch script on the 11-27 data, not from the pipeline. Slide 3
「局部放大」 (asked 2026-12-01) is the same report chart narrowed with its own range control (「1 年」 then
the + key) to 2026-07-10..11-27, with ①②③ markers drawn onto the screenshot at 08-14, 10-09, 11-20.
Later the same day: the 「近 1 年」 slide's chart was switched to the 「全部」 range (2015-08 on), and slide 6
(id 1eb39001, a blank page the user added) explains in behavioral terms (40-week MA ≈ recent buyers'
cost, disposition effect, loss aversion, forced selling vs capitulation, FOMO) why a breadth reversal
from high levels amplifies bad news and one from low levels amplifies good news — framed as an
explanation, with the 18-week narrow-high statistic beside it so it is not read as a rule.
Then (user): the 「趨勢與背離」 slide title lost 「近 1 年」 (chart is full range), and slide 11 (id 00ab0b14, a blank
page the user added before the strategy slides) explains why 55% entry / 40% exit: majority back above the 40-week
cost line (+5-point buffer above 50), exit when 60% have broken it, the 15-point band as hysteresis. Evidence from
`xo_grid` and a scratch run of `ma_cross.backtest`: trend-following pairs (entry > exit) average -8.4 points a year vs
buy-and-hold, mean-reversion pairs -18.1; 50/50 instead of 55/40 raises ≤8-week round trips from 5 to 37 across the
four rebuilt indices. Deck is now 26 slides. Then slide 21 (id 03e43a6b, user-added, dark) on the
多空排列差's design and what it adds to %-above-MA breadth: both sides counted (a 10% reading cannot tell mild dips
from full downtrends), the close/MA50/MA200 order, and the 整理 bucket as information (transitions). It also says
what it does not fix: it confirms rather than warns, it is equal-count, and on the AI-hardware daily data it changes
state about as often as a single 50-day MA does (~18 vs ~17 times per name-year, scratch count) — its value is
classification, not noise filtering. Deck is now 27 slides.
**Moved to data date 2026-11-30** (user, 2026-12-01: 「簡報更新到 11-30 資料日; 各頁附上原圖HTML連結」): every chart re-captured
from the 11-30 report (scratch scripts cap2.js / cap_all.js / cap_zoom.js with the ①②③ x positions re-measured, bchart.py),
the one-off study rerun, every figure on every slide replaced, and each slide's footer links to its source report section
(`<artifact url>#<section id>`; sections have ids such as `trend`, `conc`, `sector`, `ai`, `bt`, `members`). SNDK's return
shifted the reconstructed weights: the rebuilt S&P daily high is now 10-06 (weekly bar still the 10-09 week), +15.6% from a
year earlier with tech 10.7 / semis 6.8 points; weekly levels 608.7 (08-14) / 611.5 (10-09). The grid's best pair is now
55/40 itself (rank 1, -3.5 a year). PPT: `analysis/reports/briefing_2026-11-30.pptx`; the 11-27 file stays as the archive.
Then (user, same day): the 背離 slide got a 1/3/5-week table (B vs weeks at a high: share of ≥5% falls; A vs weeks near the
52-week low: median max rise), and slide 20 (id 3becca67, user-added) explains the AI-hardware scope and why it is
studied alone — largest fall (3M -25.1%, worst of all sectors and simulated sectors), the earlier leaders (34 of tech's
48 points to the 10-02 high; 14 of the top 30 since 2025), ~13% of S&P 500 cap with NVDA 41% of the list, spans tech and
industrials, 7 groups to compare. The user's own lines 「背離產生後，指數容易短線大跌」 (divdef) and the timeline's
「確認背離，指數開始大跌」/「跌破50%時…蘊釀反彈」 are theirs; our statistics do not support them — say so, don't rewrite them.
**Moved to data date 2026-12-04** (user, 2026-12-05: 「簡報也更新到 12-04 資料日」): same procedure as 11-30 — every chart
re-captured from the 12-04 report (the zoom window is still 2026-07-03..12-04, so the ①②③ positions held), the study
rerun, figures replaced in place with `upd1204.py`-style exact-string swaps so the user's in-page layouts and wording
survive. Changed states worth knowing: AI hardware now the weakest of the four breadth pages (23% vs semis 28%), two
bulls (TEL held, ANET new), the top ten's 12-month cap change negative (-23%), S&P to-high gain +14.3% (tech 10.2 /
semis 6.4). The user's own cover now carries a presenter line and no KPIs; their pages aistruct / aiweek / timeline /
close sit past the safe area by their own placement. PPT: `analysis/reports/briefing_2026-12-04.pptx`.
**Official dashed lines removed from the deck** (user, 2026-12-06: 「所有虛線官方代表之^GSPC消除, 以突顯漲跌幅」): b40-sp
(`bchart.py` "sp" entry has no official column), trend and zoom (captured from a scratch copy of the 12-04 report with
`ma_long.off_cw` / `off_ew` set to None, so ^SPXEW's dashed line went too). b40-sox keeps ^SOX's dashed line. The
report followed the same day (user: 「報告也移除官方虛線」): `drawMaPanel()` takes `hideOff`, set on the S&P 500 panel
(`ma`) only, so ^GSPC / ^SPXEW are no longer drawn there; their period change stays in the caption as text, which now
says the official lines are left off so the moves read clearly. ^SOX on the semis panel is still drawn (^SP500-45 has
too few bars to draw). The strategy tables' ^GSPC columns are unchanged — they are not lines. With the report clean,
the deck's trend / zoom captures no longer need the scratch variant.
**Slide 2 `concept`** (user, 2026-12-06: 「簡報也加一頁廣度概念」): 「廣度看的不是指數漲多少，而是多少股票跟著漲」 —
three cards (是什麼 / 怎麼用 / 要注意) and a one-line takeaway, figures typed from the 12-04 report's section 01
(`#intro`), footer links there. Deck is now 28 slides.
**Moved to data date 2026-12-18** (user, 2026-12-20: 「簡報更新到 12-18」). The old scratch tooling was lost with the container
on 12-18, so it was rebuilt and **saved in `analysis/deck_tools/`** (copy the folder to a scratch dir, pull the artifact's
files into `deckart/project/` there, and run from that dir — the scripts use `__dirname` for `img/`, `render/`, `bchart/`):
`cap.js <date>` (report panels at 760 px, 2x: union box of legend + chart per image), `capzoom.js` (range control 「1 年」
then + ×7 = 07-03..12-18, ①②③ drawn into the SVG at the 40-week line's points 6/14/20; uses a 6000 px tall viewport —
a full-page screenshot re-renders the chart and wipes the markers), `bchart.py` + `bshot.js` (the four breadth pages as
SVG, no matplotlib in these containers), `study{A,B,C}.py` (every slide figure), `upd1218.py` / `tables.py` (exact-string
swaps, each must match once), `swapimg.py` (blob ids + fit each img box to the new aspect), `render.js` (needs a reset
of p/h/ul margins — the Slides page has one — and loads from a file, not setContent, or local images are blocked),
`make_pptx.py out.pptx out.pdf`. The S&P 「一年前到 10-06 高點」 figures start one year before the **data date** (that is
why they drift each refresh): 2025-12-18 → +16.3%, tech 11.7 (weight 32%), semis 7.4, the other 408 names 4.6. Changed
states: top ten's 12-month share turned positive (11%), so the concentration title became 「過去一年只貢獻一成漲幅」 and the
ewcw note was rewritten; AI hardware 4 bull / 9 neither / 9 bear; the aistruct transition sentence was shortened to fit
beside the user's stat overlay. PPT/PDF: `analysis/reports/briefing_2026-12-18.{pptx,pdf}`.
**Moved to data date 2026-12-24** (user, 2026-12-25: 「簡報更新到 12-24」): same tools; `upd1224.py` replaces `upd1218.py` /
`tables.py` as the template (it also fills both tables; needs the spread report's innerText as `txt_ai_spread.txt`). The
zoom window is now 07-10..12-24, so ①②③ sit at points 5/13/19. The footers' section numbers had been one too low since
the 「廣度是什麼」 section was added on 12-06 (e.g. 趨勢與背離 is 04, not 03) — fixed; check them against the pages
whenever a section is added. The divdef footnote (「窄幅高點 14 週…20%」) could not be reproduced, so it now states its
own rule: ^GSPC weekly close within 1% of its running high, breadth < 60%, worst close in the next 26 weeks ≤ -10%:
0 of 8 weeks vs 18% of 219. Changed states: strongest sector utilities, weakest technology; semis (-26.6%) fell slightly
more than AI hardware (-26.4%), so 3becca67 says 「跌得最深的一群」; top ten's 12-month share 1%. On the user's timeline
page the two orange lines overlapped (96px text in a 560px box); separated at the user's request (「排開第 26 頁文字」):
both 54px, at top 290 / 570px, wording untouched.
PPT/PDF: `analysis/reports/briefing_2026-12-24.{pptx,pdf}`.
**Moved to data date 2026-12-30** (user, 2026-12-31: 「簡報更新到 12-30」): same tools; `upd1230.py` is now the template
(it collects every failed swap before writing, so dry-run it on a copy). Zoom window 07-17..the week of 01-01, ①②③ at
points 4/12/18. The weekly series now starts 2015-10-02 (the download window rolls), so rebuilt levels re-based (595.5 /
598.2) and 「2015-09」 became 2015-10. The last week is unfinished: say 「本週（至 12-30）」, never the 01-01 label. The divdef
footnote must take ^GSPC's running high from `index_ohlc.csv` (from 2014-11), not from `official_cw`, which starts 2015-10
and misses the May 2015 high (17 false weeks instead of 8). Changed states: top ten's 12-month share -12%, S&P breadth back
under its 13-week average, strongest sector consumer staples, and 「跌得越深省得越多」 no longer held for tech, so it names
semis and AI hardware. The cover's 「大幅修正後反彈」 is the user's wording, left as is. PPT/PDF:
`analysis/reports/briefing_2026-12-30.{pptx,pdf}`.

## Simulated semiconductor sector (section 類股, asked 2026-11-13: 「11 個類股的報酬.. 加入半導體類股模擬」)

`sector_semi_sim.csv` (payload `sector_sim`, one row per simulated sector): the same group
functions run on a name list as if it were a sector, `weight_pct` = share of the whole index.
Rows: `semiconductors-sim` (the 18 semiconductor + equipment names, `parent = technology`)
and `ai-hardware-sim` (the 22-name `AIhardware_en.csv` list, asked the same day: 「類股模擬
加入"ai硬體"」; `parent = technology|industrials` — it spans sectors, so the tag reads
「跨科技、工業」, `simParent()`). 2026-11-12: AI hardware 3M -19.6%, 18% above the 50-day. These overlap the real
sectors, so they live outside `D.sector`: the 11 real sectors, 「11 個類股」, 家數 total,
weight sums, smallest-sector, best/worst and leadership read-outs are untouched. It is shown
(purple, tagged 「科技子集」, weight in parentheses) only in the 3-month bar chart, the
leadership map and both sector tables; the bar caption adds one data-derived sentence
(2026-11-12: 3M -17.8% vs technology -7.0%, 44% above the 50-day).

## Regime as a warning? (`regime_backtest.py`, section 「預警檢驗」)

Asked 2026-11-09: "can this indicator predict a large tech fall?" Answer, from the weekly
net (2015-08 → 2026-11, 587 weeks): **no — it confirms, it doesn't warn.**

- Indices are rebuilt from our closes (no ^IXIC/^SOX in the data): tech = Yahoo
  `technology` (83), semi = `semiconductors` + `semiconductor-equipment-materials` (18);
  cap-weighted, constant shares, **chain-linked weekly** so names entering the data don't
  jump the level. Semi overlaps the AI-hardware list by 8 names / 88% of cap, tech by
  21 / 40% — partly self-comparison; the page says so.
- Rank correlation of net with the *past* 13w return 0.62 (tech) / 0.70 (semi); with the
  *forward* 13w max drawdown +0.07 / +0.09, forward return -0.05 / -0.03.
- Net ≤ +20 → P(≥10% fall within 13w) 33% / 38% vs 7% / 18% above +20, but median forward
  return is about the same: low net = higher volatility, not lower returns.
- Of 15 episodes (≥15% falls, both indices) the net crossed below 0 after the peak 8×,
  before it 5× (index then rose another 7-28% first), never 2× (tech 2025-10, semi 2024-03).
- Signals are declustered (13w); signals inside the last 13w are "尚無結果", never counted.
  Only 45 non-overlapping 13w windows exist — say so whenever quoting these rates.
  A pending signal is described with its own date, not as happening now: on 2026-11-12 the
  read-out said 「多空排列差剛跌破 -40」 for the 11-06 deep40 signal while net was back at
  -27.3. It now says 「剛跌破」 only when net ≤ -40, else 「在 <date> 跌破 -40，目前回升到 …」.
- `asof` in `regime_backtest.json` is the last **trading day**; `last_week` is the W-FRI
  label of the final weekly bar, which runs ahead of it mid-week (`week_partial`). asof
  once equalled that Friday (2026-11-13 on data ending 11-12) and dated the xlsx wrong.
- **Slide from a high → how long to a correction?** Asked 2026-11-09, then **removed from
  the report on 2026-11-13 at the user's request** (「刪除多空排列差從高點滑落後相關章節」):
  `slide_study()`, its charts, tables and read-out lines are gone from code and page. Finding
  at removal, for the record: on a fair basis (start weeks not already past the line, 52 w
  follow-up) slides were followed by corrections *later*, not sooner (tech -10% within 26 w
  5/25 vs 40% for any week). Don't reintroduce it unasked. The episodes' spread-high lead
  (0-52 weeks, median 45, only matchable in hindsight) is separate and stays.
- **AI-hardware equal-weight index** (asked 2026-11-13, 「時間序列…加 AI 硬體 22 檔之等權重
  指數」): `aihw` / `aihw_dd` in `regime_backtest_weekly.csv`, `ew` in the JSON. Weekly mean
  return of the members priced both weeks, chain-linked, rebased with tech/semi at the first
  net week (18 of 22 priced then; SNDK joins 2025-02). Drawn on the 預警檢驗 timeline (purple,
  `--s4`) and in the xlsx 週線 sheet (cols N/O) **only** — it is built from the same names the
  spread counts, so it stays out of every warning statistic; the page says so, and says the
  hand-picked list makes early years read high. 2026-11-12: +88.3% over 52 w (tech +15.6%,
  semi +18.0%), peak 2026-10-02, -24.7% from it.
- **Average cycle** (asked 2026-11-09, `cycle_study()`): turning points by zig-zag — a
  high/low is confirmed once the series reverses by ≥R. The answer depends on R, so the
  page lists R = 40/60/80 points (mean peak-to-peak 18 / 34 / 57 weeks as of 2026-11-06);
  60 drives the chart markers and the legs table. Indices use the same zig-zag on log
  level with a 15% reversal: tech 86 w, semi 63 w (rises ~73/47 w, falls ~14/13 w).
  Autocorrelation is the model-free cross-check: zero at 34 w, most negative at 90 w,
  best re-match only 0.19 at 132 w — weak periodicity; the read-out says so. The last
  leg (from the final confirmed pivot to the data date) is shown as 進行中 and kept out
  of the averages; on 2026-11-06 it ran 57 weeks from +100 (2025-10-03) because the
  2026 swings never reversed 60 points.
- **Divergence** (asked 2026-11-09, `divergence_study()`): spread highs = max within ±6
  weeks and ≥ +40; the index "at" a high = its max within ±3 weeks. Consecutive highs:
  **A 多空強、指數弱** (the user's definition: spread holds/rises, ≥ previous − 5, but the
  index doesn't clear the previous high) and **B 指數強、多空弱** (classic top divergence:
  index higher high, spread > 5 points lower). As of 2026-11-06: A only 1× per index; B
  8× tech / 7× semi, and after B the 26w ≥10% fall rate (0/7, 1/6) is not above all highs
  (5/30, 7/30) — not a reliable sell signal; the read-out picks that wording from the
  rates. Latest: B on 2026-04-24 (+86) → 2026-10-02 (+68) with tech +11.9% / semi +7.4%
  higher highs, then -14.3% / -24.9% so far (pending, not counted). Drawn on the timeline
  as connectors between the two compared highs (amber A, orange B) on the spread and the
  index panels. The zig-zag pivots (R=60) are too coarse for this — 2026-10-02 is not a
  confirmed pivot — which is why divergence uses its own local-high rule.
- **A moved to spread lows** (user, 2026-12-01: 「多空差在50%以上時, 只列B 背離; 50%以下時列A背離」, then 「B: 多空排列差
  高點須 ≥ +40，比較相鄰兩個高點; A: 多空排列差高點須 < 0，比較相鄰兩個低點」, figures and statistics both). B is unchanged.
  A is now a **bottom divergence**: `spread_lows()` = min within ±6 weeks and < `DIV_LOW_LEVEL` (0), skipping the first
  6 weeks (the series' opening week is not a visible low); index at a low = its min within ±3 weeks; consecutive lows
  where the index makes a lower low and the spread's low is more than 5 points higher. Its statistics look at the
  *rise* after (`up26`, `rise13/26/52`; summary `hit: "rise"`), against `all_lows` (every consecutive low pair) and
  `at_low` (weeks within 1% of the trailing 52-week low). The chart draws A below the lows, B above the highs.
  2026-11-30: A once per index (2022-07-01 -95 → 2022-10-07 -86; tech +25.0%, semis +47.7% over 26 weeks) vs 13/15
  consecutive lows followed by a ≥10% rise — too few to conclude; the read-out says so. The old A (spread holds at a
  high, index fails the previous high) is gone — don't bring it back unasked.
- **Horizons changed to 1/3/5 weeks** (user, 2026-12-01: 「背離之後多久、跌多少：13／26／52 週 .. 改為1/3/5週」):
  `DIV_HORIZONS = (1, 3, 5)`; the table caption, the detail table's last column (`dip{last}`), the xlsx column and the
  「背離之後多久才跌」 read-out all follow `horizons` (the caption had 「13／26／52 週」 typed in). The cells now show the
  share of ≥5% and ≥10% moves. The old 52-week finding (B: 57%/60% vs 38%/36% at highs) is no longer on the page; the
  26-week summary table is separate and unchanged. 2026-11-30: within 3/5 weeks B is not more often followed by a ≥10%
  fall than any week at a high (tech 0%/13% vs 2%/5%, semis 14%/14% vs 4%/8%, n = 7-8).
- **"Why does a fall always seem to follow a divergence?"** (asked 2026-11-10). Each row
  now carries `dip13/26/52`, weeks to -5% / -10% (`w5`, `w10`) and its `confirm` week (h2 +
  6 weeks — the high is only knowable then; stats still run from h2, the caption says so).
  `horizons` compares B against **every week the index sat within 1% of its high** (B
  requires an index high, so that is the fair base). As of 2026-11-06: within 26 weeks B
  is not worse (tech ≥10% fall 0% vs 26%, semi 17% vs 27%); within 52 weeks it is (57% vs
  39%, 60% vs 36%), and the falls came 27-42 weeks later, often after further highs. On a
  10-year chart that gap looks like "right after". Read-out: a late-cycle reminder, not a
  sell signal; single-digit sample. Asked the same day about monthly averages (chat only,
  not in the report): monthly-averaged divergences cut zero-crosses 24→8 and B 8→5, looked
  sharper (tech 3/4 vs 4/14) but flipped with K=3 and confirm ~2 months late.
- 2026-11-21 wording fixes, same rule: 「新高已重新多於新低」 read off the 10-day average
  while the latest day had 0 highs vs 18 lows — the caption now says when the day disagrees;
  「只有 0 檔」 → 「沒有一檔」; the -40 line always names the date it broke and where the
  spread is now (「剛跌破」 read as new on a break two weeks old).
- Every read-out clause picks its connective from the numbers (「明顯高於/略高於/對照」,
  「相差不大」 only when the return gap < 3 points, 「各占一半」 only when hits = half).
  The first draft put 「明顯較高」 after the *lower* group's figures — read the sentence
  order, not just the condition.

## Strongest / weakest five, weekly doc (`analysis/strength_rank.py`, asked 2026-12-25)

Relayed from another of the user's chats: every Saturday, fundamentals + technicals of the five strongest and five
weakest of ^SOX's 30 members united with the 22 AI-hardware names (43). Ranking and every technical come from
`strength_rank.py` on our own OHLC (daily alignment, then distance from the 52-week **closing** high, then 1-month
return); it writes `data/strength/strength_<asof>.csv` and prints who entered / left against the previous file. Keep
those dated files, they are the comparison base. Fundamentals, guidance, ratings and events are looked up and cited;
missing = 「未查到」. Output is a new Claude Doc per data date, laid out like the first one
(https://claude.ai/artifact/UT5wR3S4KLxHSxhpBr4Ne7, 12-24). It is written in the session, not by the pipeline. The
channel keeps its own Saturday 12:47 schedule on purpose. 2026-12-24 matched that doc's ranking exactly and filled the
TXN / APH / LRCX gaps. The OHLC files now carry a **Volume** column (daily and weekly), so volume ratios are possible;
the 「no volume column」 line under Data facts describes the older files.

## Breadth explainer (section 01 of every page, asked 2026-12-06: 「廣度是什麼概念? 如何運用」 then 「本段加到所有報告最前面」)

`analysis/breadth_intro.js` (`BI.render(host, facts)`), inlined through `__BI_JS__` by `build_report.py` and
`sox_review.py` — one implementation, never copied. Section `intro` (「廣度是什麼？如何運用」) sits first in the S&P
report, the spread page (`SPREAD_SECTIONS` includes it) and the ^SOX page. The concept text and the six-method table are
fixed; every example is built from the page's own payload (`renderIntro()` in each page): the index's highest week in the
last 52 vs %>40-week MA there and its best in the 52 weeks before (`hiFacts`), cap vs equal weight distance from the
high (`distFacts`, S&P only), current %>40-week per group with percentiles, the low-spread bucket vs all weeks (S&P:
`backtest.by_index.tech.buckets[0]`; ^SOX: `spread.test.low/all`), rank correlations past vs forward (確認／預警 chosen
from the gap ≥ 0.3), strategy drawdown / CAGR rows and `xo_grid.beats_bh`. Every state word (集中／分散, 明顯較高／略高,
相差不大, 少賺 only when ≥ 1 point less for every row) is picked from those numbers.

## Two files from one template

`build_report.py` writes `sp500_internals_<asof>.html` (view `full`) and, when the payload has
`trend`, `ai_spread_<asof>.html` (view `spread`, asked 2026-11-09: 「多空排列差圖形單獨生成一個
HTML」). The view is the `__REPORT_VIEW__` placeholder; `applyView()` hides every section but
`ai`, `bt` and `method`, swaps the masthead (title from the spread reading, `#h-dek-spread`,
名單 count) and the footer. Same data and code, so the two pages cannot disagree — never fork
the template for the spread page. `applyView()` must run after every `renderStatic()`
(initial, resize, theme): renderStatic rewrites the masthead. Hide masthead blocks with
`style.display`, not `hidden` — `.verdict`/`.stats` set their own display and win over the
attribute; and never overwrite an element that renderStatic fills (`#h-dek` holds
`#st-dek-n` — replacing its text crashed the resize handler).

## PDF export (`analysis/export_pdf.py`, optional)

Containers differ: on 2026-11-21 the Python `playwright` package was absent while the Node
one worked; the same steps (760 px viewport, light scheme, open `<details>`, print media,
A4 with 10/12/8/8 mm margins and the title · page footer) were run from Node rather than
installing a second Playwright that would not find `/opt/pw-browsers/chromium`. The xlsx
`recalc.py` lives at `/mnt/skills/public/xlsx/scripts/recalc.py` in these containers.

Asked 2026-11-09 for the spread page. Headless Chromium (Playwright; preinstalled at
`/opt/pw-browsers/chromium` in the cloud containers, absent in the GitHub Action, so not
part of the daily pipeline): `python analysis/export_pdf.py analysis/reports/ai_spread_<asof>.html`
→ same name `.pdf`, A4, light theme. Charts are sized from the window, so the page is laid
out at the A4 content width (760 px) before printing, not printed from a desktop-width
render. `@media print` in the template hides the nav, range controls and tooltip (the
window's date span still prints), keeps panels/rows from splitting, and a `beforeprint`
handler opens `<details>` so the 83-name tech list prints. 2026-11-06: 16 pages, ~4 MB.

## Excel export (`analysis/export_xlsx.py`, optional)

Asked 2026-11-10: 「多空排列差與指數數據生成xlsx」. `python analysis/export_xlsx.py` →
`analysis/reports/ai_spread_<asof>.xlsx` (needs `openpyxl`: `python3 -m pip install openpyxl`).
Sheets: 說明, 摘要, 週線, 日線, 背離, 週期段落, 成分股_AI硬體/半導體/科技, 圖表. Data columns are
values from `data/analysis/*`; every derived column (distance from high, 4w/20d change, 13w
returns, constituent weights, leg averages, the whole 摘要 sheet) is an Excel formula, so the
workbook recalculates if data are edited. The daily sheet adds daily tech/semi indices
(same rebuild, chain-linked daily, first daily row = 100 — a different base from weekly).
Industry names reuse the template's `IND_TC`. Recalculate with the xlsx skill's
`recalc.py` before shipping (2026-11-06: 3,948 formulas, 0 errors); its values matched
the report (net -31.8 / -45.5 weekly, tech -14.3%, semi -24.9%, legs 15 / 20 weeks).

## Constituents (section 「成分股」)

`regime_backtest.py` → `constituents`: the regime universe (22 AI-hardware names) and both
rebuilt indices (semi 18, tech 83), each row with market cap, weight, current alignment
(latest daily close vs MA50/MA200), 1-month return and distance from the 1-year high. The
universe's weight column is informational only — the spread counts every name once; the
caption says so. Tech is collapsed in a `<details>`. Shown in both files.

## Adjustable time range

Every spread time series (07 daily stack + net, 07 weekly long run, 08 timeline) has a
`rangeBar()` above it: presets plus an overview strip whose window drags to move, drags
at its edges to resize, recentres on click; ←/→ move, +/− resize. The two 07 daily charts
share one window. Windows live in `RANGE` (in memory, per group). Ranges change only what
the charts draw — captions, tables and read-outs stay full-period, and the bar says so.
All-period marks (weekly extremes, episodes, pivots, zero-crosses) are drawn only when
inside the window; episodes are clipped to it. Axis ticks use `fmtTick()`: YY/MM, or MM/DD
when the window is under ~7 months (otherwise a 3-month window repeated "26/08 26/08").

## Chapter index

The 章節索引 block and the sticky bar are both generated by `buildToc()` from
`.wrap > section[data-toc]`: number = position among visible sections (written into each
`.sec-no` too), title = the section's own h2, `data-toc` = short bar label, `data-q` = one
line on what the section answers. Add a section by giving it those two attributes — never
type a number into the nav or a `.sec-no` (they drifted before). `data-q` describes the
question, not a reading, so it carries no figures or states. The bar highlights the
section being read (scroll spy) and scrolls itself horizontally on phones.

## Index K-line

`index_ohlc_daily.csv` is the reconstructed cap-weighted index. Open and close are exact
for the reconstruction; high and low are sums of each name's own high/low, which names do
not hit simultaneously — so the wicks are an outer bound (2-3.5% daily range vs a far
narrower real one). The chart draws wicks muted and the page says this; do not present
them as the true index range. Validated against reported S&P 500 closes: 10-16 -1.21% vs
-1.09%, 10-22 -1.33% vs -1.21%, 10-23 -0.57% vs -0.52%.

## Data facts worth remembering

- `sp500_ohlc.csv` is **mixed interval**: the most recent ~2 years are `1d` bars, the
  10 years before that are `1wk`, flagged by the `Interval` column. This split exists
  to keep the file under GitHub's 100MB limit. Breadth must be computed on the `1d`
  slice only; the weekly bars are for long-run context.
- CSVs are `UTF-8-SIG`. The original Colab notebook wrote `Memory_data.csv` as `big5`,
  which silently broke the combine step — do not reintroduce a per-file encoding.
- A **Volume** column exists since the December 2026 fetches (older files had none); no report
  uses it yet. Check it is populated for the span needed before building on it.
- Known bad rows, handled in `breadth_sector.py` and worth re-checking after a refresh
  (the script prints what it excluded every run — read that line):
  `SATS` has no OHLC at all; `EA`, `EQR`, `AVB` return only a handful of daily bars;
  `PSKY` (Paramount Skydance) and `WBD` (post-split) are too new to have 60 bars as of 2026-10;
  PSKY also stopped receiving bars after 2026-10-16 while every other name kept updating,
  so it may never reach 60 — check whether the ticker changed before assuming it will;
  `FISV` comes back with a null sector/industry (patched via `SECTOR_OVERRIDES`);
  `KVUE` dropped to a single bar (2026-10-30) by 2026-11-05 — Kimberly-Clark's acquisition
  was expected to close in H2 2026, but no closing report was found, so do not state it;
  `SATS` now resolves to "Strive, Inc. – Series A" preferred, a different security entirely;
  a session can be missing outright, not just blank (2026-11-04 was absent at the 02:19 UTC
  fetch because the fetch-side fix dropped its unsettled rows) — the next refresh adds it;
  `SNDK` stopped receiving daily bars after 2026-11-19 (the 11-28 fetch, data to 11-27, had
  every other name through 11-27); it still passed the 60-bar filter, so on 11-27 the AI-hardware
  spread counted 21 names, not 22, and the equal-weight line dropped it after 11-19. Check
  whether it resumes before trusting SNDK readings — no cause was looked up;
  `AZO` returned a zero market cap on 2026-09-22 with its price history intact (back to
  normal on 2026-09-30 — these glitches come and go, so check the printed lines, not this list).
  The two failures are handled differently on purpose: **no usable price history** (<60
  daily bars) drops the name entirely, while a **missing market cap** only removes it
  from cap-weighted figures — it stays in breadth, equal-weight and median stats, where
  no weight is needed. Do not collapse these back into one filter; doing so silently
  deleted AutoZone from the whole analysis.
- **A phantom final session** appears whenever the daily fetch runs before the US
  consolidated close exists: `sp500_ohlc.csv` gets a row for every ticker at that
  date with all four OHLC fields blank (seen 2026-10-01, where only HUBB priced).
  Row counts look perfectly normal, so this does not show up in a `groupby(Date).size()`
  check — only in the non-null count. `drop_empty_sessions()` rejects any session
  priced for under `MIN_SESSION_COVERAGE` (50%) of constituents and the script prints
  what it dropped. Left in, it silently poisons every "latest" reading, the whole
  leaders/laggards table, and the distance-from-high figure.
  Note `pivot_table` drops an all-NaN date by default, so a session where *zero*
  tickers priced (2026-10-07) vanished before the check could see or report it.
  `pivot()` uses `dropna=False` so every session goes through the same gate.
  Since 2026-10-09 the fetch step also drops rows with every price blank
  (`flatten_and_save_ohlc`). Keep the analysis-side gate anyway: the fetch fix removes
  blank *rows*, but a session where one ticker priced and the rest were blank (the
  2026-10-01 HUBB case) still survives as a one-ticker session, and only the coverage
  check catches that. CSVs written before the fix (anything committed before
  2026-10-09 01:25 UTC) still carry placeholder rows. The first post-fix refresh
  (2026-10-09 01:34 UTC) had zero blank rows and the 2026-10-08 bar fully priced.
  The partial case does recur: on 2026-10-26 only 57 of 494 tickers priced, and they were
  all late in the alphabet (TSCO, TSLA … UBER) — the fetch walks tickers in order and the
  bar settled mid-run, so early names got blank rows (dropped at fetch) and late names got
  real ones. The coverage gate dropped the session; the next refresh fills it in.
- **Unadjusted corporate actions.** yfinance does not back-adjust spin-offs/splits, so
  the series shows a cliff (CTVA, 2026-10-01: -83.8% in one session — Corteva's
  separation; market cap / last close = 693M shares, which only fits the post-event
  price). Every return, moving average and 52-week range spanning that cliff is junk,
  and it faked a -59.6% quarter for the whole agricultural-inputs industry. Yahoo
  back-adjusted CTVA a week later (by 2026-10-09), the cliff disappeared and the name
  re-entered on its own — so the break is detected fresh each run, never hard-listed. A single-day
  drop past `CORP_ACTION_DROP` (-60%) marks a break; only bars after it count toward
  `MIN_DAILY_BARS`. Large *rises* are only printed, never dropped — MRNA's +177% on
  2026-08-19 is real (opened +84%, wide range, implied share count consistent). The
  code cannot tell a real surge from a reverse split, so the report must say "flagged,
  check it" — never claim it was verified.
- Index weights are reconstructed as `latest market cap / latest close`, held constant
  through history. This ignores buybacks, issuance and index changes — good enough for
  relative comparison, not a precise index replication. State this limitation in any
  output that uses it.

## Fetch schedule

`daily-fetch.yml` now fires five attempts on odd minutes across 20:07-22:07 UTC, runs
serialized, and re-points onto the remote tip before committing so overlapping runs
don't reject each other. Runs are idempotent (no new data, no commit), so several
"Daily CSV refresh" commits a day is normal, not a bug.

## Git history on main

`main` was rewritten around 2026-10-10 into a fresh orphan history (root commit
"Daily CSV refresh (2026-10-10)"), almost certainly to drop the bloat of committing
a ~45MB CSV every day. This branch predates that and shares **no merge base** with it,
so `git merge origin/main` refuses and GitHub cannot open a PR between them. Until the
branch is rebuilt on the new main, refresh data with
`git checkout origin/main -- data/weekly_reutin data/tableau` (the code outside `data/`
was verified identical) instead of merging — and do not `--allow-unrelated-histories`,
which would re-attach the old history the cleanup removed.

## Git

Work on the branch the task names; never push to `main` without being asked. Do not
open a PR unless explicitly requested.
