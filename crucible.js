// Native anchors and disclosures work independently of the filter.
(() => {
  const bar = document.querySelector('.cm-toolbar');
  const cards = [...document.querySelectorAll('#claims .claim')];
  const search = bar.querySelector('input');
  const count = bar.querySelector('.cm-count');
  const buttons = [...bar.querySelectorAll('[data-f]')];

  function apply(mode) {
    const query = search.value.trim().toLowerCase();
    let shown = 0;
    for (const button of buttons) {
      button.setAttribute('aria-pressed', String(button.dataset.f === mode));
    }
    for (const card of cards) {
      card.hidden = (mode !== 'ALL' && card.dataset.verdict !== mode)
        || !card.textContent.toLowerCase().includes(query);
      if (!card.hidden) shown++;
    }
    count.textContent = shown === cards.length ? shown + ' claims' : shown + ' of ' + cards.length;
  }

  bar.addEventListener('click', event => {
    const button = event.target.closest('[data-f]');
    if (button) apply(button.dataset.f);
  });
  search.addEventListener('input', () => apply(bar.querySelector('[aria-pressed="true"]').dataset.f));

  // Reveal a filtered-out destination before the browser follows its fragment.
  function reveal(hash) {
    const card = document.getElementById(hash.slice(1));
    if (!card || !card.matches('.claim[hidden]')) return;
    search.value = '';
    apply('ALL');
    card.scrollIntoView();
  }
  document.addEventListener('click', event => {
    const link = event.target.closest('a[href^="#C-"]');
    if (link) reveal(link.hash);
  });
  window.addEventListener('hashchange', () => reveal(location.hash));
  apply('ALL');
})();
