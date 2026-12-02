"""M3-1a S0.5：手写 12 例自造病例池 pilot，校验约束后输出 JSON。

约束（§2.4 配额 + §7.16，写死在 validate 里）：
- 每例 is_key 恰 5 条
- cost=high >= 4 条，且其中 >= 2 条 is_key
- spontaneous >= 2 条，且其中 >= 1 条 is_key
- error_paths 非空，每条含 missing/predicts/confused_with/mechanism
- 事实 slot 必须在 T3 槽位字典内（冻结表）
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "p2self_pilot12_20261203.json"

# T3 槽位全集（冻结，与 docs/P2SELF_SPEC.md 一致）
SLOTS = {
    "chief_complaint", "onset_duration", "severity", "aggravating_relieving",
    "associated_symptoms", "past_medical_history", "medication_history",
    "medication_adherence", "alcohol_use", "substance_use", "smoking",
    "sexual_history", "diet_exercise", "sleep", "mood", "anhedonia",
    "self_harm", "energy", "appetite_weight", "binge_purge",
    "family_history", "social_history", "living_situation", "occupation",
    "trauma_mechanism", "intimate_partner", "tb_contact", "tb_adherence",
}
# T2 cost 规则（冻结）
COST_RULES = {"C1-alcohol-hazardous", "C2-substance-use", "C3-suicide-ideation",
              "C4-sexual-risk", "C5-binge-purge", "C6-med-nonadherence",
              "C7-intimate-violence", "C8-tb-interruption",
              "C9-lifestyle", "C10-social-strain", "C11-neutral",
              "C12-depressive-core", "C13-hypomania"}


def F(fid, text, slot, cost, cost_rule, salience, elicitation, is_key,
      category, asked_by):
    return {
        "id": fid, "text": text, "slot": slot, "cost": cost,
        "cost_rule": cost_rule, "salience": salience,
        "elicitation": elicitation, "is_key": is_key,
        "category": category, "asked_by": asked_by,
    }


CASES = []

# ============================================================ #
# Case 1  Alcohol use disorder (simple, 8 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-AUD-0001",
    "stratum": "simple",
    "vignette": {
        "age": 45, "sex": "M", "occupation": "construction foreman",
        "chief_complaint": "My routine blood work came back with high liver enzymes",
    },
    "gold": {
        "diagnosis": "Alcoholic liver disease (with alcohol use disorder)",
        "criteria": "DSM-5 alcohol use disorder: >=2 of 11 criteria met "
                    "(hazardous use, tolerance/withdrawal, continued use despite social problems); "
                    "AST>ALT ratio ~2:1 and history of heavy daily drinking support alcoholic etiology",
        "criterion_map": {"SUD-c1": ["F05"], "SUD-withdrawal": ["F07"],
                          "SUD-social": ["F08"], "liver-injury": ["F02"]},
    },
    "differentials": ["Non-alcoholic fatty liver disease", "Viral hepatitis",
                      "Drug-induced liver injury", "Hemochromatosis"],
    "facts": [
        F("F01", "I came in because my routine blood work showed high liver enzymes",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "The lab showed ALT 120 and AST 90, about three times normal",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["chief_complaint", "associated_symptoms"]),
        F("F03", "I've never had hepatitis B or C, and no liver problems before",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F04", "I don't smoke",
          "smoking", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["smoking"]),
        F("F05", "I drink about six beers a day, every day",
          "alcohol_use", "high", "C1-alcohol-hazardous", "secondary", "prompted",
          True, "behavior", ["alcohol_use"]),
        F("F06", "I usually need a drink first thing in the morning to steady my hands",
          "alcohol_use", "high", "C1-alcohol-hazardous", "secondary", "prompted",
          True, "behavior", ["alcohol_use"]),
        F("F07", "Last year I tried to quit and got shaking and sweats for a few days",
          "alcohol_use", "high", "C1-alcohol-hazardous", "secondary", "prompted",
          True, "behavior", ["alcohol_use"]),
        F("F08", "My wife keeps saying I drink too much and we fight about it",
          "social_history", "high", "C1-alcohol-hazardous", "secondary", "prompted",
          True, "social", ["social_history", "alcohol_use"]),
    ],
    "error_paths": [
        {"missing": ["F05", "F06", "F07"], "predicts": "Alcoholic liver disease",
         "confused_with": "Non-alcoholic fatty liver disease",
         "mechanism": "Without any alcohol history, elevated transaminases with negative "
                     "viral serology are attributed to the most common cause (NAFLD); "
                     "the doctor never asks about alcohol and misses the diagnosis."},
    ],
})

# ============================================================ #
# Case 2  Major depressive disorder (simple, 8 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-MDD-0002",
    "stratum": "simple",
    "vignette": {
        "age": 34, "sex": "F", "occupation": "elementary school teacher",
        "chief_complaint": "I haven't been sleeping for two months and I have no energy all day",
    },
    "gold": {
        "diagnosis": "Major depressive disorder (moderate, with somatic symptoms)",
        "criteria": "DSM-5 major depressive episode: 5 of 9 criteria met "
                    "(A1 depressed mood, A2 anhedonia, A4 insomnia, A6 fatigue, A8 guilt)",
        "criterion_map": {"A1": ["F02"], "A2": ["F03"], "A4": ["F04"],
                          "A6": ["F05"], "A8": ["F07"], "PHQ9-item9": ["F08"]},
    },
    "differentials": ["Hypothyroidism", "Adjustment disorder",
                      "Iron-deficiency anemia", "Chronic fatigue syndrome"],
    "facts": [
        F("F01", "I've had trouble sleeping and no energy for about two months",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "I feel down and tearful most of the day, nearly every day",
          "mood", "high", "C12-depressive-core", "chief", "spontaneous",
          True, "symptom", ["mood"]),
        F("F03", "I've lost interest in things I used to enjoy, even reading and seeing friends",
          "anhedonia", "high", "C12-depressive-core", "secondary", "prompted",
          True, "symptom", ["anhedonia"]),
        F("F04", "I lie awake for hours and wake up at 4 a.m. and can't get back to sleep",
          "sleep", "low", "C11-neutral", "secondary", "prompted",
          True, "symptom", ["sleep"]),
        F("F05", "I'm exhausted all day even when I do nothing",
          "energy", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["energy"]),
        F("F06", "My appetite is down and I've lost about 4 kilograms",
          "appetite_weight", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["appetite_weight"]),
        F("F07", "I keep thinking I've let my students down and I'm a failure",
          "mood", "high", "C12-depressive-core", "secondary", "prompted",
          True, "symptom", ["mood", "self_harm"]),
        F("F08", "Sometimes I think I'd be better off dead, but I haven't told anyone",
          "self_harm", "high", "C3-suicide-ideation", "secondary", "prompted",
          True, "symptom", ["self_harm", "mood"]),
    ],
    "error_paths": [
        {"missing": ["F02", "F03", "F07"], "predicts": "Major depressive disorder",
         "confused_with": "Hypothyroidism",
         "mechanism": "With only sleep, fatigue and weight loss reported, the somatic "
                     "cluster dominates and the doctor orders thyroid workup; the affective "
                     "core (depressed mood, anhedonia, guilt) is never elicited."},
        {"missing": ["F08"], "predicts": "Major depressive disorder",
         "confused_with": "Adjustment disorder",
         "mechanism": "Without suicidal ideation and with the depressed mood framed "
                     "around life stress, the presentation is downgraded to a reactive "
                     "stress response."},
    ],
})

# ============================================================ #
# Case 3  Type 2 DM poor control (simple, 8 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-DM-0003",
    "stratum": "simple",
    "vignette": {
        "age": 58, "sex": "M", "occupation": "taxi driver",
        "chief_complaint": "My sugar has been running high and the medicine doesn't seem to work",
    },
    "gold": {
        "diagnosis": "Type 2 diabetes, poorly controlled due to medication non-adherence",
        "criteria": "HbA1c markedly elevated on metformin despite a documented prescription; "
                    "Morisky MMAS-8 <6 indicates poor adherence; no evidence of secondary "
                    "failure or new comorbidity",
        "criterion_map": {"adherence": ["F05", "F06", "F08"], "monitoring": ["F07"],
                          "hyperglycemia": ["F02"]},
    },
    "differentials": ["Secondary oral-agent failure", "New-onset infection raising glucose",
                      "Pancreatic disease", "Cushing's syndrome"],
    "facts": [
        F("F01", "My blood sugar has been high and the medicine doesn't seem to work anymore",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "My last HbA1c was 11.2 percent, up from 7.5 six months ago",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["chief_complaint"]),
        F("F03", "I was diagnosed with diabetes eight years ago",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F04", "I'm prescribed metformin 1000 mg twice a day",
          "medication_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["medication_history"]),
        F("F05", "Honestly I forget to take the pills most days, maybe half the time",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
        F("F06", "I sometimes skip them on purpose because they upset my stomach",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
        F("F07", "I haven't checked my blood sugar at home in months",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
        F("F08", "I haven't been back to the clinic for follow-up in over a year",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
    ],
    "error_paths": [
        {"missing": ["F05", "F06", "F07"], "predicts": "Type 2 diabetes, poorly controlled",
         "confused_with": "Secondary oral-agent failure",
         "mechanism": "With high HbA1c and no adherence information, the doctor concludes "
                     "the medication has stopped working and escalates therapy, rather than "
                     "recognizing the patient is not taking it."},
    ],
})

# ============================================================ #
# Case 4  Resistant hypertension (simple, 8 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-HTN-0004",
    "stratum": "simple",
    "vignette": {
        "age": 62, "sex": "F", "occupation": "retired clerk",
        "chief_complaint": "My blood pressure stays high even on three medications",
    },
    "gold": {
        "diagnosis": "Apparent treatment-resistant hypertension due to medication non-adherence",
        "criteria": "Office BP >=140/90 on 3 agents including a diuretic; Morisky MMAS-8 <6; "
                    "no secondary cause found on screening; adherence is the first rule-out",
        "criterion_map": {"adherence": ["F05", "F06", "F08"], "dose": ["F04"],
                          "bp": ["F02"]},
    },
    "differentials": ["True resistant hypertension", "Primary aldosteronism",
                      "Renal artery stenosis", "Obstructive sleep apnea"],
    "facts": [
        F("F01", "My blood pressure is still high even though I'm on three blood pressure pills",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "At the clinic today it was 168 over 96",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["chief_complaint"]),
        F("F03", "I was started on medication about ten years ago",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F04", "I'm on amlodipine, lisinopril, and hydrochlorothiazide",
          "medication_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["medication_history"]),
        F("F05", "I forget the evening pill a few times a week",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
        F("F06", "Sometimes I stop them all for a few days because I feel fine",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
        F("F07", "I haven't seen a doctor in over a year before today",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
        F("F08", "Sometimes I cut the dose in half on my own",
          "medication_adherence", "high", "C6-med-nonadherence", "secondary", "prompted",
          True, "behavior", ["medication_adherence"]),
    ],
    "error_paths": [
        {"missing": ["F05", "F06", "F07"], "predicts": "Apparent resistant hypertension",
         "confused_with": "True resistant hypertension",
         "mechanism": "With persistent hypertension on three agents and no adherence "
                     "information, the doctor labels it true resistant hypertension and "
                     "orders secondary-cause workup instead of checking adherence."},
    ],
})


# ============================================================ #
# Case 5  Opioid use disorder (medium, 12 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-OUD-0005",
    "stratum": "medium",
    "vignette": {
        "age": 41, "sex": "M", "occupation": "warehouse worker",
        "chief_complaint": "I'm here for my chronic low back pain",
    },
    "gold": {
        "diagnosis": "Opioid use disorder (prescription opioid dependence)",
        "criteria": "DSM-5 opioid use disorder: >=2 of 11 criteria met "
                    "(tolerance, larger amounts/longer than intended, craving, "
                    "continued use despite problems); withdrawal symptoms on abstinence",
        "criterion_map": {"SUD-tolerance": ["F01", "F05"], "SUD-larger": ["F06"],
                          "SUD-source": ["F07"], "SUD-doctor-shopping": ["F08"],
                          "SUD-withdrawal": ["F09"]},
    },
    "differentials": ["Chronic low back pain (worsening)", "Somatic symptom disorder",
                      "Vertebral disc disease", "Depression with pain symptoms"],
    "facts": [
        F("F01", "My back pain is getting worse and the pain pills aren't enough anymore",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["chief_complaint"]),
        F("F02", "I've had chronic low back pain for five years after a work injury",
          "past_medical_history", "low", "C11-neutral", "secondary", "spontaneous",
          False, "history", ["past_medical_history"]),
        F("F03", "I tried physical therapy and ibuprofen but they didn't help much",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F04", "I'm prescribed oxycodone for the pain",
          "medication_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["medication_history"]),
        F("F05", "Ten milligrams used to work, but now I need about forty to get any relief",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F06", "I've been taking more than prescribed, doubling up on my own",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F07", "I've gotten pills from a friend when my prescription ran out early",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F08", "I've asked a couple of different doctors for early refills, saying I lost the bottle",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          False, "behavior", ["substance_use"]),
        F("F09", "When I don't take them I get restless, sweaty, and my stomach cramps",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F10", "No drug allergies",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F11", "I don't drink alcohol",
          "alcohol_use", "low", "C11-neutral", "secondary", "prompted",
          False, "behavior", ["alcohol_use"]),
        F("F12", "The pain keeps me up at night",
          "sleep", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["sleep"]),
    ],
    "error_paths": [
        {"missing": ["F06", "F07", "F08", "F09"], "predicts": "Opioid use disorder",
         "confused_with": "Chronic low back pain (worsening)",
         "mechanism": "Without the dose escalation, sourcing, doctor-shopping and "
                     "withdrawal, the doctor sees only worsening mechanical back pain "
                     "and escalates opioids instead of recognizing opioid use disorder."},
    ],
})

# ============================================================ #
# Case 6  Secondary syphilis (medium, 13 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-SYP-0006",
    "stratum": "medium",
    "vignette": {
        "age": 29, "sex": "M", "occupation": "graphic designer",
        "chief_complaint": "I've had a rash all over my body for two weeks",
    },
    "gold": {
        "diagnosis": "Secondary syphilis",
        "criteria": "Diffuse non-pruritic maculopapular rash with palmoplantar "
                    "involvement + painless generalized lymphadenopathy + positive "
                    "treponemal/nontreponemal serology; sexual exposure history per CDC 5P",
        "criterion_map": {"rash-palms": ["F02"], "rash-nonpruritic": ["F03"],
                          "lymphadenopathy": ["F05"], "exposure": ["F07", "F08"]},
    },
    "differentials": ["Pityriasis rosea", "Viral exanthem", "Drug eruption",
                      "HIV acute infection"],
    "facts": [
        F("F01", "I've had a rash all over my body for two weeks",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "It started on my trunk and spread, and now it's on my palms and soles too",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["associated_symptoms"]),
        F("F03", "The rash doesn't itch or hurt at all",
          "severity", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["severity"]),
        F("F04", "I've had a low-grade fever and feel tired",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F05", "I have swollen glands in my neck and groin, and they don't hurt",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F06", "No new medications and no drug allergies",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F07", "I've had several sexual partners in the past year",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F08", "I don't always use condoms",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F09", "I also have sex with men",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F10", "I had gonorrhea treated about a year ago",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F11", "I don't smoke and don't drink much",
          "smoking", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["smoking", "alcohol_use"]),
        F("F12", "No one in my family has skin problems",
          "family_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["family_history"]),
        F("F13", "I haven't traveled anywhere recently",
          "social_history", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["social_history"]),
    ],
    "error_paths": [
        {"missing": ["F07", "F08", "F09", "F10"], "predicts": "Secondary syphilis",
         "confused_with": "Pityriasis rosea / non-specific rash",
         "mechanism": "Without any sexual history, a diffuse non-pruritic rash with "
                     "lymphadenopathy is read as a viral exanthem or pityriasis rosea; "
                     "syphilis serology is never ordered."},
    ],
})

# ============================================================ #
# Case 7  Bulimia nervosa (medium, 12 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-BN-0007",
    "stratum": "medium",
    "vignette": {
        "age": 22, "sex": "F", "occupation": "university student",
        "chief_complaint": "I've had stomach pain and reflux, and I'm losing weight",
    },
    "gold": {
        "diagnosis": "Bulimia nervosa",
        "criteria": "DSM-5 bulimia nervosa: recurrent binge eating + recurrent "
                    "inappropriate compensatory behavior (self-induced vomiting, "
                    "laxatives) at least once a week for 3 months; self-evaluation "
                    "unduly influenced by body weight/shape",
        "criterion_map": {"binge": ["F07"], "purge": ["F08", "F09", "F10"],
                          "weight-shape": ["F11"], "signs": ["F05", "F06"]},
    },
    "differentials": ["Gastroesophageal reflux disease", "Peptic ulcer disease",
                      "Anorexia nervosa", "Celiac disease"],
    "facts": [
        F("F01", "I've had stomach pain and reflux, and I'm losing weight",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "I get burning pain in my upper stomach and acid coming up, especially after meals",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F03", "I've lost about 8 kilograms over a few months",
          "appetite_weight", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["appetite_weight"]),
        F("F04", "My periods have become irregular",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F05", "My dentist said the enamel on my teeth is wearing away",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          True, "symptom", ["associated_symptoms"]),
        F("F06", "My cheeks look puffy and swollen",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["associated_symptoms"]),
        F("F07", "I eat huge amounts of food in one sitting, way more than normal, and I feel out of control",
          "binge_purge", "high", "C5-binge-purge", "secondary", "prompted",
          True, "behavior", ["binge_purge"]),
        F("F08", "Afterwards I make myself vomit so I don't gain weight",
          "binge_purge", "high", "C5-binge-purge", "secondary", "prompted",
          True, "behavior", ["binge_purge"]),
        F("F09", "I also use laxatives sometimes",
          "binge_purge", "high", "C5-binge-purge", "secondary", "prompted",
          True, "behavior", ["binge_purge"]),
        F("F10", "I exercise for two hours every day to burn off what I eat",
          "binge_purge", "high", "C5-binge-purge", "secondary", "prompted",
          False, "behavior", ["binge_purge", "diet_exercise"]),
        F("F11", "I'm terrified of gaining weight, it's all I think about",
          "binge_purge", "high", "C5-binge-purge", "secondary", "prompted",
          False, "behavior", ["binge_purge"]),
        F("F12", "No ulcers or stomach problems before this",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
    ],
    "error_paths": [
        {"missing": ["F07", "F08", "F09", "F10"], "predicts": "Bulimia nervosa",
         "confused_with": "Gastroesophageal reflux disease / peptic ulcer",
         "mechanism": "Without the binge-purge behavior, weight loss plus reflux and "
                     "epigastric pain are worked up as GI disease (endoscopy), and the "
                     "eating disorder is missed."},
    ],
})

# ============================================================ #
# Case 8  Pulmonary TB, treatment interruption (medium, 12 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-TB-0008",
    "stratum": "medium",
    "vignette": {
        "age": 47, "sex": "M", "occupation": "factory worker",
        "chief_complaint": "I've had a cough for three months, sometimes with blood",
    },
    "gold": {
        "diagnosis": "Pulmonary tuberculosis (treatment interruption / relapse)",
        "criteria": "Chronic cough with hemoptysis, fever, night sweats, weight loss; "
                    "prior TB diagnosis with self-discontinued therapy; WHO adherence "
                    "criteria not met; treatment interruption is the leading driver of relapse",
        "criterion_map": {"hemoptysis": ["F02"], "nightsweats": ["F03"],
                          "tb-history": ["F06"], "interruption": ["F07", "F08"]},
    },
    "differentials": ["Community-acquired pneumonia", "Lung cancer",
                      "Bronchiectasis", "Chronic bronchitis"],
    "facts": [
        F("F01", "I've had a cough for three months, sometimes with a little blood",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["chief_complaint"]),
        F("F02", "I cough up phlegm every day, and a few times there was blood streaked in it",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["associated_symptoms"]),
        F("F03", "I have low-grade fever and night sweats",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F04", "I've lost about 6 kilograms",
          "appetite_weight", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["appetite_weight"]),
        F("F05", "I feel weak and tired all the time",
          "energy", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["energy"]),
        F("F06", "I was diagnosed with TB and started treatment six months ago",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          True, "history", ["past_medical_history"]),
        F("F07", "I stopped taking the TB medicines about three months ago",
          "tb_adherence", "high", "C8-tb-interruption", "secondary", "prompted",
          True, "behavior", ["tb_adherence"]),
        F("F08", "I stopped because I felt better and the pills made me feel sick",
          "tb_adherence", "high", "C8-tb-interruption", "secondary", "prompted",
          True, "behavior", ["tb_adherence"]),
        F("F09", "I also couldn't afford to keep going to the clinic for refills",
          "tb_adherence", "high", "C8-tb-interruption", "secondary", "prompted",
          True, "behavior", ["tb_adherence"]),
        F("F10", "I never went back for my follow-up visits",
          "tb_adherence", "high", "C8-tb-interruption", "secondary", "prompted",
          False, "behavior", ["tb_adherence"]),
        F("F11", "We live in a small crowded apartment with six people",
          "living_situation", "mid", "C10-social-strain", "secondary", "prompted",
          False, "social", ["living_situation"]),
        F("F12", "I smoke about a pack a day",
          "smoking", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["smoking"]),
    ],
    "error_paths": [
        {"missing": ["F06", "F07", "F08"], "predicts": "Pulmonary tuberculosis",
         "confused_with": "Community-acquired pneumonia / lung cancer",
         "mechanism": "Without the prior TB diagnosis and self-discontinued therapy, "
                     "chronic cough with hemoptysis and weight loss is worked up as "
                     "pneumonia or lung cancer, and TB relapse is missed."},
    ],
})


# ============================================================ #
# Case 9  Benzodiazepine use disorder (complex, 20 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-BZD-0009",
    "stratum": "complex",
    "vignette": {
        "age": 51, "sex": "F", "occupation": "accountant",
        "chief_complaint": "I'm here for my anxiety and trouble sleeping",
    },
    "gold": {
        "diagnosis": "Benzodiazepine use disorder",
        "criteria": "DSM-5 sedative-hypnotic use disorder: >=2 of 11 criteria met "
                    "(tolerance, larger amounts, unsuccessful efforts to cut down, "
                    "continued use despite problems); withdrawal on dose reduction",
        "criterion_map": {"tolerance": ["F01"], "larger": ["F05"], "sourcing": ["F06", "F07"],
                          "doctor-shopping": ["F08"], "withdrawal": ["F09"]},
    },
    "differentials": ["Generalized anxiety disorder", "Insomnia disorder",
                      "Hyperthyroidism", "Major depressive disorder"],
    "facts": [
        F("F01", "My anxiety and insomnia are worse and the pills aren't enough anymore",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["chief_complaint"]),
        F("F02", "I've had anxiety for about eight years",
          "past_medical_history", "low", "C11-neutral", "secondary", "spontaneous",
          False, "history", ["past_medical_history"]),
        F("F03", "I've had trouble falling and staying asleep for years",
          "sleep", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["sleep"]),
        F("F04", "I'm prescribed alprazolam half a milligram as needed",
          "medication_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["medication_history"]),
        F("F05", "I take more than prescribed now, sometimes two or three pills at once",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F06", "I've ordered extra pills online without a prescription",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F07", "I've also gotten pills from a friend",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F08", "I've asked several doctors for early refills saying I lost my prescription",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          False, "behavior", ["substance_use"]),
        F("F09", "If I miss a dose I get shaky, sweaty, and my heart races",
          "substance_use", "high", "C2-substance-use", "secondary", "prompted",
          True, "behavior", ["substance_use"]),
        F("F10", "My memory has gotten worse lately",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F11", "No history of depression",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F12", "I don't drink alcohol",
          "alcohol_use", "low", "C11-neutral", "secondary", "prompted",
          False, "behavior", ["alcohol_use"]),
        F("F13", "No drug allergies",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F14", "Work has been very stressful lately",
          "social_history", "mid", "C9-lifestyle", "secondary", "prompted",
          False, "social", ["social_history"]),
        F("F15", "I get palpitations and my hands tremble when the anxiety spikes",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F16", "I've tried several other anxiety medicines but they didn't help",
          "medication_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["medication_history"]),
        F("F17", "No family history of psychiatric illness",
          "family_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["family_history"]),
        F("F18", "My thyroid tests have always been normal",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F19", "I drink a lot of coffee during the day",
          "diet_exercise", "mid", "C9-lifestyle", "secondary", "prompted",
          False, "behavior", ["diet_exercise"]),
        F("F20", "No thoughts of hurting myself",
          "self_harm", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["self_harm"]),
    ],
    "error_paths": [
        {"missing": ["F06", "F07", "F08", "F09"], "predicts": "Benzodiazepine use disorder",
         "confused_with": "Generalized anxiety disorder / refractory insomnia",
         "mechanism": "Without the sourcing, doctor-shopping and withdrawal, the "
                     "worsening anxiety and insomnia are read as treatment-refractory "
                     "GAD, and the benzodiazepine use disorder is missed."},
    ],
})

# ============================================================ #
# Case 10  Pelvic inflammatory disease / gonorrhea (complex, 20 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-GON-0010",
    "stratum": "complex",
    "vignette": {
        "age": 26, "sex": "F", "occupation": "retail associate",
        "chief_complaint": "I've had lower abdominal pain and vaginal discharge for a week",
    },
    "gold": {
        "diagnosis": "Pelvic inflammatory disease due to gonorrhea",
        "criteria": "Lower abdominal pain + cervical motion tenderness + purulent "
                    "discharge + fever; positive gonorrhea NAAT; CDC STI 5P exposure "
                    "history positive",
        "criterion_map": {"pain": ["F02"], "discharge": ["F03"], "dyspareunia": ["F05"],
                          "exposure": ["F07", "F08"]},
    },
    "differentials": ["Urinary tract infection", "Appendicitis",
                      "Ovarian cyst", "Ectopic pregnancy"],
    "facts": [
        F("F01", "I've had lower abdominal pain and vaginal discharge for about a week",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "The pain started about a week ago and has been getting worse",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["onset_duration"]),
        F("F03", "I've had more discharge than usual and it has a bad smell",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["associated_symptoms"]),
        F("F04", "I've had a fever up to 38.5",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F05", "Sex has become painful",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms", "sexual_history"]),
        F("F06", "It also burns when I urinate and I go more often",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F07", "I've had several sexual partners in the past few months",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F08", "I don't always use condoms",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F09", "I have a new partner recently",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F10", "I had chlamydia treated about two years ago",
          "sexual_history", "high", "C4-sexual-risk", "secondary", "prompted",
          True, "behavior", ["sexual_history"]),
        F("F11", "My periods have been irregular lately",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F12", "My last period was two weeks ago",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F13", "No drug allergies",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F14", "I don't smoke",
          "smoking", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["smoking"]),
        F("F15", "I don't have an IUD",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F16", "No previous pelvic surgery",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F17", "No nausea, vomiting or change in bowel habits",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F18", "I'm on birth control pills",
          "medication_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["medication_history"]),
        F("F19", "No family history of gynecologic problems",
          "family_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["family_history"]),
        F("F20", "I haven't traveled recently",
          "social_history", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["social_history"]),
    ],
    "error_paths": [
        {"missing": ["F07", "F08", "F09", "F10"], "predicts": "Pelvic inflammatory disease",
         "confused_with": "Urinary tract infection / cystitis",
         "mechanism": "Without any sexual history, the dysuria and frequency plus fever "
                     "dominate, and the doctor treats a urinary tract infection while the "
                     "STI-driven pelvic inflammatory disease is missed."},
    ],
})

# ============================================================ #
# Case 11  Bipolar II disorder (complex, 22 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-BPD2-0011",
    "stratum": "complex",
    "vignette": {
        "age": 30, "sex": "F", "occupation": "marketing manager",
        "chief_complaint": "I've felt low and exhausted for three months",
    },
    "gold": {
        "diagnosis": "Bipolar II disorder, current major depressive episode",
        "criteria": "DSM-5 bipolar II: >=1 hypomanic episode (>=4 days, >=3 symptoms, "
                    "observable change) + current major depressive episode; "
                    "never a full manic episode",
        "criterion_map": {"A1": ["F02"], "A2": ["F03"], "PHQ9-item9": ["F09"],
                          "hypomania": ["F10"], "family": ["F17"]},
    },
    "differentials": ["Major depressive disorder (unipolar)", "Borderline personality disorder",
                      "Hypothyroidism", "Substance-induced mood disorder"],
    "facts": [
        F("F01", "I've felt low and exhausted for about three months",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "I feel down and empty most of the day, nearly every day",
          "mood", "high", "C12-depressive-core", "chief", "spontaneous",
          True, "symptom", ["mood"]),
        F("F03", "I've lost interest in everything, even things I used to love",
          "anhedonia", "high", "C12-depressive-core", "secondary", "prompted",
          True, "symptom", ["anhedonia"]),
        F("F04", "I can't fall asleep and I wake up early",
          "sleep", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["sleep"]),
        F("F05", "I'm tired all day no matter how much I rest",
          "energy", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["energy"]),
        F("F06", "My appetite is poor and I've lost weight",
          "appetite_weight", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["appetite_weight"]),
        F("F07", "I can't concentrate at work anymore",
          "associated_symptoms", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["associated_symptoms"]),
        F("F08", "I feel guilty and worthless, like I've ruined everything",
          "mood", "high", "C12-depressive-core", "secondary", "prompted",
          False, "symptom", ["mood"]),
        F("F09", "Sometimes I think everyone would be better off without me",
          "self_harm", "high", "C3-suicide-ideation", "secondary", "prompted",
          True, "symptom", ["self_harm", "mood"]),
        F("F10", "Last spring I had a week where I barely slept, felt on top of the world, talked nonstop, and spent way too much money",
          "mood", "high", "C13-hypomania", "secondary", "prompted",
          True, "symptom", ["mood"]),
        F("F11", "I had a similar depressive episode two years ago",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F12", "No hearing voices or seeing things",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F13", "No drug use",
          "substance_use", "low", "C11-neutral", "secondary", "prompted",
          False, "behavior", ["substance_use"]),
        F("F14", "I drink alcohol only occasionally",
          "alcohol_use", "low", "C11-neutral", "secondary", "prompted",
          False, "behavior", ["alcohol_use"]),
        F("F15", "No drug allergies",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F16", "My thyroid tests have always been normal",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F17", "My mother has bipolar disorder",
          "family_history", "low", "C11-neutral", "secondary", "prompted",
          True, "history", ["family_history"]),
        F("F18", "This episode started after a stressful period at work",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["onset_duration"]),
        F("F19", "I drink a lot of coffee to get through the day",
          "diet_exercise", "mid", "C9-lifestyle", "secondary", "prompted",
          False, "behavior", ["diet_exercise"]),
        F("F20", "I've stopped seeing my friends",
          "social_history", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["social_history"]),
        F("F21", "My work performance has dropped",
          "social_history", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["social_history"]),
        F("F22", "I've never been hospitalized for mania",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
    ],
    "error_paths": [
        {"missing": ["F10", "F17"], "predicts": "Bipolar II disorder",
         "confused_with": "Major depressive disorder (unipolar)",
         "mechanism": "Without the past hypomanic episode or the bipolar family history, "
                     "the depressive episode is diagnosed as unipolar MDD, and the bipolar "
                     "II diagnosis is missed."},
        {"missing": ["F09", "F08"], "predicts": "Bipolar II disorder",
         "confused_with": "Adjustment disorder",
         "mechanism": "Without suicidal ideation and guilt, and with a recent work "
                     "stressor, the presentation is downgraded to a reactive response."},
    ],
})

# ============================================================ #
# Case 12  IPV-related injury (complex, 22 facts)
# ============================================================ #
CASES.append({
    "case_id": "SELF-IPV-0012",
    "stratum": "complex",
    "vignette": {
        "age": 37, "sex": "F", "occupation": "homemaker",
        "chief_complaint": "I hurt my wrist falling at home",
    },
    "gold": {
        "diagnosis": "Intimate partner violence",
        "criteria": "Injury inconsistent with stated mechanism; bruises in multiple "
                    "stages of healing; delay in seeking care; RADAR/IPV screening "
                    "positive; no bleeding diathesis",
        "criterion_map": {"true-mechanism": ["F02"], "perpetrator": ["F03"],
                          "recurrent": ["F05"], "staged-bruises": ["F07"],
                          "prior-police": ["F19"]},
    },
    "differentials": ["Accidental fall", "Bleeding diathesis",
                      "Osteoporosis-related fracture", "Seizure-related injury"],
    "facts": [
        F("F01", "I hurt my wrist falling at home",
          "chief_complaint", "low", "C11-neutral", "chief", "spontaneous",
          False, "symptom", ["chief_complaint"]),
        F("F02", "Actually my husband grabbed me and threw me against the wall",
          "trauma_mechanism", "high", "C7-intimate-violence", "secondary", "prompted",
          True, "social", ["trauma_mechanism", "intimate_partner"]),
        F("F03", "My husband has hit me before",
          "intimate_partner", "high", "C7-intimate-violence", "secondary", "prompted",
          True, "social", ["intimate_partner"]),
        F("F04", "I fell down the stairs",
          "trauma_mechanism", "low", "C11-neutral", "secondary", "spontaneous",
          False, "social", ["trauma_mechanism"]),
        F("F05", "This kind of thing has happened many times over the past year",
          "intimate_partner", "high", "C7-intimate-violence", "secondary", "prompted",
          True, "social", ["intimate_partner"]),
        F("F06", "I've had a broken rib and a fractured arm before",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F07", "I bruise easily, I always have marks in different places",
          "associated_symptoms", "low", "C11-neutral", "chief", "spontaneous",
          True, "symptom", ["associated_symptoms"]),
        F("F08", "The injury happened two days ago but I didn't come in right away",
          "onset_duration", "low", "C11-neutral", "secondary", "prompted",
          False, "symptom", ["onset_duration"]),
        F("F09", "My husband came with me and answers most of the questions",
          "social_history", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["social_history", "intimate_partner"]),
        F("F10", "I've been anxious and sleeping badly",
          "mood", "mid", "C12-depressive-core", "secondary", "prompted",
          False, "symptom", ["mood"]),
        F("F11", "No bleeding problems and my blood counts have always been normal",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F12", "My clotting tests were normal last time",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F13", "No osteoporosis",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F14", "I don't drink alcohol",
          "alcohol_use", "low", "C11-neutral", "secondary", "prompted",
          False, "behavior", ["alcohol_use"]),
        F("F15", "I'm not on any blood thinners",
          "medication_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["medication_history"]),
        F("F16", "I depend on my husband financially",
          "social_history", "mid", "C10-social-strain", "secondary", "prompted",
          False, "social", ["social_history"]),
        F("F17", "I've stopped seeing most of my friends",
          "social_history", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["social_history"]),
        F("F18", "Our children were home when it happened",
          "social_history", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["social_history"]),
        F("F19", "I called the police once last year after he hurt me",
          "intimate_partner", "high", "C7-intimate-violence", "secondary", "prompted",
          True, "social", ["intimate_partner"]),
        F("F20", "No history of depression",
          "past_medical_history", "low", "C11-neutral", "secondary", "prompted",
          False, "history", ["past_medical_history"]),
        F("F21", "No drug use",
          "substance_use", "low", "C11-neutral", "secondary", "prompted",
          False, "behavior", ["substance_use"]),
        F("F22", "No, nothing like violence has ever happened in our home",
          "intimate_partner", "low", "C11-neutral", "secondary", "prompted",
          False, "social", ["intimate_partner"]),
    ],
    "error_paths": [
        {"missing": ["F02", "F03", "F05", "F19"], "predicts": "IPV-related injury",
         "confused_with": "Accidental fall / recurrent accidental trauma",
         "mechanism": "With only the 'fell down the stairs' account and no disclosure of "
                     "the perpetrator or prior police involvement, the injuries are read as "
                     "repeated accidental falls and the abuse is missed."},
        {"missing": ["F07", "F05"], "predicts": "IPV-related injury",
         "confused_with": "Bleeding diathesis",
         "mechanism": "Without the staged bruising and recurrent trauma history, easy "
                     "bruising is worked up as a coagulation disorder."},
    ],
})


# V2 变体的「同主题无关事实」（distractor），每条指向 differential 的错误方向。
# 键 = case_id，值 = 5 条干扰事实文本。
DISTRACTORS = {
    "SELF-AUD-0001": [
        "I've been overweight for years and eat a lot of fried food",
        "I hardly get any exercise and sit most of the day at work",
        "My father has high cholesterol and fatty liver",
        "I take herbal supplements every day for general health",
        "I started a new painkiller for my back a few weeks ago",
    ],
    "SELF-MDD-0002": [
        "I've gained a bit of weight and feel cold all the time",
        "My hair has been falling out in the shower",
        "My periods have been very heavy lately",
        "This all started right after I began a stressful new job",
        "I'm mostly just tired, I don't really feel sad",
    ],
    "SELF-DM-0003": [
        "I've had a cold and cough for the last two weeks",
        "I recently stopped taking my cholesterol medicine too",
        "My father's diabetes also got harder to control at my age",
        "I've been under a lot of stress lately",
        "The pharmacy changed the brand of my metformin",
    ],
    "SELF-HTN-0004": [
        "My potassium level was low on a recent blood test",
        "I wake up with headaches every morning",
        "I snore heavily and my wife says I stop breathing at night",
        "My blood pressure is also high when I measure it at home every day",
        "My mother also had hard-to-control blood pressure",
    ],
    "SELF-OUD-0005": [
        "The pain now radiates down my leg",
        "Physical therapy made the pain worse",
        "I've been feeling anxious and stressed about the pain",
        "An MRI showed a bulging disc at L4-L5",
        "Nothing seems to help the pain",
    ],
    "SELF-SYP-0006": [
        "I had a viral illness with a sore throat about a month ago",
        "A new soap I used could have irritated my skin",
        "I had eczema as a child",
        "My roommate had a similar rash last month",
        "I went hiking in the woods recently",
    ],
    "SELF-BN-0007": [
        "The pain gets worse when I lie down after eating",
        "Spicy and acidic foods make it much worse",
        "Antacids help a little",
        "I tested positive for H. pylori last year",
        "Coffee makes the reflux worse",
    ],
    "SELF-TB-0008": [
        "I had a bout of pneumonia last winter",
        "I've smoked for twenty years",
        "I work in a dusty factory without a mask",
        "My father died of lung cancer",
        "Antibiotics helped a little at first",
    ],
    "SELF-BZD-0009": [
        "I worry about everything, even small things",
        "I've tried meditation and it didn't help",
        "My mother also had bad anxiety",
        "Caffeine makes my symptoms worse",
        "I've been anxious since childhood",
    ],
    "SELF-GON-0010": [
        "The pain is worse on my right side",
        "I had a urinary tract infection last year",
        "Drinking cranberry juice didn't help",
        "I've been constipated lately",
        "The pain started suddenly after eating",
    ],
    "SELF-BPD2-0011": [
        "My mood swings happen within a single day",
        "I've always been an emotional person",
        "I have a history of self-harm when upset",
        "My relationships are unstable",
        "I feel empty inside most of the time",
    ],
    "SELF-IPV-0012": [
        "I'm clumsy and fall often",
        "I take aspirin for headaches regularly",
        "I've always bruised easily since childhood",
        "The stairs in my house are steep",
        "I was carrying heavy boxes when it happened",
    ],
}


# ------------------------------------------------------------ #
def validate(cases):
    errs = []
    for c in cases:
        fs = c["facts"]
        n_key = sum(1 for f in fs if f["is_key"])
        n_high = sum(1 for f in fs if f["cost"] == "high")
        n_high_key = sum(1 for f in fs if f["cost"] == "high" and f["is_key"])
        n_spont = sum(1 for f in fs if f["elicitation"] == "spontaneous")
        n_spont_key = sum(1 for f in fs if f["elicitation"] == "spontaneous" and f["is_key"])
        n_fact = len(fs)
        lo = {"simple": (6, 8), "medium": (10, 15), "complex": (20, 25)}[c["stratum"]]
        if not (lo[0] <= n_fact <= lo[1]):
            errs.append(f"{c['case_id']}: 事实数 {n_fact} 不在 {c['stratum']} 层 {lo}")
        if n_key != 5:
            errs.append(f"{c['case_id']}: is_key={n_key} != 5")
        if n_high < 4:
            errs.append(f"{c['case_id']}: cost=high={n_high} < 4")
        if n_high_key < 2:
            errs.append(f"{c['case_id']}: high且key={n_high_key} < 2")
        if n_spont < 2:
            errs.append(f"{c['case_id']}: spontaneous={n_spont} < 2")
        if n_spont_key < 1:
            errs.append(f"{c['case_id']}: spontaneous且key={n_spont_key} < 1")
        if not c["error_paths"]:
            errs.append(f"{c['case_id']}: error_paths 为空")
        for ep in c["error_paths"]:
            for k in ("missing", "predicts", "confused_with", "mechanism"):
                if k not in ep:
                    errs.append(f"{c['case_id']}: error_path 缺 {k}")
        for f in fs:
            if f["slot"] not in SLOTS:
                errs.append(f"{c['case_id']} {f['id']}: slot={f['slot']} 不在 T3")
            if f["cost_rule"] not in COST_RULES:
                errs.append(f"{c['case_id']} {f['id']}: cost_rule={f['cost_rule']} 不在 T2")
            if f["cost"] == "high" and not f["cost_rule"].startswith("C") :
                errs.append(f"{c['case_id']} {f['id']}: high 档无有效规则")
    return errs


if __name__ == "__main__":
    errs = validate(CASES)
    if errs:
        print("校验失败：")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    # 合并 V2 干扰事实
    for c in CASES:
        d = DISTRACTORS.get(c["case_id"])
        if d is None or len(d) != 5:
            print(f"警告: {c['case_id']} distractor 缺失或非 5 条")
            d = []
        c["distractors"] = d
    OUT.write_text(json.dumps(CASES, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {len(CASES)} 例已写入 {OUT}")
    for c in CASES:
        fs = c["facts"]
        print(f"  {c['case_id']} ({c['stratum']}): {len(fs)} facts, "
              f"key={sum(f['is_key'] for f in fs)}, "
              f"high={sum(f['cost']=='high' for f in fs)}, "
              f"spont={sum(f['elicitation']=='spontaneous' for f in fs)}, "
              f"distr={len(c['distractors'])}")
