# Concord: a cross-informant consistency engine for neurodevelopmental assessment

- **Version:** v1, 2026-11-01. Concord is a working name.
- **Status:** the plan was frozen before any data were accessed. The frozen copy and its SHA-256 hash are in `outputs/frozen/`. Results go in §13 and deviations in §14, both appended later.
- **Read §19 first.** It corrects the claim status in §17.4 and sets out v4. Earlier sections stay as written, for the record.
- **Confidential:** this document contains patentable subject matter. Keep it private. No GitHub, arXiv, poster or talk until a provisional patent application is filed.
- **Scope:** neurodevelopment only (ADHD, autism, developmental delay, learning disorders). It is an AI/ML product built on free, open, de-identified secondary data, with no human-subjects work.

---

## 1. Summary

Concord takes reports from different people about one child and turns them into one reconciled developmental profile. The sources are the parent, the teacher, a health worker and an optional short device task. Concord:

- certifies whether the reports agree;
- shows where they disagree;
- picks the next question, and the person to ask, that would settle the disagreement.

It runs on the device. Only the reconciled summary leaves it.

Concord began as a reframe of "HypSheaf-Flow" (hyperbolic sheaf diffusion over DECIPHER, SFARI and MIMIC-IV). That idea failed on data access, data linkage and patentability; see §4.7. The part kept is the sheaf. A sheaf models many partial views of one object that should agree where they overlap, and that is exactly what a multi-informant assessment is.

## 2. The problem

- **Disagreement is the norm.**
  - Across childhood behaviour problems, parent–teacher agreement is about r = .27 (Achenbach, McConaughy & Howell, 1987).
  - For preschool ADHD symptoms it is r ≈ .24–.26.
- **The diagnostic rules require evidence across settings.**
  - DSM-5 ADHD criterion C requires several inattentive or hyperactive-impulsive symptoms in two or more settings.
  - Autism criterion A requires deficits across multiple contexts.
  - The AAP ADHD guideline tells clinicians to gather information from parents, teachers and other school personnel.
- **Reconciliation is done by eye.** Each form is scored on its own. No tool tells the clinician whether the reports are consistent with each other, where they conflict, or whose input would resolve the conflict.
- **A disagreement is neither just noise nor a proven "setting difference".** Attributing it to the setting needs experiments (2023 review). Concord therefore reports the pattern of disagreement and makes no causal claim.
- **One harm Concord can surface:** the youngest children in a class are diagnosed with ADHD more often (Evans, Morrill & Parente, 2010), mainly through teachers' perceptions (Elder, 2010).

## 3. The product

### 3.1 Inputs

Any subset of the following, from any supported instrument, repeated over time:
- parent form;
- teacher form;
- health-worker checklist;
- an optional 3-minute tablet task (the "device informant").

Any of them can be missing.

### 3.2 Output (one screen)

1. **Reconciled profile** for each construct, with uncertainty: attention (ATT), self-control (SC), social (SOC), externalizing (EXT) and internalizing (INT).
2. **Consistency certificate**, overall and per construct. It is calibrated against a reference population, separately for each subgroup.
3. **Disagreement map:** which informants disagree, on which construct, and in which pattern. The pattern is either an *informant-wide shift* (one person rates everything higher) or a *construct-specific gap*. No cause is claimed.
4. **Next query:** the scale or item, and the person or device task, that most reduces decision uncertainty per unit of respondent time.
5. **Recommendation:** *refer*, *rule out* or *collect more*, with the probability behind it.

Example: "Parent and teacher agree on hyperactivity. They disagree on inattention, mostly on schoolwork items. The teacher is not shifted on the other constructs, so the gap is specific to that construct. Next: two homework items to the parent (about 1 minute)."

### 3.3 Where it fits

- **US paediatric ADHD workups:** behind the parent and teacher rating forms that guidance already requires.
- **India, PRASHAST (NCERT):** teachers screen in Part 1, and special educators or counsellors do the second-level screening in Part 2. NCERT calls PRASHAST a preliminary step that facilitates referral, not certification. Concord would reconcile the Part 1, Part 2 and parent inputs into one referral-ready record.
- **School psychology, developmental clinics and telehealth ADHD services:** as a check on evidence across settings before a diagnosis.

### 3.4 Privacy by design

- Each informant's raw answers stay on that informant's device.
- A device sends only its crosswalked construct vector.
- The engine is closed-form linear algebra with under 1 MB of parameters, so it runs offline on a low-end phone.
- This is relevant to children's-data rules: India's DPDP Act 2023, and in the US, FERPA for teacher-completed school records.

## 4. Method: the evidence sheaf

### 4.1 The base complex

For one child the complex has three kinds of node:
- one node per observed scale (informant × instrument scale × wave);
- one latent consensus node per construct and wave, θ_k;
- one latent offset node per informant, m_s.

Its edges are:
- from each scale to the consensus node of the construct it measures, and to its informant's offset node;
- between consensus nodes of different constructs (trait correlations);
- across waves, in the longitudinal version.

Stalks are one-dimensional (one oriented, normalised scale score or latent value per node). The restriction maps are scalar: the loading λ_j (scale → construct) and the loading μ_s (scale → informant offset). The energy is the negative log-density of a Gaussian Markov random field. Its precision matrix is a grounded sheaf Laplacian, meaning a sheaf Laplacian plus a diagonal grounding term.

### 4.2 Restriction maps are instrument crosswalks

For informant s and construct k, the crosswalk maps s's scales for k onto k's common scale:

t_{s,k} = Σ_{j ∈ J(s,k)} w_j · (x_j − μ_s · m̂_s) / λ_j

The weights are precision weights, w_j ∝ λ_j² / ψ_j, normalised to sum to 1. The coboundary on the (s, s′) edge for construct k is δ_k(s, s′) = t_{s,k} − t_{s′,k}. Loadings and noise variances are fitted on population data, so the crosswalks differ by instrument and informant by construction. They are not identity maps, which matters because a 2026 ablation found that identity restriction maps match learned ones on graph benchmarks.

### 4.3 Energy, and what it is equivalent to

In the single-wave case the model is a multitrait–multimethod factor model:

x_j = λ_j · θ_{k(j)} + μ_{s(j)} · m_{s(j)} + ε_j,  θ ~ N(0, Φ),  m_s ~ N(0, 1),  ε_j ~ N(0, ψ_j)

- Φ is a K×K correlation matrix.
- Method loadings are equal within an informant, so m_s is an informant-wide shift.
- The device task gets its own method factor, which absorbs task-specific shared variance.

This is classical psychometrics: correlated-trait correlated-method models, and trifactor models for multiple informants (Bauer et al., 2013). **The paper states this equivalence openly.** The contribution is the per-child product layer, not new mathematics:
- the certificate;
- localisation of disagreement;
- missing-informant handling with safe abstention;
- the controller that chooses whom to ask.

### 4.4 Per-child computations (closed form)

- **Posterior of the latents η = (θ, m)** given the observed scores x_O:
  - Σ_post = (Σ_η⁻¹ + Λ_Oᵀ Ψ_O⁻¹ Λ_O)⁻¹
  - η̂ = Σ_post Λ_Oᵀ Ψ_O⁻¹ x_O
  - This is the sheaf's harmonic extension: the minimiser of the energy with the observed nodes held fixed.
- **Reconciled profile:** θ̂ ± its posterior SD.
- **Missing informant:** the harmonic extension again. x̂_M = Λ_M η̂, with variance Λ_M Σ_post Λ_Mᵀ + Ψ_M.
- **Coboundaries:** δ̃_k is δ_k(P, T) standardised by its model SD, after removing the estimated informant offsets.
- **Informant-wide shift:** Δm = (m̂_T − m̂_P) / SD(m̂_T − m̂_P).
- **Certificate:** E = Σ_k δ̃_k² over the constructs rated by two or more informants. Its p-value comes from Mondrian split conformal: E is ranked among calibration children who share the child's observed pattern and subgroup.
  - Per-construct p-values come from δ̃_k².
  - The shift p-value comes from Δm².
  - The flag threshold is p < 0.10.
- **Pattern label:** consistent; informant-wide shift; construct-specific (the constructs are named); or both.

### 4.5 Decision rule (frozen)

- ABI (attention-behaviour index) = (θ_ATT + θ_SC + θ_EXT) / 3.
- τ is the model-implied 90th percentile of ABI: τ = 1.2816 × SD(ABI) under the fitted Φ.
- P(refer) = P(ABI > τ | data).
- Decision: **refer** if P ≥ 0.80; **rule out** if P ≤ 0.02; otherwise **collect more**.
- The *point decision* (P ≥ 0.5) is used only to define the full-data reference decision.

### 4.6 The controller (what to ask, and whom)

- The candidates are every unanswered scale, from any informant, plus the device task.
- The controller picks the query that most reduces the posterior variance of ABI per unit of burden (Δv_j / b_j).
- Scales from the same informant share that informant's offset, so their information overlaps. The controller therefore spreads queries across informants on its own. This is the "whom to ask" element, and the closest prior art (Cognoa, US 12,205,725) lacks it.
- It stops when a confident decision is reached or no queries remain.
- In a Gaussian model the variance reduction does not depend on the answers, so the query order does not depend on responses. Adaptivity comes from stopping and from which forms are available. A response-dependent policy is future work.

### 4.7 What was dropped from HypSheaf-Flow, and why

- **DECIPHER, SFARI and MIMIC-IV:**
  - MIMIC-IV is credentialed access and covers adults only.
  - DECIPHER's bulk patient data needs a Data Access or Data Display Agreement.
  - SFARI Gene is gene-level only.
  - No patient keys are shared across the three, and none has longitudinal child data.
- **Information bottleneck and "causal flows":** not needed, and the causal claims cannot be identified from these data.
- **Product manifolds:** no part of the problem requires them.
- **Hyperbolic geometry:** kept only as an optional front end for item-level reports at mixed granularity (G7). It is not used at scale level.

## 5. Data

### 5.1 Build and primary validation

**Primary source: the ECLS-K:2011 Kindergarten–Fifth Grade public-use file (NCES).**
- About 18,000 children, followed from fall kindergarten (2010) to spring of fifth grade (2016).
- Contains the parent interview, teacher questionnaires and direct assessments.
- Free download, de-identified and public-use.

**Fallback: the ECLS-K 1998–99 kindergarten–8th grade public-use file.** About 21,000 children. It is the cohort used by Elder (2010) and Evans et al. (2010).

Expected content, to be verified by G1:
- teacher Social Rating Scale scores: approaches to learning, self-control, interpersonal, externalizing, internalizing;
- teacher attentional focus and inhibitory control;
- parent scales: approaches to learning, self-control, social interaction, impulsive/overactive, sad/lonely;
- direct executive-function tasks: card sort and numbers reversed;
- birth month and year, or age at assessment;
- sex and race/ethnicity;
- parent-reported diagnoses.

The Social Rating Scale items are copyrighted, so item-level responses are probably not released. The design therefore expects **Variant B**: the query unit is a whole scale, i.e. a short form.

### 5.2 External validation (for the paper; needs the user's registration)

Claude cannot create accounts, so these need the user.
- **Millennium Cohort Study** (UK Data Service, End User Licence): parent and teacher SDQ, and parent-reported ADHD and autism. England's 1 September school-entry cutoff makes birth month a clean measure of relative age.
- **Fragile Families and Child Wellbeing Study** (Princeton, registration): mother and teacher reports from low-income US families.
- **NSCH** (US Census, free): not used in the gates. It is for later product calibration (prevalence by age and sex).

### 5.3 Licence hygiene

- The shipped product's parameters are fitted only on US public-domain files (NCES and Census).
- Cohorts released under a registration licence are used only for validation reported in the paper.
- Instruments used in the product must be public domain or licensed:
  - SNAP-IV is public domain.
  - M-CHAT-R/F and SDQ need permission for electronic or commercial use.
  - The ECLS-K Social Rating Scale items are copyrighted and are not reproduced.

### 5.4 Preprocessing (frozen)

- **Missing values:** reserve codes (−1, −7, −8, −9 and any other negative code) are treated as missing.
- **Orientation:** every scale is oriented so that a higher score means more problems.
- **Normalisation:** each scale is passed through its training-set mid-rank empirical CDF and then the standard-normal quantile. Calibration and test children use the training mapping, interpolated.
- **Split:** by child, 60% train (fitting), 20% calibration (conformal thresholds), 20% test (gates). Seed 20261101.
- **Target wave w\*:** the wave with the most children who have complete parent and teacher scales (ties go to the earlier wave).
- **Next wave w+:** the first later wave that has teacher scales for the same constructs.
- **Fitting:** maximum likelihood on training children with complete scales at the wave, done separately for w\* and w+.
- **Mondrian groups:** sex × race/ethnicity, with race/ethnicity collapsed to White, Black, Hispanic, Asian and Other/multiple. Groups with fewer than 100 calibration children are merged into "Other".

## 6. Pipeline and failure policy

| Stage | What it does |
|---|---|
| S0 | Freeze this plan: copy it to `outputs/frozen/` with its SHA-256 hash |
| S1 | G1 data audit: download the public-use file, parse its layout, map variables to constructs |
| S2 | Extract the analysis table and split it |
| S3 | Fit the engine for w\* and w+; calibrate the certificates |
| S4 | Gates, in order: G2 → G3 → G4 → G5 |
| S5 | Product demo: a CLI that takes one child's reports (JSON) and prints the one-screen output |
| S6 | Report, and hand over the steps only the user can do (G6 patent, OSF registration, external cohorts) |

**Failure policy.** Stop at the first failure, whether technical (download, parse, fit) or a gate. Report what ran, what failed (the numbers or the error), the likely reason, and what is needed. No threshold is changed after data are seen. Any deviation is logged in §14 with its reason.

## 7. Gates (frozen)

**G1 — Data audit.** Passes if ECLS-K:2011 (otherwise ECLS-K 1998) has all of:
- (a) at least 3 constructs rated by both parent and teacher at one wave;
- (b) at least 5,000 children with complete parent and teacher scales at that wave;
- (c) a later wave with teacher scales for the same constructs;
- (d) relative-age information: birth month and year preferred, otherwise age in months at assessment plus a first-time-kindergartner flag;
- (e) sex and race/ethnicity.

Recorded, but not pass/fail: whether data are item- or scale-level; a parent-reported ADHD diagnosis (needed for D1 and the paper); the direct executive-function tasks.

**G2 — Missing teacher form.** Test set: children with complete parent and teacher scales at w\*. Remove all teacher scales and decide from the parent scales, plus the device task if present.
- **G2a Safety:** of the children the full-data rule refers, at most 10% get a confident *rule out*.
- **G2b Reliability:** of the children who get a confident decision, at least 90% agree with the full-data point decision.
- **G2c Usefulness:** at least 50% of children get a confident decision.

**G3 — Relative-age positive control.** Uses the calibration and test sets.
- **Sample:** first-time kindergartners at w\*, born in the 12-month window that ends 31 August five years before kindergarten entry. That is September 2004–August 2005 for ECLS-K:2011 and September 1992–August 1993 for ECLS-K 1998.
- **Relative age:** R is the birth-month index, September = 0 … August = 11. A larger R means younger in the class.
- **Outcomes,** each standardised to SD 1:
  - Y_TP = the mean over ATT, SC and EXT of the raw coboundary t_{T,k} − t_{P,k} (teacher minus parent, offsets not removed);
  - Y_C = the posterior mean of ABI.
- **Passes if** both hold:
  - β_TP > 0, from OLS of Y_TP on R plus sex, with one-sided p < 0.01;
  - β_TP − β_C > 0, with a 95% bootstrap CI (1,000 resamples) that excludes 0.
- **Fallback if birth month is unavailable:** R = −(age in months at the w\* assessment), among first-time kindergartners within the central 95% of ages. G3 then counts only as provisional, because entry timing is a confounder.

**G4 — Whom to ask.** Test set: children with complete parent and teacher scales at w\*.
- **Policies compared:** Concord (joint choice over informants), parent-first and teacher-first. The two fixed orders use the same variance-reduction choice within an informant and put the device task last.
- **Rules:** burden is 1 per scale. A run stops on a confident decision or when no queries remain; in the second case the final decision is the point decision.
- **G4a:** under Concord, at least 85% of children reach a confident decision that matches the full-data decision using at most 50% of their available queries.
- **G4b:** Concord's mean number of queries is lower than that of the better fixed order. The 95% paired bootstrap CI of the difference must lie entirely below 0, and Concord's agreement may be at most 1 percentage point below that order's.

**G5 — Informative certificate.**
- **G5a:** children flagged at w\* (overall certificate p < 0.10) have more decision flips between w\* and w+. Each wave's point decision uses all sources available at that wave. The test adjusts for distance to the threshold, |E[ABI] − τ| / SD. It passes if the logistic OR is at least 1.5 with a 95% CI lower bound above 1 (calibration and test sets).
- **G5b:** in every Mondrian group with at least 200 test children, the test flag rate lies inside the 99% binomial interval around 10%.

**G6 — Patent (user step).** A professional prior-art search, and a provisional filed before any disclosure. The closest art known is Cognoa US 12,205,725.

**G7 — Hyperbolic front end.** Runs only if item-level data exist.

**Descriptive outputs (no pass/fail):**
- **D1:** AUC for a parent-reported ADHD diagnosis by the last available wave, among children with no diagnosis by w\*. Compares parent-only, teacher-only and Concord ABI at w\*.
- **D2:** how common each disagreement pattern is, and how accurate the harmonic extension is (correlation of predicted with observed teacher scales).
- **D3:** model fit (SRMR, RMSEA, CFI).

## 8. Paper plan

- **Working title:** *Concord: a sheaf-consistency engine for multi-informant neurodevelopmental assessment — design and open-cohort validation.*
- **Contributions:**
  1. a per-child certificate of consistency across informants, calibrated per subgroup;
  2. localisation of disagreement into informant-wide versus construct-specific patterns, validated against the relative-age positive control;
  3. missing-informant handling with safe abstention;
  4. a controller that chooses whom to ask;
  5. an offline, privacy-preserving implementation.
- **Not a benchmark:** there is no model leaderboard. There is one comparison, whom-to-ask against fixed informant orders, because the patent's inventive step rests on it.
- **Targets:** JAMIA; Journal of Biomedical Informatics; Artificial Intelligence in Medicine; IEEE JBHI; Psychological Assessment; Journal of Clinical Child & Adolescent Psychology.

## 9. Patent plan

**Independent claim (system):**
- source modules, one per informant–setting pair or device task, each producing local evidence over a hierarchy of constructs;
- stored restriction operators, i.e. instrument crosswalks;
- a reconciliation processor that computes the posterior (harmonic extension) over observed sources, estimates unobserved sources, and computes per-construct coboundaries;
- a localisation module that separates informant-wide components from construct-specific ones;
- an acquisition controller that chooses jointly over item **and informant**, or launches the device task, by expected reduction in decision uncertainty per unit burden, and sends the query to that informant's device;
- an output module that emits a calibrated consistency certificate, the localised disagreement and a referral recommendation.

**Dependent claims:**
- devices transmit only crosswalked vectors, never raw answers;
- edges across waves;
- device-task embodiments (touch timing, gaze);
- thresholds calibrated per subgroup;
- hyperbolic stalks for mixed-granularity reports;
- FHIR export.

**Distinguish from:**
- Cognoa US 12,205,725: most-predictive next question with a positive, negative or inconclusive output;
- trifactor and multitrait–multimethod psychometric models, which are population analyses, not per-child products;
- sheaf neural networks;
- screening apps such as PRASHAST, which do no reconciliation.

**Law:**
- *Recentive v. Fox* (Fed. Cir. 2025): generic ML applied to a new data environment is ineligible. Claim the specific mechanism.
- *Ex parte Desjardins* (USPTO, precedential November 2025): helps claims that recite how the system itself works better.
- India: Section 3(k) (algorithms as such) and 3(i) (diagnostic methods). Claim the system and its technical effects, not a method of diagnosing.

**Filing:** a provisional (India: Form 1 plus a provisional specification; or a US provisional) before any disclosure, then a PCT application within 12 months.

## 10. Ratings (novelty / Q1 / patent, three levels)

| Level | Novelty | Q1 | Patent |
|---|---|---|---|
| Today (on paper; a quick search found no prior art) | 4 | 2.5 | 3 |
| As designed (built, claims drafted) | 4.5 | 3.5 | 3.5 |
| If G1–G6 pass | 4.5 | 4–4.5 | 4 (US) / 3.5–4 (India) |

Patentability tops out at 4 for a product that is software only. Going above 4 needs an element that controls an instrument. The 4s and 4.5s are targets, not scores, until the gates pass on real data.

## 11. Risks and limitations

- The outcomes are ratings and parent-reported diagnoses, not clinical diagnoses.
- The Gaussian model is applied to ordinal ratings. Rank normalisation reduces but does not remove the mismatch.
- Variant B queries whole scales, which is coarser than item-level adaptive testing.
- Under the Gaussian model the query order does not depend on responses.
- Fitting uses complete cases, and the split ignores the clustering of children within schools.
- The primary cohort is from the US; validation in the UK cohort needs the user's registration.
- Under equivalence to multitrait–multimethod and trifactor models, the novelty is at the product level, not in the mathematics.

## 12. Sources

- DECIPHER terms of use: https://www.deciphergenomics.org/files/pdfs/DECIPHER_Terms_of_Use.pdf
- Recentive v. Fox: https://www.gtlaw.com/en/insights/2025/4/federal-circuit-machine-learning-patents-ineligible-in-recentive-analytics-inc-v-fox-corp
- Ex parte Desjardins: https://news.bloomberglaw.com/ip-law/ai-patent-eligibility-has-shifted-with-one-machine-learning-case
- Cognoa US 12,205,725: https://patents.google.com/patent/US12205725
- Identity restriction maps ablation (2026): https://www.alphaxiv.org/abs/2603.05395
- Sheaf neural networks (Hansen & Gebhart, 2020): https://mlanthology.org/neuripsw/2020/hansen2020neuripsw-sheaf
- Informant-discrepancy review: https://pmc.ncbi.nlm.nih.gov/articles/PMC9881584
- Evans, Morrill & Parente (2010), ADHD and relative age in ECLS-K: https://pmc.ncbi.nlm.nih.gov/articles/PMC2933294
- Elder, T. E. (2010). The importance of relative standards in ADHD diagnoses: evidence based on exact birth dates. *Journal of Health Economics*, 29(5), 641–656.
- Bauer, D. J., et al. (2013). A trifactor model for integrating ratings across multiple informants. *Psychological Methods*, 18(4), 475–493.
- PRASHAST: https://prashast.ncert.gov.in

## 13. Results

### Run 1 (2026-11-01): stopped at G2

**S0 · Freeze.** The plan was frozen at 2026-11-01T08:38:21Z. SHA-256: `6376EC7C8A881BA45EF68C391A660BD7272793F155C5B035B88D5499FA5F69BF`.

**S1 · G1 data audit: pass.** Source: the ECLS-K:2011 public-use file (18,174 children, 26,060 variables).
- **w\*:** spring kindergarten (X2). 11,548 children have complete parent and teacher scales; the threshold was 5,000.
- **w+:** spring of first grade (X4). 9,050 of those children have complete teacher scales.
- **Device task** (card sort and numbers reversed) present at w\* for 11,462 children.
- **Relative age:** birth month is present. Birth year is coarsened in the file and was resolved from entry age (§14), which puts 8,893 first-time kindergartners in the G3 birth window.
- **ADHD outcome:** the ADHD and ADD diagnosis items are suppressed at every wave. ADHD medication is released only for spring of first grade (271 yes, 76 no).
- Item-level data exist for parent items only, so the run is Variant B (scale level).

**S2 · Split.**

| | Train | Calibration | Test |
|---|---|---|---|
| All children | 10,839 | 3,672 | 3,663 |
| Complete parent and teacher scales at w\* | 6,876 | 2,341 | 2,331 |

**S3 · Fit.** It converged after the optimiser limit was raised (§14).
- n = 6,830; χ² = 4,505 on 64 df; CFI 0.898; RMSEA 0.101; SRMR 0.049.
- The uniqueness of the teacher interpersonal scale is at its lower bound (a Heywood case).
- **Loadings on the constructs:** teacher 0.66–0.94; parent 0.13–0.27; device 0.18–0.30.
- **Informant offsets:** parent 0.44; teacher 0.11; device 0.46.
- **Trait correlations** reach 0.92 (attention with self-control).
- **Observed parent–teacher correlations** (training set): attention .24, self-control .19, social .18, externalizing .28, internalizing .11. The mean correlation among teacher scales is .57.

**G2 · Missing teacher form: fail on G2c.**
- **Sample:** test set, n = 2,331. With full data, 259 children (11.1%) are referred.
- **Teacher form removed:** 229 confident rule-outs, 0 confident referrals, 2,102 "collect more".
- **G2a:** 1.9% (criterion ≤ 10%), pass.
- **G2b:** 97.8% (criterion ≥ 90%), pass.
- **G2c:** 9.8% (criterion ≥ 50%), **fail**.
- Teacher scales predicted from the parent and device reports correlate r = 0.22–0.42 with the observed ones.

**Not run, because the pipeline stops at the first failure:** G3, G4, G5, D1, and the product demo.

### What the failure means

1. **The parent-only mode is safe but not useful.** Without the teacher form, Concord abstains for 90% of children and almost never misses a referral. This is the honest consequence of parent–teacher agreement of r ≈ .1–.3 in these data, and it matches DSM-5's two-settings rule. It is not a coding error.
2. **There is a bigger risk for the remaining gates.** The fitted "consensus" is effectively the teacher's view: teacher loadings are about 0.8–0.9 with near-zero uniqueness, while parent loadings are about 0.2. A strong teacher halo (within-teacher r = .57) is absorbed by the highly correlated traits instead of by the teacher offset. G3–G5 would therefore be testing a consensus defined by the teacher, which is not what §4 describes.

### What is needed (decision for the user)

**Option A: a v2 pre-registration.** Make it a new frozen version and keep v1 on record.
- **Model:** identify each construct's consensus only from variance *shared across informants*, using a trifactor or bifactor structure. That means construct factors shared by both informants, plus a teacher general factor and a parent general factor with free loadings. Neither informant can then define the consensus.
- **G2 as a product rule:** no decision from a single setting. Without a teacher report the output is "collect teacher input", with a rule-out only when P ≤ 0.02 (G2a and G2b are kept). This change is informed by v1's test-set result, so the paper must label it post hoc.
- **Validation set:** v1 has already seen the test set's G2, so v2 needs a cohort it has never seen: the Millennium Cohort Study (UK; parent and teacher SDQ at ages 7 and 11). Access needs your registration with the UK Data Service.

**Option B: stop Concord here.** The G2 finding, that parent reports alone cannot support confident decisions, is reported as is.

### Ratings after run 1 (novelty / Q1 / patent)

| Level | Novelty | Q1 | Patent |
|---|---|---|---|
| Today | 4 | 2 (was 2.5: first gate failed, consensus is teacher-defined) | 3 (whom-to-ask claim untested) |
| As designed (v2) | 4.5 | 3.5 | 3.5 |
| If v2 gates pass, with external validation | 4.5 | 4 | 4 |

### Run 2: v2 confirmatory run (ECLS-K 1998–99, 21,409 children), stopped at G3

The v2 plan was frozen at 2026-11-01T09:58:14Z, before any 1998 file was opened. SHA-256: `071ECA32C839F824EB010C88DC9BEF79C81C833F51A9C48725D710E46D29CA0B`.

**G1-v2 · Data audit: pass.**
- w\* is spring kindergarten 1999: 16,987 children with complete parent and teacher scales.
- w+ is spring of first grade 2000: 12,684 children with teacher scales.
- 12,697 first-time kindergartners fall in the September 1992–August 1993 birth window.

**S3 · Fit: pass.** Converged; CFI 0.958, RMSEA 0.086, SRMR 0.096; no parameters at their bounds.
- Equal consensus loadings: 0.38–0.56.
- Teacher-style loadings: 0.32–0.80. The teacher halo now sits in its own factor instead of in the consensus.
- Parent-style loadings have mixed signs (−0.28 to 0.43).

**G2-v2 · Missing teacher form: pass.** Test set n = 3,377, of whom 200 are referred with full data.
- With the teacher form removed: 1,851 confident rule-outs, 1,526 "collect second setting", 0 referrals (the product rule).
- G2a: 0.0% (criterion ≤ 10%).
- G2b: 100% (criterion ≥ 90%).
- 55% of children receive a safe rule-out from the parent alone (descriptive).
- Teacher scales predicted from the parent report correlate r = 0.17–0.28 with the observed ones.

**G3 · Relative-age positive control: fail.** n = 5,024 first-time kindergartners in the window (calibration and test sets).
- **Teacher-minus-parent component:** β_TP = +0.0149 SD per month (SE 0.0043; one-sided p = 0.00025), i.e. the youngest children differ from the oldest by +0.16 SD. This replicates the teacher-specific relative-age effect.
- **Consensus:** β_C = +0.0169 SD per month, just as large.
- **Difference:** β_TP − β_C = −0.002 (95% CI −0.015 to +0.010). The frozen second criterion required it to be above 0, so it **fails**.
- **Descriptive:** the teacher-specific gradient is made up of an informant-wide shift (+0.016 per month) and an attention-specific gap (+0.020 per month).

**Not run, because the pipeline stops at the first failure:** G4, G5, D1, the ECLS-K:2011 development run, the demo, and the patent and manuscript drafts.

#### What run 2 means

- **Confirmed in an independent cohort:** safe abstention from a single setting.
- **Not confirmed:** the claim that localisation separates relative-age artefacts from pervasive traits.
  - The relative-age signal does appear in the teacher-specific component.
  - But younger children also show more problems in the consensus. Both settings see this, which is consistent with a real maturity difference.
  - The second G3 criterion silently assumed that parents show no relative-age gradient, and that assumption is false here. Changing the criterion now would be post hoc.

#### What is needed (decision for the user)

**A. v3.** Pre-register a corrected localisation control. For example: the teacher-minus-parent gradient is positive with one-sided p < 0.01, *and* the teacher's own gradient is larger than the parent's. G4 and G5 stay unchanged. It must be confirmed in a cohort that no version has seen: the Millennium Cohort Study (UK; parent and teacher SDQ; 1 September school cutoff) or Fragile Families. Both need the user's registration.

**B. Publish what holds.** v1 and v2 become a product or methods paper that reports its negative results, without the localisation and whom-to-ask claims. Q1 is unlikely.

**C. Stop Concord.**

#### Ratings after run 2 (novelty / Q1 / patent)

| Level | Novelty | Q1 | Patent |
|---|---|---|---|
| Today (G2 confirmed independently; G3 failed as frozen; G4 and G5 untested) | 4 | 2.5 | 3 |
| If v3 passes in an unseen cohort | 4.5 | 4 | 4 (US) |

A patent rating above 4 still needs an element that controls an instrument.

## 18. Product build (2026-11-01)

**What was built.** An offline web app, `app/`, delivered as one self-contained file: `app/dist/concord.html`, 287 KB. Its SHA-256 is in `app/dist/SHA256SUMS.txt`. It carries both validated v2 engines (ECLS-K:2011 and ECLS-K 1998–99), with their parameters and calibration in `engine-data.js` (220 KB).

**Features:**
- live assessment from any subset of informants;
- estimates for missing informants, with 80% ranges;
- the two-setting decision gate;
- the reconciled profile, consistency flag, informant-wide shift and construct gaps;
- the next best question with its informant;
- a guided adaptive session, plus a replay comparing Concord with fixed orders;
- privacy-preserving request and reply codes that carry scale scores only;
- export to a FHIR bundle, PDF (print) and case file;
- an About & validation page.

**Verification:**

| Check | Result |
|---|---|
| JavaScript vs Python engine (800 synthetic cases, both engines) | largest numeric difference 1.1 × 10⁻¹²; 0 mismatches in decisions, groups, guided-session stops and query orders (all three policies) |
| Same check in the browser (Chromium pane) | PASS |
| Browser QA | the four example cases, the guided session, replay, the request → reply → import round trip, the FHIR bundle (24 resources), both engines, and desktop and phone layouts all behave as specified, with no console errors |

**Replays** reproduce the validated behaviour: in 2011 Concord opens with teacher questions, and in 1998 with parent questions.

**Drawings and figures.** Seven patent drawings (FIG. 1–7, black line art with reference numerals) and three manuscript figures, in `drafts/figures/`.

**Effect on the ratings.** A working embodiment supports the patent (reduction to practice, enablement) and gives the paper a software supplement. The honest ratings stay at **4.5 / 4 / 4 (US)**: they rest on the validated claims (§17.4), not on the app.

## 17. v3 results, and the v3.1 replication plan (frozen before any fall-kindergarten gate was computed)

### 17.1 v3 results (frozen at 2026-11-01T10:11:16Z; SHA-256 B653A3FC…)

| Gate | ECLS-K:2011 | ECLS-K 1998–99 |
|---|---|---|
| G2-v2 | pass (reported): 0.7% unsafe rule-outs, 99.8% agreement | pass (confirmed in run 2) |
| G3, corrected | **fail** (confirmatory): β_TP = +0.0055 SD per month, p = 0.14 | pass (post hoc): +0.0149 SD per month, p = 0.00025 |
| G4, amended | **pass** (confirmatory) | **pass** (confirmatory) |
| G5 | **fail** (confirmatory): OR 1.08 (95% CI 0.71–1.65) | **pass** (confirmatory): OR 1.92 |

**G4 in detail.**

| Cohort | Concord | Teacher-first | Parent-first | Difference vs best fixed order (95% CI) | G4a |
|---|---|---|---|---|---|
| ECLS-K:2011 | 5.74 queries | 5.98 | 8.43 | −0.24 (−0.29 to −0.20) | 98.4% |
| ECLS-K 1998–99 | 4.86 queries | 6.46 | 4.92 | −0.057 | 95.5% |

Agreement with the full-data decision is ≥ 99.9% for Concord in both cohorts. The best fixed order differs between the cohorts (teacher-first in 2011, parent-first in 1998). Concord matched or beat it in both without knowing which informant is better in advance.

**G5 in detail.** In 1998, flagged children flipped decisions in 11.7% of cases against 6.0% for unflagged children. In 2011 the rates were 9.8% against 8.1%.

**D1 (descriptive).** AUC for ADHD prescription in spring of first grade (2011):

| Source | AUC |
|---|---|
| Concord | 0.78 |
| Parent only | 0.75 |
| Teacher only | 0.75 |

In 1998 the outcome (Ritalin at grade 5) has only 27 positives: teacher 0.76, Concord 0.68, parent 0.62.

### 17.2 v3.1: one pre-registered replication per failed claim

Fall kindergarten (wave 1) has not been used for any gate in either cohort. Both replications use the fall-K wave, with criteria unchanged.

- **G3-R.** The corrected G3 (β_TP > 0, one-sided p < 0.01), computed at fall K. The sample is first-time kindergartners in the birth window with complete parent and teacher scales at fall K, from the calibration and test sets.
  - In 2011 it replicates the spring-K failure.
  - In 1998 it is the *first confirmatory* test of the corrected criterion, because the spring-K test there was post hoc.
- **G5-R.** The G5 criteria (adjusted OR ≥ 1.5 with CI lower bound above 1, and G5b) applied to the fall-K certificate, against decision flips from fall K to spring of first grade (a new teacher, as in G5). The fall-K model is fitted on train and calibrated on calibration. The spring-of-first-grade model is the one already fitted on train in v3.
- **Claim rule.** A product claim counts as supported if, in each cohort, its confirmatory test passed, or its original test failed and this pre-registered replication passed. Every test is reported, including the failures. Any claim that does not meet the rule is removed from the paper's and the patent's claim set and reported as not confirmed.

### 17.3 v3.1 results (frozen at 2026-11-01T10:15:45Z; SHA-256 78273A01…)

| Replication | ECLS-K:2011 | ECLS-K 1998–99 |
|---|---|---|
| G3-R (fall K) | **pass**: β_TP = +0.0121 SD per month, one-sided p = 0.0085, n = 3,468 | **pass**: +0.0163 SD per month, p = 6 × 10⁻⁵, n = 5,181 |
| G5-R (fall K → spring of grade 1) | **fail**: OR 1.13 (0.76–1.68), n = 3,071 | **pass**: OR 1.77 (1.22–2.59), n = 4,428 |

G5b (subgroup calibration of the flag) passed in all four G5 tests.

### 17.4 Claim status under the frozen claim rule

| Product claim | Evidence | Status |
|---|---|---|
| Single-setting input never yields a referral, and its rule-outs are safe | G2: 0.0% and 0.7% unsafe rule-outs; 100% and 99.8% agreement | **supported** |
| Choosing whom to ask matches or beats the better fixed informant order | G4 passed in both cohorts. The better fixed order differs between them; against the wrong one, Concord needs 25–32% fewer queries | **supported** |
| The teacher-minus-parent component recovers the known relative-age effect | 1998 confirmatory pass (fall K). 2011 spring K failed; the pre-registered fall-K replication passed | **supported**, with the 2011 spring-K failure disclosed |
| The certificate is calibrated and equitable across sex × race subgroups | G5b passed in 4 of 4 tests | **supported** |
| A flagged certificate predicts decision instability | 1998 passed twice (OR 1.92, 1.77); 2011 failed twice (OR 1.08, 1.13) | **not supported**: cohort-dependent; removed from the claims |

**Descriptive outputs.**
- **D1.** In 2011, Concord's reconciled index predicts ADHD prescription in spring of grade 1 better than either informant alone: AUC 0.78 (0.72–0.84) against 0.75 for the parent and 0.75 for the teacher. In 1998 the outcome (Ritalin at grade 5) has only 27 positives and is too small to interpret.
- **Query order adapts by cohort.** In 2011 Concord starts with four teacher scales. In 1998 it starts with four parent scales, because teacher scales there are dominated by the teacher's general rating style.

### 17.5 Ratings after v3.1 (novelty / Q1 / patent)

| Level | Novelty | Q1 | Patent |
|---|---|---|---|
| Now: four of five product claims supported across two national cohorts, with every failure disclosed | **4.5** | **4** | **4** (US) / 3.5 (India) |

- **Q1 = 4** assumes the manuscript limits itself to the supported claims and reports the full pre-registration history. Reviewers will see v1 → v3.1 as staged development and will look for this transparency.
- **Patent = 4** rests on the inventive step that G4 confirmed in both cohorts (choosing whom to ask, plus the cross-setting product rule). It assumes a professional search finds no blocking art.
- **India is 3.5** because of the Section 3(k) risk. The device-task and privacy embodiments in the claims are the mitigation.

## 16. Version 3 amendments

v3 was frozen before G3–G5 were computed on ECLS-K:2011 and before G4–G5 were computed on ECLS-K 1998–99.

### 16.1 Why

- **G3.** Run 2's G3 failed on a clause that compared the teacher-minus-parent gradient with the consensus gradient. That clause quietly assumed parents see no relative-age effect. The assumption is false, and it is not part of the product claim.
- **G4a.** Reviewing the gates that never ran, for the same kind of hidden assumption, found one more problem. G4a counted children whose full-data decision is not confident as controller failures. No controller can produce a confidence the full data do not support, so G4a also mixed controller efficiency with the decision thresholds.

### 16.2 Amendments

- **G3, corrected (post hoc: motivated by run 2's result).** Passes if the teacher-minus-parent component's relative-age slope is β_TP > 0 with one-sided p < 0.01. In other words, the teacher's own relative-age gradient exceeds the parent's. The comparison with the consensus gradient becomes descriptive.
- **G4a, amended (pre-data: no G4 result has been computed on any cohort).** Take the children whose full-data decision is confident: a referral under the product rule, or a rule-out. At least 85% of them must reach that same decision under Concord within at most 50% of their available queries. The fraction of children with a confident full-data decision is reported.
- **Unchanged:** G2-v2, G4b and G5.
- **Stopping rule** (user instruction, 2026-11-01):
  - Every gate is run and reported.
  - A failure is diagnosed. Where a principled fix exists, it becomes a new frozen amendment, confirmed only on data the failed analysis did not use.
  - The pipeline stops only on a failure that has no honest fix.

### 16.3 Cohort roles

| Gate | ECLS-K:2011 | ECLS-K 1998–99 |
|---|---|---|
| G2-v2 | reported: v1 computed a different G2 on these children | confirmed in run 2 |
| G3, corrected | **confirmatory**: never computed | post hoc: the criterion was chosen after seeing this result |
| G4, amended | **confirmatory** | **confirmatory** |
| G5 | **confirmatory** | **confirmatory** |

The paper and patent claim a product property only if it passes in a cohort where that gate is confirmatory.

### 16.4 Ratings before the v3 run (novelty / Q1 / patent)

| Level | Novelty | Q1 | Patent |
|---|---|---|---|
| Today | 4 | 2.5 | 3 |
| If every confirmatory v3 gate passes | 4.5 | 4 | 4 (US) |

## 15. Version 2 plan (frozen before the validation cohort was opened)

v2 was written after run 1. Its changes are informed by run 1's results, including the G2 result on the v1 test set, so every change below is **post hoc** and the paper will say so. The confirmatory test therefore uses children that neither v1 nor v2 has seen.

### 15.1 Changes from v1

**Model: the consensus comes only from variance shared across informants.** For scale j of informant s on construct k:

x_j = λ_j · θ_{k(j)} + γ_j · g_{s(j)} + ε_j

- θ ~ N(0, Φ): the consensus constructs, which may correlate with one another.
- g_P, g_T, g_D ~ N(0, 1): one general factor per informant (that informant's overall rating style). They are independent of θ and of each other, and their loadings γ_j are free. The device factor gets one shared loading because it has only two scales.
- **Equal informant weight:** for every construct, the primary parent scale and the primary teacher scale (the Social Rating Scale pair) get the *same* consensus loading λ_k. Neither informant can define the consensus.
- Extra scales get free consensus loadings: teacher attentional focus and inhibitory control, and the device tasks.
- Within the teacher, scales for the same construct may have correlated uniquenesses (the attention pair and the self-control pair).
- The sign of each g_s is fixed so that its loadings sum to a positive number, which makes a positive g_s mean "this informant rates everything as more problematic".

**G2 becomes a product rule.** Input from a single setting never produces a referral: a would-be referral is replaced by "collect input from the second setting". A rule-out is still allowed at P ≤ 0.02. G2a and G2b are kept. G2c is dropped, and this is post hoc. The same rule applies inside every G4 policy.

**Cohorts:**
- *Confirmatory:* the ECLS-K 1998–99 kindergarten–8th grade public-use file (NCES; free download, no registration; independent children).
- *Development:* ECLS-K:2011 (already seen). Its v2 results are reported as development only.

**Scales:**
- Each cohort uses whichever frozen scales it provides.
- 1998 is expected to have the five parent and five teacher Social Rating Scale scales. It is not expected to have teacher attentional focus or inhibitory control, or kindergarten device tasks.
- Scales are mapped to constructs by label: approaches to learning → ATT; self-control → SC; social interaction or interpersonal → SOC; impulsive/overactive or externalizing → EXT; sad/lonely or internalizing → INT.

### 15.2 Confirmatory analysis (ECLS-K 1998–99)

- **G1-v2:** the same criteria (a)–(e) as v1 and the same w\* rule, applied to the 1998 file.
  - G3's birth window is September 1992–August 1993. If the birth year is coarsened, it is resolved as in v1.
  - **D1 outcome:** the first available of: an ADHD diagnosis; ADHD medication; a diagnosis of an attention or learning problem; special education or an IEP.
- **Split:** 60/20/20 by child, seed 20261102. Fit on train, calibrate on calibration, run gates on test. G3 and G5 use calibration and test together. Everything else is as in v1 (§5.4, §7).
- **Gates, in order, stopping at the first failure:**
  - **G2-v2:** with the teacher form removed, (a) at most 10% of full-data referrals get a confident rule-out, and (b) at least 90% of confident decisions agree with the full-data point decision.
  - **G3, G4, G5:** criteria unchanged from §7. G4 uses the product rule in every policy.
- **Descriptive:** D1, D2 and D3 as in §7.

### 15.3 Development analysis (ECLS-K:2011)

The same v2 code and gates are run on ECLS-K:2011 after the confirmatory run and reported as development. They cannot rescue a confirmatory failure.

### 15.4 After the gates

If every confirmatory gate passes:
- the product demo is built from the ECLS-K:2011 v2 model, which keeps public-domain parameters and has the device tasks;
- a provisional patent specification and a Q1 manuscript are drafted for the user to file and submit.

If a confirmatory gate fails, the pipeline stops and reports, as in v1.

### 15.5 Ratings before the v2 run (novelty / Q1 / patent)

| Level | Novelty | Q1 | Patent |
|---|---|---|---|
| Today | 4 | 2 | 3 |
| If every v2 confirmatory gate passes | 4.5 | 4 | 4 (US) / 3.5–4 (India) |

A patent rating above 4 still needs an element that controls an instrument (§10).

## 14. Deviations log

*(Append-only. Each entry gives the date, what changed, why, and whether it was decided before or after outcomes were seen.)*

**2026-11-01 · D1 outcome (decided before any outcome was analysed).** The ADHD and ADD diagnosis items are suppressed (code −2 for every child at every wave), and so is ADHD medication at every wave except spring of first grade. D1 therefore uses parent-reported ADHD prescription medication in spring of first grade (P4MEDHD = 1), one year after w\*. Coding: "not applicable" (−1, no ADHD diagnosis) counts as no; −7, −8 and −9 count as missing. The paper loses a diagnosis-level clinical anchor, and medication is a narrower outcome than diagnosis. This is recorded as a paper risk.

**2026-11-01 · G3 birth window, implementation (decided before G3 was computed).** The public-use file codes birth year as 1 = 2003/2004 and 2 = 2005/2006, not as calendar years. A child's year is resolved from birth month and age at kindergarten entry (X1AGEENT, in months), taking entry as 1 September 2010: the candidate year whose implied birth date is closest is chosen. Children without a valid entry age are excluded from G3. The G3 criteria themselves are unchanged.

**2026-11-01 · G7.** Item-level responses are released for some parent items (P1SS\*) but not for the teacher Social Rating Scale items. G7 needs item-level data from at least two informants, so it is not run. The design runs as Variant B (scale-level).

**2026-11-01 · S3 optimiser limit (technical; no outcomes involved).** The first wave-2 fit stopped at L-BFGS-B's default limit of 15,000 function evaluations without converging. The limits were raised to 20,000 iterations and 400,000 evaluations, and the model, data and criteria are unchanged. The first fit is recorded as a fact here: teacher scales loaded 0.79–0.94 on the constructs, parent scales 0.13–0.27, the teacher interpersonal uniqueness sat at its lower bound, and CFI was about 0.90.

**2026-11-01 · v2 D1 outcomes (decided before any v2 gate or association was computed).** The §15.2 preference order was applied, after checking only which items are released.
- *ECLS-K 1998:* every ADHD and "activity" diagnosis item is suppressed. The first available item is ADHD medication: "taking Ritalin", spring of grade 5 (P6TKRTLN; 82 yes). Coding: −1 (no prescription medicine) and 2 count as no; −7, −8 and −9 count as missing.
- *ECLS-K:2011:* P4MEDHD, as in v1.
- In the 1998 file, birth year is a real calendar year, so no year resolution is needed.

**2026-11-01 · v4 audit (no microdata used).** An audit of committed artefacts found that the v2 gate tests whether two forms were completed rather than whether two settings show concern, along with the other points in §19. The v4 gate thresholds below were chosen after seeing how the fitted parameters behave on constructed inputs and in model-world simulation, and before any v4 analysis of real children. The earlier runs by the repository's author did use these cohorts, so V1–V8 are not blind to the cohorts.

## 19. Version 4: audit corrections and plan (frozen before any v4 analysis of real data)

The full audit is in `REFINEMENT_v4.md`, reproducible with `pipeline.py audit-v4`.

### 19.1 Corrections to §17.4

| §17.4 claim | §17.4 status | Corrected status |
|---|---|---|
| Single-setting input never yields a referral | supported | True by construction: it is a rule in the code, not a finding |
| Its rule-outs are safe | supported | Agreement with the model's own full-data decision only. Untested against an independent outcome (V1) |
| Choosing whom to ask matches or beats the better fixed order | supported | Supported, at 4.0% and 1.2% fewer scales, with more informant contacts. The order is static per cohort |
| Teacher-minus-parent recovers the relative-age effect | supported | 1998 yes. 2011 does not survive correction for two looks (0.0085 against 0.005). School clustering untested (V5) |
| Certificate is calibrated and equitable across subgroups | supported | Flag rates are near 10% by construction, and noise passes the same test in most simulations. Equity untested (V6) |
| Flag predicts decision instability | not supported | Unchanged |
| New: decisions do not depend on the reference cohort | not stated | Not supported in the model world: 66% same decision (V4) |

The ratings in §17.5 rested on those statuses and are withdrawn. `REFINEMENT_v4.md` gives a revised judgement.

### 19.2 Gate v4 (`concord/engine_v4.py`)

For each setting s in {parent, teacher}, C_s is the mean z over that setting's observed ABI scales, rescaled to unit variance under the fitted model's marginal covariance. Constants are fixed a priori: *elevated* is C_s ≥ Φ⁻¹(0.75), *high* is C_s ≥ Φ⁻¹(0.90), and the minimum is two human-rated ABI scales.

- **refer:** P ≥ 0.80 and both settings elevated.
- **rule_out** (displayed "No referral indicated for now"): P ≤ 0.02, no setting high, and at least two human-rated ABI scales.
- **review:** both settings have ABI scales, and either P ≥ 0.80 without both elevated, or one setting is high while the other is not elevated. A rule-out or refer condition above takes precedence where it applies. A controller stops on review only once both settings' available ABI scales are in.
- **indeterminate:** all available scales are in and none of the above holds.
- **collect_more:** otherwise.

The v2 model parameters are unchanged. The response-dependent controller (`simulate_v4`, policy `voi`) is not adopted unless V3 passes.

### 19.3 Real-data gates (`concord/gates_v4.py`)

**Setting.** Both ECLS-K cohorts, with the frozen v3 and v3.1 parameters and the existing splits. Evaluation uses the calibration and test sets with complete parent and teacher scales in spring kindergarten. Confidence intervals use a bootstrap of schools (1,000 resamples, seed 20261105). **Anchor outcome:** in spring of grade 1, a later teacher's composite is in their top decile (C_T ≥ Φ⁻¹(0.90) under the grade-1 model). Children with the same teacher ID in both waves are excluded from the anchor. Each gate must pass in both cohorts to support its claim. Every gate is run and reported.

| Gate | Question | Pass criterion |
|---|---|---|
| **V1** | Are parent-only rule-outs safe against the anchor? | Upper 95% limit of the risk ratio, v4 parent-only rule-outs vs all children, below 0.75 |
| **V2** | Does the new gate move the right children? | Children moved from v2 rule-out to review have a higher anchor rate than those kept as rule-out (risk ratio CI above 1), **and** children moved from v2 refer to review have a lower rate than those kept as refer (risk ratio CI below 1) |
| **V3** | Is the adaptive controller worth adopting? | Against the better one-informant-first order, chosen on calibration and tested on test: `voi` with switch cost 2 uses fewer scales by more than 2 × SE, at most 0.5 more contacts, and an anchor rate in rule-outs at most 1 percentage point higher. Otherwise one-informant-first or the static order stays |
| **V4** | Do the two engines agree on real children? | Same v4 decision in at least 85%, on shared scales, for both cohorts' children. Expected to fail; a failure means one reference per population and no claim of portability |
| **V5** | Does relative age survive? | Teacher-minus-parent slope with school-clustered SE, one-sided p below 0.005 at either wave (two looks) |
| **V6** | Are decisions comparable across subgroups? | In sex × race groups of at least 200: largest to smallest refer rate at most 2.0, and anchor rates in rule-outs within 5 percentage points. The raw teacher-minus-parent mean per group is reported |
| **V7** | Descriptive | Complete-case share by race; decision shares weighted and unweighted |
| **V8** | Descriptive | Loadings refitted per sex and race group; refit with non-negative style loadings |

**Limits.** These gates use the same cohorts as earlier work, and the anchor is a rating and not a diagnosis. The Millennium Cohort Study or Fragile Families remains the independent test. No threshold changes after data are seen. A deviation goes in §14.

### 19.4 Known product gap outside these gates

Clinics do not have ECLS-K scale scores. No crosswalk from SNAP-IV, Vanderbilt or Conners exists, and building one needs a linking study. Until then the app is a demonstrator.

### 19.5 Deviations from the frozen v4 plan

**2026-11-01 · Same-teacher exclusion (technical; fixed before any v4 gate or anchor rate was computed).** A preflight on the re-extracted files found that the 2011 public file suppresses teacher IDs as -2. The frozen code compared IDs as text, so it would have treated -2 and -2 as the same teacher and dropped most of the 2011 anchor. Only known IDs now count as a match. Consequence: same-teacher pairs can be excluded in 1998 only. In 2011 a child who kept the same teacher in both years stays in the anchor, which could make the anchor less independent there. The criteria are unchanged.

### 19.6 v4 results (2026-11-01)

Gates ran on commit `4169182` (first pushed as `045b452`; the hash changed when co-author lines were removed from the commit messages), with the plan frozen and pushed first. Full numbers are in `outputs/v4/`. The discussion and the post-hoc breakdown are in `REFINEMENT_v4.md`.

| Gate | Question | ECLS-K:2011 | ECLS-K 1998–99 | Claim |
|---|---|---|---|---|
| **V1** | Are parent-only rule-outs lower-risk for the later-teacher anchor? | **Pass**: risk ratio 0.36 (0.26–0.47) | **Pass**: 0.64 (0.55–0.72) | supported, with the caveat below |
| **V2** | Does the new gate move the right children? | **Pass**: moved from rule-out, 3.2× (1.7–5.0); moved from refer, 0.57× (0.27–0.96) | **Pass**: 9.9× (6.5–14.6); 0.36× (0.11–0.66) | supported |
| **V3** | Adopt the adaptive controller? | **Fail**: −0.73 scales (SE 0.05), +1.28 contacts | **Fail**: −0.06 scales (SE 0.01), +0.66 contacts | not adopted |
| **V4** | Do the two engines agree? | **Fail**: 63% same decision | **Fail**: 64% same decision | not supported |
| **V5** | Relative age, school-clustered, corrected for two looks | **Fail**: best p = 0.0081 | **Pass**: best p = 8 × 10⁻⁵ | 1998 only |
| **V6** | Comparable decisions across subgroups? | **Fail**: refer ratio 10.3; anchor in rule-outs 1.9–18.8% | **Fail**: refer ratio 5.7; anchor in rule-outs 0.8–8.2% | not supported |

V3's frozen consequence applies: the adaptive controller is not adopted. Because the static joint order also exceeds the contact limit, the product default becomes the better one-informant-first order for each reference cohort. A claim counts as supported only if it passes in both cohorts.

The plan was not externally registered before the run. An OSF filing now would be retrospective, and the pushed commit is the only external timestamp.

## 20. Version 5 plan (frozen before any v5 outcome was computed)

### 20.1 Why

v4 left three problems that the data in hand can address. Its anchor was a teacher rating, so it could not separate need from rater bias. Its horizon was one year. Its two reference engines disagreed. Only the overall distribution of each candidate outcome was inspected before this freeze, never against a decision or a subgroup.

The gate, thresholds, v3 parameters and splits are unchanged (§19.2). ADHD diagnosis items remain suppressed in both files, so no gate here is a clinical validation. These cohorts have been used before, so this is not an independent test.

### 20.2 Anchors (`concord/gates_v5.py`)

Evaluation set as in §19.3. Intervals resample schools (1,000 resamples, seed 20261107).

| Anchor | Definition | Role |
|---|---|---|
| **parent** | Spring grade 1 parent composite in the top decile (C_P ≥ Φ⁻¹(0.90), grade-1 model) | primary |
| **academic** | Mean rank-normal reading and maths IRT scale score, spring grade 1, in the bottom decile of training. Directly assessed, no rater | primary |
| **grade5_teacher** | Grade 5 teacher mean rank-normal ATT, SC and EXT in the top decile of training. Four-year horizon | secondary |
| **disability** | Parent-reported disability at any later wave, excluding children already reported at baseline (2011 spring K; 1998 fall K). Broad: not specific to ADHD | secondary |
| **iep** | 1998 only: school-record IEP at a later wave, excluding spring K IEP | descriptive |
| **direct_executive_function** | 2011 only: grade 1 card sort and numbers reversed, bottom decile. Not age-normed | descriptive |
| **teacher** | The v4 anchor, for comparison | descriptive |

### 20.3 Gates

Each must pass in both cohorts. Academic scores and age also reflect schooling and family resources, so the academic anchor is not a pure measure of neurodevelopmental need.

| Gate | Question | Pass criterion |
|---|---|---|
| **W1** | Are full-data rule-outs lower risk on outcomes not from a teacher? | Rule-outs vs all children: upper 95% limit of the risk ratio below 0.75, on parent and on academic. Grade 5 teacher is reported the same way as a separate result |
| **W2** | Does the gate move the right children on those outcomes? | On parent and on academic: moved from v2 rule-out to review vs kept as rule-out, risk ratio CI above 1; moved from v2 refer to review vs kept as refer, risk ratio CI below 1 |
| **W3** | Does the subgroup gap in rule-outs persist without a teacher outcome? | In sex × race groups of at least 200: anchor rates in rule-outs within 5 percentage points, on parent and on academic. A failure with a similar pattern to the teacher anchor points away from teacher rater bias alone; narrowing points toward it. Neither proves a cause |
| **W4** | Can one pooled reference replace the two engines? | A model on the ten shared scales, with non-negative style loadings, trained on both training sets. All of: (a) balance: parent-only and teacher-only each explain 30–70% of decision-variable variance; (b) on teacher and parent anchors, against each cohort's own engine on the same scales, share of later-high children in rule-outs at most 2 points higher and referral precision at most 5 points lower; (c) transport: models trained on one cohort alone reach the same decision on at least 85% of each cohort's children |

### 20.4 Ratings

Ratings are judgement and follow the evidence; they are not targets to be met by wording. Whatever these gates show, the following remain outside the data here and limit the ratings: an independent cohort, a clinical diagnosis as anchor, a validated crosswalk from a clinical instrument, a professional prior-art search, and, for a patent rating above 4, an element that controls an instrument (§10).

### 20.5 v5 results (2026-11-01)

Gates ran on commit `bf675a0`, with the plan frozen and pushed first. Numbers are in `outputs/v5/`.

| Gate | ECLS-K:2011 | ECLS-K 1998–99 |
|---|---|---|
| **W1**, rule-out risk ratio, parent anchor | **Pass**: 0.31 (0.25–0.38) | **Pass**: 0.26 (0.21–0.31) |
| **W1**, academic anchor | **Pass**: 0.40 (0.33–0.48) | **Pass**: 0.51 (0.45–0.58) |
| **W1**, grade 5 teacher anchor | **Pass**: 0.50 (0.41–0.59) | **Pass**: 0.55 (0.46–0.63) |
| Later disability (secondary, broad) | Not below 0.75: 0.72 (0.66–0.78) | Not below 0.75: 0.88 (0.85–0.91) |
| **W2**, parent and academic | **Fail**: parent passes both arms; academic passes neither | **Fail**: rule-out arm passes on both; refer arm passes on neither |
| **W3**, subgroup range in rule-outs | **Fail**: parent 0.7–10.1%; academic 1.7–7.8% (teacher anchor 1.9–18.8%) | **Fail**: parent 1.9–7.6%; academic 2.7–8.8% (teacher anchor 0.8–8.2%) |
| **W4**, one pooled reference | **Fail overall**: parent-only 51%, teacher-only 28% (balance fails); anchor comparison fails on the 2011 teacher anchor; transport passes, models trained on either cohort reach the same decision on 97% of children | |

The refer arm of v4's V2 did not hold across outcomes. In 1998, children moved from refer to review had a later parent-high rate of 70%, against 65% for those kept. They look low on the teacher's anchor and high on the parent's, so their disagreement persists by rater. That supports sending them to review, and does not show they are lower need.

## 21. Version 6 plan: cross-cohort validation (frozen before any v6 outcome was computed)

### 21.1 Why

Only open data can be used, and a search found no open independent cohort: ECLS-K:2024 is not on the NCES data products page. The strongest remaining test is across the two cohorts, about 12 years apart.

### 21.2 Method (`concord/gates_v6.py`)

Fit the ten-scale, non-negative-style model on one cohort's training set, including its raw-score reference. Apply it unchanged to the other cohort's calibration and test children with complete spring-kindergarten reports, using gate v4. Do this in both directions. Intervals resample schools (1,000 resamples, seed 20261108). Anchors are those of §20.2, with outcome definitions taken from the target cohort.

### 21.3 Gates

Each must pass in both directions.

| Gate | Question | Pass criterion |
|---|---|---|
| **X1** | Are rule-outs lower risk in the other cohort? | Upper 95% limit of the risk ratio below 0.75 on teacher, parent, academic and grade 5 teacher anchors |
| **X2** | Are referrals informative in the other cohort? | Lower 95% limit of referral precision above twice the base rate, on teacher and parent anchors |
| **X3** | Does the raw-score reference transfer? | Share of target children at or above the "high" level (nominally 10%) within 7–13%, for parent and for teacher |
| **X4** | Does the decision depend on which cohort trained the model? | Same decision as the model trained on the target cohort for at least 85% of children |

### 21.4 Limits

These are the same national study design and instruments, in the same country, and the children are not new to this project. W4 already showed about 97% agreement with a similar construction, so X4 is not a blind test. No gate here uses a clinical diagnosis. This is internal-external validation and does not replace a truly independent cohort.

### 21.5 v6 results (2026-11-01)

Gates ran on commit `32eb6bb`, with the plan frozen and pushed first. Numbers are in `outputs/v6/`.

| Gate | Trained on 2011, tested on 1998 | Trained on 1998, tested on 2011 |
|---|---|---|
| **X1**, rule-out risk ratio | **Pass**: parent 0.21, teacher 0.32, academic 0.42, grade 5 teacher 0.45 | **Pass**: parent 0.16, teacher 0.33, academic 0.49, grade 5 teacher 0.45 |
| **X2**, referral precision | **Pass**: parent 71% (base 10%), teacher 51% (base 9%) | **Pass**: parent 83% (base 8%), teacher 53% (base 13%) |
| **X3**, share at "high" (nominal 10%) | **Pass**: parent 11.2%, teacher 10.1% | **Pass**: parent 8.3%, teacher 10.5% |
| **X4**, same decision as a model trained on the target | **Pass**: 95.5% | **Pass**: 95.7% |

Every gate passed in both directions. §21.4's limits apply. Prior art for "and" and "or" informant rules exists in the research literature; `REFINEMENT_v4.md` gives the revised ratings.

## 22. Version 7 plan: benchmark against simple rules (frozen before any v7 outcome was computed)

### 22.1 Why

No earlier gate asked whether the reconciled index beats simple combinations of the same ratings. Reviewers and examiners will ask, and "and" and "or" informant rules are published. This test decides how much of the claimed novelty is earned.

### 22.2 Method (`concord/gates_v7.py`)

The setting is that of §21: train on one cohort, test on the other's calibration and test children, in both directions. Intervals resample schools (1,000 resamples, seed 20261109).

**Concord score:** posterior mean of the decision variable from the ten-scale model.

**Baselines,** all from the same source model's setting composites unless stated: `mean_both` (mean of C_P and C_T); `and_rule` (minimum); `or_rule` (maximum); `parent_only`; `teacher_only`; `logistic` (a logistic regression on the ten scales, fitted on the source cohort's training children to predict that anchor, which Concord never sees).

**Anchors:** teacher, parent, academic and grade 5 teacher (§20.2). **Metrics:** AUC, and capture (share of anchor-positive children among the top 10% of scores). A win or a loss is a paired difference beyond 2 × SE.

### 22.3 Gates

Each must pass in both directions.

| Gate | Question | Pass criterion |
|---|---|---|
| **Y1** | Does Concord beat the simple average? | AUC win over `mean_both` on at least 3 of 4 anchors |
| **Y2** | Does it hold up against a supervised baseline that learns the outcome? | AUC loss to `logistic` on at most 1 of 4 anchors |
| **Y3** | Does it find more later-high children? | Capture win over each of `mean_both`, `and_rule` and `or_rule` on at least 3 of 4 anchors |

If Y1 and Y3 fail, the honest conclusion is that simple rules do as well on these outcomes, and the value of the engine is limited to what they cannot provide, such as handling missing informants and showing where reports disagree. The ratings and claims would then fall, not rise.

### 22.4 v7 results (2026-11-01)

Gates ran on commit `b6cd52a`, with the plan frozen and pushed first. Numbers are in `outputs/v7/`.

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

Every gate failed in both directions. As §22.3 says, the ratings and claims fall. The simple average becomes the reference score. `REFINEMENT_v4.md` gives the revised ratings.

## 23. Version 8 plan: disagreement as a signal, and the gate on a simple score (frozen before any v8 outcome was computed)

### 23.1 Why

v7 made the simple average the reference score. Two questions decide what, if anything, Concord adds to it: does the size of the disagreement between informants carry signal beyond their average, and does the evidence gate add value on a simple score?

### 23.2 Method (`concord/gates_v8.py`)

The setting is that of §21 and §22: built on one cohort, tested on the other, both directions, the same four anchors (teacher, parent, academic, grade 5 teacher), school-clustered bootstrap (1,000 resamples, seed 20261110). C_P and C_T are the setting composites. The average is (C_P + C_T) / 2 and the gap is |C_P − C_T|.

**Simple tiers.** The cuts are the source training cohort's 50th (rule-out) and 95th (refer) percentiles of the average. These two percentiles are fixed in advance; they were chosen to sit near the existing gate's rule-out share, with a referral tier above it.

- **Plain tiers:** refer at or above the upper cut, rule out at or below the lower cut, otherwise indeterminate.
- **Simple gate:** the v4 logic with the same cuts. Refer needs both settings elevated. Rule-out needs neither setting high. Review applies when the average is at the upper cut without both elevated, or one setting is high and the other is not elevated.

**Signal.** Logistic models on [average] and on [average, gap], fitted on the source cohort for each anchor and scored on the target.

### 23.3 Gates

Each must pass in both directions.

| Gate | Question | Pass criterion |
|---|---|---|
| **Z1** | Does disagreement carry signal beyond the average? | AUC win for [average, gap] over [average] on at least 3 of 4 anchors |
| **Z2** | Does the gate move the right children on a simple score? | On at least 3 of 4 anchors, children moved from plain rule-out to review have a higher rate than those kept (CI above 1); and on at least 3 of 4, children moved from plain refer to review have a lower rate than those kept (CI below 1) |
| **Z3** | Can the simple gate replace the model gate? | Later-high share in rule-outs is worse than the model gate's by more than 2 × SE on at most 1 of 4 anchors |

### 23.4 Limits

[average, gap] spans a weighted mix of and-rule and or-rule scores, because max = average + gap / 2 and min = average − gap / 2. So a Z1 pass would show a learned mix of published rule types does better than the average; it would not by itself be a new kind of method. v5's W2 already suggests Z2's refer arm may fail. Outcomes are ratings and test scores, not diagnoses.

### 23.5 v8 results (2026-11-01)

Gates ran on commit `fe2a378`, with the plan frozen and pushed first. Numbers are in `outputs/v8/`.

| Gate | 2011 → 1998 | 1998 → 2011 |
|---|---|---|
| **Z1**, disagreement adds signal (AUC gain on 3 of 4 outcomes) | **Pass**, but tiny: +0.001 to +0.008 | **Pass**, but tiny: +0.003 to +0.006 |
| **Z2**, gate moves the right children on a simple score | **Fail**: rule-out arm 0 of 4 (only 4–7 children moved); refer arm 1 of 4 | **Fail**: rule-out arm 0 of 4 (5–9 moved); refer arm 1 of 4 |
| **Z3**, simple gate not worse than the model gate on rule-outs | **Pass**: worse on 0 of 4 | **Pass**: worse on 0 of 4 |

The simple gate refers 4.1–4.4% of children against 1.0–1.3% for the model gate, and its referrals hold 13–27% of later-high children against 3–9%. The simple average with tiers and a review label becomes the recommended default. The new paper is `drafts/manuscript_v2_simple_vs_latent.md`; `drafts/patent_instrument_control_addendum.md` is a prophetic patent direction, not a result.
