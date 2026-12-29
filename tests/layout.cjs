/* Static layout regression test. Run from the project root with Playwright installed. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const fs = require('node:fs');

async function layout(){
  const browser = await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,chromiumSandbox:true});
  try {
    const errors = [];
    const page = await browser.newPage();
    page.on('pageerror', e=>errors.push(String(e)));
    await page.route('https://**/*', r=>r.abort());
    await page.goto(pathToFileURL(path.resolve('index.html')).href);
    await page.locator('.school').first().waitFor({timeout:5000});
    fs.mkdirSync('.build',{recursive:true});
    for (const width of [1440,1366,1161,1024,820,768,741,430,390,375,360,320]) {
      await page.setViewportSize({width,height:width>740?940:844});
      const problems = await page.evaluate(()=>{
        const failures = [];
        if(document.body.scrollWidth>innerWidth)failures.push('horizontal scrolling');
        for(const node of document.querySelectorAll('.nav, .intro, .subjects button, h1, .actions, .filters')) {
          if(node.scrollWidth>node.clientWidth+1)failures.push(node.className || node.id);
        }
        if(document.querySelectorAll('.subjects svg').length!==6)failures.push('missing icons');
        if(!document.querySelector('.scene img').naturalWidth)failures.push('missing photograph');
        return failures;
      });
      if([1440,768,390,320].includes(width)){
        await page.screenshot({path:'.build/home-'+width+'.png',fullPage:true});
      }
      if(problems.length) errors.push({width,problems});
    }
    assert.deepEqual(errors,[]);
    console.log('12 layout sizes passed');
  } finally {
    await browser.close();
  }
}

layout().catch(err=>{console.error(err);process.exitCode=1;});
