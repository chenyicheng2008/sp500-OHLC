/* 10/40-week moving-average crossover: read-out, table and trade list, plus the chart signal arrays.
 * One implementation for the S&P 500 report (section 03 panels) and the ^SOX review; inlined at
 * build time through __XO_JS__. Data come from analysis/ma_cross.py's backtest(); every clause is
 * chosen from the numbers, never typed. */
(function () {
  "use strict";
  var sg = function (v) { return v === null || v === undefined ? "—" : (v > 0 ? "+" : "") + v.toFixed(1) + "%"; };
  var stateTxt = function (x) {
    var L = x.last_cross;
    return (x.holding ? "持有" : "空手") + (L ? "（" + L.d + (L.k === "buy" ? " 買進" : " 賣出") + "）" : "");
  };

  // hold / mark arrays aligned to a chart's own dates (null where the rule has no reading)
  function sig(dates, A) {
    var at = {}, mk = {};
    A.dates.forEach(function (d, i) { at[d] = A.hold[i]; });
    A.crosses.forEach(function (c) { mk[c.d] = c.k; });
    return { hold: dates.map(function (d) { return at[d] === undefined ? null : at[d]; }),
             mark: dates.map(function (d) { return mk[d] || null; }) };
  }

  /* host: element to fill; A: backtest of the main line; O: optional second line (official index);
   * o: { key, name (main line, as read in prose), colA, colO, rebuilt (survivorship caveat) } */
  function render(host, A, O, o) {
    if (!A) { host.style.display = "none"; return; }
    host.style.display = "";
    var cols = [[A, o.colA]].concat(O ? [[O, o.colO]] : []);
    var th = "<th>項目</th>" + cols.map(function (c) { return "<th>交叉策略（" + c[1] + "）</th><th>買進持有（" + c[1] + "）</th>"; }).join("");
    var row = function (lab, fS, fB) {
      return "<tr><td>" + lab + "</td>" + cols.map(function (c) { return "<td class='n'>" + fS(c[0]) + "</td><td class='n'>" + fB(c[0]) + "</td>"; }).join("") + "</tr>";
    };
    var rows = [
      row("期間報酬", function (x) { return sg(x.strat); }, function (x) { return sg(x.bh); }),
      row("年化報酬", function (x) { return sg(x.strat_cagr); }, function (x) { return sg(x.bh_cagr); }),
      row("最大跌幅", function (x) { return sg(x.strat_mdd); }, function (x) { return sg(x.bh_mdd); }),
      row("持有時間", function (x) { return x.exposure.toFixed(0) + "%"; }, function () { return "100%"; }),
      row("完整交易／獲利", function (x) { return x.n_trades + "／" + x.wins; }, function () { return "—"; }),
      row("交易報酬中位數（最好／最差）", function (x) { return x.med_trade === null ? "—" : sg(x.med_trade) + "（" + sg(x.best) + "／" + sg(x.worst) + "）"; }, function () { return "—"; }),
      row("目前", stateTxt, function () { return "持有"; })].join("");

    var dC = A.strat_cagr - A.bh_cagr, dM = A.strat_mdd - A.bh_mdd, L = A.last_cross, lastWeek = A.dates[A.dates.length - 1];
    var t = A.start + " 起 " + A.years + " 年（" + o.name + "，週收盤）：交叉策略 " + sg(A.strat) + "（年化 " + sg(A.strat_cagr) + "），買進持有 " + sg(A.bh) +
      "（年化 " + sg(A.bh_cagr) + "）；" + (Math.abs(dC) < 1 ? "年化報酬差不多" : "策略年化" + (dC < 0 ? "落後 " : "領先 ") + Math.abs(dC).toFixed(1) + " 個百分點") + "，" +
      (Math.abs(dM) < 3 ? "最大跌幅" + (Math.abs(dC) < 1 ? "也" : "") + "差不多（" + sg(A.strat_mdd) + " 對 " + sg(A.bh_mdd) + "）：均線交叉太慢，躲不過急跌。"
        : dM > 0 ? (dC < 0 ? "但" : "而且") + "最大跌幅較小（" + sg(A.strat_mdd) + " 對 " + sg(A.bh_mdd) + "）。"
        : "最大跌幅反而較大（" + sg(A.strat_mdd) + " 對 " + sg(A.bh_mdd) + "）。") +
      "期間 " + A.n_trades + " 次完整交易、" + (A.n_trades && A.wins === A.n_trades ? "全部獲利" : A.wins ? A.wins + " 次獲利" : "沒有一次獲利") +
      (A.whipsaws ? "，其中 " + A.whipsaws + " 次在 " + A.whipsaw_weeks + " 週內就反向出場" : "") + "；持有時間 " + A.exposure.toFixed(0) + "%。";
    if (L) {
      var lastT = A.trades.length ? A.trades[A.trades.length - 1] : null;
      t += "目前" + (A.holding ? "持有" : "空手") + "：最近一次" + (L.k === "buy" ? "買進" : "賣出") + "訊號在 " + L.d + (L.d === lastWeek ? "，就是最新這一週" : "") +
        (L.dd > -0.5 ? "，當時指數就在高點" : "，當時指數距高點 " + sg(L.dd)) + (A.holding && A.open ? "，這筆持有到現在 " + sg(A.open.ret) : "") +
        (!A.holding && lastT ? "，賣出的這一筆從 " + lastT.entry + " 起 " + sg(lastT.ret) : "") + "。";
    }
    if (O && O.holding !== A.holding) t += o.colO + " 的訊號目前和" + o.colA + "不同（" + stateTxt(O) + "）。";
    var cap = "以週收盤判斷，訊號出現當週收盤成交，空手期間報酬以 0 計；不含交易成本、稅與現金利息。起點是 40 週均線算得出的第一週，策略依當週狀態起始，和買進持有涵蓋同樣的週數。" +
      "交易只有個位數次，結果對起點與參數很敏感" +
      (o.rebuilt ? "；重建指數用今天的成分名單回推（存活者偏差），兩邊都偏高，比的是同一條線上的進出效果。" : "。");
    var tr = A.trades.concat(A.open ? [A.open] : []).map(function (x) {
      return "<li>" + x.entry + (x.initial ? "（期初持有）" : "") + " → " + (x.exit || "持有中") + "：" + sg(x.ret) + "，" + x.weeks + " 週</li>";
    }).join("");
    host.innerHTML = "<h4>均線交叉模擬：10 週均線向上穿越 40 週均線買進，向下穿越賣出</h4><p>" + t + "</p>" +
      "<div class='tw'><table><caption>交叉策略與買進持有<small>" + cap + "</small></caption><thead><tr>" + th + "</tr></thead><tbody>" + rows + "</tbody></table></div>" +
      "<details><summary>逐筆交易（" + o.name + "）</summary><ol style='margin:6px 0 0 18px;padding:0'>" + tr + "</ol></details>";
  }

  window.XO = { render: render, sig: sig };
})();
