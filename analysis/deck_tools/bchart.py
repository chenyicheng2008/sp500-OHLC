"""Deck breadth charts: rebuilt index (log) over % above the 40-week MA and its 13-week average.
One HTML page per chart in deck/bchart/, screenshotted by bshot.js at 1200x700 css, 2x."""
import math, pandas as pd, numpy as np
from pathlib import Path
A = Path('/home/user/sp500-OHLC/data/analysis'); OUT = Path(__file__).parent / 'bchart'; OUT.mkdir(exist_ok=True)
CH = {  # key: (csv suffix, index label, official column + label or None, breadth label)
  'sp':   ('', 'S&P 500（重建，市值加權）', None, 'S&P 500 成分股'),
  'tech': ('_tech', '科技類股（重建，市值加權）', None, '科技類股成分股'),
  'sox':  ('_semi', 'S&P 500 半導體（重建，市值加權）', ('official_cw', '官方 ^SOX'), 'S&P 500 半導體成分股'),
  'aihw': ('_aihw', 'AI 硬體股（重建，市值加權）', None, 'AI 硬體股'),
}
W, H = 1200, 700; L, R = 70, 1110; T1, B1 = 120, 400; T2, B2 = 430, 640
INK, BLUE, ORG, GRID, MUT = '#1b2333', '#2563eb', '#c2570c', '#e3e1da', '#6b7280'
for key, (suf, iname, off, bname) in CH.items():
    df = pd.read_csv(A / f'breadth_long_weekly{suf}.csv', encoding='utf-8-sig')
    d = df['Date'].tolist(); n = len(d)
    lv = df['cap_weighted'].astype(float).values; p = df['pct_above_40w'].astype(float).values
    s13 = pd.Series(p).rolling(13, min_periods=13).mean().values
    ov = df[off[0]].astype(float).values if off and off[0] in df else None
    X = lambda i: L + (R - L) * i / (n - 1)
    vals = np.concatenate([lv[~np.isnan(lv)], ov[~np.isnan(ov)] if ov is not None else []])
    lo, hi = math.log10(vals.min() * 0.95), math.log10(vals.max() * 1.05)
    Y1 = lambda v: B1 - (B1 - T1) * (math.log10(v) - lo) / (hi - lo)
    Y2 = lambda v: B2 - (B2 - T2) * v / 100
    path = lambda xs, ys: 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in zip(xs, ys))
    def series(arr, Y):
        pts = [(X(i), Y(v)) for i, v in enumerate(arr) if v == v]
        return path([a for a, _ in pts], [b for _, b in pts])
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Noto Sans TC, WenQuanYi Zen Hei, sans-serif">',
         f'<rect width="{W}" height="{H}" fill="#fff"/>']
    # legend
    lg = [(INK, iname, False)] + ([('#8a8f98', off[1], True)] if off else [])
    x = 10
    for c, t, dash in lg:
        s.append(f'<line x1="{x}" x2="{x+30}" y1="22" y2="22" stroke="{c}" stroke-width="4" {"stroke-dasharray=\"6 4\"" if dash else ""}/>'
                 f'<text x="{x+40}" y="30" font-size="22" fill="{INK}">{t}</text>'); x += 40 + 22 * len(t) * 0.82 + 40
    x = 10
    for c, t in [(BLUE, f'{bname}站上 40 週均線比例'), (ORG, '其 13 週均線')]:
        s.append(f'<line x1="{x}" x2="{x+30}" y1="58" y2="58" stroke="{c}" stroke-width="4"/><text x="{x+40}" y="66" font-size="22" fill="{INK}">{t}</text>')
        x += 40 + 22 * len(t) * 0.9 + 50
    # top grid (log)
    for t in [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000]:
        if lo <= math.log10(t) <= hi:
            y = Y1(t); lab = f'{t//1000}k' if t >= 1000 else str(t)
            s.append(f'<line x1="{L}" x2="{R}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}"/><text x="{L-8}" y="{y+7:.1f}" font-size="20" fill="{MUT}" text-anchor="end" font-family="monospace">{lab}</text>')
    if ov is not None: s.append(f'<path d="{series(ov, Y1)}" fill="none" stroke="#8a8f98" stroke-width="1.6" stroke-dasharray="5 4"/>')
    s.append(f'<path d="{series(lv, Y1)}" fill="none" stroke="{INK}" stroke-width="2.2"/>')
    dd = lambda a: 100 * (a[~np.isnan(a)][-1] / np.nanmax(a) - 1)
    s.append(f'<text x="{R+12}" y="{T1-30}" font-size="18" fill="{MUT}">距高點</text>')
    s.append(f'<text x="{R+12}" y="{Y1(lv[-1])+8:.1f}" font-size="22" font-weight="700" fill="{INK}" font-family="monospace">{dd(lv):+.0f}%</text>')
    if ov is not None:
        s.append(f'<text x="{R+12}" y="{Y1(lv[-1])+34:.1f}" font-size="20" font-weight="700" fill="#8a8f98" font-family="monospace">{dd(ov):+.0f}%</text>')
    # bottom grid
    for t in [0, 25, 50, 75, 100]:
        y = Y2(t); s.append(f'<line x1="{L}" x2="{R}" y1="{y}" y2="{y}" stroke="{GRID}"/><text x="{L-8}" y="{y+7}" font-size="20" fill="{MUT}" text-anchor="end" font-family="monospace">{t}%</text>')
    for t, lab in [(55, '進場 55%'), (40, '出場 40%')]:
        y = Y2(t); s.append(f'<line x1="{L}" x2="{R}" y1="{y}" y2="{y}" stroke="#9ca3af" stroke-width="1.4" stroke-dasharray="6 5"/><text x="{L+8}" y="{y-6}" font-size="18" fill="{MUT}" stroke="#fff" stroke-width="5" paint-order="stroke">{lab}</text>')
    s.append(f'<path d="{series(p, Y2)}" fill="none" stroke="{BLUE}" stroke-width="1.4"/>')
    s.append(f'<path d="{series(s13, Y2)}" fill="none" stroke="{ORG}" stroke-width="3"/>')
    a, b = p[-1], s13[-1]; ya, yb = Y2(a), Y2(b)
    if abs(ya - yb) < 24: ya, yb = (ya - 12, yb + 12) if ya < yb else (ya + 12, yb - 12)
    s.append(f'<text x="{R+12}" y="{ya+8:.1f}" font-size="26" font-weight="700" fill="{BLUE}" font-family="monospace">{int(round(a,1)+.5)}%</text>')
    s.append(f'<text x="{R+12}" y="{yb+8:.1f}" font-size="26" font-weight="700" fill="{ORG}" font-family="monospace">{b:.0f}%</text>')
    for yr in range(int(d[0][:4]) + 1, int(d[-1][:4]) + 1):
        i = next(k for k, v in enumerate(d) if v[:4] == str(yr)); x = X(i)
        s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{B2}" y2="{B2+6}" stroke="{MUT}"/><text x="{x:.1f}" y="{B2+32}" font-size="20" fill="{MUT}" text-anchor="middle" font-family="monospace">{yr}</text>')
    s.append('</svg>')
    (OUT / f'{key}.html').write_text('<!doctype html><meta charset="utf-8"><body style="margin:0">' + ''.join(s), encoding='utf-8')
    print(key, d[0], d[-1], f'p40 {p[-1]:.1f} s13 {s13[-1]:.1f} s13_4w_ago {s13[-5]:.1f} dd {dd(lv):.1f}' + (f' off_dd {dd(ov):.1f}' if ov is not None else ''))
