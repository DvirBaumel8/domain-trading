// /order (AVC_AGENT_CONNECT=1): sends the checked details to /api/intake, then shows the private page and the checkout link.
document.getElementById("order").addEventListener("submit", async function (e) {
  e.preventDefault();
  var f = e.target, m = document.getElementById("msg"), b = f.querySelector("button"), r, j = {};
  var retry = "Could not send. Please try again, or contact support.";
  b.disabled = true; m.textContent = "Sending…";
  try {
    r = await fetch("/api/intake", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(Object.fromEntries(new FormData(f).entries()))});
    j = await r.json();
  } catch (err) { j = {}; }
  b.disabled = false;
  if (!r || !r.ok || !j.order_id) { m.textContent = typeof j.error === "string" && j.error ? j.error : retry; return; }
  try { sessionStorage.setItem("aivis_order", j.status_url); } catch (err) {}
  document.getElementById("status").href = j.status_url;
  document.getElementById("pay").href = "/go/payLinkCheck?reference_id=" + encodeURIComponent(j.order_id);
  f.hidden = true; document.getElementById("lead").hidden = true; document.getElementById("done").hidden = false;
});
