// Shows the current queue. The Action's commits do not rebuild Pages, so read queue.json straight from the repository.
(async () => {
  const list = document.getElementById('queue'), skip = JSON.parse(list.dataset.skip);
  let q;
  try {
    const r = await fetch('https://raw.githubusercontent.com/PhucNDA/assistant/main/queue.json');
    if (!r.ok) return;
    q = (await r.json()).filter(e => !skip.includes(e.issue));
  } catch { return; } // keep the list from the last build
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; return n; };
  list.replaceChildren(...q.map(e => {
    const li = el('li'), meta = el('div', 'meta'), h = el('h3'), a = el('a', '', e.title || e.link);
    meta.append(el('span', 'status queued', 'queued'), el('span', '', `${e.priority} priority, requested ${e.opened.slice(0, 10)}`));
    if (/^https?:\/\//.test(e.link)) a.href = e.link;
    h.append(a); li.append(meta, h); return li;
  }));
  document.getElementById('queue-section').hidden = !q.length;
  document.getElementById('queued-count').textContent = q.length;
})();
