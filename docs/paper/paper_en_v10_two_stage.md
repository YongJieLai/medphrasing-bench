# Where Questioning Changes the Diagnosis: A Patient-Simulator Study of a Disease-Ontology Boundary

> **Draft for internal review (v10, targeting ICML 2026).** Two-stage narrative rewrite per D-56/D-57: the single chain "how the clinician asks → diagnosis" is split into "how the clinician asks → information collection" (measured at three outlets, §4.2) and "information collection → conditional diagnosis" (four-point gradient + organic null, §4.4). Headline numbers unchanged (+12.56 / −0.62 / +13.50 / 0.125628). §4.1 external validity (Callon reproduction) is left blank pending D-55. TODO for camera-ready: ICML double-blind anonymization, Impact Statement, Conflict-of-Interest Disclosure, icml2026.sty.
>
> **Title candidates (for controller decision):**
> 1. *Where Questioning Changes the Diagnosis: A Patient-Simulator Study of a Disease-Ontology Boundary* (working title)
> 2. *When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary*
> 3. *The Patient Simulator That Shows Questioning Works Only Where the Criteria Count Behaviors*

---

## Abstract

A **phrasing-calibrated patient simulator (PhrSim)** turns *how* a clinician asks into *what* the patient discloses, making the chain from question phrasing to disclosed evidence to diagnosis a measurable object. We find that this chain does not act uniformly: it is modulated by a sharply bounded **disease ontology**. For **behavior-defined disorders** — substance use, bulimic compensatory behaviors, behavioral addictions — phrasing flips the diagnosis by **breaking the evidence-chain threshold**, inducing the cumulative loss of behavior facts until the count falls below the DSM-5 criterion line; for **organic disorders**, whose criteria are pathophysiological, phrasing shifts etiology attribution but not the diagnosis itself. The boundary is set from both sides: on a 398-case behavior-defined pool, open versus leading questioning moves disease-level accuracy by **+12.56 points** (McNemar p = 1.5×10⁻¹²), whereas on a 150-case organic control the same contrast moves **−0.62 points** (p = 1.0). A dose decomposition attributes the entire +12.56 points to the patients who lose 2–4 behavior facts and fall below the threshold, closing the number exactly.

---

## 1. Introduction

Existing patient simulators are gated: they answer, but they do not respond to *how* the question is asked. DeepMind's patient sits behind a hardcoded binary trust gate that ignores phrasing (arXiv 2610.40476); MAQuE's patient releases at most three facts per turn, no matter how well it is asked (arXiv 2509.24958). The one variable a clinician spends a career refining — how to phrase a question — never enters the patient's answer.

Real patients are not like this. Beckman and Frankel recorded 74 office visits and found physicians interrupting their patients with closed-ended questions in 69% of them, steering the discourse and losing information as a direct consequence [13]. Callon and colleagues quantified the effect in audio of 162 HIV patients: open-ended and normalizing questions elicited accurate disclosure 100% of the time, closed-ended 58%, and leading only 22% [15]. *How* the question is asked changes *what* the patient discloses — and therefore what the clinician can diagnose.

These simulators do not merely lack a feature; they share one structural flaw. Each writes the patient's answer into a rule — a binary gate, a fixed release count, an "open-ended = verbose" prompt — and a rule written into the system cannot serve as evidence about the system. It is circular. What is missing is a patient whose disclosure is a *measured* function of the question asked, calibrated from real dialogue rather than asserted by the author.

We build that patient. **PhrSim** is a phrasing-calibrated patient simulator whose disclosure function is estimated from 5,325 physician-question / patient-answer pairs in a clinician–patient dialogue corpus [14]. It makes the variable these gated simulators hardcode — how the question is phrased — enter the disclosure function as a continuous, data-calibrated quantity. Once that object exists, the chain becomes measurable: *how the clinician asks → what the patient discloses → the diagnostic result*. We formalize this as **interactive questioning evaluation (IQE)** and close the chain with a judge that reads only the disclosed evidence, never the wording, so the last link is not contaminated by the phrasing that produced it.

Once the chain is measurable, a counterintuitive finding surfaces — stated here only as a claim, with the evidence in §4.4. The chain does not act uniformly: its effect is modulated by *what kind of disease is being diagnosed*. For **behavior-defined disorders** — substance use, bulimic compensatory behaviors, behavioral addictions — phrasing moves the diagnosis by **+12.56 points** (p = 1.5×10⁻¹²); for **organic disorders** whose criteria are pathophysiological, the same contrast moves it by **−0.62 points** (p = 1.0). An evidence-chain threshold explains why: one behavior fact is redundant, but the cumulative loss of several drops the count below the DSM-5 criterion line, and that is exactly where the flip concentrates.

Our contribution is threefold. **(i)** A **phrasing-calibrated patient simulator (PhrSim)** — the first to make how a clinician asks a measured function of disclosure, estimated from real dialogue rather than hardcoded. **(ii)** An **interactive questioning evaluation (IQE)** task that turns the question–disclosure–diagnosis chain into a measurable object, closed cleanly by a judge reading only the evidence. **(iii)** A **disease-ontology boundary** and its quantitative **evidence-chain threshold mechanism** — an account of where, and why, this chain reaches the diagnosis. We clarify that our goal is not to build a model that diagnoses better; it is to build the instrument that lets us measure, for the first time, where questioning matters.

---

## 2. Related Work

### 2.1 Interactive Diagnostic Evaluation

Medical LLM evaluation has moved from single-turn question answering to multi-turn diagnostic interviews in which the model must actively elicit information. Representative systems train clinicians that both diagnose and communicate: **Doctor-R1** (arXiv 2510.04284) couples POMDP planning with GRPO and multi-agent reinforcement learning, rewarded on both a hard diagnostic skill and a soft communication skill; **MedConceal** (COLM 2026) and **MedDialBench** (NeurIPS 2026) evaluate concealment-aware and dialogue-grounded diagnosis respectively. What these works share is the placement of the evaluator: communication is graded *after the fact* by an LLM judge, never *inside* the patient's response. The patient is the stage, not the instrument. Unlike these works, we move the evaluator *into* the patient's disclosure function.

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

Beckman and Frankel (1984) showed that how a physician questions changes the data collected, and Callon et al. (2016) quantified how much, and in which direction, for sensitive topics. This literature reads phrasing sensitivity as a *bias to be corrected*. We flip that reading: the same sensitivity that is a confound in measurement is the signal itself. The patient's response to phrasing is not noise to be averaged away; it is the very object the simulator exists to measure.

---

## 3. Methods

We instantiate the IQE task as three chained artifacts: a **phrasing-calibrated patient simulator (PhrSim)** that makes phrasing enter the disclosure function, an **eight-dimensional scoring framework** that turns *how* a clinician asks into measurable quantities, and a **counterfactual benchmark (CoBench)** that verifies diagnosis depends on what only asking can obtain. A **blind judge** reads the final link — the evidence-to-diagnosis step — so the chain is measured cleanly from end to end.

### 3.1 PhrSim: The Phrasing-Calibrated Patient Simulator

**PhrSim** makes phrasing enter the patient's disclosure function by *estimating* disclosure statistics from a clinician–patient dialogue corpus instead of hand-writing an "open-ended = verbose" rule into a prompt. The gated simulators of §2.2 hardcode that rule, which is circular: a rule written into the system cannot serve as evidence about it. PhrSim removes the circularity at its root.

**Calibration corpus.** The disclosure statistics are estimated from **5,325** physician-question/patient-answer pairs (**5,425** before rule-based filtering), sourced from **MTS-Dialog**, a corpus of 1,501 simulated clinician–patient conversations co-authored by medical annotators and clinicians. Each pair is coded for openness, leadingness, and multi-barreledness under a written protocol, with encoder agreement **AC1 ≥ 0.77**. The three conditional distributions that drive disclosure are:

| Conditional distribution | Drives | Estimated value |
|---|---|---|
| P(relevance \| openness) | Spillover rate | closed 4.9% / semi 8.1% / open 13.2% |
| P(definiteness \| leadingness) | Agreement rate | neutral 14.2% / mild 36.1% / strong 51.6% |
| P(completeness \| multi-barreled) | Missing-answer rate | single 2.8% / multi 8.0% |

**Real-data anchoring.** The concealment layer is not invented; it is anchored to real-world statistics. Prior concealment rates are drawn from population surveys — **Software Advice (n = 3,075)** for substance use (**0.37**) and medication non-adherence (**0.16**), and **SMILE (n = 2,349)** for sexual history (**0.24**). The *direction* of the phrasing effect is anchored to two independent audio-recorded studies by Callon and colleagues: for shame topics, open and normalizing questions elicit disclosure and leading questions suppress it (*Journal of General Internal Medicine*, substance use in HIV care); for non-shame topics the direction reverses, with negatively-framed questions **3.8×** more likely to elicit accurate disclosure of antiretroviral non-adherence (*AIDS and Behavior*). Six of the eleven concealable topic slots lack a direct literature anchor and use **0.37 as a conservative upper bound**, stated explicitly.

The simulator is organized in three layers. The **statistical layer** decides how many items to disclose, how definite, and how complete, by sampling from the tables above; the **rule layer** encodes the patient's stance from disclosure-cost and phrasing priors; and the **selection layer** picks *which* facts to say. The selection layer is **forbidden from reading the `is_key` flag**, so the patient never volunteers the most diagnostic fact first — this keeps PhrSim from collapsing into a "textbook patient."

### 3.2 The Eight-Dimensional Scoring Framework

The **scoring framework** turns *how* a clinician asks into eight independently-coded dimensions, scored turn-by-turn by a written protocol: **openness, leadingness, multi-barreledness, follow-up, question form, back-chunking, normalizing, and framing**. Five are **manipulated** as controlled clinician-template arms — *openness* (open single questions), *leadingness* (leading / shaming wording), *normalizing* (de-stigmatizing framing), *multi-barreledness* (open style plus multiple questions per turn), and *back-chunking* (open style plus a summary before the next question); the remaining three — *follow-up, question form, framing* — are **purely observational**, scored in natural questioning but not independently manipulated. The manipulated dimensions do **not** all funnel into one endpoint: each has its own measured outlet. **Openness, leadingness, and normalizing** act on the *disclosure rate* of sensitive history; **multi-barreledness** acts on *completeness* (the fraction of asked facts the patient actually answers); **back-chunking** acts on *spillover* (patient-initiated supplement). §4.2 measures each outlet, and §4.4 shows only the disclosure outlet reaches the diagnosis.

The framework is a *measurement layer*, not a claim about diagnosis: it makes "how the clinician asked" observable, so that downstream effects can be attributed to a specific phrasing dimension rather than to "asking well" as an undifferentiated property.

### 3.3 CoBench: The Counterfactual Diagnostic Benchmark

**CoBench** establishes that diagnosis depends on what only asking can obtain, by counterfactually removing the evidence obtainable only by asking and measuring the diagnostic cost. We denote **Ask-Only Evidence (AOE)** as facts obtainable only by asking, and **Findings-Only Evidence (FOE)** as facts independently determinable by exam, lab, or imaging. This opposition is the negative control: a case is **class A** if every gold component is recoverable from objective findings, **class B** if at least one gold component is obtainable only by asking. Removing oral evidence should break B but not A; if it breaks both, the drop is not specific to asking.

The benchmark renders each case in counterfactual variants that remove oral keys, filler oral facts, and everything but the chief complaint, and its headline net effect separates the *value* of withheld information from its mere *volume*. The runner derives the removable set only from the criterion map, with a hard assertion that objective slots are never removed.

### 3.4 Closing the Chain: A Judge That Reads Only the Evidence

The chain's last link — disclosed evidence to diagnosis — must be read cleanly, or the whole chain is measured wrong. We use a **layer-specific judge**: one judge scores the disease layer (the headline), another the etiology layer. The disease-layer judge receives a *clean evidence list* (age, sex, occupation, chief complaint, and the history facts that were actually disclosed) and **never sees the clinician's question wording**. The reason is not stylistic: when the same judge was shown the questions, ~91% of the measured diagnostic effect was the judge reacting to the wording rather than to the disclosed evidence (§4.3). Every headline number in §4.4–4.6 is produced under this protocol, so the disclosed-evidence-to-diagnosis link is read as it actually is.

---

## 4. Experiments

The experiments trace the chain from end to end. Each subsection answers one branch of the central claim and closes with what alternative explanation it rules out.

### 4.1 Simulator Fidelity

Before any diagnostic claim, we establish that the simulator's disclosure function behaves as calibrated — an internal-validity check, not a claim of external validity. Under natural questioning over 188 cases, the openness dimension correlates with information completeness (IC) — the fraction of key facts obtained — at **rho = +0.367** (p < 0.0001). Two counterfactual replays test whether this correlation is an artifact of the simulator's spillover machinery. Removing patient-initiated spillover leaves the correlation at **+0.334**; additionally degrading concealed-history disclosure to its most conservative bound leaves it at **+0.163** (p = 0.026) — weakened but still significant. *So what: the phrasing→disclosure signal is not manufactured by the simulator's convenience features; it survives the conservative replay. This rules out "the ruler is measuring its own machinery." External validity — a held-out quantitative reproduction of the Callon anchors (100/58/22%; 3.8×) — is deferred to a follow-up experiment and is not claimed here.*

### 4.2 How Phrasing Shapes Information Collection, and When It Reaches the Diagnosis

The chain has two stages, each with its own evidence. Stage one — *how the clinician asks → what information is collected* — holds across the board. Stage two — *whether that information reaches the diagnosis* — is conditional, and is the main finding of §4.4.

**Stage one: phrasing moves information collection at three distinct outlets.** Three of the manipulated dimensions change what the patient discloses, each through its own outlet. **(i) Disclosure of sensitive history.** Open, normalizing, closed, and leading questioning order the sensitive-history disclosure rate monotonically — **1.0000 (open) ≈ 0.9962 (normalizing) > 0.9458 (closed) > 0.7929 (leading)** — the same direction as the Callon anchor (open 100% > closed 58% > leading 22%). **(ii) Completeness.** Multi-barreled questions — several questions stacked into one turn — lower the rate at which the patient answers everything asked: **0.9002 versus open 0.9214** (G1, p < 10⁻²⁰; G2 0.9017 vs. 0.9172). **(iii) Spillover.** Back-chunking — summarizing before the next question — raises the rate of patient-initiated supplement: **0.3037 versus open 0.0219** (G1, p < 10⁻²⁰; G2 0.3983 vs. 0.0966). The key qualitative point: the completeness and spillover outlets do **not** reach the diagnosis — multi-barreled and back-chunking differ from open by under 1 point on diagnosis (§4.4). This is **effect-outlet specificity**, not a simulator defect: these dimensions act on the process layer (completeness, supplement), while the diagnosis is sensitive only to disclosure. *So what: phrasing measurably changes information collection, and the eight dimensions do not funnel into a single endpoint — each manipulated dimension has its own outlet, and only the disclosure outlet carries diagnostic weight.*

**Stage two's premise: the diagnosis genuinely rests on what only asking can obtain.** CoBench establishes this by counterfactual removal. Removing all oral key evidence drops disease-level accuracy by **−17.33 points** [−24.67, −10.67] on 100 class-B cases, while removing an equal *volume* of filler oral facts leaves accuracy unchanged — the harm is about *which* facts are withheld, not how many. The negative control holds: on 35 class-A cases whose diagnosis is fully recoverable from objective findings, the same removal costs **−0.95 points** [−2.86, 0.00]. A leakage check confirms class-A diagnoses cannot be guessed from the chief complaint alone (accuracy 0.257 against a 0.40 gate). *So what: withheld ask-only evidence is the load-bearing channel to diagnosis — the premise that stage two builds on, and it rules out "asking does not matter at all."*

### 4.3 The Chain Must Be Read Blind

Before locating the real effect, one control is required: the chain's last link must not leak the phrasing. The natural first experiment — does phrasing transfer to diagnosis across the whole pool — produces a deceivingly clean monotone. Over 188 mixed cases, four controlled arms (open > normalizing > closed > leading) order disease accuracy monotonically, with open versus leading at **+11.7 points** (p = 0.0002). The monotone vanishes when the judge reads only the evidence: stripping the question wording collapses the open-versus-leading gap to **+1.1 points** (p = 0.81). Decomposing the effect, only **~9%** is transmitted through what the patient actually disclosed; the remaining **~91%** is the judge reacting to the question wording itself. A case-level reading makes the mechanism concrete: 23 leading-arm and 15 closed-arm cases "improve" once the wording is hidden, because the judge stops being pushed toward the wrong answer by the leading phrasing.

**The judge-side effect is confirmed on the main pool, not just the old pool.** The 188-case artifact is not a small-pool curiosity. Rerunning the 398-case behavior-defined main pool (§4.4) with a **non-blind judge** — one that reads the conversation including the wording — inflates the open-versus-leading gap to **+29.4 points** (open 0.9121 vs. leading 0.6181), **2.34×** the blind gap of +12.56 points. Decomposing the inflation: the dialogue format itself costs −7.3 points (the open arm drops from 0.985 to 0.912), and the leading phrasing contamination adds a net **−16.8 points** on top. *So what: the blind protocol is not a nicety confined to the old pool — it is a hard requirement on the main pool, where a non-blind judge would manufacture an extra 16.8 points of spurious effect. This rules out "phrasing transfers uniformly across the pool" and clears the way to the next question — where, if anywhere, the real effect lives.*

### 4.4 The Disease-Ontology Boundary (Main Finding)

The real effect is confined by what kind of disease is being diagnosed — that is, by *where the simulator's disclosure actually feeds the diagnosis*. Two lines of evidence set the boundary from both sides, and a third shows it is a continuous curve rather than two points.

**The boundary, established by judge counterfactual.** On 77 sensitive-history cases, we counterfactually delete the sensitive-history facts and re-judge. Only **24 cases (31%)** lose accuracy when the sensitive history is removed — these are precisely the **behavior-defined disorders** (substance use, bulimia, behavioral addictions, and related), whose diagnostic criteria *are* the behaviors; the 24 lose on average **0.83** accuracy. In **39 cases (51%)** the judge still diagnoses correctly from objective findings — these are **organic disorders** (STIs, hepatitis, pancreatitis, COPD), whose criteria are pathophysiological; the remaining cases are floor cases (7, never diagnosed even in full), anomalous (4, better without the history), or structurally non-concealable (3). The sensitive history is disease evidence in the first group and only etiology in the second.

**The boundary, measured end-to-end as a four-point gradient.** On a 398-case behavior-defined pool (substance 297 / eating 33 / behavioral 68), disease-level accuracy orders monotonically across the four disclosure-relevant arms — **open 0.9849 > normalizing 0.9765 > closed 0.9615 > leading 0.8593** (all blind-judged). The extreme contrast, open versus leading, moves accuracy by **+12.56 points** (McNemar 52:3, **p = 1.5×10⁻¹²**), and the three behavior-defined subgroups agree in direction: substance +11.0, eating +23.3, behavioral +14.2 points. Two within-gradient contrasts sharpen the reading: **closed versus leading** is a large, highly significant drop (**50:7, p = 4.2×10⁻⁹**), while **open versus closed** is directional but not significant (**9:3, p = 0.146**) — closed sits mid-gradient, its disclosure only 5.4pp below open and not yet below the diagnostic threshold (§5.3).

**The organic side is flat across all six arms.** On a 150-case organic control, disease-level accuracy stays within 1 point of open for every arm, and no arm differs from open (all McNemar **p = 1.0**): open 0.9244, normalizing 0.9284, closed 0.9279, leading 0.9306, multi-barreled 0.9333, back-chunking 0.9289. The leading arm even suppresses disclosure (0.45 versus 0.67), yet accuracy barely moves, because objective findings carry the diagnosis. The etiology layer confirms the reverse direction: conditional on a correct diagnosis, open versus leading etiology accuracy is even *reversed* (−0.0169), so phrasing re-attributes etiology without moving the diagnosis.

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

Two further observations confirm the reading from the middle and the margins of the gradient. The closed arm sits only 5.4pp below open in disclosure (0.9458 vs. 1.0000), not yet below the diagnostic threshold, and its diagnostic drop versus open is correspondingly directional but not significant (9:3, p = 0.146) — the same "losing 1–2 facts does not lose the diagnosis" logic as the dose curve. And the process-layer outlets stay on the process layer: multi-barreledness and back-chunking move completeness and spillover strongly (§4.2) but differ from open by under 1 point on diagnosis — effect-outlet specificity, not a simulator defect.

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
19. *DeepMind psychiatry.* arXiv:2610.40476.
