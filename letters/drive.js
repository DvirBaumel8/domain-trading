// "Choose from Google Drive" on the upload page. Nothing of Google's is loaded before the button is pressed. The person signs in at Google and picks; we may open only what was picked
// (`drive.file`), the browser itself fetches it and puts it into the file box, and then the permission is given back. Our server never sees the Google account or its token.
const press = document.getElementById('drive'), box = document.getElementById('file');
if (press && box && matchMedia('(pointer: fine)').matches) {        // a phone's own "choose file" already opens Google Drive when the app is there, and Google's window is made for a computer
  const client = press.dataset.client, words = press.textContent, said = document.getElementById('drive-said'), DOC = 'application/vnd.google-apps.document';
  const kinds = box.accept.split(',').filter((x) => x.includes('/')), MOST = 30e6;
  const load = (src) => new Promise((done, fail) => { const s = document.createElement('script'); Object.assign(s, { src, onload: done, onerror: () => { s.remove(); fail(new Error('load')); } }); document.head.append(s); });
  let ready;
  const google_ = () => ready ??= Promise.all([load('https://accounts.google.com/gsi/client'), load('https://apis.google.com/js/api.js').then(() => new Promise((done) => gapi.load('picker', done)))]).catch((err) => { ready = null; throw err; });
  const allow = () => new Promise((done, fail) => google.accounts.oauth2.initTokenClient({ client_id: client, scope: 'https://www.googleapis.com/auth/drive.file',
    callback: (r) => r.access_token ? done(r.access_token) : fail(new Error('no')), error_callback: (err) => fail(new Error(err.type === 'popup_failed_to_open' ? 'popup' : 'no')) }).requestAccessToken());
  const pick = (token) => new Promise((done) => {
    const P = google.picker, view = new P.DocsView(P.ViewId.DOCS).setMimeTypes([...kinds, DOC].join(',')).setMode(P.DocsViewMode.LIST);
    new P.PickerBuilder().addView(view).enableFeature(P.Feature.MULTISELECT_ENABLED).setOAuthToken(token).setAppId(client.split('-')[0]).setOrigin(location.origin)
      .setCallback((r) => { if (r.action === P.Action.PICKED) done(r.docs); else if (r.action === P.Action.CANCEL) done([]); }).build().setVisible(true);
  });
  const fetched = async (doc, token) => {
    if (Number(doc.sizeBytes) > MOST) throw new Error('big');
    const made = doc.mimeType === DOC, url = `https://www.googleapis.com/drive/v3/files/${encodeURIComponent(doc.id)}` + (made ? '/export?mimeType=application%2Fpdf' : '?alt=media');
    const answer = await fetch(url, { headers: { Authorization: `Bearer ${token}` } });
    if (!answer.ok) throw new Error('fetch');
    return new File([await answer.blob()], made ? doc.name + '.pdf' : doc.name, { type: made ? 'application/pdf' : doc.mimeType });
  };
  const SAY = { popup: 'Your browser held back Google\'s window. Please press the button once more.', no: '', big: 'This file is too big to mail.', load: 'We could not reach Google Drive. Please choose the file from your computer.', fetch: 'Google Drive did not give us this file. Please download it and choose it from your computer.' };
  press.onclick = async () => {
    press.disabled = true; said.textContent = '';
    let token;
    try {
      await google_();
      token = await allow();
      const docs = await pick(token);
      if (docs.length) {
        press.textContent = 'Fetching your file...';
        const bag = new DataTransfer();
        for (const doc of docs.slice(0, 31)) bag.items.add(await fetched(doc, token));
        box.files = bag.files;
        box.dispatchEvent(new Event('change', { bubbles: true }));
      }
    } catch (err) { said.textContent = SAY[err.message] ?? SAY.fetch; }
    if (token) google.accounts.oauth2.revoke(token, () => {});
    press.disabled = false; press.textContent = words;
  };
  press.hidden = false;
}
