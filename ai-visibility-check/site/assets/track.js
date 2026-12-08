(function(){
  // Usage count beacon (AVC_TRACK=1 only). One POST per page path per browser session, after the page has been
  // visible for about 2 seconds. No cookie; sessionStorage holds only the once-per-session flag. Errors are ignored.
  var K = "aivis_ref", OK = /^[A-Za-z0-9._-]{1,32}$/, NEED = 2000;
  function clean(v){ if (typeof v !== "string") return ""; v = v.trim(); return OK.test(v) ? v.toLowerCase() : ""; }
  var path = location.pathname === "/index.html" ? "/" : location.pathname;
  var flag = "aivis_tv:" + path, sent = false;
  try { if (sessionStorage.getItem(flag)) return; } catch (e) {}
  function ref(){
    var r = "";
    try { r = clean(sessionStorage.getItem(K)); } catch (e) {}
    if (!r) { try { r = clean(new URLSearchParams(location.search).get("ref")); } catch (e) {} }
    return r;
  }
  function send(){
    if (sent) return; sent = true;
    try { sessionStorage.setItem(flag, "1"); } catch (e) {}
    try {
      fetch("/api/t", {method: "POST", headers: {"Content-Type": "application/json"}, keepalive: true,
        credentials: "omit", body: JSON.stringify({k: "view", p: path, ref: ref()})}).catch(function(){});
    } catch (e) {}
  }
  var left = NEED, started = 0, timer = null;
  function visible(){ return document.visibilityState === "visible"; }
  function run(){
    if (sent || timer !== null || !visible()) return;
    started = Date.now();
    timer = setTimeout(function(){ timer = null; send(); }, left);
  }
  function pause(){
    if (timer === null) return;
    clearTimeout(timer); timer = null;
    left = Math.max(0, left - (Date.now() - started));
  }
  document.addEventListener("visibilitychange", function(){ if (visible()) run(); else pause(); });
  run();
})();
