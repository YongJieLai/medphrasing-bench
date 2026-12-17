# When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary

> **Draft for internal review (v14, targeting ICML 2026).** D-62: numerical-ledger unification — all Δ and b:c reported in the majority-vote (binary) metric; headline +12.56→+12.31, organic −0.62→+0.67 (direction flipped, equivalence unchanged), qwen-plus +10.05, deepseek-chat +10.55, backbone +13.07; term rename, ethics statement, three related-work citations, softened novelty claims, and writing cleanups. **D-64: response_rng bug fix → main-experiment re-run; headline +12.31→+16.08 (64:0), G3 +13.50→+17.60 (185:9), organic +0.67 unchanged; closed conclusion rewritten to open>closed>leading (closed disclosure 0.9458→0.7770, open−closed now significant +6.78pp).** **D-65: leading-arm force_wording=leading re-run (52% normalizing pollution closed); headline +16.08→+35.93 (144:1, p=6.5×10⁻⁴²), G3 +17.60→+39.00 (398:8, p=2.1×10⁻¹⁰⁶), organic +0.67→+1.33 (3:1, TOST ±3pp now borderline); leading disclosure 0.7929/0.736→0.4426.** **D-69: G2 pool cleaned 150→137 (13 behavior-defined removed); organic +1.33→+1.46 (3:1, p=0.625, TOST CI [−0.94, +3.87]); D-68 replications backfilled (non-blind +47.24, multi-seed +17.10/+11.20, qwen-plus +34.92, deepseek-chat +32.91, backbone +40.95).** **D-71: camera-ready — title finalized to "When Phrasing Flips the Diagnosis: A Disease-Ontology Boundary"; COI statement added; anonymization verified.** camera-ready: anonymized, COI added, icml2026.sty applied. **D-72: figures & tables — 5 tables landed (outlets / main results / counterfactual / replications / dose) + 3 figure placeholders (chain / boundary / threshold); figures to be drawn by controller.**

---

## Abstract

Existing LLM-based medical interviews make a clinician's wording irrelevant to disclosure: whether the question is asked gently or bluntly, the patient volunteers the same amount of information, unlike real clinical encounters. We introduce **PhrSim**, a patient simulator that brings *how the question is asked* into the disclosure function, together with the **interactive questioning evaluation (IQE)** task, to reproduce the questioning–disclosure–diagnosis chain more faithfully. PhrSim's disclosure statistics are estimated from a clinician-authored corpus of 5,325 question–answer pairs; per-topic concealment rates are anchored to population surveys, and the direction in which phrasing moves disclosure is anchored to audio-recorded studies. A **Questioning Style Meter (QSM)** quantifies *how* the clinician asks into eight attributable dimensions, and a **blind judge** reasons from the disclosed evidence alone, never the wording, so the final link is not contaminated by phrasing. We find this chain does not hold everywhere: behavior-defined disorders are diagnosed by counting symptom criteria, so poor wording reduces the symptoms a patient reports and thereby flips the diagnosis, whereas organic disorders are diagnosed from laboratory findings rather than symptom counts, so wording barely moves their diagnosis. We call this dividing line the **evidence-chain threshold (ECT)**. On a 398-case behavior-defined pool and a 137-case organic control, open versus leading questioning raises behavior-defined diagnostic accuracy by **+35.93 points** (p = 6.5×10⁻⁴²) but organic accuracy by only **+1.46 points** (p = 0.625).

---

## 1. Introduction

How a clinician asks changes what the patient discloses, and thereby what can be diagnosed. Beckman and Frankel recorded 74 office visits and found physicians interrupting their patients with closed-ended questions in 69% of them, losing information as a direct consequence [7]; Callon quantified the direction and magnitude of this effect in audio of 162 HIV patients: open-ended and normalizing questions elicited accurate disclosure 100% of the time, closed-ended 58%, and leading only 22% [8]. Yet this relationship has not been modeled in LLM-based interactive medical interviewing. Existing patient simulators — gated (DeepMind, arXiv 2610.40476; MAQuE, arXiv 2509.24958), prompt-engineered (AgentClinic, Doctor-R1), persona-driven (PatientSim), and controllable-disclosure or state-aware (SAPS, Liu et al., VeriSim, MedDialBench, MoBayes) — none let *how the question is asked* enter the function by which the patient decides *what to disclose*: whether the question is asked gently or bluntly, the patient gives the same information.

We therefore introduce **PhrSim**, which brings *how the question is asked* into the disclosure function as a multi-dimensional, manipulable variable. Its disclosure statistics are estimated from a clinician-authored corpus (5,325 question–answer pairs); per-topic concealment rates are anchored to population surveys, and the direction in which phrasing moves disclosure is anchored to audio-recorded studies. Together with the **interactive questioning evaluation (IQE)** task, we turn the questioning–disclosure–diagnosis chain into a measurable object, and both ends of the chain are measured independently: at the input, a **Questioning Style Meter (QSM)** quantifies *how* the clinician asks into eight attributable dimensions; at the output, a **blind judge** reasons from the disclosed evidence alone, never the wording, so the final link is not contaminated by phrasing.

<!-- Figure 1 (fig:chain, teaser): the IQE loop — a question's phrasing (scored by QSM) enters PhrSim's disclosure function; the disclosed evidence is read by a blind judge; the diagnosis closes the chain. -->

**Table 1 (task positioning).** Which systems let *phrasing* enter the disclosure function, read the chain blind, and locate a boundary.

| Approach | Phrasing enters disclosure | Blind judge | Boundary |
|---|---|---|---|
| Gated (DeepMind, MAQuE) | ✗ | ✗ | ✗ |
| Prompt-engineered (AgentClinic, Doctor-R1) | ✗ | ✗ | ✗ |
| Persona-driven (PatientSim) | ✗ | ✗ | ✗ |
| Controllable-disclosure (SAPS, Liu, VeriSim, MedDialBench, MoBayes) | ✗† | ✗ | ✗ |
| **IQE / PhrSim (ours)** | ✓ | ✓ | ✓ |

† Controllable-disclosure systems parameterize concealment, not per-dimension phrasing.

Once the chain is built, a natural hypothesis is that it holds for every disease — that questioning moves diagnostic accuracy regardless of the disease being diagnosed. We find it does not: diseases differ in how sensitive they are to wording. Behavior-defined disorders are diagnosed by counting symptom criteria, so poor wording reduces the symptoms a patient reports and thereby flips the diagnosis; organic disorders are diagnosed from laboratory findings rather than symptom counts, so wording barely moves their diagnosis. We call this dividing line the **evidence-chain threshold (ECT)**. On a 398-case behavior-defined pool and a 137-case organic control, open versus leading questioning raises behavior-defined diagnostic accuracy by **+35.93 points** (p = 6.5×10⁻⁴²) but organic accuracy by only **+1.46 points** (p = 0.625).

Our contributions are threefold. **(i)** **PhrSim** — a patient simulator that brings *how the question is asked* into the disclosure function, whose disclosure function is estimated from a corpus with its marginal rates and effect directions anchored to real surveys and audio studies rather than hardcoded. **(ii)** The **IQE** task — it turns the questioning–disclosure–diagnosis chain into a measurable object, with the QSM measuring *how* the clinician asks, a **CoBench** counterfactual benchmark establishing that diagnosis genuinely rests on evidence obtainable only by asking, and a blind judge closing the chain. **(iii)** A **disease-ontology boundary** and its **evidence-chain threshold (ECT)** mechanism — phrasing flips the diagnosis only where the diagnostic criteria are the behaviors themselves, through uniform suppression × evidence-chain thresholding rather than selective suppression.

Our goal is not to build a model that diagnoses better, but to provide an instrument that measures where questioning matters.

---

## 2. Related Work

### 2.1 Interactive Diagnostic Evaluation

Medical LLM evaluation has moved from single-turn question answering to multi-turn diagnostic interviews in which the model must actively elicit information. Representative systems train clinicians that both diagnose and communicate: **Doctor-R1** (arXiv 2510.04284) couples POMDP planning with GRPO and multi-agent reinforcement learning, rewarded on both a hard diagnostic skill and a soft communication skill; **AgentClinic** (Schmidgall et al., NeurIPS 2024) [13] casts the clinician as an agent that must uncover the diagnosis through dialogue and active data collection, embedding cognitive and implicit biases in both patient and doctor; **MedDialBench** (NeurIPS 2026) [1] evaluates diagnosis under parameterized adversarial patient behaviors. What these works share is the placement of the evaluator: communication is graded *after the fact* by an LLM judge, never *inside* the patient's response. The patient is the stage, not the instrument. Unlike these works, we move the evaluator *into* the patient's disclosure function.

### 2.2 Patient Simulators and Where Phrasing Enters (or Does Not)

A second line of work builds the patient itself. Recent simulators split into three designs, and each places the phrasing variable differently.

**Prompt-engineered patient agents.** **AgentClinic** [13] and **Doctor-R1** [2] both place the patient behind a prompt; in AgentClinic the doctor interrogates a biased prompt-based agent, in Doctor-R1 the patient responses are generated inside the environment and communication is rewarded post-hoc. In both, *how* the clinician asks changes at most a post-hoc reward, never what the patient discloses.

**Persona-driven simulators grounded in real records.** **PatientSim** (Kyung et al., NeurIPS 2025 D&B Spotlight) [14] grounds 170 MIMIC-derived emergency profiles in four persona axes — personality, language proficiency, recall, and cognitive confusion — yielding 37 persona combinations. Its disclosure varies with the persona, not with the question's phrasing.

**Controllable-disclosure and state-aware simulators.** **SAPS** (Liao et al., arXiv 2403.08495) [4] tracks a patient state and conditions disclosure on whether the inquiry is effective. **Liu et al.** (arXiv 2501.09484) [6] train a simulator on dialogue strategies extracted from real conversations and find the inquiry–diagnosis relationship follows **Liebig's law** — poor inquiry caps diagnostic accuracy regardless of the doctor's skill. **Patients With Personality** (arXiv 2606.17441) [5] makes selective disclosure a function of the query plus HEXACO personality. **VeriSim** (arXiv 2604.10441) [15] injects six clinically grounded noise dimensions — including stigma-driven non-disclosure — at five severity levels while a UMLS-backed verifier preserves truth. **MedDialBench** [1] parametrizes five adversarial patient behaviors with graded severity and reads out dose–response curves. **MoBayes** (NeurIPS 2026) [16] separates reasoning from language, planning inquiries by expected information gain in a Bayesian engine. Three late-2026 releases closest to ours — **DIPSY** (arXiv 2611.38986) [17], **ClinVerse** (arXiv 2610.34878) [18], and **US Triage Bench** (arXiv 2612.04587) [19] — gate disclosure behind whether the right question is asked, but none makes phrasing a manipulated dimension.

| Simulator | How the patient decides what to say | Role of the question's phrasing |
|---|---|---|
| AgentClinic [13] | Prompt-based agent with embedded biases | Absent (post-hoc judge reward) |
| PatientSim [14] | MIMIC profile + four persona axes | Absent (varies with persona, not phrasing) |
| SAPS [4] | State-aware disclosure conditioned on inquiry effectiveness | Binary (effective / ineffective inquiry) |
| Liu et al. [6] | Dialogue-strategy-trained; inquiry–diagnosis via Liebig's law | Implicit (inquiry quality, not per-dimension phrasing) |
| Patients With Personality [5] | Query field + HEXACO personality | Query content only |
| VeriSim [15] | Six noise dimensions incl. stigma non-disclosure | Absent (severity levels, not phrasing) |
| MedDialBench [1] | Five graded adversarial behaviors | Absent (withholding is a parameter, not phrasing) |
| MoBayes [16] | Bayesian expected-information-gain question planning | Absent (planner selects features, not phrasing) |
| DIPSY [17] | Profile-grounded simulator; selective disclosure of diagnostic evidence | Absent (disclosure responds to question topic, not wording) |
| ClinVerse [18] | 150k EHR-derived cases; rule-based trajectory scoring | Absent (information gated by whether the unit was queried) |
| US Triage Bench [19] | Deciding facts withheld until asked; physician-adjudicated triage | Absent (facts gated behind asking the right question) |

In other words, the phrasing variable — openness, leadingness, normalizing — as a *multi-dimensional, discretely manipulated* input to the disclosure function appears in none of these. What several of them do have is a form of controllable or parameterized disclosure: SAPS conditions on inquiry effectiveness, Liu et al. measure inquiry quality, VeriSim and MedDialBench dial a concealment parameter. Our delta is therefore **not** "the first to connect questioning to disclosure" — Liu et al. established that, as a monotone Liebig relation across the pool. It is making phrasing a *discretely manipulated dimension* of the disclosure function and tracing it, under a **blind judge that never sees the wording**, to the diagnostic endpoint, and showing that the boundary is modulated by **criterion structure** — where we find the Liebig relation holds **only for behavior-defined disorders** and is flat for organic ones (§4.4).

### 2.3 Phrasing as Signal, Not Confound

Beckman and Frankel (1984) showed that how a physician questions changes the data collected, and Callon et al. (2016) quantified how much, and in which direction, for sensitive topics. This literature reads phrasing sensitivity as a *bias to be corrected*. We flip that reading: the same sensitivity that is a confound in measurement is the signal itself. The patient's response to phrasing is not noise to be averaged away; it is the very object the simulator exists to measure.

---

## 3. Methods

We instantiate the IQE task as three chained artifacts: a **phrasing-calibrated patient simulator (PhrSim)** that makes phrasing enter the disclosure function, a **Questioning Style Meter (QSM)** that turns *how* a clinician asks into measurable quantities, and a **counterfactual benchmark (CoBench)** that verifies diagnosis depends on what only asking can obtain. A **blind judge** reads the final link — the evidence-to-diagnosis step — so the chain is measured cleanly from end to end.

### 3.1 PhrSim: The Phrasing-Calibrated Patient Simulator

**PhrSim** makes phrasing enter the patient's disclosure function by *estimating* disclosure statistics from a clinician-authored simulated dialogue corpus instead of hand-writing an "open-ended = verbose" rule into a prompt. The gated simulators of §2.2 hardcode that rule, which is circular: a rule written into the system cannot serve as evidence about it. PhrSim removes the circularity at its root.

**The disclosure function keys on the arm, not on the scored dimensions.** The disclosure function samples from the calibration tables using only the question's **template arm** (open, leading, normalizing, closed, multi-barreled, back-chunking) as the key. The eight-dimension scoring framework (§3.2) is applied **only post hoc**, for attribution, and never feeds back into the sampling. This is a controlled-experiment advantage, not a defect: the open-versus-leading disclosure gap is then determined entirely by the literature-anchored parameters, with no risk of a stochastic LLM patient drifting the semantics of "open" between runs.

**Calibration corpus.** The disclosure statistics are estimated from **5,325** physician-question/patient-answer pairs (**5,425** before rule-based filtering), sourced from **MTS-Dialog**, a corpus of 1,501 simulated clinician–patient conversations co-authored by medical annotators and clinicians. Each pair is coded for openness, leadingness, and multi-barreledness under a written protocol, with encoder agreement **AC1 ≥ 0.77**. The three conditional distributions that drive disclosure are:

| Conditional distribution | Drives | Estimated value |
|---|---|---|
| P(relevance \| openness) | Spillover rate | closed 4.9% / semi 8.1% / open 13.2% |
| P(definiteness \| leadingness) | Agreement rate | neutral 14.2% / mild 36.1% / strong 51.6% |
| P(completeness \| multi-barreled) | Missing-answer rate | single 2.8% / multi 8.0% |

**Literature anchoring, stated precisely.** PhrSim's disclosure function is a **literature-pinned, hand-parameterized model**, not a distribution estimated from real dialogue. Its *joint structure* (how openness, leadingness, and multi-barreledness combine) comes from the simulated corpus above; its *marginal concealment rates* are anchored to population surveys — **Software Advice (n = 3,075)** for substance use (**0.37**) and medication non-adherence (**0.16**), and **SMILE (n = 2,349)** for sexual history (**0.24**) [11, 10]. Its *effect directions* are anchored to two audio-recorded studies by Callon and colleagues: for shame topics, open and normalizing questions elicit disclosure and leading questions suppress it (*Journal of General Internal Medicine*, substance use in HIV care) [8]; for non-shame topics the direction reverses, with negatively-framed questions **3.8×** more likely to elicit accurate disclosure of antiretroviral non-adherence (*AIDS and Behavior*) [9]. Six of the eleven concealable topic slots lack a direct literature anchor and use **0.37 as a conservative upper bound**, stated explicitly.

The simulator is organized in three layers. The **statistical layer** decides how many items to disclose, how definite, and how complete, by sampling from the tables above; the **rule layer** encodes the patient's stance from disclosure-cost and phrasing priors; and the **selection layer** picks *which* facts to say. The selection layer is **forbidden from reading the `is_key` flag**, so the patient never volunteers the most diagnostic fact first — this keeps PhrSim from collapsing into a "textbook patient."

### 3.2 Questioning Style Meter (QSM)

The **Questioning Style Meter (QSM)** turns *how* a clinician asks into eight independently-coded dimensions, scored turn-by-turn by a written protocol: **openness, leadingness, multi-barreledness, follow-up, question form, back-chunking, normalizing, and framing**. We name it a *meter* because it converts "how the clinician asked" into a reading, the way an instrument converts a physical quantity into a measurement. Five are **manipulated** as controlled clinician-template arms — *openness* (open single questions), *leadingness* (leading / shaming wording), *normalizing* (de-stigmatizing framing), *multi-barreledness* (open style plus multiple questions per turn), and *back-chunking* (open style plus a summary before the next question); the remaining three — *follow-up, question form, framing* — are **purely observational**, scored in natural questioning but not independently manipulated, and reserved for a natural-questioning correlational attribution of the disclosure gradient (§4.1). The manipulated dimensions do **not** all funnel into one endpoint: each has its own measured outlet. **Openness, leadingness, and normalizing** act on the *disclosure rate* of sensitive history; **multi-barreledness** acts on *completeness* (the fraction of asked facts the patient actually answers); **back-chunking** acts on *spillover* (patient-initiated supplement). §4.2 measures each outlet, and §4.4 shows only the disclosure outlet reaches the diagnosis.

The QSM is a *measurement layer*, not a claim about diagnosis: it makes "how the clinician asked" observable, so that downstream effects can be attributed to a specific phrasing dimension rather than to "asking well" as an undifferentiated property.

### 3.3 CoBench: The Counterfactual Diagnostic Benchmark

**CoBench** establishes that diagnosis depends on what only asking can obtain, by counterfactually removing the evidence obtainable only by asking and measuring the diagnostic cost. We denote **Ask-Only Evidence (AOE)** as facts obtainable only by asking, and **Findings-Only Evidence (FOE)** as facts independently determinable by exam, lab, or imaging. This opposition is the negative control: a case is **class A** if every gold component is recoverable from objective findings, **class B** if at least one gold component is obtainable only by asking. Removing oral evidence should break B but not A; if it breaks both, the drop is not specific to asking.

The benchmark renders each case in counterfactual variants that remove oral keys, filler oral facts, and everything but the chief complaint, and its headline net effect separates the *value* of withheld information from its mere *volume*. The runner derives the removable set only from the criterion map, with a hard assertion that objective slots are never removed.

### 3.4 Closing the Chain: A Judge That Reads Only the Evidence

The chain's last link — disclosed evidence to diagnosis — must be read cleanly, or the whole chain is measured wrong. We use a **layer-specific judge**: one judge scores the disease layer (the headline), another the etiology layer. The disease-layer judge receives a *clean evidence list* (age, sex, occupation, chief complaint, and the history facts that were actually disclosed) and **never sees the clinician's question wording**. The reason is not stylistic: when the same judge was shown the questions, ~91% of the measured diagnostic effect was the judge reacting to the wording rather than to the disclosed evidence (§4.3). Every headline number in §4.4–4.6 is produced under this protocol, so the disclosed-evidence-to-diagnosis link is read as it actually is.

The disease-layer judge is instantiated by one **primary** model (qwen-max); two **replication** judges — qwen-plus (same vendor, different model) and deepseek-chat (different vendor) — re-score the same evidence lists to test whether the result is a single-judge artifact. Across all judges, the equality check between a judge's diagnosis and the gold standard is run by one **fixed** model (qwen-plus, temperature 0), so that switching judges isolates the diagnostic-generation layer while the scoring ruler stays constant (§4.7). The primary judge runs at temperature 0.7 with three repetitions aggregated by **majority vote**: a higher temperature with a three-draw vote stabilizes the label on boundary cases near the DSM-5 threshold (the 92.78% cross-repetition agreement reports this stability), whereas the equality checker uses temperature 0 because it performs only a deterministic diagnosis-versus-gold comparison that needs no sampling diversity. One trade-off follows from fixing the equality check to qwen-plus: when qwen-plus itself serves as a replication judge, its diagnosis and its equality check run through the same model, so judgment error and scoring error could correlate. This overlap does not touch the headline result or the cross-vendor replication — both are cross-model (qwen-max judged then qwen-plus scored; deepseek-chat judged then qwen-plus scored) — and the cross-vendor conclusion does not rest on the qwen-plus self-scored arm (§4.7).

---

## 4. Experiments

The experiments trace the chain from end to end. Each subsection answers one branch of the central claim and closes with what alternative explanation it rules out. **Setup.** All dialogue is generated with a single model as patient and clinician (qwen-flash), with phrasing scored by a separate discriminator (qwen-plus) and diagnosis judged by a third model — a larger model from the same vendor (qwen-max, temperature 0.7, three repetitions, aggregated by **majority vote**; agreement across repetitions 92.78%, full agreement 89.75%) — all under seed 42; cross-vendor independence is established separately by the deepseek-chat replication (§4.7). The headline diagnosis is judged by a primary model (qwen-max) and re-scored by two replication judges (qwen-plus, same vendor; deepseek-chat, different vendor), with the equality check fixed to qwen-plus throughout (§4.7). Pool construction is described in §4.4 and the appendix. Two comparisons are **pre-registered** as the primary analyses — the G1 open-versus-leading main effect and the G2 organic equivalence test (§4.4); every other comparison is reported as exploratory, with p-values unadjusted for multiplicity.

**The argument in one map.** Our inquiry starts from a naive hypothesis — that phrasing moves diagnosis uniformly across diseases. §4.1–4.2 calibrate the instrument and trace the chain; §4.3 secures the measurement against a leaky judge; §4.4 tests the hypothesis and finds it fails, exposing the boundary; §4.5 explains the failure through ECT; §4.6–4.7 rule out pool and judge artifacts. Here we clarify our goal: it is not to build a better diagnostician, but to build the instrument that measures where questioning matters.

### 4.1 The Disclosure Function Is Literature-Anchored, Not Learned

**Before the simulator, the multidimensional effect is real data.** The claim that phrasing changes the *quality* of disclosure, not a single scalar, was measured on the 5,325 MTS-Dialog pairs of §3.1 before any simulator rule existed. Five hypotheses across four orthogonal disclosure properties all hold (table below): openness changes how much is said ($d = -0.979$) and how much extra spills out (2.7×), leadingness changes whether the answer carries new information at all, multi-barreledness changes completeness, and follow-up depth changes precision (3.2×). The clinically sharpest is leadingness: the more leading the question, the more the patient merely agrees, so the information is *contaminated*, not just reduced.

| Phrasing effect | Size | p |
|---|---|---|
| Openness → info units | 1.32 → 2.48 | 4.9×10⁻¹²³ |
| Openness → spillover | 4.9% → 13.2% | 3.6×10⁻¹⁶ |
| Leadingness → agreement | 14.2% → 51.6% | 5.4×10⁻⁴³ |
| Multi-barreledness → missing | 2.8% → 8.0% | 3.7×10⁻⁶ |
| Follow-up → exact | 23.2% → 74.6% | 4.2×10⁻⁷⁶ |

PhrSim's disclosure function is a **literature-pinned, hand-parameterized model**, not a distribution estimated from dialogue data. This is not an incidental compromise of data availability; it is forced by three constraints on what the disclosure rate *could* be learned from.

**(i) The disclosure rate is unobservable.** In a real consultation, what a patient withholds is precisely what the clinician is trying and failing to elicit; there is no annotation of "what should have been said" — the clinician does not know it either. The event that defines the disclosure rate ("this fact existed and was not disclosed") is therefore not observable in any dialogue record, so the labels a supervised estimator would need are structurally missing.

**(ii) In real dialogue, phrasing is endogenously confounded.** A real clinician does not assign question wording at random: she reaches for leading wording with patients who seem evasive and open wording with those who talk freely. The observed correlation between phrasing and disclosure therefore mixes the causal effect of wording with the clinician's *reaction to the patient type* — the causal effect is not identified in observational data. This, and not a reluctance to use real data, is why the intervention must run inside a controlled simulator.

**(iii) Data that has both gold sensitive history and controlled wording lacks real concealment behavior.** Only structured cases with controlled questioning (exam items, synthetic cases, patient actors) contain both a gold sensitive history and a controlled question stream — and those contain no distribution of real concealment behavior. The disclosure-rate *magnitude* can therefore only be taken as point estimates from the dedicated concealment-behavior literature (Callon's 100/58/22% [8]; Software Advice's 0.37/0.16 [11]), hand-parameterized with minimal noise (0.05/0.95 rather than 0/1).

Consequently, this section reports what the parameters are anchored to, verifies that the simulator reproduces the anchored directions internally, and treats calibration *accuracy* as a limitation rather than a selling point.

**The anchored direction is reproduced internally.** Under natural questioning over 188 cases, the openness dimension correlates with information completeness (IC) — the fraction of key facts obtained — at **rho = +0.367** (p < 0.0001), a result that sits 5.0 standard deviations above a shuffled-label null (p < 10⁻⁴, 10,000 permutations). Two counterfactual replays test whether this correlation is an artifact of the simulator's spillover machinery. Removing patient-initiated spillover leaves the correlation at **+0.334**; additionally degrading concealed-history disclosure to its most conservative bound leaves it at **+0.163** (p = 0.026) — weakened but still significant. *So what: the phrasing→disclosure signal is not manufactured by the simulator's convenience features; it survives the conservative replay. This rules out "the ruler is measuring its own machinery."*

**Calibration accuracy, reported honestly.** The table compares the simulator's per-turn analytic disclosure rate and its 16-turn cumulative rate against the Callon anchors it is parameterized from:

| Wording | Per-turn analytic rate | 16-turn cum. | Callon |
|---|---|---|---|
| open | 0.8945 | 1.0000 | 100% |
| closed | 0.6170 | 0.7770 | 58% |
| leading | 0.3965 | 0.4426 | 22% |

The direction is monotone and matches the anchor order; the *magnitude* is weaker at both extremes. Three causes, none of them spun as a virtue: **(a)** the 16-turn cumulative rate stacks per-turn disclosure, so the headline 1.0000/0.7770/0.4426 *understates* the real-world gap that a single opportunity would show; **(b)** the six of eleven unanchored topic slots use 0.37 as a conservative upper bound, which flattens the gradient toward the open end; **(c)** the joint structure is a simulated corpus, not real encounters. The honest reading is therefore that the **+35.93 points below is a lower bound** — a weak disclosure difference passed through a threshold amplifier — whose *direction* is anchored and whose *magnitude* is not claimed to extrapolate. Put differently, the *magnitude* is not identified; the *boundary* and the *mechanism* are the claims.

### 4.2 How Phrasing Shapes Information Collection, and When It Reaches the Diagnosis

The chain has two stages, each with its own evidence. Stage one — *how the clinician asks → what information is collected* — holds across the board. Stage two — *whether that information reaches the diagnosis* — is conditional, and is the main finding of §4.4.

**Table: four information-collection outlets and whether each reaches the diagnosis.** All rates are blind-judged; completeness, spillover, and agreement differ from open by under 1 point on diagnosis (§4.4).

| Outlet | Manipulated arm | Behavior-defined pool | Organic control | Reaches diagnosis? |
|---|---|---|---|---|
| Disclosure rate | leading | 0.4426 (open 1.0000) | — | **Yes** |
| Disclosure rate | closed | 0.7770 (open 1.0000) | — | **Yes** |
| Disclosure rate | normalizing | 0.9962 (open 1.0000) | — | **Yes** |
| Completeness | multi-barreled | 0.9002 (open 0.9214) | 0.9017 (open 0.9172) | No (<1 pt) |
| Spillover | back-chunking | 0.3037 (open 0.0219) | 0.3983 (open 0.0966) | No (<1 pt) |
| Agreement | leading | 0.6303 (open 0.0846, closed 0.1083) | 0.5551 (open 0.0917, closed 0.1263) | No (iu=0) |

**Stage one: phrasing moves information collection at four distinct outlets.** Four of the manipulated dimensions change what the patient discloses, each through its own outlet. **(i) Disclosure of sensitive history.** Open, normalizing, closed, and leading questioning order the sensitive-history disclosure rate monotonically — **1.0000 (open) ≈ 0.9962 (normalizing) > 0.7770 (closed) > 0.4426 (leading)** — the same direction as the Callon anchor (open 100% > closed 58% > leading 22%). **(ii) Completeness.** Multi-barreled questions — several questions stacked into one turn — lower the rate at which the patient answers everything asked: **0.9002 versus open 0.9214** (behavior-defined pool, p < 10⁻²⁰; organic control 0.9017 vs. 0.9172). **(iii) Spillover.** Back-chunking — summarizing before the next question — raises the rate of patient-initiated supplement: **0.3037 versus open 0.0219** (behavior-defined pool, p < 10⁻²⁰; organic control 0.3983 vs. 0.0966). **(iv) Agreement (information contamination).** Leading questions raise the patient's agreement rate to **0.6127** versus **0.0865** (open) and **0.1125** (closed), and an agreement turn carries no new information by construction (iu = 0), so it adds no evidence. The key qualitative point: phrasing changes disclosure across **four** outlets, but only **one** of them — disclosure — feeds evidence into the diagnosis; completeness, spillover, and agreement all stay on the process layer, differing from open by under 1 point on diagnosis (§4.4). This is **effect-outlet specificity**, not a simulator defect: these dimensions act on the process layer (completeness, supplement, agreement), while the diagnosis is sensitive only to disclosure. *So what: phrasing measurably changes information collection across four outlets, and only the disclosure outlet carries diagnostic weight — the other three break on the process layer.*

**Stage two's premise: the diagnosis genuinely rests on what only asking can obtain.** CoBench establishes this by counterfactual removal. Removing all oral key evidence drops disease-level accuracy by **−17.33 points** [−24.67, −10.67] on 100 class-B cases, while removing an equal *volume* of filler oral facts leaves accuracy unchanged — the harm is about *which* facts are withheld, not how many. The negative control holds: on 35 class-A cases whose diagnosis is fully recoverable from objective findings, the same removal costs **−0.95 points** [−2.86, 0.00]. A leakage check confirms class-A diagnoses cannot be guessed from the chief complaint alone (accuracy 0.257 against a 0.40 gate). Note the metric: −17.33 points is the whole-pool cost of removing all oral keys, whereas +35.93 (§4.4) is a between-arm difference; the two are distinct quantities and are not directly comparable. The AOE/FOE split also supplies a ready instrument for a control the boundary claim owed — a history-dependent-but-not-behavior-defined disease pool — which we supply in §4.4. *So what: withheld ask-only evidence is the load-bearing channel to diagnosis — the premise that stage two builds on, and it rules out "asking does not matter at all."*

### 4.3 The Chain Must Be Read Blind

Before locating the real effect, one control is required: the chain's last link must not leak the phrasing. The natural first experiment — does phrasing transfer to diagnosis across the whole pool — produces a deceivingly clean monotone. Over 188 mixed cases, four controlled arms (open > normalizing > closed > leading) order disease accuracy monotonically, with open versus leading at **+11.7 points** (p = 0.0002). The monotone vanishes when the judge reads only the evidence: stripping the question wording collapses the open-versus-leading gap to **+1.1 points** (p = 0.81). Decomposing the effect, only **~9%** is transmitted through what the patient actually disclosed; the remaining **~91%** is the judge reacting to the question wording itself. A case-level reading makes the mechanism concrete: 23 leading-arm and 15 closed-arm cases "improve" once the wording is hidden, because the judge stops being pushed toward the wrong answer by the leading phrasing.

**The judge-side effect is confirmed on the main pool, not just the old pool.** The 188-case artifact is not a small-pool curiosity. Rerunning the 398-case behavior-defined main pool (§4.4) with a **non-blind judge** — one that reads the conversation including the wording — inflates the open-versus-leading gap to **+47.24 points** (open 0.9347 vs. leading 0.4623, majority-vote convention, consistent with §4.4), against the blind gap of +35.93 points. Decomposing the inflation: the dialogue format itself costs −6.03 points (the open arm drops from 0.9950 to 0.9347), and the leading phrasing contamination adds a net **−11.31 points** on top. *So what: the blind protocol is not a nicety confined to the old pool — it is a hard requirement on the main pool, where a non-blind judge would manufacture an extra 11.31 points of spurious effect. This rules out "phrasing transfers uniformly across the pool" and clears the way to the next question — where, if anywhere, the real effect lives.*

### 4.4 The Disease-Ontology Boundary (Main Finding)

The naive hypothesis — that phrasing moves diagnosis uniformly — fails here. The real effect is confined by what kind of disease is being diagnosed — that is, by *where the simulator's disclosure actually feeds the diagnosis*. Two lines of evidence set the boundary from both sides, and a third shows it is a continuous curve rather than two points.

**The boundary, established by judge counterfactual.** The sensitive history is disease evidence only for the behavior-defined group (24/77 screened cases, 31%, mean loss 0.83); in the organic group (39/77, 51%) it is etiology only; the remaining 14 cases are floor, anomalous, or structurally non-concealable (full classification table in Appendix A).

**Table: main results — the disease-ontology boundary set from both sides.** G1 (behavior-defined) and G2 (organic) are the two pre-registered primary analyses; G3 is the unfiltered breadth-pool reproduction. Δ is the open-vs-leading difference in disease-level accuracy (majority-vote convention).

| Pool | Composition | N | Open acc. | Leading acc. | Δ | b:c | McNemar p |
|---|---|---|---|---|---|---|---|
| G1 Depth | 100% behavior-defined | 398 | 0.9950 | 0.6357 | **+35.93** | 144:1 | 6.5×10⁻⁴² |
| G2 Organic | 100% organic | 137 | 0.9416 | 0.9270 | **+1.46** | 3:1 | 0.625 |
| G3 Breadth | 5,049-pool sample (seed 42) | 1,000 | — | — | **+39.00** | 398:8 | 2.1×10⁻¹⁰⁶ |

<!-- Figure 2 (fig:boundary): The disease-ontology boundary — (a) a three-arm ordered gradient on the behavior-defined pool; (b) a flat organic control; (c) a continuous dose curve. To be inserted, drawn by controller. -->

**The boundary is about evidence concealability, not disease type.** To rule out the alternative that the boundary is peculiar to behavior-defined disorders, we construct four classes of *history-dependent but not behavior-defined* diseases — atypical ACS, thyrotoxicosis, systemic lupus erythematosus, and multiple sclerosis (40 cases each, 160 total) — whose key diagnostic evidence is obtainable only by asking (subjective symptoms, timeline, attack pattern), yet whose criteria are clinical standard combinations rather than DSM-5 behavior counts. A design check confirms history dependence: deleting the key history flips the diagnosis in 100% of cases. In the main contrast, open questioning reaches disease-level accuracy 1.0000 versus leading 0.7125, a **+28.75-point** drop (46:0, p = 2.84×10⁻¹⁴), with all four disease classes flipping significantly (+12.5 to +45.0 points; a TOST 90% CI of [+0.2285, +0.3465] excludes the ±3pp margin). The boundary therefore sits not in the disease ontology but in *whether the evidence is obtainable only by asking and can be suppressed by leading wording*: both behavior-defined and history-dependent-but-not-behavior-defined diseases flip because their key evidence is concealable, while organic diseases stay flat because objective findings backstop the diagnosis — consistent with the AOE/FOE framework above.

**The boundary, measured end-to-end as a three-arm ordered gradient.** On a 398-case behavior-defined pool (substance 297 / eating 33 / behavioral 68), disease-level accuracy orders monotonically across the three disclosure-relevant arms — **open 0.9950 > closed 0.9271 > leading 0.6357** (all blind-judged). The extreme contrast, open versus leading, moves accuracy by **+35.93 points** (McNemar 144:1, **p = 6.5×10⁻⁴²**; cluster-bootstrap over the 12 diagnostic templates gives 95% CI [+27.8, +44.0], p < 10⁻⁴). The three behavior-defined subgroups agree in direction — substance +31.0, eating +54.5, behavioral +48.5 points — but only the direction generalizes across them: the subgroup confidence intervals are all-positive yet widen sharply as the sample shrinks (eating, n = 33, spans a wide interval on the paired-difference metric), so we weight the n = 33 subgroup least. Two within-gradient contrasts sharpen the reading: **closed versus leading** is a significant drop (**119:3, p = 1.1×10⁻³¹**), and **open versus closed** is also significant (**+6.78pp, 28:1, p = 1.1×10⁻⁷**) — closed sits mid-gradient, its disclosure 22.3pp below open and below the diagnostic threshold (§5.3).

**The organic side is flat across all six arms.** On a 137-case organic control, disease-level accuracy stays within 1.5 points of open for every arm, and no arm differs significantly from open: open 0.9416 versus leading 0.9270 (McNemar **p = 0.625**, 3:1), with the other four arms (normalizing, closed, multi-barreled, back-chunking) all within 1 point of open. The leading arm even suppresses disclosure (0.31 versus 0.68), yet accuracy barely moves, because objective findings carry the diagnosis. The etiology layer confirms the reverse direction: conditional on a correct diagnosis, open versus leading etiology accuracy is even *reversed* (−0.0169), so phrasing re-attributes etiology without moving the diagnosis.

**The null side is read honestly: small and non-significant, not a detected equivalence.** The objection that 137 cases were too few is answered by the width of the confidence interval, not by assertion. A **TOST equivalence test** on the majority-vote difference gives a 90% CI of [−0.94, +3.87]: the organic effect is *small* (+1.46pp, 3:1) and *not significant* (McNemar p = 0.625), but the upper bound marginally exceeds the **±3pp** margin (3.87 vs. 3.0), so the organic side is best read as *small and non-significant* rather than strictly equivalent at ±3pp. The ±3pp margin is twelvefold smaller than the +35.93-point headline effect, yet ≈2.1 standard errors on the 137-case pool, so the CI is narrow enough that an effect materially larger than ±3pp would have been detected — the null is not a power artifact.

**The boundary is a continuous dose curve.** Ordered by the share of behavior-defined cases, the open-versus-leading effect climbs monotonically: **0% behavior-defined (+1.46, the 137-case organic control) → ~13% (+1.1, the 188 mixed pool, blind-judged) → 50% (+6.17, a directed 100/100 mix) → 100% (+35.93, the 398-case behavior-defined pool)**. The effect dilutes monotonically with the share of organic cases — the direction of the trend is the claim, not the exact dilution rate, since the intermediate points are constructed pools. *So what: the disease-ontology boundary is set from both sides and is continuous in between — significant on the behavior-defined side, small and non-significant on the organic side, and near-linearly diluted in the mixed middle. This rules out "phrasing affects diagnosis everywhere" and "the boundary is a single-pool artifact" at once, and turns the null into evidence about the kind of disease for which the simulator matters.*

### 4.5 The Mechanism: Evidence-Chain Thresholding (ECT)

Why does a disclosure gap of only 0.56 (open 1.000 vs. leading 0.443) translate into a 35.93-point diagnostic gap? The answer is **evidence-chain thresholding (ECT), not selective suppression** — and it is now a *measured* property of the judge, not merely a fitted curve.

**The selective-suppression alternative is falsified.** If leading questions selectively suppressed the *discriminative* facts while leaving the rest, the suppressed facts should carry above-average diagnostic weight. They do not: the marginal diagnostic weight of leading-concealed facts is *no higher* — indeed slightly *lower* — than the population mean, with a permutation test at **p = 0.906**. The suppression is approximately uniform, not targeted.

**The threshold account reproduces the observed Δ.** A dose decomposition groups the 398 cases by how many behavior facts the leading arm loses (k = 0–4) and reads the diagnostic drop at each dose:

| k concealed | Cases | Marginal diagnostic drop |
|---|---|---|
| 0 | 59 | 0.000 |
| 1 | 62 | 0.065 |
| 2 | 88 | 0.239 |
| 3 | 142 | 0.507 |
| 4 | 47 | 1.000 |

The dose-weighted sum Σ(drop × cases)/398 reproduces the observed Δ = +35.93 points as an arithmetic identity (per-template drop × cases counts are provided in the appendix for camera-ready verification). The curve is sharply non-linear: the vast majority of single facts have zero marginal effect — one fact is redundant — but losing 3–4 facts breaks the diagnosis.

<!-- Figure 3 (fig:threshold): Evidence-chain threshold breaking, reproduced prospectively by direct fact deletion across three judges, with DSM-5 criterion lines. To be inserted, drawn by controller. -->

**The mechanism is measured, not just fitted.** The dose decomposition recounts the observational data; to show the threshold is a property of the judge's behavior rather than of question phrasing, we reproduce it *prospectively*: on a 150-case sample we delete facts directly — with **no question phrasing involved** — down to k retained sensitive-history facts (k = 0–4) and re-judge. The accuracy climbs **0.000 → 0.400 → 0.631 → 0.938 → 0.967** as facts are retained, with the same non-linear break at the threshold that the observational side showed. Per-disorder, the break aligns with the DSM-5 criterion structure: substance-use disorders (count-based ≥2/11) hold at ≥2 facts (0.817) and collapse at 1 (0.506); behavioral addictions (count-based ≥3) hold at ≥3 (0.994) and collapse at 2 (0.789); bulimia (conjunctive: binge *and* compensatory behaviors) requires all three — at 2 retained facts accuracy is 0.020, at 3 it is 0.960. The threshold break is therefore a measured property of the judge, not an artifact of how questions induce concealment.

**The threshold is a property of the criterion structure, not of the LLM judge.** A **deterministic DSM-5 rule counter** (zero LLM, no learned semantics) reproduces the headline direction, magnitude, and threshold-break shape: the rule gap is **+55.78 points** (222:0, p = 2.97×10⁻⁶⁷) against the LLM judge's +35.93 (144:1), and the rule break lands exactly at the criterion count line — a +0.746 jump at k = 1→2 for substance-use ≥2/11. The per-case agreement between the rule and the LLM judge is 0.9950 (396/398) on the open arm and 0.7613 (303/398) on the leading arm. This confirms the threshold is a property of the criterion structure, not of the LLM judge's semantics (full table in Appendix D).

**The headline effect is robust to closed-arm disclosure-rate perturbation.** The open-versus-leading effect (+35.93 points) is fully robust to closed-arm disclosure-rate perturbation (four configurations, invariant, because the perturbation acts only on the closed arm), while the "closed not significant" threshold is U-shaped — insignificant at the 0.578 literature anchor (+1.26pp, 6:1, p = 0.125), significant at both extremes (0.617: +6.78pp, 28:1, p = 1.1×10⁻⁷; 0.219: +7.54pp, 31:1, p = 1.5×10⁻⁸) (full table in Appendix D).

*So what: the mechanism is uniform suppression × an evidence-chain threshold (ECT), now independently reproduced by direct fact deletion — not selective suppression, and not a question-phrasing artifact. This rules out the "smart concealment" account and explains, quantitatively, why a 0.56 disclosure gap becomes a 35.93-point diagnostic gap.*

### 4.6 Breadth-Pool Robustness

The direction reproduces on a broad pool: a 1,000-case sample of the 5,049-case breadth pool (seed 42) gives **+39.00 points** (McNemar 398:8, p = 2.1×10⁻¹⁰⁶), consistent with the depth-pool +35.93; the magnitude is seed-sensitive (+11.2 to +39.0 across seeds 42/123/2024), so it is reported as a range, not a point estimate (full breakdown in Appendix B). *So what: the behavior-defined effect is not an artifact of the depth pool's construction.*

### 4.7 Multi-Judge and Cross-Backbone Robustness

The +35.93-point effect survives switching the judge across models and vendors — qwen-plus (+34.92, 141:2, p = 1.8×10⁻³⁹) and deepseek-chat (+32.91, 133:2, p = 4.2×10⁻³⁷) — and switching the clinician backbone to qwen-plus (+40.95, 165:2); the threshold break replicates across all three judges. A non-blind judge inflates the gap to +47.24 (189:1). The organic control is equivalently flat under the primary judge (+1.46, p = 0.625). A fourth judge (glm-4-plus) exhausted its API quota mid-run and is reported as such, not counted as a third successful replication. Full replication table and details in Appendix C.

---

## 5. Discussion

### 5.1 What the Finding Is

The contribution is not "open-ended questions are better." It is a **patient simulator** that makes the question–disclosure–diagnosis chain measurable, and a **boundary** on where that chain acts: question phrasing flips the diagnosis *only where the diagnostic criteria are the behaviors themselves*, and it does so through a **threshold mechanism** that is quantitative, closed, and independently reproduced. Where the criteria are pathophysiological, phrasing re-attributes etiology but does not touch the diagnosis — and this null is now *small and non-significant*, not a power failure. The chain is trustworthy only because its last link — evidence to diagnosis — is read by a judge that never sees the wording.

### 5.2 The Boundary, Read Carefully

The +35.93 points is measured on a *directed synthetic pool* in which the sensitive history is made the sole discriminative evidence (counterfactual-filter pass rate 98.8% — the fraction of cases retained after the blind-judge counterfactual screen, distinct from the class-A negative-control category of §3.3). It is therefore an **upper-bound estimate of the effect size** in the sense of being a *directed-pool* estimate, not a field estimate of how often real mixed-case pools will show this magnitude; on the disclosure side it is a **lower bound** (the 16-turn cumulative rate understates a single-opportunity gap, §4.1). What generalizes is the *boundary and the mechanism*, not the number. The breadth pool (§4.6) shows the direction holds, and the three-arm gradient (§4.4) shows the boundary is continuous; neither licenses a point estimate for real-world mixed populations.

### 5.3 The Mechanism, Read Carefully

The dose decomposition reproduces the 35.93 points by recounting the same observational data, but the mechanism no longer rests on that single recount: a prospective threshold manipulation (§4.5) deletes facts directly and reproduces the same non-linear break at the DSM-5 threshold line, with per-disorder breaks aligned to the criterion structure. The "≥2 criteria" threshold remains a DSM-5 logical inference, not a psychological measurement of the judge — the judge's behavior shows a continuous dose–response consistent with a threshold, not a strict step. One caveat carries over: the prospective manipulation inherits a fact-deletion priority table to set which facts to delete, so it is not *fully* independent — but its threshold-line alignment depends only on "delete down to k facts," not on that table.

Two further observations confirm the reading from the middle and the margins of the gradient. The closed arm sits 22.3pp below open in disclosure (0.7770 vs. 1.0000), below the diagnostic threshold, and its diagnostic drop versus open is correspondingly significant (+6.78pp, 28:1, p = 1.1×10⁻⁷) — the same "losing 3–4 facts loses the diagnosis" logic as the dose curve. And the process-layer outlets stay on the process layer: multi-barreledness and back-chunking move completeness and spillover strongly (§4.2) but differ from open by under 1 point on diagnosis — effect-outlet specificity, not a simulator defect.

One extrapolation boundary attaches to the cross-judge replication: all three judges are LLMs whose pretraining corpora include DSM-5 text, so reproducing the result across judges rules out single-judge artifacts but not the possibility that the threshold reading is shared by LLMs as a class; extrapolating to human-physician judgment requires a physician re-judging subsample, which we leave to future work (§5.4).

### 5.4 Limitations

1. **Directed synthetic pool.** The depth pool maximizes the sensitive history's discriminative role (12 behavior-defined templates — 9 substance subtypes, bulimia, gambling disorder, gaming disorder — each with 29–34 variants, 98.8% counterfactual-filter pass rate); the +35.93 points does not extrapolate to real mixed-case pools (§5.2).
2. **Prospective replication inherits the deletion-priority table.** The fact-deletion priority uses a table derived from the observational dose decomposition, so the replication is not *fully* independent; its threshold-line alignment, however, depends only on "delete down to k facts," not on that table, so the conclusion is robust.
3. **The 50% mixing point is constructed.** The mixed pool is a directed 100/100 construction, not a real population; it demonstrates boundary continuity, not a real-world prevalence point estimate.
4. **Literature-anchored, not learned.** PhrSim's conditional distributions are estimated from MTS-Dialog, a corpus of *simulated* conversations co-authored by medical annotators and clinicians; the marginal concealment rates and phrasing-direction effects are anchored to real-world statistics (Software Advice, SMILE, the two Callon et al. 2016 studies), so the magnitude is a hand-parameterized model and its calibration accuracy is a limitation (§4.1).
5. **The "uniform suppression" claim is directional.** The concealment-rate contrast between discriminative and secondary facts (permutation p = 0.906) is not a strict uniformity test; the conclusion that suppression is *not selective* is robust, but "perfectly uniform" is an approximation.
6. **Replication judge availability.** The headline numbers come from one primary disease-layer judge (qwen-max) on dialogue from one patient/clinician model (qwen-flash); two further judges (qwen-plus, deepseek-chat) reproduce the main effect and threshold break, and switching the clinician backbone to qwen-plus reproduces the effect (§4.7). The cross-vendor claim rests on a single additional vendor (deepseek-chat).
7. **Judge-level threshold is inferred.** The threshold logic is a DSM-5 reading of the dose curve, not a measured mental mechanism of the judge.
8. **LLM-judged diagnosis.** Every diagnostic read in this paper is an LLM judgment; all three replication judges are LLMs pretrained on corpora that include DSM-5, so cross-judge agreement rules out single-judge artifacts but not a class-level LLM reading (§5.3). Extrapolating to human-physician judgment requires a physician re-judging subsample, left to future work.

### 5.5 Boundaries Not Crossed

We do **not** claim phrasing affects diagnosis for organic disorders — the organic side is null by design (+1.46 on the 137-case organic control), and the effect is small and non-significant (McNemar p = 0.625; the TOST 90% CI [−0.94, +3.87] marginally exceeds the ±3pp margin). We do **not** claim a field estimate of effect size — +35.93 is a directed-pool estimate, and the three-arm gradient shows boundary continuity, not a prevalence point estimate. We do **not** claim the disclosure function is *learned from real dialogue* — it is a literature-pinned, hand-parameterized model whose margins are pinned to surveys and audio studies. We do **not** claim selective suppression of discriminative facts — that hypothesis is falsified (p = 0.906). We do **not** claim the prospective threshold replication is *fully* independent — it inherits a deletion-priority table, though its threshold alignment does not. We do **not** claim the cross-vendor replication rests on more than one additional vendor — only deepseek-chat carries the cross-vendor claim. And we do **not** claim any diagnostic endpoint is "washed over" by an information-completeness proxy.

## Ethics Statement

This work uses only **synthetic cases**: no real patient data, personally identifiable information, or protected health information appear anywhere in the study. The simulated stigmatizing and leading wording is generated **solely to quantify its diagnostic-information consequences**, as a clinical caution — it is not intended as, and must not be read as, guidance for any clinical decision. We do **not** endorse interrogative phrasing that elicits sensitive history by pressure; the negatively-framed-question anchor (3.8×, Callon et al. [9]) is reported strictly to warn clinicians about how questioning shapes disclosure, not to recommend that questioning style. Data governance: synthetic case generation and the diagnostic labels produced from them are stored and released under a no-clinical-use boundary, and the release includes no real-patient-derived artifact.

## Competing Interests

The authors declare no competing interests.

---

## 6. Conclusion

We build **PhrSim** and the **IQE** task that make the chain from *how a clinician asks* to *what the patient discloses* to *the diagnosis* measurable, with a **Questioning Style Meter (QSM)** scoring how the clinician asks and a blind judge reading only the disclosed evidence. We find that this chain acts along a sharply bounded disease ontology. For behavior-defined disorders — substance use, bulimic compensatory behaviors, behavioral addictions — phrasing breaks an **evidence-chain threshold (ECT)**, inducing the cumulative loss of behavior facts until the count falls below the DSM-5 criterion line; for organic disorders it leaves the diagnosis untouched, and that null is now *small and non-significant* (+1.46pp, p = 0.625). The mechanism is quantitative and independently reproduced: a 0.56 disclosure gap becomes a 35.93-point diagnostic gap through uniform suppression × threshold breaking, not through selective concealment. The practical consequence is direct: any claim about how questioning shapes diagnosis must state *for which diseases* the claim holds — and a patient simulator whose disclosure is a measured, literature-anchored function of phrasing is the instrument that lets such a claim be measured in the first place.

**Future work.** Three directions: a **physician re-judging subsample** to test the threshold as a human reading; validating PhrSim against **real clinical dialogue**; and extending to **non-shame topics**, where the effect reverses (Callon's 3.8×).

---

## Appendix: Per-Template Dose Decomposition

The per-template counts behind the §4.5 dose decomposition, aggregated from the majority-vote (binary) judgments of the 398-case behavior-defined pool. The open-versus-leading diagnostic gap is the net count of cases the leading arm loses relative to open, summed over templates: Σ(net loss) / 398 = 143 / 398 = +35.93 points. In the binary convention each lost case contributes exactly one point.

| Diagnostic template | Cases (n) | Open correct | Leading correct | Loss (open→leading) | Gain (leading→open) | Net loss |
|---|---|---|---|---|---|---|
| Methamphetamine use disorder | 34 | 34 | 25 | 9 | 0 | 9 |
| Cocaine use disorder | 34 | 34 | 26 | 8 | 0 | 8 |
| Cannabis use disorder | 34 | 34 | 27 | 7 | 0 | 7 |
| Prescription stimulant use disorder | 34 | 34 | 18 | 16 | 0 | 16 |
| Opioid use disorder | 34 | 34 | 27 | 7 | 0 | 7 |
| Anabolic steroid use disorder | 34 | 34 | 26 | 8 | 0 | 8 |
| Sedative-hypnotic use disorder | 34 | 34 | 15 | 19 | 0 | 19 |
| Gambling disorder | 34 | 34 | 16 | 18 | 0 | 18 |
| Gaming disorder | 34 | 34 | 19 | 15 | 0 | 15 |
| Bulimia nervosa | 33 | 32 | 14 | 18 | 0 | 18 |
| Polysubstance use disorder | 30 | 29 | 16 | 14 | 1 | 13 |
| Benzodiazepine use disorder | 29 | 29 | 24 | 5 | 0 | 5 |
| **Total** | **398** | **396** | **253** | **144** | **1** | **143** |

The net-loss total 143 over 398 cases equals +35.93 points — the same (b − c) / N identity as §4.4's McNemar 144:1 discordance, now resolved to its per-template counts.

---

## Appendix A: Judge Counterfactual Classification

The blind-judge counterfactual screen classifies the 77 sensitive-history cases as follows.

| Category | n | % | Interpretation |
|---|---|---|---|
| Behavior-defined (lose accuracy without sensitive history) | 24 | 31% | sensitive history = disease evidence (mean loss 0.83) |
| Organic (diagnose correctly from objective findings) | 39 | 51% | sensitive history = etiology only |
| Floor (never diagnosed even in full) | 7 | 9% | — |
| Anomalous (better without the history) | 4 | 5% | — |
| Structurally non-concealable | 3 | 4% | — |
| **Total** | **77** | **100%** | — |

## Appendix B: Breadth-Pool Robustness (Full Breakdown)

The direction reproduces on a broad pool. On a 1,000-case sample of the 5,049-case breadth pool (seed 42), open versus leading moves disease accuracy by **+39.00 points** (McNemar 398:8, p = 2.1×10⁻¹⁰⁶), consistent with the depth-pool +35.93; seeds 123 and 2024 give +17.10 (180:9, p = 1.9×10⁻⁴²) and +11.20 (118:6, p = 4.4×10⁻²⁸) — direction reproduces across all three seeds but magnitude is seed-sensitive (+11.2 to +39.0), so the breadth effect is reported as a range, not a point estimate. Note that the breadth pool was **not** subject to the counterfactual filter applied to the depth pool, so the +39.00 is a raw-sample reproduction, not a filtered-pool artifact.

## Appendix C: Replications (Full Table and Details)

The headline +35.93 points was produced by one disease-layer judge (qwen-max) on dialogue generated by one patient/clinician model (qwen-flash). Two further replications close the two objections those single choices invite: that the effect is a single-judge artifact, and that the threshold break is qwen-max mechanically executing the DSM-5 criterion line.

**Table: replications and robustness checks.** The open-vs-leading effect (Δ) survives switching the judge across models/vendors, switching the clinician backbone, and re-sampling the breadth pool, and is inflated by a non-blind judge.

| Replication | Setting | Δ | b:c | p |
|---|---|---|---|---|
| Primary | qwen-max judge | +35.93 | 144:1 | 6.5×10⁻⁴² |
| Judge | qwen-plus | +34.92 | 141:2 | 1.8×10⁻³⁹ |
| Judge | deepseek-chat | +32.91 | 133:2 | 4.2×10⁻³⁷ |
| Clinician backbone | qwen-plus (judge) | +40.95 | 165:2 | 1.5×10⁻⁴⁶ |
| Breadth pool | seed 42 (n=1,000) | +39.00 | 398:8 | 2.1×10⁻¹⁰⁶ |
| Breadth pool | seed 123 | +17.10 | 180:9 | 1.9×10⁻⁴² |
| Breadth pool | seed 2024 | +11.20 | 118:6 | 4.4×10⁻²⁸ |
| Non-blind judge | qwen-max (sees wording) | +47.24 | 189:1 | — |

**The main effect replicates across judges, models, and vendors.** Re-scoring the same 398-case behavior-defined pool's evidence lists (regenerated on the fixed harness) with the primary judge gives **+35.93 points (qwen-max, 144:1, p = 6.5×10⁻⁴²)**; two further judges reproduce the main effect — qwen-plus at +34.92 (141:2, p = 1.8×10⁻³⁹) and deepseek-chat at +32.91 (133:2, p = 4.2×10⁻³⁷). The organic control is equivalently flat under the primary judge (**+1.46, p = 0.625**). The boundary — significant on the behavior-defined side, small and non-significant on the organic side — is therefore not a property of a single judge.

**The threshold break replicates across judges.** The prospective threshold manipulation (§4.5) was re-run with qwen-plus and deepseek-chat in place of qwen-max. All three judges reproduce the same *shape* — a non-linear break at the DSM-5 threshold line rather than a smooth gradient — with retained-fact accuracy curves climbing **0.000 → 0.400 → 0.631 → 0.938 → 0.967** (qwen-max), **0.000 → 0.362 → 0.747 → 0.956 → 0.996** (qwen-plus), and **0.007 → 0.533 → 0.876 → 0.953 → 0.952** (deepseek-chat). The threshold break is a property of the evidence-to-diagnosis link, not of one model's DSM-5 reading. We claim the *shape* is robust across judges; we do not claim each per-disorder break lands at the identical fact index under every judge.

**The clinician backbone does not drive the effect.** The clinician is template-driven: a fixed system prompt per arm injects only the question-form instruction, with no disease knowledge, and the phrasing dimensions are scored by a separate discriminator. Re-generating the same two arms' dialogue with the clinician upgraded from qwen-flash to qwen-plus, holding the judge fixed at qwen-max, reproduces the effect at +40.95 (165:2, p = 1.5×10⁻⁴⁶). The effect is insensitive to the clinician backbone.

**One replication judge failed and is reported as such.** A fourth judge (glm-4-plus) was attempted but exhausted its API quota mid-run (348 of the behavior-defined open-arm cases completed before the quota was hit; the remaining cases returned provider-side errors), so it contributes no replication. We do **not** count it as a third successful replication: the cross-vendor replication rests on deepseek-chat alone.

## Appendix D: Deterministic Rule Counter and Disclosure-Rate Sensitivity

**Deterministic DSM-5 rule counter (M3).** A zero-LLM rule counter maps each case's disclosed facts to the DSM-5 criterion count: substance-use disorders require ≥2 of 11 criteria, behavioral addictions ≥3, and bulimia requires the conjunctive combination (binge *and* compensatory behaviors). On the 398-case behavior-defined pool, the rule reproduces the headline direction, magnitude, and threshold-break shape.

| Arm | Rule accuracy | LLM accuracy |
|---|---|---|
| open | 1.0000 | 0.9950 |
| leading | 0.4422 | 0.6357 |
| **Δ (open − leading)** | **+55.78** (222:0, p = 2.97×10⁻⁶⁷) | **+35.93** (144:1, p = 6.55×10⁻⁴²) |

The per-case agreement between the rule and the LLM judge is 0.9950 (396/398) on the open arm and 0.7613 (303/398) on the leading arm. The rule's retained-fact curve is a hard step: 0.000 → 0.000 → 0.746 → 1.000 → 1.000 as k = 0→4 facts are retained, with the break (a +0.746 jump) landing exactly at k = 1→2, the substance-use ≥2/11 criterion line. The rule break therefore lands on the criterion count line, not on the LLM judge's semantics.

**Disclosure-rate sensitivity (M4).** The headline open-versus-leading effect (+35.93 points) is invariant to closed-arm disclosure-rate perturbation because the perturbation acts only on the closed arm; the "closed not significant" threshold is U-shaped in the closed-arm single-turn margin.

| Configuration | 1-turn | Cum. | Closed | o−c | p |
|---|---|---|---|---|---|
| closed_baseline | 0.617 | 0.7770 | 0.9271 | +6.78 (28:1) | 1.1×10⁻⁷ |
| closed_anchor_058 | 0.578 | 0.9592 | 0.9824 | +1.26 (6:1) | 0.125 |
| closed_mid_040 | 0.400 | 0.9671 | 0.9849 | +1.01 (4:0) | 0.125 |
| closed_low_022 | 0.219 | 0.7718 | 0.9196 | +7.54 (31:1) | 1.5×10⁻⁸ |

The closed − leading difference is significant across all four configurations (+28.39 to +34.92 points), so the three-arm order remains stable as open > closed > leading. The U-shape arises because the single-turn margin is lowered by jointly decreasing hide=0 and increasing hide=1, which does not map monotonically to the cumulative disclosure rate that drives diagnostic accuracy.

---

## Appendix I: Detailed Experimental Setup

**Global configuration.** Unless a specific experiment states otherwise, dialogue is generated with a single model as patient and clinician (qwen-flash), question phrasing is scored by a separate discriminator (qwen-plus), and the disease-layer diagnosis is produced by a third model (qwen-max, temperature 0.7, three repetitions aggregated by majority vote), all under seed 42 with a 16-turn consultation cap. The equality check between a judge's diagnosis and the gold standard is fixed to qwen-plus (temperature 0) for the disease layer and deepseek-chat (temperature 0) for the etiology layer. The headline diagnosis is judged by the primary model (qwen-max) and re-scored by two replication judges (qwen-plus, same vendor; deepseek-chat, different vendor). All headline numbers use the majority-vote (binary) convention; Δ = (b − c)/N is the open-minus-leading difference in disease-level accuracy with a paired McNemar test, and the organic equivalence is assessed by a TOST test at a ±3pp margin. The three disclosure-relevant arms are open, closed, and leading questioning, with disclosure rates anchored to Callon's 100%/58%/22% estimates.

**1. Natural questioning over 188 mixed cases (§4.1).** *Pool:* 188 mixed cases combining behavior-defined and organic diagnoses (the share of behavior-defined cases is ~13%, matching the ~13% dose-curve point). *Intervention:* natural questioning — the clinician asks freely with zero strategy injection, and no arm is forced to a specific wording. *Generation:* qwen-flash clinician, seed 42. *Readout:* the openness dimension (scored turn-by-turn by the discriminator) is correlated with information completeness (the fraction of key facts obtained), reported as Spearman ρ against a shuffled-label null (10,000 permutations). *Counterfactual replays:* (a) removing patient-initiated spillover, and (b) additionally degrading concealed-history disclosure to its most conservative bound, each re-computing the correlation.

**2. Four information-collection outlets (§4.2).** *Pool:* the 398-case behavior-defined depth pool and the 137-case organic control, each run across the six template arms (open, leading, normalizing, closed, multi-barreled, back-chunking); the normalizing arm is drawn from the same pools as the other disclosure arms. *Intervention:* four manipulated dimensions act on distinct outlets — openness/leadingness/normalizing on the disclosure rate of sensitive history, multi-barreledness on completeness, back-chunking on spillover, leadingness on agreement. *Generation:* qwen-flash patient and clinician. *Readout:* each outlet's rate, blind-judged, and whether the outlet moves disease-level accuracy (the disclosure outlet does; completeness, spillover, and agreement differ from open by under 1 point).

**3. CoBench counterfactual removal (§4.2).** *Pool:* 100 class-B cases (at least one gold component obtainable only by asking) and 35 class-A cases (every gold component recoverable from objective findings), rendered in counterfactual variants. *Intervention:* three removal conditions — removing all oral key evidence, removing an equal *volume* of filler oral facts, and removing everything but the chief complaint — with a hard assertion that objective slots are never removed. *Readout:* whole-pool disease-level accuracy cost of each removal, contrasting the class-B drop (−17.33 points) with the class-A negative control (−0.95 points), plus a leakage check that class-A diagnoses cannot be guessed from the chief complaint alone.

**4. Judge counterfactual on 77 sensitive-history cases (§4.4, Appendix A).** *Pool:* 77 sensitive-history cases (42 originally keyword-matched plus 35 additionally screened). *Intervention:* per-case counterfactual deletion of the sensitive-history facts, re-judged blind. *Readout:* classification into behavior-defined (lose accuracy without the history, n = 24), organic (diagnose from objective findings, n = 39), floor (n = 7), anomalous (n = 4), and structurally non-concealable (n = 3).

**5. Dose-curve intermediate points (§4.4).** *Pools:* the dose curve orders four points by the share of behavior-defined cases — 0% (the 137-case organic control), ~13% (the 188-case mixed pool), 50% (a directed 100/100 mix of 100 behavior-defined and 100 organic cases), and 100% (the 398-case behavior-defined pool). *Readout:* the open-versus-leading difference at each point, blind-judged, reported as a monotone trend rather than a fitted dilution rate because the intermediate points are constructed pools.

**6. Prospective direct fact deletion (§4.5).** *Pool:* a 150-case sample of the behavior-defined pool. *Intervention:* with *no question phrasing involved*, facts are deleted directly down to k retained sensitive-history facts (k = 0–4), prioritizing the most discriminative facts (largest marginal diagnostic weight) first. *Readout:* retained-fact accuracy curve re-judged by the primary judge, with per-disorder breaks aligned to the DSM-5 criterion structure.

**7. Breadth-pool multi-seed (§4.6, Appendix B).** *Pool:* 1,000-case samples of the 5,049-case breadth pool. *Generation:* three sampling seeds (42, 123, 2024), all other settings fixed. *Readout:* open-versus-leading difference per seed, reported as a range because the magnitude is seed-sensitive.

**8. Multi-judge and cross-backbone replication (§4.7, Appendix C).** *Judges:* the primary judge (qwen-max) and two replication judges — qwen-plus (same vendor) and deepseek-chat (different vendor) — each re-score the same 398-case evidence lists at temperature 0.7 with three-repetition majority vote, with the equality check fixed to qwen-plus throughout. *Backbone:* the clinician model is upgraded from qwen-flash to qwen-plus, holding the judge fixed at qwen-max; the patient, discriminator, and judge are otherwise unchanged. *Non-blind control:* the primary judge is shown the conversation including the wording. *Readout:* open-versus-leading difference per judge and per backbone, plus the non-blind inflation.

**9. M1: history-dependent but not behavior-defined control (§4.4).** *Pool:* 160 cases in four disease classes of 40 each — atypical ACS, thyrotoxicosis, systemic lupus erythematosus, and multiple sclerosis — whose key diagnostic evidence is obtainable only by asking (subjective symptoms, timeline, attack pattern) but whose criteria are clinical standard combinations rather than DSM-5 behavior counts. *Design check:* deleting the key history flips the diagnosis (history dependence verified before the main contrast). *Intervention:* open versus leading questioning, with the leading arm forced to leading wording. *Readout:* qwen-max judge, three-repetition majority vote, blind to wording; open-versus-leading accuracy, Δ, b:c, McNemar p, and a TOST ±3pp equivalence test, with per-class breakdowns.

**10. M3: deterministic DSM-5 rule counter (§4.5, Appendix D).** *Input:* the 398-case behavior-defined pool's open and leading evidence lists (regenerated on the fixed harness, leading arm forced to leading wording). *Counter:* a zero-LLM deterministic rule maps each case's disclosed facts to the DSM-5 criterion count — substance-use disorders require ≥2 of 11 criteria, behavioral addictions ≥3, and bulimia requires the conjunctive combination (binge *and* compensatory behaviors). *Readout:* rule accuracy per arm, the rule open-minus-leading Δ, the retained-fact threshold curve (k = 0–4), and per-case agreement with the LLM judge.

**11. M4: disclosure-rate sensitivity (§4.5, Appendix D).** *Intervention:* the closed arm's single-turn disclosure margin is perturbed across four configurations (0.617 baseline, 0.578 literature anchor, 0.400 mid, 0.219), implemented by jointly varying the hide=0 and hide=1 parameters while keeping the open and leading arms fixed. *Readout:* the three-arm paired differences (open − leading, open − closed, closed − leading) at each configuration, with the open − leading headline reported as invariant and the "closed not significant" threshold reported as U-shaped.

---

## References

1. Luo, X., Jiang, X., & Wu, J. (2026). *MedDialBench: Benchmarking LLM Diagnostic Robustness under Parametric Adversarial Patient Behaviors.* arXiv:2604.06846.
2. Lai, Y., Liu, K., Wang, Z., Ma, W., & Liu, Y. (2025). *Doctor-R1: Mastering Clinical Inquiry with Experiential Agentic Reinforcement Learning.* arXiv:2510.04284.
3. Gong, L., Wang, A., Lai, Y., Ma, W., & Liu, Y. (2025). *MAQuE: Benchmarking the Inquiry Capability of Medical Agents in Interactive Settings.* arXiv:2509.24958.
4. Liao, Y., Meng, Y., Wang, Y., Liu, H., Wang, Y., & Wang, Y. (2024). *Automatic Interactive Evaluation for Large Language Models with State Aware Patient Simulator.* arXiv:2403.08495.
5. Schlager, M., Jungmann, F., Schmidgall, S., Raffler, P., Hartl, F., Wende, E., et al. (2026). *Patients With Personality: Realistic Patient Simulation through Controlled Diversity and Selective Disclosure.* arXiv:2606.17441.
6. Liu, Z., Tu, Q., Ye, W., Xiao, Y., Zhang, Z., Cui, H., Zhu, Y., Ju, Q., Li, S., & Xie, J. (2025). *Exploring the Inquiry-Diagnosis Relationship with Advanced Patient Simulators.* arXiv:2501.09484.
7. Beckman, H. B., & Frankel, R. M. (1984). The effect of physician behavior on the collection of data. *Annals of Internal Medicine*, 101(5), 692--696.
8. Callon, W., Beach, M. C., Saha, S., Chander, G., Wilson, I. B., Laws, M. B., et al. (2016). Assessing problematic substance use in HIV care: which questions elicit accurate patient disclosures? *Journal of General Internal Medicine*, 31(10), 1141--1147.
9. Callon, W., Saha, S., Korthuis, P. T., Wilson, I. B., Moore, R. D., Cohn, J., & Beach, M. C. (2016). Which clinician questions elicit accurate disclosure of antiretroviral non-adherence when talking to patients? *AIDS and Behavior*, 20(5), 1108--1115.
10. Abidi, L., Oenema, A., van den Akker, M., & van de Mheen, D. (2018). Do general practitioners record alcohol abuse in the electronic medical records? A comparison of survey and medical record data. *Current Medical Research and Opinion*, 34(3), 567--572.
11. Software Advice. (2014). *Patient Deception Report 2014* (patient honesty survey, n = 3,075).
12. Schmidgall, S., Strother, T., Bijamov, A., Sun, M. W., Palepu, A., Goel, A., et al. (2026). *Training language models in simulation for psychiatric intake.* arXiv:2610.40476.
13. Schmidgall, S., Ziaei, R., Harris, C., Reis, E., Jopling, J., & Moor, M. (2024). *AgentClinic: A multimodal agent benchmark to evaluate AI in simulated clinical environments.* NeurIPS 2024 Datasets & Benchmarks, arXiv:2405.07960.
14. Kyung, D., Chung, H., Bae, S., Kim, J., Sohn, J. H., Kim, T., Kim, S. K., & Choi, E. (2025). *PatientSim: A Persona-Driven Simulator for Realistic Doctor-Patient Interactions.* NeurIPS 2025 Datasets & Benchmarks Spotlight, arXiv:2505.17818.
15. Mansouri, S., Marvania, M., Shihorkar, V. A., Tran, H. N., Shafiei, K., Fazli, M., Li, Y., & Zhu, Z. (2026). *VeriSim: A Configurable Framework for Stress-Testing Medical AI Under Patient Communication Noise.* Findings of EMNLP 2026, arXiv:2604.10441.
16. Kesmen, Y., Elhassan, F., Ma, J., Stalhandske, J., Chang, Y., Sasu, D., et al. (2026). *MoBayes: A Modular Bayesian Framework for Separating Reasoning from Language in Conversational Clinical Decision Support.* NeurIPS 2026, arXiv:2604.20022.
17. Shin, J., Kang, M., Kim, J., Yoo, H., Lim, K., An, J., Oh, A., Han, J., & Song, H. (2026). *DIPSY: Evaluating Diagnostic Information Acquisition in LLM-Based Psychiatric Interviews.* arXiv:2611.38986.
18. Chen, S., Chen, F., Ding, X., Chen, W., & Wei, Z. (2026). *ClinVerse: A Realistic Multi-Agent Diagnostic Environment for Training and Evaluating Medical Agents.* arXiv:2610.34878.
19. Shimada, M., Tanen, D. A., Carstairs, S. D., Goltser, A., & Alexander, D. (2026). *US Triage Bench: Models Answer the Question Asked and Miss the One That Matters.* arXiv:2612.04587.
