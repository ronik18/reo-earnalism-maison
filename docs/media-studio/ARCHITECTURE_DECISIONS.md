# Architecture decisions

Earlier audiovisual decisions stay where they are: `skills/earnalism-audiovisual/references/advancement-register.json`
(35 proposals: 11 adopt, 9 experiment, 10 defer, 5 reject) and each title's `decisions.jsonl`.

| Id | Date | Decision | Why | Reversible |
|---|---|---|---|---|
| AD-1 | 16 Dec 2026 | Programme state lives in `docs/media-studio/`; sessions start from `RESUME.md`, not from conversation history | This session's history costs several hundred thousand tokens to re-read at every step; files cost only what is opened | yes |
| AD-2 | 16 Dec 2026 | The existing title traceability matrix is reused for tasks 1–12; the new CSV references it instead of copying it | One source per requirement | yes |
| AD-3 | 16 Dec 2026 | A secret for an outside service is stored as a network secret of the cloud environment where offered, so it never enters the container; an environment variable only where that is not offered | The key cannot be printed or committed by mistake | yes |
| AD-4 | 16 Dec 2026 | No scheduled continuation is created until the mandate is decomposed | A run with no eligible package would only spend allowance | yes |
| AD-6 | 16 Dec 2026 | PROPOSED, to be proved in package E1: the durable runtime is scheduled GitHub Actions workflows in this repository, with state in a private object-store prefix and a ledger file, secrets in the repository's Actions secrets, and GPU work sent to a managed runtime; Colab stays for development and attended runs | It uses only what is already authorised (the repository already runs its Modal jobs this way), needs no always-on paid server, and keeps media work away from the website's systems. To check: scheduler reliability, minute allowance, long uploads | yes |
| AD-9 | 16 Dec 2026 | Unattended GPU work runs on Runpod (owner's choice, 16 Dec), behind one adapter with the same job contract as the Colab and Modal paths: staged inputs, a manifest, resumable items, pixel checks on import. Pods or endpoints exist only while a job runs | The job contract and its import checks are already proved; only the runtime differs. Nothing idle is billed | yes |
| AD-7 | 16 Dec 2026 | Requirements carry U ids (unified mandate sections) until source documents A, B and C are supplied | Assigning A/B/C ids without the documents would be invented | yes |
| AD-8 | 16 Dec 2026 | No new skill yet. Editorial, commercial and stack work lives in `docs/media-studio/`; code goes into the existing audiovisual toolkit unless a responsibility clearly falls outside it (publishing, analytics, scheduling), which then forms one `earnalism-autonomous-media-studio` capability | The mandate asks to reuse and consolidate | yes |
| AD-5 | 16 Dec 2026 | No new purchase is recommended at discovery | Every known need is covered by a service already held (see `PREREQUISITES.md`) | yes |
