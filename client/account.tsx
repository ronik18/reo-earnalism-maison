import qrcode from "qrcode-generator";
import {BillingHistory} from "./billing-history";
import { QueueRecovery } from "./recovery";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { mountIsland } from "./lifecycle";
import { settingsPatchBody } from "./settings-state";
import { api, errorText, readBootstrap, t, locale, type Preferences } from "./api";
function PasswordPurposeConsent() {
  return <div className="password-purpose"><p className="fine">{t("password_purpose_help")} <a href={`/${locale}/privacy/`}>{t("privacy_notice")}</a></p><label className="check-label"><input name="password_purpose_consent" type="checkbox" required />{t("password_purpose_choice")}</label><p className="fine">{t("password_purpose_withdrawal")} <a href="mailto:sales@reoenterprise.org">sales@reoenterprise.org</a>.</p></div>;
}
function passwordPurpose(data: FormData) {
  return {password_purpose_consent:data.get("password_purpose_consent") === "on", password_purpose_version:"password-account-v1"};
}
interface Device {
  device_id: string;
  label: string;
  current: boolean;
  revoked_at: string | null;
}
interface Privacy {
  privacy_request_id: string;
  kind: string;
  status: string;
  requested_at: string;
  retained_categories?: string[];
  can_cancel?: boolean;
}
interface Profile {display_name:string; email:string; email_verified:boolean; locale:string; version:number;}
interface Consents {necessary_notice_version:string; analytics_opt_in:boolean; marketing_email_opt_in:boolean; version:number;}
interface MFA {
  configured: boolean;
  session_verified: boolean;
  recovery_codes_remaining: number;
}
function AuthenticatorQR({ uri }: { uri: string }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const element = canvas.current;
    const context = element?.getContext("2d");
    if (!element || !context) return;
    const qr = qrcode(0, "M");
    qr.addData(uri);
    qr.make();
    const scale = 4, quiet = 4, size = qr.getModuleCount();
    element.width = element.height = (size + quiet * 2) * scale;
    context.fillStyle = "#fff";
    context.fillRect(0, 0, element.width, element.height);
    context.fillStyle = "#000";
    for (let row = 0; row < size; row++)
      for (let col = 0; col < size; col++)
        if (qr.isDark(row, col)) context.fillRect((col + quiet) * scale, (row + quiet) * scale, scale, scale);
    return () => context.clearRect(0, 0, element.width, element.height);
  }, [uri]);
  return <canvas ref={canvas} role="img" aria-label={t("mfa_scan_qr")} style={{maxWidth:"100%",height:"auto"}} />;
}
interface AccountBoot {staff:boolean;google_enabled?:boolean;google_linked?:boolean;fresh_until?:number;}
function Account({ staff, google_enabled, google_linked, fresh_until }: AccountBoot) {
  const [profile, setProfile] = useState<Profile>();
  const [consents, setConsents] = useState<Consents>();
  const [loaded, setLoaded] = useState(false);
  const [online, setOnline] = useState(navigator.onLine);
  const [prefs, setPrefs] = useState<Preferences>();
  const [devices, setDevices] = useState<Device[]>([]);
  const [privacy, setPrivacy] = useState<Privacy[]>([]);
  const [mfa, setMfa] = useState<MFA>();
  const [setup, setSetup] = useState("");
  const [codes, setCodes] = useState<string[]>([]);
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [freshUntil, setFreshUntil] = useState(fresh_until || 0);
  const fresh = freshUntil > Date.now();
  const setFresh = (value: boolean) => setFreshUntil(value ? Date.now() + 300000 : 0);
  const [deleting, setDeleting] = useState(false);
  async function load() {
    if (staff) {
      const security = await api<MFA>("/me/mfa/totp");
      setMfa(security);
      if (!security.session_verified) {setLoaded(true); return;}
    }
    const [p, d, r, profileData, consentData] = await Promise.all([
      api<Preferences>("/me/preferences"),
      api<{ items: Device[] }>("/me/devices"),
      api<{ items: Privacy[] }>("/me/privacy/requests"),
      api<Profile>("/me/profile"),
      api<Consents>("/me/consents"),
    ]);
    setPrefs(p);
    setDevices(d.items);
    setPrivacy(r.items);
    setProfile(profileData);
    setConsents(consentData);
    setLoaded(true);
  }
  useEffect(() => {
    const update = () => setOnline(navigator.onLine);
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    load().catch((e) => {setStatus(errorText(e)); setLoaded(true);});
    const timer = window.setInterval(() => {
      if (!document.hidden)
        api<{ items: Privacy[] }>("/me/privacy/requests")
          .then((p) => setPrivacy(p.items))
          .catch(() => {});
    }, 30000);
    return () => {clearInterval(timer); window.removeEventListener("online", update); window.removeEventListener("offline", update);};
  }, []);
  useEffect(() => {
    if (!freshUntil) return;
    const timer = setTimeout(() => {
      setFreshUntil(0);
      setStatus(t("reauthentication_required"));
    }, Math.max(0, freshUntil - Date.now()));
    return () => clearTimeout(timer);
  }, [freshUntil]);
  async function act(action: () => Promise<void>) {
    if (!navigator.onLine) { setStatus(t("account_online_only")); return; }
    if (busy) return;
    setBusy(true);
    setStatus("");
    try {
      await action();
    } catch (e) {
      setStatus(errorText(e));
    } finally {
      setBusy(false);
    }
  }
  async function reauthenticate(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    await act(async () => {
      await api("/me/reauthenticate", {
        method: "POST",
        body: { password: new FormData(form).get("password"), ...passwordPurpose(new FormData(form)) },
        key: crypto.randomUUID(),
      });
      setFresh(true);
      form.reset();
      setStatus(t("reauthenticated"));
    });
  }
  return (
    <>
      {document.body.dataset.memberId ? (
        <QueueRecovery member={document.body.dataset.memberId} />
      ) : null}
      <p id="account-status" role="status" aria-live="polite">
        {status}
      </p>
      <button disabled={busy || !online} onClick={() => void act(load)}>{t("refresh_status")}</button>
      {!online ? <p className="notice">{t("account_online_only")}</p> : null}
      {!loaded ? <p role="status">{t("loading")}</p> : !profile ? <button disabled={busy || !online} onClick={() => void act(load)}>{t("retry")}</button> : null}
      {profile ? <section><h2>{t("profile_heading")}</h2><p>{profile.email} · {t(profile.email_verified ? "email_verified_label" : "email_unverified")}</p><form className="narrow" onSubmit={e => {e.preventDefault(); const data=new FormData(e.currentTarget); void act(async () => {const next=await api<Profile>("/me/profile", {method:"PATCH", version:profile.version, key:crypto.randomUUID(), body:{display_name:data.get("display_name")}});setProfile(next);setStatus(t("saved_server"));});}}><label>{t("display_name")}<input name="display_name" maxLength={100} defaultValue={profile.display_name} autoComplete="name" /></label><button disabled={busy || !online}>{t("save")}</button></form></section> : null}
      {prefs || !online ? (
        <form
          id="account-settings-form"
          className="narrow"
          onSubmit={(e) => {
            e.preventDefault();
            const form = new FormData(e.currentTarget);
            if (!navigator.onLine) {
              const theme=String(form.get("theme"));
              if (!["light","dark","true_black"].includes(theme)) return;
              for (const value of ["light","dark","true_black"]) document.body.classList.remove("theme-"+value);
              document.body.classList.add("theme-"+theme);
              document.body.classList.toggle("reduced-motion",form.get("reduced_motion")==="on");
              try {localStorage.setItem("maison.local-appearance",JSON.stringify({theme,reduced_motion:form.get("reduced_motion")==="on"}));} catch {}
              setStatus(t("appearance_local_only")); return;
            }
            if (!prefs) return;
            void act(async () => {
              const updated = await api<Preferences>("/me/preferences", {
                method: "PATCH",
                version: prefs.version,
                key: crypto.randomUUID(),
                body: settingsPatchBody(form),
              });
              setPrefs(updated);
              try {localStorage.removeItem("maison.local-appearance");} catch {}
              for (const theme of ["light", "dark", "true_black"])
                document.body.classList.remove("theme-" + theme);
              document.body.classList.add("theme-" + updated.theme);
              document.body.classList.toggle(
                "reduced-motion",
                updated.reduced_motion,
              );
              setStatus(t("saved_server"));
            });
          }}
        >
          <label>
            {t("theme")}
            <select name="theme" defaultValue={prefs?.theme || "light"}>
              {["light", "dark", "true_black"].map((v) => (
                <option key={v} value={v}>
                  {t(v === "true_black" ? "black" : v)}
                </option>
              ))}
            </select>
          </label>
          <label className="check-label">
            <input
              type="checkbox"
              name="reduced_motion"
              defaultChecked={prefs?.reduced_motion || false}
            />
            {t("reduced_motion")}
          </label>
          <label className="check-label">
            <input
              type="checkbox"
              name="low_data_mode"
              defaultChecked={prefs?.low_data_mode || false}
              disabled={!online}
            />
            {t("low_data_mode")}
          </label>
          <button className="button" disabled={busy}>
            {t("save")}
          </button>
        </form>
      ) : null}
      <section>
        <h2>{t("devices")}</h2>
        <p>{t("offline_revoke_limit")}</p>
        <div id="devices">
          {loaded && !devices.length ? <p>{t("no_devices")}</p> : null}
          {devices.map((d) => (
            <article key={d.device_id}>
              <p>
                {d.label}
                {d.current ? " · " + t("current_device") : ""}
              </p>
              {!d.revoked_at ? (
                <button
                  disabled={busy}
                  onClick={() =>
                    void act(async () => {
                      await api("/me/devices/" + d.device_id, {
                        method: "DELETE",
                        key: crypto.randomUUID(),
                      });
                      if (d.current)
                        window.location.assign(
                          "/" + document.documentElement.lang + "/sign-in/",
                        );
                      else await load();
                    })
                  }
                >
                  {t("revoke_device")}
                </button>
              ) : null}
            </article>
          ))}
        </div>
      </section>
      <section>
        <h2 id="sensitive-actions" tabIndex={-1}>{t("sensitive_actions")}</h2>
        <form className="narrow" onSubmit={reauthenticate}>
          <label>
            {t("password")}
            <input
              type="password"
              name="password"
              autoComplete="current-password"
              required
            />
          </label>
          <PasswordPurposeConsent /><button disabled={busy}>{t("confirm_password")}</button>
        </form>
        {google_enabled && google_linked ? <p><a className="button secondary" href={`/api/v1/auth/google?${new URLSearchParams({intent:"reauthenticate",return_path:`/${locale}/settings/`})}`}>{t("google_confirm")}</a></p> : null}
        <p>{t("reauthentication_window")}</p>
      </section>
      <section><h2>{t("change_password")}</h2><p>{t("password_session_notice")}</p><form className="narrow" onSubmit={e => {e.preventDefault(); const form=e.currentTarget; const data=new FormData(form); if(data.get("new_password") !== data.get("repeat_password")){setStatus(t("password_mismatch"));return;} void act(async()=>{await api("/me/password",{method:"POST",key:crypto.randomUUID(),body:{current_password:data.get("current_password"),new_password:data.get("new_password"),...passwordPurpose(data)}});form.reset();await load();setStatus(t("password_changed_settings"));});}}><label>{t("password")}<input name="current_password" type="password" autoComplete="current-password" required /></label><label>{t("new_password")}<input name="new_password" type="password" autoComplete="new-password" required /></label><p className="fine">{t("password_hint")}</p><label>{t("repeat_password")}<input name="repeat_password" type="password" autoComplete="new-password" required /></label><PasswordPurposeConsent /><button disabled={busy || !online}>{t("change_password")}</button></form></section>
      {consents ? <section><h2>{t("consent_choices")}</h2><p>{t("consent_help")}</p><form className="narrow" onSubmit={e=>{e.preventDefault();const data=new FormData(e.currentTarget);void act(async()=>{const next=await api<Consents>("/me/consents",{method:"PUT",version:consents.version,key:crypto.randomUUID(),body:{necessary_notice_version:consents.necessary_notice_version,analytics_opt_in:data.get("analytics") === "on",marketing_email_opt_in:data.get("marketing") === "on"}});setConsents(next);setStatus(t("saved_server"));});}}><label className="check-label"><input type="checkbox" name="analytics" defaultChecked={consents.analytics_opt_in} />{t("analytics_choice")}</label><label className="check-label"><input type="checkbox" name="marketing" defaultChecked={consents.marketing_email_opt_in} />{t("marketing_choice")}</label><button disabled={busy || !online}>{t("save")}</button></form></section> : null}
      {google_enabled ? <section><h2>{t("google_connection")}</h2>{google_linked ? <p>{t("google_connected")}</p> : <><p>{t("google_link_help")}</p>{fresh && online ? <a className="button secondary" href={`/api/v1/auth/google?${new URLSearchParams({intent:"link",return_path:`/${locale}/settings/`})}`}>{t("google_link")}</a> : <a href="#sensitive-actions">{t("reauthentication_required")}</a>}</>}</section> : null}
      <BillingHistory online={online} fresh={fresh} onFreshRequired={()=>setFresh(false)} />
      {staff ? (
        <section id="mfa-settings">
          <h2>{t("staff_security")}</h2>
          <p>{t(mfa?.session_verified ? "mfa_verified" : "mfa_required")}</p>
          {!mfa?.configured && !setup ? (
            <button
              disabled={busy || !fresh}
              onClick={() =>
                void act(async () => {
                  const result = await api<{ configuration_uri: string }>(
                    "/me/mfa/totp",
                    { method: "POST", key: crypto.randomUUID(), body: {} },
                  );
                  setSetup(result.configuration_uri);
                })
              }
            >
              {t("mfa_setup")}
            </button>
          ) : null}
          {!fresh ? <p><a href="#sensitive-actions">{t("reauthentication_required")}</a></p> : null}
          {setup ? (
            <div className="narrow">
              <p>{t("mfa_scan_qr")}</p>
              <AuthenticatorQR uri={setup} />
              <p>{t("mfa_setup_help")}</p>
              <a href={setup}>{t("open_authenticator")}</a>
              <label>
                {t("authenticator_secret")}
                <input
                  readOnly
                  value={new URL(setup).searchParams.get("secret") || ""}
                  autoComplete="off"
                  spellCheck={false}
                />
              </label>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const token = new FormData(e.currentTarget).get("token");
                  void act(async () => {
                    const result = await api<{ recovery_codes: string[] }>(
                      "/me/mfa/totp/confirm",
                      {
                        method: "POST",
                        key: crypto.randomUUID(),
                        body: { token },
                      },
                    );
                    setCodes(result.recovery_codes);
                    setSetup("");
                    await load();
                  });
                }}
              >
                <label>
                  {t("verification_code")}
                  <input
                    name="token"
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    pattern="[0-9]{6}"
                    required
                  />
                </label>
                <button disabled={busy || !fresh}>{t("confirm")}</button>
              </form>
            </div>
          ) : null}
          {mfa?.configured && !mfa.session_verified ? (
            <form
              className="narrow"
              onSubmit={(e) => {
                e.preventDefault();
                const token = new FormData(e.currentTarget).get("token");
                void act(async () => {
                  await api("/me/mfa/verify", {
                    method: "POST",
                    key: crypto.randomUUID(),
                    body: { token },
                  });
                  await load();
                });
              }}
            >
              <label>
                {t("verification_code")}
                <input
                  name="token"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  required
                />
              </label>
              <button disabled={busy}>{t("verify")}</button>
            </form>
          ) : null}
          {codes.length ? (
            <div className="notice">
              <p>{t("recovery_codes_once")}</p>
              <ul>
                {codes.map((code) => (
                  <li key={code}>
                    <code>{code}</code>
                  </li>
                ))}
              </ul>
              <button onClick={() => setCodes([])}>{t("saved_codes")}</button>
            </div>
          ) : null}
          {mfa?.configured ? (
            <details>
              <summary>{t("use_recovery_code")}</summary>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const code = new FormData(e.currentTarget).get("code");
                  void act(async () => {
                    await api("/me/mfa/recovery", {
                      method: "POST",
                      key: crypto.randomUUID(),
                      body: { code },
                    });
                    await load();
                  });
                }}
              >
                <label>
                  {t("recovery_code_label")}
                  <input name="code" type="password" autoComplete="off" required />
                </label>
                <button disabled={busy || !fresh}>{t("verify_recovery_code")}</button>
              </form>
            </details>
          ) : null}
        </section>
      ) : null}
      <section>
        <h2>{t("privacy")}</h2>
        <p>{t("privacy_retention")}</p>
        <div className="actions">
          <button
            disabled={busy || !fresh}
            onClick={() =>
              void act(async () => {
                await api("/me/privacy/requests", {
                  method: "POST",
                  key: crypto.randomUUID(),
                  body: { kind: "export", confirm: true },
                });
                await load();
                setStatus(t("request_queued"));
              })
            }
          >
            {t("export_data")}
          </button>
          <button disabled={busy || !fresh} onClick={() => setDeleting(true)}>
            {t("delete_account")}
          </button>
        </div>
        {deleting ? (
          <div className="notice">
            <p>{t("delete_confirmation")}</p>
            <button
              disabled={busy}
              onClick={() =>
                void act(async () => {
                  await api("/me/privacy/requests", {
                    method: "POST",
                    key: crypto.randomUUID(),
                    body: { kind: "delete", confirm: true },
                  });
                  setDeleting(false);
                  await load();
                  setStatus(t("request_queued"));
                })
              }
            >
              {t("confirm_delete")}
            </button>
            <button onClick={() => setDeleting(false)}>{t("cancel")}</button>
          </div>
        ) : null}
        <div className="stack">
          {privacy.map((request) => (
            <article key={request.privacy_request_id}>
              <p>
                {t(
                  request.kind === "export" ? "export_data" : "delete_account",
                )}{" "}
                · {t("privacy_" + request.status)}
              </p>
              {request.kind === "delete" && request.retained_categories?.length ? <p className="notice" role="status">{request.retained_categories.map(category => t(({legal_or_retention_hold:"privacy_legal_hold",financial_obligations:"privacy_financial_retained",account_security_records:"privacy_security_retained",retention_details_unavailable:"privacy_retention_unknown"} as Record<string,string>)[category] || "privacy_retention_unknown")).join(" ")} <a href="mailto:sales@reoenterprise.org">{t("contact_support")}</a></p> : null}
              {(request.can_cancel ?? request.status === "queued") ? (
                <button
                  disabled={busy || !fresh}
                  onClick={() =>
                    void act(async () => {
                      await api(
                        "/me/privacy/requests/" +
                          request.privacy_request_id +
                          "/cancel",
                        { method: "POST", key: crypto.randomUUID(), body: {} },
                      );
                      await load();
                    })
                  }
                >
                  {t("cancel_request")}
                </button>
              ) : null}
              {request.can_cancel && request.status === "awaiting_resolution" ? <p className="fine">{t("privacy_cancel_help")}</p> : null}
              {request.kind === "export" && request.status === "completed" ? (
                <button
                  disabled={busy || !fresh}
                  onClick={() =>
                    void act(async () => {
                      const result = await api<{ url: string }>(
                        "/me/privacy/requests/" +
                          request.privacy_request_id +
                          "/download",
                        { method: "POST", key: crypto.randomUUID(), body: {} },
                      );
                      window.location.assign(result.url);
                    })
                  }
                >
                  {t("download_export")}
                </button>
              ) : null}
            </article>
          ))}
        </div>
      </section>
    </>
  );
}
export function mount() {
  mountIsland(document.getElementById("account-island"), () => (
    <Account
      {...readBootstrap<AccountBoot>("account-bootstrap")}
    />
  ));
}
mount();
