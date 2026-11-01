> **CONFIDENTIAL. Draft for patent-agent review. Do not disclose before filing.**
> No public disclosure has occurred as of 2026-11-01: the repository is private, and nothing has been published or presented.
> **Counsel, read first:** see also `patent_instrument_control_addendum.md`, a prophetic direction based on control of a device instrument. A frozen benchmark found that the reconciled index does not beat a simple average of parent and teacher scores on the outcomes tested, and it loses to logistic regression (`REFINEMENT_v4.md`, proposal §22). Please weigh this before relying on any technical effect of the reconciliation processor.
> **Counsel:** corrected after the audit in `REFINEMENT_v4.md`. The evidence gate (§5.5A, claims 21–23) is new. It passed frozen tests against a later teacher's rating in two cohorts, but has not been tested against a diagnosis. Note that "and" and "or" rules for combining parent and teacher ratings exist in the research literature, which bears on claims 21–22; a quick patent search found nothing blocking, but it was not a professional search. Please also review inventorship, because parts of this draft and of the gate design were machine-generated, and judge claim 1(e) in light of the smaller effect now stated.

# Provisional patent specification (draft)

**Title of the invention:** System and method for reconciling multi-informant developmental assessments, gating decisions on cross-setting evidence, and selecting which informant to query next.

**Applicant / inventors:** [to be completed by the applicant]
**Draft date:** 2026-11-01
**Intended filings:**
- India: a provisional application (Form 1 plus Form 2, provisional specification).
- A US provisional application.
- A PCT application within 12 months of the first filing.

---

## 1. Field of the invention

The invention relates to computer-implemented assessment systems. In particular, it relates to a distributed system of informant devices and a reconciliation engine that does four things with ratings of a child given by several informants in different settings, such as a caregiver at home and a teacher at school:
- combines the ratings;
- certifies whether they are consistent with each other;
- prevents a referral output that rests on a single setting;
- selects which informant, or which device-administered task, to query next, so that a confident decision is reached with fewer queries and fewer data transmissions.

## 2. Background

### 2.1 Multi-informant assessment

Assessing neurodevelopmental conditions such as ADHD, autism and developmental delay relies on reports from several informants.
- **Agreement is low.** Across childhood behaviour problems, parent–teacher correlations are around r = 0.1–0.3.
- **The criteria require cross-setting evidence.** DSM-5 ADHD criterion C requires several symptoms in two or more settings. Autism criterion A requires deficits across multiple contexts. Clinical guidelines tell clinicians to gather information from both parents and teachers.
- **Reconciliation is manual.** Each informant's form is scored separately, and clinicians reconcile the forms by inspection.

### 2.2 Known systems

**Next-question selection for a single respondent.**
- *What they do:* known computer-implemented developmental-assessment systems pick the next *question* for one respondent and output positive, negative or inconclusive. Examples: US 12,205,725 (Cognoa, "Methods and apparatus for evaluating developmental conditions and providing control over coverage and reliability"), US 10,874,355 and US 12,402,840.
- *Gap:* they do not choose *which informant* to query. They do not gate a decision on evidence from a second setting. They do not compute a per-child measure of consistency across informants or localise disagreement.

**Classifiers trained on parent and teacher questionnaires together.**
- *What they do:* train machine-learning classifiers on combined questionnaire data (e.g. Grazioli et al., *Eur Child Adolesc Psychiatry*, 2024; medRxiv 10.1101/2021.12.23.21268330).
- *Gap:* they treat informants as features. They do not reconcile informants per child, identify a consensus from variance the informants share, or route data acquisition between informants' devices.

**Psychometric models of informant agreement.**
- *What they do:* multitrait–multimethod and trifactor models (Bauer et al., *Psychol Methods*, 2013) describe informant agreement in a population.
- *Gap:* they are statistical analyses of populations, not per-child systems, and they do not control data acquisition.

**Adaptive rater monitoring.**
- *What it does:* selects essays to monitor raters' scoring (Wang et al., 2017).
- *Gap:* it does not select informants to query about a subject.

**School screening applications.**
- *What they do:* collect checklists from one informant group, e.g. NCERT PRASHAST, a teacher checklist for 21 disabilities.
- *Gap:* they perform no reconciliation across informants.

### 2.3 Technical problem

Collecting complete forms from every informant in a distributed, multi-device assessment is slow and burdensome, and it transmits sensitive data about children.
- Acting on incomplete data risks unsafe decisions.
- No known system selects the next query across several informants' devices by its effect on a shared decision variable. (Note: in the embodiment validated so far, the selection depends on which scales are available and answered, not on the content of the answers.)
- No known system withholds a referral unless each of two settings independently shows concern, and sends cases of cross-setting disagreement to review.

## 3. Summary of the invention

The system has six components:
1. **Parameter store.** For every informant–instrument scale it holds a restriction operator, a crosswalk, into a shared construct space. The *consensus* component of each construct is identified only from variance the informants share, because the primary scale of a first informant and the primary scale of a second informant are constrained to have equal consensus loadings. Each scale also loads on a *style* factor specific to its informant.
2. **Reconciliation processor.** For each subject it computes, in closed form, the posterior over consensus constructs and style factors, equivalently the harmonic extension of a grounded sheaf energy. From this it derives:
   - a reconciled profile;
   - estimates for informants that are not observed;
   - the probability that a decision variable exceeds a referral threshold.
3. **Decision gate.**
   - It outputs a referral only when the probability exceeds a first threshold *and* evidence from at least two settings is present.
   - It outputs a rule-out only when the probability is below a strict second threshold.
   - Otherwise it outputs a request for input from the missing setting.
4. **Localisation module.** It computes per-construct differences between the construct estimates implied by each informant, and an informant-wide style shift.
5. **Consistency certificate.** It is calibrated by Mondrian split-conformal p-values for each subgroup and each pattern of observed informants.
6. **Acquisition controller.** It considers every unanswered item or scale *of every informant*, plus available device tasks, and selects the query that most reduces the posterior variance of the decision variable per unit of respondent burden. It transmits the query to the selected informant's device and repeats until the gated decision is confident.

**Technical effects, demonstrated on two independent national cohorts of US kindergartners (§5.10):**
- **Fewer queries.** The controller used 4.0% and 1.2% fewer scale queries than the better of two one-informant-first orders. The better order differed between the cohorts. The controller may use more separate contacts with informants than those orders.
- **Stable decisions on partial data.** With one setting missing, 0.0% and 0.7% of children whom the same model would refer on full data received a confident rule-out, and 99.8–100% of confident decisions agreed with the model's full-data decision. This measures agreement with the model, not clinical safety.
- **On-device execution.** The parameters fit in under 1 MB, so the engine runs offline on a low-end device.
- **Privacy.** Item-level responses can stay on informants' devices.

## 4. Brief description of the drawings

Drawings are black line art with reference numerals, in `drafts/figures/patent_fig1_architecture.svg` … `patent_fig7_validation.svg`.

**Reference numerals:**

| Figure | Numeral | Element |
|---|---|---|
| FIG. 1 | 110 | caregiver client device |
| | 120 | teacher client device |
| | 130 | device-task module |
| | 200 | reconciliation engine |
| | 210 | parameter store |
| | 220 | posterior (harmonic extension) |
| | 300 | decision gate |
| | 400 | localisation and certificate module |
| | 500 | output module |
| | 600 | acquisition controller |
| FIG. 2 | 230 | consensus constructs |
| | 240 | observed scale nodes |
| | 250 | informant style factors |
| FIG. 3 | 310–380 | computation steps |
| FIG. 4 | 610–680 | controller steps |
| FIG. 5 | 700–750 | output-screen regions |
| FIG. 6 | 800 | clinician device |
| | 810 | informant device |

A working embodiment exists as `app/dist/concord.html`: an offline single-file implementation whose engine matches the Python reference to below 10⁻¹².

- **Fig. 1:** system architecture. Informant client devices, the reconciliation engine, the parameter store, the decision gate, the acquisition controller and the output module.
- **Fig. 2:** the evidence complex for one subject. Scale nodes, consensus-construct nodes and informant style nodes, with their restriction operators.
- **Fig. 3:** the per-subject computation flow, from observed scales to the posterior, the referral probability, the gate and the output.
- **Fig. 4:** the acquisition-controller loop: candidate queries across informants, variance-reduction scoring, dispatch to a device, and the stopping rule.
- **Fig. 5:** an example output screen showing the profile, the gated decision, the consistency flag, the localised disagreement and the next query.
- **Fig. 6:** the privacy-preserving embodiment, in which devices send only scale scores or crosswalked vectors.
- **Fig. 7:** validation. Queries needed to reach a decision under each policy in two cohorts.

## 5. Detailed description

### 5.1 Terms

| Term | Meaning |
|---|---|
| Informant | A person or device-administered task providing evidence about a subject, e.g. caregiver, teacher, health worker, tablet task |
| Setting | The context in which an informant observes the subject, e.g. home or school |
| Scale | A score computed from an instrument's items, e.g. "approaches to learning" |
| Construct | A latent dimension, e.g. attention (ATT), self-control (SC), social (SOC), externalizing (EXT), internalizing (INT) |
| Restriction operator | The mapping of a scale onto constructs (consensus loading) and onto its informant's style factor (style loading) |
| Coboundary | The difference between two informants' implied estimates of the same construct |
| Product rule | The decision gate of §5.5 |

### 5.2 Architecture

- **Client devices.** Each runs an instrument module that presents items and computes scale scores.
- **Engine location.** The reconciliation engine runs on a server or, in an offline embodiment, on one of the client devices.
- **Parameter store.** Holds the restriction operators, residual (co)variances, construct correlations, normalisers and calibration references. In the reference implementation this is about 0.83 MB.
- **Communication.**
  - Client devices send the engine scale scores, or in one embodiment crosswalked construct vectors (§5.9).
  - The engine sends the selected informant's device a query identifier, such as a scale, an item set or a device task.

### 5.3 Measurement model

For scale j of informant s(j) measuring construct k(j):

x_j = λ_j · θ_{k(j)} + γ_j · g_{s(j)} + ε_j

- **Consensus constructs:** θ ~ N(0, Φ), where Φ is a correlation matrix.
- **Style factors:** g_s ~ N(0, 1), one per informant, independent of θ and of each other.
- **Residuals:** ε ~ N(0, Ψ). Ψ is diagonal, except that two scales of the same informant measuring the same construct may share a residual covariance.

**Equal-weight constraint.** For each construct, the primary scales of the first and second informants share one consensus loading λ_k. Consequently:
- the consensus is identified only from covariance across informants;
- each informant's halo or harshness is absorbed by its style factor g_s;
- neither informant can define the consensus.

**Additional scales**, for example teacher temperament scales or device tasks, have free consensus loadings. A device task with two scores has a single shared style loading.

**Normalisation.** Each scale score is oriented so that higher means more difficulty. It is then mapped through the mid-rank empirical CDF of a reference population, followed by the standard-normal quantile function.

**Fitting.** Parameters are estimated by maximum likelihood on the reference population. In the reference implementation this is L-BFGS-B with log and tanh parameterisations and several starting values. The sign of each style factor is fixed so that its loadings sum to a positive number.

### 5.4 Per-subject computation

Let η = (θ, g) with prior covariance Σ_η = blockdiag(Φ, I), let Λ be the loading matrix, and let O be the set of observed scales.

- Σ_post = (Σ_η⁻¹ + Λ_Oᵀ Ψ_OO⁻¹ Λ_O)⁻¹
- η̂ = Σ_post Λ_Oᵀ Ψ_OO⁻¹ x_O

This posterior is the minimiser of a quadratic energy on a graph of scale, construct and style nodes (a grounded sheaf Laplacian) with the observed nodes held fixed: the *harmonic extension*. It gives:
- **Reconciled profile:** θ̂, with posterior standard deviations.
- **Unobserved scales:** x̂_M = Λ_M η̂.
- **Decision variable:** D = wᵀθ, for example the mean of ATT, SC and EXT.
- **Referral threshold:** τ, a model-implied population percentile, e.g. the 90th.
- **Referral probability:** P = P(D > τ | x_O).

Every operation is a small dense linear-algebra step, so per-subject computation takes milliseconds on commodity hardware.

### 5.5 Decision gate (product rule)

- **Referral:** output only if P ≥ p_refer (e.g. 0.80) *and* scales from at least two settings are observed.
- **Rule-out:** output if P ≤ p_rule (e.g. 0.02).
- **Otherwise:** output "collect more", naming the setting not yet observed if only one setting is present.

In validation, no referral was ever produced from a single setting, by construction. Among children the model would refer on full data, 0.0% and 0.7% received a single-setting rule-out.

### 5.5A Evidence gate (preferred embodiment)

This gate addresses a limit of §5.5. Requiring that two settings be *observed* does not stop a strong report from one setting being overridden by the other, or producing a referral alone.

- **Setting composite.** For each setting, C_s is the mean normalised score over that setting's observed scales for the decision variable's constructs, scaled to unit variance under the model's marginal covariance.
- **Referral:** P ≥ p_refer, and C_s at or above an elevated level (e.g. the 75th percentile) in both settings.
- **Rule-out:** P ≤ p_rule, no C_s at or above a high level (e.g. the 90th percentile), and at least a minimum number of human-rated scales (e.g. two).
- **Review:** both settings are observed, and either P ≥ p_refer without both elevated, or one setting is high while the other is not elevated. The output directs a clinician to the disagreement and does not average it away.
- **Indeterminate:** all available scales are observed and none of the above holds.

A further embodiment runs the reconciliation under a second reference population and reports whether the decision changes. Another restricts the parameter store to scales shared across reference populations, with style loadings constrained to be non-negative. Trained on one national cohort and applied unchanged to another, that embodiment matched a model trained on the target cohort for about 96% of subjects.

**Example results.** Against a first-grade teacher's top-decile rating, in two national cohorts: children moved from rule-out to review had 3.2 and 9.9 times the rate of those remaining as rule-outs, and children moved from referral to review had 0.57 and 0.36 times the rate of those remaining as referrals. Referral precision on this rating rose from 46% to 58% and from 44% to 54%. Referral rates fell, and about 10% of subjects went to review.

### 5.6 Localisation and consistency certificate

**Implied construct estimates.** For informant s and construct k:

t_{s,k} = Σ_j w_j (x_j − γ_j ĝ_s) / λ_j, with w_j ∝ λ_j² / ψ_j

**Coboundaries.**
- δ_k = t_{T,k} − t_{P,k}, standardised by the variance its model implies.
- A raw variant omits the style correction.

**Informant-wide shift.** (ĝ_T − ĝ_P) / sd, where the variance is the prior variance minus the posterior variance.

**Certificate.** The energy E = Σ_k δ̃_k² is converted to a split-conformal p-value against reference subjects that share the subject's subgroup (e.g. sex × race/ethnicity) and pattern of observed informants. Subgroups with fewer than a minimum number of reference subjects are merged.
- The output is a consistency flag at p < 0.10, and the patterns *informant-wide shift* and *construct-specific gap*.
- In validation, the flag's rate matched its nominal level in every subgroup with at least 200 subjects, in both cohorts and at both waves. This is the expected behaviour of the calibration, and it is not a measure of fairness.

### 5.7 Acquisition controller

1. **Candidates.** Collect every unanswered scale (or item set) of every informant, plus available device tasks, each with a burden b_j (e.g. minutes).
2. **Scoring.** For each candidate j, compute the reduction in the posterior variance of D if x_j were observed, Δv_j = v(O) − v(O ∪ {j}). This uses a rank-update of Σ_post and does not depend on the yet-unknown response.
3. **Selection.** Choose j\* = argmax Δv_j / b_j, and with it the informant s(j\*).
4. **Dispatch.** Transmit the query to the client device of informant s(j\*), or launch the device task.
5. **Update.** On receiving the response, update the posterior and the gate.
6. **Stop** when the gate outputs a referral or a rule-out, or when no candidates remain.

Scales of one informant share that informant's style factor, so their information overlaps. The controller therefore alternates between informants on its own when doing so is more informative. In the Gaussian embodiment the resulting order is fixed for a given reference population and pattern of availability.

### 5.8 Device-task embodiment

A client device such as a tablet presents a short task, for example card sorting or a backward digit span, and records accuracy and response timing, and optionally gaze. The resulting task scores form an additional informant with its own style factor. The controller can choose to launch the task when its expected variance reduction per minute is highest.

### 5.9 Privacy-preserving embodiment

Each client device computes scale scores locally and may further compute its crosswalked vector, (x_j − γ_j ĝ_s)/λ_j. Only these quantities are transmitted, never item-level responses. In the offline embodiment, the whole engine runs on one device and nothing is transmitted.

### 5.10 Example implementation and validation

The engine was fitted and validated on two de-identified public-use national cohorts:
- **ECLS-K:2011:** 18,174 children; 11,548 with complete parent and teacher scales in spring kindergarten.
- **ECLS-K 1998–99:** 21,409 children; 16,987 complete.

Analysis plans were time-stamped and hashed before each analysis.

**Controller efficiency.** Mean number of scale queries to reach a confident gated decision, held-out test sets:

| Cohort | Controller | Teacher-first | Parent-first | Controller minus better fixed order (95% CI) |
|---|---|---|---|---|
| ECLS-K:2011 | 5.74 | 5.98 | 8.43 | −0.24 (−0.29 to −0.20) |
| ECLS-K 1998–99 | 4.86 | 6.46 | 4.92 | −0.057 (−0.074 to −0.041) |

- Agreement with the full-data decision was 100% and 99.9%.
- Of children whose full-data decision is confident, 98.4% and 95.5% reached it within half of the available queries.
- The better fixed order differed between the cohorts. The controller derived its order from each cohort's training data; the same data also indicate which informant to ask first.

**Agreement on partial data.** With the teacher form removed:
- 0.7% and 0.0% of children referred on full data received a confident rule-out;
- 99.8% and 100% of confident decisions agreed with the full-data decision;
- no single-setting referral occurred.

**Localisation.** The teacher-minus-parent component increased with a child's relative youth in the class, a known teacher-specific effect.
- 1998–99: +0.016 SD per month, p = 6 × 10⁻⁵.
- 2011: +0.012 SD per month, p = 0.0085 at fall kindergarten; the spring test was not significant (p = 0.14).

**Prediction (descriptive).** For parent-reported ADHD prescription one year later, AUC was 0.78 for the reconciled index against 0.75 and 0.75 for single informants, with overlapping intervals and 72 cases. In the other cohort the teacher alone had the highest AUC, with 27 cases.

### 5.11 Variations

- Other constructs and conditions: autism social communication, language, motor development, learning.
- Other instruments, informants (health workers, self-report) and settings.
- Longitudinal edges between construct nodes of successive waves.
- A hyperbolic front end for item-level reports at mixed granularity.
- Burden weights based on time, cost or respondent preference.
- Response-dependent controllers, e.g. one-step lookahead on the probability that the next answer ends the session, per unit of cost, with a cost for changing informant (implemented in `concord/engine_v4.py`; on real data it saved 10% and 1% of queries, with more informant contacts).
- Export to interoperable health-record formats such as HL7 FHIR.
- Integration with school screening applications.

## 6. Claims (draft for agent review)

**1.** A computer-implemented assessment system, comprising:

(a) a plurality of client devices, each associated with an informant who observes a subject in a respective setting, each configured to present items of an instrument and to compute scale scores from the informant's responses;

(b) a parameter store holding, for each scale of each informant:
- (i) a consensus loading that maps the scale onto one of a plurality of constructs, the consensus loading for a construct being constrained to be equal for a primary scale of a first informant and a primary scale of a second informant;
- (ii) a style loading that maps the scale onto a latent style factor specific to that informant; and
- (iii) a residual variance;

(c) a reconciliation processor configured to compute, for a subject, a posterior distribution over latent consensus constructs and latent informant style factors, given the observed scale scores, and to derive therefrom a reconciled construct profile, estimates of unobserved scale scores, and a probability that a decision variable formed from the consensus constructs exceeds a referral threshold;

(d) a decision gate configured to output:
- a referral only when the probability exceeds a first threshold *and* scale scores from at least two different settings are observed;
- a rule-out when the probability is below a second threshold; and
- otherwise, a request for further input;

(e) an acquisition controller configured to:
- evaluate, for each candidate query among the unobserved scales of all informants and any available device tasks, an expected reduction in the posterior variance of the decision variable per unit of respondent burden;
- select a candidate query and the informant associated with it; and
- transmit the selected query to the client device of that informant; and

(f) an output module configured to present the reconciled profile, the output of the decision gate, and a localisation of disagreement comprising per-construct differences between informant-specific construct estimates and an informant-wide style shift.

**2.** The system of claim 1, wherein the reconciliation processor computes the posterior in closed form as the minimiser of a quadratic energy over a graph whose nodes comprise the observed scales, the consensus constructs and the style factors, with the observed nodes held fixed.

**3.** The system of claim 1, wherein each per-construct difference is standardised by its model-implied variance, and the informant-wide style shift is standardised by the prior variance minus the posterior variance of the difference between the informants' style factors.

**4.** The system of claim 1, further comprising a certificate module configured to compute a split-conformal p-value of a disagreement energy relative to reference subjects who share the subject's subgroup and pattern of observed informants, wherein subgroups smaller than a minimum size are merged, and to output a consistency flag.

**5.** The system of claim 1, wherein the acquisition controller repeats the selecting and transmitting until the decision gate outputs a referral or a rule-out.

**6.** The system of claim 1, wherein the request for further input identifies a setting from which no scale score has been observed.

**7.** The system of claim 1, wherein the client devices transmit only scale scores, or crosswalked construct vectors, and not item-level responses.

**8.** The system of claim 1, wherein the reconciliation processor and the parameter store reside on a single client device that operates without network connectivity, the parameter store occupying less than one megabyte.

**9.** The system of claim 1, wherein at least one candidate query is a device task in which a client device presents a stimulus and records response accuracy, response timing or gaze, a task score derived therefrom being treated as a further informant having its own style factor.

**10.** The system of claim 1, wherein the residual variances include a covariance between two scales of the same informant measuring the same construct.

**11.** The system of claim 1, wherein the parameters are estimated by maximum likelihood on a reference population, and each scale score is transformed by a mid-rank empirical distribution function of the reference population followed by a standard-normal quantile function.

**12.** The system of claim 1, wherein the decision variable is an average of attention, self-control and externalizing constructs, and the referral threshold is a model-implied population percentile.

**13.** The system of claim 1, wherein the informants comprise at least a caregiver and a teacher, and the constructs comprise at least two of attention, self-control, social interaction, externalizing behaviour and internalizing behaviour.

**14.** The system of claim 1, wherein the parameter store further holds longitudinal edges linking consensus constructs of successive assessment waves of the same subject.

**15.** The system of claim 1, wherein the output module exports the reconciled profile and the decision in an interoperable health-record format.

**16.** A computer-implemented method, comprising:
- receiving scale scores from client devices of a plurality of informants observing a subject in different settings;
- computing a posterior over consensus constructs and informant style factors, using restriction operators in which the consensus loading of each construct is equal for the primary scales of a first informant and a second informant;
- computing a probability that a decision variable exceeds a referral threshold;
- gating the output so that a referral is produced only when the probability exceeds a first threshold and scale scores from at least two settings are observed;
- selecting, from the unobserved scales of all informants and any available device tasks, a query that maximises the expected reduction in the posterior variance of the decision variable per unit of burden; and
- transmitting the query to the client device of the informant associated with it.

**17.** The method of claim 16, further comprising computing per-construct coboundaries and an informant-wide style shift, and presenting them as a localisation of disagreement.

**18.** The method of claim 16, further comprising computing a Mondrian split-conformal consistency p-value.

**19.** The method of claim 16, wherein the transmitting causes a client device to present a device task and to record response timing.

**20.** A non-transitory computer-readable medium storing instructions which, when executed by a processor, cause the processor to perform the method of claim 16.

**21.** The system of claim 1, wherein the decision gate computes for each of the settings a setting composite from that setting's observed scale scores, outputs the referral only when each setting composite meets an elevated level, and outputs a review state, directing attention to a disagreement between the settings, when the probability exceeds the first threshold without each setting composite meeting the elevated level.

**22.** The system of claim 21, wherein the decision gate withholds the rule-out when any setting composite meets a high level, or when fewer than a minimum number of informant-rated scale scores are observed, and outputs an indeterminate state when no unobserved scale remains and neither the referral, the rule-out nor the review state applies.

**23.** The system of claim 1, wherein the reconciliation processor repeats the computing under parameters from a second reference population, and the output module indicates whether the output of the decision gate differs between the reference populations.

## 7. Abstract

A distributed assessment system reconciles ratings of a child given by several informants in different settings. A parameter store maps each informant's scales onto consensus constructs, identified only from variance the informants share, and onto informant-specific style factors. A reconciliation processor computes in closed form a reconciled profile, estimates for informants not yet observed, and a referral probability. A decision gate outputs a referral only when evidence from at least two settings is present and, in a preferred embodiment, each setting itself shows concern; it permits a rule-out only below a strict threshold; it sends disagreement between settings to review; and it otherwise requests further input. An acquisition controller selects, across the unanswered scales of *all* informants and any device tasks, the query that most reduces decision uncertainty per unit of burden, and sends it to that informant's device. A localisation module and a calibrated certificate report where and how informants disagree.

In two national cohorts the controller matched or beat the better fixed informant order, which differed between the cohorts. No referral was ever produced from a single setting.

---

## Notes for the patent agent

**Closest art.**
- US 12,205,725, US 10,874,355 and US 12,402,840: next-question selection for one respondent, with an inconclusive output.
- ML classifiers trained on combined parent and teacher questionnaires.
- Trifactor and multitrait–multimethod psychometric models.
- Adaptive rater monitoring.

**Distinguishing features to defend:**
- choosing *which informant* (or device task) to query;
- the consensus identified only by variance the informants share (the equal-weight constraint), plus style factors;
- gating the decision on evidence from two settings;
- per-subject localisation and a Mondrian-calibrated certificate;
- the privacy-preserving and offline embodiments.

**Evidence of technical effect:** §5.10. The full validation outputs are in the applicant's records.

**US eligibility.**
- Claim the system and its acquisition control, meaning queries dispatched to particular devices with fewer queries and transmissions. Do not claim a diagnosis.
- Cite *Ex parte Desjardins* (USPTO precedential, November 2025) for technical improvement.
- Avoid the *Recentive v. Fox* pattern (generic ML applied to a new data environment) by reciting the specific mechanism.

**India.**
- Section 3(k): emphasise the technical effect (reduced queries and transmissions, on-device execution in under 1 MB, privacy) and the device embodiments.
- Section 3(i): claim the system and data-acquisition control, not a diagnostic method.

**Before filing:**
- A professional prior-art search, including EPO and WIPO full-text searches for "informant", "rater selection", "multi-rater adaptive" and "cross-setting".
- Inventorship determination.
- Drawings.

**Do not file the manuscript or a preprint before this application.**
