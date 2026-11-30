// Фильтр проектов: теги и поиск по названию, описанию и стеку. Состояние хранится в адресе (?tag=…&q=…).
export function mount(box) {
  const list = document.querySelector('[data-filter-list]');
  const items = [...list.children];
  const input = box.querySelector('[data-filter-q]');
  const tags = [...box.querySelectorAll('[data-tag]')];
  const count = box.querySelector('[data-filter-count]');
  const none = document.querySelector('[data-filter-none]');
  const params = new URLSearchParams(location.search);
  let tag = tags.some((b) => b.dataset.tag === params.get('tag')) ? params.get('tag') : '';
  input.value = params.get('q') || '';
  box.hidden = false;

  function apply() {
    const words = input.value.toLowerCase().split(/\s+/).filter(Boolean);
    let shown = 0;
    for (const li of items) {
      const card = li.querySelector('[data-tags]');
      const okTag = !tag || card.dataset.tags.split(' ').includes(tag);
      const okText = words.every((w) => card.dataset.text.includes(w));
      li.hidden = !(okTag && okText);
      if (!li.hidden) shown += 1;
    }
    for (const b of tags) b.setAttribute('aria-pressed', String(b.dataset.tag === tag));
    count.textContent = box.dataset.count.replace('{n}', shown).replace('{total}', items.length);
    none.hidden = shown > 0;
    list.hidden = shown === 0;
    const next = new URLSearchParams();
    if (tag) next.set('tag', tag);
    if (input.value.trim()) next.set('q', input.value.trim());
    const query = next.toString();
    try { history.replaceState(null, '', query ? `?${query}` : location.pathname); } catch (e) { /* во встроенном просмотре адрес менять нельзя */ }
  }

  for (const b of tags) b.addEventListener('click', () => { tag = b.dataset.tag; apply(); });
  input.addEventListener('input', apply);
  document.querySelector('[data-filter-reset]')?.addEventListener('click', () => { tag = ''; input.value = ''; apply(); input.focus(); });
  apply();
}
