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
  function syncStory(){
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
    syncStory();
  }
  const streams = $$('.subjects button').map(b => b.dataset.stream);
  const all = institutions.flatMap(school => school.programmes.map(p => ({...p, school})));
  const courseNames = [...new Set(all.map(p => p.title))];
  const cities = [...new Set(institutions.map(s => s.city))].sort();
  const byId = id => all.find(p => p.id === id);
  const modeName = p => p.mode === 'Regular' ? 'On campus' : 'Online';
  const query = $('#query'), filter = $('#filter-query'), stream = $('#stream'), city = $('#city');
  const results = $('#results'), more = $('#more'), options = $('#suggestions');
  const panel = $('#panel'), body = $('#panel-body'), contact = $('#contact'), lead = $('#lead');
  const selected = new Map();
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
  cities.forEach(c => city.add(new Option(c,c)));
  const popular = ['B.Tech','MBA','MBBS','BCA','MCA','BBA','B.Com','LL.B.'];
  for (const name of popular) $('#course-menu').append(button(name,()=>browse(name)));
  $('#course-menu').append(button('View all courses',()=>info('courses'),'plain-link'));
  function browse(q = '', subject = '', delivery = '') {
    mode=delivery;stream.value=subject;city.value='';
    filter.value=query.value=q;
    hideSuggestions();
    closeNav();
    if(panel.open) panel.close();
    refresh();
    $('#directory-title').focus({preventScroll:true});
    $('#colleges').scrollIntoView({block:'start'});
  }
  let active = -1, suggestions = [];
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
    const names = [...new Set([...cities,...popular,...courseNames,...institutions.map(s=>s.name)])];
    suggestions=names.filter(name=>matches(name,q)).slice(0,5);
    if(!suggestions.length) return;
    options.replaceChildren();
    suggestions.forEach((label,i)=>{
      const row=el('div',label);
      row.prepend(icon(cities.includes(label)?'MapPin':courseNames.includes(label)||popular.includes(label)?'GraduationCap':'Landmark'));
      row.id='option-'+i;
      row.setAttribute('role','option');
      row.setAttribute('aria-selected','false');
      row.addEventListener('mousedown',e=>e.preventDefault());
      row.onclick=()=>browse(label);
      options.append(row);
    });
    options.hidden=false;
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
  $('#finder').onsubmit=e=>{
    e.preventDefault();
    browse(active>=0&&!options.hidden?suggestions[active]:query.value.trim());
  };
  $$('[data-browse]').forEach(b=>b.onclick=()=>browse(b.dataset.browse));
  $$('[data-online]').forEach(b=>b.onclick=()=>browse('','','Online'));
  $$('[data-stream]').forEach(b=>b.onclick=()=>browse('',b.dataset.stream));
  $$('[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;refresh();});
  $('#reset').onclick=()=>browse();
  filter.oninput=()=>{query.value=filter.value;refresh();};
  stream.onchange=city.onchange=()=>refresh();
  more.onclick=()=>{const current=limit;limit+=4;draw();$$('.school h3 button')[current]?.focus({preventScroll:true});};
  function refresh(){limit=4;draw();}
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
  function draw(){
    const q=filter.value.trim();
    const rows=Directory.search(institutions,all,{phrase:q,stream:stream.value,city:city.value,mode});
    $$('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(mode===b.dataset.mode)));
    $$('[data-stream]').forEach(b=>b.setAttribute('aria-pressed',String(stream.value===b.dataset.stream)));
    $('#count').textContent=rows.length+' '+(rows.length===1?'institution':'institutions')+(q?' for “'+q+'”':'');
    results.replaceChildren();
    for (const {school,programmes} of rows.slice(0,limit)) {
      const card=el('article',null,'school');
      const left=el('div'), name=el('h3'), place=el('p',school.city,'location');
      name.append(button(school.name,()=>details(school,programmes)));
      place.prepend(icon('MapPin'));left.append(name,place);
      const middle=el('div',null,'programmes');
      const chosen=selected.get(school.id);
      const focus=programmes.find(p=>p.id===chosen?.id)||programmes[0];
      middle.append(button(focus.title,()=>details(school,[focus]),'degree'));
      const extra=programmes.length-1;
      const meta=el('p',modeName(focus));
      if(extra)meta.append(' · ',button('+'+extra+' more',()=>details(school,programmes)));
      else if(focus.duration)meta.append(' · '+focus.duration);
      middle.append(meta);
      const actions=el('div',null,'actions'), label=el('label','Compare'), check=el('input');
      check.type='checkbox';check.checked=selected.has(school.id);
      check.setAttribute('aria-label','Compare '+school.name);
      check.onchange=()=>{
        if(!check.checked)selected.delete(school.id);
        else if(selected.size<3)selected.set(school.id,focus);
        else {check.checked=false;notice('Select up to three colleges. Remove one to add another.');}
        updateTray();
      };
      label.prepend(check);
      actions.append(label,button('Enquire now',()=>request('Enquiry',focus),'outline'));
      const photo=button('',()=>details(school,programmes),'photo-link');
      photo.setAttribute('aria-label','View '+school.name);
      photo.append(campusPhoto(school),icon('ArrowUpRight'));
      card.append(photo,left,middle,actions);
      results.append(card);
    }
    more.hidden=rows.length<=limit;
    if(!rows.length) {
      const blank=el('div',null,'empty');
      blank.append(el('h3','No colleges match these filters'),el('p','Try a broader search or ask a counsellor about the programme you want.'),button('Clear filters',()=>browse(),'outline'));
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
    const a=el('a','University website','source');
    a.href=p.source;a.target='_blank';a.rel='noopener noreferrer';
    return a;
  }
  function details(school,programmes){
    show(school.name);
    body.append(campusPhoto(school));
    body.append(el('p',school.city+' · Fees and entry requirements are available from the institution.'));
    for(const p of programmes) {
      const row=el('div',null,'course-row');
      row.append(el('h3',p.title),el('p',[p.stream,modeName(p),p.duration].filter(Boolean).join(' · ')),el('p',p.about),source(p),button('Enquire now',()=>request('Enquiry',p)));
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
        for(const c of group)select.add(new Option(c.title,c.id));
        select.value=p.id;
        select.onchange=()=>{selected.set(p.school.id,byId(select.value));draw();compare();};
        label.append(select,icon('ChevronDown'));return label;
      }],['Mode',modeName],['Duration',p=>p.duration||'See university website'],['Fees & eligibility',p=>source(p)]
    ];
    fields.forEach(([field,get],i)=>{
      const tr=el('tr'), head=el('th',field);head.scope='row';tr.append(head);
      for(const item of picks){const td=el(i?'td':'th');td.append(get(item));tr.append(td);}
      table.append(tr);
    });
    scroll.append(table);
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
    body.append(el('h3','Our founder'));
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
    }else bio.append(el('p','Founder profile coming soon.'));
    body.append(bio,el('h3','Visit our office'),el('p',office));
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
  async function request(kind,course=null,picks=[]){
    if(sending)return;
    closeNav();
    if(panel.open)panel.close();
    const current=++generation;
    const focusName=()=>lead.elements.name.focus({preventScroll:true});
    contact.showModal();
    $('#saved').hidden=true;lead.hidden=false;lead.reset();
    $('#form-title').textContent=course?'Enquire about '+course.school.name:
      kind==='Scholarship'?'Scholarship guidance':kind==='Enquiry'?'Contact Career Jockey':'Free admission counselling';
    $('#context').textContent=picks.length?'Your shortlist: '+picks.map(p=>p.school.name).join(', '):'Leave your details for a call from our admissions team.';
    const field=lead.elements.course;
    field.replaceChildren(new Option('Choose a course',''));
    const choices=course ? course.school.programmes.map(p=>p.title) : courseNames;
    for(const c of [...choices,'Other / undecided'])field.add(new Option(c,c));
    field.value=course?.title||picks[0]?.title||'';
    context={kind,programme:course?.id||'',shortlist:picks.map(p=>p.id),...campaign};
    contact.scrollTop=0;
    if(!matchMedia('(pointer:coarse)').matches)focusName();
    ticket='';send.disabled=true;error.textContent='';
    if(widget!==undefined){window.turnstile.remove(widget);widget=undefined;}
    $('#challenge').replaceChildren();
    if(location.protocol==='file:'){
      error.textContent='Open Career Jockey through the local server to send an enquiry.';
      return;
    }
    try{
      const response=await fetch('/api/enquiries/',{cache:'no-store',signal:AbortSignal.timeout(10000)});
      if(!response.ok)throw Error();
      const config=await response.json();
      if(current!==generation||!contact.open)return;
      if(config.preview){
        $('#context').textContent='Client preview only. Enquiries are not collected; please do not enter personal details.';
        error.textContent='Live submissions will be enabled after production setup.';
        return;
      }
      if(!config.csrf)throw Error();
      ticket=config.csrf;
      if(config.siteKey){
        await loadCaptcha();
        if(current!==generation||!contact.open)return;
        widget=window.turnstile.render('#challenge',{sitekey:config.siteKey,size:'flexible',action:'enquiry'});
      }
      send.disabled=false;
    }catch{if(current===generation)error.textContent='The enquiry service is unavailable. Please close the form and try again shortly.';}
  }
  contact.oncancel=e=>{if(sending)e.preventDefault();};
  lead.onsubmit=async e=>{
    e.preventDefault();
    if(sending||!ticket||send.disabled)return;
    const data=Object.fromEntries(new FormData(lead));
    data.phone=data.phone.replace(/[\s().-]/g,'').replace(/^(?:\+?91|0)(?=\d{10}$)/,'');
    if(!/^[6-9]\d{9}$/.test(data.phone)){
      error.textContent='Enter a valid 10-digit Indian mobile number.';lead.elements.phone.focus();return;
    }
    const chosen=all.find(p=>p.school.id===byId(context.programme)?.school.id && p.title===data.course);
    const payload={...context,...data,programme:chosen?.id||context.programme};
    sending=true;send.disabled=true;$('.close',contact).disabled=true;send.textContent='Sending…';error.textContent='';
    try{
      const r=await fetch('/api/enquiries/',{method:'POST',body:JSON.stringify(payload),
        headers:{'Content-Type':'application/json','X-CSRFToken':ticket},signal:AbortSignal.timeout(20000)});
      const result=await r.json();
      if(r.status!==201||!result.reference){
        error.textContent=result.error||'Please check the details and try again.';
        if(widget!==undefined)window.turnstile.reset(widget);return;
      }
      lead.reset();lead.hidden=true;$('#saved').hidden=false;
      $('#form-title').textContent='Enquiry received';
      $('#context').textContent='Reference '+result.reference;
      $('#saved button').focus();
    }catch{
      error.textContent='Submission could not be confirmed. Please try again later.';
      if(widget!==undefined)window.turnstile.reset(widget);
    }finally{sending=false;send.disabled=false;$('.close',contact).disabled=false;send.textContent='Request a call';}
  };
  draw();
})();
