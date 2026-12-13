(function () {
  var box = document.getElementById("view"), ctx = null;
  function post(path, body, cb) {
    var x = new XMLHttpRequest();
    x.open("POST", path); x.setRequestHeader("Content-Type", "application/json");
    x.onload = function () { cb(x.responseText); };
    x.send(JSON.stringify(body));
  }
  function load() { post("/page/view", {context: ctx}, function (h) { box.innerHTML = h; bind(); }); }
  function bind() {
    var f = document.getElementById("domain-form");
    if (!f) return;
    f.addEventListener("submit", function (e) {
      e.preventDefault();
      post("/page/domain", {context: ctx, domain: document.getElementById("domain").value}, function (h) { box.innerHTML = h; bind(); });
    });
  }
  window.addEventListener("message", function (e) {
    var d = e.data;
    if (d && d.message === "REQUEST_USER_DATA_RESPONSE" && d.payload) { ctx = d.payload; load(); }
  });
  if (window.parent !== window) window.parent.postMessage({message: "REQUEST_USER_DATA"}, "*");
})();
