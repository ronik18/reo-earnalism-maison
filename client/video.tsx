import { useEffect, useRef, useState, type MouseEvent as ReactMouseEvent, type ReactNode } from "react";
import { mountIsland } from "./lifecycle";
import { api, ApiError, errorText, readBootstrap, session, t } from "./api";
import { validReturnPath, runReadSwitch, type ListenSwitchResult } from "./state";
import { approvedFilmURL, approvedStreamURL, renewExpiredFilm, captionsNoticeKey, filmActionKey, type FilmGrant, type StreamGrant } from "./media-state";
import type { PlaceHandle, StoryStart } from "./story-state";
import { loadStreamSDK, type StreamPlayerAPI, type StreamFactory } from "./stream-sdk";
import { PlayGlyph, WaveScrubber, lbl } from "./player-ui";
import { ensureStylesheet, mmss, SPEEDS } from "./player-ui-state";
import { recallSpeed, rememberSpeed } from "./state";
import { applyFilmSpeed, captionsShowing, filmKey, setCaptions } from "./film-controls";

interface Chapter { asset_id: string; unit_id: string; duration_ms: number; title: string; provider?: "r2" | "stream"; sha256?: string | null; captions_url?: string | null }
interface Boot {
  edition_id: string; edition_revision_id: string; title: string; locale: string;
  enabled: boolean; authenticated?: boolean; stream_customer_host?: string;
  asset_id?: string; unit_id?: string; duration_ms?: number; start_asset_id?: string; start_ms?: number;
  chapters?: Chapter[]; reader_url?: string; reader_unit_url?: string; player_url?: string; sign_in_url?: string;
}
interface Progress { version: number; location?: { unit_id: string; position_ms: number } }
interface Source { url: string; chapter: Chapter; generation: number; at: number; resume: boolean; film: boolean }
const captionsPath = /^\/api\/v1\/content\/video-captions\/[0-9a-f-]+$/;
/** A new iframe can expose cached duration before its media is loaded. */
export function streamRestoration(sdk:StreamPlayerAPI, at:number, resume:boolean, current:()=>boolean, failed:()=>void, restoredPosition:()=>void) {
  let restored=false;
  return {
    ready:()=>restored,
    metadata:()=>{
      if(restored || !current() || !Number.isFinite(sdk.duration) || sdk.duration<=0)return;
      sdk.currentTime=Math.max(0,Math.min(at/1000,sdk.duration));
      restored=true;restoredPosition();
    },
    prime:()=>{if(resume && current())void sdk.play().catch(()=>{if(current())failed();});},
  };
}
/** The film transport the room draws itself: play, scrubber, captions, speed, full screen. The element carries no native controls. */
function FilmBar({video, captioned}: {video: {current: HTMLVideoElement | null}; captioned: boolean}) {
  const [playing, setPlaying] = useState(false);
  const [position, setPosition] = useState(0);
  const [duration, setDuration] = useState(0);
  const [cc, setCc] = useState(false);
  const [speed, setSpeed] = useState(recallSpeed);
  useEffect(() => {
    const el = video.current;
    if (!el) return;
    const sync = () => {setPlaying(!el.paused);setPosition(el.currentTime||0);setDuration(Number.isFinite(el.duration)?el.duration:0);setCc(captionsShowing(el));};
    const events = ["play","pause","ended","timeupdate","durationchange","loadedmetadata"];
    for (const e of events) el.addEventListener(e, sync);
    applyFilmSpeed(el, speed);
    sync();
    return () => {for (const e of events) el.removeEventListener(e, sync);};
  }, [video.current]);
  const toggle = () => {const el = video.current; if (!el) return; if (el.paused) void el.play().catch(()=>{}); else el.pause();};
  const captions = () => {const el = video.current; if (el) setCc(setCaptions(el, !cc));};
  const full = () => {const el = video.current; if (el) void (document.fullscreenElement ? document.exitFullscreen() : el.requestFullscreen?.())?.catch?.(()=>{});};
  return <div className="pl-filmbar" role="group" aria-label={t("mode_film")} onKeyDown={e=>{const a=filmKey(e.key);if(!a||(e.target as HTMLElement).tagName==="SELECT"||(e.target as HTMLElement).tagName==="BUTTON"&&a==="toggle")return;e.preventDefault();if(a==="toggle")toggle();else if(a==="captions"&&captioned)captions();else if(a==="fullscreen")full();}}>
    <button type="button" className="pl-play" aria-label={playing ? lbl("pause","Pause") : lbl("play","Play")} onClick={toggle}><PlayGlyph paused={!playing} size={20} /></button>
    <div className="pl-scrub"><WaveScrubber position={position} duration={duration} label={lbl("playback_position","Playback position")} disabled={!duration} onSeek={s=>{if(video.current)video.current.currentTime=s;}} /><div className="pl-times"><span>{mmss(position)}</span><span>{mmss(duration)}</span></div></div>
    {captioned ? <button type="button" className="pl-cc" aria-pressed={cc} onClick={captions}>{lbl("captions_short","CC")}<span className="pl-sr"> {lbl("captions","Captions")}</span></button> : null}
    <label className="pl-select"><span className="pl-sr">{t("playback_speed")}</span><select value={speed} onChange={e=>{const r=applyFilmSpeed(video.current!,Number(e.target.value));setSpeed(r);rememberSpeed(r);}}>{SPEEDS.map(r=><option key={r} value={r}>{r}×</option>)}</select></label>
    <button type="button" className="pl-full" onClick={full}>{lbl("fullscreen","Full screen")}</button>
  </div>;
}
/**
 * The film player with every control (native controls, captions, parts, grant renewal, Read here, conflicts). The Play
 * story island passes `start` (a handed-over place: the film loads there at once), `onPlace`, `embedded`, its own `<h1>`
 * as `heading` and, when it has one, the title's `cover` for the still.
 */
export function FilmPlayer({boot, start, onPlace, embedded = false, heading, cover}: {boot: Boot; start?: StoryStart; onPlace?: (handle: PlaceHandle) => void; embedded?: boolean; heading?: ReactNode; cover?: {url: string; width?: number; height?: number}}) {
  const chapters = boot.chapters || (boot.asset_id && boot.unit_id && boot.duration_ms ? [{asset_id:boot.asset_id,unit_id:boot.unit_id,duration_ms:boot.duration_ms,title:boot.title}] : []);
  const [online, setOnline] = useState(navigator.onLine), [status, setStatus] = useState(""), [busy, setBusy] = useState(false), [failed, setFailed] = useState(false), [captionsFailed, setCaptionsFailed] = useState(false);
  const fail = (message: string) => {setFailed(true);setStatus(message);};
  const [source, setSource] = useState<Source>(), [index, setIndex] = useState(0), [conflict, setConflict] = useState(false);
  const iframe = useRef<HTMLIFrameElement>(null), video = useRef<HTMLVideoElement>(null), filmGrant = useRef<FilmGrant | undefined>(undefined), renewing = useRef(false), swapping = useRef(false), player = useRef<StreamPlayerAPI | undefined>(undefined), factory = useRef<StreamFactory | undefined>(undefined);
  const restorationPending = useRef(false);
  const playedAt = useRef(0);
  const active = useRef(0), position = useRef(0), playing = useRef(false), progress = useRef<Progress | undefined>(undefined);
  const pending = useRef<{key:string;version:number;body:unknown} | undefined>(undefined);
  const mounted = useRef(true), loading = useRef(false), saving = useRef(false), conflicting = useRef(false), errorRetried = useRef(false);
  const generation = useRef(0), renewAt = useRef(Infinity), lastSaved = useRef(performance.now()), controller = useRef<AbortController | undefined>(undefined);
  const path = `/me/progress/${boot.edition_id}/video`;
  const chapter = chapters[index];
  function point(c = chapters[active.current]) {
    const value = restorationPending.current || swapping.current ? undefined : player.current?.currentTime;
    return {unit_id:c?.unit_id,position_ms:Math.max(0,Math.min(c?.duration_ms || 0,Number.isFinite(value) ? Math.round(value! * 1000) : position.current))};
  }
  async function save(c = chapters[active.current], at = point(c).position_ms, keepalive = false) {
    if (!c || !progress.current || saving.current || conflicting.current) return;
    saving.current = true;
    if (!pending.current) {
      const key = crypto.randomUUID();
      pending.current = {key,version:progress.current.version,body:{operation_id:key,edition_revision_id:boot.edition_revision_id,location:{format:"video",unit_id:c.unit_id,position_ms:at},occurred_at:new Date().toISOString()}};
    }
    try {
      progress.current = await api<Progress>(path,{method:"PUT",...pending.current,keepalive});
      pending.current = undefined; lastSaved.current = performance.now();
    } catch(error) {
      if (error instanceof ApiError && error.status === 412) {conflicting.current = true;if(mounted.current)setConflict(true);}
      throw error;
    } finally { saving.current = false; }
  }
  async function load(i: number, at?: number, resume = false, manual = false) {
    if (!boot.enabled || !navigator.onLine || loading.current || !chapters[i]) return;
    const film = chapters[i].provider === "r2";
    if (!film && (!boot.stream_customer_host || !/^customer-[a-z0-9]+\.cloudflarestream\.com$/.test(boot.stream_customer_host))) {setStatus(t("media_changed"));return;}
    loading.current = true; setBusy(true); setStatus(""); setFailed(false); setCaptionsFailed(false);
    if (manual) errorRetried.current = false;
    const run = ++generation.current;
    controller.current?.abort(); const abort = new AbortController(); controller.current = abort;
    try {
      const [sdk, identity] = await Promise.all([film ? undefined : loadStreamSDK(),session()]);
      if (sdk) factory.current = sdk;
      if (!progress.current) {
        const latest = await api<Progress>(path,{signal:abort.signal}); progress.current = latest;
        const desired = boot.start_asset_id && !start ? chapters.findIndex(c=>c.asset_id===boot.start_asset_id) : at === undefined ? chapters.findIndex(c=>c.unit_id===latest.location?.unit_id) : -1;
        if (desired >= 0) i = desired;
        /* An explicit start (the reader's Watch switch) wins over the saved place; load() clamps it to the film. */
        if (at === undefined && boot.start_asset_id && !start && Number.isFinite(boot.start_ms) && chapters[i].asset_id === boot.start_asset_id) at = boot.start_ms;
        at ??= latest.location?.unit_id===chapters[i].unit_id ? latest.location.position_ms : 0;
      }
      const c = chapters[i];
      if (!player.current) {active.current = i;setIndex(i);position.current = Math.max(0,Math.min(c.duration_ms,at || 0));}
      const grant = await api<StreamGrant & FilmGrant>("/media/grants",{method:"POST",key:crypto.randomUUID(),signal:abort.signal,body:{asset_id:c.asset_id,purpose:"online",device_id:identity.device_id}});
      const url = film ? approvedFilmURL(grant,{asset_id:c.asset_id,sha256:c.sha256 || "",duration_ms:c.duration_ms},boot.edition_revision_id,location.origin) : approvedStreamURL(grant,c.asset_id,boot.edition_revision_id,Date.now(),boot.stream_customer_host);
      if (!url || grant.duration_ms !== c.duration_ms) throw new Error("media_changed");
      if (!mounted.current || run !== generation.current) return;
      const remaining = Date.parse(grant.expires_at)-Date.now();
      /* A film keeps one signed URL; an expired-grant element error renews it in place. */
      if (film) {filmGrant.current = grant; renewAt.current = Infinity;}
      else {filmGrant.current = undefined; renewAt.current = performance.now()+Math.max(250,remaining-Math.min(15000,remaining/3));}
      if (resume && player.current && chapters[active.current]?.asset_id === c.asset_id) at = point(c).position_ms;
      active.current = i; setIndex(i); position.current = Math.max(0,Math.min(c.duration_ms,at || 0));
      setSource({url,chapter:c,generation:run,at:position.current,resume:resume && playing.current,film});
    } catch(error) {
      if (!mounted.current || run !== generation.current || abort.signal.aborted) return;
      playing.current = false; renewAt.current = Infinity; setSource(undefined); fail(errorText(error));
    } finally { if (run===generation.current) {loading.current = false;if(mounted.current)setBusy(false);} }
  }
  async function recover() {
    if (loading.current || !navigator.onLine) return;
    if (errorRetried.current) {playing.current=false;renewAt.current=Infinity;setSource(undefined);fail(t("media_retry"));return;}
    errorRetried.current = true;
    await load(active.current,point().position_ms,playing.current);
  }
  async function recoverFilm(el: HTMLVideoElement, current: Source) {
    if (renewing.current) return;
    const live = () => mounted.current && generation.current === current.generation;
    const retry = () => {if(!live())return;playing.current=false;swapping.current=false;fail(t("media_retry"));};
    try {
      const renewed = await renewExpiredFilm({
        grant:()=>filmGrant.current, renewing, now:()=>Date.now(),
        request:async()=>{const identity=await session();return api<FilmGrant>("/media/grants",{method:"POST",key:crypto.randomUUID(),body:{asset_id:current.chapter.asset_id,purpose:"online",device_id:identity.device_id}});},
        approve:grant=>approvedFilmURL(grant,{asset_id:current.chapter.asset_id,sha256:current.chapter.sha256 || "",duration_ms:current.chapter.duration_ms},boot.edition_revision_id,location.origin),
        currentTime:()=>Number.isFinite(el.currentTime) && el.currentTime>0 ? el.currentTime : position.current/1000,
        playing:()=>playing.current,
        apply:async(url,grant,at,resume)=>{
          if(!live())return;
          filmGrant.current=grant; swapping.current=true; position.current=Math.max(0,Math.min(current.chapter.duration_ms,Math.round(at*1000)));
          const seek=()=>{if(Number.isFinite(el.duration)&&Math.abs(el.currentTime-at)>0.5)el.currentTime=Math.min(at,el.duration);swapping.current=false;};
          el.addEventListener("loadedmetadata",seek,{once:true});
          el.src=url; el.currentTime=at;
          if(resume)await el.play().catch(()=>retry());
        },
      });
      if (!renewed) retry();
    } catch(error) { if(live()){playing.current=false;swapping.current=false;setStatus(errorText(error));} }
  }
  useEffect(()=>{
    if (!source) return;
    const sdk: StreamPlayerAPI | undefined = source.film ? video.current || undefined : iframe.current && factory.current ? factory.current(iframe.current) : undefined;
    if (!sdk) return;
    player.current = sdk; sdk.controls = true; swapping.current = false;
    restorationPending.current=true;
    const restoration=streamRestoration(sdk,source.at,source.resume,
      ()=>mounted.current && generation.current===source.generation,
      ()=>fail(t("media_retry")),()=>{restorationPending.current=false;});
    const store = () => {position.current = Math.max(0,Math.min(source.chapter.duration_ms,Math.round((sdk.currentTime || 0)*1000)));};
    const ready = () => restoration.ready() && !swapping.current;
    const update = () => {if(!ready())return;store();if(playing.current)playedAt.current=performance.now();if(performance.now()-lastSaved.current>=15000)void save(source.chapter,position.current).catch(e=>{if(mounted.current)setStatus(errorText(e));});};
    const paused = () => {playing.current=false;if(!ready())return;store();void save(source.chapter,position.current).catch(e=>{if(mounted.current)setStatus(errorText(e));});};
    const play = () => {playing.current=true;if(performance.now()>=renewAt.current)void load(active.current,point().position_ms,true);};
    const error = () => {if(source.film)void recoverFilm(sdk as HTMLVideoElement,source);else void recover();};
    const handlers: [string,()=>void][] = [["loadedmetadata",restoration.metadata],["canplay",restoration.metadata],["timeupdate",update],["play",play],["pause",paused],["ended",paused],["error",error]];
    for(const [event,handler] of handlers)sdk.addEventListener(event,handler);
    restoration.prime();
    return()=>{restorationPending.current=false;for(const[event,handler]of handlers)sdk.removeEventListener(event,handler);sdk.pause();if(player.current===sdk)player.current=undefined;};
  },[source]);
  useEffect(()=>{
    mounted.current = true;
    const network = () => {setOnline(navigator.onLine);if(!navigator.onLine){position.current=point().position_ms;playing.current=false;setSource(undefined);}};
    const hidden = () => {if(document.hidden)void save(undefined,undefined,true).catch(()=>{});else if(playing.current&&performance.now()>=renewAt.current)void load(active.current,point().position_ms,true);};
    const leaving = () => {void save(undefined,undefined,true).catch(()=>{});};
    const timer = window.setInterval(()=>{if(playing.current&&navigator.onLine&&performance.now()>=renewAt.current)void load(active.current,point().position_ms,true);},1000);
    onPlace?.({format:"video",
      place:()=>{const c=chapters[active.current];if(!c||!progress.current)return undefined;const at=point(c);return {unit_id:c.unit_id,position_ms:at.position_ms,playing:playing.current,playedAt:playedAt.current};},
      save:()=>save(),pause:()=>player.current?.pause()});
    if (start) {const i=chapters.findIndex(c=>c.unit_id===start.unit_id);playing.current=start.autoplay;void load(Math.max(0,i),i>=0?start.position_ms:0,start.autoplay,true);}
    window.addEventListener("online",network);window.addEventListener("offline",network);document.addEventListener("visibilitychange",hidden);window.addEventListener("pagehide",leaving);window.addEventListener("maison:before-navigate",leaving);
    return()=>{mounted.current=false;generation.current++;controller.current?.abort();clearInterval(timer);window.removeEventListener("online",network);window.removeEventListener("offline",network);document.removeEventListener("visibilitychange",hidden);window.removeEventListener("pagehide",leaving);window.removeEventListener("maison:before-navigate",leaving);};
  },[]);
  async function choose(i:number) {try {await save();if(!conflicting.current)await load(i,0,playing.current,true);}catch(error){setStatus(errorText(error));}}
  async function readHere(event: ReactMouseEvent<HTMLAnchorElement>) {
    const template = boot.reader_unit_url, c = chapters[active.current];
    if (!template || !c || !boot.authenticated || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    const fallback = event.currentTarget.href;
    setBusy(true);
    const outcome = await runReadSwitch({
      call:(p,body)=>api<ListenSwitchResult>(p,{method:"POST",key:crypto.randomUUID(),body}),
      editionRevisionId:boot.edition_revision_id, unitId:c.unit_id, positionMs:point(c).position_ms,
      readerUnitUrl:unit=>template.replace("{unit_id}",unit),
      save:()=>save(), go:url=>location.assign(url), onError:()=>{},
    });
    if (outcome !== "mapped") location.assign(fallback); // never a dead end: the reader opens at its start
  }
  async function resolve(useLocal:boolean) {
    setBusy(true);
    try {
      if (!useLocal) player.current?.pause();
      progress.current=await api<Progress>(path);pending.current=undefined;
      if(useLocal){conflicting.current=false;await save();}
      else {const i=chapters.findIndex(c=>c.unit_id===progress.current?.location?.unit_id);conflicting.current=false;await load(Math.max(0,i),progress.current.location?.position_ms || 0,false,true);}
      if(!conflicting.current){setConflict(false);setStatus(t("saved_server"));}
    }catch(error){setStatus(errorText(error));}finally{setBusy(false);}
  }
  const uncaptioned = !!chapter && chapter.provider !== "stream" && !chapter.captions_url;
  const showing = !!source && online;
  const canStart = boot.enabled && !!chapter && online && (!source || failed);
  const coverOK = (() => { try { return !!cover?.url && new URL(cover.url, location.href).origin === location.origin; } catch { return false; } })();
  return <section className={"video-room pl pl-film" + (embedded ? "" : " pl-solo pl-full")} aria-labelledby={embedded?undefined:"video-title"} aria-label={embedded?t("mode_film"):undefined}>
    <div className="pl-cloth pl-cloth-film">
      <div className="pl-screen" role="group" aria-label={t("mode_film")}>
        {showing ? source.film ? <video ref={video} className="stream-frame" title={chapter?.title || boot.title} playsInline preload="metadata" src={source.url}>{source.chapter.captions_url && captionsPath.test(source.chapter.captions_url) ? <track kind="subtitles" default srcLang={boot.locale} src={source.chapter.captions_url} onError={()=>setCaptionsFailed(true)} /> : null}</video> : <iframe ref={iframe} title={chapter?.title || boot.title} src={source.url} referrerPolicy="no-referrer" allow="autoplay; fullscreen; picture-in-picture" allowFullScreen className="stream-frame" /> : <div className="pl-still">
          {!online || !boot.enabled ? <div className="media-unavailable"><h2>{t(!online?"video_offline_title":"video_unavailable_title")}</h2><p>{t(!online?"video_offline_help":"video_unavailable_help")}</p></div> : <p className="pl-still-title" lang={boot.locale} aria-hidden="true">{chapter?.title || boot.title}</p>}
          {coverOK ? <img src={cover!.url} width={cover!.width || 240} height={cover!.height || 360} alt="" decoding="async" /> : null}
        </div>}
        {canStart && !showing ? <button type="button" className="bigplay" disabled={busy||conflict} onClick={()=>{playing.current=true;void load(active.current,progress.current?point().position_ms:undefined,true,true);}}><PlayGlyph paused size={40} /><span className="pl-sr">{t(filmActionKey(failed))}</span></button> : null}
      </div>
      {showing && source.film ? <FilmBar key={source.url} video={video} captioned={!!source.chapter.captions_url && captionsPath.test(source.chapter.captions_url) && !captionsFailed} /> : null}
    </div>
    <div className="pl-watchgrid">
      <div className="pl-watch-info">
        {embedded ? heading ?? null : <><p className="eyebrow">{t("video")}</p><h1 id="video-title" lang={boot.locale}>{boot.title}</h1></>}
        {chapter && boot.enabled ? <p className="pl-part" lang={boot.locale}>{chapter.title}</p> : null}
        {boot.enabled?<p className="fine ai-disclosure">{t("ai_disclosure_film")}</p>:null}
        {boot.enabled && captionsNoticeKey(uncaptioned, captionsFailed) ? <p className="notice">{t(captionsNoticeKey(uncaptioned, captionsFailed)!)}</p> : null}
        <p role="status" aria-live="polite" className="pl-status">{busy?t("loading"):status}</p>
        {boot.authenticated===false && boot.sign_in_url ? <a className="button" href={validReturnPath(boot.sign_in_url)}>{t("sign_in")}</a>:null}
        {conflict?<div className="notice pl-conflict"><p>{t("conflict")}</p><button disabled={busy} onClick={()=>void resolve(false)}>{t("use_server")}</button><button disabled={busy} onClick={()=>void resolve(true)}>{t("resolve_keep_local")}</button></div>:null}
        <p className="pl-help">{t("video_pip_help")}</p>
        <div className="actions pl-opts">{boot.reader_url?<a className="button secondary" href={validReturnPath(boot.reader_url)} onClick={boot.reader_unit_url?e=>void readHere(e):undefined}>{t("reader")}</a>:null}</div>
      </div>
      {chapters.length>1?<div className="pl-scenes"><h2 className="pl-h2">{lbl("scenes","Scenes")}</h2><ol className="unit-list pl-rule">{chapters.map((c,i)=><li key={c.asset_id}><button type="button" disabled={busy||conflict} aria-current={i===index?"true":undefined} onClick={()=>void choose(i)}><span className="t" lang={boot.locale}>{c.title}</span><small className="pl-dur">{mmss(c.duration_ms/1000)}</small></button></li>)}</ol></div>:null}
    </div>
  </section>;
}
export function mount(){const host=document.getElementById("video-island");if(host){ensureStylesheet(document,document.querySelector("link.pl-css")?.getAttribute("href"));mountIsland(host,()=> <FilmPlayer boot={readBootstrap<Boot>("video-bootstrap")} />);}}
mount();
