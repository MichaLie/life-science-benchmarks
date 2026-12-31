# Life Science Benchmarks

Find a benchmark for your biological question, see what its scores mean and check whether you can evaluate your own tool.

**[Search all 53 entries](https://michalie.github.io/life-science-benchmarks/index.html#catalogue)** · [Look up a model or method](https://michalie.github.io/life-science-benchmarks/results.html) · [Find a test for your tool](https://michalie.github.io/life-science-benchmarks/test.html) · [Download CSV](https://michalie.github.io/life-science-benchmarks/index.csv)

| Research question | Where to start |
| --- | --- |
| Will my annotation method find rare cells? | [Compare cell-type annotation methods](https://michalie.github.io/life-science-benchmarks/results.html#single-cell). Overall accuracy can hide missed rare cells. Check recall for the cell type you care about. |
| Can I reproduce a published score with public data? | [VIALS](https://michalie.github.io/life-science-benchmarks/test.html#vials) lets you score 161 public image questions. The leaderboard includes 50 more that are private. |
| How does a model we host compare? | [Compare eight models](https://michalie.github.io/life-science-benchmarks/frontier.html#model-chart), including Kimi and DeepSeek. Add your lab’s score if you used the same test and settings. |

The catalogue covers **53 entries across 14 fields**. [Browse 37 entries with results](https://michalie.github.io/life-science-benchmarks/index.html?view=compare#catalogue) or [find 24 with scoring, trial or submission options](https://michalie.github.io/life-science-benchmarks/index.html?view=test&access=scorable#catalogue). Open **What the score means** for the finding, its limits and the source.

<details>
<summary>Browse all 53 projects by field</summary>

Choose a field to open its entries. The last column counts projects with at least one route for self-scoring, a trial or official submission. A zero means we have no such route on file.

| Field | Benchmarks, studies and resources | Score, try or submit |
| --- | --- | ---: |
| [Biodiversity](https://michalie.github.io/life-science-benchmarks/index.html?domain=Biodiversity#catalogue) | iWildCam | 0 of 1 |
| [Bioimaging](https://michalie.github.io/life-science-benchmarks/index.html?domain=Bioimaging#catalogue) | Cell Tracking Challenge, ATLAS · Visual Life Sciences (VIALS), IVMicroscopyBench | 2 of 3 |
| [Bioinformatics](https://michalie.github.io/life-science-benchmarks/index.html?domain=Bioinformatics#catalogue) | LAB-Bench, BioBasicsBench, LifeSciBench, BixBench, BiomniBench-DA, BioResearchBench, BioMysteryBench, BixBench3, BioXArena, BioXArena-Pro, LABBench2 | 7 of 11 |
| [Drug discovery](https://michalie.github.io/life-science-benchmarks/index.html?domain=Drug+discovery#catalogue) | OpenADMET–ExpansionRx, TDC ADMET, CACHE Challenge 1 | 1 of 3 |
| [Genomics](https://michalie.github.io/life-science-benchmarks/index.html?domain=Genomics#catalogue) | Genome in a Bottle, GENEB, EpiBench, VariantBench | 1 of 4 |
| [Images & assays](https://michalie.github.io/life-science-benchmarks/index.html?domain=Images+%26+assays#catalogue) | ScreenBench | 0 of 1 |
| [Life sciences](https://michalie.github.io/life-science-benchmarks/index.html?domain=Life+sciences#catalogue) | MutaBench, LatchBio · Capabilities V1 | 1 of 2 |
| [Microbiome](https://michalie.github.io/life-science-benchmarks/index.html?domain=Microbiome#catalogue) | CAMI II, MetagenomicsBench | 0 of 2 |
| [Mixed science](https://michalie.github.io/life-science-benchmarks/index.html?domain=Mixed+science#catalogue) | GPQA Diamond, Terminal-Bench-Science 0.1, AI4Sci-Bench, Vals AI · Science Index | 3 of 4 |
| [Oncology](https://michalie.github.io/life-science-benchmarks/index.html?domain=Oncology#catalogue) | OncologyBench | 0 of 1 |
| [Proteins](https://michalie.github.io/life-science-benchmarks/index.html?domain=Proteins#catalogue) | ProteinGym, CASP16, CAFA4, CAMEO · fixed benchmarks | 2 of 4 |
| [Proteomics](https://michalie.github.io/life-science-benchmarks/index.html?domain=Proteomics#catalogue) | PYE, ProteomicsBench · Bottom-Up | 1 of 2 |
| [RNA & multi-omics](https://michalie.github.io/life-science-benchmarks/index.html?domain=RNA+%26+multi-omics#catalogue) | SEQC, Quartet, OmicsBench · Michigan & AfterQuery, OmicBench · OmicVerse, OmicsBench v1 · LatchBio, OmicsBench · SeedScientist | 3 of 6 |
| [Single-cell biology](https://michalie.github.io/life-science-benchmarks/index.html?domain=Single-cell+biology#catalogue) | Virtual Cell Challenge, CellBench, scIB, scBench-Long, Open Problems · Label projection, Liu et al., scBench, SpatialBench, SpatialBench-Long | 3 of 9 |

</details>

[![Benchmark catalogue with biological tasks, results, access conditions and score explanations.](assets/preview.png)](https://michalie.github.io/life-science-benchmarks/index.html)

## What do these benchmarks measure?

| Benchmark | What it tests | What the score means for your work |
| --- | --- | --- |
| [Open Problems](https://michalie.github.io/life-science-benchmarks/index.html#item-open-problems) | Transfer cell-type labels to a new batch. | On the [Immune Cell Atlas](https://michalie.github.io/life-science-benchmarks/results.html#single-cell), scANVI with scArches scores higher for accuracy, while scANVI alone scores higher for macro F1. A missing result leaves accuracy unknown. |
| [Cell Tracking Challenge](https://michalie.github.io/life-science-benchmarks/index.html#item-cell-tracking) | Outline cells and follow them through microscopy videos. | The [overall score and complete tracks](https://michalie.github.io/life-science-benchmarks/results.html#imaging) answer different questions. For a lineage study, check how often the method keeps a cell’s identity throughout the movie. |
| [ProteinGym](https://michalie.github.io/life-science-benchmarks/index.html#item-proteingym) | Rank the effects of protein variants. | [Stability and activity](https://michalie.github.io/life-science-benchmarks/results.html#proteins) favour different predictors in the published comparison. Check which assays contributed to each average. |
| [GENEB](https://michalie.github.io/life-science-benchmarks/test.html#geneb) | Classify DNA sequences with a fixed model and varying amounts of labelled data. | Compare the same task and training set size. The best model for a task can change when labels are scarce. |
| [TDC ADMET](https://michalie.github.io/life-science-benchmarks/test.html#tdc-admet) | Predict a molecular property on held-out chemical structures. | Each property has a separate test. A team can report only one, so check which property and metric you share. |
| [Virtual Cell Challenge](https://michalie.github.io/life-science-benchmarks/index.html#item-virtual-cell) | Predict expression changes after perturbation. | [Distinguishing perturbations](https://michalie.github.io/life-science-benchmarks/benchmarks/virtual-cell-2026.html) and recovering the list of significant genes are separate outcomes. |
| [BioMysteryBench](https://michalie.github.io/life-science-benchmarks/index.html#item-mystery) | Recover missing information about a study from its data. | [Compare models under the same software setup](https://michalie.github.io/life-science-benchmarks/results.html#investigation). The order can change when the biology score is averaged with two other tests in the [Science Index](https://michalie.github.io/life-science-benchmarks/results.html#science). |
| [scBench-Long](https://michalie.github.io/life-science-benchmarks/index.html#item-scbench-long) | Complete a multi-step single-cell investigation. | [Passing once and passing on every attempt](https://michalie.github.io/life-science-benchmarks/benchmarks/scbench-long.html) give different estimates of reliability. The June paper and the [V1 board](https://michalie.github.io/life-science-benchmarks/results.html#long) also cover different numbers of tasks. |

A benchmark defines a task and scoring rules. A leaderboard reports results under those rules. Match the task, edition, metric and software before comparing scores. On the [LatchBio Capabilities V1 board](https://michalie.github.io/life-science-benchmarks/results.html#biology), for example, the four leading configurations cover either 12 or 13 tests. We show the published values alongside [our calculation on the 12 shared tests](https://michalie.github.io/life-science-benchmarks/results.html#same-tests).

The [results search](https://michalie.github.io/life-science-benchmarks/results.html) covers selected rows from six boards, the ProteinGym study and five frontier model comparisons. A model missing here may still appear in the [organisers’ full results](https://michalie.github.io/life-science-benchmarks/results.html#sources).

## Who can run what?

Choose a [method or server](https://michalie.github.io/life-science-benchmarks/test.html?tool=Method+or+server#finder) for an analysis pipeline, a [model](https://michalie.github.io/life-science-benchmarks/test.html?tool=Model#finder) for predictions or representations, an [analysis agent](https://michalie.github.io/life-science-benchmarks/test.html?tool=Analysis+agent#finder) for multi-step work or an [ML coding agent](https://michalie.github.io/life-science-benchmarks/test.html?tool=ML+coding+agent#finder) for building and evaluating models. Choose [Reference](https://michalie.github.io/life-science-benchmarks/test.html?tool=Reference#finder) to explore a collection of existing evaluations.

Of the [33 entries with testing information](https://michalie.github.io/life-science-benchmarks/index.html?view=test#catalogue), [24 let you score a run, try a subset or submit results](https://michalie.github.io/life-science-benchmarks/index.html?view=test&access=scorable#catalogue). Some projects offer more than one option. **No route listed** means we have yet to document one.

| Option | Who can use it and what to check |
| --- | --- |
| [Score it yourself](https://michalie.github.io/life-science-benchmarks/test.html?access=Self-score#finder) | A team with the required data, software and computing resources can score a specified release or development set. For [cell annotation](https://michalie.github.io/life-science-benchmarks/test.html#open-problems), match the code to the published results. |
| [Try a subset](https://michalie.github.io/life-science-benchmarks/test.html?access=Subset#finder) | A team piloting a tool can try selected tasks. The [five public BioMysteryBench problems](https://michalie.github.io/life-science-benchmarks/test.html#mystery) also appear in the [restricted set of 90](https://michalie.github.io/life-science-benchmarks/test.html#mystery-full). Report those five separately if the agent has seen them. |
| [Submit for scoring](https://michalie.github.io/life-science-benchmarks/test.html?access=Submit#finder) | Eligible teams follow the organiser’s rules. For cell tracking, [local practice on labelled videos](https://michalie.github.io/life-science-benchmarks/test.html#cell-tracking) and [registered submission](https://michalie.github.io/life-science-benchmarks/test.html#cell-tracking-official) use different conditions. |
| [Inspect examples](https://michalie.github.io/life-science-benchmarks/test.html?access=Examples#finder) or [request access](https://michalie.github.io/life-science-benchmarks/test.html?access=Request#finder) | Examples show the task format. Check any sign-in, permission, cost and reuse conditions before planning a full run. |

## Comparing language models

[Compare release charts](https://michalie.github.io/life-science-benchmarks/frontier.html#terminal-science) from Anthropic, OpenAI and Google with independent results. Check which tools each model could use and how many attempts counted towards its score.

[Switch between three Vals AI charts](https://michalie.github.io/life-science-benchmarks/frontier.html#model-chart) for Kimi K3.1 Pro, DeepSeek V4.1 Flash and six Claude, Gemini and GPT models. BioMysteryBench measures biological data analysis. The Science Index averages that result with two other tests, which can change the ranking. If you enter a score from your own run, it stays in your browser tab.

On [Terminal-Bench-Science](https://michalie.github.io/life-science-benchmarks/frontier.html#terminal-science), [BioMysteryBench](https://michalie.github.io/life-science-benchmarks/results.html#investigation) and the [Vals Science Index](https://michalie.github.io/life-science-benchmarks/results.html#science), **Check live results at Vals AI** reads the latest public board on demand. The source date and fetch time appear with the preview. The reviewed tables stay available offline. The other comparisons link to the original releases and boards.

## Coverage and review

**Community preview 0.9.1** includes 6 checked source tables and 35 testing routes. We checked all six tables on 31 December 2026. Five have source update dates. Open Problems identifies its release by version. The 27 readings include 6 worked guides and 21 short briefs. Single-cell biology has the most detailed coverage.

- [Documented reuse](https://michalie.github.io/life-science-benchmarks/index.html?view=use#catalogue) links to later applications. Unassessed projects may also be widely used.
- [Added in v0.4.0](https://michalie.github.io/life-science-benchmarks/index.html?view=recent#catalogue) shows when entries first appeared in the catalogue. Choose **More filters → Report date** for the publication year.
- [Bio Models and Science Agents links](https://michalie.github.io/life-science-benchmarks/about.html#index) connect related catalogue records. Labels identify different editions and broader platforms.

This independent resource is for the biology community, including ELIXIR researchers. AI tools helped find, read and summarise sources, including preprints. We checked the documentation without running the benchmarks. Independent scientific review is pending.

**Spotted a mistake?** [Open an issue](https://github.com/MichaLie/life-science-benchmarks/issues/new) with the edition and the table, figure or release note that changes the interpretation. Please leave out confidential data.

[How to contribute](CONTRIBUTING.md) · [Review history](audit/reviews/) · [What changed](CHANGELOG.md)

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

## Learning resources

[How benchmarks work](https://michalie.github.io/life-science-benchmarks/basics.html) · [How to read a score](https://michalie.github.io/life-science-benchmarks/reading.html) · [Single-cell walkthrough](https://michalie.github.io/life-science-benchmarks/walkthrough.html) · [Six journal club discussions](https://michalie.github.io/life-science-benchmarks/questions.html) · [Printable sheets and facilitator notes](workshop/paired-readings.pdf)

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
