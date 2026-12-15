const { chromium } = require(process.env.CALIX_PLAYWRIGHT || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const { unzipSync, strFromU8 } = require('fflate');

const url = process.env.CALIX_URL || 'http://127.0.0.1:5173';
const out = path.resolve('work/ui-notebook-export');
const notebook = {
  format: 'calix-notebook', version: 1, title: 'Export verification',
  cells: [
    { id: 'prose', mode: 'markdown', code: '## 测试\n\n**积分**和 $x^2$。\n\na 可以计算为' },
    { id: 'integral', mode: 'source', code: 'Integrate[Sqrt[1+x^2]/2,{x,0,1}]' },
    { id: 'fenced', mode: 'markdown', code: 'b 可以计算为\n\n```\nSum[k^2,{k,1,3}]\n```' },
    { id: 'plot', mode: 'source', code: 'Plot[x^2,{x,0,1}]' },
    { id: 'scene', mode: 'source', code: 'Plot3D[x^2+y^2,{x,-1,1},{y,-1,1}]' },
  ],
};

async function main() {
  await fs.mkdir(out, { recursive: true });
  const browser = await chromium.launch({ headless: true, channel: 'msedge',
    args: ['--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] });
  try {
    const context = await browser.newContext({ acceptDownloads: true, permissions: ['clipboard-read', 'clipboard-write'] });
    const page = await context.newPage();
    await page.addInitScript(() => {
      localStorage.setItem('calix-language', 'en');
      window.print = () => document.body.setAttribute('data-print-requested', 'true');
    });
    await page.goto(url);
    await page.locator('.engine-status.ready').waitFor();
    await page.locator('input[type=file][accept*="cixnb"]').setInputFiles({
      name: 'verification.cixnb', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(notebook)),
    });
    await page.getByRole('button', { name: 'Run all', exact: true }).click();
    const plot = page.locator('.notebook .plot-output').nth(0);
    const scene = page.locator('.notebook .plot-output').nth(1);
    await plot.locator('.js-plotly-plot').waitFor();
    await scene.locator('canvas').waitFor();

    await plot.getByRole('button', { name: 'Copy image' }).click();
    await plot.getByText('Image copied', { exact: true }).waitFor();
    const imageBytes = await page.evaluate(async () => (await (await navigator.clipboard.read())[0].getType('image/png')).size);
    assert.ok(imageBytes > 1000);
    const png = page.waitForEvent('download');
    await scene.getByRole('button', { name: 'Save image as PNG' }).click();
    await (await png).saveAs(path.join(out, 'plot.png'));
    assert.equal((await fs.readFile(path.join(out, 'plot.png'))).subarray(1, 4).toString(), 'PNG');

    async function word(name, keep) {
      await page.getByRole('button', { name: 'Export notebook' }).click();
      const form = page.getByRole('dialog', { name: 'Export notebook' });
      if (keep) await form.getByRole('checkbox', { name: 'Keep Wolfram source' }).check();
      const download = page.waitForEvent('download');
      await form.getByRole('button', { name: 'Export Word' }).click();
      const file = path.join(out, name);
      await (await download).saveAs(file);
      const archive = unzipSync(await fs.readFile(file));
      assert.equal(Object.keys(archive).filter(name => name.startsWith('word/media/')).length, 2);
      const contents = strFromU8(archive['word/document.xml']);
      const parseError = await page.evaluate(xml => new DOMParser().parseFromString(xml, 'application/xml').querySelector('parsererror')?.textContent ?? null, contents);
      assert.equal(parseError, null);
      return contents;
    }
    const formulas = await word('formulas.docx', false);
    assert.match(formulas, /<m:oMath>/);
    assert.match(formulas, /<m:f>/);
    assert.match(formulas, /<m:rad>/);
    assert.match(formulas, /<m:sSup><m:e><m:r><m:t xml:space="preserve">x<\/m:t>/);
    assert.match(formulas, /<m:t[^>]*>a<\/m:t>.*<m:t[^>]*>=<\/m:t>/);
    assert.match(formulas, /<m:t[^>]*>b<\/m:t>.*<m:t[^>]*>=<\/m:t>/);
    assert.doesNotMatch(formulas, /可以计算为|Integrate\[Sqrt|Sum\[k/);
    assert.match(formulas, /Plot3D\[x/);
    const retained = await word('source.docx', true);
    assert.match(retained, /可以计算为/);
    assert.match(retained, /Integrate\[Sqrt/);

    await page.getByRole('button', { name: 'Export notebook' }).click();
    await page.getByRole('button', { name: 'Export PDF' }).click();
    await page.locator('body[data-print-requested="true"]').waitFor();
    const printable = page.locator('.export-print-root');
    assert.equal(await printable.locator('img').count(), 2);
    assert.equal(await printable.getByText('a 可以计算为').count(), 0);
    const pdf = await page.pdf({ path: path.join(out, 'formulas.pdf'), preferCSSPageSize: true });
    assert.equal(pdf.subarray(0, 4).toString(), '%PDF');
    await page.evaluate(() => window.dispatchEvent(new Event('afterprint')));
    assert.equal(await printable.count(), 0);
    console.log('PNG clipboard and download, editable Word equations, source option, and PDF print layout passed.');
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error); process.exitCode = 1; });
