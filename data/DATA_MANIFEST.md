# Data Manifest

Anonymous data release accompanying **“How You Ask Flips the Diagnosis in LLM Medical Interviews.”**
The files support research reproduction only and are not intended for clinical use.

## Headline results

All values below use the corrected mapping and the same aggregation rules as the paper.

| Measurement | Result |
|---|---:|
| G1 depth (n=398), open − leading | **+32.91 pp**, discordance 132:1 |
| G2 organic control (n=137), open − leading | **+1.46 pp**, discordance 3:1 |
| G3 breadth (n=1000, seed 42), open − leading | **+37.80 pp**, discordance 385:7 |
| G1 non-blind judge, full conversation | **+45.73 pp**, discordance 184:2 |
| G1 sensitive-history disclosure, open vs leading | **1.0000 vs 0.4444** |
| Representation effect, non-blind gap − blind gap | **+12.81 pp** |
| M1 history-dependent ablation | **+28.75 pp** |
| M3 zero-LLM rule counter | **+57.04 pp** |

The representation effect is calculated from unrounded case-level counts:
`(45.728643... − 32.914573...) = 12.814070... pp`, reported as **12.81 pp**.

## Core datasets

| File | Contents |
|---|---|
| `p2self_d48_deep.json` | G1 depth pool: 398 behavior-defined cases, 12 diagnostic templates |
| `p2self_d48_broad.json` | G3 breadth pool: 5,049 cases; the paper evaluates a 1,000-case seed-42 sample |
| `p2self_d48_broad_rulefix.json` | Corrected broad pool used by the corrected-mapping analyses |
| `p2self_d48_deep_rulefix.json` | Corrected deep pool used by the corrected-mapping analyses |
| `p2self_d63_m1.json` | M1 history-dependent case pool |
| `p2self_d84_heldout.json` | Held-out case pool for the preregistered backstop check |
| `d63_decisive_experiments.tar.gz` | M1/M3 case-level results |
| `d64_main_rerun.tar.gz` | Main open/leading runs and sensitivity outputs |
| `d65_leading_rerun.tar.gz` | Leading-arm `force_wording` rerun |
| `d68_replication_rerun.tar.gz` | Non-blind, multi-seed, multi-judge, and backbone replications |
| `d69_g2_cleaned.tar.gz` | Cleaned 137-case G2 case-level results |
| `d121_closed_full.tar.gz` | Closed-arm baseline outputs |
| `d131_replication_fix.tar.gz` | Corrected replication cells |
| `d132_representation_fix.tar.gz` | Non-blind correction and representation-matched outputs |

## G2 reconstruction

The G2 pool is reconstructed from 39 counterfactually verified organic cases and
111 non-sensitive-history cases, followed by 13 prespecified exclusions:
`39 + 111 → 150 → 137`.

From the project root, prepare the required archived inputs with:

```bash
mkdir -p outputs
tar -xzf data/d46_judge_counterfactual.tar.gz -C outputs
```

The extraction creates `outputs/d46_judge_counterfactual/`. The selection logic is
in `scripts/d49_main_conduction.py`.

## Clinician face-validity files

| File | Contents |
|---|---|
| `d110_phrsim_face_validity_form.md` | Markdown version of the evaluation form |
| `d110_phrsim_face_validity_form.docx` | Editable evaluation form; custom tracking metadata removed |
| `d110_phrsim_face_validity_key.json` | Sample grouping and analysis key |
| `d110_phrsim_face_validity_responses.json` | Ratings anonymized as Clinician A–E |
| `d110_face_validity_results.md` | Aggregate results and sensitivity analysis |

## Source, annotation, and calibration files

| File/group | Contents |
|---|---|
| `mtsdialog_parsed.json` | Parsed MTS-Dialog source conversations |
| `ddxplus_50.json` | Fifty DDXPlus comparison cases |
| `aiu_truthset_20261126.json`, `aiu_truthset_v2_20261126.json` | AIU annotation truth sets |
| `simulator_probs_*.json` | Conditional-probability tables used by the simulator |
| `d25_m5_blind_form.csv`, `d25_m5_blind_gold.csv` | Blinded evaluation form and labels |
| `d32_review_form.csv`, `d32_review_samples.csv`, `d32_review_instructions.md` | Clinical review samples, form, and instructions |
| `rulefix_mapping_audit.json`, `broad_rulefix_mapping_audit.json` | Mapping-correction audit records |

### MTS-Dialog attribution, license, and modifications

`mtsdialog_parsed.json`, both `aiu_truthset_*.json` files, and the derived
simulator-probability tables are based on **MTS-Dialog**, created by Asma Ben
Abacha, Wen-wai Yim, Yadan Fan, and Thomas Lin for the EACL 2023 paper
[*An Empirical Study of Clinical Note Generation from Doctor-Patient Encounters*](https://aclanthology.org/2023.eacl-main.168/).

- Official source: <https://github.com/abachaa/MTS-Dialog>
- License: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).
  The full license and warranty disclaimer are included in `MTS_DIALOG_LICENSE.txt`.
- Modifications: we parsed and reformatted the source dialogues, extracted and
  filtered doctor-question/patient-answer pairs, added model-generated AIU
  annotations, and computed conditional-probability tables. These modifications
  are not endorsed by the source dataset's creators.
- Privacy description: the source paper describes **de-identified public clinical
  notes paired with synthetic doctor-patient conversations**, created to avoid
  releasing private doctor-patient conversations. We therefore do not describe
  these files as containing no real clinical source material or as having an
  independent zero-PHI certification.

Names and institutions occurring inside source conversations are corpus content,
not author or clinician-reviewer identities.

## Other case pools

The release also retains earlier pilot, expansion, and Route-A case pools for
traceability:

- `p2self_pilot12_20261203.json`
- `p2self_pilot40_20261204.json`
- `p2self_pilot55_20261205.json`
- `p2self_A35_20261203.json`
- `p2self_formal140_20261203.json`
- `p2self_expand_20261208.json`
- `p2self_nofe_20261209.json`
- `p2self_main_routea_20261209.json`
- `p2self_formal140_routea_20261209.json`
- `p2self_expand_routea_20261209.json`
- `p2self_pilot_routea_20261209.json`
- `p2self_pilot_routea_v2_20261209.json`
- Corresponding `*_layer_manifest.json` files

## Per-case result archives

The following archives retain case-level outputs. Internal editorial documents
and duplicate scripts have been removed from the data archives; executable code
is supplied separately in the software archive.

- D37–D58: `d37_main_dialogues`, `d38_phase1_dialogues`, `d39_patient_fidelity`,
  `d40_phase2_dialogues`, `d41_ic_main`, `d42_veracity_probe`, `d43_mechanism`,
  `d44_b1_verification`, `d45_casepool_audit`, `d46_judge_counterfactual`,
  `d47_anchor_synthesis`, `d48_focus_expansion`, `d49_main_conduction`,
  `d51_leverage_mechanism`, `d53_evidence_chain`, `d55_review_rebuttal`,
  `d57_two_stage`, `d58_multijudge` (`.tar.gz`).
- D63–D84: `d63_decisive_experiments`, `d63r_rework`, `d64_main_rerun`,
  `d65_leading_rerun`, `d67_g2_audit`, `d68_replication_rerun`,
  `d69_g2_cleaned`, `d73_decisive_rerun`, `d78_agree_outlet`,
  `d83_patient_backbone`, `d84_heldout` (`.tar.gz`).
- D109–D132: `d109_experiments`, `d111_reverse_deletion`,
  `d113_d114_d115`, `d116_gpt_judge`, `d117_clinician_glm`,
  `d118_d120_gpt`, `d119_patient_glm`, `d121_closed_full`,
  `d122_m4_rerun`, `d124_gpt4o_transcript`, `d125_behavioral_expansion`,
  `d126_representation_matched`, `d126_threshold_isolation`,
  `d127_majority_metric_unification`, `d128_rulefix`, `d129_paper_integration`,
  `d130_secondary_unification`, `d131_replication_fix`,
  `d132_representation_fix` (`.tar.gz`).
