/**
 * Installable web app (docs/superpowers/plans/2026-12-03-pipeline-scale-and-behaviour.md Task 7).
 * The footer button stays hidden until the browser offers an install (beforeinstallprompt). iPhone Safari has no such
 * event, so it gets one line of instruction instead. Nothing here stores anything or counts anything.
 */

export const INSTALL_TEXT = "Install the app";
export const INSTALL_IOS_TEXT = "On iPhone, tap Share, then Add to Home Screen.";

type PromptEvent = {
  preventDefault: () => void;
  prompt: () => Promise<unknown>;
  userChoice?: Promise<unknown>;
};
type Env = { userAgent?: string; platform?: string; maxTouchPoints?: number; standalone?: boolean };

/** iOS Safari (iPhone, iPod, iPad) outside an installed app. Other iOS browsers are not told to use Share. */
export function iosHintVisible(env: Env): boolean {
  if (env.standalone) return false;
  const ua = env.userAgent || "";
  const ipadOs = /Macintosh/.test(ua) && env.platform === "MacIntel" && (env.maxTouchPoints || 0) > 1;
  if (!/iPhone|iPad|iPod/.test(ua) && !ipadOs) return false;
  return /Safari\//.test(ua) && !/CriOS|FxiOS|EdgiOS|OPiOS|GSA\//.test(ua);
}

type InstallWindow = {
  navigator?: Env;
  matchMedia?: (query: string) => { matches: boolean };
  addEventListener: (type: string, listener: (event: any) => void) => void;
};
type InstallDocument = Pick<Document, "addEventListener" | "querySelector">;

export function installApp(win: InstallWindow, doc: InstallDocument): void {
  try {
    let deferred: PromptEvent | null = null;
    let prompting = false;
    let installed = false;
    const standalone = () => {
      try {
        return win.navigator?.standalone === true || win.matchMedia?.("(display-mode: standalone)").matches === true;
      } catch {
        return false;
      }
    };
    const sync = () => {
      try {
        const button = doc.querySelector<HTMLElement>("[data-install-app]");
        if (button) {
          button.hidden = !deferred || installed || standalone();
          button.textContent = INSTALL_TEXT;
        }
        const hint = doc.querySelector<HTMLElement>("[data-install-ios]");
        if (hint) {
          const nav = win.navigator; // read each field: in a browser they are prototype getters that {...navigator} would not copy
          hint.hidden = installed || !iosHintVisible({ userAgent: nav?.userAgent, platform: nav?.platform, maxTouchPoints: nav?.maxTouchPoints, standalone: standalone() });
          hint.textContent = INSTALL_IOS_TEXT;
        }
      } catch {
        /* The page works without the install control. */
      }
    };
    win.addEventListener("beforeinstallprompt", ((event: PromptEvent) => {
      try {
        event.preventDefault();
        deferred = event;
        sync();
      } catch {
        /* ignore */
      }
    }) as never);
    win.addEventListener("appinstalled", (() => {
      installed = true;
      deferred = null;
      sync();
    }) as never);
    win.addEventListener("maison:navigated", sync);
    doc.addEventListener("click", (event) => {
      try {
        const target = (event as MouseEvent).target as { closest?: (selector: string) => unknown } | null;
        if (!target?.closest?.("[data-install-app]")) return;
        if (!deferred || prompting) return; // a second tap while the browser prompt is open is ignored
        const offer = deferred;
        prompting = true;
        // prompt() must run inside the tap's own task: browsers refuse it after any await.
        let opened: Promise<unknown>;
        try {
          opened = Promise.resolve(offer.prompt());
        } catch (error) {
          opened = Promise.reject(error);
        }
        void opened
          .then(() => offer.userChoice)
          .catch(() => {})
          .finally(() => {
            // A browser prompt can be used once; a later beforeinstallprompt brings a fresh one.
            prompting = false;
            deferred = null;
            sync();
          });
      } catch {
        /* ignore */
      }
    });
    sync();
  } catch {
    /* Installing is optional. */
  }
}
