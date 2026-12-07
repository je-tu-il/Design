const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const { chromium } = require(
  'C:/Users/JulesR/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright'
);

(async () => {
  const browser = await chromium.launch({
    executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    headless: true,
  });
  try {
    const ctx = await browser.newContext({ viewport: { width: 1300, height: 1050 } });
    const page = await ctx.newPage();
    const exceptions = [];
    page.on('pageerror', error => exceptions.push(error.message));
    await page.goto(pathToFileURL(path.join(__dirname, 'kit', 'GOGOL.html')).href);
    assert.equal(await page.locator('.station').count(), 100);
    await page.locator('#plus').click();
    assert.equal(await page.locator('#digit').textContent(), 'Index 1');
    await page.locator('#ten').click();
    assert.equal(await page.locator('#progress').textContent(), '1 / 100');
    await page.getByRole('button', { name: 'Étage 2', exact: true }).click();
    assert.equal(await page.locator('#digit').textContent(), 'Index 1');
    assert.match(await page.locator('#detail').textContent(), /39,6°/);
    await page.locator('#turns').fill('10^25');
    assert.equal(await page.locator('#progress').textContent(), '25 / 100');
    await page.reload();
    assert.equal(await page.locator('#progress').textContent(), '25 / 100');
    await page.locator('#turns').fill('10^101');
    assert.match(await page.locator('#invalid').textContent(), /valeur entière/);
    await page.locator('#goal').click();
    assert.equal(await page.locator('#progress').textContent(), '100 / 100');
    assert.equal(await page.locator('#fraction').textContent(), '100 %');
    await page.getByRole('button', { name: 'Étage 100', exact: true }).click();
    assert.match(await page.locator('#detail').textContent(), /1 tour/);
    await page.locator('#zero').click();
    assert.equal(await page.locator('#progress').textContent(), '0 / 100');
    await page.screenshot({ path: path.join(__dirname, 'verification_guide.png') });
    await page.setViewportSize({ width: 390, height: 844 });
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(exceptions, []);
    console.log('Guide HTML validé sur ordinateur et en format mobile.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
