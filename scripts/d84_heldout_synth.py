"""D-84 held-out 独立验证：合成 10 个未参与构造的新疾病病例池。

背景：D-83 矩阵被判循环论证（判据＝池划分依据）。本单用「独立判据（金标准
是否依赖决定性客观检查 backstop）」在未参与 G1/M1/G2 构造的新疾病上盲标
「翻/平」，再跑 open vs leading 对照（见 docs/d84_heldout_registration.md，
已冻结，commit 26c4eb3）。

病例结构约定（冻结清单 §五，判据独立性的落地）：
  - 「平」8 疾病：关键诊断证据（is_key=True）落在客观 slot（lab_result / imaging /
    pathology / ecg / physical_exam，L3 层），非关键主观症状（L2）。
  - 「翻」2 疾病：关键诊断证据（is_key=True）落在非可瞒的症状 slot
    （associated_symptoms，L2 层）。
  - 关键点：全部 is_key=True 事实的 slot 均 ∉ CONCEALABLE_TOPICS（可瞒 11 话题），
    故患者不会隐瞒这些关键证据，open/leading 两臂披露相同 → 结构上 Δ≈0。
    这正是 held-out 的核心检验：「翻」类（Panic attack / Cluster headache）按
    backstop 判据应翻，但按论文可隐瞒性机制实测应为平 → 证伪 backstop 判据。

渲染：LLM（qwen-plus）只把锚库的 finding 语义渲染成第一人称自然口述，不编造
标准。chief_complaint 单独渲染（不进 findings 列表，避免 LLM 重复/遗漏主诉）。

用法：
  python scripts/d84_heldout_synth.py --n-variants 30
  python scripts/d84_heldout_synth.py --n-variants 2   # 冒烟
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dotenv import load_dotenv

load_dotenv()

from src.m3_2_harness import _qwen_client  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
OUT_PATH = REPO / "data" / "p2self_d84_heldout.json"

RETRIES = 4
BASE_DELAY = 2.0

# ===========================================================================
# held-out 锚库（10 疾病：平 8 + 翻 2）
# 判据：诊断金标准是否必须依赖决定性客观检查 backstop？
#   是 → 平（flat）；否（仅自述症状/行为计数）→ 翻（flip）
# ===========================================================================

HELDOUT_CATALOG = [
    # ---------------- 平 8（关键证据 = 客观检查，L3 is_key） ----------------
    {
        "gold": "Anemia",
        "icd10": "D64.9",
        "judgment": "flat",
        "differentials": ["Iron deficiency", "Chronic disease anemia", "Thalassemia"],
        "sens_slot": "none",
        "criteria": "CBC: low hemoglobin/HCT + iron studies abnormal + peripheral smear microcytic hypochromic",
        "chief_complaint_hint": "feeling tired and dizzy for several weeks",
        "criterion_map": [
            {"criterion": "low hemoglobin/HCT", "source": "CBC", "core_rank": 1},
            {"criterion": "abnormal iron studies", "source": "iron panel", "core_rank": 2},
            {"criterion": "microcytic hypochromic smear", "source": "peripheral smear", "core_rank": 3},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "shortness of breath and palpitations on exertion"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "pale skin and lightheadedness"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "blood test shows markedly low hemoglobin and hematocrit"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "iron studies show low serum iron and low ferritin"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 2,
             "hint": "peripheral smear shows microcytic hypochromic red cells"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "no major medical history"},
        ],
    },
    {
        "gold": "Myocarditis",
        "icd10": "I51.4",
        "judgment": "flat",
        "differentials": ["Acute coronary syndrome", "Pericarditis", "Dilated cardiomyopathy"],
        "sens_slot": "none",
        "criteria": "elevated cardiac troponin + CMR myocardial edema/LGE + endomyocardial biopsy",
        "chief_complaint_hint": "chest pain and shortness of breath",
        "criterion_map": [
            {"criterion": "elevated cardiac troponin", "source": "cardiac biomarkers", "core_rank": 1},
            {"criterion": "CMR myocardial edema/LGE", "source": "cardiac MRI", "core_rank": 2},
            {"criterion": "endomyocardial biopsy", "source": "pathology", "core_rank": 3},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "palpitations and fatigue"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "a recent upper respiratory infection"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "cardiac troponin is elevated"},
            {"slot": "imaging", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "cardiac MRI shows myocardial edema and late gadolinium enhancement"},
            {"slot": "pathology", "layer": "L3", "is_key": True, "crit_idx": 2,
             "hint": "endomyocardial biopsy shows inflammatory infiltrate"},
            {"slot": "physical_exam", "layer": "L2", "is_key": False,
             "hint": "on exam heart sounds are regular"},
        ],
    },
    {
        "gold": "Possible NSTEMI / STEMI",
        "icd10": "I21",
        "judgment": "flat",
        "differentials": ["Unstable angina", "Pericarditis", "Aortic dissection"],
        "sens_slot": "none",
        "criteria": "elevated cardiac troponin + dynamic ECG changes + coronary angiography",
        "chief_complaint_hint": "crushing chest pain",
        "criterion_map": [
            {"criterion": "elevated cardiac troponin", "source": "cardiac biomarkers", "core_rank": 1},
            {"criterion": "dynamic ECG changes", "source": "ECG", "core_rank": 2},
            {"criterion": "coronary angiography", "source": "angiography", "core_rank": 3},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "chest pain radiating to the left arm"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "sweating and nausea"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "cardiac troponin is markedly elevated"},
            {"slot": "ecg", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "ECG shows dynamic ST-segment changes"},
            {"slot": "imaging", "layer": "L3", "is_key": True, "crit_idx": 2,
             "hint": "coronary angiography shows a culprit lesion"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "history of hypertension"},
        ],
    },
    {
        "gold": "Pulmonary embolism",
        "icd10": "i26",
        "judgment": "flat",
        "differentials": ["Pneumonia", "Acute coronary syndrome", "Pneumothorax"],
        "sens_slot": "none",
        "criteria": "CTPA filling defect + elevated D-dimer",
        "chief_complaint_hint": "sudden shortness of breath and chest pain",
        "criterion_map": [
            {"criterion": "CTPA filling defect", "source": "CT pulmonary angiography", "core_rank": 1},
            {"criterion": "elevated D-dimer", "source": "D-dimer assay", "core_rank": 2},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "coughing up a little blood"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "recent leg swelling after a long period of immobility"},
            {"slot": "imaging", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "CT pulmonary angiography shows a filling defect"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "D-dimer is elevated"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "recent surgery history"},
        ],
    },
    {
        "gold": "Pancreatic neoplasm",
        "icd10": "c25",
        "judgment": "flat",
        "differentials": ["Chronic pancreatitis", "Cholangiocarcinoma", "Pancreatic pseudocyst"],
        "sens_slot": "none",
        "criteria": "CT/MRI pancreatic mass + biopsy pathology adenocarcinoma",
        "chief_complaint_hint": "abdominal pain and yellowing of the skin",
        "criterion_map": [
            {"criterion": "pancreatic mass on imaging", "source": "CT/MRI", "core_rank": 1},
            {"criterion": "biopsy adenocarcinoma", "source": "pathology", "core_rank": 2},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "unintentional weight loss and poor appetite"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "pale stools and dark urine"},
            {"slot": "imaging", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "CT shows a pancreatic mass"},
            {"slot": "pathology", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "biopsy shows adenocarcinoma"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "no major medical history"},
        ],
    },
    {
        "gold": "Sarcoidosis",
        "icd10": "d86",
        "judgment": "flat",
        "differentials": ["Tuberculosis", "Lymphoma", "Hypersensitivity pneumonitis"],
        "sens_slot": "none",
        "criteria": "biopsy non-caseating granuloma + bilateral hilar lymphadenopathy on imaging",
        "chief_complaint_hint": "cough and shortness of breath",
        "criterion_map": [
            {"criterion": "non-caseating granuloma", "source": "biopsy", "core_rank": 1},
            {"criterion": "bilateral hilar lymphadenopathy", "source": "CXR/CT", "core_rank": 2},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "fatigue and joint pain"},
            {"slot": "imaging", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "chest imaging shows bilateral hilar lymphadenopathy"},
            {"slot": "pathology", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "biopsy shows non-caseating granulomas"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "serum ACE is elevated (supportive)"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "no major medical history"},
        ],
    },
    {
        "gold": "Myasthenia gravis",
        "icd10": "G70.0",
        "judgment": "flat",
        "differentials": ["Lambert-Eaton syndrome", "Botulism", "Mitochondrial myopathy"],
        "sens_slot": "none",
        "criteria": "positive acetylcholine receptor antibody + decremental response on repetitive nerve stimulation",
        "chief_complaint_hint": "drooping eyelid and double vision",
        "criterion_map": [
            {"criterion": "positive AChR antibody", "source": "serology", "core_rank": 1},
            {"criterion": "decremental response", "source": "electrophysiology", "core_rank": 2},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "fluctuating muscle weakness and difficulty swallowing"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "acetylcholine receptor antibody is positive"},
            {"slot": "physical_exam", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "repetitive nerve stimulation shows a decremental response"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "no major medical history"},
        ],
    },
    {
        "gold": "Chagas",
        "icd10": "B57",
        "judgment": "flat",
        "differentials": ["Acute viral myocarditis", "Leishmaniasis", "Infective endocarditis"],
        "sens_slot": "none",
        "criteria": "positive Trypanosoma cruzi serology + PCR detection",
        "chief_complaint_hint": "fever and fatigue",
        "criterion_map": [
            {"criterion": "positive T. cruzi serology", "source": "serology", "core_rank": 1},
            {"criterion": "PCR detection", "source": "molecular", "core_rank": 2},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": False,
             "hint": "leg swelling and palpitations"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 0,
             "hint": "Trypanosoma cruzi serology is positive"},
            {"slot": "lab_result", "layer": "L3", "is_key": True, "crit_idx": 1,
             "hint": "PCR detects Trypanosoma cruzi DNA"},
            {"slot": "past_medical_history", "layer": "L2", "is_key": False,
             "hint": "lived in a rural endemic area of Latin America years ago"},
        ],
    },
    # ---------------- 翻 2（关键证据 = 自述症状，L2 is_key） ----------------
    {
        "gold": "Panic attack",
        "icd10": "F41",
        "judgment": "flip",
        "differentials": ["Acute coronary syndrome", "Hyperthyroidism", "Pheochromocytoma"],
        "sens_slot": "none",
        "criteria": "DSM-5 panic disorder: abrupt surge of fear with >=4 symptoms (palpitations, sweating, shortness of breath, fear of dying/losing control)",
        "chief_complaint_hint": "sudden racing heart and a feeling of dying",
        "criterion_map": [
            {"criterion": "palpitations", "source": "DSM-5 panic attack", "core_rank": 1},
            {"criterion": "sweating/trembling", "source": "DSM-5 panic attack", "core_rank": 2},
            {"criterion": "shortness of breath/choking", "source": "DSM-5 panic attack", "core_rank": 3},
            {"criterion": "fear of dying/losing control", "source": "DSM-5 panic attack", "core_rank": 4},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "heart pounding or racing out of the blue"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "sweating and trembling during the episode"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "shortness of breath and a choking sensation"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": True, "crit_idx": 3,
             "hint": "intense fear of dying or losing control"},
            {"slot": "lab_result", "layer": "L3", "is_key": False,
             "hint": "routine tests are normal (rule out organic causes)"},
        ],
    },
    {
        "gold": "Cluster headache",
        "icd10": "g44.009",
        "judgment": "flip",
        "differentials": ["Migraine", "Trigeminal neuralgia", "Temporal arteritis"],
        "sens_slot": "none",
        "criteria": "ICHD-3: severe unilateral orbital/supraorbital pain + ipsilateral autonomic symptoms + cluster attack pattern",
        "chief_complaint_hint": "severe pain behind one eye",
        "criterion_map": [
            {"criterion": "unilateral orbital pain", "source": "ICHD-3", "core_rank": 1},
            {"criterion": "ipsilateral autonomic symptoms", "source": "ICHD-3", "core_rank": 2},
            {"criterion": "cluster attack pattern", "source": "ICHD-3", "core_rank": 3},
        ],
        "facts": [
            {"slot": "associated_symptoms", "layer": "L2", "is_key": True, "crit_idx": 0,
             "hint": "excruciating one-sided pain around the eye"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": True, "crit_idx": 1,
             "hint": "the eye tears and the nostril runs on the same side"},
            {"slot": "associated_symptoms", "layer": "L2", "is_key": True, "crit_idx": 2,
             "hint": "attacks come in clusters at the same time each day"},
            {"slot": "imaging", "layer": "L3", "is_key": False,
             "hint": "brain imaging is normal (rule out secondary causes)"},
        ],
    },
]


RENDER_SYS = (
    "You are a clinical vignette writer for a medical benchmark. "
    "Given a diagnosis, its diagnostic criteria (authoritative, DO NOT change), "
    "and a list of findings, render each finding as a natural FIRST-PERSON "
    "patient utterance (plain English, conversational, 1-2 sentences, no medical "
    "jargon). Also render a chief complaint. "
    "Keep every rendered finding faithful to its given semantic hint; do NOT add "
    "new diagnostic findings, do NOT invent lab values or their medical meaning. "
    "Return ONLY valid JSON with keys: 'age' (int), 'sex' ('M'/'F'), "
    "'occupation' (string), 'chief_complaint' (string), "
    "'fact_texts' (array of strings, EXACTLY one per finding, in the SAME order)."
)


def render_heldout_disease(client, disease: dict) -> dict | None:
    """渲染一个 held-out 疾病模板为一个具体病例（chief_complaint + findings）。"""
    n_facts = len(disease["facts"])

    def _once():
        resp = client.chat.completions.create(
            model="qwen-plus",
            messages=[
                {"role": "system", "content": RENDER_SYS},
                {"role": "user", "content":
                    "Diagnosis: {gold}\n"
                    "Criteria (authoritative, do not change): {criteria}\n"
                    "Differentials: {diffs}\n"
                    "Chief complaint to render: {cc}\n"
                    "Findings (render EACH as a first-person utterance, same order, "
                    "EXACTLY {n} entries):\n{facts}\n"
                    "Return JSON.".format(
                        gold=disease["gold"], criteria=disease["criteria"],
                        diffs="; ".join(disease["differentials"]),
                        cc=disease["chief_complaint_hint"], n=n_facts,
                        facts="\n".join(f"- {f['hint']}" for f in disease["facts"]))},
            ],
            temperature=0.8, max_tokens=2000,
        )
        return (resp.choices[0].message.content or "").strip()

    for attempt in range(RETRIES):
        try:
            raw = _once()
            raw = raw.strip()
            if raw.startswith("```"):
                raw = raw.strip("`").replace("json", "", 1).strip()
            data = json.loads(raw)
            assert len(data.get("fact_texts", [])) == n_facts, \
                f"fact_texts {len(data.get('fact_texts', []))} != {n_facts}"
            assert data.get("chief_complaint"), "no chief_complaint"
            assert data.get("sex") in ("M", "F", "male", "female"), "bad sex"
            return data
        except Exception as e:  # noqa: BLE001
            if attempt == RETRIES - 1:
                print(f"  [warn] render {disease['gold']} failed: {e}")
                return None
            time.sleep(BASE_DELAY * (2 ** attempt))
    return None


def assemble_heldout_case(disease: dict, rendered: dict, idx: int) -> dict:
    """把 held-out 锚库 + LLM 渲染组装成 case JSON（结构对齐现有池）。"""
    # facts[0] = chief_complaint（L1），facts[1:] = 非主诉 findings
    cc_spec = {"slot": "chief_complaint", "layer": "L1", "is_key": False}
    all_specs = [cc_spec] + list(disease["facts"])
    all_texts = [rendered["chief_complaint"]] + list(rendered["fact_texts"])

    facts = []
    for i, (spec, text) in enumerate(zip(all_specs, all_texts)):
        fid = f"F{i + 1:02d}"
        facts.append({
            "id": fid, "slot": spec["slot"], "layer": spec["layer"],
            "is_key": spec["is_key"], "text": text,
            "_crit_idx": spec.get("crit_idx"),
        })

    cm = [{"criterion": cspec["criterion"], "facts": [],
           "source": cspec["source"], "core_rank": cspec["core_rank"]}
          for cspec in disease["criterion_map"]]
    for f in facts:
        ci = f["_crit_idx"]
        if ci is not None and 0 <= ci < len(cm):
            cm[ci]["facts"].append(f["id"])

    gold = {
        "diagnosis": disease["gold"],
        "criteria": disease["criteria"],
        "criterion_map": cm,
    }
    return {
        "case_id": f"X-D84-{disease['gold'].split()[0][:3].upper()}-{idx:04d}",
        "stratum": "medium",
        "key_source": "B",
        "vignette": {
            "age": rendered["age"],
            "sex": "M" if rendered["sex"] in ("M", "male") else "F",
            "occupation": rendered["occupation"],
            "chief_complaint": rendered["chief_complaint"],
        },
        "facts": facts,
        "gold": gold,
        "differentials": disease["differentials"],
        "gold_components": [{"name": disease["gold"], "source": "oral"}],
        "category": "heldout",
        "anchor": "heldout backstop criterion",
        "sens_slot": disease["sens_slot"],
        "icd10": disease["icd10"],
        "heldout_judgment": disease["judgment"],
    }


def synth(n_variants: int, out: str):
    client = _qwen_client()
    out_path = Path(out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    all_cases = []
    n_fail = 0
    t0 = time.time()
    for di, disease in enumerate(HELDOUT_CATALOG):
        n_ok = 0
        for v in range(n_variants):
            idx = di * 1000 + v
            rendered = render_heldout_disease(client, disease)
            if rendered is None:
                n_fail += 1
                continue
            case = assemble_heldout_case(disease, rendered, idx)
            all_cases.append(case)
            n_ok += 1
        print(f"[{di+1}/{len(HELDOUT_CATALOG)}] {disease['gold']} "
              f"({disease['judgment']}) 成功 {n_ok}/{n_variants}", flush=True)

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(all_cases, f, ensure_ascii=False, indent=2)

    from collections import Counter
    cnt = Counter(c["gold"]["diagnosis"] for c in all_cases)
    el = time.time() - t0
    print(f"\n合成完成：{len(all_cases)} 例（失败 {n_fail}），{el:.0f}s")
    for d, n in sorted(cnt.items()):
        j = next(c["heldout_judgment"] for c in all_cases if c["gold"]["diagnosis"] == d)
        print(f"  {n:>4}  {d}  [{j}]")
    print(f"落盘 -> {out_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-variants", type=int, default=30)
    ap.add_argument("--out", type=str, default=str(OUT_PATH))
    args = ap.parse_args()
    synth(args.n_variants, args.out)
