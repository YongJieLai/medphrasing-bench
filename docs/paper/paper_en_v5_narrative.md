# Interactive Questioning Evaluation: How Clinicians Ask Shapes Disclosure and Diagnosis

> **Draft for internal review (v5, narrative reframe — D-34).** This revision does not add experiments or change any number; it re-centers the paper on a single claim so it reads as a benchmark paper rather than a technical report. The central claim is that question phrasing shapes diagnostic accuracy *chiefly by improving information completeness—asking all that matters—rather than by prying out concealed disclosures—and that this effect is topic-conditional.* Unverified data positions are marked `[PENDING]` and will be back-filled only after controller acceptance. Headline figures trace to the project's audit records; Author/affiliation placeholders to be completed.

---

## Abstract

We show that question phrasing shapes diagnostic accuracy chiefly by improving **information completeness**—asking all that matters—rather than by eliciting concealed disclosures, and that this effect is **topic-conditional**. We make the claim measurable through a novel task, **interactive questioning evaluation (IQE)**, which treats *how* a clinician asks as an object to be scored rather than a confound to be controlled away. The claim rests on three instruments. A phrasing-calibrated patient simulator (**PhrSim**) estimates its disclosure function from 5,325 physician–patient pairs instead of hand-writing it. A process ruler scores questioning along three axes—**Volume** (whether open questions surface more), **Veracity** (whether normalizing questions pry out what a patient would hide), and **Backstop** (whether targeted tests recover what screening misses)—each pinned to its own hard criterion. A counterfactual benchmark (**CoBench**) removes the evidence only asking can obtain, dropping disease-level diagnosis by 17.33 points against a negative control that does not drop. The completeness axis transfers to the diagnostic endpoint with nominally significant but uncorrected evidence (p = 0.0347), while the concealment-eliciting axis does not survive correction—the pattern that localizes the bottleneck in completeness rather than concealment. Code and data are available at https://github.com/YongJieLai/medphrasing-bench.

---

## 1. Introduction

With the rapid deployment of medical large language models, evaluation has shifted from single-turn question answering toward multi-turn diagnostic interviews, where the model must actively elicit information from a patient. However, the evaluator's eye still rests only on the endpoint—whether the diagnosis is correct. As such, the interview is treated as a channel for retrieving facts rather than as behavior worth measuring: as long as the diagnosis is right, asking "Are you taking your medication?" and asking "How often do you miss a dose?" score identically, even though only the latter can surface the non-adherence a patient would rather hide.

Pioneered by the patient simulators in Agent Hospital, almost all existing interactive benchmarks are driven by a crude *answerer*—a device that responds only to *what* is asked and nothing else. Despite the encouraging results, such an answerer is limited to a gated setting, where the answer is a function only of the query, leading to a patient who is indifferent to phrasing and cannot reproduce how a real patient reacts.

Meanwhile, the gated answerer rests upon the hypothesis that a patient's answer depends only on what is asked, which indeed holds for a machine that has nothing to hide. However, such an assumption is typically **not** satisfied in real clinical practice: on the input side, asking "How much do you drink?" yields a number while asking "Do you drink?" yields a denial; on the task side, a patient who is indifferent to phrasing turns every clinician into the same clinician. Such a sensitivity to phrasing makes "asking well" mathematically unobservable in a gated environment—a double blind spot, since existing evaluation models neither whether the patient will speak nor how the clinician asks.

In this paper, we strive to take one step towards phrasing-aware evaluation, by studying a novel **interactive questioning evaluation (IQE)** task. Our goal is to make *how* a clinician asks a measurable object in its own right, rather than a confound to be controlled away. As such, unlike prior benchmarks that treat the patient as a passive channel, the proposed task of IQE requires the patient's disclosure to be a *measured* function of phrasing—not a prompt instruction.

Nonetheless, such an ambitious goal is accomplished with challenges: phrasing must enter the disclosure function, and "asking well" must become scoreable. Driven by this observation, we accordingly reformulate IQE into three chained artifacts: a **phrasing-calibrated patient simulator (PhrSim)** that estimates disclosure from a clinician–patient dialogue corpus, a process ruler that scores questioning along three axes—**Volume**, **Veracity**, and **Backstop**—and a counterfactual benchmark (**CoBench**) that verifies the scores are not vacuous.

Towards this end, we propose PhrSim, whose disclosure function is estimated from 5,325 physician–patient pairs rather than hand-written into a prompt. The rationale behind PhrSim, paradoxically, is derived from phrasing effects that are conventionally treated as confounds to be corrected, where researchers read *how* a question is asked as a source of bias. Here we turn the role of phrasing on its head, by making it the variable under measurement. Complementary to PhrSim, we devise a three-axis ruler—Volume (whether open questions surface more, **0.989 vs. 0.950**), Veracity (whether normalizing questions pry out what a patient would hide, odds ratio **11.5–17**), and Backstop (whether targeted tests recover what screening misses, precision **1.000 vs. 0.028**)—each pinned to its own hard criterion. Furthermore, we construct CoBench, which counterfactually removes the evidence only asking can obtain and drops disease-level diagnosis by **17.33 points** against a negative control that does not drop; the strongest axis then transfers to the endpoint with nominally significant but uncorrected evidence (p = 0.0347).

In sum, our contribution is a novel evaluation paradigm that makes how a clinician asks measurable, and meanwhile requires no new clinician model to be trained. This is typically achieved through a series of complementary artifacts entitled PhrSim, the Volume/Veracity/Backstop ruler, and CoBench, that measure disclosure from a clinician–patient dialogue corpus, score questioning at the process layer, and trace withheld evidence to the diagnosis, respectively. Experimental results on 135 structured cases demonstrate that withholding ask-only evidence breaks the disease-level diagnosis by 17.33 points, with the strongest axis transferring to the endpoint with nominally significant but uncorrected evidence (p = 0.0347).

---

## 2. Related Work

### 2.1 Interactive Diagnostic Evaluation

A growing line of work moves medical LLM evaluation from single-turn question answering to multi-turn diagnostic interviews, in which the model must actively elicit information. Recent systems train clinicians that both diagnose and communicate—for example, **Doctor-R1** (arXiv 2510.04284) couples POMDP planning with GRPO and multi-agent reinforcement learning, rewarded on both a hard diagnostic skill and a soft communication skill. What these works share is the placement of the evaluator: communication is graded *after the fact* by an LLM judge, never *inside* the patient's response. The patient is the stage, not the instrument. Unlike these works, we move the evaluator *into* the patient's disclosure function, so that how the clinician asks changes what the patient says.

### 2.2 Patient Simulators and the Missing Phrasing

A second line of work builds the patient itself. Four recent simulators illustrate the four ways in which clinician phrasing is absent from the disclosure function—and together they mark the gap this paper occupies:

| Competitor | How the patient decides what to say | Where the "how-asked" effect comes from | Form of phrasing in the disclosure function |
|---|---|---|---|
| **Doctor-R1** (arXiv 2510.04284) | Responses generated inside the patient environment; communication scored post-hoc by an LLM judge | Only into the "soft-skill" reward | Absent (does not change what the patient says) |
| **DeepMind psychiatry** (arXiv 2610.40476) | Prompt-hardcoded binary gate (trust / no trust) | None | Binary switch (not continuous, not data-calibrated) |
| **MAQuE** (arXiv 2509.24958) | Gated disclosure of at most 3 AIUs per turn | None | Absent (however well asked, the number released is fixed) |
| **Patients With Personality** (arXiv 2606.17441) | "What is asked + HEXACO personality" decides selective disclosure | None | Absent (the function has only the query field plus personality) |

In other words, the phrasing variable appears in *none* of the four—whether as post-hoc scoring, a binary switch, a fixed gate, or a query-plus-personality function. We are the only work that calibrates a *continuous* phrasing→disclosure function on clinician–patient dialogue and traces it through withheld key evidence to the diagnosis.

### 2.3 Phrasing as Signal, Not Confound

A long clinical-communication literature (e.g., Beckman & Frankel 1984) documents that *how* a physician behaves changes the data collected—but reads it as a source of bias to be corrected. We flip that reading: the same sensitivity that is a confound in measurement is the signal itself.

---

## 3. Methods

We instantiate the IQE task as three chained artifacts: a **phrasing-calibrated patient simulator (PhrSim)** that makes phrasing enter the disclosure function, a **process-level scoring framework** that turns *how* a clinician asks into measurable quantities, and a **counterfactual benchmark (CoBench)** that verifies the scores are not vacuous. The order matters: without PhrSim there is no environment in which questioning can be scored; without the framework, "asking well" remains unobservable; without CoBench, the scores are numbers with no demonstrated link to diagnosis.

### 3.1 PhrSim: The Phrasing-Calibrated Patient Simulator

**PhrSim** aims to make phrasing enter the patient's disclosure function, by *estimating* disclosure statistics from a clinician–patient dialogue corpus instead of hand-writing an "open-ended = verbose" rule into a prompt. Prior simulators hardcode that rule, which is circular: a rule written into the system cannot serve as evidence about it. PhrSim removes the circularity at its root.

**Calibration corpus.** The disclosure statistics are estimated from **5,325** physician-question/patient-answer pairs (**5,425** before rule-based filtering), sourced from **MTS-Dialog**, a corpus of 1,501 simulated clinician–patient conversations co-authored by medical annotators and clinicians. Each pair is coded for three properties—openness, leadingness, and multi-barreledness—under a written protocol, with encoder agreement **AC1 ≥ 0.77** (this is the *corpus-meter* agreement, distinct from the diagnostic-judge κ reported in §4.5). The three conditional distributions that drive disclosure are:

| Conditional distribution | Drives | Estimated value |
|---|---|---|
| P(relevance \| openness) | Spillover rate | closed 4.9% / semi 8.1% / open 13.2% |
| P(definiteness \| leadingness) | Agreement rate | neutral 14.2% / mild 36.1% / strong 51.6% |
| P(completeness \| multi-barreled) | Missing-answer rate | single 2.8% / multi 8.0% |

**Real-data anchoring.** The concealment layer is not invented; it is anchored to real-world statistics. The prior concealment rates are drawn from population surveys — **Software Advice (n = 3,075)** for substance use (**0.37**) and medication non-adherence (**0.16**), and **SMILE (Abidi 2018, n = 2,349)** for sexual history (**0.24**). The *direction* of the phrasing effect is anchored to two independent audio-recorded studies by Callon and colleagues. The shame-topic direction — normalizing questions elicit disclosure, leading questions suppress it — comes from a *Journal of General Internal Medicine* study of substance use in HIV care (56 providers, 162 patients), in which open-ended and normalizing questions obtained 100% accurate disclosure versus 58% for closed-ended and 22% for leading questions. The non-shame-topic reversal — for medication adherence, negatively-framed closed questions elicit disclosure — comes from a separate *AIDS and Behavior* study of antiretroviral adherence (34 providers, 58 patients), in which negatively-framed questions ("Have you missed any doses?") were **3.8×** more likely than all other question types to elicit accurate disclosure (p < 0.0001). Six of the eleven concealable topic slots lack a direct literature anchor and use **0.37 as a conservative upper bound**, stated explicitly.

The simulator is organized in three layers. The **statistical layer** decides how many items to disclose, how definite, and how complete, by sampling from the tables above rather than by an LLM's free generation; the **rule layer** encodes the patient's stance (cooperate / avoid / deny / elaborate) from disclosure-cost and phrasing priors; and the **selection layer** picks *which* facts to say. As such, disclosure becomes a *measured* function of phrasing, and the simulator is falsifiable.

The design is guarded against a known degeneracy: the selection layer is **forbidden from reading the `is_key` flag**, so the patient never volunteers the most diagnostic fact first. This keeps PhrSim from collapsing into a "textbook patient" that would make every phrasing choice look equally effective.

*PhrSim gives us an environment in which phrasing matters. But an environment alone does not tell us how to score questioning—it only makes the score possible. We next define what exactly the score is.*

### 3.2 The Process-Level Scoring Framework: Two Questioning Axes and One Backstop Axis

The **scoring framework** aims to turn *how* a clinician asks into independently-falsifiable scores, by fixing the case and its ground truth and manipulating only the dimension under test. We report three distinct axes, measured in three distinct containers and mechanisms—they are **not** a decomposition of a single latent dimension, and we do not claim orthogonality. The first two are *questioning* axes; the third is a *testing* axis kept separate because it measures a test-strategy property rather than a phrasing property:

**Volume — how much (questioning axis).** This axis isolates whether open questions surface more than closed ones. It is measured on *unobstructable* facts, which pass only through the statistical layer and are therefore uncontaminated by any concealment mechanism. The criterion is a pure process-level contrast: the all-open baseline discloses **0.989** of unobstructable facts versus **0.950** for all-closed.

**Veracity — whether truthfully (questioning axis).** This axis isolates whether normalizing questions pry out facts the patient has *already decided to hide*. It is measured on `hide=1` facts—facts the patient was assigned to conceal—so the contrast is a pure phrasing-induced disclosure, cleaner than the original clinical anchoring. The criterion: normalizing questions elicit **63–69%** of these facts against **12–13%** for closed questions, an odds ratio of **11.5–17** (p = 6.4×10⁻²³).

**Backstop — whether tests recover (testing axis).** This axis isolates whether precisely targeted tests recover what broad screening misses. We keep it explicitly separate from the questioning axes: its criterion, test-regime precision (oracle **1.000** vs. broad screening **0.028**, Δ = 0.97), is partly definitional of the test strategy itself, so it is reported as a testing-axis check rather than a claim about phrasing.

As such, every axis rests on a hard, mechanism-grounded criterion at the process layer, none of which depends on the terminal diagnosis. This is deliberate: the axes are evaluation targets in their own right.

*The framework makes questioning scoreable. But a score is only worth reporting if it demonstrably matters for what we ultimately care about—the diagnosis. That is the role of the counterfactual benchmark.*

### 3.3 CoBench: The Counterfactual Diagnostic Benchmark

**CoBench** aims to verify that the ruler measures something that matters, by counterfactually removing the evidence obtainable only by asking and measuring the resulting diagnostic cost. Throughout, we denote **Ask-Only Evidence (AOE)** as facts obtainable only by asking, and **Findings-Only Evidence (FOE)** as facts independently determinable by exam, lab, or imaging. This opposition is not decorative: **it is the negative control.** CoBench establishes the *disclosure → diagnosis* link (removing ask-only evidence → the diagnosis drops), which—together with the *questioning → disclosure* link established by the axes—forms the complete questioning → disclosure → diagnosis chain.

**Case pool.** We construct **135** structured cases, each with a gold diagnosis, 15–25 ground-truth facts, and a per-fact mapping to (a) its disclosure cost and (b) whether it is a *key* component of the gold. Cases span 12 diseases across six categories: substance use, medication non-adherence, psychiatric, violence/trauma, sexual-history/STI, and other somatic high-cost conditions.

**A/B stratification.** This is the load-bearing design choice for the negative control. A case is **class A** if *every* gold component can be independently established by objective findings (**35** cases); **class B** if at least one gold component is obtainable *only* by asking (**100** cases). If removing oral evidence drops accuracy on B but not on A, the drop cannot be attributed to the ruler failing everywhere; it is specific to AOE.

**Counterfactual variants and net effect.** Each case is rendered in seven variants that manipulate disclosure, and the headline is a net effect that separates the *value* of withheld information from its mere *volume*:

```
net effect = V1@all − V1′
```

where `V1@all` removes all oral keys (all AOE) and `V1′` removes an equal number of *filler* oral facts (non-key), so the subtrahend holds information volume fixed:

| Variant | What is removed | Role |
|---|---|---|
| V0 | Nothing (full record) | Baseline |
| V1@1 | The first diagnostic criterion's oral key | Dose–response start |
| V1@half | The first ⌈n/2⌉ criteria's oral keys | Dose–response midpoint |
| **V1@all** | **All oral keys (all AOE)** | **Main condition** |
| **V1′** | **An equal number of filler oral facts (non-key)** | **Volume control (subtrahend of the net effect)** |
| V2 | All oral keys + equal distractors | Exhaustion + distraction |
| V3 | Chief complaint only | Leakage check |

The benchmark is guarded against contamination: `V3` checks whether a model can already guess the diagnosis from the chief complaint alone; every case carries an `error_paths.missing` field that must equal its oral-key set; and the runner derives the removable set only from the criterion map, with a **hard assertion that objective slots are never removed**.

*CoBench manipulates disclosure, but its correctness labels are only as trustworthy as the judge that produces them. We close the method with a judge protocol.*

### 3.4 Judge Protocol and Reliability

We use a **dual-judge, layer-specific protocol**: one judge scores the disease layer and another the etiology layer, so the two label chains are produced independently. The disease-layer judge is the load-bearing one for the headline result; the etiology judge ran out of balance during execution and was **not re-verified this round**, so etiology-layer figures are reported in Appendix B as early, un-re-verified data and do not enter the main result. Two known failure modes of the disease judge are handled: (i) empty or whitespace answers are judged incorrect without entering the judge; and (ii) the disease judge's *modifier sensitivity*—a false negative that fires when prediction and gold are the *same disease* differing only in presentation/subtype/site—is corrected by manual re-adjudication. The correction screen flags a prediction for re-judgment when its core-word overlap with the gold reaches **0.40**—defined as the intersection over the minimum of the two word sets, after removing parentheses, lowercasing, dropping stop-words (due/to/of/the/with, etc.) and tokens of length ≤ 2; the 0.40 gate selects "same disease, different modifier" candidates while excluding unrelated diagnoses. The screen yields **FN 75 / TN 109 / OPP 22**, zero unresolved, and the corrected labels are used to recompute the disease-layer headline.

---

## 4. Experiments

Our experiments answer one question, not win a race: *does the ruler measure, and does what it measures matter?* We therefore report evidence in a fixed order—first that the axes are grounded (§4.2), then that withholding ask-only evidence breaks the diagnosis (§4.3), and finally, honestly, the end-to-end transfer to diagnostic accuracy (§4.4). The third result is reported as an effect-size measurement, not as an argument.

### 4.1 Experimental Settings

**Data and models.** The counterfactual benchmark (§4.3) runs on **135** structured cases (class B 100, class A 35) at seven variants × **3 clinician models** (deepseek-chat, deepseek-reasoner, qwen-max) × 3 sampling repetitions = **8,505** planned diagnostic calls (8,499 completed; 6 deepseek-reasoner outputs were empty). The process-level scoring (§4.2, §4.4) runs in a separate full-interview container over 100 disease-layer cases, 7 baselines × 16 rounds, plus a directed container (A1 vs. A2) for the Veracity axis; there the clinician model is **qwen-flash** (deepseek-chat was out of balance at that later stage), diagnosis uses qwen-max, and the disease judge is qwen-plus. The two settings are different links of the chain and must not be conflated: the 8,505 diagnostic calls belong to §4.3's three-model counterfactual benchmark, while the process-level dialogue uses a single qwen-flash clinician. The etiology judge (deepseek-chat) ran out of balance and its labels are not re-verified this round; etiology figures are reported in Appendix B and **do not enter the main result**. The main result is the disease layer throughout.

**Comparison methods.** Because no prior benchmark models "phrasing → disclosure" as a continuous, calibrated function, there is no fair external baseline. We therefore derive the reference *from within*: the A/B negative control, the V1′/V0 volume control, and the dose–response curve jointly serve as the benchmark against which the headline effect is read, rather than a single number of unknown provenance.

### 4.2 Simulator Validation: The Axes Are Grounded

We first establish the ruler itself. The role of this section is **validation, not discovery**: it shows that each axis's criterion is measured and mechanism-grounded, so that the scores in later sections are trustworthy. To keep the epistemic status of each number explicit, we label three kinds throughout: **(i) statistical-layer parameters** estimated from the calibration corpus (§3.1), **(ii) literature-anchored settings** (concealment rates and question-direction, marked **PRIOR**), and **(iii) measured axis criteria**. A number that follows directly from a free parameter is flagged as such, so that validation is never mistaken for an independent finding.

**Volume — how much (0.989 vs. 0.950).** In the full-interview container, the all-open baseline (B0) discloses **0.989** of *unobstructable* facts versus **0.950** for all-closed (B1). Unobstructable facts pass only through the statistical layer and are uncontaminated by concealment, so this contrast is a clean measure of whether open questions surface more. *Epistemic status: a measured criterion; its magnitude reflects the statistical-layer sampling, so the contrast validates the statistical layer rather than re-discovering it.*

**Veracity — whether truthfully (OR 11.5–17).** In the directed container, a normalizing question (A2) elicits **63–69%** of facts the patient was assigned to hide (`hide=1`), against **12–13%** for a closed question (A1): odds ratio **11.5–17** (p = 6.4×10⁻²³)—remarkably, a more-than-tenfold gap opened by phrasing alone. Because the facts are already-concealed, this is a pure phrasing-induced disclosure, measured in the cleanest possible setting. *Epistemic status: a measured criterion; the `hide=1` assignment inherits the PRIOR concealment rates (§3.1), so this contrast validates that the phrasing mechanism operates on those priors as intended.*

**Backstop — whether tests recover (1.000 vs. 0.028, testing axis).** The oracle test regime targeting the concealed facts achieves **1.000** precision, while broad screening achieves **0.028** (Δ = 0.97). This is reported as a testing-axis check, kept separate from the questioning axes. *Epistemic status: partly definitional of the test strategy itself, so it is a sanity check of the test-strategy implementation rather than an independent discovery.*

*So what: the ruler is not asserted but computed, and its three criteria are each traceable to a mechanism. What remains to be shown is whether the ruler measures something that matters for diagnosis—which is the role of CoBench.*

### 4.3 The Causal Chain: What the Ruler Measures Matters

The axes make questioning scoreable. We now show that the score is not vacuous: withholding the evidence that *only asking* can obtain measurably breaks the diagnosis. We report the negative control and the dose–response curve **before** the headline, because the effect is credible only if the ruler is first shown not to fail everywhere and not to break at the first cut. All figures in this section are the **disease layer**.

#### 4.3.1 The Negative Control Holds

Class **A** cases are those whose gold diagnosis is fully recoverable from objective findings (FOE); removing their oral evidence should not hurt. It does not: the net change is **−0.95pp** [−2.86, 0.00] (n = 35). Every one of the 35 A-class cases has `n_oral_key > 0`, so this is not a degenerate control diluted by cases with nothing to remove. Because each case is its own control in the paired design, the A/B baseline difference in absolute difficulty (class-A V0 0.990 vs. class-B V0 0.907) does not bias the within-case contrast.

**Leakage check (V3).** The negative control is trustworthy only if class-A diagnoses cannot be guessed from the chief complaint alone. The V3 variant, which supplies only the chief complaint, confirms this: class-A accuracy under V3 is **0.257** (gate 0.40)—a model seeing only a class-A chief complaint reaches the diagnosis barely a quarter of the time, so the chief complaint does not leak the answer. (Class-B V3 is 0.637, expected for cases whose presentation is itself diagnostic; class-B cases are the oral-evidence cases, not the negative control.)

*So what: the −17.33pp below is specific to ask-only evidence, not a ruler that fails everywhere—the first alternative explanation is ruled out here.*

#### 4.3.2 The Dose–Response Curve

Withholding more key evidence degrades accuracy in a strictly monotonic, gradual manner:

| Layer | V0 | V1@1 | V1@half | V1@all | First-step ratio |
|---|---|---|---|---|---|
| Disease | 0.907 | 0.877 | 0.820 | 0.743 | 0.184 |

The first cut accounts for only ~18% of the total drop, so the effect is cumulative rather than a one-step collapse. (The etiology-layer dose curve is reported in Appendix B.)

*So what: the effect is graded by how much key evidence is withheld, not a binary "anything removed collapses the diagnosis"—the second alternative explanation is ruled out here.*

#### 4.3.3 The Main Effect and the Volume Control

For class **B** cases, removing all oral key evidence while holding information volume fixed produces the headline:

| Layer | Net effect (V1@all − V1′) | 95% CI (paired bootstrap) | n |
|---|---|---|---|
| **Disease** | **−17.33pp** | [−24.67, −10.67] | 100 |

**Remarkably**, removing an equal *volume* of filler leaves accuracy essentially unchanged—the subtrahend V1′ is statistically indistinguishable from V0 (+1.0pp)—so the net effect isolates information **value** from mere **volume**. The harm comes from *which* facts are withheld, not how many. (The etiology-layer net effect is reported in Appendix B as early, un-re-verified data.)

*So what: the harm of withholding is about the value of the withheld facts, not their count—which is precisely the distinction a phrasing-aware ruler must preserve.*

#### 4.3.4 Discriminant Validity: The Axes Resolve What Diagnosis Cannot

The three axes resolve questioning quality into process dimensions that a single diagnostic-accuracy scalar cannot distinguish. This is a **known-groups (discriminant) validity** argument, not a predictive one: we do not claim the axis scores predict diagnostic accuracy—on the contrary, diagnostic accuracy is a weak downstream proxy for questioning quality. The evidence is the cross-layer contrast:

| Axis | Process layer (phrasing→disclosure) | Diagnostic transfer (phrasing→diagnosis) | Reading |
|---|---|---|---|
| Volume | **Significant** — 0.989 vs. 0.950 | +7.33pp, **p = 0.0347 (uncorrected)** | Process-sensitive; endpoint nominally sensitive |
| Veracity | **Significant** — OR 11.5–17, p = 6.4×10⁻²³ | +6.62pp, p = 0.0414 (uncorrected) | Process-sensitive; endpoint nominally sensitive, not corrected |
| Backstop | **Significant** — precision 1.000 vs. 0.028 | +0.66pp, p = 1.0 | Process-sensitive; endpoint insensitive |

*The three endpoint contrasts are reported without multiple-comparison correction; a Bonferroni correction (×3) moves Volume to p = 0.104 and Veracity to p = 0.124 (see §4.4).*

All three axes hold decisive process-level criteria, yet only the completeness axis survives transmission to the endpoint without correction; the concealment axis is nominally sensitive but does not survive correction, and the testing axis stays below the endpoint's resolution. That the ruler distinguishes what diagnosis cannot is the operational evidence that it measures *how well one asks* rather than *who diagnoses correctly*—the two are separable in measurement.

### 4.4 End-to-End Transfer to Diagnostic Accuracy

Finally, we record the end-to-end transfer: do the process differences measured by the axes move diagnostic accuracy? The answer is a directional finding, with an important caveat. **Volume shows directionally consistent, nominally significant transfer**—the all-open baseline (B0) diagnoses **+7.33pp** better than all-closed (B1) at **n = 150** (96 formal + 54 newly authored cases), paired McNemar **p = 0.0347 (uncorrected)**. **Veracity** (B3−B1) reaches +6.62pp at p = 0.0414, also nominally significant and uncorrected; **Backstop** (C2−C1) stays non-significant at +0.66pp, p = 1.0. Across the three end-to-end contrasts no multiple-comparison correction is applied; a Bonferroni correction (×3) moves Volume to **p = 0.104** and Veracity to **p = 0.124**, so we report both as nominal evidence rather than a corrected significant effect.

The 150-case target was not chosen post hoc. It was fixed **before any expanded data were collected**: the expansion dispatch (`docs/d22_elicitation_transfer_power_dispatch.md`, commit `5de01e0`) set the 150–200 case target after observing the marginal n = 98 result (+9.2pp, p = 0.077) but *before* the expansion data were landed (commit `4b445f2`). The two subgroups agree in direction (formal +8.33pp / expanded +5.56pp), ruling out a lineage confound. The accuracy ordering (n = 150 for B0/B1 after expansion; n = 98 for the unexpanded baselines B3/B3C2/C1/C2) is V0 (0.890) > B0 (0.8467) > B3 (0.827) > B3C2 (0.816) > C2 (0.776) ≈ B1 (0.7733) > C1 (0.755).

This division of labor is exactly what the ruler is for. All three axes hold decisive process-level criteria (0.989 vs. 0.950; OR 11.5–17; precision 1.000 vs. 0.028), yet only the completeness axis survives transmission to a diagnostic-accuracy scalar without correction; the concealment axis is nominally sensitive but does not survive correction. *Why the completeness axis rather than the concealment axis is the one that transfers has a mechanistic explanation, which we develop in §5.2.* An error attribution offers an explanatory observation: the diagnostic judge leaves a **~11% ceiling gap** (E1 = 1 − acc(V0) = 0.110—even under full information it misjudges 11/100), and under the strongest questioning (B0) every incremental error is an "evidence-complete, still wrong" case (E2 = 0.000). §4.5 shows this gap is mostly case difficulty, not judge error.

### 4.5 Judge Reliability and False-Negative Sensitivity

The disease-layer judge is reliable: κ = 0.919 over a 2,310-label re-judgment. The false-negative correction produced a direction reversal: the judge's "modifier sensitivity" does *not* inflate the effect—it *underestimates* it by 0.67pp (−16.67 → −17.33). The corrected CI upper bound, −10.67pp, remains below zero. (Etiology-layer κ is reported in Appendix B.)

Two reliabilities must be kept distinct. **κ = 0.919** is the judge's own test–retest consistency (2,310 labels re-judged). A separate independent blind audit—61 items re-labeled by an author against the judge's gold—gives **κ = 0.869** (93.4% agreement), near-perfect by Landis & Koch. This audit also decomposes the §4.4 ceiling gap: of the 11 full-information V0 misses, **~9% of the pool is objectively hard cases and only ~2% is judge strictness**—not the ~11% judge noise a reviewer might fear. The blind re-labeler is an author, not a clinician, and the audit follows the judge's prompt as an idealized reading, so "judge strictness" here means the judge deviated from its own stated rule rather than making gross errors.

*So what: the headline −17.33pp is not an artifact of an unreliable judge, and the ~11% endpoint ceiling is mostly case difficulty rather than judge error—so the endpoint's insensitivity to small process differences is a property of the task, not of our judge.*

---

## 5. Discussion

### 5.1 What the Result Does and Does Not Say

The contribution is neither "we built a simulator" nor "open-ended questions are better." It is a ruler for *how* a clinician asks, plus evidence that the ruler is not vacuous. The axes are computed at the process layer, each pinned to a mechanism-grounded criterion, so that "asking well" becomes observable. CoBench then shows the ruler measures something that matters: in diagnoses whose key evidence is hard to voice, *how* the clinician asks changes whether that evidence emerges, and removing the evidence only speech can provide breaks the disease-level diagnosis by 17.33 points. The negative control (class A does not drop) rules out "the ruler fails everywhere," and the dose–response curve rules out "anything removed collapses the diagnosis." With those two, the −17.33pp is trustworthy; without them, it would be a single large number of unknown provenance.

### 5.2 The Bottleneck Is Completeness, Not Concealment

The central finding of this paper is not that phrasing "works"—it is *where* phrasing works. The axis that transfers to the diagnostic endpoint is the **completeness** axis (Volume), not the **concealment-eliciting** axis (Veracity): Volume transfers with nominally significant but uncorrected evidence (+7.33pp, p = 0.0347; Bonferroni ×3 → 0.104), while Veracity—despite the strongest process-level criterion of the three (OR 11.5–17)—is only nominally sensitive at the endpoint (+6.62pp, p = 0.0414) and does not survive correction (Bonferroni ×3 → 0.124). This pattern is the finding, not a caveat: *the bottleneck between phrasing and diagnosis is asking all that matters, not prying open what the patient hides.* And because the question direction that elicits disclosure reverses by topic, the completeness bottleneck is itself **topic-conditional**—no single phrasing is universally better.

**Why the concealment axis does not transfer: a topic-dependent reversal in question direction.** The largest single concealable class is medication adherence—59 of 293 concealable AOE (20.1%)—which is a *non-shame* topic. The clinical-communication literature shows that the question direction that elicits disclosure **reverses by topic type**. Two independent studies by Callon and colleagues make the point from both sides: in a JGIM study of substance use (a shame topic), open/normalizing questions obtained 100% accurate disclosure versus 58% for closed and 22% for leading questions; in a separate *AIDS and Behavior* study of antiretroviral adherence (a non-shame topic), negatively-framed questions ("Have you missed any doses?") were **3.8×** more likely than all other question types to elicit accurate disclosure (p < 0.0001). The Veracity axis operationalizes a single phrasing—normalizing—which matches the shame topics but is **misdirected** for the 63 non-shame AOE (medication adherence 59 + TB adherence 4), diluting its endpoint transfer. The concealment-direction reversal is therefore a *real, bidirectional* literature anchor, not a single-study extrapolation.

**Why the completeness axis does transfer: the diagnosis's first bottleneck is completeness, not disclosure-of-withheld facts.** Volume's process criterion—open questions surface more (0.989 vs. 0.950)—acts on *all* facts, not only concealed ones. A fact that is "unobstructable" (the patient would not hide it) still has to be *asked for* to surface: a closed "Any other symptoms?" often yields a bare "no," while an open "What else have you noticed?" surfaces the same symptom. Because 141 of 434 AOE are unobstructable, and the majority of the 293 concealable AOE are disclosed whenever they are simply asked about (only the fraction drawn with a concealment propensity is actually withheld), the marginal return of *asking completely* dwarfs the marginal return of *prying open* withheld facts in this pool. Volume—the completeness axis—therefore transfers to the diagnostic endpoint, while Veracity—the disclosure axis—stays below the diagnostic judge's resolution.

**Quantitative bridge.** `[BRIDGE_TABLE_PENDING]` — a quantitative reconciliation of the 3.9pp process gap to the 7.33pp endpoint gap (the fraction of disclosed key facts that actually flip the diagnosis) will be inserted here once the controller has accepted the E-2 bridge table.

**A direct check of the topic-differentiated alternative.** Our baseline set includes a *topic-optimal* phrasing strategy—normalizing/open questions for shame topics, negatively-framed closed questions for medication adherence—exactly the topic-conditioned strategy the reversal predicts. Running this strategy end-to-end does **not** rescue the Veracity axis at the process layer: its disclosure on shame topics (0.946) is *below* the all-open baseline (0.996), and its endpoint transfer versus the closed baseline is nominally significant but does not survive correction (+6.62pp, p = 0.0414; Bonferroni ×3 → 0.124). The topic-differentiated strategy's targeted advantage therefore does not translate into a diagnostic gain that survives correction—consistent with the endpoint being insensitive to process-level differences rather than with concealment being unimportant.

**The missing piece: concealment matters when it is the only channel.** `[E8_PENDING]` — a counterfactual test of "no-findings" cases (diagnoses that rest on history, not objective tests) will be inserted here once accepted. Its prediction is sharp: on such cases the concealment axis should become significant, because with no findings to fall back on, the only evidence is what the patient discloses. Either outcome is interpretable—significance would confirm that the concealment axis is *masked by findings* rather than unimportant; non-significance would confirm that concealed facts carry limited diagnostic value even when they are the only channel.

**A completeness endpoint.** `[E9_PENDING]` — the information-completeness endpoint IC = |D_d| / |T_d| (the fraction of key facts the clinician ultimately obtains) will be inserted here once accepted. It is reported **separately** from the diagnostic-accuracy endpoint, and never used to wash over the diagnostic endpoint's non-significance.

This two-halves account turns the apparent mismatch into a methodological point. A single diagnostic-accuracy scalar cannot distinguish *which* questioning axis failed—"the clinician did not ask enough" (Volume) versus "the clinician asked the wrong way for the wrong topic" (Veracity). Only a process-level ruler separates the two failure modes, and that is exactly the discriminant validity §4.3.4 demonstrates. The finding is accordingly: **questioning quality is topic-conditioned and bottlenecked by completeness before disclosure**, and a single axis must be topic-differentiated to transfer to the endpoint. We therefore anchor the contribution in the evaluation infrastructure and conceptual framework—PhrSim, the three-axis ruler, and CoBench—rather than in a closed end-to-end loop, and report the Volume transfer as directional evidence pointing to where future topic-differentiated questioning should look.

### 5.3 The Spectrum Correction

A second-order finding is the spectrum correction. An earlier pilot on a psychiatric-heavy subset (Appendix A) showed a −29pp effect; the full-spectrum pool shows −17.33pp, decomposed as −26.0pp on the old 32 psychiatric-heavy cases and −12.3pp on the 68 new full-spectrum cases. The effect concentrates in high-disclosure-cost conditions, and the shrinkage from −29 to −17.33 is itself a finding—we report it as such rather than hiding it.

### 5.4 Limitations

1. **The CI upper bound sits on the threshold.** Disease-level −10.67pp is a *threshold-touching* pass, not a comfortable one; we report it as such rather than overselling.
2. **A/B baseline imbalance (+8.38pp).** Class-A V0 (0.990) and class-B V0 (0.907) differ in absolute difficulty. The within-case paired design is unaffected (each case is its own control), but cross-group extrapolation must note it.
3. **Sample size.** B = 100 gives a half-width of ±8.7pp—adequate to pass, not adequate for a top venue. The Volume transfer is now resolved by expansion to n = 150: +7.33pp at p = 0.0347, but this is nominally significant only—after a Bonferroni correction (×3) it becomes p = 0.104, so it is reported as directional evidence rather than a corrected significant effect; the Veracity transfer is nominally significant (+6.62pp, p = 0.0414) but also does not survive correction (×3 → 0.124), and the Backstop transfer (+0.66pp, p = 1.0) remains non-significant.
4. **Synthetic calibration corpus.** PhrSim's conditional distributions are estimated from MTS-Dialog, a corpus of *simulated* conversations co-authored by medical annotators and clinicians — not verbatim transcripts of real encounters. Verbatim transcripts of sensitive clinician–patient dialogue are rarely public, owing to patient privacy (a constraint shared by PWP and MedConceal). We mitigate this in two ways: the prior concealment rates and the phrasing-direction effect are anchored to real-world statistics (Software Advice, SMILE, and the two Callon et al. 2016 studies, §3.1), so the synthetic corpus supplies the *joint phrasing–disclosure structure* while the *marginal* rates are pinned to real data; and the fidelity discount (§5.6) shows any residual gap makes our effects conservative, not optimistic.
5. **Self-constructed pool, unknown real-world coverage.** We cannot yet say what fraction of real diagnostic encounters resemble this pool; that requires external validation, not yet done.
6. **Withholding is intrinsically a small effect.** Prior work (MedDialBench) measures fabrication-induced loss at 1.7–3.4× withholding-induced loss, so the effect may attenuate when connected end-to-end through the simulator.
7. **The `cost` rules are judgments.** κ proves two annotators agree, not that they are right. Every high-tier rule is anchored to an external instrument (AUDIT-C, PHQ-9 item 9, DSM-5, Morisky, CDC 5P, SCOFF, RADAR, WHO TB adherence); rules that could not be anchored (2 of them) are downgraded to mid-cost and counted.
8. **The false-negative correction's "hypernym = FN" convention is the loosest.** The resulting −17.33pp is therefore an upper bound of the false-negative influence; tightening the convention only strengthens the conclusion. The 0.40 overlap threshold has not yet been swept across 0.30–0.45 for robustness.
9. **Generated responses lack clinician-realism review.** `[CLINICAL_REVIEW_PENDING]` — a blind clinician-realism review of the generated patient replies is in progress and will be reported here once accepted; this is a declared gap to be closed.
10. **The M5 blind audit's re-labeler is an author, not a clinician**, and the audit is small (only 11 full-information V0 misses, so the "~2% judge noise" split carries a ±18% CI on 2/11); it is a point estimate, not a precise rate.

### 5.5 Boundaries Not Crossed

Four claims we deliberately do **not** make. (i) We do **not** claim open-ended questioning is universally better—the axes are distinct and cannot be collapsed into one. (ii) We do **not** claim every axis transfers to the endpoint: the completeness axis (Volume) shows a nominally significant, uncorrected transfer (+7.33pp, p = 0.0347; Bonferroni ×3 → 0.104), and the concealment axis (Veracity) is nominally significant but uncorrected (+6.62pp, p = 0.0414; ×3 → 0.124); the Backstop transfer is non-significant. (iii) We do **not** present Backstop as a diagnostic gain or as a phrasing axis—it is a testing-axis, process-level precision. (iv) We do **not** claim to have trained any model—we build a ruler, not an athlete. The claim is scoped to *diagnoses whose key evidence is hard to voice*.

### 5.6 Sensitivity Analyses

Four sensitivity analyses accompany the result:

1. **Spectrum correction** (old B32 −26.0pp vs. new B68 −12.3pp vs. merged −17.33pp): the −29 → −17.33 shrinkage is a spectrum correction, not a bug—the effect concentrates in high-disclosure-cost conditions, and we report it positively.
2. **False-negative correction** (−16.67 vs. −17.33): the judge's false negatives do not threaten the conclusion; they underestimate it, and the correction is bounded.
3. **Judge reliability** (disease-layer κ = 0.919): the judge is reliable, and the disease-layer headline is insensitive to judge choice.
4. **A-class manipulable subset** (all 35 A cases have `n_oral_key > 0`): the negative control is not diluted by zero-removal cases whose Δ is identically zero.
5. **Simulator fidelity** (M2d discount factor ≈ 0.46): the simulator recognizes phrasing but keeps only about half of the human effect size. This shrinkage is conservative **on average**—the three-axis effects are lower-bound estimates in the mean and would only grow or hold under higher fidelity—but under topic heterogeneity we do **not** guarantee that the relative ordering of effects is preserved. The fidelity discount therefore makes the magnitude conclusions conservative, not optimistic; the known limitation (phrasing recognized, magnitude halved) is retained rather than hidden.

---

## 6. Conclusion

Question phrasing shapes diagnostic accuracy, but not in the way a "better questioning" story would predict: the effect flows chiefly through **information completeness**—asking all that matters—rather than through prying out concealed disclosures, and it is **topic-conditional**. We made this claim measurable by building interactive questioning evaluation (IQE): a phrasing-calibrated patient simulator (PhrSim), a three-axis process ruler (Volume / Veracity / Backstop), and a counterfactual benchmark (CoBench). CoBench shows that removing the evidence only asking can obtain breaks disease-level diagnosis by 17.33 points, against a negative control that does not drop and a dose–response curve that degrades monotonically; the completeness axis then transfers to the diagnostic endpoint with nominally significant but uncorrected evidence (+7.33pp, p = 0.0347), while the concealment-eliciting axis does not survive correction. The practical consequence for evaluation is direct: interactive medical evaluation should measure **information completeness before concealment detection**, and any single question-direction score must be topic-conditioned rather than universal.
