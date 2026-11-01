> **CONFIDENTIAL draft. Do not submit or post a preprint until the patent decision is made.**
> This replaces `manuscript_concord.md` as the paper to pursue. Every number here comes from `outputs/v4`–`outputs/v8`.
> **Before submitting:** complete authors, funding and ethics wording; check every reference marked [verify]; choose a journal and follow its reporting guideline. The plans were not externally registered, and the text says so. Do not describe them as pre-registered.

# Does latent reconciliation of parent and teacher ratings beat a simple average? Frozen cross-cohort evaluation in two US national cohorts

**Authors:** [to be completed]

## Abstract

**Objective.** Parent and teacher reports about a child agree weakly, and combining them is an open problem in neurodevelopmental assessment. Latent-variable reconciliation is an appealing solution, but it is rarely tested against simple alternatives. We tested whether a per-child reconciliation model improves on simple combinations of the same ratings, and whether a decision rule requiring concern in both settings adds value.

**Materials and methods.** We used two public US kindergarten cohorts: ECLS-K:2011 (n = 18,174) and ECLS-K 1998–99 (n = 21,409). Each score was built on one cohort and tested on the other, in both directions, on 4,672 and 6,745 children with complete spring-kindergarten reports. Outcomes were independent of the kindergarten decision but were not diagnoses: a first-grade teacher's rating, a first-grade parent rating, directly assessed reading and maths, and a grade 5 teacher's rating. Pass criteria were frozen and hashed before each analysis, but they were not externally registered. Inference resampled schools.

**Results.** The reconciled index transferred across cohorts: decisions matched a model trained on the target cohort for about 96% of children. It did not beat a simple average. Across the two directions and four outcomes it lost on 6 of 8 comparisons, with no wins, and it lost to logistic regression on all 8 (AUC, for example, 0.75 against 0.80–0.82 for the average on the first-grade teacher outcome). The size of the disagreement added statistically detectable but very small signal (AUC gain 0.001–0.008). A simple average with a rule requiring concern in both settings referred about four times as many children as the model-based rule, and its referrals held 13–27% of later-high children against 3–9%. Its rule-outs held the same or fewer later-high children in 7 of 8 comparisons. Referral rates differed widely across sex and race groups for every rule tested.

**Conclusion.** On these outcomes, a latent reconciliation model did not earn its complexity as a predictor. Simple averaging should be the benchmark for multi-informant methods. Neither rule is validated for clinical use: no diagnosis was tested, and subgroup differences remain unexplained.

**Keywords:** informant discrepancy; ADHD; multi-informant assessment; latent variable models; benchmark; cross-cohort validation; negative results.

---

## 1. Introduction

Parent–teacher agreement on child behaviour problems is low [3–5]. Diagnostic criteria nevertheless ask for evidence across settings [1], and guidelines ask for reports from both parents and teachers [2].

Trifactor and multitrait–multimethod models separate shared variance from informant-specific variance [6,7]. It is tempting to use their per-child estimates as decision scores, since they promise a consensus purged of each rater's style. Rules that combine informants with "and" or "or" also appear in the literature [8, verify].

Whether the more complex approach predicts better is an empirical question that is seldom put to a direct test. A complex model that merely matches a simple average adds cost, opacity and a dependence on its reference population.

We report such a test. We began by trying to validate a reconciliation engine, and the study history below includes the failures that led to this question.

## 2. Materials and methods

### 2.1 Data

We used the public-use files of ECLS-K:2011 and ECLS-K 1998–99 from the US National Center for Education Statistics [9,10]. The data are de-identified and free to download. [State the institutional exemption.]

Reports came from spring of kindergarten. The primary rating scales were five parent scales and five teacher scales from the ECLS adaptation of the Social Rating Scale, covering attention or approaches to learning, self-control, social skills, externalizing and internalizing. Children were split at random into training (60%), calibration (20%) and test (20%) sets with fixed seeds. Evaluation used the calibration and test children with complete parent and teacher scales.

### 2.2 Outcomes

ADHD diagnosis items are suppressed in both public files, so no clinical diagnosis was available.

| Outcome | Definition |
|---|---|
| First-grade teacher | Later teacher's composite in the top decile. Same-teacher pairs excluded in 1998; teacher IDs are suppressed in 2011 |
| First-grade parent | Parent's composite in the top decile |
| Academic | Mean rank-normal reading and maths IRT score in the bottom decile. Directly assessed |
| Grade 5 teacher | Teacher's mean rank-normal attention, self-control and externalizing score in the top decile |

### 2.3 Scores

**Reconciled index.** Posterior mean of a decision variable (attention, self-control, externalizing) from a Gaussian factor model on the ten shared scales. The model has correlated consensus factors with equal parent and teacher loadings per construct, one style factor per informant with non-negative loadings, and residual variances. Parameters were fitted by maximum likelihood on the source cohort, using its raw-score reference.

**Setting composites.** C_P and C_T are the mean rank-normal attention, self-control and externalizing scores for each setting, scaled to unit variance.

**Baselines.** The simple average, (C_P + C_T) / 2; "and" (minimum); "or" (maximum); parent only; teacher only; and a logistic regression on the ten scales fitted to each outcome on the source cohort.

### 2.4 Decision rules

**Model gate.** Refer if P(decision variable above its 90th percentile) ≥ 0.80 and both composites are at or above their 75th percentile. Rule out if P ≤ 0.02 and neither composite is at or above its 90th. Send to review if one setting shows concern the other does not. Otherwise undetermined.

**Simple gate.** The same logic, with the simple average against the source cohort's 95th percentile (refer) and 50th percentile (rule out).

### 2.5 Analysis

Every analysis below was built on one cohort and tested on the other. A win or loss is a paired difference beyond twice its bootstrap standard error, resampling schools 1,000 times.

### 2.6 Study history

Analysis plans were frozen with SHA-256 hashes before each stage. They are self-hosted and were not externally registered, though the later plans were pushed to a private remote before their results were computed.

The project began as an attempt to validate a reconciliation engine and went through several stages (Table S1). An audit then found that its first decision gate required two completed forms, not concern in two settings. On constructed inputs it could rule out a child with a teacher report at the 99th percentile, or refer one with a teacher report at the 16th. A corrected gate followed. The benchmark reported here was the first direct comparison with simple rules, and it was added late. These cohorts had been analysed before each later stage, so nothing here is blind to the cohorts.

## 3. Results

### 3.1 The reconciled index transfers across cohorts

| | Trained 2011, tested 1998 | Trained 1998, tested 2011 |
|---|---|---|
| Same decision as a model trained on the target | 95.5% | 95.7% |
| Share at "high" level (nominal 10%), parent / teacher | 11.2% / 10.1% | 8.3% / 10.5% |
| Rule-out risk ratio: parent / teacher / academic / grade 5 | 0.21 / 0.32 / 0.42 / 0.45 | 0.16 / 0.33 / 0.49 / 0.45 |
| Referral precision: parent / teacher | 71% / 51% | 83% / 53% |

### 3.2 It does not beat simple rules

| Outcome (AUC) | Reconciled index | Simple average | Teacher only | Parent only | Logistic |
|---|---|---|---|---|---|
| Teacher, 2011 → 1998 | 0.749 | **0.804** | 0.832 | 0.659 | 0.841 |
| Teacher, 1998 → 2011 | 0.755 | **0.820** | 0.858 | 0.662 | 0.861 |
| Parent, 2011 → 1998 | 0.834 | 0.830 | 0.699 | 0.846 | 0.855 |
| Parent, 1998 → 2011 | 0.872 | 0.867 | 0.728 | 0.884 | 0.896 |
| Academic, 2011 → 1998 | 0.715 | **0.738** | 0.726 | 0.658 | 0.818 |
| Academic, 1998 → 2011 | 0.704 | **0.720** | 0.726 | 0.635 | 0.802 |
| Grade 5 teacher, 2011 → 1998 | 0.721 | **0.784** | 0.787 | 0.674 | 0.799 |
| Grade 5 teacher, 1998 → 2011 | 0.722 | **0.779** | 0.795 | 0.666 | 0.812 |

Bold marks the average beating the index by more than twice the standard error. The index won none of the eight comparisons with the average, and lost all eight to logistic regression.

### 3.3 Disagreement adds very little

Adding the size of the parent–teacher gap to the average raised AUC by 0.001–0.008, with wins on 3 of 4 outcomes in each direction. The gap coefficient was positive throughout. This mix of average and gap spans the "and" and "or" rules, so it is a weighting of known rule types and not a new kind of method.

### 3.4 A simple score with an evidence rule

| | Model gate, 2011 → 1998 | Simple gate, 2011 → 1998 | Model gate, 1998 → 2011 | Simple gate, 1998 → 2011 |
|---|---|---|---|---|
| Referred | 1.3% | 4.4% | 1.0% | 4.1% |
| Sent to review | 10.9% | 10.9% | 9.6% | 9.6% |
| Undetermined | 41.5% | 38.8% | 38.8% | 33.5% |
| Ruled out | 46.3% | 45.9% | 50.5% | 52.8% |

| Later-high children held | Model: in referrals | Simple: in referrals | Model: in rule-outs | Simple: in rule-outs |
|---|---|---|---|---|
| Teacher, 2011 → 1998 | 6.8% | 19.4% | 15.7% | 11.7% |
| Teacher, 1998 → 2011 | 3.4% | 16.4% | 17.4% | 14.1% |
| Parent, 2011 → 1998 | 8.5% | 21.0% | 9.9% | 9.3% |
| Parent, 1998 → 2011 | 9.3% | 27.2% | 8.3% | 8.3% |
| Academic, 2011 → 1998 | 5.9% | 12.7% | 20.0% | 17.0% |
| Academic, 1998 → 2011 | 4.5% | 13.9% | 25.2% | 26.9% |
| Grade 5 teacher, 2011 → 1998 | 4.5% | 12.8% | 21.7% | 12.2% |
| Grade 5 teacher, 1998 → 2011 | 3.8% | 15.8% | 23.7% | 19.5% |

The simple gate was not worse than the model gate beyond 2 × SE on any outcome (frozen criterion). It trades precision for coverage: referral precision was usually lower (for example 57–61% against 71–83% on the parent outcome), though higher on the teacher outcome in one direction (61% against 53%) and on grade 5 in the other (37% against 35%).

### 3.5 What the evidence rule adds to the simple score

The rule added little beyond the simple tiers themselves. Almost no children with a low average had one high setting (4–9 per outcome with an anchor), so that arm could not be tested. Removing referrals where one setting was not elevated gave lower later rates on 1 of 4 outcomes in each direction, which failed the frozen criterion. Its practical effect is to label disagreement for review.

### 3.6 Earlier within-cohort tests of the model gate

Children moved from the old rule-out group to review had 3.2 and 9.9 times the later-teacher rate of those kept. On outcomes not from a teacher this was inconsistent (W2 failed in both cohorts). Children moved from the old referral group looked low on the setting that was low and high on the other: in 1998, 70% were later parent-high against 65% of those still referred. Their disagreement persists by rater, which justifies review and does not show lower need.

### 3.7 Subgroups

Referral rates differed widely across sex × race groups under every rule (for example, between Black boys and White girls, 8- and 15-fold under the cross-cohort model gate). Among rule-outs, the range in later rates narrowed on outcomes not from a teacher but did not close (2011: 16.9 points on the teacher outcome, 9.4 on parent, 6.1 on academic). Counts in the smallest cells were small. These data cannot separate differences in need from rater effects, and academic scores also reflect schooling and family resources.

## 4. Discussion

**Principal finding.** A reconciliation model that was internally coherent, transferred well across cohorts, and passed its own calibration checks still did not beat the average of the same ratings. Transfer and calibration are not evidence of added predictive value.

**Why this matters.** A model's self-consistency can look like validation. Earlier in this project, agreement with the model's own full-data decision reached 99.8–100%, while always ruling out would have reached 94%. Only external outcomes and a simple comparator exposed the limits.

**What simple rules do not cover.** A model can still estimate a missing informant, and any rule can show where reports disagree. We did not benchmark missing-informant handling here, and that is a natural next test.

**Limitations.**
- **Outcomes.** No clinical diagnosis. Two of four outcomes are teacher ratings, which favour teacher-weighted scores, and logistic regression was trained directly on each outcome.
- **Not an independent replication.** The two cohorts share a study design and instruments, and neither was new to this project.
- **Registration.** Plans were hashed and frozen but not externally registered, and the benchmark came late in a staged project.
- **Input instruments.** ECLS-K scales are not those used in clinics.
- **Selection.** Complete cases only, with losses differing by race and ethnicity. Weighting barely changed decision shares, in a descriptive check.
- **Population.** US kindergartners only.

## 5. Conclusion

Simple averaging should be the reference for any multi-informant method. Complex reconciliation should have to beat it on external outcomes before it is used for decisions about children.

---

**Data availability.** The ECLS-K public-use files are available from NCES (https://nces.ed.gov/ecls/dataproducts.asp).

**Code availability.** Code, frozen plans and hashes [to be released at publication, after the patent decision].

**Competing interests.** [State any patent application.]

**Funding.** [to be completed]

**Author contributions.** [to be completed. Disclose AI assistance as the target journal requires.]

## References

1. American Psychiatric Association. *Diagnostic and Statistical Manual of Mental Disorders*, 5th ed. Arlington, VA: APA; 2013.
2. Wolraich ML, Hagan JF Jr, Allan C, et al. Clinical practice guideline for the diagnosis, evaluation, and treatment of attention-deficit/hyperactivity disorder in children and adolescents. *Pediatrics.* 2019;144(4):e20192528.
3. Achenbach TM, McConaughy SH, Howell CT. Child/adolescent behavioral and emotional problems: implications of cross-informant correlations for situational specificity. *Psychol Bull.* 1987;101(2):213–232.
4. De Los Reyes A, Kazdin AE. Informant discrepancies in the assessment of childhood psychopathology. *Psychol Bull.* 2005;131(4):483–509.
5. De Los Reyes A, Epkins CC, Asmundson GJG, et al. Editorial statement about JCCAP's 2023 special issue on informant discrepancies in youth mental health assessments. *J Clin Child Adolesc Psychol.* 2023;52(1):147–158.
6. Bauer DJ, Howard AL, Baldasaro RE, et al. A trifactor model for integrating ratings across multiple informants. *Psychol Methods.* 2013;18(4):475–493.
7. Eid M, Lischetzke T, Nussbeck FW, Trierweiler LI. Separating trait effects from trait-specific method effects in multitrait-multimethod models. *Psychol Methods.* 2003;8(1):38–60.
8. [verify; full citation needed] Differential utility of teacher and parent–teacher combined information in the assessment of Attention Deficit/Hyperactivity Disorder symptoms. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7864845/
9. Tourangeau K, Nord C, Lê T, et al. *User's Manual for the ECLS-K:2011 Kindergarten–Fifth Grade Data File and Electronic Codebook, Public Version* (NCES 2019-051). Washington, DC: NCES; 2019.
10. Tourangeau K, Nord C, Lê T, Sorongon AG, Najarian M. *Combined User's Manual for the ECLS-K Eighth-Grade and K–8 Full Sample Data Files and Electronic Codebooks* (NCES 2009-004). Washington, DC: NCES; 2009.

---

**Table S1. Analysis stages** (`outputs/frozen/`)

| Stage | Question | Result |
|---|---|---|
| v1–v3.1 | Validate the engine | Partly supported, with failures; see proposal §13–§17 |
| v4 | Corrected gate, external rating | Mixed; fairness and engine agreement failed |
| v5 | Outcomes not from a teacher; one pooled reference | Mixed |
| v6 | Cross-cohort validation | Passed in both directions |
| v7 | Benchmark against simple rules | Failed in both directions |
| v8 | Disagreement signal; simple gate | Signal detectable but very small; evidence rule's added value not shown; simple gate not worse than model gate |
