# Eligibility pack — Brazil, Malaysia, Indonesia

29 November 2026. Follows [title-clearance-9.md](title-clearance-9.md). This is a preparation pack, not a legal opinion. Nothing was filed, registered, paid or sent.

> **Update, 29 November 2026:** the owner dropped BR, MY and ID for now; they are deferred in `contracts/publication-policy.json`. As relayed: "Unblocking Brazil, Malaysia and Indonesia must not involve extra cost, complexity or outside communication. Being adult-only does not clear their blockers: Brazil needs a legal representative, Indonesia needs a PSE registration, and Malaysia has the religious-publication question. So the owner chose to drop BR, MY and ID for now." The active regions are now **IN, US, GB, SG, PH, TH**. The BR, MY and ID findings below are kept as history and are closed by scope. See `title-binding-candidate-9.json` → `regions_dropped_2026_11_29`.


## Owner decision (29 Nov 2026, quoted exactly)

> "Brazil, Malaysia and Indonesia => Make ourselves eligible to be available and be available. Do not collect any child's data anywhere."

As relayed by the coordinator, this means:
- *The Selfish Giant* stays available in all nine regions.
- A separate change makes accounts 18+ everywhere, India included, and switches off the India parent/guardian child-account flow.
- Anonymous read and preview collect no personal data.

**I have not verified that change in this lane.** The "already satisfied" rows below depend on it shipping as described.

## Baseline posture assumed for all three regions

| Element | Posture |
|---|---|
| Child data | None collected anywhere (owner, 29 Nov) |
| Accounts | Adults (18+) only. No child or guardian accounts |
| Anonymous read/preview | No personal data. No tracking or advertising identifiers |
| Ads | None |
| Profiling | None. No behavioural recommendation targeting minors |
| User-to-user features | None. No chat, comments, uploads or public profiles |
| Commerce on this title | None. Free Reader read/preview only |

Unless a row says otherwise, "Claude" below means work the integration lane can prepare in docs or code. Code changes in `web/`, `templates/`, `accounts/` and similar directories still go through the lane that owns them, and the root lane commits them.

---

## BR — Brazil (ECA Digital, Lei 15.211/2025, in force since 17 Mar 2026)

### Does a no-data, adults-only service still owe anything?

**Yes, most likely.** The law covers every IT product or service *directed to* children in Brazil *or likely to be accessed by* them (art.1). An open Reader carrying a children's fairy tale is likely to be accessed by children even if accounts are 18+. The ANPD supplier guide says no physical presence in Brazil is needed for the law to apply.

The duties that survive a no-data posture are these:

1. **Legal representative in Brazil (art.40).** Providers covered by art.1 "deverão manter representante legal no País", with powers to receive service of process, summons and notifications. For a foreign company, the representative also assumes its responsibilities before public bodies. Art.38 says art.40 and other duties apply *in proportion to* the product's features, the provider's control over content, the number of users and the provider's size. Art.38 §3 leaves the objective criteria to regulation.
   - **Not verified:** whether a regulation has issued those criteria and whether they exempt a micro, foreign, free, no-data provider.
   - Until such an exemption is shown, treat the representative as **owed**.
2. **Reporting channel (canal de denúncia).** Ministry of Justice material says each digital service must keep a reporting channel and must report criminal content it learns of. Maison hosts no user content, so in practice the channel handles reports about Maison's own content and about access by children.
3. **Protective defaults and no commercial exploitation of minors.** Already met by having no data, ads, profiling or user-to-user features.
4. **Age assurance for 18+ accounts.** **Not verified.** I do not know whether the ECA Digital or its regulations require a "reliable" age-verification method instead of self-declaration for an adults-only account gate. Self-declaration may not be enough if regulation demands more. Anonymous read/preview has no account, so this question concerns only the account gate.

I could not verify transparency-report duties. I found no source that applies them to a service of this kind.

### Cheapest compliant way to meet the owed duties

- **Representative:** one Brazil-resident representative, either an individual or a firm, appointed by power of attorney. The authority should be limited to receiving citations, intimations and notifications and to acting before authorities under art.40. A law firm or registered-agent service that offers only "representação legal / recebimento de citações" is normally cheaper than opening a branch or subsidiary, and art.40 does not require either. **I have not quoted or verified any price.** Getting quotes and paying needs the applicable budget authority.
- **Reporting channel:** reuse the existing business mailbox and a static page. This adds no new service or cost.

### Status and steps

| Area | Status | Step | Who |
|---|---|---|---|
| No child data, ads or profiling | Met | Keep. Add a regression test that anonymous Reader requests set no tracking cookies and store no IP-linked profile | Claude (code/test) |
| 18+ accounts | Met once the separate change ships | Record which age-assurance method the account gate uses | Claude (docs) |
| Reporting channel | Not met | Add a Portuguese "Denunciar conteúdo / acesso de menores" route on the contact page, using the existing business mailbox, with a handling note in the privacy/incident runbook | Claude (code/docs) |
| Brazil-facing notice | Not met | Portuguese summary: adults-only accounts, no child data, how to report, who the Brazil representative is | Claude (docs/templates) |
| Representative | Not met | Appoint a Brazil legal representative by power of attorney and publish the contact | **Owner only** (appointment, signature, payment) |
| Proportionality check | Open | Have counsel check whether art.38 regulation exempts this provider from art.40. If it does, the representative step falls away | **Owner only** (engaging counsel) |
| ECA art.79 sword line | Low risk, unverified | Keep the text unaltered. The covers contain nothing art.79 prohibits | None |

---

## MY — Malaysia

### What is already met

- **Online Safety Act 2025 (Act 866):** it binds licensed ASP, CASP and NSP providers, and social-media or messaging services with 8 million or more Malaysian users are deemed licensed. Maison is neither, so the Act's duties do not attach on current facts.
- **No child data:** there is no PDPA 2010 child-consent question.
- **No user-to-user features:** there is no harmful-content moderation duty.

### Religious-publication posture

This is a recommended posture, not a legal clearance. Most states' Control and Restriction of the Propagation of Non-Islamic Religions enactments, made under Federal Constitution art.11(4), target propagating non-Islamic doctrine *among Muslims*: persuading, sending or delivering material to a Muslim, or using specified words. **I did not read the operative texts.** On that understanding:

1. Present the book as a **literary classic**, with its author, date and genre. Do not describe or promote it as religious material.
2. Do **not target** Malaysian or Muslim audiences with promotion, newsletters, social posts or ads. There are no ads anyway.
3. Publish in **original English only**. Make no Malay translation, and use none of the restricted Malay religious terms that some state enactments list.
4. Leave the text **unaltered and unannotated**. Add no devotional framing.
5. **Respond to notices.** If MCMC, the Home Ministry (KDN) or a state religious authority sends a notice, withhold MY access for this title within one working day, record it, and refer it to the owner. Withholding means temporarily denying the title for MY, not shrinking the policy. That needs an owner decision under the publication policy.
6. PPPA 1984 s.7 lets the Minister prohibit undesirable publications. I could not verify whether the Act reaches foreign online e-books. I know of no prohibition order for this title, but I did not search the Gazette.

### Status and steps

| Area | Status | Step | Who |
|---|---|---|---|
| Neutral literary presentation | Partly met (the back cover synopsis is secular) | Check that catalogue and SEO metadata say "literary classic / fairy tale" with no religious promotion | Claude (docs/templates) |
| No targeting | Met (no ads or marketing) | Record this in the release notes | Claude (docs) |
| Notice-and-withhold procedure | Not met | Add a runbook entry: notice intake, MY title hold, owner escalation, evidence | Claude (docs) |
| Gazette check for a prohibition order | Not done | Search the federal Gazette / KDN list for this title | Claude, if the site is reachable; otherwise owner |
| Residual risk acceptance | Open | Accept the posture above in writing, or obtain a Malaysian counsel note on MY-1 and MY-2 | **Owner only** |

---

## ID — Indonesia

### What is already met

- **PP 17/2025 (PP Tunas):** no child accounts, child data, user-to-user contact, ads or profiling. These remove the features the regulation treats as high-risk. A low-risk profile is the expected result, but **I have not verified this**: the Ministry assigns the profile after a self-assessment, reported as 58 questions.
- **No personal data from anonymous readers:** this keeps the Indonesian Personal Data Protection Law (UU 27/2022) exposure to adult account holders only.

### PSE Lingkup Privat registration (Permenkominfo 5/2020, as amended by 10/2021)

Private-scope electronic system operators, foreign ones included, that provide services in Indonesia must register *before* Indonesian users use the system. Komdigi stated this again in its September 2026 press release, which named 2 foreign operators among 25 that had not registered. The penalty is administrative, up to access blocking. The certificate is the **TDPSE**.

**Portal:**
- Official guide: <http://s.komdigi.go.id/pendaftaranpseprivat>
- Helpdesk: <https://pse.komdigi.go.id/hubungi-kami>, 08.00–16.00 WIB on weekdays
- Komdigi says applications go **through OSS** (<https://oss.go.id>). From memory of the regulation, a *foreign* operator without an Indonesian business ID (NIB) uses the Ministry's own PSE system (`pse.komdigi.go.id`) instead of OSS. **Unverified:** confirm the route in the official guide before starting.

**Documents and data.** From my recollection of Permenkominfo 5/2020 arts.3–4, checked only against secondary sources. **Unverified; confirm against the official guide:**
1. Operator identity: Reo Enterprise, proprietor name, Indian registration or tax identifiers, and address.
2. Name of the electronic system, the domain or URL (and app IDs if any), and its sector (education/content).
3. Description of how the system works and its main functions.
4. Location of data and servers, and the cloud providers used.
5. A statement on data processed and personal-data protection: adults' account data only, no child data, no data from anonymous reading.
6. Statement or registration data on system security and reliability.
7. Number of users in Indonesia, and transaction value from Indonesia (zero, as the title is free).
8. For a foreign operator, a statement of commitment to comply with Indonesian law and to give access for supervision and law enforcement (arts.21 and 36). The guide may also ask for a contact person or representative. **Unverified:** whether a local representative is mandatory for registration.
9. A signed declaration that the data is true.

**Order of steps:**
1. Read the official guide and confirm whether the foreign route is OSS or the Komdigi PSE portal. *(Claude can read it if the site is reachable; owner otherwise.)*
2. Prepare the data sheet for items 1–9 from Maison's actual configuration. *(Claude, docs.)*
3. Create the portal account in the operator's name. *(**Owner only.** Needs the operator's identity and credentials.)*
4. Submit the application with the signed declaration. *(**Owner only.**)*
5. Answer any verification requests, then receive the TDPSE. *(**Owner only.**)*
6. Record the TDPSE number in the evidence and on the legal/contact page, and keep the data updated when the system changes. *(Claude, docs/templates, once the owner supplies the number.)*

I could not verify whether there is a government fee. One commercial source says there is none.

### PP Tunas self-assessment

| Area | Status | Step | Who |
|---|---|---|---|
| Risk self-assessment | Not done | Draft answers to the Ministry instrument from the actual feature list (no child data, 18+ accounts, no contact features, no ads, static literary content) | Claude (docs), once the instrument is available |
| Submission | Not done | Submit the self-assessment through the Ministry channel. Permenkomdigi 9/2026 is reported as the implementing regulation; **I have not verified it** | **Owner only** |
| Reporting channel | Not met | Indonesian-language report route on the contact page, using the existing mailbox | Claude (code/docs) |
| Indonesian notice | Not met | Short Bahasa Indonesia notice: adults-only accounts, no child data, how to report | Claude (docs/templates) |

---

## Summary of steps

**Owner only.** No filing, registration, appointment or payment has been made.
- **BR:** appoint and pay for a Brazil legal representative under art.40, or obtain counsel confirmation that art.38 proportionality exempts this provider.
- **MY:** accept the religious-publication posture in writing, or obtain a Malaysian counsel note on MY-1 and MY-2.
- **ID:** register as a PSE Lingkup Privat (account, signed submission, then the TDPSE), and submit the PP Tunas self-assessment.

**Claude can do in code or docs, with the owning lane for code:**
- Portuguese and Indonesian reporting-channel routes on the contact page, backed by the existing business mailbox, plus runbook handling.
- Short Brazil- and Indonesia-facing notices: adults only, no child data, how to report, and the representative or TDPSE once the owner supplies them.
- A regression test that anonymous read/preview sets no tracking cookies and stores no personal data.
- Documentation of the 18+ age-assurance method.
- A check that catalogue and SEO metadata present the title neutrally, plus the Malaysia notice-and-withhold runbook entry.
- The PSE registration data sheet and the PP Tunas self-assessment answer draft.
- Gazette and official-guide lookups where the network allows.

## Verification limits

- I worked from web-search extracts and secondary summaries. `planalto.gov.br` would not resolve, so I did not fetch it.
- The art.40 and art.38 wording comes from an extract of the Planalto compilation.
- I did not read in full the Permenkominfo 5/2020 document list, the foreign-registration route, Permenkomdigi 9/2026, the Malaysian state enactments or PPPA s.7.
- Every point marked "unverified" must be confirmed before the owner files anything.

Sources: [ANPD supplier guide](https://www.gov.br/anpd/pt-br/centrais-de-conteudo/materiais-educativos-e-publicacoes/guia-fornecedores-de-produtos-ou-servicos-de-tecnologia-da-informacao.pdf/@@display-file/file); [MJ ECA Digital Q&A, 30 Jul 2026](https://www.gov.br/mj/pt-br/assuntos/sua-protecao/sedigi/eca-digital/perguntas_respostas_eca_digital_30072026.pdf); [Lei 15.211 art.40 compilation](https://www.vademecumprevidenciario.com.br/legislacao/art/lei_00152112025-40); [Mayer Brown, Apr 2026](https://www.mayerbrown.com/es/insights/publications/2026/04/enforcement-of-brazils-eca-digital-introduces-new-obligations-for-companies); [Komdigi press release, Sep 2026](https://infopublik.id/kategori/siaran-pers/989544/siaran-pers-perketat-pengawasan-komdigi-minta-25-pse-lingkup-privat-penuhi-kewajiban-pendaftaran); [Permenkominfo 5/2020 (BPK)](https://peraturan.bpk.go.id/Details/203049/permenkominfo-no-5-tahun-2020); [PP 17/2025 (BPK)](https://peraturan.bpk.go.id/Details/316698/pp-no-17-tahun-2025); [Bisnis.com on Permenkomdigi 9/2026](https://teknologi.bisnis.com/read/20260309/84/1958921/komdigi-rinci-klasifikasi-risiko-platform-berdasarkan-konten-dan-pola-interaksi); [MCMC/Malay Mail on Act 866](https://www.malaymail.com/news/malaysia/2026/01/01/enforcement-of-online-safety-act-takes-effect-strengthening-online-protections-for-children-and-families-says-mcmc/203923).
