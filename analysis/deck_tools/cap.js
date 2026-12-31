// Deck chart captures from the dated reports: 760 px page width, 2x, light theme.
// Each image = union box of the listed elements (legend + chart, as in the deck before).
const { chromium } = require('playwright');
const R = 'file:///home/user/sp500-OHLC/analysis/reports/';
const D = process.argv[2];
const OUT = __dirname + '/img/';
const SP = [
  ['top10', ['#c-top10']], ['ewcw', ['#lg-idx', '#c-idx']], ['sec3m', ['#c-sec']], ['lead', ['#c-quad']],
  ['xog', ['#xog-lg', '#c-xog']], ['ma_all', ['#rb-ma', '#c-ma']],
  ['xo_ma', ['#xo-ma .xo-eq > .legend', '#xo-ma .xo-eq-c']], ['xo_ms', ['#xo-ms .xo-eq > .legend', '#xo-ms .xo-eq-c']],
];
const AI = [['stack', ['#lg-tech-stack', '#c-tech-stack']], ['net', ['#lg-tech-net', '#c-tech-net']],
  ['long', ['#lg-tech-long', '#c-tech-long']], ['time', ['#lg-bt-time', '#c-bt-time']]];
async function shoot(p, name, sels) {
  const box = await p.evaluate((sels) => {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, miss = [];
    sels.forEach(s => { const e = document.querySelector(s); if (!e) { miss.push(s); return; }
      const r = e.getBoundingClientRect(); if (!r.width) { miss.push(s); return; }
      x0 = Math.min(x0, r.left); y0 = Math.min(y0, r.top + scrollY); x1 = Math.max(x1, r.right); y1 = Math.max(y1, r.bottom + scrollY); });
    if (sels[0].includes('.xo-eq')) y0 += 1;   // the button row above leaves a hairline
    return { x: x0, y: y0, width: x1 - x0, height: y1 - y0, miss };
  }, sels);
  if (box.miss.length) console.log(name, 'MISSING', box.miss);
  await p.screenshot({ path: OUT + name + '.png', clip: { x: box.x, y: box.y, width: box.width, height: box.height }, fullPage: true });
  console.log(name, Math.round(box.width), Math.round(box.height));
}
(async () => {
  const b = await chromium.launch();
  for (const [file, list] of [['sp500_internals_' + D + '.html', SP], ['ai_spread_' + D + '.html', AI]]) {
    const p = await b.newPage({ viewport: { width: 760, height: 1000 }, deviceScaleFactor: 2, colorScheme: 'light' });
    await p.goto(R + file); await p.waitForTimeout(1500);
    for (const [n, s] of list) await shoot(p, n, s);
    await p.close();
  }
  await b.close();
})();
