// AVC_AGENT_CONNECT=1 only. (1) Offers the tools of /mcp to an assistant inside the browser (WebMCP). (2) On the thank-you
// page after an order made on /order: the details are already saved, so the form is not shown again.
(function () {
  var mc = document.modelContext || navigator.modelContext;
  async function rpc(method, params) {
    var r = await fetch("/mcp", {method: "POST", headers: {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
      body: JSON.stringify({jsonrpc: "2.0", id: 1, method: method, params: params})});
    var j = await r.json();
    if (!j.result) throw new Error(j.error ? j.error.message : "Request failed");
    return j.result;
  }
  if (mc && mc.registerTool) rpc("tools/list", {}).then(function (l) {
    l.tools.forEach(function (t) {
      Promise.resolve(mc.registerTool({name: t.name, description: t.description, inputSchema: t.inputSchema,
        annotations: {readOnlyHint: true},
        execute: async function (args) { return (await rpc("tools/call", {name: t.name, arguments: args || {}})).content[0].text; }})).catch(function () {});
    });
  }).catch(function () {});
  var f = document.getElementById("intake"), u = "";
  try { u = sessionStorage.getItem("aivis_order") || ""; } catch (e) {}
  if (f && /^\/status\/[A-Za-z0-9_-]+$/.test(u)) {
    var p = document.createElement("p"), a = document.createElement("a");
    p.className = "card"; a.href = u; a.textContent = "your private page";
    p.append("Your details are already saved. Your report and its due date appear on ", a, ". Bookmark it.");
    f.replaceWith(p);
  }
})();
