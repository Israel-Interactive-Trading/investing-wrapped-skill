// Usage: node tools/audit_nojs.js /absolute/path/page.html   (needs Node and Playwright with Chromium)
// Usage: node tools/audit_nojs.js /absolute/path/page.html   (needs Node and Playwright with Chromium)
// Full audit with JavaScript turned off, the way chat-app viewers show the page.
const { chromium } = require('playwright');
const file = process.argv[2]; const quick = process.argv[3] === 'quick';
(async () => { const b = await chromium.launch(); const fails = []; const ok = m => {}; const bad = m => fails.push(m);
  for (const [w, h] of [[390, 844], [1440, 900]]) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, javaScriptEnabled: false, hasTouch: w < 500, isMobile: w < 500 }); const p = await ctx.newPage();
    await p.goto('file://' + file); await p.waitForTimeout(300);
    const tag = `[${w}]`;
    // 1. structure: 28 scenes, each with visible content
    const sc = await p.evaluate(() => { const out = []; for (let i = 1; i <= 28; i++) { const e = document.getElementById('c' + i); out.push(e ? [i, Math.round(e.getBoundingClientRect().height), (e.innerText || '').trim().length] : [i, 0, 0]); } return out; });
    sc.forEach(([i, hh, t]) => { if (!hh || hh < 120 || t < 10) bad(`${tag} scene ${i} looks empty (h=${hh}, text=${t})`); });
    // 2. containers that scripts used to fill must not be empty
    const empties = await p.evaluate(() => { const sel = '.cols,.hm,.div,.leg,.flags,.stack,.waffle,.days,.fig2,.clockbox,.receipts,.rank,.bridge,.vbars,.duo,.tiles,.ecards,.minis,.checks,.vol,.donutwrap,.drill .steps';
      return [...document.querySelectorAll(sel)].filter(e => e.offsetParent !== null || getComputedStyle(e).display !== 'none').filter(e => !e.closest('details:not([open])') && e.children.length === 0).map(e => (e.closest('section,header')||{}).id + ' .' + e.className); });
    empties.forEach(e => bad(`${tag} empty container ${e}`));
    const emptySvg = await p.evaluate(() => [...document.querySelectorAll('svg')].filter(s => !s.closest('.hint,.navlbl') && s.children.length === 0).map(s => (s.closest('section,header')||{}).id));
    emptySvg.forEach(e => bad(`${tag} empty chart in ${e}`));
    if (await p.evaluate(() => document.documentElement.scrollWidth > document.documentElement.clientWidth)) bad(`${tag} sideways scroll`);
    if (quick) { await ctx.close(); continue; }
    const vis = async s => p.isVisible(s);
    const shown = async s => (await p.$$eval(s, cs => cs.filter(c => getComputedStyle(c).display !== 'none').map(c => c.textContent.trim()))).join(' | ');
    const tapAt = async (sel, fx, fy) => { const e = await p.$(sel); await e.scrollIntoViewIfNeeded(); const bb = await e.boundingBox(); if (w < 500) await p.touchscreen.tap(bb.x + bb.width * fx, bb.y + bb.height * fy); else await p.mouse.click(bb.x + bb.width * fx, bb.y + bb.height * fy); await p.mouse.move(1, 1); await p.waitForTimeout(120); };
    // 3. every interaction
    if (await p.$('#c7 .dvd')) { await tapAt('#c7 .dvd summary', .5, .5); if (!(await vis('#c7 .dvx'))) bad(`${tag} 7: row does not open`); }
    if (await p.$('#c8 .card8')) { await tapAt('#c8 .card8 summary', .5, .9); if (!(await vis('#c8 .drill'))) bad(`${tag} 8: drill-down does not open`);
      if (!(await p.$('#c8 .card8[open] .drill svg path'))) bad(`${tag} 8: drill-down has no chart`); if (!(await p.$('#c8 .card8[open] .steps li'))) bad(`${tag} 8: drill-down has no sales list`);
      await tapAt('#c8 .card8[open] summary', .5, .2); if (await p.$('#c8 .card8[open]')) bad(`${tag} 8: drill-down does not close`); }
    if (await p.$('#c10 .pick')) { const before = await shown('#c10 .caps .cap'); await tapAt('#c10 label[for="m10-0"]', .5, .5); const after = await shown('#c10 .caps .cap'); if (!after || after === before && !before.startsWith('ינואר')) bad(`${tag} 10: month tap does not change caption (${after})`); }
    if (await p.$('#c11 .ckl')) { const before = await shown('#c11 .caps .cap'); await tapAt('#c11 .w3', .5, .5); const after = await shown('#c11 .caps .cap');
      if (!after.includes('03:00')) bad(`${tag} 11: hour tap does not change caption (${before} -> ${after})`);
      const fill = await p.$eval('#c11 .w3', e => getComputedStyle(e).fill); if (!fill.includes('219')) bad(`${tag} 11: tapped hour not highlighted (${fill})`); }
    for (const id of ['c17', 'c19']) if (await p.$(`#${id} .scr`)) {
      const v = w < 600 ? '.vn' : '.vw';
      const desk = await p.$eval(`#${id} .dslider`, e => getComputedStyle(e).display !== 'none') ? '.dslider' : await p.$eval(`#${id} .pwrap`, e => getComputedStyle(e).display !== 'none') ? '.pslider' : '';
      if (desk) {   // computer: drag the wide handle; phone: drag the knob
        const card = async () => p.evaluate(i => { const r = document.querySelector(`#${i} .dcap`).getBoundingClientRect(); const c = [...document.querySelectorAll(`#${i} .dcap .scard`)].find(c => Math.abs(c.getBoundingClientRect().right - r.right) < 4); return c ? c.textContent : ''; }, id);
        const first = await card(); if (!first) bad(`${tag} ${id}: slider shows no date at start`);
        await p.evaluate(([i, sc]) => { const s = document.querySelector(`#${i} ${sc}`); const r = s.scrollWidth - s.clientWidth; s.scrollTo({ left: getComputedStyle(s).direction === 'rtl' ? -r / 2 : r / 2, behavior: 'instant' }); }, [id, desk]); await p.waitForTimeout(500);
        if (desk === '.pslider') { const k = await p.$eval(`#${id} .pknob b`, e => e.getBoundingClientRect().left); const svg0 = await p.$eval(`#${id} ${v} svg`, e => { const r = e.getBoundingClientRect(); return [r.left, r.width]; }); const kr = (k + 13 - svg0[0]) / svg0[1]; if (kr < .3 || kr > .7) bad(`${tag} ${id}: knob does not follow the drag (${kr.toFixed(2)})`); }
        const mid = await card(); if (!mid || mid === first) bad(`${tag} ${id}: dragging the slider does not change the date`);
        const x = await p.$eval(`#${id} ${v} .sline`, e => e.getBoundingClientRect().left); const svg = await p.$eval(`#${id} ${v} svg`, e => { const r = e.getBoundingClientRect(); return [r.left, r.width]; });
        const rel = (x - svg[0]) / svg[1]; if (rel < .3 || rel > .7) bad(`${tag} ${id}: red line does not follow the slider (${rel.toFixed(2)})`);
      } else {      // phone: tap the track
        const cap = async () => (await p.$$eval(`#${id} .tcaps .cap`, cs => cs.filter(c => getComputedStyle(c).display !== 'none').map(c => c.textContent))).join('|');
        const first = await cap(); if (!first) bad(`${tag} ${id}: slider shows no date at start`);
        await tapAt(`#${id} ${v} .ttrack`, .5, .5); const mid = await cap(); if (!mid || mid === first) bad(`${tag} ${id}: tapping the slider does not change the date`);
        const knobs = await p.$$eval(`#${id} ${v} .ttrack label`, ls => ls.filter(l => getComputedStyle(l, '::after').opacity === '1').length); if (knobs !== 1) bad(`${tag} ${id}: slider knob count ${knobs}`);
        const lines = await p.$$eval(`#${id} ${v} .scrub label`, ls => ls.filter(l => getComputedStyle(l, '::after').opacity === '1').length); if (lines !== 1) bad(`${tag} ${id}: red line count ${lines}`);
      } }
    if (await p.$('#c18 label.cell')) { const before = await shown('#c18 .caps .cap'); await tapAt('#c18 label.cell >> nth=0', .5, .5); const after = await shown('#c18 .caps .cap'); if (!after || after === before) bad(`${tag} 18: month tap does not change caption`); }
    if (await p.$('#c26 .ecard')) { await tapAt('#c26 .ecard summary', .5, .5); if (!(await vis('#c26 .ecard[open] .eb'))) bad(`${tag} 26: report does not open`); }
    if (await p.$('#c27 details')) { await tapAt('#c27 details summary', .5, .5); if (!(await p.$('#c27 details[open]'))) bad(`${tag} 27: topic does not open`); }
    // explanations: open text on desktop, tap-to-open on phone
    const howd = await p.$$eval('.howd', es => es.filter(e => getComputedStyle(e).display !== 'none').length), howm = await p.$$eval('details.how', es => es.filter(e => getComputedStyle(e).display !== 'none').length);
    if (w >= 900 && (howd === 0 || howm !== 0)) bad(`${tag} explanations: desktop should show open text (${howd}/${howm})`);
    if (w < 900 && (howd !== 0 || howm === 0)) bad(`${tag} explanations: phone should show tap-to-open (${howd}/${howm})`);
    // tile grids: no squeezed cards and no numbers spilling out of their card, at any width
    const tiles = await p.$$eval('.tiles', gs => gs.map(g => ({ min: Math.min(...[...g.children].map(c => c.getBoundingClientRect().width)), spill: [...g.querySelectorAll('b')].filter(b => b.scrollWidth > b.clientWidth + 1).length })));
    tiles.forEach((t, i) => { if (t.min < 120) bad(`${tag} tile grid ${i}: a card is only ${Math.round(t.min)}px wide`); if (t.spill) bad(`${tag} tile grid ${i}: ${t.spill} number(s) spill out of the card`); });
    if (await p.evaluate(() => /מינוף/.test(document.body.innerText))) bad(`${tag} the page mentions leverage`);
    // quick menu: labels focus a hidden field per chapter, so it works with no links, URL fragments or JavaScript
    await p.evaluate(() => scrollTo(0, 4000)); await p.waitForTimeout(200);
    if (!(await vis('#qnb'))) bad(`${tag} quick menu button not visible`);
    await p.click('#qnb'); if (!(await vis('#qnm'))) bad(`${tag} quick menu does not open`);
    await p.click('#qnx'); await p.waitForTimeout(500); if (await vis('#qnm')) bad(`${tag} quick menu close button does not close it`);
    await p.click('#qnb'); await p.mouse.click(20, (await p.evaluate(() => innerHeight)) - 20); await p.waitForTimeout(500); if (await vis('#qnm')) bad(`${tag} tap outside does not close the quick menu`);
    await p.click('#qnb'); if (!(await vis('#qnm'))) bad(`${tag} quick menu does not open again after closing`);
    await p.click('#qnm label[for="j21"]'); await p.waitForTimeout(1500); if (await vis('#qnm')) bad(`${tag} quick menu stays open`);
    if (Math.abs(await p.evaluate(() => Math.round(document.getElementById('c21').getBoundingClientRect().top))) > 5) bad(`${tag} quick menu did not land on chapter`);
    await p.evaluate(() => scrollTo(0, 0)); await p.click('.cover .chaps label[for="j17"]'); await p.waitForTimeout(1500);
    if (Math.abs(await p.evaluate(() => Math.round(document.getElementById('c17').getBoundingClientRect().top))) > 5) bad(`${tag} cover chapter link did not land`);
    await ctx.close();
  }
  // the same menu inside a sandboxed srcdoc iframe, the way in-app HTML previews show a file
  { const html = require('fs').readFileSync(file, 'utf8'); const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const p = await ctx.newPage();
    await p.setContent('<body style="margin:0"><iframe id="f" sandbox="" style="width:1200px;height:860px;border:0;display:block"></iframe></body>'); await p.evaluate(h => { document.getElementById('f').srcdoc = h; }, html);
    await p.waitForTimeout(1200); const fr = p.frames()[1];
    await (await fr.$('#qnb')).click(); await p.waitForTimeout(400);
    if (!(await (await fr.$('#qnm label[for="j17"]')).isVisible())) bad('srcdoc: quick menu does not open');
    await (await fr.$('#qnx')).click(); await p.waitForTimeout(500);
    if (await (await fr.$('#qnm label[for="j17"]')).isVisible()) bad('srcdoc: quick menu close button does not close it');
    await (await fr.$('#qnb')).click(); await p.waitForTimeout(400);
    await (await fr.$('#qnm label[for="j17"]')).click(); await p.waitForTimeout(1600);
    const y = Math.round((await (await fr.$('#c17')).boundingBox()).y);
    if (Math.abs(y) > 5) bad(`srcdoc: quick menu did not land on chapter (${y})`);
    if (await (await fr.$('#qnm label[for="j2"]')).isVisible()) bad('srcdoc: quick menu stays open');
    if (fr.url() !== 'about:srcdoc') bad('srcdoc: the frame navigated away'); await ctx.close(); }
  console.log(fails.length ? fails.join('\n') : 'ALL CHECKS PASSED'); await b.close(); })();
