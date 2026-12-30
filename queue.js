// Browsers may keep this page for 10 minutes. Ask for the current one and swap it in, then show the current queue.
// The Action's commits do not rebuild Pages, so queue.json is read straight from the repository.
(async () => {
  try {
    const r = await fetch(location.pathname, { cache: 'no-cache' });
    const fresh = r.ok && new DOMParser().parseFromString(await r.text(), 'text/html').querySelector('main');
    if (fresh && document.getElementById('queue') && fresh.querySelector('#queue')) document.querySelector('main').replaceWith(fresh);
    document.dispatchEvent(new Event('listchange'));
  } catch {} // keep what is shown
  const list = document.getElementById('queue'), skip = JSON.parse(list.dataset.skip), info = JSON.parse(list.dataset.info);
  let q;
  try {
    const r = await fetch('https://raw.githubusercontent.com/PhucNDA/assistant/main/queue.json');
    if (!r.ok) return;
    q = (await r.json()).filter(e => !skip.includes(`${e.issue}@${e.opened}`));
  } catch { return; } // keep the list from the last build
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; };
  list.replaceChildren(...q.map(e => {
    const li = el('li'); const known = info[e.issue] || {}; li.dataset.cat = known.cat || 'other';
    if (known.nocode) li.dataset.nocode = '';
    const meta = el('div', 'meta'), h = el('h3'), a = el('a', '', e.title || e.link);
    meta.append(el('span', 'status queued', 'queued'), ...(known.nocode ? [el('span', 'status nocode', 'No code')] : []), el('span', '', `${e.priority} priority, requested ${e.opened.slice(0, 10)}${e.kind === 'code' ? ', code follow-up' : ''}`));
    if (/^https?:\/\//.test(e.link)) a.href = e.link;
    h.append(a); li.append(meta, h); return li;
  }));
  document.getElementById('queue-section').hidden = !q.length;
  document.getElementById('queued-count').textContent = q.length;
  document.dispatchEvent(new Event('listchange'));
})();
