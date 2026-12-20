const { chromium } = require('playwright');
(async () => { const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 700 }, deviceScaleFactor: 2 });
  for (const k of ['sp', 'tech', 'sox', 'aihw']) { await p.goto('file://' + __dirname + '/bchart/' + k + '.html'); await p.waitForTimeout(200);
    await p.screenshot({ path: __dirname + '/img/b40_' + k + '.png' }); }
  await b.close(); })();
