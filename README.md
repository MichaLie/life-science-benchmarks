# Life Science Benchmarks

**[Open the guide](https://michalie.github.io/life-science-benchmarks/index.html)** · [Search all 53 entries](https://michalie.github.io/life-science-benchmarks/index.html#catalogue) · [Compare results](https://michalie.github.io/life-science-benchmarks/results.html) · [Test a tool](https://michalie.github.io/life-science-benchmarks/test.html) · [Check a claim](https://michalie.github.io/life-science-benchmarks/reading.html)

Imagine you have 1,000 cells. Ten of them are the reason you did the experiment.

Two methods label the cells with 99% accuracy. [Did either of them find the ten you care about?](https://michalie.github.io/life-science-benchmarks/reading.html#rare)

A benchmark sets the task and the scoring rules. A leaderboard tells you who did well. We wrote this guide for the moment someone at a lab meeting asks, **“Would it work on our samples?”**

[![The guide opens with the rare-cell puzzle and a searchable index of benchmarks, results and tests.](assets/preview.png)](https://michalie.github.io/life-science-benchmarks/index.html)

## What brings you here?

**“Which model would you try for bioinformatics?”** Pick the leader on the [Science Index](https://michalie.github.io/life-science-benchmarks/results.html#science). Now look at [one of its three tests](https://michalie.github.io/life-science-benchmarks/results.html#investigation), where agents have to recover missing metadata. Would you still pick the same model? Each table links to the original leaderboard so you can see what’s changed since we looked.

**“Did everyone take the same tests?”** The [first four rows on LatchBio’s biology leaderboard](https://michalie.github.io/life-science-benchmarks/results.html#biology) cover either 12 or 13 tests. Pick a winner, then [compare the same 12 tests](https://michalie.github.io/life-science-benchmarks/results.html#same-tests). Which scores move?

**“We’ve built an agent. Can we put it through one of these tests?”** A search for [OmicsBench](https://michalie.github.io/life-science-benchmarks/index.html?q=OmicsBench#catalogue) turns up four projects with almost the same name. To see whether your agent can recover from an early mistake, try [three public tasks from Michigan and AfterQuery](https://michalie.github.io/life-science-benchmarks/test.html#omics-michigan).

**“Can I try our tracking method before we enter the challenge?”** Yes. [Practise on labelled videos](https://michalie.github.io/life-science-benchmarks/test.html#cell-tracking) before you [register for official scoring](https://michalie.github.io/life-science-benchmarks/test.html#cell-tracking-official). You can also browse [tests for other methods and servers](https://michalie.github.io/life-science-benchmarks/index.html?view=test&tool=Method+or+server#catalogue).

**“Could the model have seen the questions?”** [How benchmarks work](https://michalie.github.io/life-science-benchmarks/basics.html) explains what stays hidden, why public tasks are useful and [how a team can get very good at one particular test](https://michalie.github.io/life-science-benchmarks/basics.html#benchmaxxing). For a score on [GPQA Diamond](https://michalie.github.io/life-science-benchmarks/results.html#providers), it’s also worth asking how many questions were about biology.

## Six results worth a closer look

| At lab meeting | Worked example |
| --- | --- |
| Your colleague cropped the table. Who wins when you put the activity column back? | [ProteinGym](https://michalie.github.io/life-science-benchmarks/benchmarks/proteingym.html) |
| You can follow up ten genes. How many would you expect to hold up? | [Virtual Cell Challenge 2026](https://michalie.github.io/life-science-benchmarks/benchmarks/virtual-cell-2026.html) |
| Can a method find the right paths and put the cells in the wrong order? | [CellBench](https://michalie.github.io/life-science-benchmarks/benchmarks/cellbench.html) |
| The batches mix beautifully on the map. Can you still tell the cell types apart? | [scIB](https://michalie.github.io/life-science-benchmarks/benchmarks/scib.html) |
| The agent got it right once. What happened on the other two runs? | [scBench-Long](https://michalie.github.io/life-science-benchmarks/benchmarks/scbench-long.html) |
| The average error looks small. Would you pick the right compounds? | [OpenADMET–ExpansionRx](https://michalie.github.io/life-science-benchmarks/benchmarks/openadmet-expansionrx.html) |

## For your next journal club

Pick [one of six questions](https://michalie.github.io/life-science-benchmarks/questions.html). In pairs, take one study each. You have five minutes to agree on a sentence you’d both be willing to put in a grant proposal.

For example, [an agent runs your analysis again](https://michalie.github.io/life-science-benchmarks/compare/agent.html). The figure looks just like yours. What would you still want to check about the biology?

[Print the six discussion sheets and facilitator notes](workshop/paired-readings.pdf) or [follow one single-cell study through four decisions](https://michalie.github.io/life-science-benchmarks/walkthrough.html).

## What’s in the index?

**Community preview 0.7.0** covers 53 entries across 14 fields, with extra depth in single-cell biology. The 27 readings include 6 worked guides and 21 short briefs. We’ve also collected 6 dated source tables and 33 testing routes.

We checked all six tables on 31 December 2026. For BioMysteryBench, the [public preview](https://michalie.github.io/life-science-benchmarks/test.html#mystery) and the [full set](https://michalie.github.io/life-science-benchmarks/test.html#mystery-full) now have separate links. All five preview problems appear in the full set. If you’ve used them in a pilot, report them separately.

- **Related catalogues.** Look for a Bio Models or Science Agents link under the field and stage. For example, [LAB-Bench](https://michalie.github.io/life-science-benchmarks/index.html#item-lab-bench) links to its record in Science Agents. The [Virtual Cell Challenge](https://michalie.github.io/life-science-benchmarks/index.html#item-virtual-cell) has two readings here. Its Bio Models link covers the 2025 data.
- Of the [31 entries with testing information](https://michalie.github.io/life-science-benchmarks/index.html?view=test#catalogue), [22 let you score a run, try a subset or submit results](https://michalie.github.io/life-science-benchmarks/index.html?view=test&access=scorable#catalogue). We checked the instructions. We haven’t run these tests.
- [Documented reuse](https://michalie.github.io/life-science-benchmarks/index.html?view=use#catalogue) shows where we found a later study that used a benchmark, dataset or metric. An unassessed benchmark may be widely used.
- [Recently added](https://michalie.github.io/life-science-benchmarks/index.html?view=recent#catalogue) means new to this guide. Use **More filters → Report date** to find papers by year.

This independent guide is for researchers, PhD students and trainers in the ELIXIR community and beyond. We used AI to help find, read and summarise the studies, including preprints. The readings await independent scientific review.

**Spotted a mistake?** [Open an issue](https://github.com/MichaLie/life-science-benchmarks/issues/new) with the edition you’re reading and the table, figure or release note that changes the interpretation. Please leave out confidential data.

[How we review corrections and additions](CONTRIBUTING.md) · [Review history](audit/reviews/) · [What changed](CHANGELOG.md)

## Data and citation

[Download the index as CSV](https://michalie.github.io/life-science-benchmarks/index.csv) or [JSON](https://michalie.github.io/life-science-benchmarks/index.json). For a shortlist, filter the index and choose **Export CSV**. [About the data](https://michalie.github.io/life-science-benchmarks/about.html#downloads) explains how the files fit together and [how we’ve approached FAIR](https://michalie.github.io/life-science-benchmarks/about.html#fair).

<details>
<summary>All data files, sources and schemas</summary>

| What you need | Files |
| --- | --- |
| Projects and their identifiers | [Index schema](https://michalie.github.io/life-science-benchmarks/index.schema.json) · [Linked metadata](https://michalie.github.io/life-science-benchmarks/metadata.jsonld) · [Checksums](https://michalie.github.io/life-science-benchmarks/SHA256SUMS) |
| Readings and the evidence behind them | [Readings](https://michalie.github.io/life-science-benchmarks/catalog.csv) · [Citations and source locations](https://michalie.github.io/life-science-benchmarks/sources.csv) · [JSON](https://michalie.github.io/life-science-benchmarks/catalog.json) · [Schema](https://michalie.github.io/life-science-benchmarks/catalog.schema.json) |
| Test access and dated results | [Access CSV](https://michalie.github.io/life-science-benchmarks/access.csv) · [JSON](https://michalie.github.io/life-science-benchmarks/fieldwork.json) · [Schema](https://michalie.github.io/life-science-benchmarks/fieldwork.schema.json) |
| Subject coverage and reuse | [EDAM terms](https://michalie.github.io/life-science-benchmarks/edam.json) · [Why some entries have no topic](https://michalie.github.io/life-science-benchmarks/about.html#topics) |

</details>

Please [cite the guide](CITATION.cff) for the catalogue and the original study for its findings. The original writing and metadata use [CC BY 4.0](LICENSE-CONTENT.md). The code uses [MIT](LICENSE-CODE). Linked resources retain their own terms.

## Rebuild locally

To read offline, open `docs/index.html` in your browser. You only need the tools below to edit or test the guide.

<details>
<summary>Build and check the guide</summary>

Start with the [contribution guide](CONTRIBUTING.md) and [maintenance schedule](MAINTENANCE.md#proposed-rhythm). Edit the [data](data/), [templates](templates/) or [assets](assets/). The builder replaces generated files in `docs/` and stops if a changed record needs review.

We tested the build with Python 3.12 and Node.js with npm.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
npm ci
npx playwright install chromium
.venv/bin/python build.py
.venv/bin/python tools/check.py
```

For a [publication build](MAINTENANCE.md#before-publication), include the public address with `--base`. Run `npm run handouts` to refresh the workshop PDF. Keep downloaded papers outside this repository.

</details>
