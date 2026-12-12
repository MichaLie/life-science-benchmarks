# Updating Life Science Benchmarks

A researcher may choose a method from a single row. Before adding or changing one, establish what someone could reasonably conclude from that row alone. Record the evidence that supports it and the most important reason the conclusion might change.

Every new or changed reading, testing route, comparison snapshot, project grouping, paired lesson, page template, catalogue description and topic vocabulary needs a recorded audit. This applies to people and AI assistants. The local build checks the review before writing the site. A passing check cannot establish that the source was read correctly.

## 1. Check the evidence before editing

Start from [the review queue](MAINTENANCE.md#proposed-rhythm) or a specific research question. Search the index, including alternate names, DOIs, related tasks and previous editions. Decide whether this is a correction, another route to an existing test, a new edition or a genuinely different benchmark.

| Check | What the reviewer must establish |
| --- | --- |
| Identity and version | Identify the organiser, evaluator, model provider, paper status, edition, dataset, scoring code and source date. Check whether names, tasks or results overlap. |
| Sources and corrections | Read the original report, relevant methods, tables, supplements and amendments. Check the publisher and organiser for corrections, withdrawal or supersession. For a live board, note the exact dated view, columns and rows. Record the URL, access date, version and precise locator. |
| Claims and limits | Recheck every number, unit, direction, denominator, tie, comparator and exclusion. Recompute derived values. Check split, leakage, uncertainty, repeated runs, tool access and what remains hidden. Separate what the authors measured from what a lab might infer. |
| Access and rights | Inspect the actual release or submission instructions. Distinguish public examples, practice, scoring and official submission. Record restrictions, sign-in, paid dependencies, licence and any unverified capability. Document whether anyone ran it. |
| Metadata and links | Preserve UUIDs, names, versions and citation links. Check EDAM scope and preferred labels, or explain an unmapped subject. Distinguish later applications from development and shared authorship from independent evidence. |
| Dependent pages | Follow all links in both directions. Check the index question, guide, snapshots, examples, teaching pages, CSV, JSON, JSON-LD and handouts. Reassess the wording when rankings or scoring rules change. |

**Hold an unsupported claim.** If the paper is inaccessible, an amendment is unresolved, a number cannot be reproduced or the review would cross access restrictions, leave that claim out. Keep the candidate and the precise open question outside the shipped collection. A public release note can support a narrow claim about availability. It cannot verify results hidden in a paper. A working URL proves only that a destination responded.

For a material problem in an existing entry, promptly flag the affected claim, preserve its identifier and record the reason, correction date and replacement where applicable. Check every linked use. Do not silently substitute a new edition or update a check date after a failed retrieval.

## 2. Edit the source records

Follow the [field and version instructions](MAINTENANCE.md#from-candidate-to-record) and the [project grouping rules](MAINTENANCE.md#keep-the-index-complete). Edit `data/`, `templates/` or `assets/`. The builder replaces generated files in `docs/`. Keep working notes, full texts, downloaded task data, private identifiers and credentials outside the repository.

- Give every new source record a stable ID. A project slug determines its permanent local UUID. A changed scientific task needs a separate identity when its results no longer describe the same comparison.
- Assign each reading, route and snapshot exactly once in `data/projects.json`. Explain edition differences in `edition_note`. For multiple testing routes, give every route a distinct `route_labels` entry. A related test from a different family belongs in `related_tests` with an explanation.
- For projects without a reading, choose a verified `topic` such as `topic_3383` or record a specific `unmapped` explanation. Check the [EDAM procedure](MAINTENANCE.md#checking-edam-topics) before extending the vocabulary.
- Update the version and modification date in both datasets, the version and release date in `CITATION.cff`, `CHANGELOG.md` and the README summary. Preserve individual source and review dates unless the evidence has been checked again. Add a dated change note to the affected reading.

## 3. Record the review

From the repository root, after [installing the local dependencies](README.md#rebuild-locally), use a temporary file outside the repository.

```sh
review_file=$(mktemp)
python3 audit.py --pending > "$review_file"
cat "$review_file"
```

This unsigned form lists the exact records needing review, including affected projects and pairs. An empty `records` object means no new content review is pending. Do not submit the blank form.

1. Open the sources and compare the proposed change against all six checks above. Use one form for a group only if its reviewer, date, scope and evidence checks apply throughout. Separate unrelated reviews.
2. Keep the generated record keys, identifiers, sources and SHA-256 values intact. For each `locator`, name the page, table, row, release section or repository path. Include any additional sources, calculation or scoped qualification needed to reproduce the decision. For an index grouping, identify its member records and the reason they belong together.
3. Enter the actual date, author, reviewer, scope and remaining limitations. Write a finding under each check. Explain why a check is inapplicable when necessary. Use `AI editorial`, `Human editorial` or `Independent domain review` for the role. Name the agent if it performed the check. A self-check or another model's agreement is editorial work. Only a qualified human who did not author the work can support `Domain reviewed`.
4. Resolve all material problems or narrow the claim and review it again. Only then set `decision` to `accepted` and save a new file under `audit/reviews/YYYY-MM-DD-NN.json`. Keep files in chronological order. See [a completed editorial example](audit/reviews/2026-12-12-01.json). Never replace an earlier review or regenerate the baseline.
5. If any reviewed content changes, generate a fresh pending list and revisit the affected evidence. The checksum binds a review to the local record. For a changing external source, record its dated version and retain a permitted snapshot or checksum in the private evidence workspace.

## 4. Check the finished update

Before the first commit of an update, use the unchanged base commit as the comparison point. For a branch with commits, use the original base commit instead of `HEAD`.

```sh
python3 audit.py --base HEAD
python3 build.py --base https://michalie.github.io/life-science-benchmarks/
python3 tools/check.py --base HEAD
```

The last command checks the review history, schemas, identities, local links, exact exports, reproducible build, intentional failure cases and browser behaviour. It also checks the Git index for PDFs outside the workshop pack, private evidence folders and environment files. Repeat it after staging. Inspect the staged diff for restricted material and credentials that filenames alone cannot identify. Run `npm run handouts` when the version or teaching material changes. Check page breaks and links in the seven-page PDF. Refresh the README preview when the visible interface changes.

Try a real question in the [index](docs/index.html#catalogue). Compare two versions, follow the testing option, inspect the source and export the filtered rows. Check a narrow screen and keyboard navigation. Record the tests, outstanding limits and reviewer in the pull request. The public branch serves the generated files in `docs/`. Keep a proposed change on a separate branch until a maintainer approves publication.

## What remains a human decision

The frozen [0.4.0 baseline](audit/baseline.json) identifies the earlier editorial drafts. It grants no scientific approval. The review files are an append-only record of decisions, without identity authentication. A maintainer needs to verify attribution and the cited evidence, especially when an author or agent performed an editorial check. The community preview invites independent subject review. Keep the current review status visible until a qualified reviewer signs off.

The [pull request workflow](.github/workflows/audit.yml) runs local checks without publishing. On a hosted repository, make that check and a human review required before merging, and protect the workflow and audit history. Those repository settings sit outside this local copy. [Release decisions](MAINTENANCE.md#before-publication) include attribution, terms, preservation, persistent identifiers and metadata validation.
