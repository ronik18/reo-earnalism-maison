# Hosts and credentials

What the monitor session must reach and the read-only credentials it uses (spec §9.3, owner question O6). Credentials come **from environment variables only**, are checked by presence, and are never printed, logged, written to a report or committed. The orchestrator requests a missing one through the secure credential form, never in chat. Without a credential, its checks report `not_run` naming the variable and the host, **never pass**.

| Need | Hosts | Environment variable | Scope | Without it |
|---|---|---|---|---|
| Live checks | `theearnalism.com`, `assets-maison.theearnalism.com`, `reo-earnalism-maison-qa.onrender.com`, `<account>.r2.cloudflarestorage.com` | none | — | — |
| App summary | `theearnalism.com` | `MONITOR_PROBE_SECRET` | the existing `HEALTH_PROBE_SECRET`, sent as `X-Health-Probe` | `summary.*`, `pay.razorpay`, `pay.paddle`, `neon.roles` not_run |
| Grant expiry | `theearnalism.com` | `MONITOR_MEMBER_EMAIL`, `MONITOR_MEMBER_PASSWORD` | dedicated free test member, not staff | `grant.expiry` not_run |
| Render | `api.render.com` | `MONITOR_RENDER_API_KEY` | read-only key; service and deploy metadata only, never environment values | `render.*` not_run |
| Neon | `console.neon.tech` | `MONITOR_NEON_API_KEY` | API key with read access (the session's Neon connector serves a manual read only; `monitor.py` needs the key); `neon.roles` also needs `MONITOR_PROBE_SECRET` (role attributes come from the app summary) | `neon.*` not_run |
| Cloudflare | `api.cloudflare.com` | `MONITOR_CLOUDFLARE_TOKEN` | Zone Read, Zone Settings Read, Analytics Read; no R2 object access | `cf.*`, `cost.*` not_run |
| Paddle | `api.paddle.com`, `sandbox-api.paddle.com` | `MONITOR_PADDLE_API_KEY` | read-only API key; needed only once the baseline turns Paddle on (until then `pay.paddle` reads the app summary) | `pay.paddle` not_run while the baseline has Paddle on |
| GitHub | `api.github.com` | none (the session's `gh` access, GET via `gh api`) | read | `gh.*` not_run |
| Dependencies | `pypi.org`, `files.pythonhosted.org`, `api.osv.dev`, `registry.npmjs.org` | none | — | `deps.*` not_run |

## Rules

- **GET only.** HTTP checks use GET or HEAD with redirects off, an 8 s timeout and a 1 MiB response cap. The single allowed POST is the `ratelimit.respond` sign-in probe to `/api/v1/auth/login` with the reserved monitor identity `security-monitor-probe@earnalism.invalid` (no account can hold an `.invalid` address) and a fixed non-password. Provider clients send GET only to a fixed path allowlist per host; any other request raises before it is sent (stop condition "provider write attempted").
- **Probe region.** The probe's country must be a service territory. If the home page answers 403 `service_region_unavailable`, every live check is `not_run` with `probe_region_unavailable` (stop condition "probe region unavailable"); the monitor does not try another route.
- **No new paid resources.** Every credential above is free and read-only. A credential that can write, read secrets or read R2 objects is refused: report it to the owner instead of using it.
- **Environment.** The scheduled session's network allows exactly the hosts above (package registries are allowed by default). Adding a host is Root's environment change with the owner's approval.
