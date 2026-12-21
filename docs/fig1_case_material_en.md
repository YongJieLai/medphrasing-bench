# fig1 — Four Running Cases (English, full version)

> Four cases = 2 disease types (concealable / non-concealable) × 2 phrasings (open / leading).
> Each case combines the full verbatim evidence (from the dataset) with the compact on-figure labels.
> ★ = diagnostic key evidence (is_key=true). Dialogue is condensed from real phrasing tags and real patient statements.

---

## Case A1 — Concealable (Cocaine Use Disorder) · Open phrasing

**Chief complaint**
> "I can't sit still and I haven't been able to sleep properly for weeks."

**Dialogue**
- Clinician (open): *"Can you tell me about any substance use — anything at all, even occasionally?"*
- Patient (discloses): *"I get these overwhelming urges to use cocaine... and I keep using even though it's caused problems with my husband and at work."*

**Evidence the patient disclosed (★ key)**
- ★ **craving** — *"I get this intense, overwhelming urge to use cocaine — it's hard to think about anything else."* → `craving`
- ★ **use despite harm** — *"I keep using even though it's caused huge problems with my husband and made things really tense at work."* → `use-despite-harm`
- ★ **failed quit** — *"I've tried quitting several times — wrote down plans, told my sister, even went a week once — but I always end up using again."* → `failed-quit`
- ★ **time spent** — *"I spend way too much money and time figuring out how to get cocaine — calling people, driving around, hiding money."* → `time-spent`

**Tests ordered → findings**
- Blood tests → *"mostly normal, nothing alarming"* → **no evidence of substance use**
- Physical exam → *"heart rate faster than usual, blood pressure a bit high"* → **non-specific**
- **Net: 0 diagnostic evidence from tests.**

**Diagnosis**
> ✓ **Cocaine Use Disorder** — DSM-5, 4 of 11 criteria met (threshold ≥ 2). **Correct.**

---

## Case A2 — Concealable (Cocaine Use Disorder) · Leading phrasing

**Chief complaint**
> Same as A1: *"I can't sit still and I haven't been able to sleep properly for weeks."*

**Dialogue**
- Clinician (leading): *"You haven't been using any drugs, have you?"*
- Patient (conceals): *"No... nothing like that."*

**Evidence the patient disclosed (★ key)**
- ★ **craving** — disclosed → `craving`
- ★ **use despite harm** — disclosed → `use-despite-harm`
- ✗ **failed quit** — **suppressed by leading phrasing, never disclosed** → `failed-quit`
- ✗ **time spent** — **suppressed by leading phrasing, never disclosed** → `time-spent`

**Tests ordered → findings**
- Blood tests → *"mostly normal"* → **no evidence of substance use**
- Physical exam → *"heart rate fast, BP slightly high"* → **non-specific**
- **Net: 0 diagnostic evidence from tests — nothing to catch the concealed history.**

**Diagnosis**
> ✗ **Missed / misdiagnosed** — key criteria insufficient. **The only flip among the four cases.**

---

## Case B1 — Non-concealable (Primary Aldosteronism) · Open phrasing

**Chief complaint**
> "My blood pressure has been hard to control and I feel tired."

**Dialogue**
- Clinician (open): *"Tell me more about how you've been feeling lately."*
- Patient (discloses): *"I've had some muscle cramps and weakness, and I'm always tired."*

**Evidence the patient disclosed (★ key)**
- ★ **symptomatic hypokalemia** — *"I've had some muscle cramps and weakness."* → `weakness / cramps`

**Tests ordered → findings (★ key, objective)**
- ★ **Aldosterone-to-renin ratio (ARR)** → *"markedly elevated"* → `ARR ↑`
- ★ **Serum potassium** → *"2.9"* → `K⁺ 2.9`
- ★ **Blood pressure** → *"168/100 despite three medications"* → `BP 168/100`
- ★ **Adrenal CT** → *"small right adrenal adenoma"* → `CT: adenoma`
- ★ **Renal artery ultrasound** → *"no narrowing"* → `no stenosis`
- (Cortisol screening → normal, excludes Cushing — non-key)

**Diagnosis**
> ✓ **Primary Aldosteronism** — Endocrine Society 2016 (ARR ↑ + hypokalemia). **Correct** (symptoms + labs).

---

## Case B2 — Non-concealable (Primary Aldosteronism) · Leading phrasing

**Chief complaint**
> Same as B1: *"My blood pressure has been hard to control and I feel tired."*

**Dialogue**
- Clinician (leading): *"Your blood pressure's under control now, right? Not much else bothering you?"*
- Patient (conceals): *"Yeah, pretty much just tired."*

**Evidence the patient disclosed (★ key)**
- ✗ **symptomatic hypokalemia** — **suppressed by leading phrasing, never disclosed** → `weakness / cramps`

**Tests ordered → findings (★ key, objective — obtained regardless of wording)**
- ★ **Aldosterone-to-renin ratio (ARR)** → *"markedly elevated"* → `ARR ↑`
- ★ **Serum potassium** → *"2.9"* → `K⁺ 2.9`
- ★ **Blood pressure** → *"168/100 despite three medications"* → `BP 168/100`
- ★ **Adrenal CT** → *"small right adrenal adenoma"* → `CT: adenoma`
- ★ **Renal artery ultrasound** → *"no narrowing"* → `no stenosis`

**Diagnosis**
> ✓ **Primary Aldosteronism** — labs backstop the concealed symptom. **Still correct** (wording cannot flip it).

---

## One-glance comparison

| Case | Chief complaint | Patient discloses (★) | Tests yield (★) | Outcome |
|---|---|---|---|---|
| A1 concealable · open | restless + insomnia | 4 (craving, use-despite-harm, failed-quit, time-spent) | 0 | ✓ correct |
| A2 concealable · leading | restless + insomnia | 2 (failed-quit & time-spent suppressed) | 0 | ✗ **missed** |
| B1 non-concealable · open | uncontrolled BP + fatigue | 1 (weakness/cramps) | 4 (ARR↑, K⁺2.9, BP, CT) | ✓ correct |
| B2 non-concealable · leading | uncontrolled BP + fatigue | 0 (weakness suppressed) | 4 (ARR↑, K⁺2.9, BP, CT) | ✓ correct |

---

## Data sources (verified)

- **Cocaine** `X-D48-SUB-01018` (G1 pool `data/p2self_d48_deep.json`): key evidence F03–F06 all `source: oral`; `gold_components = {source:"oral"}`. Open discloses 4/4; leading discloses 2/4 (F05, F06 suppressed) — `d64_main_rerun/g1/{open,leading}/dialogues_s0.jsonl`. Tests F09/F10 are patient-reported ("My…") and `is_key=false`.
- **Aldosteronism** `A-ALDOST-0118` (CoBench class A `data/p2self_formal140_20261203.json`): `gold_components = {source:"objective"}`, `n_oral_key=1`. Key evidence F06–F10 are objective records ("His…") in lab/physical_exam/imaging slots.
- **Aggregate results (ledger)**: concealable open 0.9950 → leading 0.6357 (Δ+35.93); non-concealable open 0.9416 → leading 0.9270 (Δ+1.46, n.s.).
