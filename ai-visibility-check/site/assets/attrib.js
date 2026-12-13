(function(){
  // CR-dist-1 first touch (served in front of track.js only when AVC_ATTRIB=1 and AVC_TRACK=1). No cookie:
  // sessionStorage "aivis_ft" is written once per session at load, as "referrer host|utm_source|utm_medium|landing path".
  // Host only, never the referrer's path or query. Anything that does not fit is dropped. Errors are ignored.
  var K = "aivis_ft", F = /^[a-z0-9._-]{1,32}$/, H = /^[a-z0-9.-]{1,80}$/;
  function field(v, re){ v = (v || "").trim().toLowerCase(); return re.test(v) ? v : ""; }
  var ft = "";
  try { ft = sessionStorage.getItem(K) || ""; } catch (e) {}
  if (!ft) {
    var rh = "", q = null;
    try { rh = field(new URL(document.referrer).hostname, H); } catch (e) {}
    if (rh === location.hostname) rh = "";
    try { q = new URLSearchParams(location.search); } catch (e) {}
    var lp = location.pathname === "/index.html" ? "/" : location.pathname;
    if (lp.length > 80 || lp.indexOf("|") >= 0) lp = "";
    ft = [rh, field(q && q.get("utm_source"), F), field(q && q.get("utm_medium"), F), lp].join("|");
    try { sessionStorage.setItem(K, ft); } catch (e) {}
  }
  // the view beacon and the free check carry it: a JSON body to /api/t or /api/check gets "ft"
  var orig = window.fetch;
  if (orig) {
    window.fetch = function(url, opts){
      try {
        var p = typeof url === "string" ? new URL(url, location.href) : null;
        if (p && p.origin === location.origin && (p.pathname === "/api/t" || p.pathname === "/api/check")
            && opts && opts.method === "POST" && typeof opts.body === "string") {
          var b = JSON.parse(opts.body);
          if (b && typeof b === "object" && !("ft" in b)) { b.ft = ft; opts = Object.assign({}, opts, {body: JSON.stringify(b)}); }
        }
      } catch (e) {}
      return orig.call(this, url, opts);
    };
  }
  // a checkout click: /go/<key> links get &ft=... (the server reads only that)
  document.addEventListener("click", function(e){
    try {
      var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
      if (!a) return;
      var u = new URL(a.getAttribute("href"), location.href);
      if (u.origin !== location.origin || u.pathname.indexOf("/go/") !== 0 || u.searchParams.has("ft")) return;
      u.searchParams.set("ft", ft);
      a.setAttribute("href", u.pathname + u.search);
    } catch (err) {}
  }, true);
})();
