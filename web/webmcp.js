/* WebMCP: the library's public, read-only tools for an agent working in this browser. Served at /webmcp.js by web.agents,
   which fills in the two capitals below. Each tool asks the same /mcp address that agents outside a browser use, without
   the reader's cookies, so it can see nothing but what the site shows to everyone. Nothing happens in a browser without
   the API. The API has had three names, all still in use: window.toolManager is the draft of December 2026,
   document.modelContext is Chrome's, and navigator.modelContext is the first one. */
(() => {
  "use strict";
  const version = __VERSION__, tools = __TOOLS__;
  const prefix = "io.modelcontextprotocol/";

  async function call(name, input, signal) {
    const response = await fetch("/mcp", {
      method: "POST",
      credentials: "omit",
      cache: "no-store",
      signal,
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json, text/event-stream",
        "MCP-Protocol-Version": version,
        "Mcp-Method": "tools/call",
        "Mcp-Name": name,
      },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 1,
        method: "tools/call",
        params: {
          name,
          arguments: input || {},
          _meta: { [prefix + "protocolVersion"]: version, [prefix + "clientCapabilities"]: {} },
        },
      }),
    });
    if (!response.ok) throw new Error(`The library did not answer (${response.status}). Try again in a minute.`);
    const { result, error } = await response.json();
    if (error) throw new Error(error.message);
    if (result.isError) throw new Error(result.content[0].text);
    return result.structuredContent;
  }

  function register(host, tool) {
    // Each name of the API refuses a tool it already has or a shape it does not know; the page goes on either way.
    try {
      Promise.resolve(host.registerTool(tool)).catch(() => {});
    } catch {}
  }

  for (const { name, title, description, inputSchema, outputSchema } of tools) {
    const execute = (input, options) => call(name, input, options && options.signal);
    const said = { title, description, inputSchema, outputSchema };
    if (window.toolManager && window.toolManager.registerTool)
      register(window.toolManager, {
        name,
        naturalLanguageProperties: { ...said, annotations: { effectHint: "none", outputTrustHint: "trusted", audienceHint: "user" } },
        execute,
      });
    for (const host of new Set([document.modelContext, navigator.modelContext]))
      if (host && host.registerTool) register(host, { name, ...said, annotations: { readOnlyHint: true }, execute });
  }
})();
