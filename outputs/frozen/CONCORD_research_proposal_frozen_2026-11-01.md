# Concord: a cross-informant consistency engine for neurodevelopmental assessment

- **Version:** v1, 2026-11-01. Concord is a working name.
- **Status:** the plan was frozen before any data were accessed. The frozen copy and its SHA-256 hash are in `outputs/frozen/`. Results go in §13 and deviations in §14, both appended later.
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

*(Appended by the pipeline.)*

## 14. Deviations log

*(Append-only. Each entry gives the date, what changed, why, and whether it was decided before or after outcomes were seen.)*
