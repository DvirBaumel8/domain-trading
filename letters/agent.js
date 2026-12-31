// For an assistant inside the browser (WebMCP): the tools of /mcp, on every page. Without such an assistant this does nothing and asks for nothing.
(() => {
  const assistant = document.modelContext || navigator.modelContext;
  if (!assistant?.registerTool) return;
  const ask = async (method, params) => {
    const answer = await fetch('/mcp', { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }) });
    const said = await answer.json();
    if (!said.result) throw new Error(said.error?.message || 'Request failed');
    return said.result;
  };
  ask('tools/list', {}).then(({ tools }) => {
    for (const { name, description, inputSchema, annotations } of tools) {
      Promise.resolve(assistant.registerTool({ name, description, inputSchema, annotations, execute: async (args) => (await ask('tools/call', { name, arguments: args || {} })).content[0].text })).catch(() => {});
    }
  }).catch(() => {});
})();
