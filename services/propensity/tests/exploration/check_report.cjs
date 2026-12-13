// Comprobación de navegador con Playwright externo; no añade dependencias al servicio.
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const moduleName = process.env.REPORT_PLAYWRIGHT_MODULE || 'playwright';
const {chromium} = require(moduleName);
const input = path.resolve(process.argv[2] || 'reports/001-eda/03-distribuciones/distributions.html');
const reportPath = path.join(path.dirname(input), 'distributions.json');
const report = JSON.parse(fs.readFileSync(reportPath, 'utf8'));
const digest = file => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');

async function main() {
  const env = {...process.env};
  if (process.env.REPORT_BROWSER_LIB_DIR) env.LD_LIBRARY_PATH = process.env.REPORT_BROWSER_LIB_DIR;
  const browser = await chromium.launch({headless:true, env});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:900}});
    const errors = [], requests = [];
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => {if (message.type() === 'error') errors.push(message.text());});
    await page.route(/^https?:/, route => {requests.push(route.request().url()); return route.abort();});
    await page.goto(pathToFileURL(input).href, {waitUntil:'load'});
    assert.equal(await page.locator('details.source').count(), report.tables.length);
    assert.equal(await page.locator('table.variable-summary').count(), report.tables.length);
    assert.equal(await page.locator('.plotly-graph-div').count(), report.summary.charts);
    assert.equal(await page.locator('details.source[open]').count(), 0);
    await page.getByRole('button', {name:'Expandir todo', exact:true}).click();
    await page.waitForFunction(expected => [...document.querySelectorAll('.plotly-graph-div')]
      .filter(node => node.dataset.state === 'ready' && node.querySelector('svg.main-svg')).length === expected,
      report.summary.charts, {timeout:60000});
    for (const table of await page.locator('table.variable-summary').all()) assert(await table.isVisible());
    for (const [index, table] of report.tables.entries()) {
      const rows = page.locator(`#source-${index} tbody tr`);
      assert.deepEqual(await rows.locator('td:first-child').allTextContents(),
        [...table.variables.map(v => v.name), ...Object.keys(table.excluded_columns)]);
    }
    const rendered = await page.locator('.plotly-graph-div[data-state="ready"]').count();
    await page.getByRole('button', {name:'Contraer todo', exact:true}).click();
    assert.equal(await page.locator('details.source[open]').count(), 0);
    for (const graph of await page.locator('.plotly-graph-div').all()) assert.equal(await graph.isVisible(), false);
    const source = page.locator('details.source').filter({has:page.locator('.plotly-graph-div')}).first();
    await source.locator('summary').click();
    await source.locator('.plotly-graph-div').first().waitFor({state:'visible'});
    await page.setViewportSize({width:390,height:844});
    await page.waitForFunction(() => {
      const graphs = [...document.querySelectorAll('details.source[open] .plotly-graph-div')];
      return graphs.length && graphs.every(graph => graph._fullLayout &&
        Math.abs(graph._fullLayout.width - graph.clientWidth) <= 2) &&
        document.documentElement.scrollWidth <= innerWidth + 1;
    });
    assert(await source.locator('table.variable-summary').isVisible());
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    await page.setViewportSize({width:1280,height:900});
    await page.getByRole('button', {name:'Contraer todo', exact:true}).click();
    const plain = await browser.newPage({javaScriptEnabled:false});
    await plain.goto(pathToFileURL(input).href, {waitUntil:'load'});
    await plain.locator('details.source summary').first().click();
    assert(await plain.locator('details.source table.variable-summary').first().isVisible());
    await plain.close();
    assert.deepEqual(errors, []);
    assert.deepEqual(requests, []);
    const result = {
      status:'ok', browser:browser.version(), playwright:require(moduleName + '/package.json').version,
      source_tables:report.tables.length, summary_tables:report.tables.length, rendered_graphs:rendered,
      expand_collapse:true, reopen:true, responsive:true, tables_without_javascript:true,
      javascript_errors:errors, external_requests:requests,
      html_sha256:digest(input), source_json_sha256:digest(reportPath), test_sha256:digest(__filename),
    };
    fs.writeFileSync(path.join(path.dirname(input), 'html-validation.json'), JSON.stringify(result,null,2) + '\n');
    console.log(JSON.stringify(result,null,2));
  } finally {
    await browser.close();
  }
}
main().catch(error => {console.error(error); process.exitCode=1;});
