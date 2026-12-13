/* R1 AI Accuracy Audit intake form (CR-R1-ACCURACY part 3). Served only with AVC_ACCURACY=1.
   Posts JSON to /api/intake-accuracy. All validation (US only included) stays in the server; its message is shown as is. */
(function () {
  var form = document.getElementById("accuracy-form");
  if (!form) return;
  var DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
  var msg = document.getElementById("msg");
  function val(name) { var el = form.elements[name]; return el ? String(el.value || "").trim() : ""; }
  function syncDay(day) {
    var closed = form.elements["closed_" + day].checked;
    form.elements["open_" + day].disabled = closed;
    form.elements["close_" + day].disabled = closed;
  }
  DAYS.forEach(function (d) {
    form.elements["closed_" + d].addEventListener("change", function () { syncDay(d); });
    syncDay(d);
  });
  function hours() {
    return DAYS.map(function (d) {
      if (form.elements["closed_" + d].checked) return "closed";
      return val("open_" + d) + "-" + val("close_" + d);
    });
  }
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    if (!form.elements["consent"].checked) { msg.textContent = "Tick the box to confirm you own this business or are authorised to ask for this check."; return; }
    var body = {
      business_name: val("business_name"), city: val("city"), niche: val("niche"), street: val("street"), zip: val("zip"),
      phone: val("phone"), hours: hours(), website: val("website"),
      services: [val("service1"), val("service2"), val("service3")].filter(Boolean),
      email: val("email"), consent: true
    };
    var btn = document.getElementById("accuracy-submit");
    btn.disabled = true; msg.textContent = "";
    fetch("/api/intake-accuracy", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (res) {
        if (!res.ok) { msg.textContent = (res.j && (res.j.error || res.j.message)) || "Please check the form and try again."; btn.disabled = false; return; }
        var pay = document.getElementById("pay");
        var link = document.getElementById("statuslink");
        if (link) link.setAttribute("href", res.j.status_url);
        if (pay) { pay.hidden = false; pay.scrollIntoView(); }
        else { msg.textContent = "Your details are saved."; }
        form.hidden = true;
      })
      .catch(function () { msg.textContent = "Something went wrong. Please try again."; btn.disabled = false; });
  });
})();
