#!/usr/bin/env python3
"""Read-only check of a running site, for after a deploy. Exits 0 when nothing is wrong, 1 with a list of the faults.

    python e2e/live_smoke.py https://theearnalism.com

The public pages and everything the sitemap lists are opened as a guest, on a phone and a desktop screen. A fault is: a page
that does not answer 200 at its own address; a file that fails or answers 4xx or 5xx; a script or console error; a refusal
of the security policy; a broken picture; sideways scroll; a page its stylesheets do not style, or an empty stylesheet; an
install manifest that cannot be read.

It only reads. Any request that is not GET, HEAD or OPTIONS is answered in the browser and never sent, the site is told not
to count the visit, nothing is signed in, filled in or pressed, and no service worker is installed.

Not looked at: anything behind sign-in, the reader, the players, sound and film, payment, the Bengali-address redirects,
whether a cover that loaded is also painted, and the icons the manifest names.

Needs playwright and its browsers, and nothing of this repository besides this file. Engines come from
MAISON_BROWSER_ENGINES (chromium, firefox, webkit; Chromium alone by default); one that cannot start is a fault.
A proxy in HTTPS_PROXY is used for an address that is not on this machine.
"""
import argparse
import os
import sys
import time
import xml.etree.ElementTree as ET
from urllib.parse import urlsplit

from playwright.sync_api import Error, TimeoutError as PlaywrightTimeout, sync_playwright

PAGES = ("/en/", "/en/explore/", "/en/learn/", "/en/series/", "/en/pass/", "/en/sign-in/", "/en/sign-up/", "/en/contact/",
         "/en/privacy/", "/en/terms/", "/en/refunds/")
SIZES = {"phone": (390, 844, True), "desktop": (1440, 900, False)}
ENGINES = ("chromium", "firefox", "webkit")
READS = ("GET", "HEAD", "OPTIONS")
TIMEOUT, SETTLE = 30000, 15000  # milliseconds: to load a page, and for it to stop asking for files
LONGEST_WAIT = 60  # seconds, when the site says it has been asked too often

# Before any script of the page: ask not to be counted (client/funnel.ts), send no beacon, and report policy refusals.
QUIET = """try { localStorage.setItem('maison.funnel.off', '1'); } catch {}
Navigator.prototype.sendBeacon = () => true;
addEventListener('securitypolicyviolation', event => window.smokeFault(`policy: ${event.effectiveDirective} refused ${event.blockedURI}`));"""
# Compared with the stylesheets on and off: if nothing changes, they style nothing.
STYLED = """() => {
    const look = () => [document.documentElement, document.body, document.querySelector('h1'), document.querySelector('a')].filter(Boolean)
        .map(element => { const style = getComputedStyle(element);
            return [style.fontFamily, style.fontSize, style.marginTop, style.marginLeft, style.color, style.backgroundColor, style.display].join(); }).join('/');
    const styled = look(), sheets = [...document.styleSheets].filter(sheet => !sheet.disabled);
    sheets.forEach(sheet => { sheet.disabled = true; });
    const plain = look();
    sheets.forEach(sheet => { sheet.disabled = false; });
    return styled !== plain;
}"""
BROKEN_PICTURES = """async () => {
    const pictures = [...document.images];
    for (const picture of pictures) picture.loading = 'eager';
    await Promise.race([Promise.all(pictures.map(picture => picture.decode().catch(() => {}))), new Promise(done => setTimeout(done, 10000))]);
    return pictures.filter(picture => !picture.complete || !picture.naturalWidth).map(picture => (picture.currentSrc || picture.src).slice(0, 200));
}"""
SIDEWAYS = """() => {
    const width = document.documentElement.clientWidth, wide = document.documentElement.scrollWidth - width;
    if (wide <= 0) return null;
    // Not what a box that clips or scrolls keeps inside itself.
    const kept = element => { for (let box = element.parentElement; box && box !== document.body; box = box.parentElement)
        if (getComputedStyle(box).overflowX !== 'visible') return true; return false; };
    const out = [...document.querySelectorAll('body *')].filter(element => element.getBoundingClientRect().right > width + 1 && !kept(element))
        .slice(0, 3).map(element => `${element.tagName}.${element.getAttribute('class') || ''}`);
    return `${wide}px too wide: ${out.join(', ')}`;
}"""
# The security policy takes a manifest from the page's own origin only.
MANIFEST = """async () => {
    const link = document.querySelector('link[rel=manifest]');
    if (!link) return 'the page names none';
    if (new URL(link.href).origin !== location.origin) return `it is on another origin: ${link.href}`;
    try {
        const answer = await fetch(link.href);
        if (!answer.ok) return `it answered ${answer.status}`;
        const manifest = await answer.json();
        return manifest.name && (manifest.icons || []).length ? null : 'it has no name or no icons';
    } catch (error) { return `it cannot be read: ${error}`; }
}"""


def read_only(route):
    if route.request.method in READS:
        route.continue_()
    else:
        STOPPED.append(route.request.url)
        route.fulfill(status=204)


STOPPED = []  # the requests that were not sent


def manifest_fault(page, engine):
    """Chromium is also made to load it as an install would; the other engines cannot be asked to."""
    fault = page.evaluate(MANIFEST)
    if not fault and engine == "chromium":
        read = page.context.new_cdp_session(page).send("Page.getAppManifest")
        if read["errors"] or not read.get("data"):
            fault = f"the browser cannot read it: {[error['message'] for error in read['errors']]}"
    return fault


def check(context, engine, url):
    """(the faults of one page, how long to wait before asking again if the site refused for being asked too often)."""
    page, faults, styles, waits = context.new_page(), [], [], []
    page.set_default_timeout(TIMEOUT)
    page.expose_function("smokeFault", lambda text: faults.append(text))
    page.on("pageerror", lambda error: faults.append(f"script: {error}"))
    page.on("console", lambda message: faults.append(f"console: {message.text} {message.location.get('url', '')}".rstrip()) if message.type == "error" else None)

    def is_page(request):
        return request.is_navigation_request() and request.frame == page.main_frame

    def answered(answer):
        if answer.status == 429:
            waits.append(answer.headers.get("retry-after", ""))
        if answer.status >= 400 and not is_page(answer.request):
            faults.append(f"answer: {answer.status} {answer.url}")
        elif answer.status == 200 and answer.request.resource_type == "stylesheet":
            styles.append(answer)

    def failed(request):
        # A write is stopped by this check and never sent, so how it ends says nothing about the site.
        if not is_page(request) and request.method in READS:
            faults.append(f"failed: {request.url} ({request.failure})")
    page.on("response", answered)
    page.on("requestfailed", failed)
    try:
        answer = page.goto(url)
        if answer.status == 429:
            waits.append(answer.headers.get("retry-after", ""))
        if answer.status != 200:
            return [f"status: {answer.status}"], waits
        if answer.request.redirected_from:
            faults.append(f"redirect: sent on to {page.url}")
        try:
            page.wait_for_load_state("networkidle", timeout=SETTLE)
        except PlaywrightTimeout:
            faults.append(f"loading: still asking for files after {SETTLE // 1000} seconds")
        faults.extend(f"empty stylesheet: {sheet.url}" for sheet in styles if not sheet.body().strip())
        if not page.evaluate(STYLED):
            faults.append("unstyled: turning its stylesheets off changes nothing")
        faults.extend(f"broken image: {address}" for address in page.evaluate(BROKEN_PICTURES))
        wide = page.evaluate(SIDEWAYS)
        if wide:
            faults.append(f"sideways overflow: {wide}")
        manifest = manifest_fault(page, engine)
        if manifest:
            faults.append(f"manifest: {manifest}")
        page.wait_for_timeout(100)  # a refusal is told to the page just after what caused it
        return list(faults), waits
    except Error as error:
        return [*faults, f"did not load: {str(error).splitlines()[0]}"], waits
    finally:
        page.close()


def launch(playwright, engine, base):
    options = {}
    proxy = os.getenv("HTTPS_PROXY")
    if proxy and urlsplit(base).hostname not in ("127.0.0.1", "localhost", "::1"):
        options["proxy"] = {"server": proxy}
    try:
        return getattr(playwright, engine).launch(**options)
    except Error:
        # Where the browsers are installed by the system and not by playwright.
        if engine == "chromium" and os.path.exists("/opt/pw-browsers/chromium"):
            return playwright.chromium.launch(executable_path="/opt/pw-browsers/chromium", **options)
        raise


def open_context(browser, engine, width, height, touch):
    # Firefox has touch but no mobile mode in Playwright.
    phone = {"has_touch": True, **({} if engine == "firefox" else {"is_mobile": True})} if touch else {}
    context = browser.new_context(viewport={"width": width, "height": height}, reduced_motion="reduce", service_workers="block", **phone)
    context.set_default_timeout(TIMEOUT)
    context.add_init_script(QUIET)
    context.route("**/*", read_only)
    return context


def sitemap_paths(browser, engine, base, note):
    """The public pages, and every address of the sitemap asked for at the address being checked."""
    context = open_context(browser, engine, *SIZES["desktop"])
    try:
        answer = context.new_page().goto(base + "/sitemap.xml")
        if answer.status != 200:
            raise ValueError(f"status {answer.status}")
        listed = [urlsplit(element.text).path for element in ET.fromstring(answer.body()).iter() if element.tag.endswith("}loc")]
        if not any("/titles/" in path for path in listed):
            note("/sitemap.xml", "it lists no title page", engine)
    except (Error, ET.ParseError, ValueError) as error:
        note("/sitemap.xml", f"it cannot be read: {str(error).splitlines()[0]}", engine)
        listed = []
    finally:
        context.close()
    return list(dict.fromkeys([*PAGES, *listed]))


def run(base, engines, paths, pause):
    faults, checked = {}, set()

    def note(path, fault, where):
        places = faults.setdefault(path, {}).setdefault(fault, [])
        if where not in places:
            places.append(where)

    with sync_playwright() as playwright:
        for engine in engines:
            try:
                browser = launch(playwright, engine, base)
            except Error as error:
                note(engine, f"could not start: {str(error).splitlines()[0]}", engine)
                continue
            if paths is None:
                paths = sitemap_paths(browser, engine, base, note)
            for size, shape in SIZES.items():
                context = open_context(browser, engine, *shape)
                for path in paths:
                    time.sleep(pause)
                    listed, waits = check(context, engine, base + path)
                    if waits:
                        # The site limits how often one address may ask; wait as it says, and look once more.
                        time.sleep(min(int(waits[-1]) if waits[-1].isdigit() else LONGEST_WAIT, LONGEST_WAIT))
                        listed, _ = check(context, engine, base + path)
                    for fault in listed:
                        note(path, fault, f"{engine} {size}")
                    checked.add(path)
                print(f"  {engine} {size}: {len(paths)} pages looked at", flush=True)
                context.close()
            browser.close()
    return faults, checked


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("base_url")
    parser.add_argument("--path", action="append", help="check this page instead of the site's public ones; may be repeated")
    parser.add_argument("--pause", type=float, default=1.0, help="seconds between two pages (default 1)")
    options = parser.parse_args()
    address = urlsplit(options.base_url)
    if address.scheme not in ("http", "https") or not address.netloc:
        parser.error("base_url must be an http or https address")
    engines = [name.strip() for name in os.getenv("MAISON_BROWSER_ENGINES", "chromium").split(",") if name.strip()]
    if not engines or set(engines) - set(ENGINES):
        parser.error(f"MAISON_BROWSER_ENGINES must name some of {', '.join(ENGINES)}")
    faults, checked = run(f"{address.scheme}://{address.netloc}", engines, options.path, options.pause)
    titles = sum("/titles/" in path for path in checked)
    print(f"Checked {len(checked)} pages ({titles} title pages) of {address.netloc} at {' and '.join(SIZES)} sizes in {', '.join(engines)}.")
    for path, listed in faults.items():
        print(f"\n{path}")
        for fault, places in listed.items():
            print(f"  - {fault} [{', '.join(places)}]")
    if STOPPED:
        print(f"Stopped {len(STOPPED)} requests that were not GET; they were not sent.")
    if not faults:
        print("No faults.")
        return 0
    print(f"\n{sum(len(listed) for listed in faults.values())} faults under {len(faults)} headings.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
