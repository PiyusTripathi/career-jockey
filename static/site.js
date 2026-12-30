'use strict';
(() => {
  const $ = (selector, parent = document) => parent.querySelector(selector);
  const $$ = (selector, parent = document) => [...parent.querySelectorAll(selector)];
  const el = (tag, text, type) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (type) node.className = type;
    return node;
  };
  function button(label, handler, className = '') {
    const b = el('button', label, className);
    b.type = 'button';
    b.addEventListener('click', handler);
    return b;
  }
  function icon(name) {
    // Static Lucide paths are bundled alongside this file.
    const node = document.createElementNS('http://www.w3.org/2000/svg','svg');
    Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-linecap':'round','stroke-linejoin':'round','aria-hidden':'true'}).forEach(([key,v])=>node.setAttribute(key,v));
    node.innerHTML = glyphs[name];
    return node;
  }
  $$('i[data-icon]').forEach(i => i.append(icon(i.dataset.icon)));
  const film = $('.students-loop');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let inView = !('IntersectionObserver' in window);
  function syncStory(){
    if(!inView || document.hidden || document.readyState!=='complete'){
      film.pause();
      return;
    }
    if(motion.matches || navigator.connection?.saveData ||
       ['slow-2g','2g','3g'].includes(navigator.connection?.effectiveType)){
      film.pause();
      film.hidden = true;
      return;
    }
    if(!film.src) film.src = film.dataset.src;
    film.muted = true;
    film.play().catch(()=>{film.hidden = true;});
  }
  if(film.canPlayType('video/mp4')){
    film.onplaying = ()=>{film.hidden = false;};
    film.onerror = ()=>{film.hidden = true;};
    motion.addEventListener('change', syncStory);
    document.addEventListener('visibilitychange',syncStory);
    window.addEventListener('load',syncStory,{once:true});
    if('IntersectionObserver' in window){
      new IntersectionObserver(([entry])=>{
        inView=entry.isIntersecting;
        syncStory();
      }).observe(film.parentElement);
    }
    syncStory();
  }
  // Load the interactive field-guide illustrations only when they are needed.
  const sketches = new Map();
  let illustrations;
  function sketch(host, type){
    if(!illustrations){
      illustrations = new Promise(resolve=>{
        const js = document.createElement('script');
        js.src = 'static/guide-figures.js';
        js.onload = ()=>resolve(window.CareerFigures);
        js.onerror = ()=>resolve(null);
        document.head.append(js);
      });
    }
    illustrations.then(figures=>{
      if(!host.isConnected || !figures || sketches.has(host)) return;
      sketches.set(host, figures[type](host, {play:false, intensity:.55}));
    });
  }
  const catalogData = document.getElementById('school-data');
  const schools = catalogData ? JSON.parse(catalogData.textContent) : institutions;

  const all = schools.flatMap(school => school.programmes.map(p => ({...p, school})));
  const streams = [];
  for (const tile of $$('.subjects button')) {
    const name = tile.dataset.stream;
    const count = schools.filter(s => s.programmes.some(p => p.stream === name)).length;
    if (!count) {
      tile.hidden = true;
      continue;
    }
    streams.push(name);
    tile.append(el('small',count + (count === 1 ? ' college' : ' colleges')));
  }
  if (!streams.length) $('#streams').hidden = true;
  const courseNames = [...new Set(all.map(p => p.title))];
  const cities = [...new Set(schools.map(s => s.city))].sort();
  const byId = id => all.find(p => p.id === id);
  const modeName = p => p.mode === 'Regular' ? 'On campus' : 'Online';
  const query = $('#query'), filter = $('#filter-query'), stream = $('#stream'), city = $('#city');
  const finderCity = $('#finder-city'), finderMode = $('#finder-mode');
  const results = $('#results'), more = $('#more'), options = $('#suggestions');
  const panel = $('#panel'), body = $('#panel-body'), contact = $('#contact'), lead = $('#lead');
  const selected = new Map();
  const savedKey = 'career-jockey.saved.v1';
  const bookmarks = new Set();
  let onlySaved = false;
  try {
    const ids = JSON.parse(localStorage.getItem(savedKey) || '[]');
    if(Array.isArray(ids)) schools.forEach(s=>{if(ids.includes(s.id)) bookmarks.add(s.id);});
  } catch { /* Saving still works in memory when storage is unavailable. */ }
  function syncSaved(){
    $$('.saved-total').forEach(n=>{
      n.textContent = bookmarks.size;
      n.hidden = bookmarks.size === 0;
    });
    $('.saved-filter').setAttribute('aria-pressed',String(onlySaved));
  }
  function bookmarkButton(school){
    const control=button('',()=>{
      const removing=bookmarks.has(school.id);
      if(removing)bookmarks.delete(school.id);
      else bookmarks.add(school.id);
      let temporary=false;
      try {localStorage.setItem(savedKey,JSON.stringify([...bookmarks]));}
      catch {temporary=true;}
      notice(removing?'Removed from saved colleges':temporary?'Saved for this visit':'Saved in this browser');
      syncSaved();
      if(onlySaved && removing){
        const index=$$('.bookmark').indexOf(control);
        draw();
        const remaining=$$('.bookmark');
        (remaining[index] || remaining.at(-1) || $('.saved-filter')).focus({preventScroll:true});
      }else update();
    },'bookmark');
    function update(){
      const active=bookmarks.has(school.id);
      control.setAttribute('aria-pressed',String(active));
      control.setAttribute('aria-label','Save '+school.name);
      control.title=active?'Remove from saved colleges':'Save college';
    }
    control.append(icon('Bookmark'));
    update();
    return control;
  }
  const {matches} = Directory;
  const params = new URLSearchParams(location.search);
  const campaign = Object.fromEntries(['utm_source','utm_medium','utm_campaign'].map(k=>[k,(params.get(k)||'').slice(0,120)]));
  let mode = '', limit = 4;
  const menu = $('#menu'), toggle = $('.hamburger');
  function closeDrops() {
    $$('.drop').forEach(b => {b.setAttribute('aria-expanded','false');$('#'+b.getAttribute('aria-controls')).hidden = true;});
  }
  function closeNav() {
    closeDrops();
    if(!menu.classList.contains('open'))return;
    menu.classList.remove('open');
    toggle.setAttribute('aria-expanded','false');
    $('i',toggle).replaceChildren(icon('Menu'));
  }
  $('.find-nav').onclick = () => {
    closeNav();
    query.focus({preventScroll:true});
    $('#finder').scrollIntoView({block:'center',behavior:motion.matches?'instant':'smooth'});
  };
  toggle.onclick = () => {
    if (menu.classList.contains('open')) return closeNav();
    menu.classList.add('open');
    toggle.setAttribute('aria-expanded','true');
    $('i',toggle).replaceChildren(icon('X'));
    hideSuggestions();
  };
  $$('.drop').forEach(b => b.onclick = () => {
    const open = b.getAttribute('aria-expanded') === 'true';
    closeDrops();
    if (!open) {
      b.setAttribute('aria-expanded','true');
      $('#'+b.getAttribute('aria-controls')).hidden = false;
    }
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('.dropdown')) closeDrops();
    if (!e.composedPath().includes(toggle) && (!e.target.closest('.nav') || e.target.closest('nav button:not(.drop)'))) closeNav();
    if (!e.target.closest('#finder')) hideSuggestions();
  });
  document.addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if ($('.drop[aria-expanded=true]')) $('.drop[aria-expanded=true]').focus();
    else if (menu.classList.contains('open')) toggle.focus();
    closeNav();
    hideSuggestions();
  });
  document.addEventListener('focusin',e=>{
    if(!e.target.closest('.nav')) closeNav();
    if(!e.target.closest('#finder')) hideSuggestions();
  });
  streams.forEach(s => stream.add(new Option(s,s)));
  cities.forEach(c => {
    city.add(new Option(c,c));
    finderCity.add(new Option(c,c));
  });
  for (const field of [finderCity, finderMode]) field.onfocus = hideSuggestions;
  // Reflect the exact filters that will be used on submit.
  function updateSearchLabel(){
    const phrase = query.value.trim();
    const cityFilter = finderCity.value, delivery = finderMode.value;
    const isCity = cities.includes(phrase);
    const total = phrase || cityFilter || delivery ? Directory.search(schools, all, {
      phrase: isCity ? '' : phrase,
      city: isCity ? phrase : cityFilter, mode: delivery
    }).length : 0;
    $('#search-label').textContent = total ? 'Show '+total+(total===1?' college':' colleges') : 'Search colleges';
  }
  for(const field of [finderCity, finderMode]) field.addEventListener('change', updateSearchLabel);
  query.addEventListener('input',updateSearchLabel);
  const hasResults = phrase => Directory.search(schools, all, {phrase}).length > 0;
  const popular = ['B.Tech','MBA','MBBS','BCA','MCA','BBA','B.Com','LL.B.'].filter(hasResults);
  for(const quick of $$('.popular button')) quick.hidden=!hasResults(quick.dataset.browse);
  if(!$('.popular button:not([hidden])')) $('.popular').hidden=true;
  const collegeMenu = $('#college-menu');
  collegeMenu.replaceChildren(button('All colleges',()=>browse()));
  for(const place of cities) collegeMenu.append(button('Colleges in '+place,()=>browse('', '', '', false, place)));
  for (const name of popular) $('#course-menu').append(button(name,()=>browse(name)));
  $('#course-menu').append(button('View all courses',()=>info('courses'),'plain-link'));
  function browse(q = '', subject = '', delivery = '', savedView = false, locationFilter = '') {
    onlySaved=savedView;
    mode=delivery;stream.value=subject;city.value=locationFilter;
    filter.value=query.value=q;
    hideSuggestions();
    closeNav();
    if(panel.open) panel.close();
    refresh();
    $('#directory-title').focus({preventScroll:true});
    $('#colleges').scrollIntoView({block:'start',behavior:motion.matches?'instant':'smooth'});
  }
  let active = -1, suggestions = [];
  function positionSuggestions() {
    if (options.hidden) return;
    const box = $('#finder').getBoundingClientRect();
    const viewport = window.visualViewport;
    const top = viewport?.offsetTop || 0;
    const above = box.top - Math.max(top, $('#header').getBoundingClientRect().bottom) - 16;
    const below = top + (viewport?.height || innerHeight) - box.top - 72;
    const up = below < Math.min(260, options.scrollHeight + 2) && above > below;
    options.classList.toggle('above', up);
    options.style.maxHeight = Math.max(64, Math.min(260, up ? above : below)) + 'px';
  }
  (window.visualViewport || window).addEventListener('resize', positionSuggestions);
  function hideSuggestions() {
    active=-1;
    options.hidden=true;
    query.setAttribute('aria-expanded','false');
    query.removeAttribute('aria-activedescendant');
  }
  query.addEventListener('input',()=>{
    hideSuggestions();
    const q=query.value.trim();
    if(!q)return;
    const names = [...new Set([...cities,...popular,...courseNames,...schools.map(s=>s.name)])];
    suggestions=names.filter(name=>matches(name,q)).slice(0,5);
    const matchesQuery = suggestions.length ? 0 : Directory.search(schools,all,{phrase:q,city:finderCity.value,mode:finderMode.value}).length;
    if(matchesQuery) suggestions=[q];
    if(!suggestions.length) return;
    options.replaceChildren();
    suggestions.forEach((label,i)=>{
      const row=el('div',label);
      row.prepend(icon(matchesQuery?'Search':cities.includes(label)?'MapPin':courseNames.includes(label)||popular.includes(label)?'GraduationCap':'Landmark'));
      row.append(el('small',matchesQuery?matchesQuery+(matchesQuery===1?' college':' colleges'):cities.includes(label)?'City':courseNames.includes(label)||popular.includes(label)?'Course':'College'));
      row.id='option-'+i;
      row.setAttribute('role','option');
      row.setAttribute('aria-selected','false');
      row.addEventListener('mousedown',e=>e.preventDefault());
      row.onclick=()=>chooseSuggestion(label);
      options.append(row);
    });
    options.hidden=false;
    options.scrollTop=0;
    positionSuggestions();
    query.setAttribute('aria-expanded','true');
  });
  query.addEventListener('keydown',e=>{
    if(options.hidden || !['ArrowDown','ArrowUp'].includes(e.key))return;
    e.preventDefault();
    const len=suggestions.length;
    active=(active+(e.key==='ArrowDown'?1:active<0?0:-1)+len)%len;
    [...options.children].forEach((row,i)=>row.setAttribute('aria-selected',String(i===active)));
    const row=options.children[active];
    query.setAttribute('aria-activedescendant',row.id);
    row.scrollIntoView({block:'nearest'});
  });
  function chooseSuggestion(value) {
    const isCity = cities.includes(value);
    browse(isCity ? '' : value, '', finderMode.value, false, isCity ? value : finderCity.value);
  }
  $('#finder').onsubmit=e=>{
    e.preventDefault();
    chooseSuggestion(active>=0&&!options.hidden?suggestions[active]:query.value.trim());
  };
  $$('[data-browse]').forEach(b=>b.onclick=()=>b.dataset.browse ? chooseSuggestion(b.dataset.browse) : browse());
  $$('[data-online]').forEach(b=>b.onclick=()=>browse('','','Online'));
  $$('[data-stream]').forEach(b=>b.onclick=()=>browse('',b.dataset.stream));
  $$('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;refresh();});
  $$('[data-saved]').forEach(b=>b.onclick=()=>browse('','','',!onlySaved || b.classList.contains('saved-nav')));
  $('#reset').onclick=()=>browse();
  filter.oninput=()=>{query.value=filter.value;refresh();};
  stream.onchange=city.onchange=()=>refresh();
  more.onclick=()=>{const current=limit;limit+=4;draw();$$('.school h3 button')[current]?.focus({preventScroll:true});};
  function refresh(){
    finderCity.value = city.value;
    finderMode.value = mode;
    updateSearchLabel();
    limit=4;
    draw();
  }
  function campusPhoto(school){
    const frame=el('div',null,'campus-photo');
    frame.append(icon('Landmark'));
    if(school.image){
      const image=el('img');
      image.alt=school.name+' campus';
      image.loading='lazy';
      image.decoding='async';
      image.onerror=()=>image.remove();
      image.src=school.image;
      frame.append(image);
    }
    return frame;
  }
  function showApplied() {
    const bar = $('#applied');
    bar.replaceChildren();
    function add(value, clear) {
      if(!value)return;
      const chip=button(value,()=>{
        clear();
        refresh();
        (bar.querySelector('button') || filter).focus({preventScroll:true});
      });
      chip.setAttribute('aria-label','Remove filter '+value);
      chip.append(icon('X'));
      bar.append(chip);
    }
    add(stream.value,()=>{stream.value='';});
    add(city.value,()=>{city.value='';});
    add(mode && modeName({mode}),()=>{mode='';});
    add(onlySaved && 'Saved only',()=>{onlySaved=false;});
    bar.hidden=!bar.childElementCount;
  }
  const courseChoices = new Map();
  function draw(){
    for(const [host, figure] of sketches){
      figure.destroy(); sketches.delete(host);
    }
    showApplied();
    const q=filter.value.trim();
    syncSaved();
    const pool=onlySaved?schools.filter(s=>bookmarks.has(s.id)):schools;
    const rows=Directory.search(pool,all,{phrase:q,stream:stream.value,city:city.value,mode});
    $$('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(mode===b.dataset.mode)));
    $$('[data-stream]').forEach(b=>b.setAttribute('aria-pressed',String(stream.value===b.dataset.stream)));
    $('#count').textContent=rows.length+(onlySaved?' saved ':' ')+(rows.length===1?'college':'colleges')+(q?' for “'+q+'”':'');
    results.replaceChildren();
    for (const {school,programmes} of rows.slice(0,limit)) {
      const card=el('article',null,'school');
      const left=el('div'), name=el('h3'), place=el('p',school.city,'location');
      name.append(button(school.name,()=>details(school,programmes)));
      place.prepend(icon('MapPin'));left.append(name,place);
      const middle=el('div',null,'programmes');
      const chosen=selected.get(school.id) || courseChoices.get(school.id);
      const focus=programmes.find(p=>p.id===chosen?.id)||programmes[0];
      const picker=el('div',null,'picker');
      if(programmes.length>1){
        const label=el('label',null,'select'), select=el('select');
        select.setAttribute('aria-label','Choose course at '+school.name);
        for(const p of programmes) select.add(new Option(p.title+(programmes.some(c=>c!==p&&p.title===c.title)?' / '+modeName(p):''),p.id));
        select.value=focus.id;
        select.onchange=()=>{
          const next=byId(select.value);
          courseChoices.set(school.id,next);
          if(selected.has(school.id)) selected.set(school.id,next);
          const index=[...results.children].indexOf(card);
          draw();
          updateTray();
          $('.picker select',results.children[index]).focus({preventScroll:true});
        };
        label.append(select,icon('ChevronDown'));
        picker.append(label);
      } else picker.append(button(focus.title,()=>details(school,[focus]),'degree'));
      middle.append(picker);
      const meta=el('div',null,'programme-meta');
      if(focus.duration)meta.append(el('span',focus.duration));
      const view=button('Details',()=>details(school,[focus,...programmes.filter(p=>p!==focus)]),'view-course');
      view.setAttribute('aria-label','Course details for '+school.name);
      view.append(icon('ChevronRight'));
      meta.append(view);
      middle.append(meta);
      if(focus.fees)middle.append(el('p',focus.fees,'fee'));
      const reference=source(focus);
      const domain=new URL(focus.source).hostname.replace(/^www[.]/,'');
      reference.replaceChildren(el('span',domain,'domain'));
      reference.setAttribute('aria-label','Check '+focus.title+' at '+reference.textContent+' via Career Jockey enquiry form');
      reference.append(icon('ArrowUpRight'));
      const actions=el('div',null,'actions'), label=el('label','Compare'), check=el('input');
      check.type='checkbox';check.checked=selected.has(school.id);
      if(check.checked && chosen.id!==focus.id){
        label.textContent='Comparing '+chosen.title;
      }
      check.setAttribute('aria-label','Compare '+school.name);
      check.onchange=()=>{
        if(!check.checked){selected.delete(school.id);label.lastChild.textContent='Compare';}
        else if(selected.size<3)selected.set(school.id,focus);
        else {check.checked=false;notice('Select up to three colleges. Remove one to add another.');}
        updateTray();
      };
      label.prepend(check);
      actions.append(label,button('Enquire now',()=>request('Enquiry',focus),'outline'));
      const photo=button('',()=>details(school,programmes),'photo-link');
      photo.setAttribute('aria-label','View '+school.name);
      photo.append(campusPhoto(school),el('span',modeName(focus),'delivery'));
      const cover=el('div',null,'cover');
      cover.append(photo,bookmarkButton(school));
      card.append(cover,left,middle,reference,actions);
      results.append(card);
    }
    more.hidden=rows.length<=limit;
    if(!rows.length) {
      const blank=el('div',null,'empty');
      if(!motion.matches){
        const art=el('div',null,'search-art');
        art.setAttribute('aria-hidden','true');
        blank.append(art);
        sketch(art, onlySaved ? 'stack' : 'loupe');
      }
      if(onlySaved && !bookmarks.size){
        blank.append(el('h3','No saved colleges yet'),el('p','Tap the bookmark on a college photo to save it here.'),button('Explore colleges',()=>browse(),'outline'));
      }else blank.append(el('h3','No colleges match these filters'),el('p','Try a broader search or ask a counsellor about the programme you want.'),button('Clear filters',()=>browse(),'outline'),button('Ask a counsellor',()=>request('Counselling'),'primary'));
      results.append(blank);
    }
  }
  let noticeTimer;
  function notice(text){
    const n=$('#notice'); n.textContent=text; n.hidden=false;
    clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>{n.hidden=true;},4000);
  }
  function show(title,wide=false) {
    body.replaceChildren();
    panel.classList.toggle('compare',wide);
    $('#panel-title').textContent=title;
    if(!panel.open)panel.showModal();
    panel.scrollTop=0;
  }
  function source(p) {
    const trigger=button('University website',()=>request('Enquiry',p,[],true),'source');
    trigger.setAttribute('aria-haspopup','dialog');
    return trigger;
  }
  function details(school,programmes){
    show(school.name);
    body.append(campusPhoto(school));
    body.append(el('p',school.city),el('p','Check the latest fees and entry requirements with the institution.'));
    for(const p of programmes) {
      const row=el('div',null,'course-row');
      row.append(el('h3',p.title),el('p',[p.stream,modeName(p),p.duration].filter(Boolean).join(' / ')),el('p',p.about),source(p),button('Enquire now',()=>request('Enquiry',p)));
      const actions=$('button.source',row);
      actions.nextElementSibling.classList.add('outline');
      if(p.fees)actions.before(el('p','Fees: '+p.fees));
      if(p.eligibility)actions.before(el('p','Eligibility: '+p.eligibility));
      if(p.brochure)row.append(button('Get brochure',()=>request('Enquiry',p,[],false,true),'outline'));
      body.append(row);
    }
  }
  function updateTray(){
    const bar=$('#tray'), list=$('#selections');
    bar.hidden=!selected.size;
    list.replaceChildren();
    for(const p of selected.values()){
      const remove=button(p.school.name,()=>{selected.delete(p.school.id);draw();updateTray();});
      remove.setAttribute('aria-label','Remove '+p.school.name);
      remove.append(icon('X'));list.append(remove);
    }
    $('#compare').textContent='Compare ('+selected.size+')';
    $('#compare').disabled=selected.size<2;
    if(selected.size===1)$('#compare').textContent='Select one more';
  }
  $('#clear-all').onclick=()=>{selected.clear();updateTray();draw();};
  $('#compare').onclick=compare;
  function compare(){
    if(selected.size<2)return;
    show('Compare colleges',true);
    const picks=[...selected.values()], scroll=el('div',null,'comparison'), table=el('table');
    const fields=[
      ['College',p=>p.school.name],['City',p=>p.school.city],
      ['Course',p=>{
        const group=all.filter(c=>c.school===p.school);
        if(group.length===1)return p.title;
        const label=el('label',null,'select'), select=el('select');
        select.setAttribute('aria-label','Course at '+p.school.name);
        for(const c of group)select.add(new Option(c.title+(group.some(g=>g!==c&&g.title===c.title)?' / '+modeName(c):''),c.id));
        select.value=p.id;
        select.onchange=()=>{
          const x=scroll.scrollLeft, y=panel.scrollTop, idx=picks.indexOf(p);
          const next=byId(select.value);
          selected.set(p.school.id,next);
          courseChoices.set(p.school.id,next);
          draw();compare();
          $('.comparison').scrollLeft=x;
          panel.scrollTop=y;
          $('select',$('.comparison tr:nth-child(3)').children[idx+1]).focus({preventScroll:true});
        };
        label.append(select,icon('ChevronDown'));
        return label;
      }],['Mode',modeName],['Duration',p=>p.duration||'See university website'],['Fees',p=>p.fees||'Check with university'],['Eligibility',p=>p.eligibility||'Check with university'],['Website',p=>source(p)]
    ];
    fields.forEach(([field,get],i)=>{
      const tr=el('tr'), head=el('th',field);head.scope='row';tr.append(head);
      for(const item of picks){const td=el(i?'td':'th');td.append(get(item));tr.append(td);}
      table.append(tr);
    });
    table.style.setProperty('--college-count', picks.length);
    scroll.append(table);
    scroll.setAttribute('tabindex','0');
    scroll.setAttribute('role','region');
    scroll.setAttribute('aria-label','Side by side college comparison');
    body.append(scroll,button('Discuss my shortlist',()=>request('Counselling',null,picks),'primary'));
  }
  const office = $('#office-address').textContent;
  const whatsapp = $('#quick-whatsapp');
  const mobile = footerDetails.whatsapp.replace(/[\s()-]/g,'').replace(/^\+?91(?=\d{10}$)/,'');
  if(/^[6-9]\d{9}$/.test(mobile)){
    const message = 'Hi Career Jockey! I would like help choosing a college and course.';
    whatsapp.href = 'https://wa.me/91'+mobile+'?text='+encodeURIComponent(message);
    whatsapp.hidden = false;
  }
  const destination = encodeURIComponent(office + ', India');
  $('#office-map').href = 'https://www.google.com/maps/dir/?api=1&destination=' + destination;
  $('#footer-year').textContent = new Date().getFullYear();
  $$('[data-profile]').forEach(link=>{
    const url=footerDetails[link.dataset.profile];
    if(!url || !/^https:\/\//i.test(url)){
      link.setAttribute('aria-disabled','true');
      link.title=(link.getAttribute('aria-label')||'Portfolio')+' link coming soon';
      return;
    }
    link.href=url;
    link.target='_blank';
    link.rel='noopener noreferrer';
  });
  for(const [field,scheme] of [['phone','tel:'],['email','mailto:']]){
    const value=footerDetails[field];
    if(!value)continue;
    const link=field==='phone' ? $('#office-phone') : $('#office-email');
    link.textContent=value;
    link.href=scheme+value;
    link.hidden=false;
  }
  function aboutOffice(){
    const founder=footerDetails.founder;
    if(founder.name)body.append(el('h3','Our founder'));
    const bio=el('div',null,'founder-bio');
    if(founder.name){
      if(founder.photo){
        const portrait=el('img');
        portrait.src=founder.photo;
        portrait.alt=founder.name;
        portrait.onerror=()=>portrait.remove();
        bio.append(portrait);
      }
      const summary=el('div');
      summary.append(el('strong',founder.name),el('p',founder.bio));
      bio.append(summary);
      body.append(bio);
    }
    body.append(el('h3','Visit our office'),el('p',office));
    const map=el('iframe',null,'office-frame');
    map.title='Career Jockey office in Dehradun on Google Maps';
    map.loading='lazy';
    map.referrerPolicy='no-referrer-when-downgrade';
    map.src='https://maps.google.com/maps?q='+destination+'&z=16&output=embed';
    const directions=$('#office-map').cloneNode(true);
    directions.removeAttribute('id');
    directions.className='plain-link';
    body.append(map,directions);
  }
  function info(key){
    closeNav();
    if(key==='courses'){
      show('Explore courses');
      const choices=el('div',null,'course-choices');
      for(const name of courseNames)choices.append(button(name,()=>browse(name),'outline'));
      body.append(choices);return;
    }
    const pages={
      scholarships:['Scholarship guidance','Scholarship rules vary by college and course. Tell us what you want to study and where. A counsellor can help you check the eligibility criteria, documents and deadlines.','The institution decides eligibility and awards.'],
      about:['About Career Jockey','We provide college admission counselling from Dehradun. We help students and families compare on-campus and online programmes, understand entry requirements and plan applications.'],
      privacy:['Privacy Policy','Career Jockey uses the contact details, course preferences, shortlist and message you submit to respond to your enquiry. We also record the campaign source where available.','To request a correction or deletion, contact the team at 13-B Dharampur Chowk, Dehradun. Please keep identity documents and financial information out of the form.'],
      terms:['Terms & Conditions','The directory links to publicly available university information. A listing does not indicate a partnership or guarantee admission. Please verify fees, eligibility and dates with the university.','An enquiry requests guidance from Career Jockey. It does not constitute an application to a university.']
    };
    const [title,...paragraphs]=pages[key];show(title);
    paragraphs.forEach(copy=>body.append(el('p',copy)));
    if(key==='about')aboutOffice();
    if(key==='about'||key==='scholarships')body.append(button('Request free counselling',()=>request(key==='scholarships'?'Scholarship':'Counselling'),'primary'));
  }
  $$('[data-info]').forEach(b=>b.onclick=()=>info(b.dataset.info));
  $$('[data-request]').forEach(b=>b.onclick=()=>request(b.dataset.request));
  $$('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close());
  $$('dialog').forEach(d=>d.addEventListener('click',e=>{if(e.target===d&&!sending)d.close();}));
  let context, ticket, sending=false, generation=0, widget, loadingCaptcha;
  const error=$('#form-error'), send=$('button[type=submit]',lead);
  function loadCaptcha(){
    if(!loadingCaptcha)loadingCaptcha=new Promise((resolve,reject)=>{
      const script=el('script');
      script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.onload=resolve;script.onerror=()=>{loadingCaptcha=null;reject(Error('Could not load verification.'));};
      document.head.append(script);
    });
    return loadingCaptcha;
  }
  const direct=$('.direct-contact'), chat=$('.chat-now'), call=$('.call-now');
  if(!whatsapp.hidden)chat.href=whatsapp.href;
  else chat.hidden=true;
  if(footerDetails.phone)call.href=$('#office-phone').href;
  else call.hidden=true;
  direct.hidden=chat.hidden && call.hidden;
  let demoMode=false;
  let destinationCourse=null;
  async function request(kind,course=null,picks=[],visit=false,brochure=false){
    if(sending)return;
    closeNav();
    if(panel.open)panel.close();
    const current=++generation;
    destinationCourse=visit ? course : null;
    const slot=lead.elements.slot;
    slot.replaceChildren(new Option('Request a callback instead',''));
    $('#slot-label').hidden=true;
    const download=$('#download-pdf');
    download.hidden=true;
    download.removeAttribute('href');
    demoMode=false;
    $('#saved p').textContent='Your request has been saved. Keep your reference number for follow-up.';
    send.textContent=visit?'Submit & continue':brochure?'Submit for brochure':'Request a call';
    slot.onchange=()=>{if(!visit&&!brochure)send.textContent=slot.value?'Book counselling':'Request a call';};
    direct.hidden=chat.hidden && call.hidden;

    const topic=course ? course.title+' at '+course.school.name :
      picks.length ? picks.map(p=>p.school.name).join(', ') : kind==='Scholarship'?'scholarships':'choosing a college';
    if(!chat.hidden){
      const link=new URL(whatsapp.href);
      link.searchParams.set('text','Hi Career Jockey! Could you help me with '+topic+'?');
      chat.href=link.href;
    }
    function preview(){
      demoMode=true;
      lead.hidden=false;
      send.disabled=false;
      send.textContent=visit?'Preview & continue':'Test enquiry';
      field.closest('label').hidden=false;
      $('#context').textContent='Demo only. Use sample details. Nothing is sent or saved.'+
        (visit?' Continue to '+new URL(course.source).hostname+' after validation.':'');
    }
    function unavailable(){
      direct.hidden=chat.hidden && call.hidden;
      lead.hidden=false;
      send.disabled=true;
      $('#context').textContent='Online enquiries are temporarily unavailable.';
      error.textContent='Please reopen the form to retry or contact our team directly.';
    }
    if(visit)direct.hidden=true;
    contact.showModal();
    $('#saved').hidden=true;lead.hidden=false;lead.reset();
    $('#form-title').textContent=course?'Enquire about '+course.school.name:
      kind==='Scholarship'?'Scholarship guidance':kind==='Enquiry'?'Contact Career Jockey':'Free admission counselling';

    $('.add-question').open=false;
    const field=lead.elements.course;
    field.closest('label').hidden=visit||brochure;
    field.replaceChildren(new Option('Choose a course',''));
    const choices=course ? [...new Set(course.school.programmes.map(p=>p.title))] : courseNames;
    for(const c of ((visit||brochure)?[course.title]:[...choices,'Other / undecided']))field.add(new Option(c,c));
    if(visit||brochure)field.options[0].disabled=true;
    field.value=course?.title||picks[0]?.title||'';
    context={kind,brochure,programme:course?.id||'',shortlist:picks.map(p=>p.id),...campaign};
    contact.scrollTop=0;
    lead.hidden=true;
    $('#context').textContent='Checking callback availability…';
    ticket='';send.disabled=true;error.textContent='';
    if(widget!==undefined){window.turnstile.remove(widget);widget=undefined;}
    $('#challenge').replaceChildren();
    if(location.protocol==='file:'){
      preview();
      return;
    }
    try{
      const response=await fetch('/api/enquiries/',{cache:'no-store',signal:AbortSignal.timeout(10000)});
      if(current!==generation||!contact.open)return;
      if(response.status===404 && ['localhost','127.0.0.1','[::1]'].includes(location.hostname)){
        preview();return;
      }
      if(!response.ok)throw Error();
      const config=await response.json();
      if(current!==generation||!contact.open)return;
      if(config.preview){preview();return;}
      lead.hidden=false;
      $('#context').textContent=picks.length?'Your shortlist: '+picks.map(p=>p.school.name).join(', '):'Message us directly or leave your details for a free callback.';

      if(visit){
        $('#form-title').textContent='Continue to '+course.school.name;
        $('#context').textContent='Submit your '+course.title+' enquiry to Career Jockey first. Then we’ll open '+new URL(course.source).hostname+'. This won’t submit a college application.';
      }
      if(brochure)$('#context').textContent='Submit your enquiry to download the '+course.title+' brochure.';
      if(config.slots?.length && !visit && !brochure){
        for(const item of config.slots)slot.add(new Option(item.label,item.id));
        $('#slot-label').hidden=false;
      }
      if(!config.csrf)throw Error();
      ticket=config.csrf;
      if(config.siteKey){
        await loadCaptcha();
        if(current!==generation||!contact.open)return;
        widget=window.turnstile.render('#challenge',{sitekey:config.siteKey,size:'flexible',action:'enquiry'});
      }
      send.disabled=false;
    }catch{if(current===generation)unavailable();}
  }
  contact.oncancel=e=>{if(sending)e.preventDefault();};
  lead.onsubmit=async e=>{
    e.preventDefault();
    if(sending||send.disabled||(!demoMode&&!ticket))return;
    if(!lead.reportValidity())return;
    error.textContent='';
    const data=Object.fromEntries(new FormData(lead));
    data.phone=data.phone.replace(/[\s().-]/g,'').replace(/^(?:\+?91|0)(?=\d{10}$)/,'');
    if(!/^[6-9]\d{9}$/.test(data.phone)){
      error.textContent='Enter a valid 10-digit Indian mobile number.';lead.elements.phone.focus();return;
    }
    if(data.name.trim().length<2 || data.city.trim().length<2){
      const field=data.name.trim().length<2?'name':'city';
      error.textContent='Please enter a valid '+field+'.';
      lead.elements[field].focus();return;
    }
    if(!/^[^@\s]+@[^@.\s]+(?:\.[^@.\s]+)+$/.test(data.email.trim())){
      error.textContent='Please enter a valid email address.';
      lead.elements.email.focus();return;
    }
    if(demoMode){
      lead.reset();
      if(destinationCourse){
        contact.close();
        window.location.assign(destinationCourse.source);
        return;
      }
      lead.hidden=true;direct.hidden=true;$('#saved').hidden=false;
      $('#form-title').textContent='Preview complete';
      $('#context').textContent='The form passed validation.';
      $('#saved p').textContent='No enquiry was sent or saved in demo mode.';
      $('#saved button').focus();
      return;
    }
    const original=byId(context.programme);
    const chosen=original?.title===data.course ? original :
      all.find(p=>p.school===original?.school && p.title===data.course);
    const target=destinationCourse;
    const payload={...context,...data,programme:target?.id||chosen?.id||context.programme};
    const buttonText=send.textContent;
    sending=true;send.disabled=true;$('.close',contact).disabled=true;send.textContent='Sending…';error.textContent='';
    try{
      const r=await fetch('/api/enquiries/',{method:'POST',body:JSON.stringify(payload),
        headers:{'Content-Type':'application/json','X-CSRFToken':ticket},signal:AbortSignal.timeout(20000)});
      if(r.status===403){
        error.textContent='Verification expired. Reopen the form and try again.';
        ticket='';
        return;
      }
      const result=await r.json();
      if(r.status!==201||!result.reference){
        error.textContent=result.error||'Please check the details and try again.';
        if(widget!==undefined)window.turnstile.reset(widget);return;
      }
      lead.reset();lead.hidden=true;direct.hidden=true;$('#saved').hidden=false;
      $('#form-title').textContent='Enquiry received';
      $('#context').textContent='Reference '+result.reference+(result.appointment?' / Booked for '+result.appointment:'');
      $('#saved p').textContent=result.brochure?'Download your brochure within 15 minutes.':
        result.appointment?'Your appointment is confirmed. Keep your reference number.':'Your request has been saved. Keep your reference number for follow-up.';
      if(result.brochure){
        const pdf=$('#download-pdf');
        pdf.href=result.brochure;pdf.hidden=false;
      }
      if(target){
        contact.close();
        window.location.assign(target.source);
        return;
      }
      $('#saved button').focus();
    }catch{
      error.textContent='Submission could not be confirmed. Please try again later.';
      if(widget!==undefined)window.turnstile.reset(widget);
    }finally{sending=false;send.disabled=!ticket;$('.close',contact).disabled=false;send.textContent=buttonText;}
  };
  draw();
})();
