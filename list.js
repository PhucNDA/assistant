// Category buttons and sorting for the paper lists. The choice is kept in the address, so it can be bookmarked.
// Uses only data attributes written by build_site.py. queue.js fires "listchange" after it replaces a list.
(() => {
  const ORDER = {
    published: (a, b) => cmp(b.dataset.published, a.dataset.published) || at(a) - at(b),
    conference: (a, b) => cmp(b.dataset.conference, a.dataset.conference) || cmp(b.dataset.published, a.dataset.published) || at(a) - at(b),
    status: (a, b) => at(a) - at(b),
  };
  const cmp = (x, y) => (x > y) - (x < y), at = li => +li.dataset.order; // an empty date sorts last
  const url = new URLSearchParams(location.search);
  const state = { cat: url.get('category') || 'all', sort: url.get('sort') || 'published', bare: url.get('code') === 'none' };
  function apply() {
    const buttons = [...document.querySelectorAll('.filters button[value]')], select = document.getElementById('sort');
    if (!select) return;
    if (!buttons.some(b => b.value === state.cat)) state.cat = 'all';
    if (!Object.hasOwn(ORDER, state.sort)) state.sort = 'published';
    select.value = state.sort;
    const all = [...document.querySelectorAll('.papers > li')], inCat = (li, c) => c === 'all' || (li.dataset.cat || 'other') === c;
    const hit = (li, c) => inCat(li, c) && (!state.bare || 'nocode' in li.dataset), bare = document.getElementById('nocode');
    bare.setAttribute('aria-pressed', state.bare);
    bare.querySelector('span').textContent = all.filter(li => inCat(li, state.cat) && 'nocode' in li.dataset).length;
    for (const b of buttons) {
      b.setAttribute('aria-pressed', b.value === state.cat);
      b.querySelector('span').textContent = all.filter(li => hit(li, b.value)).length;
    }
    for (const li of all) li.hidden = !hit(li, state.cat);
    for (const ol of document.querySelectorAll('ol.papers[data-sortable]')) ol.append(...[...ol.children].sort(ORDER[state.sort]));
    for (const id of ['no-code', 'queue-section']) {
      const s = document.getElementById(id);
      if (s) s.hidden = !s.querySelector('.papers > li:not([hidden])');
    }
    document.getElementById('none').hidden = all.some(li => !li.hidden);
  }
  function set(k, v) {
    state[k] = v; apply();
    const p = new URLSearchParams();
    if (state.cat !== 'all') p.set('category', state.cat);
    if (state.bare) p.set('code', 'none');
    if (state.sort !== 'published') p.set('sort', state.sort);
    history.replaceState(null, '', location.pathname + (p.size ? `?${p}` : '') + location.hash);
  }
  document.documentElement.classList.add('js');
  document.addEventListener('click', e => { const b = e.target.closest?.('.filters button'); if (b) b.id === 'nocode' ? set('bare', !state.bare) : set('cat', b.value); });
  document.addEventListener('change', e => { if (e.target.id === 'sort') set('sort', e.target.value); });
  document.addEventListener('listchange', apply);
  apply();
})();
