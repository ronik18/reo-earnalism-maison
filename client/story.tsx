import { useEffect, useRef, useState } from "react";
import { mountIsland, closePlayer } from "./lifecycle";
import { api, readBootstrap, t } from "./api";
import { clockLabel, validReturnPath, type ListenSwitchResult } from "./state";
import { AudioPlayer } from "./player";
import { FilmPlayer } from "./video";
import { lbl } from "./player-ui";
import { modeChangeEvent } from "./funnel";
import { ensureStylesheet } from "./player-ui-state";
import {
  startMode,
  shouldRemember,
  onHidden,
  persistAction,
  switchModel,
  savePlayMode,
  handoverStart,
  hostMove,
  handoverProceeds,
  islandView,
  type Mode,
  type ModeState,
  type PlaceHandle,
  type StoryStart,
} from "./story-state";

type AudioBoot = Parameters<typeof AudioPlayer>[0]["boot"];
type FilmBoot = Parameters<typeof FilmPlayer>[0]["boot"] & { draft_review?: boolean };
interface StoryBoot {
  edition_id: string;
  edition_revision_id: string;
  title: string;
  locale: string;
  initial_mode: Mode;
  explicit_mode: boolean;
  remembered_mode: "" | Mode;
  low_data: boolean;
  modes: Record<Mode, ModeState>;
  audio: AudioBoot | null;
  film: FilmBoot | null;
  reader_url: string | null;
  title_url: string;
  pass_url: string;
  preferences_version: number | null;
}
type Connection = EventTarget & { saveData?: boolean };
const connection = () => (navigator as Navigator & { connection?: Connection }).connection;
/** A film that was playing this recently still counts as playing when the page hides (iOS pauses it first). */
const RECENTLY_PLAYING_MS = 1500;

/** Modes the island can open: ready, entitled and carrying a player bootstrap. */
function playableModes(boot: StoryBoot): Record<Mode, ModeState> {
  const one = (m: Mode, present: boolean) => ({ ...boot.modes[m], entitled: boot.modes[m].entitled && present });
  return { film: one("film", !!boot.film), audio: one("audio", !!boot.audio) };
}

/** Audio only holds the persistent mini player across pages; Film is an ordinary page (§3.3, ruling 7). */
function holdPlayer(host: HTMLElement, boot: StoryBoot) {
  host.dataset.persistentPlayer = "true";
  host.dataset.editionId = boot.edition_id;
  host.dataset.revisionId = boot.edition_revision_id;
  host.dataset.preview = "false";
  const media = document.getElementById("persistent-media");
  if (media && hostMove("take", { inPersistent: host.parentElement === media, atAnchor: false }) === "to_persistent") media.append(host);
  document.body.classList.add("has-persistent-player");
}
function releasePlayer(host: HTMLElement, anchor: Comment) {
  delete host.dataset.persistentPlayer;
  delete host.dataset.editionId;
  delete host.dataset.revisionId;
  delete host.dataset.preview;
  document.body.classList.remove("has-persistent-player");
  if (anchor.isConnected && hostMove("release", { inPersistent: false, atAnchor: anchor.nextSibling === host }) === "to_anchor") anchor.after(host);
}

function Story({ boot, initial, host, anchor }: { boot: StoryBoot; initial: Mode; host: HTMLElement; anchor: Comment }) {
  const modes = playableModes(boot);
  const both = modes.audio.ready && modes.audio.entitled && modes.film.ready && modes.film.entitled;
  const [mode, setMode] = useState<Mode>(initial);
  const [start, setStart] = useState<{ key: number; at?: StoryStart }>({ key: 0 });
  const [busy, setBusy] = useState(false);
  const [announcement, setAnnouncement] = useState("");
  const [notice, setNotice] = useState(() =>
    initial === "film" && !both && (boot.low_data || connection()?.saveData === true) ? t("film_uses_data") : "",
  );
  const [away, setAway] = useState(false);
  const [playerMini, setPlayerMini] = useState(false);
  /** The last element focused inside the island, so focus is not lost when the part holding it leaves the page. */
  const lastFocus = useRef<HTMLElement | null>(null);
  const playPath = useRef(location.pathname);
  const handle = useRef<PlaceHandle | undefined>(undefined);
  const version = useRef(boot.preferences_version);
  const modeRef = useRef(mode);
  modeRef.current = mode;
  const busyRef = useRef(false);
  const screenOff = useRef(false);
  const buttons = useRef<Record<Mode, HTMLButtonElement | null>>({ film: null, audio: null });
  /** One audio element for the whole page, primed on the first user gesture so a hidden page may start it (§4.3). */
  const [primed] = useState(() => document.createElement("audio"));
  const primedOnce = useRef(false);

  function say(text: string) {
    setAnnouncement("");
    window.setTimeout(() => setAnnouncement(text), 50);
  }

  /** Save, pause and map the current place into `target`, then show it (§4.3). Never blocks on the preference. */
  async function handover(target: Mode, trigger: "manual" | "screen_off") {
    if (busyRef.current || target === modeRef.current) return;
    busyRef.current = true;
    setBusy(true);
    try {
      const from = handle.current;
      const place = from?.place();
      const wasPlaying = !!place && (place.playing || (trigger === "screen_off" && performance.now() - place.playedAt < RECENTLY_PLAYING_MS));
      if (trigger === "manual") from?.pause();
      await from?.save().catch(() => {});
      let next: StoryStart | undefined;
      let message = "";
      let exact = false;
      if (place && from) {
        const result = await api<ListenSwitchResult>("/content/switch-position", {
          method: "POST",
          key: crypto.randomUUID(),
          body: {
            edition_revision_id: boot.edition_revision_id,
            from_location: { format: from.format, unit_id: place.unit_id, position_ms: place.position_ms },
            to_format: target === "film" ? "video" : "audio",
          },
        }).catch(() => undefined);
        const opened = handoverStart(result, place, target, wasPlaying);
        next = opened.start;
        exact = opened.exact;
        message = opened.exact
          ? `${t(target === "film" ? "now_playing_film" : "now_playing_audio")} ${clockLabel(opened.start.position_ms)}.`
          : t("exact_place_unavailable");
      }
      // Screen off without an exact place: the film stays paused at its saved place, and nothing is announced.
      if (!handoverProceeds(trigger, exact)) {
        from?.pause();
        await from?.save().catch(() => {});
        return;
      }
      handle.current = undefined;
      const action = persistAction(null, boot, target);
      if (action === "release") releasePlayer(host, anchor);
      else holdPlayer(host, boot);
      // A move blurs the focused switch button; put focus back on the pressed one (spec §7).
      if (trigger === "manual") buttons.current[target]?.focus();
      setNotice("");
      setStart((s) => ({ key: s.key + 1, at: next }));
      setMode(target);
      if (trigger === "manual") {
        try {
          window.maisonCount?.(modeChangeEvent(boot, target)); // counted once per page view; automatic switches are not counted
        } catch {
          /* Counting never affects playing. */
        }
      }
      if (trigger === "screen_off") screenOff.current = true;
      else if (message) say(message);
      if (trigger === "manual" && shouldRemember("manual", both))
        void savePlayMode(
          {
            patch: async (body, at) => {
              const saved = await api<{ version: number }>("/me/preferences", { method: "PATCH", version: at, body });
              version.current = saved.version;
              return saved;
            },
          },
          target,
          version.current,
        );
    } finally {
      busyRef.current = false;
      setBusy(false);
    }
  }
  const latestHandover = useRef(handover);
  latestHandover.current = handover;

  useEffect(() => {
    const visibility = () => {
      if (!document.hidden) {
        if (screenOff.current) {
          screenOff.current = false;
          const place = handle.current?.place();
          say(place?.playing ? `${t("now_playing_audio")} ${clockLabel(place.position_ms)}.` : t("switched_screen_off"));
        }
        return;
      }
      const place = handle.current?.place();
      const action = onHidden({
        mode: modeRef.current,
        playing: !!place && (place.playing || performance.now() - place.playedAt < RECENTLY_PLAYING_MS),
        pip: !!document.pictureInPictureElement,
        audioReady: modes.audio.ready && modes.audio.entitled,
      });
      if (action === "switch_to_audio") void latestHandover.current("audio", "screen_off");
    };
    const saver = () => {
      // The rule applies at start, not as an interruption: a playing film keeps playing, with the switch focused.
      if (connection()?.saveData !== true || modeRef.current !== "film" || !(modes.audio.ready && modes.audio.entitled)) return;
      setNotice(t("data_saver_on"));
      buttons.current.audio?.focus();
    };
    const navigated = () => setAway(location.pathname !== playPath.current);
    const prime = () => {
      if (primedOnce.current || modeRef.current === "audio") return;
      primedOnce.current = true;
      void primed.play()?.catch(() => {});
      primed.pause();
    };
    const played = () => { primedOnce.current = true; };
    document.addEventListener("visibilitychange", visibility);
    connection()?.addEventListener?.("change", saver);
    window.addEventListener("maison:navigated", navigated);
    const focused = (e: FocusEvent) => { if (e.target instanceof HTMLElement) lastFocus.current = e.target; };
    host.addEventListener("focusin", focused);
    host.addEventListener("click", prime, true);
    host.addEventListener("keydown", prime, true);
    primed.addEventListener("play", played);
    return () => {
      document.removeEventListener("visibilitychange", visibility);
      connection()?.removeEventListener?.("change", saver);
      window.removeEventListener("maison:navigated", navigated);
      host.removeEventListener("focusin", focused);
      host.removeEventListener("click", prime, true);
      host.removeEventListener("keydown", prime, true);
      primed.removeEventListener("play", played);
    };
  }, []);

  const view = islandView({ mode, onPlayPage: !away, playerMini });
  // A part that leaves the page (the switch off the play page, Close player back on it, the heading when docked) must
  // not take keyboard focus with it: focus moves to the player's Open full player / Minimize player button.
  useEffect(() => {
    const was = lastFocus.current;
    if (!was || (was.isConnected && !was.closest("[hidden]"))) return;
    const active = document.activeElement;
    if (active && active !== document.body && active !== was) return;
    host.querySelector<HTMLElement>(".player-panel [data-pl-toggle]")?.focus();
  }, [view.compact, view.modeSwitch, view.close]);
  const options = switchModel(modes, mode, t);
  const register = (h: PlaceHandle) => { handle.current = h; };
  /** The mock's order: Listen (Audio only) before Watch (Film). The reader link leads when the title has a reader. */
  const ordered = [...options].sort((a, b) => (a.mode === b.mode ? 0 : a.mode === "audio" ? -1 : 1));
  const heading = <h1 id="play-story-title" lang={boot.locale} hidden={!view.heading}>{boot.title}</h1>;
  return (
    <section className={"play-story pl pl-story" + (view.compact ? " play-story-docked" : " pl-full")} aria-labelledby="play-story-title">
      {away ? null : <p className="eyebrow pl-eyebrow">{lbl("same_story_three_ways", "Same story, three ways")}</p>}
      {/* Docked and minimized, the heading leaves the page and the accessibility tree; it still names the region, and the
          player's bar shows the story and part titles as compact text. */}
      <div className="pl-modes" hidden={!view.modeSwitch}>
        {boot.reader_url ? <a className="pl-read" href={validReturnPath(boot.reader_url)}>{t("reader")}</a> : null}
        <div role="group" aria-label={t("play_mode")} className="play-mode" hidden={!view.modeSwitch}>
          {ordered.map((o) => (
            <span key={o.mode} className="play-mode-option">
              <button
                type="button"
                className={o.mode === "audio" ? "l" : "w"}
                ref={(el) => { buttons.current[o.mode] = el; }}
                aria-pressed={o.pressed}
                aria-disabled={o.disabled ? "true" : undefined}
                aria-describedby={o.reasonKey ? `play-mode-${o.mode}-reason` : undefined}
                onClick={() => { if (!o.disabled && !o.pressed && !busy) void handover(o.mode, "manual"); }}
              >
                {o.label}
              </button>
              {o.reasonKey ? <span id={`play-mode-${o.mode}-reason`} className="fine">{t(o.reasonKey)}</span> : null}
            </span>
          ))}
        </div>
      </div>
      {notice && !view.compact ? <p className="notice">{notice}</p> : null}
      <p role="status" aria-live="polite" className="play-mode-status">{announcement}</p>
      {mode === "audio" && boot.audio ? (
        <AudioPlayer key={`audio-${start.key}`} boot={boot.audio} start={start.at} primedAudio={primed} onPlace={register} embedded heading={heading} barTitle={view.barTitle} partLine={view.partLine} close={view.close} onMini={setPlayerMini} />
      ) : mode === "film" && boot.film ? (
        <FilmPlayer key={`film-${start.key}`} boot={boot.film} start={start.at} onPlace={register} embedded heading={heading} cover={boot.audio?.cover_url ? { url: boot.audio.cover_url, width: boot.audio.cover_width, height: boot.audio.cover_height } : undefined} />
      ) : heading}
    </section>
  );
}

const mounted = new WeakSet<HTMLElement>();
export function mount() {
  const host = document.getElementById("story-island");
  if (!host || mounted.has(host)) return;
  const boot = readBootstrap<StoryBoot>("story-bootstrap");
  // The Pass panel (no ready mode is entitled) is server markup: no player is mounted over it.
  if (!boot.modes || (!boot.audio && !boot.film) || host.querySelector(".pass-panel")) return;
  // Save-Data is applied before any player mounts, so no film grant is requested on a data-saving connection.
  // Only the staff draft-film check is exempt (spec §3.2); a link's ?mode never beats the data saver (owner Q1).
  const initial = startMode({ modes: playableModes(boot), initial_mode: boot.initial_mode }, connection()?.saveData, !!boot.film?.draft_review);
  const current = Array.from(document.querySelectorAll<HTMLElement>("[data-persistent-player]")).find((el) => el !== host) ?? null;
  const action = persistAction(current ? { ...current.dataset } : null, boot, initial);
  if (action === "continue_existing") {
    host.replaceWith(Object.assign(document.createElement("p"), { textContent: t("player_continues") }));
    return;
  }
  // A different story (or a sample) keeps no mini player once this story opens, in either mode.
  if (current) closePlayer();
  mounted.add(host);
  ensureStylesheet(document, document.querySelector("link.pl-css")?.getAttribute("href"));
  const anchor = document.createComment("story-island");
  host.before(anchor);
  if (action === "release") releasePlayer(host, anchor);
  else holdPlayer(host, boot);
  mountIsland(host, () => <Story boot={boot} initial={initial} host={host} anchor={anchor} />, true);
}
mount();
