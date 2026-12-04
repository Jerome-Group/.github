const { chromium } = require('playwright');
const { resolve } = require('node:path');
const { pathToFileURL } = require('node:url');

async function main() {
  const files = process.argv.slice(2);
  if (!files.length) throw new Error('Pass at least one generated activity SVG');
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  try {
    const page = await browser.newPage();
    for (const file of files) {
      await page.goto(pathToFileURL(resolve(file)).href);
      await page.evaluate(() => document.fonts.ready);
      const result = await page.evaluate(() => {
        const svg = document.querySelector('svg');
        const width = svg.viewBox.baseVal.width;
        const height = svg.viewBox.baseVal.height;
        const runs = Array.from(svg.querySelectorAll('text'), node => {
          const box = node.getBBox();
          return { text: node.textContent, x: box.x, y: box.y, width: box.width, height: box.height };
        });
        return { width, height, runs };
      });
      if (!result.runs.length) throw new Error(`${file} contains no measurable text`);
      const failures = result.runs.filter(run =>
        run.x < 20 || run.x + run.width > result.width - 20 ||
        run.y < 0 || run.y + run.height > result.height
      );
      console.log(JSON.stringify({ file, ...result, failures }));
      if (failures.length) throw new Error(`${file} has text outside its layout bounds`);
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
