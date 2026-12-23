import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";
import test from "node:test";

const source = readFileSync("static/maison/app.js", "utf8");

/** Enough of an element for the saved list of the member's Vault. */
function element(tag) {
  return {
    tag,
    children: [],
    dataset: {},
    textContent: "",
    append(...nodes) { this.children.push(...nodes); },
    replaceChildren(...nodes) { this.children = nodes; },
    setAttribute() {},
    addEventListener() {},
  };
}

/** Runs the real file on a Vault page whose saved list holds one edition by each list of creators, and returns their author lines. */
async function authorLines(creatorLists) {
  const items = creatorLists.map((creators, i) => ({ edition_id: `e${i}`, card: { title: "A title", locale: "en", creators } }));
  const nodes = { "#vault-content": element("section"), "#vault-items": element("div"), "#vault-retry": element("button"), "#vault-more": element("button") };
  nodes["#vault-content"].dataset.tab = "saved";
  let done;
  const loaded = new Promise((resolve) => { done = resolve; });
  nodes["#vault-content"].setAttribute = (name, value) => { if (name === "aria-busy" && value === "false") done(); };
  const window = { addEventListener() {} };
  vm.runInNewContext(source, {
    window,
    document: {
      getElementById: () => null,
      documentElement: { dataset: {} },
      querySelector: (selector) => nodes[selector] ?? null,
      querySelectorAll: () => [],
      createElement: element,
    },
    navigator: { onLine: true },
    location: { origin: "http://127.0.0.1" },
    URL,
    AbortController,
    fetch: async () => ({ ok: true, status: 200, json: async () => ({ items }) }),
  });
  await loaded;
  return nodes["#vault-items"].children.map((article) => article.children.at(-1).children.find((node) => node.tag === "p"));
}

test("app.js: an author line takes the language of the script most of it is written in, as the server's does", async () => {
  const cases = [
    [["রবীন্দ্রনাথ ঠাকুর"], "bn"],
    [["Rabindranath Tagore"], "en"],
    // A mixed list goes by its letters taken together, joined as they are shown.
    [["রবীন্দ্রনাথ ঠাকুর", "Rabindranath Tagore", "William Radice"], "en"],
    [["রবীন্দ্রনাথ ঠাকুর", "সুকুমার রায়", "W. Radice"], "bn"],
    // A tie, and a name with no letters of either script: no language of its own.
    [["অআ", "ab"], undefined],
    [["1905"], undefined],
  ];
  const lines = await authorLines(cases.map(([creators]) => creators));
  assert.equal(lines.length, cases.length);
  assert.deepEqual(lines.map((line) => [line.textContent, line.lang]), cases.map(([creators, lang]) => [creators.join(", "), lang]));
});
