// Local render of the Slides deck: each slide on a 1920x1080 canvas with deck.css, blob images
// mapped to local PNGs, an overflow check against the safe area, and speaker notes from <aside>.
const { chromium } = require('playwright');
const fs = require('fs');
const P = __dirname + '/deckart/project/', IMG = __dirname + '/img/';
const blobs = {}; // blob id -> local png, read from the swap map
for (const m of fs.readFileSync(__dirname + '/swapimg.py', 'utf8').matchAll(/\('([0-9a-f]{32})','(\w+)'\)/g)) blobs[m[1]] = m[2];
const deck = JSON.parse(fs.readFileSync(P + 'deck.json', 'utf8')); const css = fs.readFileSync(P + 'deck.css', 'utf8');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const notes = {};
  for (const [k, id] of deck.order.entries()) {
    let h = fs.readFileSync(P + 'slides/' + id + '.html', 'utf8').replace(/\/_blob\/([0-9a-f]{32})/g, (m, x) => blobs[x] ? 'file://' + IMG + 'd1218_' + blobs[x] + '.png' : m);
    fs.writeFileSync(__dirname + '/render/_s.html', '<!doctype html><meta charset="utf-8"><style>' + css + 'html,body{margin:0}h1,h2,h3,h4,p,ul,ol,figure{margin:0}table{border-collapse:collapse}td,th{padding:8px 14px;text-align:left}tr{border-bottom:1px solid #D9D6CC}section{width:1920px;height:1080px;position:relative;box-sizing:border-box;overflow:hidden}aside{display:none}body{font-family:"Noto Sans TC","WenQuanYi Zen Hei",sans-serif}</style>' + h); await p.goto('file://' + __dirname + '/render/_s.html', { waitUntil: 'load' });
    await p.waitForTimeout(150);
    const r = await p.evaluate(() => {
      const bad = [], miss = [...document.images].filter(i => !i.complete || !i.naturalWidth).map(i => i.src.slice(-30));
      document.querySelectorAll('section *').forEach(e => { if (e.closest('aside') || e.classList.contains('foot') || e.closest('.foot')) return;
        const q = e.getBoundingClientRect(); if (q.width && (q.bottom > 1020 || q.right > 1800)) bad.push(e.tagName + '.' + (e.className || '') + ' b=' + Math.round(q.bottom) + ' r=' + Math.round(q.right)); });
      const a = document.querySelector('aside'); return { bad: bad.slice(0, 3), miss, note: a ? a.innerText.trim() : '' };
    });
    notes[id] = r.note;
    await p.screenshot({ path: __dirname + '/render/' + String(k + 1).padStart(2, '0') + '_' + id + '.png' });
    console.log(String(k + 1).padStart(2), id, r.miss.length ? 'MISSING IMG ' + r.miss : '', r.bad.length ? 'OVER ' + r.bad.join(' | ') : 'ok');
  }
  fs.writeFileSync(__dirname + '/render/notes.json', JSON.stringify(notes));
  await b.close();
})();
