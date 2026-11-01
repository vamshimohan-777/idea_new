> **CONFIDENTIAL draft. Do not submit or post a preprint until the provisional patent application has been filed.**
> **Superseded by `manuscript_v2_simple_vs_latent.md`. Do not submit this framing.** The v7 benchmark (section 3.9) shows the reconciled index does not beat a simple average.
> **Draft.** Corrected after the audit in `REFINEMENT_v4.md`. Sections 3.1–3.6 report the old gate; sections 3.7 and 3.8 report the corrected gate on real data. The analysis plans were not externally registered.
> **Target:** *Journal of Biomedical Informatics* (Q1). Alternatives: *JAMIA*, *Artificial Intelligence in Medicine*, *IEEE JBHI*.
> References were checked against their DOIs and PubMed records on 2026-11-01.
> Figures are in `drafts/figures/`: Figure 1 = `patent_fig1_architecture.svg`, Figure 2 = `paper_fig2_queries.svg`, Figure 3 = `paper_fig3_relative_age.svg`, Figure 4 = `paper_fig4_flag_or.svg`.
> The working product, an offline single-file app, is `app/dist/concord.html`. It can serve as the software supplement.

# Concord: a cross-informant reconciliation engine for neurodevelopmental assessment, with cross-cohort validation in two US national cohorts

**Authors:** [to be completed]

## Abstract

**Objective.** Assessment of neurodevelopmental conditions depends on reports from parents and teachers.
- These reports agree weakly.
- Diagnostic criteria such as DSM-5 ADHD criterion C require evidence from more than one setting.
- Clinicians reconcile the reports informally.

We present Concord, a software product that reconciles reports across informants for each child. It gates decisions on evidence from two settings and orders questions across informants.

**Materials and methods.** Concord represents each informant's rating scales as restriction maps into shared constructs. The consensus is identified only from variance shared across informants, and each informant has a style factor. All per-child quantities are closed-form posteriors. Concord has four product components:
- **decision gate:** no referral unless two settings are observed;
- **certificate:** a Mondrian-conformal consistency flag;
- **localisation:** of disagreement between informants;
- **controller:** chooses the next item and the informant, by variance reduction per query.

We evaluated Concord on two de-identified public-use cohorts of US kindergartners: ECLS-K:2011 (n = 18,174) and ECLS-K 1998–99 (n = 21,409). The tests used time-stamped, hashed analysis plans and amendments, all reported.

**Results.**
- **Single-setting agreement.** With the teacher report withheld, 0.7% (2011; exact 95% CI 0.02–4.0) and 0.0% (1998; 0–1.8) of children whom the same model would refer on full data received a confident rule-out. Confident decisions agreed with the model's full-data decision in 99.8% and 100% of cases, against 94% for always ruling out. No independent outcome was used.
- **Question order.** A joint order across informants needed 5.74 and 4.86 queries on average, against 5.98 (teacher-first, 2011) and 4.92 (parent-first, 1998) for the better one-informant-first order: 4.0% and 1.2% fewer, with 95% CIs below zero. The order is fixed per cohort, does not depend on a child's answers, and returns to informants more often.
- **Decision rule behaviour.** The old gate required two forms, not concern in two settings. On constructed inputs it ruled out a child at the teacher's 99th percentile and referred one at the teacher's 16th. The two fitted engines reached the same decision for 66% of model-simulated children. A corrected gate requiring concern in both settings was then tested against a later teacher's rating. Children it moved out of the old rule-out group had 3.2 and 9.9 times the later-high rate of those kept, and children moved out of the old referral group had 0.57 and 0.36 times the rate of those kept (school-clustered CIs excluding 1). Rule-outs still contained 22–25% of later-high children, referral rates differed up to 10-fold across sex × race groups, and the engines agreed for 63–64% of real children.
- **Cross-cohort validation.** A ten-scale model trained on one cohort and applied unchanged to the other gave rule-out risk ratios of 0.16–0.49 on later parent, teacher, academic and grade 5 teacher outcomes, with referral precision of 51–83%, and it matched a model trained on the target cohort for about 96% of children. Effects of the gate on outcomes not from a teacher were inconsistent.
- **Benchmark.** Across cohorts the reconciled index did not beat a simple average of parent and teacher scores: it lost on 3 of 4 outcomes in both directions, and lost to logistic regression on all 4.
- **Relative age.** The teacher-minus-parent component increased with a child's relative youth in 1998 (+0.016 SD per month, p = 6 × 10⁻⁵). In 2011 one planned test failed (p = 0.14) and its replication gave +0.012 SD per month (p = 0.009), which does not survive correction for two looks. Standard errors ignore school clustering.
- **Consistency flag.** Flag rates matched the nominal level in every subgroup, as the conformal construction guarantees. The flag predicted decision instability in 1998 (OR 1.92 and 1.77) but not in 2011 (OR 1.08 and 1.13).

**Conclusion.** Per-child reconciliation is feasible offline, but a model-based consensus alone should not drive referral: it can override one setting's report, and it depends on the reference cohort. Gains from ordering questions across informants were small. A decision rule requiring concern in both settings improved on a two-form rule against a later teacher's rating. A ten-scale version transferred across cohorts born about 12 years apart, but it did not outperform a simple average. Persistent subgroup differences and the lack of a clinical outcome preclude any claim of safety.

**Keywords:** informant discrepancy; ADHD; adaptive assessment; clinical decision support; conformal prediction; cellular sheaf; neurodevelopmental disorders.

---

## 1. Introduction

**Disagreement is the norm.** Parent and teacher reports about the same child correlate weakly, around r = 0.2–0.3 for many behaviour problems [3]. Disagreement carries meaning about context as well as error [4,5].

**The rules require several settings.**
- Diagnostic criteria build this requirement in: ADHD requires several symptoms in two or more settings [1], and autism requires deficits across multiple contexts [1].
- Clinical guidelines require information from both parents and teachers [2].

**Tools do not reconcile.** Rating instruments are still scored one informant at a time, and reconciliation is left to the clinician.

**Existing approaches each cover part of the problem.**
- *Informant combination rules:* "and" and "or" rules for parent and teacher ratings are studied in the literature [add citation, verify: PMC7864845]; they are not per-child probabilistic reconciliation.
- *Psychometric models* (multitrait–multimethod and trifactor models [6,7]) explain agreement at the population level, but they are not per-child decision tools.
- *Adaptive assessment systems* choose the next question for a single respondent [15,18].
- *Machine-learning classifiers* combine parent and teacher questionnaires as features [17].

**What is missing.** No system:
- (i) certifies, per child, whether the informants' reports are mutually consistent and localises where they disagree;
- (ii) refuses to refer on evidence from a single setting while remaining useful; or
- (iii) decides *which informant* to ask next.

The last of these matters in practice. The order in which informants are best queried depends on the population, the instruments and the informants' rating styles, so a fixed order chosen in advance can be inefficient.

**Our contributions.** We describe Concord and validate it on two independent national cohorts:
1. A per-child reconciliation model. The consensus is identified only from variance shared across informants, and the halo of each informant is absorbed by a style factor.
2. A cross-setting decision gate, a demonstration that its first form was inadequate, and a corrected form.
3. A joint question order across informants, with an honest estimate of its gain against the better one-informant-first order.
4. A positive control for the teacher-specific relative-age effect [8,9,21,22], clear in one cohort and not robust in the other.
5. A consistency flag whose value for predicting decision changes is reported as dependent on the cohort.

All analyses followed internally time-stamped, hashed plans, which were not externally registered. Every amendment and every failed test is reported.

## 2. Materials and methods

### 2.1 Data

We used the public-use files of two nationally representative US kindergarten cohorts, both from the National Center for Education Statistics (NCES):
- **ECLS-K:2011** (n = 18,174; kindergarten 2010–11 to grade 5) [10];
- **ECLS-K 1998–99** (n = 21,409; kindergarten 1998–99 to grade 8) [11].

**Ethics.** The files are de-identified and freely downloadable. This was a secondary analysis with no human-subjects contact. [State the institutional exemption: e.g. research on publicly available anonymised data, ICMR 2017 guidelines, or 45 CFR 46.]

**Timing.** The primary analysis wave (w\*) was spring of kindergarten, the wave with the most children who had complete parent and teacher reports:
- ECLS-K:2011: 11,548 children;
- ECLS-K 1998–99: 16,987 children.

Replications used fall of kindergarten. Outcomes used spring of first grade and later waves.

**Splits.** Children were split at random into training (60%), calibration (20%) and test (20%) sets, with fixed seeds.

### 2.2 Measures

**Parent and teacher rating scales.** Both cohorts carry the ECLS adaptation of the Social Rating Scale.
- *Parent* (five scales): approaches to learning, self-control, social interaction, impulsive/overactive, sad/lonely.
- *Teacher* (five scales): approaches to learning, self-control, interpersonal skills, externalizing problems, internalizing problems.
- *Mapping to constructs:* attention (ATT), self-control (SC), social (SOC), externalizing (EXT), internalizing (INT).

**Additional ECLS-K:2011 measures.**
- Teacher-rated attentional focus and inhibitory control, from the Children's Behavior Questionnaire.
- Two directly administered executive-function tasks, used as a "device informant": the Dimensional Change Card Sort and Numbers Reversed.

**Preprocessing.** Scales were oriented so that higher means more difficulty, then normalised with the training-set mid-rank empirical CDF followed by the normal quantile.

**Outcomes.**
- *Relative age:* birth month relative to a 1 September school-entry cutoff, among first-time kindergartners born in the corresponding 12-month window. In ECLS-K:2011 the birth year is coarsened; it was resolved from age at kindergarten entry.
- *Later ADHD medication:* parent-reported ADHD prescription in spring of grade 1 (ECLS-K:2011), and "taking Ritalin" in spring of grade 5 (ECLS-K 1998–99). In both public files the ADHD diagnosis items are suppressed.

### 2.3 Reconciliation model

For scale j of informant s(j) on construct k(j):

x_j = λ_j θ_{k(j)} + γ_j g_{s(j)} + ε_j

- θ ~ N(0, Φ): correlated consensus constructs.
- g_s ~ N(0, 1): one style factor per informant, independent of θ.
- ε ~ N(0, Ψ): residuals. Two teacher scales of the same construct may have correlated residuals.

**Equal-weight constraint.** For each construct, the parent and teacher primary scales share one consensus loading λ_k. The consensus is therefore identified only from covariance across informants; each informant's halo goes into its style factor.

This model is a structured Gaussian Markov random field. Equivalently, it is the energy of a grounded cellular sheaf [13,14] whose restriction maps are the loadings. Its harmonic extension, the posterior mean with the observed scales held fixed, gives in closed form:
- the reconciled profile;
- estimates of unobserved scales;
- the referral probability P(D > τ), where D is the mean of θ_ATT, θ_SC and θ_EXT, and τ is its model-implied 90th percentile.

Parameters were estimated by maximum likelihood on the training sets.

### 2.4 Product layer

**Decision gate.**
- *Refer* if P ≥ 0.80 and both settings are observed.
- *Rule out* if P ≤ 0.02.
- Otherwise *collect more*, naming the missing setting.

**Localisation.**
- *Per-construct coboundaries:* the difference between the teacher-implied and parent-implied construct estimates, after removing each informant's style.
- *Informant-wide style shift:* the standardised difference between the teacher's and the parent's style factors.

**Consistency flag.** The energy E = Σ_k δ̃_k² is converted to a Mondrian split-conformal p-value [12], within groups defined by sex × race/ethnicity and by which informants are observed. A child is flagged at p < 0.10.

**Controller.**
- At each step it scores every unanswered scale of every informant (and the device tasks in 2011) by the reduction in the posterior variance of D.
- It asks the best one.
- It stops when the gate gives a confident decision.

**Comparators:** parent-first and teacher-first fixed orders, which use the same variance-reduction choice *within* an informant. All policies obey the gate.

### 2.5 Time-stamped plans and amendments

Before each stage, the analysis plan was frozen with a SHA-256 hash and a UTC timestamp (Table S1).

**v1** (correlated traits with an equal-loading informant offset) on ECLS-K:2011.
- It failed a usefulness criterion: only 9.8% of children got a confident decision without the teacher.
- It showed that the consensus was effectively the teacher's view: teacher loadings 0.66–0.94, parent loadings 0.13–0.27.

**v2** introduced the model in §2.3 and recast the single-setting rule as a product rule (post hoc). It was confirmed on ECLS-K 1998–99, a cohort the plan had not seen.
- G2 (safety) passed.
- G3 (relative age) failed on a clause comparing the teacher-specific gradient with the consensus gradient. That clause assumed parents see no relative-age effect.

**v3** removed that clause, now a post hoc correction, and fixed a pre-data flaw in G4.
- Its new tests ran where they had never been computed: G3–G5 on ECLS-K:2011, and G4–G5 on ECLS-K 1998–99.

**v3.1** planned one replication of each failed claim at fall kindergarten, a wave not used before. The claim rule was:
- a claim is supported if, in each cohort, its confirmatory test passed, or its original test failed and the planned replication passed.

### 2.6 Validation tests

- **G2, single-setting safety.** Withhold the teacher report in the test set. Require:
  - ≤ 10% confident rule-outs among children referred on full data;
  - ≥ 90% agreement among confident decisions.
- **G3, relative-age positive control.** Regress the teacher-minus-parent component (mean over ATT, SC and EXT; standardised) on relative age in months, adjusting for sex. Require β > 0 with one-sided p < 0.01.
- **G4, controller.** Among children whose full-data decision is confident, ≥ 85% must reach it within at most half of the available queries. Concord's mean number of queries must be below the better fixed order's (paired bootstrap CI < 0), with agreement within 1 percentage point.
- **G5, flag.** Within each subgroup of at least 200 test children, the flag rate must fall inside the 99% binomial interval around 10%. Separately, the flag should predict a change in decision between waves after adjusting for distance to the threshold: odds ratio ≥ 1.5 with CI > 1.
- **D1 (descriptive).** AUC of the parent-only, teacher-only and Concord indices for later ADHD medication.

## 3. Results

### 3.1 Model fit

| Cohort, wave | n | CFI | RMSEA | SRMR | Consensus loadings | Teacher style loadings |
|---|---|---|---|---|---|---|
| ECLS-K:2011, spring K | 6,830 | 0.939 | 0.082 | 0.077 | 0.13–0.45 (primary); 0.62–0.66 (teacher temperament) | 0.27–0.84 |
| ECLS-K 1998–99, spring K | 10,242 | 0.958 | 0.086 | 0.096 | 0.38–0.56 | 0.32–0.80 |

### 3.2 Single-setting safety (G2)

| | ECLS-K:2011 | ECLS-K 1998–99 |
|---|---|---|
| Test children | 2,331 | 3,377 |
| Referred with full data | 136 | 200 |
| Parent-only: confident rule-outs / collect more / referrals | 439 / 1,892 / 0 | 1,851 / 1,526 / 0 |
| Confident rule-outs among full-data referrals (G2a) | 0.7% (1 child) | 0.0% |
| Agreement among confident decisions (G2b) | 99.8% | 100% |

The parent report alone safely ruled out 18.8% (2011) and 54.8% (1998) of children. No single-setting referral occurred.

### 3.3 Choosing whom to ask (G4)

| | ECLS-K:2011 | ECLS-K 1998–99 |
|---|---|---|
| Concord: mean queries | **5.74** | **4.86** |
| Teacher-first | 5.98 | 6.46 |
| Parent-first | 8.43 | 4.92 |
| Concord minus better fixed order (95% CI) | −0.24 (−0.29, −0.20) | −0.057 (−0.074, −0.041) |
| Agreement with the full-data decision (Concord) | 100% | 99.9% |
| Confident full-data decisions reached within ≤ 50% of queries (Concord) | 98.4% | 95.5% |
| Same measure, parent-first / teacher-first | 83.3% / 91.0% | 88.2% / 36.2% |
| Saving against the better / worse order | 4.0% / 32% | 1.2% / 25% |
| Informant contacts if the full order is used | 9 | 4 |

**The better fixed order reversed between cohorts:** teacher-first in 2011, parent-first in 1998. Concord's own query order changed to match.
- *2011:* it opened with four teacher scales (inhibitory control, interpersonal, attentional focus, self-control). These scales share the most variance with the consensus.
- *1998:* it opened with four parent scales. Teacher scales there are dominated by the teacher's style factor.

Against the worse fixed order, Concord needed 32% fewer queries (2011) and 25% fewer (1998), but no one need use the worse order: the training data that give Concord its order also show which informant to ask first. Contacts were not charged in these counts.

### 3.4 Relative-age positive control (G3)

| Cohort, wave | n | Teacher-minus-parent slope (SD per month) | One-sided p | Consensus slope (descriptive) | Status |
|---|---|---|---|---|---|
| 2011, spring K | 3,599 | +0.0055 | 0.14 | +0.044 | confirmatory, **fail** |
| 2011, fall K | 3,468 | +0.0121 | 0.0085 | +0.037 | planned replication, pass; fails after correcting for two looks |
| 1998, spring K | 5,024 | +0.0149 | 0.00025 | +0.017 | post hoc |
| 1998, fall K | 5,181 | +0.0163 | 6 × 10⁻⁵ | +0.013 | confirmatory, pass |

**Size of the effect.** Between the youngest and the oldest children in a class, the teacher-specific gap was 0.13–0.18 SD in the passing tests.

**The consensus also rose with relative youth,** in 2011 strongly so. Two explanations are consistent with this:
- younger children are genuinely less mature, and both settings see it;
- in 2011, the age-dependent raw executive-function scores feed into the consensus (§4.3).

### 3.5 Consistency flag (G5)

**Calibration.** The flag rate matched its nominal level in every subgroup, in all four tests. Mondrian conformal calibration produces this by construction: in simulation a pure-noise statistic passes this test 68–76% of the time. It is an implementation check and not evidence of equity.

**Decision changes.** Flagged children changed decisions between waves more often in 1998, but not in 2011.

| Cohort, waves | n | Change rate, flagged vs not | Adjusted OR (95% CI) |
|---|---|---|---|
| 1998, spring K → grade 1 | 4,999 | 11.7% vs 6.0% | 1.92 (1.34–2.74) |
| 1998, fall K → grade 1 | 4,428 | 11.3% vs 6.0% | 1.77 (1.22–2.59) |
| 2011, spring K → grade 1 | 3,622 | 9.8% vs 8.1% | 1.08 (0.71–1.65) |
| 2011, fall K → grade 1 | 3,071 | 12.4% vs 9.4% | 1.13 (0.76–1.68) |

Under the claim rule, the flag's value for predicting decision changes is **not supported**. We report it as dependent on the cohort.

[Add per-group decision rates and raw teacher-minus-parent gaps from gate V6.]

**Disagreement patterns** in the test sets:
- consistent: 82% (2011) and 81% (1998);
- an informant-wide style shift: 8.5% and 9.5%;
- a construct-specific gap: 8.5% and 8.4%;
- both: 0.7% and 1.4%.

### 3.6 Later ADHD medication (descriptive)

**ECLS-K:2011.** Outcome: ADHD prescription in spring of grade 1; 72 of 3,669 children.

| Index | AUC (95% CI) |
|---|---|
| Concord | 0.782 (0.724–0.841) |
| Parent-only | 0.754 (0.690–0.813) |
| Teacher-only | 0.749 (0.683–0.807) |

**ECLS-K 1998–99.** Outcome: Ritalin in grade 5; only 27 cases. Teacher-only had the highest AUC (0.76), against 0.68 for Concord and 0.62 for parent-only. The confidence intervals were wide.

### 3.7 Corrected gate on real data

The corrected gate (proposal §19.2) refers only when both settings' composites reach their 75th percentile, and it withholds a rule-out if either reaches its 90th. Disagreement goes to clinician review. The evaluation used the calibration and test sets (4,672 and 6,745 children) with a frozen plan. **Anchor:** a first-grade teacher rates the child in their own top decile. Teacher IDs are suppressed in the 2011 file, so same-teacher pairs could be excluded only in 1998. Intervals resample schools.

| Gate | Question | ECLS-K:2011 | ECLS-K 1998–99 | Claim |
|---|---|---|---|---|
| **V1** | Are parent-only rule-outs lower-risk for the later-teacher anchor? | **Pass**: risk ratio 0.36 (0.26–0.47) | **Pass**: 0.64 (0.55–0.72) | supported, with the caveat below |
| **V2** | Does the new gate move the right children? | **Pass**: moved from rule-out, 3.2× (1.7–5.0); moved from refer, 0.57× (0.27–0.96) | **Pass**: 9.9× (6.5–14.6); 0.36× (0.11–0.66) | supported |
| **V3** | Adopt the adaptive controller? | **Fail**: −0.73 scales (SE 0.05), +1.28 contacts | **Fail**: −0.06 scales (SE 0.01), +0.66 contacts | not adopted |
| **V4** | Do the two engines agree? | **Fail**: 63% same decision | **Fail**: 64% same decision | not supported |
| **V5** | Relative age, school-clustered, corrected for two looks | **Fail**: best p = 0.0081 | **Pass**: best p = 8 × 10⁻⁵ | 1998 only |
| **V6** | Comparable decisions across subgroups? | **Fail**: refer ratio 10.3; anchor in rule-outs 1.9–18.8% | **Fail**: refer ratio 5.7; anchor in rule-outs 0.8–8.2% | not supported |

The next table is descriptive and post hoc.

| Decision (full data) | 2011: share of children | 2011: anchor rate | 2011: share of all later-high children | 1998: share of children | 1998: anchor rate | 1998: share of all later-high children |
|---|---|---|---|---|---|---|
| Refer | 1.1% | 58% | 3.8% | 1.7% | 54% | 8.9% |
| Review | 10.5% | 31% | 24.4% | 9.9% | 22% | 24.5% |
| Undetermined | 30.0% | 22% | 50.0% | 30.6% | 12% | 41.8% |
| No referral (rule-out) | 58.3% | 4.6% | 21.8% | 57.8% | 3.6% | 24.8% |
| All children | 100% | 12.6% | 100% | 100% | 8.6% | 100% |

The anchor is itself a teacher rating. It cannot separate a difference in need from rater bias, which limits the interpretation of V6 and of the referral arm of V2.

### 3.8 Outcomes not from a teacher, and cross-cohort validation

Frozen plans preceded both analyses. Rule-out risk ratios within cohort, 2011 and 1998: later parent rating 0.31 and 0.26; direct academic scores 0.40 and 0.51; grade 5 teacher 0.50 and 0.55. The gate's effect on moved children was not consistent across these outcomes: W2 failed in both cohorts. Children moved from referral to review remain high on the outcome from the setting that was high. Subgroup ranges in rule-outs narrowed on these outcomes but stayed above the criterion.

In cross-cohort validation the model used ten shared scales with non-negative style loadings:

| Gate | Trained on 2011, tested on 1998 | Trained on 1998, tested on 2011 |
|---|---|---|
| **X1**, rule-out risk ratio | **Pass**: parent 0.21, teacher 0.32, academic 0.42, grade 5 teacher 0.45 | **Pass**: parent 0.16, teacher 0.33, academic 0.49, grade 5 teacher 0.45 |
| **X2**, referral precision | **Pass**: parent 71% (base 10%), teacher 51% (base 9%) | **Pass**: parent 83% (base 8%), teacher 53% (base 13%) |
| **X3**, share at "high" (nominal 10%) | **Pass**: parent 11.2%, teacher 10.1% | **Pass**: parent 8.3%, teacher 10.5% |
| **X4**, same decision as a model trained on the target | **Pass**: 95.5% | **Pass**: 95.7% |

This is internal-external validation: the same study design and instruments, in children already analysed in other forms. Only 1.0–1.3% of children were referred outright, and 39–42% were undetermined.

### 3.9 Benchmark against simple rules

Frozen before analysis. Every score was built on one cohort and tested on the other. Wins and losses are paired, school-clustered differences beyond 2 × SE.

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

## 4. Discussion

### 4.1 Principal findings

In two national cohorts, Concord:
- never referred with only one setting's form, as its rule requires;
- agreed with its own full-data decision when the teacher report was withheld;
- used slightly fewer scales than the better one-informant-first order, at the price of more contacts.

Three results limit these findings.
- **The first gate was inadequate.** It required two completed forms, not concern in two settings, so a strong report from one setting could be overridden by the other, or could produce a referral alone.
- **The richer engines depend on the reference cohort.** Equal loadings did not stop one informant dominating: the teacher alone explains 70% of decision-variable variance in the 2011 engine, and the parent alone 64% in the 1998 engine. The engines agreed on 63–64% of real children. A simpler model on shared scales, with non-negative style loadings, agreed on about 96%.
- **Agreement is not safety.** G2 and G4 score the model against itself. On an external rating, 1998 parent-only rule-outs still contained 35.5% of later-high children.

### 4.2 Relation to prior work

**Next-question systems** [15,18] optimise items for a single respondent. Concord optimises across respondents and enforces the multi-setting logic of the diagnostic criteria.

**Trifactor and multitrait–multimethod models** [6,7] provided the measurement foundation. Concord turns them into per-child computations, a decision gate, calibrated flags and data acquisition.

**The relative-age result** reproduces a known effect within a reconciliation engine, in both cohorts:
- the youngest children in a class are rated as more inattentive, mainly by teachers [8,9,21,22];
- this was robust in 1998, and in 2011 it appeared at fall K but not at spring K.

Observed parent–teacher correlations for matched scales were r = 0.11–0.28 (2011) and 0.12–0.26 (1998). That supports treating disagreement as the normal case.

### 4.3 Limitations

- **Outcomes.** These are ratings and parent-reported medication, not clinical diagnoses; the ADHD diagnosis items are suppressed in the public files. The medication AUC comparison has overlapping intervals, no paired test and few cases.
- **Inputs.** The engine takes ECLS-K scale scores, which clinics do not normally have. No crosswalk from a clinical instrument has been validated.
- **Style factors.** Two 1998 parent style loadings are negative, so that factor is not a simple rating-style factor.
- **Model.** A Gaussian model on ordinal scales. Rank normalisation helps, and the fit was acceptable but not excellent.
- **Local misfit.** In 2011 the equal-weight constraint gives the primary self-control pair a consensus loading of only 0.13. The self-control consensus is then carried mainly by the teacher's inhibitory-control scale, and the model-implied parent–teacher correlation for that pair (≈ 0.02) understates the observed one (0.19).
- **Granularity.** Queries were whole scales (short forms), not items.
- **Order of the controller.** Under the Gaussian model, the controller's order does not depend on the answers, so it is one fixed list per cohort and availability pattern.
- **Executive-function scores.** In 2011 they were not age-normed. They probably inflate the age gradient of the consensus, and they should be age-standardised in deployment.
- **Sampling.** Sampling weights and school clustering were not modelled.
- **Analysis history.** It was staged (v1 → v3.1). Each amendment was frozen before the data it was tested on were analysed, but the corrected G3 criterion and the single-setting rule are post hoc.
- **Generalisability.** Both cohorts are US kindergartners. External validation in other countries, such as the UK Millennium Cohort Study, is planned.

### 4.4 Implications

If its gate and inputs are validated, Concord could fit where reports from several informants are already collected, such as paediatric ADHD workups and school-psychology referrals. It is not ready for any of these settings now, and use in referral decisions may be regulated.

Its parameters fit in under 1 MB, so it can run offline on low-end devices.

## 5. Conclusion

Per-child reconciliation of multi-informant reports is feasible, and it exposes disagreement that one-form-at-a-time scoring hides. A rule requiring concern in both settings moved children in the right direction on a later teacher's rating. Its value as a decision aid is not yet shown: the gain from ordering questions across informants does not justify the extra contacts, decisions differ widely across subgroups, most children get no outright referral, and no clinical outcome has been tested.

---

**Data availability.** ECLS-K:2011 and ECLS-K 1998–99 public-use files are available from NCES (https://nces.ed.gov/ecls/dataproducts.asp).

**Code availability.** Code and frozen plans (SHA-256) will be released upon publication.
- **The engine:** fitted in Python and ported to JavaScript. Across 800 synthetic test cases the largest numeric difference between the two is below 10⁻¹², with no categorical mismatches.
- **The product:** delivered as a single offline HTML file of 287 KB.

**Competing interests.** A patent application covering the system has been [filed / is in preparation].

**Funding.** [to be completed]

**Author contributions.** [to be completed]

## References

1. American Psychiatric Association. *Diagnostic and Statistical Manual of Mental Disorders*, 5th ed. Arlington, VA: APA; 2013.
2. Wolraich ML, Hagan JF Jr, Allan C, et al. Clinical practice guideline for the diagnosis, evaluation, and treatment of attention-deficit/hyperactivity disorder in children and adolescents. *Pediatrics.* 2019;144(4):e20192528.
3. Achenbach TM, McConaughy SH, Howell CT. Child/adolescent behavioral and emotional problems: implications of cross-informant correlations for situational specificity. *Psychol Bull.* 1987;101(2):213–232.
4. De Los Reyes A, Kazdin AE. Informant discrepancies in the assessment of childhood psychopathology: a critical review, theoretical framework, and recommendations for further study. *Psychol Bull.* 2005;131(4):483–509.
5. De Los Reyes A, Epkins CC, Asmundson GJG, et al. Editorial statement about JCCAP's 2023 special issue on informant discrepancies in youth mental health assessments: observations, guidelines, and future directions grounded in 60 years of research. *J Clin Child Adolesc Psychol.* 2023;52(1):147–158. PMID 36652590.
6. Bauer DJ, Howard AL, Baldasaro RE, et al. A trifactor model for integrating ratings across multiple informants. *Psychol Methods.* 2013;18(4):475–493.
7. Eid M, Lischetzke T, Nussbeck FW, Trierweiler LI. Separating trait effects from trait-specific method effects in multitrait-multimethod models: a multiple-indicator CT-C(M-1) model. *Psychol Methods.* 2003;8(1):38–60.
8. Elder TE. The importance of relative standards in ADHD diagnoses: evidence based on exact birth dates. *J Health Econ.* 2010;29(5):641–656.
9. Evans WN, Morrill MS, Parente ST. Measuring inappropriate medical diagnosis and treatment in survey data: the case of ADHD among school-age children. *J Health Econ.* 2010;29(5):657–673.
10. Tourangeau K, Nord C, Lê T, et al. *User's Manual for the ECLS-K:2011 Kindergarten–Fifth Grade Data File and Electronic Codebook, Public Version* (NCES 2019-051). Washington, DC: NCES; 2019.
11. Tourangeau K, Nord C, Lê T, Sorongon AG, Najarian M. *Combined User's Manual for the ECLS-K Eighth-Grade and K–8 Full Sample Data Files and Electronic Codebooks* (NCES 2009-004). Washington, DC: NCES; 2009.
12. Vovk V, Gammerman A, Shafer G. *Algorithmic Learning in a Random World.* New York: Springer; 2005.
13. Hansen J, Ghrist R. Toward a spectral theory of cellular sheaves. *J Appl Comput Topol.* 2019;3:315–358.
14. Robinson M. Sheaves are the canonical data structure for sensor integration. *Inf Fusion.* 2017;36:208–224.
15. van der Linden WJ, Glas CAW, eds. *Elements of Adaptive Testing.* New York: Springer; 2010.
16. Curran PJ, Hussong AM. Integrative data analysis: the simultaneous analysis of multiple data sets. *Psychol Methods.* 2009;14(2):81–100.
17. Grazioli S, et al. Exploring telediagnostic procedures in child neuropsychiatry: addressing ADHD diagnosis and autism symptoms through supervised machine learning. *Eur Child Adolesc Psychiatry.* 2024;33(1):139–149. doi:10.1007/s00787-023-02145-4.
18. Cognoa Inc. Methods and apparatus for evaluating developmental conditions and providing control over coverage and reliability. US Patent 12,205,725; 2025.
19. Wang C, Song T, Wang Z, Wolfe E. Essay selection methods for adaptive rater monitoring. *Appl Psychol Meas.* 2017;41(1):60–79. doi:10.1177/0146621616672855.
20. NCERT. PRASHAST: a disability screening checklist for schools. https://prashast.ncert.gov.in
21. Layton TJ, Barnett ML, Hicks TR, Jena AB. Attention deficit–hyperactivity disorder and month of school enrollment. *N Engl J Med.* 2018;379(22):2122–2130.
22. Root A, Brown JP, Forbes HJ, et al. Association of relative age in the school year with diagnosis of intellectual disability, attention-deficit/hyperactivity disorder, and depression. *JAMA Pediatr.* 2019;173(11):1068–1075.

---

**Table S1. Frozen plans** (in `outputs/frozen/`)

| Version | Frozen (UTC) | SHA-256 (prefix) | Frozen before |
|---|---|---|---|
| v1 | 2026-11-01 08:38:21 | 6376EC7C… | any data access |
| v2 | 2026-11-01 09:58:14 | 071ECA32… | opening ECLS-K 1998–99 |
| v3 | 2026-11-01 10:11:16 | B653A3FC… | G3–G5 on 2011; G4–G5 on 1998 |
| v3.1 | 2026-11-01 10:15:45 | 78273A01… | any fall-K gate |
