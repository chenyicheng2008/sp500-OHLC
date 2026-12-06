// 「廣度是什麼？如何運用」 — one explainer for the S&P 500 report, the AI spread page and the ^SOX page.
// Inlined at build time through __BI_JS__ (build_report.py, sox_review.py); never copy it into a page.
// The concept text is fixed; every figure, date and every state word (高於／低於、集中／分散、確認／預警 …)
// is chosen from the facts object the page builds from its own payload.
window.BI = (function () {
  "use strict";
  var f1 = function (v) { return (v > 0 ? "+" : "") + v.toFixed(1); };
  var p0 = function (v) { return v.toFixed(0) + "%"; };
  // a space between CJK text and a Latin/digit run, the way the reports write 「重建 S&P 500」
  var j = function (a, b) { return a + (/[A-Za-z0-9%)]$/.test(a) || /^[A-Za-z0-9^(]/.test(b) ? " " : "") + b; };
  var pctTxt = function (p) {
    return p <= 0 ? "為全期最低" : p >= 100 ? "為全期最高" : "全期第 " + p.toFixed(0) + " 百分位";
  };
  var css = ".bi p{max-width:76ch;margin:0 0 12px;line-height:1.75}.bi h3{font-size:16px;margin:22px 0 8px}" +
    ".bi ol{margin:0 0 12px;padding-left:22px;max-width:76ch;line-height:1.75}.bi li{margin:0 0 8px}" +
    ".bi .bi-key{border-left:3px solid var(--s1);padding:6px 0 6px 14px;margin:18px 0;max-width:76ch;font-weight:500}" +
    ".bi td.l,.bi th{text-align:left;white-space:normal}";

  var METHODS = [
    ["站上均線比例", "收盤價高於 20／50／200 日（或 4／10／40 週）均線的成分股占比", "短、中、長期趨勢有多普及"],
    ["騰落線（A/D Line）", "每天上漲家數減下跌家數，逐日累加", "漲跌參與的方向"],
    ["麥克連擺盪指標（McClellan Oscillator）", "漲跌家數差的 19 日與 39 日指數移動平均之差", "短線動能、超買與超賣"],
    ["新高／新低家數", "創 52 週新高與新低的股票檔數", "強勢股和弱勢股哪一邊多"],
    ["多空排列差（Bull–Bear Spread）", "多頭排列（收盤＞50 日＞200 日均線）占比減空頭排列占比", "趨勢結構，多空兩邊都計入"],
    ["等權重對市值加權", "同一批股票用兩種加權方式算出的指數報酬差", "漲跌集中在大型股還是分散"]
  ];

  function hiTxt(F) {
    var H = F.hi; if (!H) return "";
    var gap = H.max - H.p;
    return j(F.idx, "最近一年的高點在 ") + H.date + " 那週，" + j("當時", F.scope) + "站上 40 週均線的比例是 " + p0(H.p) +
      "；高點之前一年內，這個比例最高到過 " + p0(H.max) + "（" + H.maxDate + "）。" +
      (gap >= 15 && H.p < 60 ? "指數創高、參與的股票卻少了一截——漲勢集中在少數股票，結構偏脆弱。" :
        gap >= 5 ? "創高時參與的股票比之前少一些，但還不到集中在少數股票的程度。" :
          "創高時多數股票也跟著走強，漲勢有廣泛的參與。");
  }

  function distTxt(F) {
    var X = F.dist; if (!X) return "";
    var d = X.cw - X.ew;
    return "再看目前距高點：市值加權 " + f1(X.cw) + "%、等權重 " + f1(X.ew) + "%。" +
      (d <= -2 ? "市值加權跌得較深，回落集中在大型股，多數一般股票跌得不多。" :
        d >= 2 ? "等權重跌得較深，回落集中在中小型股，大型股相對撐住指數。" :
          "兩者差不多，大小型股的回落程度相近。");
  }

  function nowTxt(F) {
    if (!F.now || !F.now.length) return "";
    var lo = F.now.filter(function (g) { return g.p <= 30; }), hi = F.now.filter(function (g) { return g.p >= 80; });
    var nm = function (a) { return a.map(function (g) { return g.name; }).join("、"); };
    return "目前（" + F.asof + "）站上 40 週均線的比例：" + F.now.map(function (g) {
      return g.name + " " + p0(g.p) + (g.pct !== null && g.pct !== undefined ? "（" + pctTxt(g.pct) + "）" : "");
    }).join("；") + "。" +
      (lo.length ? nm(lo) + "已在低檔，多數股票跌破長期均線，賣壓多半已經出來。" : "") +
      (hi.length ? nm(hi) + "在高檔，多數持有人都在獲利，後續追價的買盤會變少。" : "") +
      (!lo.length && !hi.length ? "都不在極端區（30% 以下或 80% 以上）。" : "");
  }

  function volTxt(F) {
    var V = F.vol; if (!V) return "";
    var risk = V.pLow >= 1.5 * V.pAll ? "明顯較高" : V.pLow > V.pAll ? "略高" : "沒有比較高";
    var dr = V.rLow - V.rAll, ret = Math.abs(dr) < 3 ? "相差不大" : dr < 0 ? "較低" : "較高";
    return "但低讀數不等於後面會漲。" + V.src + "：" + V.label + "時，之後 " + V.h + " 週內跌 " + Math.abs(V.big) + "% 以上的比例是 " +
      p0(V.pLow) + "，全期是 " + p0(V.pAll) + "（" + risk + "）；中位報酬 " + f1(V.rLow) + "% 對 " + f1(V.rAll) + "%（" + ret + "）。" +
      (V.pLow > V.pAll && ret === "相差不大" ? "低讀數代表後面波動變大，不代表報酬變差，不能直接當成抄底或賣出的訊號。" :
        "讀數本身不足以判斷之後的方向，要和其他條件一起看。");
  }

  function confTxt(F) {
    var C = F.conf; if (!C) return "";
    var confirm = C.past - Math.abs(C.fwd) >= 0.3;
    return "<b>廣度" + (confirm ? "是確認指標，不是預警指標" : "的確認與預警作用差不多") + "。</b>" + C.src + "和過去 " + C.h +
      " 週指數報酬的等級相關是 " + C.past.toFixed(2) + "，和未來 " + C.h + " 週最大跌幅的相關" + (confirm ? "只有 " : "是 ") + C.fwd.toFixed(2) +
      (confirm ? "：它反映的是已經發生的走勢，大多在下跌開始後才轉弱，不會提前說「要跌了」。" : "。");
  }

  function stratTxt(F) {
    var S = F.strat; if (!S || !S.rows.length) return "";
    var less = S.rows.every(function (r) { return r.sm > r.bm; });
    var lagN = S.rows.filter(function (r) { return r.sc <= r.bc - 1; }).length, lag = lagN === S.rows.length;
    return "報告裡的「廣度策略」：" + S.scope + "站上 40 週均線的比例往上穿過 " + S.enter + "% 進場、往下跌破 " + S.exit + "% 出場。" +
      S.rows.map(function (r) {
        return j(r.name, "最大跌幅 ") + f1(r.sm) + "% 對買進持有 " + f1(r.bm) + "%，年化報酬 " + f1(r.sc) + "% 對 " + f1(r.bc) + "%";
      }).join("；") + "。" +
      (less ? "主要效果是少跌" : "回檔幅度不一定比較小") + (lag ? "，代價是少賺" : lagN ? "，報酬則有的少賺、有的和買進持有差不多" : "，報酬和買進持有差不多") + "。" +
      (F.grid ? "所有 " + F.grid.n + " 組進出場參數裡，" + (F.grid.beats ? "只有 " + F.grid.beats + " 組" : "沒有一組") + "的年化報酬贏過買進持有，" : "") +
      (less && lagN ? "所以它適合想避開大回檔、願意少賺一些的用途，不適合拿來提高報酬。" : "結果要看指數與期間，詳見策略一節。");
  }

  function render(host, F) {
    if (!host) return;
    if (!document.getElementById("bi-css")) {
      var st = document.createElement("style"); st.id = "bi-css"; st.textContent = css; document.head.appendChild(st);
    }
    var rows = METHODS.map(function (m) { return "<tr><td class='l'><b>" + m[0] + "</b></td><td class='l'>" + m[1] + "</td><td class='l'>" + m[2] + "</td></tr>"; }).join("");
    var u1 = [hiTxt(F), distTxt(F)].join(""), u2 = [nowTxt(F), volTxt(F)].join(""), u3 = stratTxt(F);
    host.innerHTML =
      "<p><b>廣度（Market Breadth）看的是「有多少股票在參與漲跌」</b>，和「指數漲跌多少」是兩件事。" +
      "指數依市值加權，幾檔大型股就能把它推上去；廣度把每檔股票都算成一票，問的是「大多數股票的狀況如何」。" +
      "所以廣度是用來檢查指數的漲跌背後，有多少股票在撐，還是只靠少數權值股。</p>" +
      "<h3>常見的量法</h3>" +
      "<div class='tw'><table><thead><tr><th>指標</th><th>怎麼算</th><th>看什麼</th></tr></thead><tbody>" + rows + "</tbody></table></div>" +
      "<h3>如何運用</h3><ol>" +
      "<li><b>判斷漲勢的品質</b>（最主要的用途）。指數創高、廣度也高，表示多數股票一起漲，結構健康；指數創高、廣度卻偏低，表示漲勢集中在少數大型股，結構脆弱。" + u1 + "</li>" +
      "<li><b>判斷位置：極端值代表情緒極端。</b>比例很低時，多數股票已經跌破長期成本線（40 週均線約是近一年買進者的平均成本）；比例很高時，多數持有人都在獲利。" + u2 + "</li>" +
      (u3 ? "<li><b>當成持有／空手的濾網。</b>" + u3 + "</li>" : "") +
      "</ol>" +
      "<h3>使用時要注意</h3><ol>" +
      (F.conf ? "<li>" + confTxt(F) + "</li>" : "") +
      "<li><b>看方向，也看位置。</b>同樣的讀數，從低檔回升上來和從高檔掉下來，意義相反；報告裡的文字會同時看四週變化和目前水準。</li>" +
      "<li><b>樣本數與名單要看清楚。</b>" + F.sample + "</li>" +
      "</ol>" +
      "<p class='bi-key'>指數告訴你漲跌多少，廣度告訴你多少股票跟著漲跌：最適合用來判斷漲勢的健康度、決定要承擔多少風險，不適合用來預測轉折點。</p>";
  }

  // shared helpers for the pages' fact builders
  function lastOf(a) { for (var i = a.length - 1; i >= 0; i--) if (a[i] !== null && a[i] !== undefined) return a[i]; return null; }
  // the index's highest week in the last 52, the breadth there, and the breadth's best in the 52 weeks before it
  function hiFacts(dates, level, p40) {
    var n = dates.length, i0 = Math.max(0, n - 52), hi = i0;
    for (var i = i0; i < n; i++) if (level[i] !== null && (level[hi] === null || level[i] > level[hi])) hi = i;
    var mx = -1, md = null;
    for (var j = Math.max(0, hi - 52); j < hi; j++) if (p40[j] !== null && p40[j] > mx) { mx = p40[j]; md = dates[j]; }
    if (md === null || p40[hi] === null) return null;
    return { date: dates[hi], p: p40[hi], max: mx, maxDate: md };
  }
  function distFacts(cw, ew) {
    var dd = function (a) { var m = -Infinity, v = null; a.forEach(function (x) { if (x !== null) { if (x > m) m = x; v = x; } }); return 100 * (v / m - 1); };
    return { cw: dd(cw), ew: dd(ew) };
  }
  return { render: render, lastOf: lastOf, hiFacts: hiFacts, distFacts: distFacts };
})();
