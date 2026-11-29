# The Selfish Giant — title clearance for the nine active regions

29 November 2026. Branch `claude/great-gates-tpoz8n`. **Status: HOLD.** This is a bounded desk assessment, not a legal opinion, regulator permit or owner sign-off. No database, live site, provider, rights row, book state, policy or contract changed. Nothing was published, bought or sent.

> **Update, 29 November 2026:** the owner dropped BR, MY and ID for now; they are deferred in `contracts/publication-policy.json`. As relayed: "Unblocking Brazil, Malaysia and Indonesia must not involve extra cost, complexity or outside communication. Being adult-only does not clear their blockers: Brazil needs a legal representative, Indonesia needs a PSE registration, and Malaysia has the religious-publication question. So the owner chose to drop BR, MY and ID for now." The active regions are now **IN, US, GB, SG, PH, TH**. The BR, MY and ID findings below are kept as history and are closed by scope. See `title-binding-candidate-9.json` → `regions_dropped_2026_11_29`.


## Scope

| Item | Value |
|---|---|
| Work | *The Selfish Giant*, Oscar Wilde (died 30 November 1900), first published 1888 in *The Happy Prince and Other Tales*. Original English text, unabridged, 32 paragraphs |
| Edition / revision | `55a3f5e3-f713-40b2-a873-942cd97bb1b7` / `3988156b-2eee-4839-b542-2d3b8b253307`, version 42 |
| Revision text root | `8431612b87bf77f609c4f2f6944d185fa7ea69709b10d6be259e85f27c8165d4` |
| Ready assets | Front cover `29bc02fb…` (`ccc7923a…`), back cover `e13e5534…` (`04fbc420…`), Reader package `1c81d508…` (`4b8f41cc…`), from the [21 Nov inventory](../qualification-next-20261121/title-inventory.json) |
| Offer | Reader `read` and `preview` only. Free. No download, audio, video, translation or sale |
| Operator | Reo Enterprise, an Indian proprietorship. Cross-border browser delivery to the other eight regions |
| Regions | `contracts/publication-policy.json` whitelist: **IN, US, GB, BR, SG, MY, ID, PH, TH** (owner amendment of 22 Nov 2026; owner confirmed on 29 Nov 2026 "target 9 countries and India only") |

The front and back cover JPEGs in `library/intake/covers/` match the bound hashes. I looked at both again today. They show the title, Oscar Wilde, an original garden scene, a back-cover synopsis and the "Earnalism - A Reo Enterprise Venture" footer. They show no alcohol, tobacco, weapons, advertising, third-party marks or historical illustrations.

Content notes relevant to children's content rules. The text is a Victorian Christian allegory. It has a wall with a "TRESPASSERS WILL BE PROSECUTED" notice, a Christ-child with nail wounds ("the wounds of Love"), a reference to Paradise and the Giant's peaceful death. The only reference to a weapon is the Giant's line "that I may take my big sword and slay him". It has no sexual content, drugs, alcohol, profanity or graphic violence.

## Closed by scope

- **Saudi Arabia (SA):** the old Saudi cross-border question no longer blocks this title. SA is not in the nine-region whitelist. Under the 22 Nov amendment it is *deferred*, which means it is neither cleared nor out of scope. The Saudi inquiry in `../legal-cost-package-20261121/saudi-title.md` was never sent, and nothing here sends it. Answer the question if SA ever returns to scope.
- The other 37 deferred regions, plus AE, CN and the 13 excluded pending regions, are outside this assessment.

## Prior record this assessment does not override

The repository records an **owner clearance decision dated 23 Nov 2026** in `docs/BOOK_PUBLICATION_POLICY.md` and `docs/evidence/publication-clearance-20261123.json`. For this exact edition, that decision treats three things together as publication clearance across the same nine regions for Reader read/preview: per-territory public-domain term evidence, the Project Gutenberg #902 source licence, and owner-held cover provenance. Commit `1a727d6` (#51) added a `publish_cleared_editions` command for that decision.

I did not read the database or the live site, so **I have not verified the edition's current state or live pointer.** The `draft` / null-live state in the attached candidate is the state recorded on 21 Nov. This assessment asks a narrower question than the 23 Nov decision did: are any distribution, registration or children's content duties open beyond copyright term? If the edition is already live under the 23 Nov decision, the owner should reconcile that with the open items below. This assessment does not withdraw or approve anything.

## Method and verification limits

- I re-confirmed copyright status from the per-territory statutory citations already held in `publication-clearance-20261123.json` and `SELFISH_GIANT_TERRITORIES_14_MARKETS.md`. I did not retrieve the term statutes again. Wilde died in 1900, so the term ran out by 1971 even under the longest rule here (life + 70 from the following 1 January). The US term ran out under the pre-1931 publication rule.
- I researched distribution and children's rules with web search today. **Direct page retrieval failed:** `www.planalto.gov.br` does not resolve in this session's network. Earlier lanes also recorded that SSO Singapore returns 403 and that the IMDA page shows a JavaScript challenge. Search engines returned official URLs with indexed extracts. Where I relied on an extract or a secondary summary instead of the operative text, the row says so.
- "Title-level" means the work, its covers and the read/preview offer. "Service-level" means duties that attach to the Maison service as a whole, such as children's privacy and age assurance. They are listed because they decide whether *this* children's title can lawfully reach readers. I do not resolve them here.

## Per-region assessment

### IN — India (operator's home jurisdiction)

- **Copyright:** public domain. Copyright Act 1957 s.22 sets life + 60 years, which ran out at the end of 1960 ([chapter V](https://copyright.gov.in/Copyright_Act_1957/chapter_v.html)). Under the s.57 author's special rights, attribution and integrity claims may survive the term and be exercised by legal representatives. I did not verify that survival point today.
- **Distribution / registration:** none found for a free online book.
  - The Press and Registration of Periodicals Act 2023, in force since 1 March 2024, repealed the PRB Act 1867. It expressly takes books out of scope, so periodical registration does not apply. Sources: [PIB document](https://static.pib.gov.in/WriteReadData/specificdocs/documents/2023/dec/doc20231221293401.pdf) and [PRS summary](https://prsindia.org/billtrack/the-press-and-registration-of-periodicals-bill-2023).
  - IT Rules 2021 Part III: "online curated content" covers curated *audio-visual* catalogues ([PRS](https://prsindia.org/billtrack/the-information-technology-intermediary-guidelines-and-digital-media-ethics-code-rules-2021)), so a text Reader falls outside it.
  - **Not verified:** whether the Delivery of Books and Newspapers (Public Libraries) Act 1954 deposit duty reaches an electronic-only edition. My understanding is that its "book" definition is tied to printed matter, but I did not retrieve the text today.
- **Children's content / age rating:** India has no age-rating scheme for books. Service-level: the DPDP Act 2023 s.9 requires verifiable parental consent before processing a child's personal data. I did not verify today when the DPDP Rules commence for that section.
- **Verdict: CLEAR WITH CONDITION.** Conditions:
  - Keep Oscar Wilde credited and the text unaltered.
  - The edition stays electronic-only. If a print edition is ever produced, check the 1954 deposit duty.
  - Any child account or child data for this title follows the service-level DPDP s.9 decision.

### US — United States

- **Copyright:** public domain. The work was first published in 1888, before 1931 ([Circular 15a](https://www.copyright.gov/circs/circ15a.pdf)). The 17 USC 104A restoration rule cannot revive a term that already ran out. The Project Gutenberg trademark and licence terms do not attach because the 32 Reader strings carry no PG name or boilerplate ([PG licence](https://www.gutenberg.org/policy/license)).
- **Distribution / registration:** no federal publication or registration duty for a free foreign-published e-book.
- **Children's content / age rating:** books have no federal age rating. Service-level: COPPA, 16 CFR Part 312 ([312.2](https://www.ecfr.gov/current/title-16/chapter-I/subchapter-C/part-312/section-312.2), [312.5](https://www.ecfr.gov/current/title-16/chapter-I/subchapter-C/part-312/section-312.5)), applies to a service directed to children, or one with actual knowledge of users under 13, that collects personal information. A children's fairy tale counts toward the "directed to children" factors. The COPPA audience and method decision is still open in `../legal-cost-package-20261121/legal.md`. I did not review state children's-privacy and age-appropriate-design laws.
- **Verdict: CLEAR WITH CONDITION.** Condition: no personal information is collected from under-13 US readers through this title except under the service-level COPPA determination. Anonymous read/preview with no collection meets this condition.

### GB — United Kingdom

- **Copyright:** public domain. CDPA s.12 sets life + 70, which ran out at the end of 1970 ([s.12](https://www.legislation.gov.uk/ukpga/1988/48/section/12)). Moral rights end with copyright (CDPA s.86).
- **Distribution / registration:** none found.
  - Legal deposit of online works: under the Legal Deposit Libraries (Non-Print Works) Regulations 2013, SI 2013/777, reg.18, an online work counts as published in the UK when it is made available from a website with a UK-related domain, or when the publisher has a UK connection. The libraries may also harvest it at no cost to the publisher. I saw the draft text and [SI 2013/777](https://www.legislation.gov.uk/uksi/2013/777/made); I did not read the made reg.18(2)–(3) in full. Maison is not on a UK domain, so no deposit duty is expected.
  - Online Safety Act 2023: its duties attach to user-to-user, search and provider-pornography services. A first-party Reader with no user-generated sharing is not expected to be in scope. I did not re-read the section text today.
- **Children's content / age rating:** books have no statutory age rating. Service-level: the UK GDPR and the ICO Age Appropriate Design Code apply to online services likely to be accessed by UK children, including services run from outside the UK.
- **Verdict: CLEAR WITH CONDITION.** Conditions:
  - Maison offers no user-to-user features on this title. If it does, the Online Safety Act needs a new check.
  - Child data follows the service-level UK GDPR / Age Appropriate Design Code assessment.

### BR — Brazil

- **Copyright:** public domain. Lei 9.610/1998 art.41 sets life + 70 from 1 January after death, which ran out at the end of 1970 ([L9610](https://www.planalto.gov.br/ccivil_03/leis/l9610.htm), not retrieved today). Under art.24 §2 the State defends the integrity and authorship of public-domain works (from memory; I did not retrieve it today). Attribution and an unaltered text satisfy this.
- **Distribution / registration:** I found no book registration or licence for a foreign free e-book. The legal-deposit law (Lei 10.994/2004) concerns publications produced in Brazil. I did not verify it today.
- **Children's content:**
  - ECA (Lei 8.069/1990) art.79 says publications for children and adolescents must not contain illustrations, photographs, captions, chronicles or advertisements of alcohol, tobacco, weapons or ammunition, and must respect the "ethical and social values of the person and the family". Breach is an administrative infraction under art.257 ([MJ consolidated ECA](https://www.gov.br/mj/pt-br/assuntos/seus-direitos/classificacao-1/legislacao/eca.pdf)).
    - The covers contain none of these items.
    - The text has one non-graphic line where the Giant offers to "take my big sword and slay him". I do not think a literary mention by a character is an "illustration … or advertisement" of weapons, but I did not verify this.
  - **Lei 15.211/2025, the ECA Digital, in force since 17 March 2026:** it applies to every IT product or service *directed to children and adolescents in Brazil or likely to be accessed by them*. The ANPD states that it applies wherever the provider is located. The ANPD enforces it (Decree 12.622/2025). Its obligations include age assurance, parental supervision tools and default protections. Sources: [Planalto L15211](https://www.planalto.gov.br/ccivil_03/_Ato2023-2026/2025/Lei/L15211.htm) (not retrieved; DNS blocked), [Câmara consolidated text](https://www2.camara.leg.br/legin/fed/lei/2025/lei-15211-17-setembro-2025-797997-normaatualizada-pl.html), [ANPD Q&A of 18 Mar 2026](https://www.gov.br/anpd/pt-br/assuntos/eca-digital/perguntas_respostas_eca_digital_18032026.pdf/@@download/file), [ANPD supplier guide](https://www.gov.br/anpd/pt-br/centrais-de-conteudo/materiais-educativos-e-publicacoes/guia-fornecedores-de-produtos-ou-servicos-de-tecnologia-da-informacao.pdf/@@display-file/file) and [Senado news, 17 Mar 2026](https://www12.senado.leg.br/noticias/materias/2026/03/17/eca-digital-para-protecao-on-line-de-criancas-e-adolescentes-entra-em-vigor). I worked from indexed extracts only. **I did not read the operative articles.**
- **Verdict: NEEDS COUNSEL.**
  - **Question BR-1:** "Is a free, India-operated browser Reader offering a children's fairy tale (read/preview, no sale, no user interaction) a 'produto ou serviço de tecnologia da informação direcionado a crianças e adolescentes ou de acesso provável por eles' under Lei 15.211/2025 art.1? If so, which ECA Digital obligations apply before it may be offered to readers in Brazil? Consider age assurance, parental-supervision tools, default settings, a legal representative or contact point in Brazil, and transparency reports. Can anonymous read/preview with no account or data collection satisfy them?"
  - **Subsidiary question BR-2:** "Does a character's line about a sword in an unaltered 1888 literary text engage ECA art.79?"

### SG — Singapore

- **Copyright:** public domain. Copyright Act 2021 s.114 sets life + 70. Terms that had already run out under the earlier life + 50 rule (end of 1950) are not revived ([CA2021](https://sso.agc.gov.sg/Act/CA2021?ProvIds=P13-&ViewType=Advance&WiAl=1)).
- **Distribution / registration:**
  - Under the Broadcasting (Class Licence) Notification, internet content providers are licensed automatically, with no application or fee. They must follow the class licence conditions and the Internet Code of Practice ([IMDA internet standards](https://www.imda.gov.sg/regulations-and-licensing-listing/content-standards-and-classification/standards-and-classification/internet), [Notification](https://sso.agc.gov.sg/SL/28-N1)).
  - Registration is needed only for providers of Singapore-related political or religious programmes and for subscription online newspapers ([IMDA political/religious page](https://www.imda.gov.sg/regulations-and-licensing-listing/political-or-religious-content-related-to-singapore-provided-by-individuals-groups-organisations-corporations)). The 22 Nov lane (`../legal-title-zero-20261122/title.md`) found that this story's Christian imagery does not by itself meet that category.
  - The Undesirable Publications Act covers electronic publications, but it is a prohibition regime, not pre-vetting. I am not aware of any prohibition order for this title, and I did not check the gazette list.
- **Children's content / age rating:** IMDA has no age classification for general books. The Online Safety (Miscellaneous Amendments) Act 2022 regime targets designated online communication services, which Maison is not. Service-level: the PDPA covers any child data.
- **Verdict: CLEAR WITH CONDITION.** Conditions:
  - Content stays within the Internet Code of Practice.
  - If IMDA issues a notice, it is acted on.
  - The Reader is not used to carry Singapore-related political or religious programmes.

  I did not re-retrieve the full operative SSO text (earlier attempts returned 403).

### MY — Malaysia

- **Copyright:** public domain. Copyright Act 1987 s.17 sets life + 50, which ran out at the end of 1950 ([MyIPO](https://www.myipo.gov.my/faq/)).
- **Distribution / registration:**
  - Printing Presses and Publications Act 1984 (Act 301): permits are for printing presses and newspapers. Under s.7 the Minister may prohibit "undesirable" publications. I could not verify whether "publication" reaches a foreign online e-book. Reports show past government statements both extending and retracting online coverage, and a pending proposal to add digital content ([MOHA publishing permit](https://www.moha.gov.my/index.php/en/permit-penerbitan); [Act 301 text](https://www.locjkt.or.id/application/docliblcjkt/upload/Act%20301.pdf), not read).
  - The Online Safety Act 2025 (Act 866), in force since 1 January 2026, binds licensed ASP, CASP and NSP providers. Social-media and messaging services with 8 million or more Malaysian users are deemed licensed ([Malay Mail/MCMC, 1 Jan 2026](https://www.malaymail.com/news/malaysia/2026/01/01/enforcement-of-online-safety-act-takes-effect-strengthening-online-protections-for-children-and-families-says-mcmc/203923)). Maison is not expected to be in scope, but I did not read the Act text.
- **Children's content / religious content:**
  - Malaysia has no statutory age rating for books.
  - Federal Constitution art.11(4) lets federal and state law restrict the propagation of non-Islamic religions among Muslims. Most states have Control and Restriction of the Propagation of Non-Islamic Religions enactments, for example [Pahang Enactment 1989](https://jksp.pahang.gov.my/wp-content/uploads/2021/11/2017-Enakmen-15-Enakmen-Kawalan-Dan-Sekatan-Pengembangan-Agama-Agama-Bukan-Islam-1989.pdf), which I did not read. This story is a Christian allegory, and Maison offers it openly to readers of any faith, including Muslim children. I could not verify how these enactments define publication, delivery or targeting.
  - The Home Ministry also controls religious publications under the PPPA.
- **Verdict: NEEDS COUNSEL.**
  - **Question MY-1:** "Does offering this unaltered 1888 English literary work, which contains Christian allegory (the Christ-child, nail wounds, Paradise), on an openly accessible India-operated website, with no targeting of Muslims, engage either of the following: (a) any state Control and Restriction of the Propagation of Non-Islamic Religions enactment, or (b) PPPA 1984 s.7 or Home Ministry controls on religious publications? Is any permit or prior approval needed?"
  - **Question MY-2:** "Does the PPPA 1984 apply at all to a foreign-hosted online e-book?"

### ID — Indonesia

- **Copyright:** public domain for economic rights. Law 28/2014 art.58 sets life + 70 from 1 January after death, which ran out at the end of 1970 ([WIPO Lex](https://www.wipo.int/wipolex/en/legislation/details/15600)). Moral rights of attribution and integrity under art.5(1) last without time limit. I recall art.57 says so, but I did not see its text today. Credit Wilde and do not distort the text.
- **Distribution / registration:**
  - Private-scope Electronic System Operators (PSE Lingkup Privat) must register under Permenkominfo 5/2020 as amended by 10/2021. Per secondary sources, this includes foreign operators that provide services in Indonesia. Non-registration can lead to access blocking ([BPK](https://peraturan.bpk.go.id/Details/203049/permenkominfo-no-5-tahun-2020), [Hukumonline clinic](https://www.hukumonline.com/klinik/a/kewajiban-penyelenggara-sistem-elektronik-melakukan-pendaftaran-lt598832e6a5643/)). The registration route for foreign operators (OSS) and any size threshold were not verified.
  - I could not establish whether Law 3/2017 on the book system imposes any duty on foreign e-book publishers ([UU 3/2017](https://peraturan.go.id/files/uu3-2017bt.pdf), not read).
- **Children's content:** PP 17/2025 ("PP Tunas") is the child-protection regulation for electronic systems. Komdigi targeted full effect from 28 March 2026. It applies to private PSEs whose products, services or features are designed for children or likely to be accessed by them ([BPK](https://peraturan.bpk.go.id/Details/316698/pp-no-17-tahun-2025), [Komdigi JDIH](https://jdih.komdigi.go.id/produk_hukum/view/id/965/t/peraturan+pemerintah+nomor+17+tahun+2025)). It requires:
  - a self-assessment, reported as 58 questions, followed by a Ministry risk profile;
  - age-band design and parental consent;
  - content filtering and reporting channels.

  Reports say the implementing Ministerial Regulation is Permenkomdigi 9/2026, possibly with a transition period. I took this from secondary news (Bisnis.com) and did not verify it.
- **Verdict: NEEDS COUNSEL.**
  - **Question ID-1:** "Must Reo Enterprise, an Indian proprietorship running a free browser Reader that is accessible in Indonesia, register as a PSE Lingkup Privat under Permenkominfo 5/2020 (as amended) before Indonesian readers can use it? If so, through which route can a foreign operator with no Indonesian entity register?"
  - **Question ID-2:** "Does PP 17/2025 and its implementing ministerial regulation require this service, which offers a children's fairy tale, to complete the risk self-assessment and apply age or parental-consent measures before offering read/preview in Indonesia? Is a transition period in force?"

### PH — Philippines

- **Copyright:** public domain for economic rights. IP Code (RA 8293) s.213 sets life + 50, which ran out at the end of 1950 ([IPOPHL IP Code](https://ilaw.ipophil.gov.ph/pluginfile.php/146/mod_resource/content/2/Philippine%20IP%20Code.pdf)). The s.193.1 right of attribution lasts in perpetuity under s.198.1 ([WIPO Lex RA 8293](https://www.wipo.int/wipolex/en/text/488675); secondary reproductions agree). Credit Wilde.
- **Distribution / registration:** I found no registration or licence requirement for a foreign free e-book. I did not verify the National Book Development Board (RA 8047) publisher registration or the National Library legal deposit. I understand both to concern Philippine publishers and incentives.
- **Children's content / age rating:** books have no statutory age rating. The MTRCB covers film and television. Service-level: the Data Privacy Act 2012 covers child data.
- **Verdict: CLEAR WITH CONDITION.** Conditions:
  - Keep the Oscar Wilde attribution on the Reader and covers.
  - Child data follows the service-level privacy assessment.

### TH — Thailand

- **Copyright:** public domain. Copyright Act B.E. 2537 s.19 sets life + 50, which ran out in 1950 ([DIP Act PDF](https://web2026.ipthailand.go.th/wp-content/uploads/2025/05/COPYRIGHT-ACT-B.E.-2537-1994.pdf)). Under s.18 the heirs' right to object to distortion runs only during the copyright term.
- **Distribution / registration:**
  - The Royal Decree on digital platform service businesses that require notification (B.E. 2565, in force since 21 August 2023) requires notification to ETDA. Its definition targets *intermediaries* that link business operators and consumers ([ETDA decree PDF](https://www.etda.or.th/getattachment/Regulator/DigitalPlatform/law/Clean-Royal-Decree-on-DP-Corrected-1.pdf.aspx?lang=th-TH), [Tilleke summary](https://www.tilleke.com/insights/thailand-issues-royal-decree-on-digital-platforms/28/)). A single publisher presenting its own edition is not expected to be an intermediary platform. I did not verify the final thresholds or exemptions.
  - The Printing Act B.E. 2550 deposit duty concerns printed matter. I did not verify this today.
- **Children's content / age rating:** books have no age rating. The Computer Crime Act s.14 content offences are not engaged by this text. Service-level: the PDPA covers child data. As I recall, it requires parental consent below age 10; I did not verify this today.
- **Verdict: CLEAR WITH CONDITION.** Conditions:
  - Maison stays a first-party publisher for this title, with no third-party sellers or user content intermediated. If that changes, check the ETDA notification again.
  - Child data follows the service-level PDPA assessment.

## Summary

| Region | Copyright | Verdict |
|---|---|---|
| IN | Public domain (end 1960) | CLEAR WITH CONDITION: attribution and integrity; electronic-only (1954 deposit Act unverified); DPDP s.9 for child data |
| US | Public domain (pre-1931) | CLEAR WITH CONDITION: no under-13 data collection except under the COPPA determination |
| GB | Public domain (end 1970) | CLEAR WITH CONDITION: no user-to-user features; UK GDPR / Age Appropriate Design Code for child data |
| BR | Public domain (end 1970) | NEEDS COUNSEL: ECA Digital (Lei 15.211/2025) applicability and obligations; ECA art.79 sword line |
| SG | Public domain (end 1950) | CLEAR WITH CONDITION: class licence and Internet Code of Practice; act on any IMDA notice |
| MY | Public domain (end 1950) | NEEDS COUNSEL: state non-Islamic propagation enactments, PPPA s.7 and Home Ministry religious-publication control; PPPA reach online |
| ID | Public domain (end 1970) | NEEDS COUNSEL: PSE Lingkup Privat registration; PP 17/2025 child-protection duties |
| PH | Public domain (end 1950) | CLEAR WITH CONDITION: perpetual attribution; privacy for child data |
| TH | Public domain (1950) | CLEAR WITH CONDITION: stays first-party (not an ETDA platform); PDPA for child data |

Copyright term is settled in all nine regions. Three regions need counsel on distribution or children's-service rules, so the title is **not CLEAR in every region** and the binding stays **HOLD**. `publication_clearance_pass` stays `false`. Only the owner can sign it.

## What the owner must decide

1. Get answers to BR-1, MY-1 and ID-1/ID-2, or decide in writing whether to accept the risk on them. Accepting a risk is an owner decision under the 23 Nov precedent. It is not a legal conclusion. The subsidiary questions BR-2 and MY-2 can go to the same counsel.
2. Confirm the service-level children's-data position used by the CLEAR WITH CONDITION rows: COPPA (US), DPDP s.9 (IN), UK GDPR/AADC (GB), PDPA (SG, TH) and the Data Privacy Act (PH). Alternatively, confirm that read/preview collects no child personal data.
3. Reconcile this HOLD with the 23 Nov owner clearance decision and the current live state of the edition, which this lane did not read.
4. The stored Reader rights rows (21 Nov inventory) still list 47 territories. Policy says delivery denies the 38 deferred codes anyway. Only the root lane may narrow the rows, through the staff admin. This lane did not change them.
