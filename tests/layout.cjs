/* Static layout regression test. Run from the project root with Playwright installed. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');

async function layout(browser){
  const page = await browser.newPage({reducedMotion:'reduce'});
  try {
    const errors = [];
    page.on('pageerror', e=>errors.push(String(e)));
    // Serve the built page and its bundled assets in memory, without a server.
    const origin = 'https://preview.invalid';
    await page.route('**/*', route=>{
      const url = new URL(route.request().url());
      if(url.origin!==origin)return route.abort();
      if(url.pathname==='/')return route.fulfill({path:'index.html'});
      if(url.pathname.startsWith('/static/'))return route.fulfill({path:url.pathname.slice(1)});
      return route.abort();
    });
    await page.goto(origin);
    await page.locator('.school').first().waitFor({timeout:5000});
    await page.evaluate(async()=>{
      await document.fonts.ready;
      const photo = document.querySelector('.scene img');
      photo.loading = 'eager';
      await photo.decode();
    });
    fs.mkdirSync('.build',{recursive:true});
    for (const width of [1440,1366,1161,1024,820,768,741,430,390,375,360,320]) {
      await page.setViewportSize({width,height:width>740?940:844});
      const problems = await page.evaluate(async()=>{
        const failures = [];
        await document.querySelector('.hero-intro img').decode();
        if(document.body.scrollWidth>innerWidth)failures.push('horizontal scrolling');
        for(const node of document.querySelectorAll('.nav, .hero-intro, .hero-actions, .subjects button, h1, .actions, .filters')) {
          if(node.scrollWidth>node.clientWidth+1)failures.push(node.className || node.id);
        }
        const title = document.querySelector('.hero-intro h1');
        if(title.offsetHeight>parseFloat(getComputedStyle(title).lineHeight)+1)failures.push('hero heading wrapped');
        if(![...document.fonts].some(face=>face.family==='Inter' && face.status==='loaded'))failures.push('missing headline font');
        const subjects = document.querySelectorAll('.subjects button');
        if(subjects.length!==6 || [...subjects].some(s=>getComputedStyle(s,'::before').backgroundImage==='none')){
          failures.push('missing stream illustrations');
        }
        const hero = getComputedStyle(document.querySelector('.hero-intro'));
        const cta = getComputedStyle(document.querySelector('.hero-actions .primary'));
        const accent = getComputedStyle(title.lastElementChild).color;
        if(accent!==cta.backgroundColor || cta.color!==hero.backgroundColor || accent===hero.backgroundColor){
          failures.push('hero accent and button colours');
        }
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
    await page.close();
  }
}

module.exports = layout;
if(require.main===module){
  chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,chromiumSandbox:true,args:['--disable-gpu']})
    .then(browser=>layout(browser).finally(()=>browser.close()))
    .catch(err=>{console.error(err);process.exitCode=1;});
}
