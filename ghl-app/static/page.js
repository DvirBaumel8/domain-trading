(function () {
  var app = document.getElementById("app"), ctx = null;
  function post(path, body) {
    body.context = ctx;
    return fetch(path, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  }
  function say(t) { var s = document.getElementById("status"); if (s) s.textContent = t; }
  function load() {
    return post("/page/view", {}).then(function (r) { return r.text(); }).then(function (h) { app.innerHTML = h; bind(); });
  }
  function grow(t) { t.style.height = "auto"; t.style.height = t.scrollHeight + "px"; }
  function autogrow() {
    var t = document.getElementById("prompts");
    if (!t) return;
    t.addEventListener("input", function () { grow(t); });
    grow(t);
  }
  function bind11() {
    var sc = document.getElementById("sitecheck"), bs = document.getElementById("brand-save");
    if (sc) sc.onclick = function () {
      var out = document.getElementById("sitecheck-out");
      out.textContent = "Checking...";
      post("/page/sitecheck", {}).then(function (r) { return r.text(); }).then(function (t) {
        try { var j = JSON.parse(t); out.textContent = j.error ? j.error.message : ""; } catch (e) { out.innerHTML = t; }
      });
    };
    if (bs) bs.onclick = function () {
      var v = function (id) { return document.getElementById(id).value; }, st = document.getElementById("brand-status");
      post("/page/brand", {brand_name: v("brand_name"), logo_url: v("logo_url"), recipient: v("recipient"), postal_address: v("postal_address"),
        send_day: v("send_day"), watch: v("watch"), send_opt_in: document.getElementById("send_opt_in").checked})
        .then(function (r) { return r.json(); })
        .then(function (j) { st.textContent = j.error ? j.error.message : "Saved."; });
    };
  }
  function bind() {
    bind11();
    autogrow();
    var save = document.getElementById("save"), run = document.getElementById("run");
    if (!save) return;
    save.onclick = function () {
      var box = document.getElementById("prompts"), limit = parseInt(box.getAttribute("data-max-prompts"), 10);
      var lines = box.value.split("\n").map(function (x) { return x.trim(); }).filter(Boolean);
      if (limit > 0 && lines.length > limit) { say("Your plan allows up to " + limit + " prompts."); return; }
      post("/page/prompts", {prompts: lines}).then(function (r) { return r.json(); })
        .then(function (j) { if (j.error) { say(j.error.message); return; } load().then(function () { say("Saved."); }); });
    };
    run.onclick = function () {
      post("/page/run", {}).then(function (r) { return r.json(); })
        .then(function (j) { say(j.error ? j.error.message : "Run requested."); });
    };
  }
  window.addEventListener("message", function (e) {
    var d = e.data;
    if (e.source !== window.parent) return;
    if (d && d.message === "REQUEST_USER_DATA_RESPONSE" && d.payload) { ctx = d.payload; load(); }
  });
  autogrow();
  if (window.parent !== window) window.parent.postMessage({message: "REQUEST_USER_DATA"}, "*");
})();
