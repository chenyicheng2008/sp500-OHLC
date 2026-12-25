// Zoomed S&P breadth chart (range control: 1 年 then + x7 = 2026-07-03..12-18) with ①②③ markers.
const { chromium } = require('playwright');
const M = JSON.parse(process.argv[2]);   // [{i, text, color}]
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 760, height: 6000 }, deviceScaleFactor: 2, colorScheme: 'light' });
  await p.goto('file:///home/user/sp500-OHLC/analysis/reports/sp500_internals_2026-12-24.html'); await p.waitForTimeout(1500);
  for (const x of await p.$$('#rb-ma button')) if ((await x.innerText()).trim() === '1 年') { await x.click(); break; }
  for (let i = 0; i < 7; i++) { await p.focus('#rb-ma [tabindex]').catch(()=>{}); await p.keyboard.press('+'); }
  await p.waitForTimeout(800); await p.evaluate(() => document.activeElement && document.activeElement.blur()); await p.waitForTimeout(400);
  console.log(await p.evaluate(() => document.querySelector('#rb-ma').innerText.match(/\d{4}-\d\d-\d\d[^\n]*/)[0]));
  await p.evaluate((M) => {
    const NS = 'http://www.w3.org/2000/svg', sv = document.querySelector('#c-ma svg');
    const p40 = [...sv.querySelectorAll('path')].find(e => e.getAttribute('stroke') === '#2a78d6' && (e.getAttribute('d').match(/L/g) || []).length > 10);
    const xs = p40.getAttribute('d').match(/[ML]([\d.]+)/g).map(s => +s.slice(1));
    const ty = t => { const e = [...sv.querySelectorAll('text')].find(x => x.textContent.trim() === t); return e ? +e.getAttribute('y') : null; };
    const y100 = ty('100%'), y0 = ty('0%');
    M.forEach((m, k) => {
      const x = xs[m.i];
      const ln = document.createElementNS(NS, 'line');
      [['x1', x], ['x2', x], ['y1', 12], ['y2', y0 - 4], ['stroke', m.color], ['stroke-width', 1.6], ['stroke-dasharray', '4 3']].forEach(a => ln.setAttribute(a[0], a[1]));
      sv.appendChild(ln);
      const tx = document.createElementNS(NS, 'text');
      [['x', m.right ? x - 4 : x + 4], ['y', y100 + 18 + (m.row || 0) * 22], ['fill', m.color], ['font-size', 14], ['font-weight', 700], ['text-anchor', m.right ? 'end' : 'start']].forEach(a => tx.setAttribute(a[0], a[1]));
      tx.textContent = m.text; sv.appendChild(tx);
    });
  }, M);
  const box = await p.evaluate(() => { let a = document.querySelector('#rb-ma').getBoundingClientRect(), c = document.querySelector('#c-ma').getBoundingClientRect();
    return { x: Math.min(a.left, c.left), y: a.top, width: Math.max(a.right, c.right) - Math.min(a.left, c.left), height: c.bottom - a.top }; });
  await p.screenshot({ path: __dirname + '/img/ma_zoom.png', clip: box });
  await b.close();
})();
