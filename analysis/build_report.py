"""Bake ``report_data.json`` into the report template to produce a standalone,
date-stamped HTML file that needs no server, no network and no data files.

Run ``breadth_sector.py`` and ``build_report_data.py`` first.

Usage:
    python analysis/build_report.py [--data data/analysis/report_data.json] [--out-dir analysis/reports]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PLACEHOLDER = "__REPORT_DATA__"
VIEW = "__REPORT_VIEW__"
MCC_JS = "__MCC_JS__"
XO_JS = "__XO_JS__"
BI_JS = "__BI_JS__"
# One template, two files: the full report and a page with only the bull-bear spread sections.
OUTPUTS = [("full", "sp500_internals_{asof}.html"), ("spread", "ai_spread_{asof}.html")]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", default=str(REPO / "analysis" / "report_template.html"))
    ap.add_argument("--data", default=str(REPO / "data" / "analysis" / "report_data.json"))
    ap.add_argument("--out-dir", default=str(REPO / "analysis" / "reports"))
    args = ap.parse_args()

    tpl = Path(args.template).read_text(encoding="utf-8")
    if PLACEHOLDER not in tpl:
        raise SystemExit(f"{args.template} has no {PLACEHOLDER} placeholder")

    raw = Path(args.data).read_text(encoding="utf-8")
    payload = json.loads(raw)
    # The payload is inlined inside a <script> tag, so it must not be able to close it.
    if "</script" in raw.lower():
        raise SystemExit("report data contains a </script sequence; refusing to inline it")

    # the McClellan panel's code is shared with the ^SOX review page, so it lives in its own file
    mcc_js = (REPO / "analysis" / "mcclellan_view.js").read_text(encoding="utf-8")
    xo_js = (REPO / "analysis" / "ma_cross_view.js").read_text(encoding="utf-8")
    bi_js = (REPO / "analysis" / "breadth_intro.js").read_text(encoding="utf-8")
    asof = payload["asof"]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if VIEW not in tpl:
        raise SystemExit(f"{args.template} has no {VIEW} placeholder")
    for view, name in OUTPUTS:
        if view == "spread" and "trend" not in payload:
            continue                                  # no regime data, no spread page
        out = out_dir / name.format(asof=asof)
        out.write_text(tpl.replace(VIEW, view).replace(MCC_JS, mcc_js).replace(XO_JS, xo_js).replace(BI_JS, bi_js).replace(PLACEHOLDER, raw), encoding="utf-8")
        print(f"wrote {out} ({out.stat().st_size:,} bytes)")
    print(f"  data as of {asof} · generated {payload.get('generated', 'n/a')}")


if __name__ == "__main__":
    main()
