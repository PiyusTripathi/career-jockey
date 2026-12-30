const {test} = require('node:test');
const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const read = file => fs.readFileSync(file,'utf8');
const html = read('index.html');
const {Directory, institutions, glyphs} = vm.runInNewContext(
  ['static/catalogue.js','static/icons.js','static/directory.js'].map(read).join('\n')+
  '\n;({Directory, institutions, glyphs})'
);
const all = institutions.flatMap(school=>school.programmes.map(p=>({...p,school})));
const search = (phrase='', options={})=>Directory.search(institutions,all,{phrase,...options});

test('Popular queries, cities, degree titles and stream links have results', () => {
  for(const [,phrase] of html.matchAll(/data-browse="([^"]*)"/g))assert.ok(search(phrase).length,phrase);
  for(const [,stream] of html.matchAll(/data-stream="([^"]*)"/g))assert.ok(search('',{stream}).length,stream);
  for(const item of all) assert.ok(search(item.title).some(r=>r.programmes.includes(item)),item.title);
});

test('Search handles punctuation, partial names, alternative names and combined terms', () => {
  assert.equal(search('btech').length, search('B.Tech').length);
  assert.equal(search('MBA dehradun').length, 2);
  assert.equal(search('Bangalore')[0].school.city,'Bengaluru');
  assert.equal(search('something absent').length,0);
  assert.equal(search('GEU BCA')[0].programmes[0].title, 'BCA');
  assert.equal(search('LL.B.').length,2);
  assert.equal(search('MBA',{city:'Jaipur',mode:'Regular'}).length,0);
  assert.equal(search('MBA',{city:'Jaipur',mode:'Online'})[0].school.id,'muj');
  assert.equal(search('MBA',{stream:'Medical'}).length,0);
  assert.equal(search('',{mode:'Online'}).length,2);
  assert.equal(search('').length,institutions.length);
});

test('Controls, local assets, icons and anchor targets are connected', () => {
  const ids = Array.from(html.matchAll(/\bid="([^"]+)"/g), m=>m[1]);
  assert.equal(ids.length, new Set(ids).size);
  for(const [,id] of html.matchAll(/(?:aria-controls="|aria-labelledby="|href="#)([^"]+)"/g)) assert.ok(ids.includes(id),id);
  for(const [,id] of read('static/site.js').matchAll(/\$\('#([\w-]+)'/g)) assert.ok(ids.includes(id),id);
  for(const [,icon] of html.matchAll(/data-icon="(\w+)"/g))assert.ok(glyphs[icon],icon);
  for(const [,src] of html.matchAll(/(?:href|src)="(static\/[^"]+)"/g))assert.ok(fs.existsSync(src),src);
  assert.equal(read('static/logo-for-site.png'),read('logo-for-site.png'));
  assert.equal(read('static/favicon.png'),read('favicon.png'));
});

test('The student guide uses bundled fonts, illustrations and video in the file preview', () => {
  const css = read('static/site.css');
  for (const [,image] of css.matchAll(/url\("([^"]+)"\)/g)) {
    assert.ok(fs.existsSync('static/'+image),image);
  }
  for (const [,sources] of html.matchAll(/(?:srcset|poster)="(static\/[^"]+)"/g)) {
    for (const candidate of sources.split(',')) {
      const [src] = candidate.trim().split(/\s+/);
      assert.ok(fs.existsSync(src),src);
    }
  }
  assert.ok(fs.existsSync('static/guide-figures.js'));
  assert.match(html, /id="finder-city"/);
  assert.match(html, /id="finder-mode"/);
  assert.match(html, /id="search-label"/);
  assert.doesNotMatch(html, /fonts\.googleapis\.com/);
});
