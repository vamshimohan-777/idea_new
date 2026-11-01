# Concord app

> **Confidential prototype.** Do not distribute before the provisional patent application is filed.

Concord takes a child's parent, teacher and device-task scale scores and turns them into:
- one **reconciled profile** of what both settings agree on;
- a **referral decision** that is never made from a single setting;
- a **consistency flag**, with where and how the informants disagree;
- the **next question, and the informant to ask**, that would most reduce decision uncertainty.

It runs entirely in the browser. Nothing is uploaded.

## Running it

| You want to… | Use |
|---|---|
| Use it anywhere, offline | `dist/concord.html`, a single 295 KB file. Double-click it, or send it as an attachment. |
| Develop it | `index.html` with `styles.css`, `concord-engine.js`, `engine-data.js` and `app.js` |
| Check the engine | `node tests/run-parity.js` and `node tests/run-parity-v4.js`, or open `tests/parity.html` / `dist/concord-selftest.html` (old gate only) |

To preview it in the Claude desktop Browser pane, start the `concord-app` configuration in `.claude/launch.json`. It serves `app/` on `http://localhost:8765`.

## Screens

- **Assess.** Enter the scale scores you have. Leave out the ones you don't, and Concord estimates them from the other informants. Results update live: decision banner, the decision under the other reference cohort, reconciled profile, consistency, next best question, and FHIR or PDF export.
- **Guided session.** Concord asks one scale at a time, choosing *whom* to ask, and stops when the decision is confident. "Replay the current case" compares Concord with fixed parent-first and teacher-first orders.
- **Request input.** Privacy-preserving exchange. You create a request code; the parent or teacher opens Concord on their own device, enters only their scale scores, and returns a reply code. No names, no item answers, no server.
- **About & validation.** Validation numbers for the selected reference engine, the claims table and the limitations.

## Reference engines

| Engine | Population | Informants |
|---|---|---|
| Kindergarten (ECLS-K:2011 reference) | 18,174 children, spring kindergarten | parent (5 scales), teacher (7), device tasks (card sort, numbers reversed) |
| Kindergarten, ratings only (ECLS-K 1998–99 reference) | 21,409 children | parent (5), teacher (5) |

Both engines were fitted on NCES public-use data under internally hashed plans; see `CONCORD_research_proposal.md` §13–§19. The two engines often disagree on the same scores, so the app shows both.

## Decisions

The app shows gate v4 (`concord/engine_v4.py`). It passed its frozen tests against a later teacher's rating, but not against a diagnosis, and its subgroup and engine-agreement tests failed. See `REFINEMENT_v4.md`. Guided sessions ask the better informant for each reference cohort first, as the real-data result on contacts implies.

| State | Meaning |
|---|---|
| Refer for evaluation | P ≥ 0.80 and both settings at or above their 75th percentile |
| No referral indicated for now | P ≤ 0.02, no setting at or above its 90th percentile, at least two human-rated attention or behaviour scales |
| Settings disagree: clinician review | One setting shows concern that the other does not |
| Collect more before deciding | Evidence is open and more can be asked |
| Undetermined: use clinical judgement | Everything has been asked and the evidence stays open |

## Intended use and limits

- **Intended use:** decision support for referring kindergarten-age children to a full evaluation. It is **not a diagnostic device**.
- **Instruments:** scale scores must come from properly licensed instruments. Concord does not reproduce copyrighted items. Inputs are on the ECLS-K scales, which clinics do not normally have, and no crosswalk from Vanderbilt, SNAP-IV or Conners has been validated. So this is a demonstrator, not a clinical tool.
- **Validation scope:** US kindergarten reference cohorts only.
- **Device tasks:** scores in the 2011 engine are raw (not age-normed).

## Rebuilding

From the repository root:

```bash
py -3.11 -I concord/pipeline.py export-app
```
Re-exports `engine-data.js` and the parity vectors from `outputs/v3`.

```bash
node app/tests/run-parity.js
```
Must print `PARITY PASS`.

```bash
py -3.11 -I concord/pipeline.py build-app
```
Rebuilds `dist/concord.html` and `dist/SHA256SUMS.txt`.
