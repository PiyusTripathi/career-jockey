'use strict';
(() => {
  const $ = query => document.querySelector(query);
  const root = document.documentElement;
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)');
  function useSystemTheme() {
    root.dataset.theme = prefersDark.matches ? 'dark' : 'light';
  }
  if (!root.dataset.theme || root.dataset.theme === 'auto') {
    useSystemTheme();
    prefersDark.addEventListener('change', useSystemTheme);
  }
  $('#theme').onclick = () => {
    prefersDark.removeEventListener('change', useSystemTheme);
    root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem('theme', root.dataset.theme); } catch {}
  };

  const opener = $('#open-menu');
  const rail = $('#rail');
  const shade = $('.shade');
  const narrow = window.matchMedia('(max-width:1179px)');
  function toggleNavigation(open) {
    document.body.classList.toggle('nav-open', open);
    opener.setAttribute('aria-expanded', String(open));
    shade.hidden = !open;
    $('.work').inert = open;
    if (open) rail.querySelector('a').focus();
    else if (narrow.matches) opener.focus();
  }
  opener.onclick = () => toggleNavigation(true);
  shade.onclick = () => toggleNavigation(false);
  narrow.addEventListener('change', () => {
    if (!shade.hidden) toggleNavigation(false);
  });

  function dismiss(except) {
    document.querySelectorAll('.pop[open]').forEach(menu => {
      if (menu !== except) menu.open = false;
    });
  }
  document.addEventListener('click', event => dismiss(event.target.closest('.pop')));
  document.addEventListener('focusin', event => dismiss(event.target.closest('.pop')));
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    const active = $('.pop[open]');
    if (active) {
      active.open = false;
      active.querySelector('summary').focus();
    } else if (!shade.hidden) toggleNavigation(false);
  });
  document.querySelectorAll('.pop').forEach(menu => {
    menu.addEventListener('toggle', () => {
      if (!menu.open) return;
      const panel = menu.querySelector('.options');
      panel.style.transform = '';
      const bounds = panel.getBoundingClientRect();
      const dx = Math.max(12 - bounds.left, Math.min(0, root.clientWidth - 12 - bounds.right));
      panel.style.transform = 'translateX(' + dx + 'px)';
      if (bounds.bottom > innerHeight) panel.scrollIntoView({block:'nearest'});
    });
  });

  const all = $('#all');
  if (all) {
    const boxes = Array.from(document.querySelectorAll('input[name=lead]'));
    const selected = $('#selection');
    function update() {
      const count = boxes.filter(box => box.checked).length;
      all.checked = count === boxes.length;
      all.indeterminate = count > 0 && !all.checked;
      selected.hidden = count === 0;
      $('#export').hidden = count > 0;
      $('#top-selection').hidden = count === 0;
      $('#top-selection span').textContent = count;
      $('#selected-count').textContent = count;
    }
    function choose(checked) {
      boxes.forEach(box => {box.checked = checked;});
      update();
    }
    all.onchange = () => choose(all.checked);
    $('#deselect').onclick = () => choose(false);
    boxes.forEach(box => box.addEventListener('change', update));
    window.addEventListener('pageshow', update);
    update();
  }
  const clearTime = $('#clear-time');
  if (clearTime) clearTime.onclick = () => {
    $('#id_follow_up_0').value = '';
    $('#id_follow_up_1').value = '';
    $('#id_follow_up_0').focus();
  };
})();
