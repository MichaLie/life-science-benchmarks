# Maintaining the field guide

A reader should be able to trace a sentence about a score to the right table, in the right version, and decide whether the comparison fits their question.

Start with the [update and evidence review procedure](CONTRIBUTING.md). Use this page for the details of each data source. The [review history](audit/reviews/) and [frozen preview](audit/baseline.json) document what the automatic check protects.

## Updating tests and results

The guide is static. A visit never triggers a live fetch. A reader can explicitly check one of three Vals AI boards. Snapshot dates, editorial checks and live retrieval times serve different purposes.

1. For each comparison in [fieldwork.json](data/fieldwork.json), check the source, edition, evaluation setup, table and exclusions. Look for changes to scoring rules, study overlap, missing results, costs and reported uncertainty. Retain the source date in the updated field or use null if unconfirmed. Keep the check date unchanged if the source cannot be inspected. After seven days the browser flags a check as due. The command below uses the same interval.
2. Keep the two Vals tables together when rechecking the paired example. It appears only when each table has a single leader at the displayed precision, the leaders differ, both appear in both tables and the source dates match. Include any ties for first when selecting rows. Check the source positions in each `selection` caption. If the order changes, revise the adjoining prose and example or retire it. Check the cell-tracking workbook date in its Introduction and compare the same method IDs and dataset across both sheets.
3. For each testing route, confirm the materials a researcher can access, grader, sample overlap, licences, sign-in, submission requirements and likely costs. Give practice and official submissions separate records when their requirements differ. The scoring route and access gate are independent. Compare links to related guides and avoid implying the same edition. Add keywords where useful.
4. Keep each short ID and UUID stable across corrections. Use a fresh ID for a different test, edition or submission route. Preserve the exact source table in version history. Check the [schema](data/fieldwork.schema.json), version, modification date and rights alongside the main catalogue. Rebuild, verify and run the browser checks.

### Frontier model comparisons

Review the `frontier` entries weekly alongside the six boards. Check for new launch reports from each provider and changes to the independent boards. The review queue lists the sources of each comparison. For a release preserve the original date, edition, full set of columns, missing scores and precision. In each report sort the model rows by score, high to low. Keep reasoning settings and fallback policies in the names or setup. Check all ties at both ends of a selection. Compare only like units within a report. A board can have a null publication date. Give the check date separately.

The Terminal-Bench-Science view holds the independent comparison fixed while the reader changes the provider. The gap uses the first two displayed scores. The reference bar uses the reported standard error of the first estimate alone. Recheck the label, uncertainty interpretation and source if either leading model changes. Keep the two Artificial Analysis index versions separate.

For the graph, check all three Vals boards together. Record the original row numbers, scores and dates. Include the first three rows of each board with ties, Gemini 4 Neon and both models in `open_weights` on all three boards. Check the model cards, file listings and licence files separately. Recheck the selection text and default comparison whenever names change. The Science Index already includes both component tests shown. Keep local scores separate for each benchmark and out of requests, storage and links.

The controls in `templates/live.html` and `templates/model_chart.html` read public Vals AI tables on request using `assets/live.js`. Test the actual request from a browser and confirm the titles, dates, units, task versions, setups and selected rows against the publisher. The short previews include ties at third place. The graph requires every selected name even far below third place. Revisit the adapter if the public table format changes. A failed request must retain the saved comparison and source link. A live response never updates the stored rows, review dates or downloads. Keep all routine tests offline.

### Comparing the same tests

Save the [LatchBio V1 JSON export](https://benchmarks.bio/results/v1/latest.json) outside this repository. Record the data date and checksum. In the first four Capabilities rows, check the exact missing benchmark IDs. Equal counts can conceal different sets. The current example applies only when all incomplete rows omit the same single benchmark and the other rows cover the whole index.

For `coverage_check`, copy the full-precision percentages from `overallScorePct` and the excluded component in `scores`. Use null only for an absent component. Sum the eligible `overallWeightEvaluationCount` values for the total weight. The site removes the excluded test’s contribution and divides by the remaining weight. The following read-only check independently averages the individual component scores in the saved file. Run it from the repository root.

```sh
python3 -m tools.check_latch /path/to/latch-v1.json
```

Recheck the interpretation, source positions and references in the README and About page. If the missing tests or scoring rules change, revisit the calculation before using the example again.

### Checking cell annotation results

Save the source HTML of the [Open Problems label projection release](https://www.openproblems.bio/benchmarks/label_projection/v2.0.0/) outside the repository. Record the version and checksum. The following check reads the raw scores embedded in the page for the Immune Cell Atlas. It matches both the method and its parameter setting, including the two scGPT configurations.

```sh
python3 -m tools.check_projection /path/to/label-projection-v2.0.0.html
```

Separately recheck the full release’s quality indicators, the six dataset names, the direction of both comparisons and the tested version of the method interface. A missing row, a run with no score and a score of zero have distinct meanings. Open the results page on a phone and check that all three remain distinguishable.

## Proposed rhythm

- **Weekly trial** — Review the six snapshots from four publishers. Track time and material changes. A check date is earned by inspecting the source. No automatic updates are configured.

- **Monthly** — Look for new challenges, papers, assessments and corrections. Check organisers’ pages, [OpenEBench](https://openebench.bsc.es/), [Open Problems](https://openproblems.bio/), topic-specific repositories, relevant preprints and journals. Follow citations to find actual applications. Compare candidate entries with existing editions.
- **Every quarter** — Revisit each entry. Start with live leaderboards, preprints, new versions and records where uptake is unassessed. Confirm topic mappings and source locations. Record the review date only after checking the evidence.
- **On a material correction** — Flag the affected interpretation promptly, check the source, update dependent guides and teaching pages, then describe the change in the record and [changelog](CHANGELOG.md). Retain the prior version for citation.

A local command lists the catalogue, test and comparison sources and flags snapshots after seven days and other records after 90 days. The optional online pass checks public URLs and DOI relations. It queries Crossref first and tries DataCite after a 404, including for Zenodo deposits. A version link alone does not establish a correction. Redirects and HTTP errors need a human check. Silence from a registry cannot rule out corrections. No scheduled tasks are active.

```sh
python3 tools/review.py > /tmp/benchmark-review.csv
python3 tools/review.py --online > /tmp/benchmark-link-review.csv
```

## From candidate to record

1. **Start with a research decision.** Identify who would act on the result, the comparison they need, and a plausible misreading. Check the full source, figures, relevant supplements and any organiser corrections. Record which version was available and any limits on access. Keep private readings and downloaded articles outside this repository.
2. **Choose the unit.** A new task, split or scoring rule can justify a separate edition. Give it a new slug and UUID URN, generated once with `python3 -c "import uuid; print(uuid.uuid4().urn)"`. Keep both stable across minor corrections. Preserve retired pages with a clear status and successor link.
3. **Write a brief in [data/catalog.json](data/catalog.json).** Follow the [schema](data/catalog.schema.json). Name the comparator, data, metric, denominator and material exclusions as needed. Separate the reported result, the limit of interpretation and a concrete check for the reader. Fill in the source title, persistent URL and a precise locator. Put the primary comparison first. For a full guide, add a worked example and label illustrative numbers. Check each reported value against the original.
4. **Describe timing and use.** Use the date of the cited report or edition. A live resource has a companion paper year separately. Record the comparison design independently of later use. A reuse example needs a cited application and a note on what was used. Count a preprint and its published successor once. Check for overlapping authors, data and tasks. A URL count cannot establish independence or consensus. Add the source year and the component used to every example. Mark shared authors only when verified. The default is unassessed. Papers primarily extending the resource belong under Resource development. The build counts only Reuse example links.
5. **Map and review.** Confirm the EDAM label and URI against the [ontology](https://edamontology.org/) and check that the term is current. Confirm the scope with a domain reader. Record the type and date of review, material changes and source versions. A second AI reading is an editorial check. Independent scientific review requires a person with suitable expertise.
6. **Record the audit, regenerate and test.** Follow the [review form instructions](CONTRIBUTING.md#3-record-the-review). Update the version, date, [citation](CITATION.cff) and changelog together. Follow the [build instructions](README.md#rebuild-locally). Inspect the changed guides on desktop and a phone, including retrieval by alias and DOI, export and links to the underlying evidence. Update the README counts and preview if the selection changes.

## Paired readings and print

Each entry in `comparisons` links two existing record slugs. Choose a decision that calls for two different kinds of evidence. Check each locator against the primary source for its side. A teaching prompt may explore a possibility. Make clear what the researchers actually observed. Give the facilitator a concrete distinction to listen for.

After a change rebuild the HTML, run `npm test` and regenerate the workshop pack with `npm run handouts`. The PDF contains only our original teaching material with public source links. Keep one A4 sheet per pair. The last sheet contains the facilitator notes. Check links and page breaks when the selection changes. The test for byte-for-byte reproduction covers the site in `docs/`. The PDF carries the print time and depends on local fonts.

## FAIR and release decisions

The catalogue itself is the reusable dataset. The [AI for Science portal](https://github.com/MichaLie/MichaLie.github.io) inspired a short route from topic to resource. The unified index and its downloads use [project groupings](data/projects.json). The reading and fieldwork files hold the evidence.

### Keep the index complete

- Write a short `task` description for each project in [projects.json](data/projects.json). State what the test measures in terms a biologist can recognise. Check it against every linked edition. Keep edition-specific findings, scores and dates with the source record. The index exports preserve the original question alongside the task.
- Keep the collapsible field directory in the README in catalogue order within each field. Count distinct projects with any self-scoring, subset or submission route. A project with two options still counts once.
- Check the default row with no filters. The system, access condition and scoring option must refer to the same route. A missing route means that the catalogue has no documented option. Try a published name and an absent name in the results search. Confirm that the original comparison, dates and links to the full results stay available.
- Assign each reading slug, access ID and board ID to exactly one project. Use `editions` (preferred reading first), `tests` and `board`. Keep the project slug stable because it determines the row UUID and URL. A related guide, shared name or task in a collection is insufficient evidence of project identity.
- Set `since` to the version that first lists the project in the main index. Keep it when updating a score or adding a route. Use the same version in both datasets, CITATION.cff and the change history.
- Readings supply field, stage and design. For entries without readings, set the domain and review the inferred stage and design. Report years come only from readings. Never use an access check as the publication date.
- For a direct result link, use the exact source label from the first route in `board_link` or `study_link`. Prefer the local dated snapshot if one exists. `comparison` selects a provider section, the protein exercise or a reading’s primary board or report. Other full guides link to their worked table.
- Rebuild and verify all exports, including links and member UUIDs. Check both names whenever projects sound alike and keep earlier editions accessible.

### Checking EDAM topics

Read the definitions in the [pinned EDAM release](https://github.com/edamontology/edamontology/releases/tag/1.25.20260626T1230Z). Confirm that the subject fits the whole benchmark or the explicitly indexed task. Do not assign a specialised topic to a mixed-science ranking solely because it includes one component. For an unsuitable match, record a specific reason in `unmapped`. These decisions are visible in [About](docs/about.html#topics) and the index exports.

The [local topic list](data/edam.json) contains the preferred labels in use. Download the release’s EDAM.owl asset outside the repository. Compare its hash with the publisher’s digest. To verify the chosen labels and check for obsolete terms, run the following command with the actual file path.

```sh
python3 tools/check_edam.py /path/to/EDAM.owl
```

For a new term, add its exact ID and preferred label to that list. When moving to a new ontology release, check all labels, replacements, scopes and deprecations. Update source, version, attribution, terms and checksum together. Audit any changed mapping. The offline build checks the selected vocabulary. It never silently accepts new terms from a remote service.

### Before publication

- Maintain stable UUIDs and URLs. Keep the data dictionary, source locators, EDAM terms, version and review state available with the exports. Keep metadata accessible if an underlying dataset disappears.
- Confirm stewardship, attribution, review status and licences for each release. The community preview invites corrections while the entries await independent scientific review. Keep that status visible. Check CC BY 4.0 for our original writing and metadata and MIT for code in the documentation, citation, exports and linked metadata where applicable. EDAM and linked resources have separate terms. No endorsement by ELIXIR is implied.
- Build with `python3 build.py --base https://michalie.github.io/life-science-benchmarks/` for the public site. Update the citation and links together if the canonical address changes. This writes canonical links, absolute download URLs and a sitemap locally. It also changes Markdown links starting with `docs/` in the README to the public address so a reader can open the guide directly. Running the builder without a base address switches these links back to local files. Review the diff, including the example searches and links to individual sections. Run the checks again. Publishing is a separate action.
- Validate deployed metadata against [Bioschemas Dataset](https://bioschemas.org/profiles/Dataset/1.0-RELEASE) and [TrainingMaterial](https://bioschemas.org/profiles/TrainingMaterial/1.0-RELEASE). Metadata references those profiles. Record conformance only after validation. Confirm the landing pages and downloads work without login.
- Archive each release with checksums and a persistent identifier. Link the version DOI back to the catalogue and its citation metadata. Retain the local record UUIDs. Register the catalogue and training resources in relevant community services when eligible. Keep the scope of any registration explicit.

For publication and reuse planning, see [ELIXIR RDMkit](https://rdmkit.elixir-europe.org/data_publication) and the [FAIR Cookbook guide to data dictionaries](https://faircookbook.elixir-europe.org/content/recipes/interoperability/creating-data-dictionary.html).

## Audit history

### Community preview 0.6.0

The first public snapshot starts its own Git history. Earlier development commits stay in the local archive. The baseline identifies the local 0.4.0 revision. Its record digests and the append-only review files are included for continuity. Version 0.6.0 changes the public address, licensing and release metadata. It adds no new benchmark results or claims of independent review.

### Checks for 0.5.0

The frozen 0.4.0 inventory preserves the earlier editorial state. The [0.5.0 review](audit/reviews/2026-12-12-01.json) covers the selected EDAM terms, edition warnings, route distinctions and interface changes. It leaves source scores, study review dates and independence claims unchanged. All readings still await independent scientific review.

The [index schema](data/index.schema.json) covers one project per row. The dataset JSON-LD now nests reading articles and testing and comparison records inside each project’s `hasPart`. Use the project UUID for a family, and the member UUID for an edition, testing route or snapshot. The EDAM vocabulary terms retain [their own attribution and terms](data/edam.json).

### Preview audit · 12 December 2026

The 27 guides and briefs cite 59 sources counting repeated links, with 57 distinct URLs. During the link check 47 returned HTTP 200. Ten publisher destinations returned HTTP 403 to the automated client. The ten DOIs and corresponding titles were confirmed through Crossref. Registry confirmation establishes the bibliographic match. It leaves access to the publisher page unverified by this check.

The affected DOIs are listed below for the next manual check.

| Source | DOI |
| --- | --- |
| CASP16 | 10.1002/prot.70031 |
| CACHE Challenge 1 | 10.1021/acs.jcim.4c01267 |
| Single-cell preprocessing | 10.1101/2021.06.17.448895 |
| OpenADMET operations | 10.26434/chemrxiv.15009105/v2 |
| OpenADMET assessment | 10.26434/chemrxiv.15009342/v2 |
| CAFA4 report | 10.64898/2026.05.06.722942 |
| BiomniBench | 10.64898/2026.05.12.724604 |
| LifeSciBench | 10.64898/2026.08.13.744657 |
| BioResearchBench | 10.64898/2026.10.28.762290 |
| Virtual Cell Challenge metrics | 10.64898/2026.11.17.767214 |

The offline verifier checks source links against the catalogue, all internal targets, citation metadata, exports and checksums, and compares a clean rebuild byte for byte. Browser tests cover five viewport widths, keyboard navigation, interactive examples, search, filters, CSV export and offline reading. Automated accessibility checks cover all generated HTML pages. A manual accessibility review remains useful before launch.

### Checks for 0.2.0

All three updated version-specific arXiv links returned HTTP 200. The additional discovery links are separate from the 57 distinct study URLs. ProteoBench and Omnibenchmark documentation were readable through the web reader but returned HTTP 403 to a direct script. Polaris responded to both. The original 0.2.0 queue covered study citations. The current queue also covers route links and comparison sources.

The editorial audit separated the GIAB team's own development of genomic stratifications from applications using the resource. Author overlap was checked for the flagged GIAB, scIB and CellBench links. Other examples remain unassessed for independence. The OpenADMET discussion uses the assessment preprint v2, PDF pages 14 and 23. The two solubility clusters describe measured values. The authors excluded values reported only as bounds.

All six paired readings include a short note for facilitators. The suggested durations are planning estimates. No teaching session or independent human review has yet been recorded.
