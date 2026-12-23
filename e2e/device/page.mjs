// What the drivers of a Chromium page share (Android's Chrome and the self-test): navigation, measurements, the fonts
// that drew a text, and everything that goes wrong on the page.
import { measureInPage } from "./measure.mjs";

export async function chromiumPage(page, base) {
  const faults = [];
  const origin = new URL(base).origin;
  page.on("console", (message) => message.type() === "error" && faults.push(`console: ${message.text()} ${message.location().url}`));
  page.on("pageerror", (error) => faults.push(`script: ${error}`));
  page.on("response", (response) => response.status() >= 400 && response.url().startsWith(origin) && faults.push(`answered ${response.status()}: ${response.url()}`));
  page.on("requestfailed", (request) => {
    // A player gives up a range request when it seeks or a page when it is left: that is not a failure.
    if (request.failure()?.errorText !== "net::ERR_ABORTED") faults.push(`failed: ${request.url()} ${request.failure()?.errorText}`);
  });
  page.on("request", (request) => { if (/^https?:/.test(request.url()) && !request.url().startsWith(origin)) faults.push(`outside: ${request.url()}`); });
  await page.exposeBinding("devicePolicyFault", (_, text) => faults.push(`policy: ${text}`));
  await page.addInitScript(() => addEventListener("securitypolicyviolation", (event) => window.devicePolicyFault?.(`${event.violatedDirective} ${event.blockedURI}`)));
  const session = await page.context().newCDPSession(page);
  const probe = (name, argument) => page.evaluate(measureInPage, [name, argument ?? null]);
  return {
    probe,
    session,
    completeFaults: true,
    navigate: (url) => page.goto(url, { waitUntil: "load" }),
    faults: () => faults.splice(0),
    async fonts() {
      const fonts = await probe("fonts");
      await session.send("DOM.enable");
      await session.send("CSS.enable");
      const { root } = await session.send("DOM.getDocument", { depth: 0 });
      for (const sample of fonts.samples) {
        const { nodeId } = await session.send("DOM.querySelector", { nodeId: root.nodeId, selector: `[data-device-font="${sample.key}"]` });
        if (nodeId) sample.platform = (await session.send("CSS.getPlatformFontsForNode", { nodeId })).fonts;
      }
      return fonts;
    },
  };
}
