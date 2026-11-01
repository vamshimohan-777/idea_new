# Concord

> **Confidential: private repository.** This repository contains patentable subject matter. Keep it **private**, and make no public disclosure (public repo, arXiv, poster, talk) until a provisional patent application is filed.

Concord is a cross-informant reconciliation engine and offline product for neurodevelopmental assessment. It reconciles a child's parent, teacher and device-task scale scores into one profile of what both settings agree on, and it:
- never refers on evidence from a single setting;
- shows where and how the informants disagree;
- chooses the next question, **and which informant to ask**, that would most reduce decision uncertainty.

## Status (2026-11-01, branch `refine/v4-honest-audit`)

The engine was evaluated on two US national cohorts (ECLS-K:2011, n = 18,174; ECLS-K 1998–99, n = 21,409) under internally time-stamped, SHA-256-frozen plans (`outputs/frozen/`). Nothing has been externally registered.

An audit corrected the earlier claims and found a defect in the old gate, which could rule out or refer on one setting's report alone. **Read [REFINEMENT_v4.md](REFINEMENT_v4.md) first.** **The reconciled index does not beat a simple average of the parent and teacher scores (v7).** A ten-scale version does transfer across cohorts, but subgroup fairness tests failed, no clinical diagnosis has been tested, and it is not ready for clinical use.

| Claim | Status |
|---|---|
| The reconciled index beats simple rules | **not supported** (v7: loses to the simple average on 3 of 4 outcomes, to logistic regression on all 4) |
| Size of parent-teacher disagreement adds signal | detectable but tiny (v8: AUC gain up to 0.008) |
| Simple average with tiers and a review label does as well as the model gate | supported on rule-outs, with about four times the referrals, usually at lower precision (v8) |
| Trained on one cohort, rule-outs and referrals hold up on the other | supported in both directions (v6: X1–X4) |
| Rule-outs are lower risk on parent, academic and grade 5 teacher outcomes | supported in both cohorts (W1) |
| The new gate moves the right children, on a later teacher's rating | supported in both cohorts (V2) |
| ...and on outcomes not from a teacher | not supported (W2) |
| Parent-only rule-outs are lower-risk on that rating | supported (V1), but 1998 rule-outs still hold 35.5% of later-high children, so not "safe" |
| Decisions are comparable across subgroups | not supported (V6, W3); gaps narrow but persist on outcomes not from a teacher |
| Decisions do not depend on the reference cohort | shipped engines no (V4: 63–64% same); ten-scale model yes (X4: about 96%), not yet in the app |
| An adaptive or joint question order is worth its extra contacts | not supported (V3); the default is now one informant first |
| The teacher-minus-parent component tracks relative age | 1998 yes; 2011 not after correcting for two looks (V5) |
| The flag rate is near 10% in every subgroup | true by construction; says nothing about equity |
| The flag predicts later decision changes | not supported |

The earlier ratings of 4.5 / 4 / 4 are withdrawn. The current judgement is 3 / 3.5 / 2.5–3. See `REFINEMENT_v4.md`.

## Repository map

| Path | Contents |
|---|---|
| `REFINEMENT_v4.md` | The audit: what holds, what does not, and what to do next |
| `CONCORD_research_proposal.md` | Design, every frozen plan (v1–v4), results, deviations log |
| `RUNBOOK.md` | How to download the data and rerun every stage |
| `concord/` | Python pipeline: extraction, the v1/v2/v4 engines, gates, audit, export, app build, figures |
| `tests/` | v4 tests: `python -m unittest discover -s tests` |
| `app/` | The product. `app/dist/concord.html` is a single offline file of 295 KB. See `app/README.md` |
| `drafts/` | The paper to pursue (`manuscript_v2_simple_vs_latent.md`), the earlier manuscript, patent drafts including the prophetic instrument addendum, figures |
| `outputs/` | Frozen plans with hashes, gate results, fitted models, compiled report |
| `examples/` | Example cases built from training percentiles (not real children) |

## Quick start

To try the product, open `app/dist/concord.html` in any modern browser. It works offline.

To check the JavaScript engine against the Python reference:
```bash
node app/tests/run-parity.js
```
```bash
node app/tests/run-parity-v4.js
```

To reproduce the audit, which needs no microdata:
```bash
python -I concord/pipeline.py audit-v4
```

To reproduce the analysis, including the v4 gates, follow `RUNBOOK.md`. It needs Python 3.11 with numpy, scipy, pandas and pyarrow, plus the free NCES public-use files (not stored here).

## Data

The analysis uses only de-identified NCES public-use files, freely downloadable from https://nces.ed.gov/ecls/dataproducts.asp. The microdata are not redistributed here; `data/` is git-ignored.

## Still to do (owner)

1. Switch the app to the simple average with tiers and a review label.
2. Rerun cross-cohort validation on ECLS-K:2024 when NCES releases it. A clinical outcome and a crosswalk from a clinical instrument need data that is not open.
3. Take regulatory advice before any real use.
4. A professional prior-art search and an inventorship review, then a provisional filing using `drafts/provisional_patent_concord.md`.
5. Any OSF filing of the existing plans must be labelled retrospective. Register the next plan before it runs.
6. Complete the authors, funding and ethics wording in `drafts/manuscript_v2_simple_vs_latent.md`; submit only after the patent decision.
