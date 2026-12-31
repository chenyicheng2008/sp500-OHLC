/* Breadth threshold strategy (% of members above their 40-week MA: in on a cross up through
 * `enter`, out on a cross down through `exit`), traded on an index: read-out, table, trade list,
 * equity chart and the chart signal arrays.
 * One implementation for the S&P 500 report (section 03 panels) and the ^SOX review; inlined at
 * build time through __XO_JS__. Data come from analysis/ma_cross.py's backtest(); every clause is
 * chosen from the numbers, never typed. */
(function () {
  "use strict";
  var med = function (a) {
    a = a.filter(function (v) { return v !== null && v !== undefined; }).slice().sort(function (x, y) { return x - y; });
    if (!a.length) return null; var h = a.length >> 1; return a.length % 2 ? a[h] : (a[h - 1] + a[h]) / 2;
  };
  var sg = function (v) { return v === null || v === undefined ? "—" : (v > 0 ? "+" : "") + v.toFixed(1) + "%"; };
  // the final weekly bar is labelled with its Friday; while the data end before that Friday the bar is unfinished,
  // and a signal on it is provisional (set per render from o.asof, the data date; the pages pass null when
  // the week is over, including a week whose Friday is a holiday — market_week.py)
  var PART = null;
  var provisional = function (x) { var L = x.last_cross; return !!(PART && L && x.dates && L.d === x.dates[x.dates.length - 1]); };
  var stateTxt = function (x) {
    var L = x.last_cross;
    return (x.holding ? "持有" : "空手") + (L ? "（" + L.d + (L.k === "buy" ? " 買進" : " 賣出") + (provisional(x) ? "，暫定" : "") + "）" : "");
  };

  // hold / mark arrays aligned to a chart's own dates (null where the rule has no reading)
  function sig(dates, A) {
    var at = {}, mk = {};
    A.dates.forEach(function (d, i) { at[d] = A.hold[i]; });
    A.crosses.forEach(function (c) { mk[c.d] = c.k; });
    return { hold: dates.map(function (d) { return at[d] === undefined ? null : at[d]; }),
             mark: dates.map(function (d) { return mk[d] || null; }) };
  }

  var NS = "http://www.w3.org/2000/svg", SEL = {};
  var css = function (v) { return getComputedStyle(document.documentElement).getPropertyValue(v).trim(); };
  function el(tag, at, txt) {
    var e = document.createElementNS(NS, tag);
    for (var k in at) if (at[k] !== null && at[k] !== undefined) e.setAttribute(k, at[k]);
    if (txt !== undefined) e.textContent = txt;
    return e;
  }
  function tipAt(html, ev) {                       // both pages carry the same #tip element
    var tip = document.getElementById("tip"); if (!tip) return;
    tip.innerHTML = html; tip.style.opacity = 1;
    var x = ev.clientX + 14, y = ev.clientY + 14, r = tip.getBoundingClientRect();
    if (x + r.width > innerWidth - 8) x = ev.clientX - r.width - 14;
    if (y + r.height > innerHeight - 8) y = ev.clientY - r.height - 14;
    tip.style.left = x + "px"; tip.style.top = y + "px";
  }
  function tipOff() { var tip = document.getElementById("tip"); if (tip) tip.style.opacity = 0; }

  /* Simulated equity: strategy vs buy-and-hold (start = 100, log scale), cash weeks shaded, and
   * both drawdowns below. */
  function equityChart(div, X) {
    var dates = X.dates, n = dates.length, S = X.eq_s, B = X.eq_b;
    if (!S || !B) return;
    var w = Math.max(300, div.clientWidth), small = w < 520, mono = "IBM Plex Mono, monospace";
    var m = { l: small ? 42 : 50, r: small ? 58 : 70 }, T = { y: 10, h: small ? 150 : 190 }, D2 = { y: 0, h: small ? 130 : 160 };
    D2.y = T.y + T.h + 18;
    var h = D2.y + D2.h + 24, iw = w - m.l - m.r;
    var sv = el("svg", { width: w, height: h, viewBox: "0 0 " + w + " " + h, role: "img" }); sv.style.display = "block"; sv.style.maxWidth = "100%";
    var Xp = function (i) { return m.l + iw * i / Math.max(1, n - 1); };
    var cS = css("--s1"), cB = css("--ink-2"), ink3 = css("--ink-3"), rule = css("--rule");
    var all = S.concat(B), lo = Math.min.apply(null, all) * 0.95, hi = Math.max.apply(null, all) * 1.05;
    var LY = function (v) { return T.y + T.h * (1 - (Math.log(v) - Math.log(lo)) / (Math.log(hi) - Math.log(lo))); };
    var ticks = [];
    for (var e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++)
      [1, 2, 3, 5, 7].forEach(function (f) { var v = f * Math.pow(10, e); if (v >= lo && v <= hi) ticks.push(v); });
    if (ticks.length > 6) ticks = ticks.filter(function (v, i) { return i % Math.ceil(ticks.length / 6) === 0; });
    ticks.forEach(function (v) {
      sv.appendChild(el("line", { x1: m.l, x2: m.l + iw, y1: LY(v), y2: LY(v), stroke: rule }));
      sv.appendChild(el("text", { x: m.l - 6, y: LY(v) + 4, "text-anchor": "end", fill: ink3, "font-size": 10.5, "font-family": mono }, v >= 1000 ? (v / 1000) + "k" : v));
    });
    // cash weeks: the position follows the previous week's state
    var run = -1, shade = css("--ink-3");
    for (var i = 0; i <= n; i++) {
      var cash = i < n && i > 0 && X.hold[i - 1] === 0;
      if (cash && run < 0) run = i;
      if (!cash && run >= 0) {
        var xa = Xp(run - 0.5), xb = Xp(Math.min(n - 1, i - 0.5));
        sv.appendChild(el("rect", { x: xa, y: T.y, width: Math.max(1, xb - xa), height: D2.y + D2.h - T.y, fill: shade, opacity: 0.1 }));
        run = -1;
      }
    }
    var ddOf = function (a) { var pk = -Infinity; return a.map(function (v) { pk = Math.max(pk, v); return 100 * (v / pk - 1); }); };
    var dS = ddOf(S), dB = ddOf(B), dmin = Math.min(-10, Math.floor(Math.min.apply(null, dS.concat(dB)) / 10) * 10);
    var DY = function (v) { return D2.y + D2.h * (v / dmin); };
    for (var g = 0; g >= dmin; g -= (dmin < -40 ? 20 : 10)) {
      sv.appendChild(el("line", { x1: m.l, x2: m.l + iw, y1: DY(g), y2: DY(g), stroke: g === 0 ? css("--axis") : rule }));
      sv.appendChild(el("text", { x: m.l - 6, y: DY(g) + 4, "text-anchor": "end", fill: ink3, "font-size": 10.5, "font-family": mono }, g + "%"));
    }
    var line = function (a, Y, c, wd, dash) {
      var d = ""; a.forEach(function (v, k) { d += (k ? "L" : "M") + Xp(k).toFixed(1) + " " + Y(v).toFixed(1); });
      sv.appendChild(el("path", { d: d, fill: "none", stroke: c, "stroke-width": wd, "stroke-dasharray": dash || null, "stroke-linejoin": "round" }));
    };
    line(B, LY, cB, 1.5, "4 3"); line(S, LY, cS, 2.1);
    line(dB, DY, cB, 1.2, "4 3"); line(dS, DY, cS, 1.6);
    [[X.strat_mdd, cS], [X.bh_mdd, cB]].forEach(function (q, k) {
      if (q[0] === null || q[0] === undefined) return;
      sv.appendChild(el("line", { x1: m.l, x2: m.l + iw, y1: DY(q[0]), y2: DY(q[0]), stroke: q[1], "stroke-width": 0.8, opacity: 0.55, "stroke-dasharray": "2 3" }));
      sv.appendChild(el("text", { x: m.l + iw + 4, y: DY(q[0]) + (k ? 11 : -3), fill: q[1], "font-size": 10, "font-weight": 600, "font-family": mono }, q[0].toFixed(0) + "%"));
    });
    var at = {}; dates.forEach(function (d, k) { at[d] = k; });
    var lastX = -Infinity;
    (X.episodes || []).forEach(function (E) {
      var k = at[E.trough]; if (k === undefined) return;
      var x = Xp(k); if (x - lastX < (small ? 34 : 40)) return; lastX = x;
      var yS = DY(Math.min(dS[k], dB[k]));
      sv.appendChild(el("text", { x: x, y: Math.min(D2.y + D2.h + 11, yS + 12), "text-anchor": "middle", fill: css("--ink-2"), "font-size": 9.5, "font-family": mono },
        E.depth.toFixed(0) + "/" + E.s_dd.toFixed(0)));
    });
    // end labels: total return of each
    var endT = function (v) { return Math.abs(v) >= 100 ? (v > 0 ? "+" : "") + Math.round(v) + "%" : sg(v).replace(".0%", "%"); };
    var lab = [{ y: LY(S[n - 1]), c: cS, t: endT(X.strat), d: false }, { y: LY(B[n - 1]), c: cB, t: endT(X.bh), d: true }]
      .sort(function (a, b) { return a.y - b.y; });
    if (lab[1].y - lab[0].y < 13) lab[1].y = lab[0].y + 13;
    lab.forEach(function (L) {
      sv.appendChild(el("line", { x1: m.l + iw + 4, x2: m.l + iw + 11, y1: L.y, y2: L.y, stroke: L.c, "stroke-width": 2, "stroke-dasharray": L.d ? "3 2" : null }));
      sv.appendChild(el("text", { x: m.l + iw + 14, y: L.y + 4, fill: css("--ink-2"), "font-size": 10.5, "font-weight": 600, "font-family": mono }, L.t));
    });
    // year ticks
    var lastY = null, span = dates[n - 1].slice(0, 4) - dates[0].slice(0, 4), every = Math.max(1, Math.ceil(span / (small ? 5 : 10)));
    dates.forEach(function (d, k) {
      var y = d.slice(0, 4); if (y === lastY) return; lastY = y;
      if (k === 0 || +y % every) return;
      sv.appendChild(el("text", { x: Xp(k), y: h - 6, "text-anchor": "middle", fill: ink3, "font-size": 10.5, "font-family": mono }, y));
    });
    var cross = el("line", { y1: T.y, y2: D2.y + D2.h, stroke: css("--ink"), opacity: 0 }); sv.appendChild(cross);
    var hit = el("rect", { x: m.l, y: T.y, width: iw, height: D2.y + D2.h - T.y, fill: "transparent" });
    hit.addEventListener("mousemove", function (ev) {
      var bb = sv.getBoundingClientRect(), k = Math.max(0, Math.min(n - 1, Math.round((ev.clientX - bb.left - m.l) / (iw / Math.max(1, n - 1)))));
      cross.setAttribute("x1", Xp(k)); cross.setAttribute("x2", Xp(k)); cross.setAttribute("opacity", 0.3);
      tipAt("<div class='tt-h'>" + dates[k] + "（" + (k > 0 && X.hold[k - 1] === 0 ? "空手" : "持有") + "）</div>" +
        "<div class='tt-r'><span>廣度策略</span><b>" + sg(S[k] - 100) + "</b></div><div class='tt-r'><span>買進持有</span><b>" + sg(B[k] - 100) + "</b></div>" +
        "<div class='tt-r'><span>距高點（策略／持有）</span><b>" + dS[k].toFixed(1) + "%／" + dB[k].toFixed(1) + "%</b></div>", ev);
    });
    hit.addEventListener("mouseleave", function () { tipOff(); cross.setAttribute("opacity", 0); });
    sv.appendChild(hit);
    div.innerHTML = ""; div.appendChild(sv);
  }

  /* Pullbacks: every buy-and-hold fall of `pullback` or deeper, and what the strategy did in it. */
  function epiTxt(A) {
    var E = A.episodes || [], P = Math.abs(A.pullback);
    if (!E.length) return "期間買進持有沒有跌逾 " + P + "% 的回檔。";
    var out = E.filter(function (e) { return !e.held_tr; }), inn = E.filter(function (e) { return e.held_tr; });
    var pre = out.filter(function (e) { return !e.held_pk; }).length;
    var s = "期間買進持有有 " + E.length + " 次跌逾 " + P + "% 的回檔" + (E[E.length - 1].rec ? "" : "（最近一次還沒回到高點）") + "：";
    if (out.length) s += (out.length === E.length ? "每一次" : out.length + " 次") + "策略在谷底前已經空手" + (pre ? "（其中 " + pre + " 次在高點時就沒有持有）" : "") +
      "，同期跌幅中位數 " + sg(med(out.map(function (e) { return e.s_dd; }))) + " 對 " + sg(med(out.map(function (e) { return e.depth; })));
    if (inn.length) s += (out.length ? "；" : "") + (inn.length === E.length ? "每一次" : "另 " + inn.length + " 次") + "谷底時仍持有（" +
      inn.map(function (e) { return e.trough.slice(0, 7); }).join("、") + "），" +
      (inn.every(function (e) { return e.saved < 1; }) ? (inn.some(function (e) { return e.saved <= -1; }) ? "跟著跌滿、甚至跌得更深（策略同期 " +
        inn.map(function (e) { return sg(e.s_dd); }).join("、") + " 對指數 " + inn.map(function (e) { return sg(e.depth); }).join("、") + "，訊號在谷底才賣出）" : "跟著跌滿") : "同期跌幅中位數 " + sg(med(inn.map(function (e) { return e.s_dd; }))) + " 對 " + sg(med(inn.map(function (e) { return e.depth; }))));
    s += "。";
    var rb = E.filter(function (e) { return e.exit && e.rebuy; });
    if (rb.length) {
      var lower = rb.filter(function (e) { return e.rebuy_vs_exit < 0; }).length;
      s += "出場後再進場時，" + (lower === rb.length ? "每一次都買在比賣出時低的價位" : lower === 0 ? "每一次都買在比賣出時高的價位（賣出後的反彈沒有吃到）"
        : lower + " 次買在比賣出時低的價位、" + (rb.length - lower) + " 次較高") + "（相對賣出點中位數 " + sg(med(rb.map(function (e) { return e.rebuy_vs_exit; }))) + "）。";
    }
    return s;
  }
  function epiTable(A, name) {
    var E = A.episodes || [];
    if (!E.length) return "";
    var r = E.map(function (e) {
      return "<tr><td>" + e.peak + " → " + e.trough + "（" + e.w_fall + " 週）</td><td class='n'><b>" + sg(e.depth) + "</b></td><td class='n'><b>" + sg(e.s_dd) + "</b></td>" +
        "<td class='n'>" + (Math.abs(e.saved) < 0.05 ? "0" : (e.saved > 0 ? "少 " : "多 ") + Math.abs(e.saved).toFixed(1)) + "</td>" +
        "<td>" + (!e.held_pk ? "高點前已空手" : e.exit ? e.exit + "（指數 " + sg(e.exit_dd) + "）" : "未出場") + "</td>" +
        "<td>" + (e.exit ? (e.rebuy ? e.rebuy + "（" + sg(e.rebuy_vs_exit) + "）" : "尚未買回") : "—") + "</td>" +
        "<td>" + (e.rec ? e.rec + "（" + e.w_rec + " 週）" : "進行中") + "</td></tr>";
    }).join("");
    return "<div class='tw'><table><caption>買進持有跌逾 " + Math.abs(A.pullback) + "% 的回檔：廣度策略同期跌了多少（" + name + "）" +
      "<small>每一段從前高算到谷底、再到回到前高；策略跌幅是策略自己在指數前高那一週的淨值，到指數回到前高之前的最低點；" +
      "「少／多」是兩者差幾個百分點。出場欄是這段回檔裡第一次賣出、當時指數距前高；買回欄是之後第一次進場、相對賣出點的漲跌（負值 = 買得比賣出時低）。" +
      "圖的跌幅面板在各段谷底標出「持有/策略」跌幅。</small></caption>" +
      "<thead><tr><th>高點 → 谷底</th><th>買進持有跌幅</th><th>策略同期跌幅</th><th>少跌（點）</th><th>出場</th><th>買回</th><th>回到前高</th></tr></thead><tbody>" + r + "</tbody></table></div>";
  }

  /* host: element to fill; A: backtest of the main line; O: optional second line (official index);
   * o: { key, name (main line, as read in prose), colA, colO, rebuilt (survivorship caveat) } */
  function render(host, A, O, o) {
    if (!A) { host.style.display = "none"; return; }
    host.style.display = "";
    PART = o.asof && A.dates[A.dates.length - 1] > o.asof ? o.asof : null;
    var cols = [[A, o.colA]].concat(O ? [[O, o.colO]] : []);
    var th = "<th>項目</th>" + cols.map(function (c) { return "<th>廣度策略（" + c[1] + "）</th><th>買進持有（" + c[1] + "）</th>"; }).join("");
    var row = function (lab, fS, fB) {
      return "<tr><td>" + lab + "</td>" + cols.map(function (c) { return "<td class='n'>" + fS(c[0]) + "</td><td class='n'>" + fB(c[0]) + "</td>"; }).join("") + "</tr>";
    };
    var ratio = function (v) { return v === null || v === undefined ? "—" : v.toFixed(2); };
    var rows = [
      row("最大跌幅", function (x) { return "<b>" + sg(x.strat_mdd) + "</b>"; }, function (x) { return "<b>" + sg(x.bh_mdd) + "</b>"; }),
      row("目前距前高", function (x) { return sg(x.strat_dd_now); }, function (x) { return sg(x.bh_dd_now); }),
      row("跌逾 " + Math.abs(A.pullback) + "% 回檔的同期跌幅中位數", function (x) { return sg(med(x.episodes.map(function (e) { return e.s_dd; }))); },
        function (x) { return sg(med(x.episodes.map(function (e) { return e.depth; }))); }),
      row("年化報酬 ÷ 最大跌幅", function (x) { return ratio(x.strat_ratio); }, function (x) { return ratio(x.bh_ratio); }),
      row("年化報酬", function (x) { return sg(x.strat_cagr); }, function (x) { return sg(x.bh_cagr); }),
      row("期間報酬", function (x) { return sg(x.strat); }, function (x) { return sg(x.bh); }),
      row("持有時間", function (x) { return x.exposure.toFixed(0) + "%"; }, function () { return "100%"; }),
      row("完整交易／獲利", function (x) { return x.n_trades + "／" + x.wins; }, function () { return "—"; }),
      row("交易報酬中位數（最好／最差）", function (x) { return x.med_trade === null ? "—" : sg(x.med_trade) + "（" + sg(x.best) + "／" + sg(x.worst) + "）"; }, function () { return "—"; }),
      row("目前", stateTxt, function () { return "持有"; })].join("");

    var dC = A.strat_cagr - A.bh_cagr, dM = A.strat_mdd - A.bh_mdd, L = A.last_cross, lastWeek = A.dates[A.dates.length - 1];
    var t = A.start + " 起 " + A.years + " 年（" + o.name + "，週收盤），<b>回檔幅度</b>：" +
      (Math.abs(dM) < 3 ? "廣度策略最大跌幅 " + sg(A.strat_mdd) + "，和買進持有的 " + sg(A.bh_mdd) + " 差不多：訊號沒有避開最深的那一段下跌"
        : dM > 0 ? "廣度策略最大跌幅 " + sg(A.strat_mdd) + "，買進持有 " + sg(A.bh_mdd) + "，少跌 " + dM.toFixed(1) + " 個百分點"
        : "廣度策略最大跌幅 " + sg(A.strat_mdd) + "，反而比買進持有的 " + sg(A.bh_mdd) + " 深 " + (-dM).toFixed(1) + " 個百分點") +
      "；目前" + (A.bh_dd_now > -0.5 ? "指數在高點" : "指數距高點 " + sg(A.bh_dd_now)) + "，策略" + (A.strat_dd_now > -0.5 ? "也在自己的高點" : "距自己的高點 " + sg(A.strat_dd_now)) + "。" +
      epiTxt(A) +
      "<b>報酬</b>：廣度策略 " + sg(A.strat) + "（年化 " + sg(A.strat_cagr) + "），買進持有 " + sg(A.bh) + "（年化 " + sg(A.bh_cagr) + "）；" +
      (Math.abs(dC) < 1 ? "年化報酬差不多" : "策略年化" + (dC < 0 ? "少 " : "多 ") + Math.abs(dC).toFixed(1) + " 個百分點" + (dC < 0 && dM >= 3 ? "，這是少跌的代價" : "")) +
      (A.strat_ratio !== null && A.bh_ratio !== null ? "；每 1% 最大跌幅換到的年化報酬 " + A.strat_ratio.toFixed(2) + " 對 " + A.bh_ratio.toFixed(2) +
        (Math.abs(A.strat_ratio - A.bh_ratio) < 0.05 ? "，差不多" : A.strat_ratio > A.bh_ratio ? "，策略較有效率" : "，買進持有較有效率") : "") + "。" +
      "期間 " + A.n_trades + " 次完整交易、" + (A.n_trades && A.wins === A.n_trades ? "全部獲利" : A.wins ? A.wins + " 次獲利" : "沒有一次獲利") +
      (A.whipsaws ? "，其中 " + A.whipsaws + " 次在 " + A.whipsaw_weeks + " 週內就反向出場" + (A.whipsaws > A.n_trades / 2 ? "（多數交易都很短）" : "") : "") +
      "；持有時間 " + A.exposure.toFixed(0) + "%" + (A.exposure < 50 ? "，大半時間空手" : "") + "。";
    var never = function (x) { return !x.crosses.length && !x.holding; };   // no entry signal in the whole period
    if (never(A)) t = A.start + " 起 " + A.years + " 年（" + o.name + "，週收盤）：期間" + (/^[A-Za-z]/.test(o.breadth) ? " " : "") + o.breadth + "的訊號線從未由下往上穿越 " + A.enter +
      "%，沒有出現進場訊號，策略全程空手、報酬為 0；同期買進持有 " + sg(A.bh) + "（年化 " + sg(A.bh_cagr) + "，最大跌幅 " + sg(A.bh_mdd) + "）。";
    if (L) {
      var lastT = A.trades.length ? A.trades[A.trades.length - 1] : null;
      t += "目前" + (A.holding ? "持有" : "空手") + "：最近一次" + (L.k === "buy" ? "買進" : "賣出") + "訊號在 " + L.d + (L.d === lastWeek ? "，就是最新這一週" : "") +
        (L.dd > -0.5 ? "，當時指數就在高點" : "，當時指數距高點 " + sg(L.dd)) + (A.holding && A.open ? (A.open.weeks === 0 ? (provisional(A) ? "" : "，本週收盤才進場") : "，這筆持有到現在 " + sg(A.open.ret)) : "") +
        (!A.holding && lastT ? "，賣出的這一筆從 " + lastT.entry + " 起 " + sg(lastT.ret) : "") +
        (provisional(A) ? "。這週還沒收完（資料到 " + PART + "），訊號要等週五收盤才確定，比例若回到門檻另一側就不成立" : "") + "。";
    }
    if (O && O.holding !== A.holding) t += o.colO + " 的訊號目前和" + o.colA + "不同（" + stateTxt(O) + "）。";
    var cap = "以週收盤判斷，訊號出現當週收盤成交，空手期間報酬以 0 計；不含交易成本、稅與現金利息。訊號是" + o.breadth + "站上 40 週均線比例" + (A.smooth > 1 ? "的 " + A.smooth + " 週平均（上方圖下半的黑色虛線" : "（上方圖下半的 40 週線") + "，橫向虛線標出 " + A.enter + "% 與 " + A.exit + "%），報酬算在" + o.name + "上。" +
      (A.enter < A.exit ? "進場後要等比例先回到 " + A.exit + "% 以上、再跌破才出場；空手時要等比例從 " + A.enter + "% 以下回升穿越才進場。"
        : "比例介於 " + A.exit + "% 與 " + A.enter + "% 之間時維持原狀態，避免在同一條線附近反覆進出。") + "起點是比例有讀數的第一週，策略從空手開始，和買進持有涵蓋同樣的週數。" +
      (A.n_trades === 0 ? "期間沒有完成任何一筆交易，結果完全取決於門檻設定" : A.n_trades < 10 ? "交易只有個位數次，結果對起點與參數很敏感" : "共 " + A.n_trades + " 次交易，若計入交易成本，策略報酬還會更低") +
      (o.rebuilt ? "；重建指數用今天的成分名單回推（存活者偏差），兩邊都偏高，比的是同一條線上的進出效果。" : "。");
    var tr = A.trades.concat(A.open ? [A.open] : []).map(function (x) {
      return "<li>" + x.entry + (x.initial ? "（期初持有）" : "") + " → " + (x.exit || "持有中") + "：" + sg(x.ret) + "，" + x.weeks + " 週</li>";
    }).join("") || "<li>期間沒有交易</li>";
    var key = o.key || "x", pick = O && SEL[key] === "O" ? O : A, pickName = pick === O ? o.colO : o.name;
    var spc = function (t) { return (/^[A-Za-z0-9^]/.test(t) ? " " : "") + t + (/[A-Za-z0-9]$/.test(t) ? " " : ""); };
    host.innerHTML = "<h4>廣度門檻模擬：" + o.breadth + "站上 40 週均線比例" + (A.smooth > 1 ? "的 " + A.smooth + " 週平均" : "") + "由下往上穿越 " + A.enter + "% 的當週收盤進場、下週起持有；由上往下跌破 " + A.exit + "% 的當週收盤出場</h4><p>" + t + "</p>" +
      "<div class='xo-eq'><div class='xo-eq-h'><b>模擬報酬：廣度策略與買進持有</b>" +
      (O ? "<span class='rb-row' style='display:inline-flex;margin:0 0 0 10px'><button type='button' data-x='A'" + (pick === A ? " class='on'" : "") + ">" + o.colA +
        "</button><button type='button' data-x='O'" + (pick === O ? " class='on'" : "") + ">" + o.colO + "</button></span>" : "") + "</div>" +
      "<div class='legend' style='padding:6px 0 0'><span><i class='swatch' style='background:" + css("--s1") + "'></i>廣度策略</span>" +
      "<span><i class='swatch' style='background:repeating-linear-gradient(90deg," + css("--ink-2") + " 0 4px,transparent 4px 7px)'></i>買進持有（虛線）</span>" +
      "<span><i class='swatch' style='background:" + css("--ink-3") + ";opacity:.3'></i>空手期間</span></div>" +
      "<div class='xo-eq-c'></div><p class='xo-eq-cap'></p></div>" + "<div class='xo-ep'></div>" +
      "<div class='tw'><table><caption>廣度策略與買進持有<small>" + cap + "</small></caption><thead><tr>" + th + "</tr></thead><tbody>" + rows + "</tbody></table></div>" +
      "<details><summary>逐筆交易（" + o.name + "）</summary><ol style='margin:6px 0 0 18px;padding:0'>" + tr + "</ol></details>";
    equityChart(host.querySelector(".xo-eq-c"), pick);
    host.querySelector(".xo-ep").innerHTML = never(pick) ? "" : epiTable(pick, pickName);
    var gap = pick.strat - pick.bh;
    host.querySelector(".xo-eq-cap").textContent = "上：以" + spc(pickName) + "計算，兩種做法的累積報酬（" + pick.start + " = 100，對數刻度），圖右是到 " + (PART || pick.end) +
      " 的期間報酬；下（放大）：各自距前高的跌幅，橫向點線與右側數字是兩者的最深跌幅，數字是各段跌逾 " + Math.abs(pick.pullback) + "% 回檔谷底的「持有/策略」跌幅（太擠時省略）。灰底是空手的週，期間報酬為 0，所以策略線在灰底裡是平的。" +
      (never(pick) ? "這段期間策略全程空手，策略線始終是平的；買進持有期末 " + sg(pick.bh) + "、最深跌幅 " + sg(pick.bh_mdd) + "。"
        : "期末累積報酬 " + sg(pick.strat) + " 對 " + sg(pick.bh) + "，策略" +
          (Math.abs(gap) < 1 ? "和買進持有差不多" : (gap < 0 ? "少 " : "多 ") + Math.abs(gap).toFixed(0) + " 個百分點") +
          "；最深跌幅 " + sg(pick.strat_mdd) + " 對 " + sg(pick.bh_mdd) + "，目前距前高 " + sg(pick.strat_dd_now) + " 對 " + sg(pick.bh_dd_now) + "。") + "滑鼠移到圖上可看各週數字。";
    host.querySelectorAll(".xo-eq-h button").forEach(function (b) {
      b.addEventListener("click", function () { SEL[key] = b.getAttribute("data-x"); render(host, A, O, o); });
    });
  }

  window.XO = { render: render, sig: sig };
})();
