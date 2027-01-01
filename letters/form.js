// Small helps on top of pages that work without it: the city from the ZIP code, the letter as it is being written, a first look at the file, and the search box for letters.
for (const zip of document.querySelectorAll('input[name$="_zip"]')) {
  const side = zip.name.slice(0, -3), city = document.getElementById(side + 'city'), state = document.getElementById(side + 'state');
  let mine = '', known = null;                     // what we filled in; what the customer typed is never changed
  const note = document.createElement('p');
  note.className = 'err';
  note.setAttribute('role', 'status');
  zip.closest('.row')?.after(note);
  const agree = (place) => { known = place; note.textContent = place && state.value && state.value !== place.state ? `${zip.value.slice(0, 5)} is in ${place.city}, ${place.state}. Please check the ZIP code and the state.` : ''; };
  state.addEventListener('change', () => agree(known));
  zip.addEventListener('input', async () => {
    if (!/^\d{5}/.test(zip.value)) return agree(null);
    const asked = zip.value.slice(0, 5);
    try {
      const answer = await fetch('/zip/' + asked);
      if (!answer.ok || zip.value.slice(0, 5) !== asked) return;
      const place = await answer.json();
      if (!city.value || city.value === mine) { city.value = mine = place.city; state.value = place.state; zip.form.dispatchEvent(new Event('input')); }
      agree(place);
    } catch { /* offline: the customer types it */ }
  });
}

// A reload in the middle keeps what was typed. It stays with this tab, as after "back", and goes when the tab is closed.
const typed = document.querySelector('form[method=post]:has(#from_name)');
if (typed) {
  const boxes = () => [...typed.querySelectorAll('input:not([type=file]):not([type=radio]),select,textarea')];
  const again = performance.getEntriesByType('navigation')[0]?.type === 'reload' ? history.state?.typed : null;
  if (again) for (const box of boxes()) box.value ||= again[box.name] || '';
  let wait;
  typed.addEventListener('input', () => {
    clearTimeout(wait);
    wait = setTimeout(() => { try { history.replaceState({ typed: Object.fromEntries(boxes().map((b) => [b.name, b.value])) }, ''); } catch { /* then a reload starts anew */ } }, 400);
  });
}

// A link from an AI assistant can carry the letter after the #. That part never reaches our server: the browser puts it into the form, and the person reads it.
if (typed && location.hash.includes('=')) {
  const given = new URLSearchParams(location.hash.slice(1));
  for (const box of typed.querySelectorAll('input:not([type=file]):not([type=radio]),select,textarea')) {
    const text = given.get(box.name);
    if (text) box.value = box.maxLength > 0 ? text.slice(0, box.maxLength) : text;
  }
  for (const box of typed.querySelectorAll('input[name=service]')) if (box.value === given.get('service')) box.checked = true;
  history.replaceState(null, '', location.pathname + location.search);        // names and words do not stay in the address bar
  typed.dispatchEvent(new Event('input'));
}

const asked = new URLSearchParams(location.search).get('service');      // from the Certified Mail page
if (asked) for (const box of document.querySelectorAll('input[name=service]')) if (box.value === asked) box.checked = true;

// "How did it go?" on the order page opens the contact page on the right subject.
const about = document.getElementById('about'), subject = new URLSearchParams(location.search).get('about');
if (about && [...about.options].some((o) => o.value === subject)) about.value = subject;

// An address that was typed but not added would not get the letter. So nobody pays before saying what to do with it.
const more = document.querySelector('form[action$="/also"]'), pay = document.querySelector('form[action$="/pay"]');
if (more && pay) {
  const boxes = () => [...more.querySelectorAll('input,select')];
  let stop;
  pay.addEventListener('submit', (event) => {
    stop?.remove();
    if (!boxes().some((b) => b.value.trim())) return;
    event.preventDefault();
    const way = event.submitter, button = (text, act) => { const b = document.createElement('button'); b.type = 'button'; b.className = 'btn line'; b.textContent = text; b.addEventListener('click', act); return b; };
    stop = document.createElement('div');
    stop.className = 'card look';
    stop.setAttribute('role', 'alert');
    const words = document.createElement('p');
    words.textContent = 'You typed one more address, but it is not added yet. It would not get the letter.';
    stop.append(words, button('Add it', () => { more.closest('details').open = true; stop.remove(); more.requestSubmit(); }), ' ', button('Pay without it', () => { for (const b of boxes()) b.value = ''; stop.remove(); pay.requestSubmit(way); }));
    pay.before(stop);
    stop.scrollIntoView({ block: 'center' });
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
// A box that is closed cannot show what is wrong in it: open it, so the browser can point at the field.
document.addEventListener('invalid', (ev) => { const shut = ev.target.closest('details:not([open])'); if (shut) shut.open = true; }, true);
const wrong = document.querySelector('[aria-invalid]');
if (wrong) { wrong.focus({ preventScroll: true }); wrong.parentElement.scrollIntoView({ block: 'center' }); }

const file = document.getElementById('file'), said = document.getElementById('file-said'), photos = document.getElementById('photos');
if (file && said && photos) {
  // What the server takes, read from the page's own list, so that a wrong file is said at once and not after both addresses.
  const PHOTO = /^image\/(jpeg|png)$/, allowed = file.accept.toLowerCase().split(',');
  const taken = (f) => allowed.includes(f.type.toLowerCase()) || allowed.includes('.' + f.name.toLowerCase().split('.').pop());
  const kinds = allowed.includes('.docx') ? 'a PDF, a Word file (.docx), or JPG or PNG photos' : 'a PDF, or JPG or PNG photos';
  const put = (all) => { const box = new DataTransfer(); all.forEach((f) => box.items.add(f)); file.files = box.files; look(); };
  const turn = async (photo) => {                    // a quarter turn to the right, in the browser
    const from = await createImageBitmap(photo), size = Math.min(1, 2600 / Math.max(from.width, from.height)), canvas = document.createElement('canvas');
    canvas.width = from.height * size; canvas.height = from.width * size;
    const pen = canvas.getContext('2d');
    pen.translate(canvas.width, 0); pen.rotate(Math.PI / 2); pen.drawImage(from, 0, 0, from.width * size, from.height * size);
    return new File([await new Promise((done) => canvas.toBlob(done, 'image/jpeg', 0.92))], photo.name, { type: 'image/jpeg' });
  };
  const button = (words, name, act) => {
    const b = document.createElement('button');
    Object.assign(b, { type: 'button', textContent: words, onclick: act });
    b.setAttribute('aria-label', name);
    return b;
  };
  const look = () => {
    const all = [...file.files], pictures = all.length > 0 && all.every((f) => PHOTO.test(f.type)), size = all.reduce((n, f) => n + f.size, 0);
    const odd = all.find((f) => !taken(f));
    const problem = odd ? `We cannot print ${odd.name}. Please choose ${kinds}.` + (/hei[cf]/i.test(odd.type + odd.name) ? ' An iPhone photo (HEIC): take a screenshot of it and choose that, or set Settings, Camera, Formats to Most Compatible.' : '')
      : all.length > 1 && !pictures ? 'Please choose one file, or only photos.' : pictures && all.length > 30 ? 'You can send up to 30 photos.'
      : size > (pictures ? 29e6 : 5e6) ? (pictures ? 'These photos are too big together: up to 30 MB.' : 'The file can be up to 5 MB.') : '';
    file.setCustomValidity(problem);
    said.textContent = problem || (all.length ? `Ready: ${all.length === 1 ? all[0].name : all.length + ' photos, printed in this order'}, ${size < 1e5 ? Math.ceil(size / 1e3) + ' KB' : (size / 1e6).toFixed(1) + ' MB'}.` : '');
    said.className = problem ? 'err' : 'fine';
    for (const img of photos.querySelectorAll('img')) URL.revokeObjectURL(img.src);
    photos.replaceChildren(...(pictures && all.length < 31 ? all : []).map((f, i) => {
      const li = document.createElement('li'), img = document.createElement('img'), row = document.createElement('div');
      img.src = URL.createObjectURL(f);
      img.alt = `Page ${i + 1}`;
      const change = (change) => { const next = [...all]; change(next); put(next); };
      row.append(button('Turn', `Turn page ${i + 1}`, async () => { try { const f2 = await turn(f); if (file.files[i] === f) change((n) => { n[i] = f2; }); } catch { said.textContent = 'We could not turn this photo here. Turn it in your photo app and choose it again.'; } }));
      if (i) row.append(button('Earlier', `Move page ${i + 1} earlier`, () => change((n) => n.splice(i - 1, 0, ...n.splice(i, 1)))));
      row.append(button('\u2715', `Remove page ${i + 1}`, () => change((n) => n.splice(i, 1))));
      li.append(img, row);
      return li;
    }));
  };
  file.addEventListener('change', look);

  // Sent from here and not by the browser, so that a mistake in an address does not cost the file, and a broken connection is one more press.
  const form = file.form, send = form.querySelector('button.wide'), words = send?.textContent, note = document.createElement('p');
  if (send) {
    note.setAttribute('role', 'alert');
    note.className = 'err';
    send.after(note);
    form.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      if (send.disabled) return;
      send.disabled = true; send.textContent = 'Sending your file...'; note.textContent = '';
      try {
        const answer = await fetch(form.getAttribute('action'), { method: 'POST', body: new FormData(form) });
        if (answer.redirected) { location.href = answer.url; return; }
        const said = new DOMParser().parseFromString(await answer.text(), 'text/html'), errors = [...said.querySelectorAll('.err[id$="-e"]')];
        for (const old of form.querySelectorAll('.err[id$="-e"]')) old.remove();
        for (const box of form.querySelectorAll('[aria-invalid]')) { box.removeAttribute('aria-invalid'); box.removeAttribute('aria-describedby'); }
        for (const error of errors) {
          const box = document.getElementById(error.id.slice(0, -2));
          if (!box) continue;
          box.setAttribute('aria-invalid', 'true');
          box.setAttribute('aria-describedby', error.id);
          box.after(error);
        }
        const first = form.querySelector('[aria-invalid]');
        if (first) { first.focus({ preventScroll: true }); first.parentElement.scrollIntoView({ block: 'center' }); note.textContent = 'Please fix the marked fields. Your file is still here.'; }
        else note.textContent = [said.querySelector('h1'), said.querySelector('.lead')].map((x) => x?.textContent.trim().replace(/\.$/, '')).filter(Boolean).join('. ') + '.';
      } catch { note.textContent = 'The connection broke. Your file is still here: please press the button again.'; }
      send.disabled = false; send.textContent = words;
    });
    addEventListener('pageshow', () => { send.disabled = false; send.textContent = words; });
  }
}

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

// The bar at the bottom leads to the letter. It waits for a little scroll, and while the form, a main button, the search, a table or the footer is on the screen, so it never covers what somebody types or reads.
const bar = document.querySelector('.bar');
if (bar && 'IntersectionObserver' in window) {
  const near = new Set();
  const show = () => { bar.hidden = near.size > 0 || scrollY < innerHeight / 2; };
  const watch = new IntersectionObserver((seen) => {
    for (const x of seen) near[x.isIntersecting ? 'add' : 'delete'](x.target);
    show();
  });
  for (const thing of document.querySelectorAll('main form[method=post],main .btn,main .search,main .scroll,footer')) watch.observe(thing);
  addEventListener('scroll', show, { passive: true });
}
