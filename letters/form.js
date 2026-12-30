// Small helps on top of pages that work without it: the city from the ZIP code, the letter as it is being written, a first look at the file, and the search box for letters.
for (const zip of document.querySelectorAll('input[name$="_zip"]')) {
  const side = zip.name.slice(0, -3), city = document.getElementById(side + 'city'), state = document.getElementById(side + 'state');
  let mine = '';                                   // what we filled in; what the customer typed is never changed
  zip.addEventListener('input', async () => {
    if (!/^\d{5}/.test(zip.value)) return;
    const asked = zip.value.slice(0, 5);
    try {
      const answer = await fetch('/zip/' + asked);
      if (!answer.ok || zip.value.slice(0, 5) !== asked) return;
      const place = await answer.json();
      if (!city.value || city.value === mine) { city.value = mine = place.city; state.value = place.state; zip.form.dispatchEvent(new Event('input')); }
    } catch { /* offline: the customer types it */ }
  });
}

// The letter so far. Nothing leaves the page: the words are already here, and the fields are put into them.
const live = document.getElementById('live');
if (live) {
  const form = live.closest('form'), value = (name) => (form.elements[name]?.value || '').trim();
  const draw = () => {
    for (const box of live.querySelectorAll('[data-side]')) {
      const s = box.dataset.side, place = [value(s + '_city'), [value(s + '_state'), value(s + '_zip')].join(' ').trim()].filter(Boolean).join(', ');
      const lines = [value(s + '_name'), value(s + '_line1'), value(s + '_line2'), place].filter(Boolean);
      box.replaceChildren(...(lines.length ? lines : [box.dataset.empty]).flatMap((x) => [x, document.createElement('br')]));
      box.classList.toggle('blank', !lines.length);
    }
    for (const spot of live.querySelectorAll('[data-f]')) {
      const text = value(spot.dataset.f);
      spot.textContent = text || spot.dataset.empty;
      spot.classList.toggle('blank', !text);
    }
    for (const line of live.querySelectorAll('[data-if]')) line.hidden = !value(line.dataset.if);
  };
  live.hidden = false;
  live.open = matchMedia('(min-width:1000px)').matches;
  for (const when of ['input', 'change']) form.addEventListener(when, draw);
  addEventListener('pageshow', () => setTimeout(draw));       // after "back" the browser puts the words in late
  draw();
}

// What does not fit is said, not cut off in silence: a name on an envelope has 40 places.
for (const box of document.querySelectorAll('input[maxlength]:not([type=search]),textarea[maxlength]')) {
  box.addEventListener('input', () => {
    let note = box.parentElement.querySelector('.full');
    const full = box.value.length >= box.maxLength;
    if (full && !note) {
      note = document.createElement('p');
      note.className = 'err full';
      note.setAttribute('role', 'status');
      note.textContent = `Only ${box.maxLength} characters fit here. Please check that nothing is missing at the end.`;
      box.after(note);
    } else if (!full && note) note.remove();
  });
}
const wrong = document.querySelector('[aria-invalid]');
if (wrong) { wrong.focus({ preventScroll: true }); wrong.parentElement.scrollIntoView({ block: 'center' }); }

const file = document.getElementById('file'), said = document.getElementById('file-said');
file?.addEventListener('change', () => {
  const all = [...file.files], photos = all.length > 0 && all.every((f) => f.type.startsWith('image/')), size = all.reduce((n, f) => n + f.size, 0);
  const problem = all.length > 1 && !photos ? 'Please choose one file, or only photos.' : photos && all.length > 9 ? 'You can send up to 9 photos.'
    : size > (photos ? 29e6 : 5e6) ? (photos ? 'These photos are too big together: up to 30 MB.' : 'The file can be up to 5 MB.') : '';
  file.setCustomValidity(problem);
  said.textContent = problem || (all.length ? `Ready: ${all.length === 1 ? all[0].name : all.length + ' photos'}, ${(size / 1e6).toFixed(1)} MB.` : '');
  said.className = problem ? 'err' : 'fine';
});

const find = document.getElementById('find');
if (find) {
  const list = document.getElementById('found'), none = document.getElementById('none'), items = [...list.children];
  find.closest('[hidden]').hidden = false;
  find.addEventListener('input', () => {
    const words = find.value.toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 1);
    const hits = (all) => items.map((li) => { const t = li.textContent.toLowerCase(), more = li.dataset.words; return [words.filter((w) => t.includes(w)).length * 2 + words.filter((w) => more.includes(w)).length, li, words.every((w) => t.includes(w) || more.includes(w))]; })
      .filter((x) => x[0] && (!all || x[2])).sort((a, b) => b[0] - a[0]).slice(0, 7).map((x) => x[1]);
    let best = words.length ? hits(true) : [];
    if (words.length && !best.length) best = hits(false);
    for (const li of items) li.hidden = !best.includes(li);
    list.append(...best);
    list.hidden = !best.length;
    none.hidden = !words.length || best.length > 0;
    find.dataset.hits = best.length;
  });
  find.form.addEventListener('submit', (ev) => { ev.preventDefault(); const first = list.querySelector('li:not([hidden]) a'); if (first && !list.hidden) first.click(); });
}
