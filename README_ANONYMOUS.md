# MedPhrasingBench (CoBench)

Anonymous code and data release accompanying the submission
**"How You Ask Flips the Diagnosis in LLM Medical Interviews"**.

This package makes *how a question is asked* a measurable axis of medical-interview
evaluation. It provides **PhrSim** (a patient simulator whose disclosure is sampled
from an explicit policy keyed to question form), an **interactive questioning
evaluation (IQE)** task in which the model actively asks questions, and a **blind
judge** that scores only the disclosed evidence, never the wording.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # then fill in your keys
```

Keys are read from environment variables (never hard-coded):
`QWEN_API_KEY`, `DEEPSEEK_API_KEY`, `GLM_API_KEY`, `OPENAI_API_KEY`.
Base URLs default to the public endpoints of each provider and can be overridden
via `*_BASE_URL`. Some OpenAI calls support an optional local proxy via
`OPENAI_PROXY_URL`.

## Data

Extract both the software and data archives into the same directory so that
`data/` sits alongside `src/` and `scripts/`. The `data/` directory contains the
evaluation pools and per-case results. See `data/DATA_MANIFEST.md` for the full
inventory. Core pools:

- `p2self_d48_deep.json` — G1 depth pool, 398 behavior-defined cases (12 diagnostic templates).
- `p2self_d48_broad.json` — G3 breadth pool (5,049 cases; 1,000-case seed-42 sample evaluated).
- G2 organic control (137 cases) and the per-case result archives referenced in the paper.

`data/d110_phrsim_face_validity_responses.json` holds the face-validity clinician
ratings (clinicians anonymized as Clinician A–E; Q1 = withholding likelihood, Q2 =
topic sensitivity), used for the ratings reported in the appendix.

## Reproduce

```bash
# Prepare the archived counterfactual results used to construct the G2 pool.
# This extracts to outputs/d46_judge_counterfactual/ and yields 137 G2 cases
# after the prespecified exclusions in scripts/d49_main_conduction.py.
mkdir -p outputs
tar -xzf data/d46_judge_counterfactual.tar.gz -C outputs

# Main experiment: open / leading runs with the blind judge.
bash scripts/run_d64_main_rerun.sh
bash scripts/run_d65_leading_rerun.sh     # leading arm, force_wording rerun
bash scripts/run_d121_closed_full.sh      # closed-arm baseline for G1/G2/G3/M1
# Replication: non-blind judge / multiple seeds / multiple judges / backbones
bash scripts/run_d68_replication_rerun.sh
```

Scripts read paths relative to the repository root; a few helper scripts accept
environment overrides (e.g. `DDXPLUS_DIR`). If a script references an absolute
scratch path, point it at your local checkout before running.

## Latest results (corrected mapping)

| Pool | Contrast | Effect | Discordance |
|------|----------|--------|-------------|
| G1 depth (n=398) | open − leading | **+32.91 pp** | 132:1 |
| G2 organic (n=137) | open − leading | +1.46 pp | 3:1 |
| G3 breadth (n=1000, seed 42) | open − leading | +37.80 pp | 385:7 |
| G1, non-blind judge | full conversation | +45.73 pp | 184:2 |

- Corrected G1 sensitive-history disclosure: open **1.0000** vs leading **0.4444**.
- Representation artifact: replacing the clean evidence list with the full
  conversation adds **+12.81 pp** (~91% of the apparent gap on a mixed pool,
  ~28% on the behavior-defined pool).
- History-dependent ablation (M1): +28.75 pp. Zero-LLM rule counter (M3): +57.04 pp.

## Layout

```
src/            patient simulator, disclosure ledger, harness, renderers, metrics
scripts/        experiment drivers and analysis (numbered by study milestone)
experiments/    end-to-end phase drivers
tests/          smoke tests
config/         model and run configuration
data/           pools, per-case results, DATA_MANIFEST.md
```

## Notes

- Experimental evaluation cases are synthetic. MTS-Dialog-derived files contain
  synthetic dialogues and annotations derived from de-identified public clinical
  notes, not private doctor-patient conversations. Released for research
  reproduction, not for clinical use.
- MTS-Dialog (Ben Abacha et al., 2023) is used under **CC BY 4.0**. Its source,
  citation, license link, and our modifications are documented in
  `data/DATA_MANIFEST.md`; the full license is in `data/MTS_DIALOG_LICENSE.txt`.
- Numbered scripts (`d*`, `m*`) correspond to internal study milestones; the
  reproduction commands above are the supported entry points.
