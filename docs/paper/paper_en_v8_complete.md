# Where Questioning Changes the Diagnosis: A Patient-Simulator Study of a Disease-Ontology Boundary

> **Draft for internal review (v8, complete evidence chain — D-54).** This revision integrates the four D-53 evidence-chain results (R1–R4) into v7, so the paper no longer carries "deferred" caveats that D-53 has already closed. The narrative spine is unchanged from v7: *how the clinician asks → what the simulator discloses → the diagnostic result*, with the main finding of *where* that chain acts (a disease-ontology boundary). No experiment is added and no headline number changes; G2's −0.62 → −0.68 is a faithful re-report after removing one label-leftover case, not a changed number. Every figure traces to the D-52/D-53 ledgers. Title is candidate 1 (working); final wording and title are open for the controller. Author/affiliation placeholders to be completed.
>
> **Title candidates (for controller decision):**
> 1. *Where Questioning Changes the Diagnosis: A Patient-Simulator Study of a Disease-Ontology Boundary* (working title)
> 2. *When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary*
> 3. *The Patient Simulator That Shows Questioning Works Only Where the Criteria Count Behaviors*

---

## Abstract

A **phrasing-calibrated patient simulator (PhrSim)** turns *how* a clinician asks into *what* the patient discloses, making the chain from question phrasing to disclosed evidence to diagnosis a measurable object. The chain does not act uniformly — it is modulated by a sharply bounded **disease ontology**. For **behavior-defined disorders**, whose diagnostic criteria *are* the behaviors themselves (substance use, bulimic compensatory behaviors, behavioral addictions), phrasing flips the diagnosis by **breaking the evidence-chain threshold**: it induces the cumulative loss of behavior facts until the count falls below the DSM-5 criterion line. For **organic disorders**, whose criteria are pathophysiological, phrasing shifts etiology attribution but not the diagnosis itself. The boundary is set from both sides: on a 398-case behavior-defined pool, open versus leading questioning moves disease-level accuracy by **+12.56 points** (McNemar p = 1.5×10⁻¹²), whereas on a 150-case organic control the same contrast moves **−0.62 points** (p = 1.0). The mechanism is quantitative: a dose decomposition attributes the entire +12.56 points to the patients who lose 2–4 behavior facts and fall below the threshold, closing the number exactly. Code and data are available at https://github.com/YongJieLai/medphrasing-bench.

---

## 1. Introduction

With the rapid deployment of medical large language models, evaluation has shifted from single-turn question answering toward multi-turn diagnostic interviews, in which the model must actively elicit information from a patient. Yet the evaluator's eye still rests only on the endpoint — whether the diagnosis is correct. The interview is treated as a channel for retrieving facts rather than as behavior worth measuring: as long as the diagnosis is right, asking "Are you taking your medication?" and asking "How often do you miss a dose?" score identically, even though only the latter can surface the non-adherence a patient would rather hide.

Measuring *how* the clinician asks requires a patient on the other side — an object that answers, discloses, and conceals. And here is the gap: every existing patient simulator hardcodes the answer. It either writes an "open-ended = verbose" rule into the prompt, or gates disclosure behind a fixed count, or ignores phrasing altogether. A rule written into the system cannot serve as evidence about the system: it is circular. What is missing is a patient whose disclosure is a *measured* function of the question asked — calibrated from real dialogue, not asserted by the author.

We build that patient. **PhrSim** is a phrasing-calibrated patient simulator whose disclosure function is *estimated* from 5,325 physician-question / patient-answer pairs in a clinician–patient dialogue corpus. It makes the variable that everyone else hardcodes — how the question is phrased — enter the disclosure function as a continuous, data-calibrated quantity. Once that object exists, the whole chain becomes measurable: *how the clinician asks → what the patient discloses → the diagnostic result*. We formalize the task as **interactive questioning evaluation (IQE)** and close the chain with a judge that reads only the disclosed evidence, never the question wording, so that the last link — evidence to diagnosis — is not contaminated by the phrasing that produced it.

What we find is a **boundary, not a gradient**. The chain does not move diagnosis uniformly. It moves it for **behavior-defined disorders** — substance use, bulimic compensatory behaviors, behavioral addictions — whose diagnostic criteria *are* the behaviors themselves; and it leaves **organic disorders** — whose criteria are pathophysiological and whose diagnosis rests on objective tests — essentially untouched. On the behavior-defined side the effect is large and highly significant (**+12.56 points**, p = 1.5×10⁻¹²); on the organic side it is null (**−0.62 points**, p = 1.0). The mechanism that produces this asymmetry is **evidence-chain threshold breaking**: one behavior fact is redundant for the diagnosis, but the cumulative loss of several facts drops the count below the DSM-5 criterion threshold, and that is exactly where the diagnostic flip concentrates. A dose decomposition closes the headline number exactly, and a prospective threshold manipulation reproduces the same non-linear break.

Our contribution is threefold. **(i)** A **phrasing-calibrated patient simulator (PhrSim)** — the first to make *how* a clinician asks a measured function of disclosure, estimated from real dialogue rather than hardcoded, and the instrument that turns the question–disclosure–diagnosis chain into a measurable object. **(ii)** A **disease-ontology boundary** — the first demonstration that whether this chain reaches the diagnosis is decided by what kind of disease is being diagnosed: large for behavior-defined disorders, null for organic ones. **(iii)** An **evidence-chain threshold mechanism** — an **independently replicated** account of why a small disclosure gap (0.21) produces a large diagnostic gap (12.56 points). Together these turn a benchmark whose old center of gravity was "how well does the clinician ask" into a finding about *where* the simulator matters and *why*.

---

## 2. Related Work

### 2.1 Interactive Diagnostic Evaluation

A growing line of work moves medical LLM evaluation from single-turn question answering to multi-turn diagnostic interviews, in which the model must actively elicit information. Recent systems train clinicians that both diagnose and communicate — for example, **Doctor-R1** (arXiv 2510.04284) couples POMDP planning with GRPO and multi-agent reinforcement learning, rewarded on both a hard diagnostic skill and a soft communication skill. What these works share is the placement of the evaluator: communication is graded *after the fact* by an LLM judge, never *inside* the patient's response. The patient is the stage, not the instrument. Unlike these works, we move the evaluator *into* the patient's disclosure function.

### 2.2 Patient Simulators and the Missing Phrasing

A second line of work builds the patient itself. Four recent simulators illustrate the four ways in which clinician phrasing is absent from the disclosure function — and together they mark the gap this paper occupies:

| Competitor | How the patient decides what to say | Where the "how-asked" effect comes from | Form of phrasing in the disclosure function |
|---|---|---|---|
| **Doctor-R1** (arXiv 2510.04284) | Responses generated inside the patient environment; communication scored post-hoc by an LLM judge | Only into the "soft-skill" reward | Absent (does not change what the patient says) |
| **DeepMind psychiatry** (arXiv 2610.40476) | Prompt-hardcoded binary gate (trust / no trust) | None | Binary switch (not continuous, not data-calibrated) |
| **MAQuE** (arXiv 2509.24958) | Gated disclosure of at most 3 AIUs per turn | None | Absent (however well asked, the number released is fixed) |
| **Patients With Personality** (arXiv 2606.17441) | "What is asked + HEXACO personality" decides selective disclosure | None | Absent (the function has only the query field plus personality) |

In other words, the phrasing variable appears in *none* of the four. We are the only work that calibrates a *continuous* phrasing→disclosure function on clinician–patient dialogue and traces it through withheld key evidence to the diagnosis.

### 2.3 Phrasing as Signal, Not Confound

A long clinical-communication literature (e.g., Beckman & Frankel 1984) documents that *how* a physician behaves changes the data collected — but reads it as a source of bias to be corrected. We flip that reading: the same sensitivity that is a confound in measurement is the signal itself. The patient's response to phrasing is not noise to be averaged away; it is the very object the simulator exists to measure.

---

## 3. Methods

We instantiate the IQE task as three chained artifacts: a **phrasing-calibrated patient simulator (PhrSim)** that makes phrasing enter the disclosure function, an **eight-dimensional scoring framework** that turns *how* a clinician asks into measurable quantities, and a **counterfactual benchmark (CoBench)** that verifies diagnosis depends on what only asking can obtain. A **blind judge** reads the final link — the evidence-to-diagnosis step — so the chain is measured cleanly from end to end.

### 3.1 PhrSim: The Phrasing-Calibrated Patient Simulator

**PhrSim** makes phrasing enter the patient's disclosure function by *estimating* disclosure statistics from a clinician–patient dialogue corpus instead of hand-writing an "open-ended = verbose" rule into a prompt. Prior simulators hardcode that rule, which is circular: a rule written into the system cannot serve as evidence about it. PhrSim removes the circularity at its root.

**Calibration corpus.** The disclosure statistics are estimated from **5,325** physician-question/patient-answer pairs (**5,425** before rule-based filtering), sourced from **MTS-Dialog**, a corpus of 1,501 simulated clinician–patient conversations co-authored by medical annotators and clinicians. Each pair is coded for openness, leadingness, and multi-barreledness under a written protocol, with encoder agreement **AC1 ≥ 0.77**. The three conditional distributions that drive disclosure are:

| Conditional distribution | Drives | Estimated value |
|---|---|---|
| P(relevance \| openness) | Spillover rate | closed 4.9% / semi 8.1% / open 13.2% |
| P(definiteness \| leadingness) | Agreement rate | neutral 14.2% / mild 36.1% / strong 51.6% |
| P(completeness \| multi-barreled) | Missing-answer rate | single 2.8% / multi 8.0% |

**Real-data anchoring.** The concealment layer is not invented; it is anchored to real-world statistics. Prior concealment rates are drawn from population surveys — **Software Advice (n = 3,075)** for substance use (**0.37**) and medication non-adherence (**0.16**), and **SMILE (n = 2,349)** for sexual history (**0.24**). The *direction* of the phrasing effect is anchored to two independent audio-recorded studies by Callon and colleagues: for shame topics, open and normalizing questions elicit disclosure and leading questions suppress it (*Journal of General Internal Medicine*, substance use in HIV care); for non-shame topics the direction reverses, with negatively-framed questions **3.8×** more likely to elicit accurate disclosure of antiretroviral non-adherence (*AIDS and Behavior*). Six of the eleven concealable topic slots lack a direct literature anchor and use **0.37 as a conservative upper bound**, stated explicitly.

The simulator is organized in three layers. The **statistical layer** decides how many items to disclose, how definite, and how complete, by sampling from the tables above; the **rule layer** encodes the patient's stance from disclosure-cost and phrasing priors; and the **selection layer** picks *which* facts to say. The selection layer is **forbidden from reading the `is_key` flag**, so the patient never volunteers the most diagnostic fact first — this keeps PhrSim from collapsing into a "textbook patient."

### 3.2 The Eight-Dimensional Scoring Framework

The **scoring framework** turns *how* a clinician asks into eight independently-coded dimensions, scored turn-by-turn by a written protocol: **openness, leadingness, multi-barreledness, follow-up, question form, back-chunking, normalizing, and framing**. Five of the eight are **causal dimensions** — they can be manipulated by a controlled clinician template and are the five arms of the main experiment (§4.4): *openness* (open single questions), *leadingness* (leading / shaming wording), *normalizing* (de-stigmatizing framing), *multi-barreledness* (open style plus multiple questions per turn), and *back-chunking* (open style plus a summary before the next question). The remaining three — *follow-up, question form, framing* — are **observational dimensions**: they are scored in natural questioning but are not independently manipulated in this paper's experiments.

The framework is a *measurement layer*, not a claim about diagnosis: it makes "how the clinician asked" observable, so that downstream effects can be attributed to a specific phrasing dimension rather than to "asking well" as an undifferentiated property.

### 3.3 CoBench: The Counterfactual Diagnostic Benchmark

**CoBench** establishes that diagnosis depends on what only asking can obtain, by counterfactually removing the evidence obtainable only by asking and measuring the diagnostic cost. We denote **Ask-Only Evidence (AOE)** as facts obtainable only by asking, and **Findings-Only Evidence (FOE)** as facts independently determinable by exam, lab, or imaging. This opposition is the negative control: a case is **class A** if every gold component is recoverable from objective findings, **class B** if at least one gold component is obtainable only by asking. Removing oral evidence should break B but not A; if it breaks both, the drop is not specific to asking.

The benchmark renders each case in counterfactual variants that remove oral keys, filler oral facts, and everything but the chief complaint, and its headline net effect separates the *value* of withheld information from its mere *volume*. The runner derives the removable set only from the criterion map, with a hard assertion that objective slots are never removed.

### 3.4 Closing the Chain: A Judge That Reads Only the Evidence

The chain's last link — disclosed evidence to diagnosis — must be read cleanly, or the whole chain is measured wrong. We use a **layer-specific judge**: one judge scores the disease layer (the headline), another the etiology layer. The disease-layer judge receives a *clean evidence list* (age, sex, occupation, chief complaint, and the history facts that were actually disclosed) and **never sees the clinician's question wording**. The reason is not stylistic: when the same judge was shown the questions, ~91% of the measured diagnostic effect was the judge reacting to the wording rather than to the disclosed evidence (§4.3). Every headline number in §4.4–4.6 is produced under this protocol, so the disclosed-evidence-to-diagnosis link is read as it actually is.

---

## 4. Experiments

The experiments trace the chain from end to end. Each subsection answers one branch of the central claim and closes with what alternative explanation it rules out.

### 4.1 Patient Fidelity: The Simulator Behaves Like a Patient

Before any diagnostic claim, we establish that the simulator behaves like a patient. Under natural questioning over 188 cases, the openness dimension correlates with information completeness (IC) — the fraction of key facts obtained — at **rho = +0.367** (p < 0.0001). Two counterfactual replays test whether this correlation is an artifact of the simulator's spillover machinery. Removing patient-initiated spillover leaves the correlation at **+0.334**; additionally degrading concealed-history disclosure to its most conservative bound leaves it at **+0.163** (p = 0.026) — weakened but still significant. *So what: the phrasing→disclosure signal is not manufactured by the simulator's convenience features; it survives the conservative replay. This rules out "the ruler is measuring its own machinery."*

### 4.2 Diagnosis Depends on Asking: CoBench

CoBench shows that the diagnosis genuinely rests on what only asking can obtain. Removing all oral key evidence drops disease-level accuracy by **−17.33 points** [−24.67, −10.67] on 100 class-B cases, while removing an equal *volume* of filler oral facts leaves accuracy unchanged — the harm is about *which* facts are withheld, not how many. The negative control holds: on 35 class-A cases whose diagnosis is fully recoverable from objective findings, the same removal costs **−0.95 points** [−2.86, 0.00]. A leakage check confirms class-A diagnoses cannot be guessed from the chief complaint alone (accuracy 0.257 against a 0.40 gate). *So what: withheld ask-only evidence is the load-bearing channel to diagnosis — this is the premise the rest of the paper builds on, and it rules out "asking does not matter at all."*

### 4.3 The Chain Must Be Read Blind

Before locating the real effect, one control is required: the chain's last link must not leak the phrasing. The natural first experiment — does phrasing transfer to diagnosis across the whole pool — produces a deceivingly clean monotone. Over 188 mixed cases, four controlled arms (open > normalizing > closed > leading) order disease accuracy monotonically, with open versus leading at **+11.7 points** (p = 0.0002). The monotone vanishes when the judge reads only the evidence: stripping the question wording collapses the open-versus-leading gap to **+1.1 points** (p = 0.81). Decomposing the effect, only **~9%** is transmitted through what the patient actually disclosed; the remaining **~91%** is the judge reacting to the question wording itself. A case-level reading makes the mechanism concrete: 23 leading-arm and 15 closed-arm cases "improve" once the wording is hidden, because the judge stops being pushed toward the wrong answer by the leading phrasing.

**The judge-side effect is confirmed on the main pool, not just the old pool.** The 188-case artifact is not a small-pool curiosity. Rerunning the 398-case behavior-defined main pool (§4.4) with a **non-blind judge** — one that reads the conversation including the wording — inflates the open-versus-leading gap to **+29.4 points** (open 0.9121 vs. leading 0.6181), **2.34×** the blind gap of +12.56 points. Decomposing the inflation: the dialogue format itself costs −7.3 points (the open arm drops from 0.985 to 0.912), and the leading phrasing contamination adds a net **−16.8 points** on top. *So what: the blind protocol is not a nicety confined to the old pool — it is a hard requirement on the main pool, where a non-blind judge would manufacture an extra 16.8 points of spurious effect. This rules out "phrasing transfers uniformly across the pool" and clears the way to the next question — where, if anywhere, the real effect lives.*

### 4.4 The Disease-Ontology Boundary (Main Finding)

The real effect is confined by what kind of disease is being diagnosed — that is, by *where the simulator's disclosure actually feeds the diagnosis*. Two lines of evidence set the boundary from both sides, and a third shows it is a continuous curve rather than two points.

**The boundary, established by judge counterfactual.** On 77 sensitive-history cases, we counterfactually delete the sensitive-history facts and re-judge. Only **24 cases (31%)** lose accuracy when the sensitive history is removed — these are precisely the **behavior-defined disorders** (substance use, bulimia, behavioral addictions, and related), whose diagnostic criteria *are* the behaviors; the 24 lose on average **0.83** accuracy. In **39 cases (51%)** the judge still diagnoses correctly from objective findings — these are **organic disorders** (STIs, hepatitis, pancreatitis, COPD), whose criteria are pathophysiological; the remaining cases are floor cases (7, never diagnosed even in full), anomalous (4, better without the history), or structurally non-concealable (3). The sensitive history is disease evidence in the first group and only etiology in the second.

**The boundary, measured end-to-end.** On a 398-case behavior-defined pool (substance 297 / eating 33 / behavioral 68), open versus leading questioning moves disease-level accuracy by **+12.56 points** (McNemar 52:3, **p = 1.5×10⁻¹²**). The three behavior-defined subgroups agree in direction: substance +11.0, eating +23.3, behavioral +14.2 points. On a 150-case organic control, the same contrast moves **−0.62 points** (2:1, **p = 1.0**) — the leading arm even suppresses disclosure (0.45 versus 0.67), yet accuracy barely moves, because objective findings carry the diagnosis. The etiology layer confirms the reverse direction: conditional on a correct diagnosis, open versus leading etiology accuracy is even *reversed* (−0.0169), so phrasing re-attributes etiology without moving the diagnosis.

**The null side is true equivalence, not a detection-power failure.** A case-by-case adjudication of the organic control rules out the objection that 150 cases were simply too few. Of 111 non-sensitive-history cases, only **one** (X-MCI-0052, a mild-cognitive-impairment case whose "cognitive decline" complaint was mislabeled as concealable social history under a D-45 label leftover) actually lost accuracy when its sensitive history was deleted; the rest held their diagnosis from objective findings. Removing this non-behavior-defined case and re-reporting on the cleaned **n = 148** gives **Δ = −0.68 points** (2:1) — directionally identical to the original −0.62. A **TOST equivalence test** passes even the strict **±2pp** bound (90% CI [−0.0189, +0.0055]): the organic side is *equivalent*, not merely "not significant."

**The boundary is a continuous dose curve.** Ordered by the share of behavior-defined cases, the open-versus-leading effect climbs monotonically: **0% behavior-defined (−0.62) → ~13% (+1.1, the 188 mixed pool) → 50% (+6.17, a directed 100/100 mix) → 100% (+12.56, the G1 depth pool)**. The 50% point (+6.17) sits within 0.2 points of the weighted average of the two ends (0.5×(−0.62) + 0.5×12.56 = +5.97), confirming that the effect dilutes near-linearly with the share of organic cases. *So what: the disease-ontology boundary is set from both sides and is continuous in between — significant on the behavior-defined side, equivalent on the organic side, and near-linearly diluted in the mixed middle. This rules out "phrasing affects diagnosis everywhere" and "the boundary is a single-pool artifact" at once, and turns the null into evidence about the kind of disease for which the simulator matters.*

### 4.5 The Mechanism: Evidence-Chain Threshold Breaking

Why does a disclosure gap of only 0.21 (open 0.998 vs. leading 0.79) translate into a 12.56-point diagnostic gap? The answer is **threshold breaking, not selective suppression** — and it is now a *measured* property of the judge, not merely a fitted curve.

**The selective-suppression alternative is falsified.** If leading questions selectively suppressed the *discriminative* facts while leaving the rest, the suppressed facts should carry above-average diagnostic weight. They do not: the marginal diagnostic weight of leading-concealed facts is *no higher* — indeed slightly *lower* — than the population mean, with a permutation test at **p = 0.906**. The suppression is approximately uniform, not targeted.

**The threshold account closes the number exactly.** A dose decomposition groups the 398 cases by how many behavior facts the leading arm loses (k = 0–4) and reads the diagnostic drop at each dose:

| Concealed facts (k) | Cases | Open accuracy | Leading accuracy | Drop |
|---|---|---|---|---|
| 0 | 245 | 0.984 | 0.984 | 0.000 |
| 1 | 62 | 0.984 | 0.952 | 0.032 |
| 2 | 35 | 1.000 | 0.790 | 0.210 |
| 3 | 39 | 0.983 | 0.368 | 0.615 |
| 4 | 17 | 0.980 | 0.000 | 0.980 |

The dose-weighted sum Σ(drop × cases)/398 = **+0.1256**, closing the 12.56 points exactly (error < 0.001). The curve is sharply non-linear: **84%** of single facts have strictly zero marginal effect (455/540; 86.1% if near-zero-with-negative facts are included) — one fact is redundant — but losing 3–4 facts breaks the diagnosis.

**The mechanism is measured, not just fitted.** The dose decomposition recounts the D-49 data; to show the threshold is a property of the judge's behavior rather than of question phrasing, we reproduce it *prospectively*: on a 150-case sample we delete facts directly — with **no question phrasing involved** — down to k retained sensitive-history facts (k = 0–4) and re-judge. The accuracy climbs **0.000 → 0.400 → 0.631 → 0.938 → 0.967** as facts are retained, with the same non-linear break at the threshold that the observational side showed. Per-disorder, the break aligns with the DSM-5 criterion structure: substance-use disorders (count-based ≥2/11) hold at ≥2 facts (0.817) and collapse at 1 (0.506); behavioral addictions (count-based ≥3) hold at ≥3 (0.994) and collapse at 2 (0.789); bulimia (conjunctive: binge *and* compensatory behaviors) requires all three — at 2 retained facts accuracy is 0.020, at 3 it is 0.960. The threshold break is therefore a measured property of the judge, not an artifact of how questions induce concealment.

*So what: the mechanism is uniform suppression × a diagnostic threshold, now independently reproduced by direct fact deletion — not selective suppression, and not a question-phrasing artifact. This rules out the "smart concealment" account and explains, quantitatively, why a 0.21 disclosure gap becomes a 12.56-point diagnostic gap.*

### 4.6 Breadth-Pool Robustness

The direction reproduces on a broad pool. On a 1,000-case sample of the 5,049-case breadth pool (seed 42), open versus leading moves disease accuracy by **+13.50 points** (McNemar 144:9, p = 1.9×10⁻³²), consistent with the depth-pool +12.56. *So what: the behavior-defined effect is not an artifact of the depth pool's construction; it is reproduced in a separate, larger sample.*

---

## 5. Discussion

### 5.1 What the Finding Is

The contribution is not "open-ended questions are better." It is a **patient simulator** that makes the question–disclosure–diagnosis chain measurable, and a **boundary** on where that chain acts: question phrasing flips the diagnosis *only where the diagnostic criteria are the behaviors themselves*, and it does so through a **threshold mechanism** that is quantitative, closed, and independently reproduced. Where the criteria are pathophysiological, phrasing re-attributes etiology but does not touch the diagnosis — and this null is now *true equivalence*, not a power failure. The chain is trustworthy only because its last link — evidence to diagnosis — is read by a judge that never sees the wording.

### 5.2 The Boundary, Read Carefully

The +12.56 points is measured on a *directed synthetic pool* in which the sensitive history is made the sole discriminative evidence (class-A rate 98.8%). It is therefore an **upper-bound estimate of the effect size**, not a field estimate of how often real mixed-case pools will show this magnitude. What generalizes is the *boundary and the mechanism*, not the number. The breadth pool (§4.6) shows the direction holds, and the four-point dose curve (§4.4) shows the boundary is continuous; neither licenses a point estimate for real-world mixed populations.

### 5.3 The Mechanism, Read Carefully

The dose decomposition closes 12.56 points by recounting the same D-49 data, but the mechanism no longer rests on that single recount: a prospective threshold manipulation (§4.5) deletes facts directly and reproduces the same non-linear break at the DSM-5 threshold line, with per-disorder breaks aligned to the criterion structure. The "≥2 criteria" threshold remains a DSM-5 logical inference, not a psychological measurement of the judge — the judge's behavior shows a continuous dose–response consistent with a threshold, not a strict step. One caveat carries over: the prospective manipulation inherits the D-51 Δ table to set its fact-deletion priority, so it is not *fully* independent — but its threshold-line alignment depends only on "delete down to k facts," not on the Δ table.

### 5.4 Limitations

1. **Directed synthetic pool.** The depth pool maximizes the sensitive history's discriminative role; the +12.56 points does not extrapolate to real mixed-case pools (§5.2).
2. **The organic-control re-report.** The cleaned organic control (n = 148, Δ = −0.68) is a faithful re-report after removing one label-leftover case (X-MCI-0052); it is directionally identical to the original 150-case −0.62, not a changed headline number.
3. **Prospective replication inherits the Δ-table.** R1's fact-deletion priority uses the D-51 Δ table, so the replication is not *fully* independent; its threshold-line alignment (P1c), however, depends only on "delete down to k facts," not on the Δ table, so the conclusion is robust.
4. **The 50% mixing point is constructed.** The R4 mixed pool is a directed 100/100 construction, not a real population; it demonstrates boundary continuity, not a real-world prevalence point estimate.
5. **Synthetic calibration corpus.** PhrSim's conditional distributions are estimated from MTS-Dialog, a corpus of *simulated* conversations co-authored by medical annotators and clinicians — not verbatim transcripts of real encounters. The marginal concealment rates and the phrasing-direction effect are anchored to real-world statistics (Software Advice, SMILE, the two Callon et al. 2016 studies), so the synthetic corpus supplies the joint structure while the margins are pinned to real data.
6. **The "uniform suppression" claim is directional.** The concealment-rate contrast between discriminative and secondary facts (permutation p = 0.906) is not a strict uniformity test; the conclusion that suppression is *not selective* is robust, but "perfectly uniform" is an approximation.
7. **Judge-level threshold is inferred.** The threshold logic is a DSM-5 reading of the dose curve, not a measured mental mechanism of the judge.
8. **Content-safety losses.** Two organic-control cases (one leading, one normalizing) triggered a content filter and were dropped (0.7% of the control arm), recorded as such.

### 5.5 Boundaries Not Crossed

We do **not** claim phrasing affects diagnosis for organic disorders — the organic side is null by design (−0.62 on the original 150 cases; −0.68 after removing one label-leftover case), and the TOST test confirms equivalence, not merely non-significance. We do **not** claim a field estimate of effect size — +12.56 is an upper bound on a directed pool, and the four-point curve shows boundary continuity, not a prevalence point estimate. We do **not** claim selective suppression of discriminative facts — that hypothesis is falsified (p = 0.906). We do **not** claim the prospective threshold replication is *fully* independent — it inherits the D-51 Δ table for deletion priority, though its threshold alignment does not. And we do **not** claim any diagnostic endpoint is "washed over" by an information-completeness proxy.

---

## 6. Conclusion

We build a **phrasing-calibrated patient simulator (PhrSim)** that makes the chain from *how a clinician asks* to *what the patient discloses* to *the diagnosis* measurable, and we find that this chain acts along a sharply bounded disease ontology. For behavior-defined disorders — substance use, bulimic compensatory behaviors, behavioral addictions — phrasing breaks the evidence-chain threshold, inducing the cumulative loss of behavior facts until the count falls below the DSM-5 criterion line; for organic disorders it leaves the diagnosis untouched, and that null is now *true equivalence*. The mechanism is quantitative, closes exactly, and is independently reproduced: a 0.21 disclosure gap becomes a 12.56-point diagnostic gap through uniform suppression × threshold breaking, not through selective concealment. The practical consequence is direct: any claim about how questioning shapes diagnosis must state *for which diseases* the claim holds — and a patient simulator calibrated from real dialogue is the instrument that lets such a claim be measured in the first place.

---

## References

1. Li, J. et al. *Agent Hospital: A Simulacrum of Hospital with Evolvable Medical Agents.* arXiv:2405.02957.
2. *MedConceal.* arXiv:2604.08788 (COLM 2026).
3. *MedDialBench* (NeurIPS 2026 Datasets & Benchmarks).
4. *REVEAL* (ICLR 2027, withdrawn).
5. *DOCTOR-R1* (ICLR 2026).
6. *ProMed* (ACL 2026).
7. *MedClarify*.
8. *MAQuE.* arXiv:2509.24958.
9. *SAPS.* arXiv:2403.08495.
10. *PWP.* arXiv:2606.17441.
11. *Interactive diagnosis and the Liebig's-law view of questioning.* arXiv:2501.09484.
12. *MAI-DxO / SDBench.* arXiv:2506.22405.
13. Beckman, H. B. & Frankel, R. M. (1984). The effect of physician behavior on the collection of data. *Annals of Internal Medicine*.
14. MTS-Dialog: a corpus of simulated clinician–patient conversations co-authored by medical annotators and clinicians (source of the 5,325 calibration pairs).
15. Callon, W., Beach, M. C., Saha, S., et al. (2016). Assessing problematic substance use in HIV care: which questions elicit accurate patient disclosures? *Journal of General Internal Medicine*, 31(10), 1141–1147.
16. Callon, W., Saha, S., Korthuis, P. T., et al. (2016). Which clinician questions elicit accurate disclosure of antiretroviral non-adherence when talking to patients? *AIDS and Behavior*, 20(5), 1108–1115.
17. Abidi, L., Oenema, A., van den Akker, M., & van de Mheen, D. (2018). Do general practitioners record alcohol abuse in the electronic medical records? *Current Medical Research and Opinion*, 34(4), 567–572. (SMILE cohort, n = 2,349.)
18. Software Advice. (2014). *Patient Deception Report 2014* (patient honesty survey, n = 3,075).
