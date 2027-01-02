// Whole journeys of a customer in a real browser, on a phone and on a computer, against our own demo server. Nothing is paid, mailed or sent.
// NODE_PATH=$(npm root -g) node letters/quality/journeys.mjs     exit 1 when one breaks. BROWSER=webkit|firefox: see demo.mjs. Every fault a customer can meet in the browser gets a journey here.
import { demo, devices, screen, patient, ENGINE } from './demo.mjs';

const TO = { to_name: 'Example Property Management', to_line1: '500 Main St', to_zip: '75201', to_city: 'Dallas' }, FROM = { from_name: 'Dana Example', from_line1: '210 King St', from_zip: '94107', from_city: 'San Francisco' };
const must = (yes, what) => { if (!yes) throw new Error(what); };
const says = async (page, words) => { await page.getByText(words).first().waitFor({ timeout: 8000 }); };
const fill = async (page, more = {}) => {
  for (const [k, v] of Object.entries({ ...TO, ...FROM, ...more })) await page.fill(`[name=${k}]`, v);
  await page.selectOption('[name=to_state]', 'TX'); await page.selectOption('[name=from_state]', 'CA');
};
const next = async (page) => { await Promise.all([page.waitForURL(/\/order\//), page.click('button.wide')]); };
const file = async (page, base) => {        // a real PDF: one of our own letters
  await page.goto(`${base}/letter`); await fill(page, { body: 'Hello' }); await next(page);
  return Buffer.from(await (await page.request.get(`${page.url()}/letter.pdf`)).body());
};

const JOURNEYS = {
  'a ready letter, read, paid by card and mailed': async (page, base) => {
    await page.goto(`${base}/home/repair-request`);
    await fill(page, { note: 'The kitchen sink has leaked since December 12.' });
    await next(page);
    for (const words of ['Example Property Management', 'Dana Example', 'The kitchen sink has leaked']) must((await page.textContent('.letter')).includes(words), `the letter to read lacks: ${words}`);
    await Promise.all([page.waitForEvent('load'), page.click('button:has-text("by card")')]);
    must(/\/order\//.test(page.url()), 'not back on the order after paying');
    must(await page.locator('button:has-text("Pay $")').count() === 0, 'asked to pay twice');
    must(/paid|printer|on its way/i.test(await page.textContent('h1')), `after paying it says: ${await page.textContent('h1')}`);
  },
  'the same letter to three addresses: one added, one taken out, one changed after': async (page, base) => {
    await page.goto(`${base}/letter`); await fill(page, { body: 'To whom it may concern' }); await next(page);
    for (const [name, street] of [['North Management', '12 Elm St'], ['City Housing', '14 Elm St']]) {
      await page.click('#who summary'); await page.fill('#who [name=to_name]', name); await page.fill('#who [name=to_line1]', street); await page.fill('#who [name=to_zip]', '78701');
      await page.waitForFunction(() => document.querySelector('#who [name=to_city]').value === 'Austin');
      await Promise.all([page.waitForEvent('load'), page.click('#who .btn')]); await page.locator('.who', { hasText: name }).waitFor();
    }
    await says(page, 'Pay $11.85 by card');
    await Promise.all([page.waitForEvent('load'), page.click('[aria-label="Remove City Housing"]')]); await says(page, 'Pay $7.90 by card');
    await page.click('text=Change it'); await page.fill('[name=body]', 'Better words'); await next(page);
    must((await page.textContent('.letter')).includes('Better words'), 'the change is lost'); await says(page, 'Pay $7.90 by card');
    await Promise.all([page.waitForEvent('load'), page.click('button:has-text("by card")')]); await says(page, 'The 2 letters in your order');
    await page.click('text=North Management'); must(/on its way/i.test(await page.textContent('h1')), 'the second letter has no page of its own');
  },
  'an address typed but not added: nobody pays before saying what to do with it': async (page, base) => {
    const type = async () => { await page.click('#who summary'); await page.fill('#who [name=to_name]', 'North Management'); await page.fill('#who [name=to_line1]', '12 Elm St'); await page.fill('#who [name=to_zip]', '78701'); await page.waitForFunction(() => document.querySelector('#who [name=to_city]').value === 'Austin'); };
    for (const [answer, total] of [['Add it', '$7.90'], ['Pay without it', '$3.95']]) {
      await page.goto(`${base}/letter`); await fill(page, { body: 'To whom it may concern' }); await next(page); await type();
      await page.click('button:has-text("by card")'); await says(page, 'it is not added yet'); must(await page.locator('button:has-text("by card")').isVisible(), 'the payment went on');
      await Promise.all([page.waitForEvent('load'), page.click(`button:has-text("${answer}")`)]);
      if (answer === 'Add it') { await says(page, `Pay ${total} by card`); await says(page, '2 letters'); } else must(/on its way|paid|printer/i.test(await page.textContent('h1')) && await page.locator('text=letters in your order').count() === 0, 'not paid for one letter');
    }
  },
  'the short address of a post, typed from a video with a capital letter': async (page, base) => {
    await page.goto(`${base}/Planet1`); must(page.url().endsWith('/cancel/planet-fitness?utm_source=youtube&utm_medium=post&utm_campaign=planet-fitness#send'), `it led to ${page.url()}`);
    must(await page.locator('#from_name').count() === 1, 'no form on the page');
    await page.goto(`${base}/lafitness1`); await page.waitForTimeout(200);
    must(await page.locator('#from_name').evaluate((x) => x.getBoundingClientRect().bottom < innerHeight && x.getBoundingClientRect().top > 0), 'the first field to fill in is not on the screen');
    must(!(await page.isVisible('#to_line1')) && await page.inputValue('#to_line1') === 'PO Box 54170', 'the address we know is not in its short box');
    await page.click('.known summary'); await page.fill('#to_line1', ''); await page.click('.known summary');
    for (const [name, words] of Object.entries({ from_name: 'Dana Example', from_line1: '210 King St', from_zip: '78701', from_city: 'Austin' })) await page.fill(`#${name}`, words);
    await page.selectOption('[name=from_state]', 'TX'); await page.click('button.wide');
    must(await page.isVisible('#to_line1'), 'a mistake in the closed box is not shown');
  },
  'a message to us from the contact page': async (page, base) => {
    await page.goto(`${base}/contact?about=went#write`); must(await page.inputValue('#about') === 'went', 'the subject is not chosen');
    await page.fill('#message', 'It went well'); must(!(await page.isVisible('#website')), 'the trap for programs is on the screen');
    await Promise.all([page.waitForURL(/\/contact\/sent/), page.click('#write .btn')]); await says(page, 'we have your message');
  },
  'the bar at the bottom leads to the letter and never covers the form': async (page, base) => {
    const bar = page.locator('.bar'), low = (y) => page.evaluate((to) => scrollTo(0, to), y);
    await page.goto(`${base}/cancel/planet-fitness`); await page.waitForTimeout(300); must(await bar.isHidden(), 'the bar shows before any scroll');
    await page.evaluate(() => { const form = document.querySelector('#start').getBoundingClientRect(), f = form.top + scrollY;
      scrollTo(0, f - 2 * innerHeight > innerHeight / 2 ? f - 2 * innerHeight : form.bottom + scrollY + 10); });     // above the form on a phone, below it on a computer
    await bar.waitFor({ state: 'visible' });
    await bar.locator('a').click(); await bar.waitFor({ state: 'hidden' });
    must(await page.evaluate(() => Math.abs(document.querySelector('#start').getBoundingClientRect().top) < 60), 'the bar did not lead to the form');
    await low(1e6); await bar.waitFor({ state: 'hidden' });            // the footer stays free
    await page.goto(`${base}/`); await bar.waitFor({ state: 'hidden' });
    await low(1500); await bar.waitFor({ state: 'visible' });
  },
  'a file from Google Drive (a stand-in for Google)': async (page, base) => {
    const pdf = await file(page, base), asked = [];
    await page.route('https://accounts.google.com/gsi/client', (r) => r.fulfill({ contentType: 'text/javascript', body: `window.google = Object.assign(window.google || {}, { accounts: { oauth2: {
      initTokenClient: (c) => ({ requestAccessToken: () => { window.scope = c.scope; c.callback({ access_token: 'tok' }); } }), revoke: (t) => fetch('https://oauth2.googleapis.com/revoke?token=' + t, { method: 'POST' }).then(() => { window.back = t; }) } } });` }));
    await page.route('https://apis.google.com/js/api.js', (r) => r.fulfill({ contentType: 'text/javascript', body: `window.gapi = { load: (n, done) => { const me = () => new Proxy({}, { get: (o, k) => k === 'then' ? undefined : (x) => { if (k === 'setCallback') o.cb = x; if (k === 'setVisible') o.cb({ action: 'picked', docs: [window.doc] }); return p; } }), p = me();
      window.google = Object.assign(window.google || {}, { picker: { DocsView: function () { return me(); }, PickerBuilder: function () { return p; }, ViewId: {}, DocsViewMode: {}, Feature: {}, Action: { PICKED: 'picked', CANCEL: 'cancel' } } }); done(); } };` }));
    await page.route('https://oauth2.googleapis.com/revoke**', (r) => r.fulfill({ body: '{}', headers: { 'access-control-allow-origin': '*' } }));       // a real call, so our own safety headers are tested too
    await page.route('https://www.googleapis.com/drive/**', (r) => { asked.push([r.request().url(), r.request().headers().authorization]); return r.fulfill({ contentType: 'application/pdf', body: pdf, headers: { 'access-control-allow-origin': '*', 'access-control-allow-headers': '*' } }); });
    await page.goto(`${base}/upload`);
    const button = page.locator('#drive');
    if (await page.evaluate(() => !matchMedia('(pointer: fine)').matches)) return must(await button.isHidden(), 'the button is for a computer');
    must(await page.evaluate(() => !document.querySelector('script[src*="google"]')), 'Google was loaded before the button was pressed');
    await page.evaluate(() => { window.doc = { id: 'a1', name: 'To my landlord', mimeType: 'application/vnd.google-apps.document' }; });
    await button.click(); await says(page, 'Ready: To my landlord.pdf');
    must(asked.at(-1)[0].endsWith('/a1/export?mimeType=application%2Fpdf') && asked.at(-1)[1] === 'Bearer tok', `asked Google for ${asked.at(-1)}`);
    must(await page.waitForFunction(() => window.back === 'tok' && window.scope.endsWith('/drive.file'), null, { timeout: 5000 }).then(() => true, () => false), 'the permission was not given back, or was too wide');
    await fill(page); await next(page); await says(page, 'Dana Example');
  },
  'the ZIP code fills in the city, and a wrong state is said': async (page, base) => {
    await page.goto(`${base}/letter`);
    await page.fill('[name=to_zip]', '78701');
    await page.waitForFunction(() => document.querySelector('[name=to_city]').value === 'Austin');
    must(await page.inputValue('[name=to_state]') === 'TX', 'the state was not filled in');
    await page.selectOption('[name=to_state]', 'NY'); await says(page, 'Please check the ZIP code and the state');
  },
  'a reload in the middle keeps what was typed': async (page, base) => {
    await page.goto(`${base}/letter`); await page.fill('[name=body]', 'Half a letter'); await page.waitForTimeout(700); await page.reload();
    must(await page.inputValue('[name=body]') === 'Half a letter', 'the words were lost');
  },
  'a link from an AI assistant fills in the letter and leaves the address bar': async (page, base) => {
    await page.goto(`${base}/letter#to_name=Acme&body=Please%20call%20me&service=certified`);
    must(await page.inputValue('[name=body]') === 'Please call me' && await page.inputValue('[name=to_name]') === 'Acme', 'the letter is not in the form');
    must(!page.url().includes('Acme'), 'the name stayed in the address bar');
    must(await page.isChecked('[name=service][value=certified]'), 'the kind of mail was not chosen');
  },
  'a PDF, with the connection broken once': async (page, base) => {
    const pdf = await file(page, base);
    await page.goto(`${base}/upload`); await fill(page);
    await page.setInputFiles('#file', { name: 'my letter.pdf', mimeType: 'application/pdf', buffer: pdf }); await says(page, 'Ready: my letter.pdf');
    await page.route('**/upload', (r) => r.request().method() === 'POST' ? r.abort() : r.continue()); await page.click('button.wide'); await says(page, 'The connection broke');
    await page.unroute('**/upload'); await next(page); await says(page, 'Your file, 1 page');
  },
  'two photos: turned, moved and one taken out': async (page, base) => {
    await page.goto(base); const one = await page.screenshot(), two = await page.screenshot({ clip: { x: 0, y: 0, width: 300, height: 380 } });
    await page.goto(`${base}/upload`); await fill(page);
    await page.setInputFiles('#file', [one, two, two].map((buffer, i) => ({ name: `page${i}.png`, mimeType: 'image/png', buffer })));
    must(await page.locator('#photos li').count() === 3, 'the photos are not shown');
    await page.click('[aria-label="Turn page 1"]'); await page.waitForFunction(() => document.getElementById('file').files[0].type === 'image/jpeg');
    await page.click('[aria-label="Move page 2 earlier"]'); await page.click('[aria-label="Remove page 3"]');
    must(await page.evaluate(() => [...document.getElementById('file').files].map((f) => f.name).join()) === 'page1.png,page0.png', 'the order of the pages is wrong');
    await next(page); await says(page, 'Your file, 2 pages');
  },
  'a file we cannot print is said at once': async (page, base) => {
    await page.goto(`${base}/upload`); await page.setInputFiles('#file', { name: 'song.mp3', mimeType: 'audio/mpeg', buffer: Buffer.from('x') }); await says(page, 'We cannot print song.mp3');
  },
  'a letter is found from the home page': async (page, base) => {
    await page.goto(base); await page.fill('#find', 'gym'); await page.locator('#found a:visible', { hasText: /gym/i }).first().click(); await page.waitForURL(/gym|fitness/i);
    must(await page.locator('form[method=post]').count() > 0, 'no form behind the link');
  },
  'a page opened in a background tab is no slow page in our count': async (page, base) => {
    for (const away of [true, false]) {
      await page.addInitScript((away) => {
        window.sent = []; navigator.sendBeacon = (_, body) => sent.push(JSON.parse(body));
        Object.defineProperty(Navigator.prototype, 'webdriver', { configurable: true, get: () => false }); Object.defineProperty(Document.prototype, 'hidden', { configurable: true, get: () => away });
      }, away);
      await page.goto(`${base}/prices`); await page.waitForFunction(() => window.sent.length);
      const { lcp } = await page.evaluate(() => sent.at(-1));
      must(away ? lcp === 0 : ENGINE !== 'chromium' || lcp > 0, `${away ? 'in the background' : 'in front'} the time to draw is ${lcp}`);
    }
  },
  'everything works with scripts turned off': async (_, base, browser) => {
    const page = await (await browser.newContext({ javaScriptEnabled: false })).newPage();
    await page.goto(`${base}/letter`); await fill(page, { body: 'No scripts here' }); await next(page);
    must((await page.textContent('.letter')).includes('No scripts here'), 'the letter is not shown'); await page.context().close();
  },
};

let bad = 0, n = 0;
await demo(8948, async (browser, base) => {
  await Promise.all([['phone', devices['iPhone 16']], ['computer', { viewport: { width: 1280, height: 800 } }]].map(async ([on, size]) => {
    for (const [name, walk] of Object.entries(JOURNEYS)) {
      const context = await browser.newContext(screen(size)), page = patient(await context.newPage()), errors = [];
      page.setDefaultTimeout(10000); page.on('pageerror', (e) => errors.push(e.message)); n++;
      try { await walk(page, base, browser); must(!errors.length, `script error: ${errors[0]}`); } catch (e) { bad++; console.log(`${on}: ${name}: ${e.message.split('\n')[0]}`); }
      await context.close();
    }
  }));
});
console.log(`${ENGINE}: ${n} journeys, ${bad ? `${bad} broken` : 'all good'}`);
process.exitCode = bad ? 1 : 0;
