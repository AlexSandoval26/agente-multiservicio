// Comprobar con Chromium local el HTML y su correspondencia con las métricas.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.REPORT_PLAYWRIGHT_MODULE || 'playwright');
const file = path.resolve(process.argv[2]);
const report = JSON.parse(fs.readFileSync(path.join(path.dirname(file), 'metrics.json'), 'utf8'));

async function main() {
  const env = {...process.env};
  if (env.REPORT_BROWSER_LIB_DIR) env.LD_LIBRARY_PATH = env.REPORT_BROWSER_LIB_DIR;
  const browser = await chromium.launch({headless:true, env});
  try {
    const page = await browser.newPage({viewport:{width:1340,height:940}});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await page.route(/^https?:/, route => {errors.push(route.request().url()); return route.abort();});
    await page.goto(pathToFileURL(file).href);
    assert.deepEqual(await page.evaluate(()=>JSON.parse(document.querySelector('#data').textContent)),report);
    if(process.env.PREVIEW) await page.screenshot({path:process.env.PREVIEW+"desktop.png"});
    const rows = page.locator('#ranking tbody tr');
    assert.equal(await rows.count(), report.predictors.length);
    const first = await rows.first().locator('button').innerText();
    assert.equal(first, [...report.predictors].sort((a,b)=>
      report.features[b].periods.train.iv-report.features[a].periods.train.iv)[0]);
    await page.locator('#ranking button').first().click();
    await page.locator('#distribution svg.main-svg').first().waitFor();
    for (const name of report.predictors) {
      await page.selectOption('#feature',name);
      const expected = report.features[name];
      assert((await page.locator('#decision').innerText()).includes(expected.recommendation.action));
      assert.deepEqual(await page.evaluate(()=>document.querySelector('#rates').data.map(t=>t.y)),
        report.months.map(m=>expected.periods[m].rates));
      assert.equal(await page.locator('#bins tbody tr').count(),expected.bins.labels.length);
    }
    await page.selectOption('#period','202308');
    assert((await page.locator('#binsTitle').innerText()).startsWith('Ago'));
    const tab = name => page.click('[data-tab="'+name+'"]');
    await tab('drift');
    await page.selectOption('#measure','js');
    await page.selectOption('#comparison','6');
    assert.deepEqual(await page.evaluate(()=>document.querySelector('#heat').data[0].z),
      report.predictors.map(n=>report.features[n].drift.map(d=>d.js)));
    await tab('redundancy');
    await page.selectOption('#method','spearman');
    assert.deepEqual(await page.evaluate(()=>document.querySelector('#matrix').data[0].z),
      report.predictors.map(n=>report.predictors.map(m=>report.redundancy.spearman[n][m])));
    await tab('future');
    await page.selectOption('#ootFeature',report.predictors[0]);
    assert.deepEqual(await page.evaluate(()=>document.querySelector('#ootPlot').data[1].y),
      report.oot.features[report.predictors[0]].shares);
    assert.equal(await page.locator('.chart:has(svg.main-svg)').count(),6);
    await page.setViewportSize({width:390,height:850});
    for (const id of ['summary','detail','drift','redundancy','future']) {
      await tab(id);
      if(process.env.PREVIEW) {
        await page.screenshot({path:process.env.PREVIEW+id+".png"});
        console.log(id, await page.evaluate(()=>[document.documentElement.scrollWidth,...Array.from(document.querySelectorAll("section:not([hidden]) .chart")).map(el=>[el.clientWidth,el.scrollWidth])]));
      }
      await page.waitForFunction(()=>document.documentElement.scrollWidth<=innerWidth+1,null,{timeout:3000});
    }
    assert.deepEqual(errors,[]);
    console.log(JSON.stringify({chromium:browser.version(),variables:report.predictors.length,
      sections:5, charts:6, mobile:true, errors}));
  } finally {await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});
