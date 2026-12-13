// CR-dist-2 (AVC_SHARE): an opt-in public link to a finished free check. Served only with the switch on, appended to
// app.js (server.py, "assets/app.js"). It reads the check through fetch and adds the box after app.js drew the result.
(function(){
  const BOX = "Create a public link to this result. It shows your business name, city and this result, nothing else.";
  const SEEN = {};
  function sEsc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
  async function offer(p){
    const id = p.dataset.id; if (!id || SEEN[id]) return; SEEN[id] = 1;
    let j; try { j = await (await fetch("/api/check/" + encodeURIComponent(id))).json(); } catch (e) { return; }
    if (!j || j.status !== "done" || !(j.named_in >= 1)) return;
    const box = document.createElement("div"); box.className = "share small"; box.style.marginTop = "14px";
    box.innerHTML = `<label><input type="checkbox" class="share-ok"> ${sEsc(BOX)}</label> <button class="btn share-go" type="button" disabled>Create public link</button><div class="share-out"></div>`;
    p.appendChild(box);
    const ok = box.querySelector(".share-ok"), go = box.querySelector(".share-go"), out = box.querySelector(".share-out");
    ok.addEventListener("change", () => { go.disabled = !ok.checked; });
    go.addEventListener("click", async () => {
      if (!ok.checked) return; go.disabled = true;
      try {
        const r = await fetch("/api/share", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({id: id, confirm: true})});
        const s = await r.json();
        if (!r.ok) { out.textContent = s.error || "Could not make the link."; return; }
        out.innerHTML = `<p>Your public link: <a href="${sEsc(s.url)}" target="_blank" rel="noopener">${sEsc(s.url)}</a></p>` +
          `<p>Badge for your website (HTML):</p><textarea readonly rows="3" style="width:100%">${sEsc(s.badge_html)}</textarea>` +
          `<p>Markdown:</p><textarea readonly rows="2" style="width:100%">${sEsc(s.badge_md)}</textarea>` +
          `<p><b>Removal code (shown once, keep it):</b> <code>${sEsc(s.delete_token)}</code></p>`;
      } catch (e) { out.textContent = "Could not make the link."; }
    });
  }
  const out = document.getElementById("result"); if (!out) return;
  new MutationObserver(() => {
    const p = document.getElementById("poll");
    if (p && p.querySelector("a[href^='/free/']")) offer(p);
  }).observe(out, {childList: true, subtree: true});
})();
