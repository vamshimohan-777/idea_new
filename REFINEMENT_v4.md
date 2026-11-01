# Concord v4 refinement: audit report

> **Confidential**, like the rest of this repository. Branch `refine/v4-honest-audit`, 2026-11-01.
> The audit sections reproduce with `python -I concord/pipeline.py audit-v4` from committed files. The real-data results reproduce with `gates-v4` and `posthoc-v4` after downloading the NCES files per [RUNBOOK.md](RUNBOOK.md).

## Bottom line

**Read this first: the reconciled index does not beat simply averaging the parent and teacher scores.** In the frozen head-to-head test it lost on 3 of 4 outcomes in both directions, and it lost to logistic regression on all 4. The value left in Concord is in the evidence gate, the handling of disagreement and missing reports, and how well it transfers, not in a better score.

The repository's claims were stronger than its evidence, and the audit found a safety defect in the shipped decision rule.

- **The defect.** The "two-setting" gate checks that two forms were filled in, not that two settings show concern. Given a teacher report at the 99th percentile on every scale and a parent report at the 16th, the shipped 1998 engine outputs a rule-out. Given a teacher at the 16th and a parent at the 98th, it outputs a referral. These are constructed inputs; how many real children fall in such patterns is what gate V2 measures.
- **The fix.** A new gate (v4) is built, tested and in the app. Those patterns now go to clinician review.
- **The real-data test.** The new gate passed its two frozen tests in both national cohorts: the children it moved had the outcomes the rule predicts. It is still not ready for clinical use. Fairness and engine-agreement tests failed, and most later-high children get no referral.

## Real-data results (both ECLS-K cohorts)

The plan was frozen and pushed before the run. The evaluation set is the calibration and test children with complete spring-kindergarten reports: 4,672 (2011) and 6,745 (1998). Intervals resample schools. Results are in [outputs/v4/](outputs/v4/).

The **anchor** is whether a later teacher, in spring of first grade, rates the child in that teacher's own top decile. It is an outcome the decision did not use, but it is a rating and not a diagnosis.

| Gate | Question | ECLS-K:2011 | ECLS-K 1998–99 | Claim |
|---|---|---|---|---|
| **V1** | Are parent-only rule-outs lower-risk for the later-teacher anchor? | **Pass**: risk ratio 0.36 (0.26–0.47) | **Pass**: 0.64 (0.55–0.72) | supported, with the caveat below |
| **V2** | Does the new gate move the right children? | **Pass**: moved from rule-out, 3.2× (1.7–5.0); moved from refer, 0.57× (0.27–0.96) | **Pass**: 9.9× (6.5–14.6); 0.36× (0.11–0.66) | supported |
| **V3** | Adopt the adaptive controller? | **Fail**: −0.73 scales (SE 0.05), +1.28 contacts | **Fail**: −0.06 scales (SE 0.01), +0.66 contacts | not adopted |
| **V4** | Do the two engines agree? | **Fail**: 63% same decision | **Fail**: 64% same decision | not supported |
| **V5** | Relative age, school-clustered, corrected for two looks | **Fail**: best p = 0.0081 | **Pass**: best p = 8 × 10⁻⁵ | 1998 only |
| **V6** | Comparable decisions across subgroups? | **Fail**: refer ratio 10.3; anchor in rule-outs 1.9–18.8% | **Fail**: refer ratio 5.7; anchor in rule-outs 0.8–8.2% | not supported |

### Where later-high children end up (post hoc, descriptive)

This table was added after seeing the gates, because a risk ratio does not show how many children are affected. It is not a gate.

| Decision (full data) | 2011: share of children | 2011: anchor rate | 2011: share of all later-high children | 1998: share of children | 1998: anchor rate | 1998: share of all later-high children |
|---|---|---|---|---|---|---|
| Refer | 1.1% | 58% | 3.8% | 1.7% | 54% | 8.9% |
| Review | 10.5% | 31% | 24.4% | 9.9% | 22% | 24.5% |
| Undetermined | 30.0% | 22% | 50.0% | 30.6% | 12% | 41.8% |
| No referral (rule-out) | 58.3% | 4.6% | 21.8% | 57.8% | 3.6% | 24.8% |
| All children | 100% | 12.6% | 100% | 100% | 8.6% | 100% |

**What this means:**
- **The new gate is better than the old one on this anchor.** The share of later-high children ruled out falls from 27.9% to 21.8% (2011) and from 31.5% to 24.8% (1998). Precision of a referral rises from 46% to 58% and from 44% to 54%.
- **It costs referrals and clinician time.** Referrals fall by about half in 2011 (2.1% to 1.1%) and a quarter in 1998 (2.2% to 1.7%). About 10% of all children go to review, more than the 2–4% who were moved out of an old refer or rule-out decision, because most come from the old undecided group.
- **"Lower risk" is not "safe".** V1 passes, but **1998 parent-only rule-outs still contain 35.5% (30.5–40.0) of later-high children**, for 54.5% of all children. In 2011 it is 7.6%, for 19.8% of children. In 1998 the V1 upper limit (0.72) only just clears the 0.75 criterion. A parent-only rule-out should not close a case on the 1998 reference.
- **Half the signal stays unresolved.** The undetermined group holds 42–50% of later-high children, and only 4–9% get an outright referral.
- **Medication points the same way, thinly.** In 2011 the rate of later ADHD medication is 0.4% among rule-outs, 5.6% in review, and 37% among referrals against 2.0% overall, but the referral cell is very small. The 1998 medication outcome has too few cases to add much.

**Limits of the V2 pass:**
- The anchor is a teacher rating, so it may favour decisions that follow the teacher, above all in the refer arm.
- Moved groups are small: 139 and 116 from rule-out, 44 and 34 from refer, and fewer have an anchor. The 2011 refer arm's upper limit is 0.96.
- About 19–26% of children have no anchor.
- Teacher IDs are suppressed in the 2011 file, so same-teacher pairs could be removed only in 1998.
- These cohorts were used in earlier work, so this is not an independent test.

**Subgroups (V6).** The sharpest gap is 2011 Black boys: 15 of 80 ruled-out children with an anchor were later rated high (18.8%, interval 10.8–26.8), against 1.9% for Hispanic girls. Black boys also have the lowest rule-out rate in both cohorts (40% and 38%) and a large positive teacher-minus-parent mean (+0.49 and +0.58 on the raw difference). Part of the spread reflects different anchor rates between groups. Because the anchor is itself a teacher rating, these data **cannot separate a real difference in need from rater bias**. Complete-case loss also differs by group (2011: 52% of Black children kept, 72% of White children).

**Engines (V4).** On real children the two engines reach the same decision 63–64% of the time, and only 5–6% of children referred by either are referred by both. So the choice of reference cohort drives the answer.

**Relative age (V5).** School clustering barely changed the standard errors. The failure in 2011 comes from correcting for two looks, not from clustering.

**Adaptive controller (V3).** It is not adopted, because in both cohorts it needs more than the allowed 0.5 extra contacts. On this anchor it did not rule out more later-high children, unlike the model-world warning in section 7: the anchor rate in rule-outs was 0.2 and 0.05 points lower. In 2011 the saving is real (10% of scales). If going back to an informant costs almost nothing, as with electronic forms, it deserves a fresh, separately frozen test. The static joint order also falls outside the contact limit, saving 2.2% and 0.9% of scales under this gate for 2.15 and 0.71 more contacts. So the app now asks one informant first by default.

**Descriptive (V7, V8).** Weighting barely changes decision shares. Loadings refitted by sex and race are close to the pooled fit, except teacher or parent style loadings for Black children (differences up to 0.25 and 0.19). Constraining 1998 style loadings to be non-negative sets two to zero, with SRMR improving from 0.096 to 0.056 and CFI nearly unchanged (0.955 vs 0.958). That is a sensible candidate for the next model version.

**One deviation.** Preflight found that the 2011 file suppresses teacher IDs as `-2`, which the frozen code would have read as the same teacher. I fixed and pushed this before any v4 outcome was computed (proposal §19.5).

## Disagreement and the simple gate (v8)

Plan frozen and pushed first, in the same cross-cohort setting as v7.

| Gate | 2011 → 1998 | 1998 → 2011 |
|---|---|---|
| **Z1**, disagreement adds signal (AUC gain on 3 of 4 outcomes) | **Pass**, but tiny: +0.001 to +0.008 | **Pass**, but tiny: +0.003 to +0.006 |
| **Z2**, gate moves the right children on a simple score | **Fail**: rule-out arm 0 of 4 (only 4–7 children moved); refer arm 1 of 4 | **Fail**: rule-out arm 0 of 4 (5–9 moved); refer arm 1 of 4 |
| **Z3**, simple gate not worse than the model gate on rule-outs | **Pass**: worse on 0 of 4 | **Pass**: worse on 0 of 4 |

- **Disagreement is real but too small to matter.** It adds at most 0.008 AUC, and adding the gap only reweights "and" and "or" rules that are already published. It does not earn a novelty claim.
- **A simple score with an evidence rule beats the model gate on coverage.** It refers about four times as many children (4.1–4.4% against 1.0–1.3%), and its referrals hold 13–27% of later-high children against 3–9%. Its rule-outs hold the same or fewer later-high children in 7 of 8 comparisons. It usually gives up some referral precision (for example 57–61% against 71–83% on the parent outcome).
- **The evidence rule itself adds little.** Its main practical effect is to label disagreement for review. On the simple score it failed its frozen test, and almost no low-average child has a high setting.
- **Decision.** The simple average with tiers and a review label is the better default. The app still ships the older engines, so that change is not done.

## Head-to-head against simple rules (v7): all gates failed

Plan frozen and pushed first. Every score was built on one cohort and tested on the other. A win or loss is a paired, school-clustered difference beyond 2 × SE. Bold marks a simple average that beat Concord by that margin.

| Gate | 2011 → 1998 | 1998 → 2011 |
|---|---|---|
| **Y1**, beats the simple average on at least 3 of 4 outcomes | **Fail**: 0 wins, 3 losses | **Fail**: 0 wins, 3 losses |
| **Y2**, loses to logistic regression on at most 1 of 4 | **Fail**: 4 losses | **Fail**: 4 losses |
| **Y3**, finds more later-high children than simple rules | **Fail**: 0 wins each | **Fail**: at most 1 win |

| Outcome (AUC) | Concord | Simple average | Teacher only | Parent only | Logistic regression |
|---|---|---|---|---|---|
| Teacher, 2011 → 1998 | 0.749 | **0.804** | 0.832 | 0.659 | 0.841 |
| Teacher, 1998 → 2011 | 0.755 | **0.820** | 0.858 | 0.662 | 0.861 |
| Parent, 2011 → 1998 | 0.834 | 0.830 | 0.699 | 0.846 | 0.855 |
| Parent, 1998 → 2011 | 0.872 | 0.867 | 0.728 | 0.884 | 0.896 |
| Academic, 2011 → 1998 | 0.715 | **0.738** | 0.726 | 0.658 | 0.818 |
| Academic, 1998 → 2011 | 0.704 | **0.720** | 0.726 | 0.635 | 0.802 |
| Grade 5 teacher, 2011 → 1998 | 0.721 | **0.784** | 0.787 | 0.674 | 0.799 |
| Grade 5 teacher, 1998 → 2011 | 0.722 | **0.779** | 0.795 | 0.666 | 0.812 |

- **Concord leans too far toward the parent.** It beats parent-only clearly (3 of 4 outcomes), but it trails teacher-only on teacher-based outcomes, and the plain average trails neither by as much.
- **Fairness to Concord:** three of the four outcomes are not parent ratings, and two are teacher ratings, which favours scores that weight the teacher. On later parent ratings it ties the average. The logistic baseline learned each outcome directly, which Concord does not try to do, and its academic edge may reflect weighting toward school-related scales.
- **The gate's referrals are no better than the average's.** At the same number of children referred, precision is about the same or lower on most outcomes (for example 53% against 72%, and 35% against 42%, on teacher outcomes). This comparison is descriptive.
- **What this means.** Under the honest-branch rule, the simple average should be the primary score. A latent model is not earning its complexity as a predictor. The cross-cohort result below still stands, but it shows that decisions transfer, not that they are better.

## Open-data validation (v5 and v6)

Only open data can be used. A search found no open independent cohort: ECLS-K:2024 is not on the NCES data products page. So v5 tested outcomes not from a teacher, and v6 tested across the two cohorts. Both plans were frozen and pushed before their outcomes were computed.

### Cross-cohort validation (v6): all gates passed

The model uses the ten shared scales with non-negative style loadings. It was trained on one cohort, including its raw-score reference, and applied unchanged to the other, about 12 years apart.

| Gate | Trained on 2011, tested on 1998 | Trained on 1998, tested on 2011 |
|---|---|---|
| **X1**, rule-out risk ratio | **Pass**: parent 0.21, teacher 0.32, academic 0.42, grade 5 teacher 0.45 | **Pass**: parent 0.16, teacher 0.33, academic 0.49, grade 5 teacher 0.45 |
| **X2**, referral precision | **Pass**: parent 71% (base 10%), teacher 51% (base 9%) | **Pass**: parent 83% (base 8%), teacher 53% (base 13%) |
| **X3**, share at "high" (nominal 10%) | **Pass**: parent 11.2%, teacher 10.1% | **Pass**: parent 8.3%, teacher 10.5% |
| **X4**, same decision as a model trained on the target | **Pass**: 95.5% | **Pass**: 95.7% |

All intervals in X1 and X2 clear their criteria. This shows the model transfers. It does not show it beats simpler scores, which v7 tested and it did not.

- **The engine split is mostly a modelling problem.** The shipped engines agreed 63–64% of the time. On shared scales with non-negative style loadings, models trained on separate cohorts agree about 96% of the time. The app still ships the two older engines, so this is not yet in the product.
- **Limits.** This is the same study design, instruments and country, and these children are not new to the project. X4 was not blind, because W4 had already shown about 97% with a similar construction. There is still no clinical diagnosis.
- **What stays weak.** Only 1.0–1.3% of children are referred outright, and 39–42% are undetermined. Rule-outs still hold 8–25% of later-high children, depending on the outcome. Referral rates still differ widely by subgroup (8- to 15-fold between Black boys and White girls).

### Outcomes not from a teacher (v5): mixed

| Gate | 2011 | 1998 | Verdict |
|---|---|---|---|
| **W1**, rule-outs lower risk: parent / academic / grade 5 teacher | **Pass**: 0.31 / 0.40 / 0.50 | **Pass**: 0.26 / 0.51 / 0.55 | Supported, including four years on |
| Later disability, secondary and broad | 0.72 (limit above 0.75) | 0.88 | Weak: not specific to attention or behaviour |
| **W2**, gate moves the right children | **Fail**: academic fails both arms | **Fail**: refer arm fails on both | Not supported beyond the teacher anchor |
| **W3**, subgroup gap in rule-outs | **Fail**: parent 9.4 points, academic 6.1 | **Fail**: parent 5.7, academic 6.1 | Not supported |
| **W4**, one pooled reference | **Fail overall**; transport passes at 97% | | Mixed |

- **Refer-to-review was overstated in v4.** Those children look low on the anchor from the setting that was low, and high on the other. In 1998, 70% of them are later parent-high, against 65% of those still referred. Sending them to review is justified because the disagreement persists, not because they are lower need.
- **Rater bias alone does not explain the subgroup gap.** The 2011 gap among rule-outs narrows from 16.9 points on the teacher anchor to 9.4 (parent) and 6.1 (academic), but does not close. For 2011 Black boys, 18.8% on the teacher anchor becomes 10.1% and 6.8%, on small counts (7 of 69, 6 of 88). Academic scores also reflect schooling and family resources, so this does not establish a cause.

## What was tested, and how far to trust it

| Evidence type | Meaning | Used for |
|---|---|---|
| **Direct** | Arithmetic or inspection of committed gate results and code | Sections 1, 3, 4, 5 |
| **Engine behaviour** | The shipped parameters given a chosen input. This is what the product would really output | Sections 1, 2 |
| **Model world** | Synthetic children drawn from the fitted model. It shows how the engine behaves if its model is right, so it is optimistic and is **not evidence about real children**. Where the real-data results above differ, they win | Sections 2, 6, 7 |

As a check on the model world, it reproduces the real test-set query counts under the old gate: 5.66 vs 5.74 (2011) and 5.04 vs 4.86 (1998). That one metric matching does not validate the rest.

## Audit findings (before the real-data run)

### 1. The gate did not implement what it claimed (engine behaviour)

"z" is the score on each informant's scales, where higher means more problems. All parent and teacher rating scales are set to the value shown.

| Teacher | Parent | 1998 engine, old gate | 2011 engine, old gate | New gate, both engines |
|---|---|---|---|---|
| 99th percentile (z = 2.33) | 16th (z = −1) | **rule out**, P = 0.000 | collect more, P = 0.32 | review |
| 16th (z = −1) | 98th (z = 2) | **refer**, P = 0.94 | **rule out**, P = 0.003 | review |
| 16th (z = −1) | 99th (z = 2.33) | **refer**, P = 0.99 | **rule out**, P = 0.005 | review |
| 50th (z = 0) | 98th (z = 2) | **refer**, P = 0.98 | collect more, P = 0.04 | review |
| 98th (z = 2) | 98th (z = 2) | refer, P = 0.999 | collect more, P = 0.61 | refer (1998); collect more (2011) |

DSM-5 criterion C asks for symptoms in two settings. The old gate could refer on a below-average report from one of them, which is the situation the product says it prevents. These inputs are deliberately extreme, to show what the rule permits. In the model world about 7–8% of children land in the new review state.

### 2. The two engines do not agree with each other (engine behaviour, model world)

The app offers both engines as interchangeable references. The table row above with the same scores and opposite decisions shows they are not.

| Model-world children, shared rating scales only | From the 2011 model | From the 1998 model |
|---|---|---|
| Correlation of the two referral probabilities | 0.55 | 0.54 |
| Same decision (old gate) | 66% | 66% |
| Referred by both, as a share of referred by either | 7% | 4% |

The cause shows up directly. The design says neither informant may define the consensus, yet each engine leans heavily on one of them:

| Share of decision-variable variance explained | 2011 engine | 1998 engine |
|---|---|---|
| Teacher alone | **70%** (36% with primary scales only) | 30% |
| Parent alone | 20% | **64%** |

Two of the 1998 parent "style" loadings are also negative (learning −0.24, social −0.28), so that factor is not the "rates everything higher" style factor the drafts describe.

The app now shows the other engine's decision next to the result, so this is visible for each child.

### 3. "Choosing whom to ask" is a much smaller effect than the headline (direct)

| | 2011 | 1998 |
|---|---|---|
| Saving against the **worse** fixed order (the headline) | 32% | 25% |
| Saving against the **better** fixed order | **4.0%** | **1.2%** |
| Informant contacts if the whole order is used | 9 (`TTTTPDPTDPTTPP`) | 4 (`PPPPTPTTTT`) |

- **The order is not per-child.** `query_order` never sees a child's answers, so Concord's "choice" is one fixed list per cohort and availability pattern. The proposal says this in §4.6; the abstract, patent summary and app implied otherwise.
- **"Cannot be known in advance" was wrong.** Concord learns its order from the training data, and the same data reveal which informant to ask first. The 25–32% figure compares against an arm nobody would choose.
- **The reversal between cohorts is partly about instruments.** The 2011 cohort has two extra teacher scales and device tasks. With primary scales only, the teacher's share drops from 70% to 36%. The flip weakens but survives (36% vs 20% in 2011, 30% vs 64% in 1998), so it is not purely an instrument artefact. Masking scales does not refit the model, so this is indicative.
- **Contacts were not counted.** Going back to a teacher is not free. In the model world, the joint order saves 0.13 scales in 2011 against teacher-first but costs 2.1 more contacts. Asking one informant fully and then the other is probably the better default in practice. V3 tests this on real data.

### 4. Three "supported" safety and fairness claims are weaker than stated (direct)

- **"Safe" means agreeing with itself.** G2 and G4 score the model against its own decision on more of the same data. No independent outcome is involved. Always ruling out would already score 94% agreement in both cohorts, because 94% of children are not referred. The exact 95% interval on unsafe rule-outs is 0.02–4.0% (1 of 136) and 0–1.8% (0 of 200).
- **"Calibrated" is close to automatic.** Mondrian conformal equalises flag rates per group by design. In simulation, a statistic of pure noise passes the same G5b test 76% (2011) and 68% (1998) of the time, using the real group and calibration sizes. So G5b checks the implementation, and "equitable" (§17.4) was not earned. Equalising the flag can also hide real differences between groups in how much teachers and parents disagree. V6 reports them directly.
- **"Never refers from one setting" is hard-coded.** It is a rule the code enforces, so it cannot fail. It should not be listed alongside empirical results.

### 5. Statistics and process (direct)

- **Relative age.** With two looks per cohort, the corrected threshold is p < 0.005. The 1998 result survives (6 × 10⁻⁵). The 2011 result does not (best p = 0.0085), and its consensus slope (+0.044) is eight times its teacher-minus-parent slope (+0.0055). The rule that counted it as "supported" was written after the failure was seen.
- **School clustering.** Standard errors treat classmates as independent. The 2011 file layout lists school IDs (`S2_ID`), and the 1998 file is expected to, but they were never extracted. V5 reruns this with schools resampled.
- **Later ADHD medication.** AUC 0.78 vs 0.75 has overlapping intervals, no paired test and 72 cases. In 1998 the ordering reverses (Concord 0.68, teacher 0.76, 27 cases). The patent's "predicted better than either informant" is not supported.
- **"Pre-registered."** Nothing has been registered. The freezes are self-hosted hashes made within 97 minutes on one day, and v3.1 came 4.5 minutes after v3. The git history does not attest them. An OSF filing now would be retrospective and must say so. The drafts now say "time-stamped internal plans".
- **Model fit.** 1998 is outside common cutoffs (RMSEA 0.086, SRMR 0.096), and 2011 is marginal (CFI 0.939, RMSEA 0.082).
- **Complete cases and weights.** 36% of 2011 children and 21% of 1998 children are dropped, and sampling weights are unused, so "nationally representative" does not carry over to these estimates. V7 describes the effect.

### 6. Most children get no useful answer, and many get one too fast

- **A single question could end the assessment (direct, up to rank ties).** Under the old gate, one answer below about z = −0.41 on the first 2011 scale ended the session. That is about **34%** of children (2011) and **20%** (1998), on one informant's single scale. The new gate needs at least two rated attention or behaviour scales.
- **Exhausted and undecided (direct).** With every scale answered, 36% (2011) and 38% (1998) of test children still had no confident decision. The old app called this "collect more" with nothing left to collect. The new state says so plainly.
- **Referral sensitivity (model world).** Of children truly above the threshold, the old gate confidently refers 24% (2011) and 18% (1998), and rules out 6% and 5%. Precision is high (87–90%) but most high-need children are not referred outright.

### 7. The new controller is not a clear win (model world)

I built a controller whose next question depends on the answers, which the proposal left as future work (§4.6). All arms use the new gate. Numbers are means over 20,000 synthetic children per engine.

| | 2011 static | 2011 teacher-first | 2011 adaptive, switch cost 2 | 1998 static | 1998 parent-first | 1998 adaptive, switch cost 2 |
|---|---|---|---|---|---|---|
| Scales asked | 6.76 | 6.89 | **6.16** | 5.20 | 5.24 | 5.17 |
| Informant contacts | 3.79 | **1.68** | 2.92 | 2.17 | **1.42** | 2.13 |
| Truly high children ruled out | 3.4% | **3.2%** | 5.8% | 4.8% | 4.8% | 5.0% |
| Referral precision | 91% | 91% | 88% | 88% | 88% | 84% |

In 2011 it saves 0.73 scales (SE 0.02), but it gets there by stopping earlier: more truly high children are ruled out and contacts rise. In 1998 the saving is 0.08 scales, which is negligible. So it is **not shipped**. It stays in `engine_v4.py`, and V3 decides on real data.

The new gate has costs of its own. In the model world it asks about one more scale in 2011 (6.76 vs 5.66) and 0.16 more in 1998. Referral sensitivity falls from 24% to 17% (2011) and from 18% to 16.5% (1998), while truly high children ruled out falls from 6.2% to 3.4% and from 5.4% to 4.8%. About 7–8% of children go to review. Whether that trade is right is a clinical judgement, and V2 supplies the evidence for it.

## What changed on this branch

| Area | Change |
|---|---|
| [concord/engine_v4.py](concord/engine_v4.py) | New gate with `review` and `indeterminate` states, setting composites, adaptive controller. v2 parameters reused and unchanged |
| [concord/audit_v4.py](concord/audit_v4.py) | This audit, with no microdata needed |
| [concord/gates_v4.py](concord/gates_v4.py), [concord/posthoc_v4.py](concord/posthoc_v4.py) | Frozen real-data gates V1–V8 with school-clustered inference, and the labelled post-hoc breakdown |
| [concord/gates_v5.py](concord/gates_v5.py), [concord/gates_v6.py](concord/gates_v6.py) | Frozen gates on outcomes not from a teacher, and cross-cohort validation |
| [app/](app/) | Shows the new gate, a second-engine check, informant contacts in the replay, and honest claims. "Rule out" became "No referral indicated for now". The old `decision` field stays for parity |
| [tests/test_v4.py](tests/test_v4.py), [app/tests/run-parity-v4.js](app/tests/run-parity-v4.js) | Gate rules, frozen-simulator equivalence, end-to-end gates on a synthetic frame, document numbers, frozen hashes, JS/Python parity |
| [drafts/](drafts/) | Manuscript and patent corrected to match this report |
| [CONCORD_research_proposal.md](CONCORD_research_proposal.md) §19 | The v4 plan, frozen as `outputs/frozen/plan_freeze_v4.json` before any v4 analysis of real data |
| `extract.py`, `extract_1998.py` | Also pull school and teacher IDs and a weight. `engine_v2.fit_model_v2` gains an optional `style_lower`; its default keeps old behaviour |

Earlier frozen plans and results were not changed. Their hashes still verify.

## Ratings

The repository's 4.5 / 4 / 4 (novelty / Q1 / patent) rested on the claims above. My judgement, which is an opinion and not a measurement:

| Level | Novelty | Q1 | Patent (US) |
|---|---|---|---|
| Now: honest benchmark paper drafted; instrument claims drafted but unbuilt and unsearched | 3 | 3.5 | 2.5–3 |
| Paper's next test registered externally, reviewed by a co-author with the clinical background, submitted to a fitting journal | 3 | About 4 | 2.5–3 |
| Instrument prototype measured, and a clean professional search | 3 | About 4 | Could exceed 4; depends on the search |

**All three above 4 is not reachable on this evidence.** v8 was the best open-data shot at novelty, and it did not get there: the disagreement signal is tiny and reweights published rules. Novelty stays at 3 unless a new method wins. Q1 clearly above 4 needs a clinical outcome. The patent could exceed 4 only with a built instrument and a clean professional search, and drafting claims does not change the rating by itself. A quick patent search found nothing blocking, which is not clearance.

The paper to pursue is [drafts/manuscript_v2_simple_vs_latent.md](drafts/manuscript_v2_simple_vs_latent.md). The patent direction is [drafts/patent_instrument_control_addendum.md](drafts/patent_instrument_control_addendum.md), and everything in it is prophetic.

- **Novelty.** The maths is a known factor model and the order is static. The defensible new parts are the per-child evidence gate and the product integration.
- **Patent.** The inventive-step effect shrinks to 1–4% against the realistic comparator, and contacts go up. The evidence gate is a candidate new claim, but an examiner may call it an obvious application of DSM logic. Counsel should judge this and should also review inventorship, because parts of these drafts were machine-generated.

## What should happen next, in order

1. **Switch the app to the simple average with tiers and a review label,** which v8 supports over the model gate.
2. **Finish the new paper:** authors, ethics wording, references marked [verify], and a co-author with clinical background. Benchmark missing-informant handling next, and register that plan externally before running it.
3. **Rerun v6 on ECLS-K:2024 when NCES releases it,** if it includes these scales. That would be the first truly new open cohort.
4. **Stop treating a single-setting rule-out as closing a case,** at least on the 1998 reference.
5. **Without open data, these stay out of reach:** a crosswalk from a clinical instrument and a clinical outcome. Until then this is a validated demonstrator and not a clinical tool.
6. **Take regulatory advice before any real use.** A tool that recommends referral for children may count as a medical device. Nothing in the repository addresses this.
7. **Give counsel v7, v8 and the instrument addendum before any filing.** Commission a professional search on the addendum's claims. Do not disclose publicly before that decision.
