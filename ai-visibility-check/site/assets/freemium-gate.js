// AVC_FREEMIUM_UI: the teaser, then an email field to see the rest on this page. Nothing is emailed.
// Served only with the flag on, appended to app.js (server.py, "assets/app.js"). It never touches app.js's own code:
// it reads the check answers through fetch and adds the headline and the gate form after app.js has drawn the result.
(function(){
  const C = window.AIVIS_CONFIG || {};
  const CONSENT = "I agree that AI Visibility Check may contact me about this result and about its services. I can ask to be removed at any time.";
  const SEEN = {};
  function gEsc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
  function headlineHtml(j){
    return `<h3 style="margin-top:0">${j.named_in ? "Named in the AI's answer" : "Not named in the AI's answer"}</h3>` +
      `<p class="small">One AI model, asked once, on ${gEsc(j.asked_on || "")}.</p>`;
  }
  function gateHtml(id, email){
    return `<form class="gate" data-id="${gEsc(id)}" style="margin-top:14px"><p><b>See the full list and the sources the AI used. Enter your email.</b></p>` +
      `<label>Email <input name="email" type="email" maxlength="160" required autocomplete="email" value="${gEsc(email || "")}"></label>` +
      `<div style="position:absolute;left:-9999px" aria-hidden="true"><input name="website" tabindex="-1" autocomplete="off"></div>` +
      `<p class="small"><label><input name="consent" type="checkbox"> ${gEsc(CONSENT)}</label></p>` +
      `<button class="btn" type="submit">Show the full result</button> <span class="small gate-msg"></span></form>`;
  }
  function restHtml(j){
    let h = "";
    if (j.names && j.names.length) {
      h += "<h4 style='margin:14px 0 4px'>More names the AI gave</h4><ul class='small' style='margin:4px 0 4px 18px'>" + j.names.map(x =>
        `<li>${gEsc(x.name)} — named by the AI${x.match ? " (" + gEsc(x.match) + ")" : ""}</li>`).join("") + "</ul>";
    }
    if (j.citations && j.citations.length) {
      h += "<h4 style='margin:14px 0 4px'>Sources the AI searched (AI output, not verified)</h4><ul class='small' style='margin:4px 0 4px 18px'>" +
        j.citations.filter(c => /^https?:\/\//i.test(c.url || "")).map(c =>
          `<li><a href="${gEsc(c.url)}" target="_blank" rel="noopener noreferrer">${gEsc(c.title || c.url)}</a></li>`).join("") + "</ul>";
    }
    return h || "<p class='small'>There is nothing more to show for this check.</p>";
  }
  function wireGate(root){
    root.querySelectorAll("form.gate").forEach(g => {
      if (g.dataset.on) return; g.dataset.on = "1";
      g.addEventListener("submit", async e => {
        e.preventDefault();
        const msg = g.querySelector(".gate-msg"); msg.textContent = "";
        const body = {email: g.email.value, consent: g.consent.checked, website: g.website.value};
        try {
          const r = await fetch((C.apiBase || "") + "/api/check/" + g.dataset.id + "/unlock", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
          const j = await r.json();
          if (!r.ok) { msg.textContent = j.error || "Something went wrong."; return; }
          g.outerHTML = restHtml(j);
        } catch (err) { msg.textContent = "Something went wrong."; }
      });
    });
  }
  // keep the gated check answers (teaser form) so the observers below can draw the gate once app.js has drawn the result
  const realFetch = window.fetch;
  if (typeof realFetch === "function") {
    window.fetch = function(url, opts){
      const u = String(url), post = opts && String(opts.method || "").toUpperCase() === "POST";
      return realFetch.apply(this, arguments).then(async r => {
        try {
          if (/\/api\/check(\/[a-f0-9-]{36})?$/.test(u.split("?")[0])) {
            const j = await r.clone().json();
            if (j && j.gate) { SEEN[post ? "instant" : "poll"] = j; }
          }
        } catch (e) {}
        return r;
      });
    };
  }
  function payRow(root){ const a = root.querySelector("[data-pay]"); return a ? a.closest("p") : null; }
  function addGate(root, j, email, withHeadline){
    if (root.querySelector("form.gate")) return;
    const first = root.querySelector("p");
    if (withHeadline && first) {          // the "Done." line becomes the headline; the link to the free result stays
      const a = first.querySelector("a");
      const keep = a ? `<p>${a.outerHTML}</p>` : "";
      first.insertAdjacentHTML("beforebegin", headlineHtml(j) + keep);
      first.remove();
    }
    const pay = payRow(root), note = pay ? pay.previousElementSibling : null;
    const html = gateHtml(j.id || root.dataset.id, email);
    if (note && note.classList.contains("small")) note.insertAdjacentHTML("beforebegin", html);
    else if (pay) pay.insertAdjacentHTML("beforebegin", html);
    else root.insertAdjacentHTML("beforeend", html);
    wireGate(root);
  }
  function formEmail(){ const e = document.getElementById("email"); return e ? e.value : ""; }
  const out = document.getElementById("result");
  if (out) {
    new MutationObserver(() => {
      const p = document.getElementById("poll");
      if (p && SEEN.poll && p.querySelector("a[href]") && /Done\./.test(p.textContent) && !p.querySelector("form.gate")) {
        const j = SEEN.poll; SEEN.poll = null; addGate(p, {...j, id: p.dataset.id}, formEmail(), true);
      } else if (!p && SEEN.instant && payRow(out) && !out.querySelector("form.gate")) {
        const j = SEEN.instant; SEEN.instant = null; addGate(out, j, formEmail(), false);
      }
    }).observe(out, {childList: true, subtree: true});
  }
})();
