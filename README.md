# Concord

> **Confidential: private repository.** This repository contains patentable subject matter. Keep it **private**, and make no public disclosure (public repo, arXiv, poster, talk) until a provisional patent application is filed.

Concord is a cross-informant reconciliation engine and offline product for neurodevelopmental assessment. It reconciles a child's parent, teacher and device-task scale scores into one profile of what both settings agree on, and it:
- never refers on evidence from a single setting;
- shows where and how the informants disagree;
- chooses the next question, **and which informant to ask**, that would most reduce decision uncertainty.

## Status (2026-11-01)

The engine was validated on two US national cohorts (ECLS-K:2011, n = 18,174; ECLS-K 1998–99, n = 21,409) under pre-registered, SHA-256-frozen plans (`outputs/frozen/`).

| Claim | Status |
|---|---|
| Never refers from one setting; single-setting rule-outs are safe | supported in both cohorts |
| Choosing whom to ask matches or beats the better fixed informant order (which differs between cohorts) | supported in both cohorts |
| The teacher-minus-parent component recovers the relative-age effect | supported (one 2011 test failed; its pre-registered replication passed) |
| The consistency flag is calibrated in every subgroup | supported |
| The flag predicts later decision changes | not supported, so removed from the claims |

Ratings (novelty / Q1 / patent): **4.5 / 4 / 4 (US)**. See `CONCORD_research_proposal.md` §17–§18.

## Repository map

| Path | Contents |
|---|---|
| `CONCORD_research_proposal.md` | Design, every frozen plan (v1–v3.1), results, deviations log, ratings |
| `RUNBOOK.md` | How to download the data and rerun every stage |
| `concord/` | Python pipeline: extraction, the v1/v2 engines, gates, export, app build, figures |
| `app/` | The product. `app/dist/concord.html` is a single offline file of 287 KB. See `app/README.md` |
| `drafts/` | Provisional patent specification, Q1 manuscript draft, figures (`drafts/figures/`) |
| `outputs/` | Frozen plans with hashes, gate results, fitted models, compiled report |
| `examples/` | Example cases built from training percentiles (not real children) |

## Quick start

To try the product, open `app/dist/concord.html` in any modern browser. It works offline.

To check the JavaScript engine against the Python reference:
```bash
node app/tests/run-parity.js
```

To reproduce the analysis, follow `RUNBOOK.md`. It needs Python 3.11 with numpy, scipy, pandas and pyarrow, plus the free NCES public-use files (not stored here).

## Data

The analysis uses only de-identified NCES public-use files, freely downloadable from https://nces.ed.gov/ecls/dataproducts.asp. The microdata are not redistributed here; `data/` is git-ignored.

## Still to do (owner)

1. A professional prior-art search, then a provisional patent filing using `drafts/provisional_patent_concord.md`.
2. An embargoed OSF registration of the frozen plans.
3. Complete the authors, funding and ethics wording in `drafts/manuscript_concord.md`; submit only after the patent is filed.
