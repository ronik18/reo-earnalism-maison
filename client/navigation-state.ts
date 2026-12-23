export function internalPageURL(
  href: string,
  current: string,
): URL | undefined {
  const url = new URL(href, current),
    base = new URL(current);
  if (
    url.origin !== base.origin ||
    !/^\/(en|bn)\//.test(url.pathname) ||
    /\/(sign-in|email-sign-in|sign-up|sign-out|password-reset|verify-email|independent-account|offline)(\/|$)/.test(
      url.pathname,
    ) ||
    (url.pathname === base.pathname && url.search === base.search && !!url.hash)
  )
    return;
  return url;
}
export function preservePlayer(
  currentMember: string | undefined,
  nextMember: string | undefined,
  status: number,
  contentType: string,
): boolean {
  return (
    currentMember === "true" &&
    nextMember === "true" &&
    status === 200 &&
    contentType.includes("text/html")
  );
}

/** Whether a redirect took the request to another page, or another site, than the one asked for. */
export function landedElsewhere(
  response: Pick<Response, "redirected" | "url">,
  asked: URL,
): boolean {
  if (!response.redirected) return false;
  const landed = new URL(response.url);
  return landed.origin !== asked.origin || landed.pathname !== asked.pathname;
}
/**
 * Whether both pages have the same design's frame around them: the body of the newer one says data-tt="shell". The two
 * frames have their own scripts, which start once with the document, so a page in the other one has to be loaded whole.
 */
export function sameDesign(
  current: Pick<HTMLElement, "dataset">,
  next: Pick<HTMLElement, "dataset">,
): boolean {
  return current.dataset.tt === next.dataset.tt;
}

type PageBody = Pick<HTMLElement, "className" | "lang" | "dataset">;
/**
 * The body element stays while audio plays, so these follow the page: its class list (theme, route state, motion),
 * language, route, member and offline attributes, and the reader theme saved to the account. Any other attribute a
 * page's body gains has to be added here.
 */
export function adoptBody(current: PageBody, next: PageBody): void {
  current.className = next.className + " has-persistent-player";
  current.lang = next.lang;
  current.dataset.route = next.dataset.route;
  current.dataset.member = next.dataset.member;
  current.dataset.memberId = next.dataset.memberId;
  current.dataset.offlineEnabled = next.dataset.offlineEnabled;
  // Only a page with a saved theme has this one, and assigning undefined would write the word "undefined".
  if (next.dataset.readerThemeSaved === undefined)
    delete current.dataset.readerThemeSaved;
  else current.dataset.readerThemeSaved = next.dataset.readerThemeSaved;
}

export function trustedIslandModule(
  src: string,
  currentBundleURL: string,
): boolean {
  try {
    const current = new URL(currentBundleURL),
      base = new URL(".", current),
      candidate = new URL(src, current);
    const file = candidate.pathname.slice(base.pathname.length);
    return (
      candidate.origin === base.origin &&
      candidate.pathname.startsWith(base.pathname) &&
      !candidate.username &&
      !candidate.password &&
      !candidate.search &&
      !candidate.hash &&
      /^[a-z][a-z0-9-]*\.js$/i.test(file)
    );
  } catch {
    return false;
  }
}
export function sameShellBuild(
  nextShellURL: string,
  currentBundleURL: string,
): boolean {
  try {
    return (
      trustedIslandModule(nextShellURL, currentBundleURL) &&
      new URL(nextShellURL, currentBundleURL).href ===
        new URL(currentBundleURL).href
    );
  } catch {
    return false;
  }
}

/** The address of a style sheet or script of this site, whole; nothing for any other address, which is then left alone. */
export function siteAsset(
  address: string | null,
  extension: ".css" | ".js",
  pageURL: string,
  currentBundleURL: string,
): string | undefined {
  if (!address) return;
  try {
    // The bundles are in maison/dist/ of the static files, on this origin or on the asset host the security policy names.
    const root = new URL("../", currentBundleURL),
      asset = new URL(address, pageURL);
    if (
      asset.origin === root.origin &&
      asset.pathname.startsWith(root.pathname) &&
      asset.pathname.endsWith(extension) &&
      !asset.username &&
      !asset.password
    )
      return asset.href;
  } catch {
    /* Not an address. */
  }
}

type PageAssets = {
  pageURL: string;
  currentBundleURL: string;
  signal: AbortSignal;
  /** The longest a page waits for its styles and scripts, in milliseconds. */
  patience?: number;
};
const STYLES = 'link[rel="stylesheet"]';
/**
 * Brings in the style sheets and head scripts the next page names and this document lacks, and waits for them, each
 * loaded or failed. Call the returned function as the page is put in place: the new sheets start to apply and those only
 * the last page used go. Until then they apply to nothing, and an aborted navigation takes them away again.
 *
 * Sheets keep the next page's order, because rules of equal weight are settled by it. The sheets of the player
 * (link.pl-css) stay as long as the document: the player goes on after its page.
 * A script runs once in the document's life, before the page it is for is in place, so it has to start on
 * "maison:navigated" too, as tt/home.js does. Scripts in the body are not taken: the bundles there are mounted by
 * navigatePage, and room/reader-theme.js only does ahead of the first paint what the reader does as it mounts.
 */
export async function adoptPageAssets(
  current: Document,
  next: Document,
  { pageURL, currentBundleURL, signal, patience = 3000 }: PageAssets,
): Promise<() => void> {
  const present = Array.from(
    current.head.querySelectorAll<HTMLLinkElement>(STYLES),
  );
  const used = new Set<HTMLLinkElement>(),
    added: { link: HTMLLinkElement; media: string }[] = [],
    loading: Promise<void>[] = [];
  const settled = (node: HTMLElement) =>
    new Promise<void>((resolve) => {
      node.addEventListener("load", () => resolve(), { once: true });
      const failed = () => {
        // Left in the head it would count as loaded, and never be asked for again.
        node.remove();
        resolve();
      };
      node.addEventListener("error", failed, { once: true });
    });

  let last: HTMLLinkElement | undefined,
    from = 0;
  for (const source of Array.from(
    next.head.querySelectorAll<HTMLLinkElement>(STYLES),
  )) {
    const href = siteAsset(
      source.getAttribute("href"),
      ".css",
      pageURL,
      currentBundleURL,
    );
    if (!href) continue;
    const at = present.findIndex(
      (link, index) => index >= from && link.href === href,
    );
    let link = present[at];
    if (link) from = at + 1;
    else {
      link = current.importNode(source, true);
      link.href = href;
      added.push({ link, media: link.media });
      link.media = "not all";
      loading.push(settled(link));
      if (last) last.after(link);
      else current.head.append(link);
    }
    used.add(link);
    last = link;
  }

  // By path: a script already running is not run again because a newer version of it has been released.
  const running = new Set(
    Array.from(
      current.head.querySelectorAll<HTMLScriptElement>("script[src]"),
    ).map((script) => new URL(script.src).pathname),
  );
  for (const source of Array.from(
    next.head.querySelectorAll<HTMLScriptElement>(
      'script[src]:not([type="module"])',
    ),
  )) {
    const src = siteAsset(
      source.getAttribute("src"),
      ".js",
      pageURL,
      currentBundleURL,
    );
    if (!src || running.has(new URL(src).pathname)) continue;
    running.add(new URL(src).pathname);
    // A script element copied from a parsed document never runs.
    const script = current.createElement("script");
    script.src = src;
    script.async = false;
    loading.push(settled(script));
    current.head.append(script);
  }

  const withdraw = () => added.forEach(({ link }) => link.remove());
  signal.addEventListener("abort", withdraw, { once: true });
  if (loading.length) {
    let timer: ReturnType<typeof setTimeout> | undefined;
    await Promise.race([
      Promise.all(loading),
      new Promise<void>((resolve) => {
        timer = setTimeout(resolve, patience);
        signal.addEventListener("abort", () => resolve(), { once: true });
      }),
    ]);
    clearTimeout(timer);
  }
  return () => {
    signal.removeEventListener("abort", withdraw);
    for (const { link, media } of added) link.media = media;
    const hrefs = new Set(Array.from(used, (link) => link.href));
    for (const link of present)
      if (
        !used.has(link) &&
        (!link.classList.contains("pl-css") || hrefs.has(link.href))
      )
        link.remove();
  };
}

export class LatestNavigation {
  private active?: AbortController;
  begin() {
    this.active?.abort();
    return (this.active = new AbortController());
  }
  current(controller: AbortController) {
    return this.active === controller && !controller.signal.aborted;
  }
  finish(controller: AbortController) {
    if (this.active === controller) this.active = undefined;
  }
}
