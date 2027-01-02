# What the site offers AI agents

Asked for by the owner on 2 January 2027. Code: `web/agents.py`, `web/mcp_protocol.py`, `web/webmcp.js`, and the structured data and `robots.txt` in `web/seo.py`.

| Address | What it is |
| --- | --- |
| `/en/` | HTML as before. With `Accept: text/markdown` ahead of HTML, the page's features, shelf, learning series, contact details and links as Markdown. `Vary: Accept`, and a `Link` header to `/llms.txt`, to this Markdown and to the server card. |
| `/llms.txt` | A short guide: who runs the site, its key pages, the published books (up to 500) and the free learning series. |
| `/mcp` | A Model Context Protocol server (2026-07-28, 2025-11-25 and 2025-06-18) with three read-only tools: `search_books`, `get_book`, `list_learning_series`. |
| `/mcp/server-card` | Its server card in the form in force, SEP-2127. |
| `/.well-known/mcp/server-card.json` | The same card at the earlier address of SEP-1649, with that proposal's extra fields. |
| `/webmcp.js` | Registers the same tools in a browser that has WebMCP. Public pages load it; account pages and the offline page do not. |
| `/robots.txt` | `Content-Signal: search=yes, ai-train=no`. |

Rules the code keeps:

- Only what a signed-out visitor in the same country sees. The tools never return the text of a book.
- `/mcp` never sees a cookie, and accepts a browser's call only from the site itself. Tool calls share the budget of `/api/v1/search` (30 a minute for one network).
- The country rule stands: where the site is not open, these addresses answer 403, as the library does. That holds for an agent whose own servers are in such a country, too.
- Contact details are those of `/en/contact/`. That page gives no telephone number, so none is claimed.
- No static file changed, so a release needs no new `STATIC_RELEASE_ID`.

WebMCP is a draft whose entry point has been renamed twice; `web/webmcp.js` serves all three names. Look at it again when Chrome's documentation (<https://developer.chrome.com/docs/ai/webmcp>) drops one.

## Checking the live site after a deploy

```sh
S=https://theearnalism.com
curl -sI $S/en/ | grep -i -E '^(link|vary|content-type)'
curl -s -H 'Accept: text/markdown' -D - $S/en/ | head -20
curl -s $S/llms.txt | head; curl -s $S/robots.txt; curl -s $S/.well-known/mcp/server-card.json
curl -s $S/mcp -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_books","arguments":{"limit":3}}}'
```
