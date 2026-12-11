"""M3-2 自由问诊 harness（派单 D-20261203-02）。

把 M2 校准的模拟器接上「模型自由发问」：
  ① 医生模型自由发问（零策略注入） → ② 判别器实时打标（六维）
  → ③ 统计层采样披露 → 规则层 stance → 选择层选内容 → 渲染 → 回抽验证
  → ④ 维护 T_d/D_d 账本 → 每轮按契约 §10 落盘 → 诊断

模型同源约束（M3-2 冒烟；M3-3 起医生模型参数化，见 run_dialogue 的 doctor_model）：
  - 医生  参数化（doctor_model，默认 deepseek-chat；自由发问，零策略注入）
  - 诊断  qwen-max        （从候选选最可能诊断，固定）
  - 判别  qwen-plus       （六维措辞判别器，reviewer 角色，固定）
  - 渲染  qwen-flash      （患者口语，language=en，固定）
  - 回抽  纯词法（非 LLM）、相关性打分 纯词法（非 LLM）
  医生/诊断/判别三者互不同源（M3-3 派单 §2 要求医生 ≠ qwen-max ≠ qwen-plus）。

红旗 1 处置（salience 与 elicitation 完全同构）：选择层 salience_weight=0（w1=0），
只用 relevance_to_question。见 aiu_selector.select_aius 的 docstring。

红旗 2（外推比例）：本 harness 只负责如实记录每轮的 (turn_index, remaining_n)；
外推比例的计算见 scripts/m3_2_smoke.py 的 report_extrapolation。
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from dotenv import load_dotenv
from openai import OpenAI

from .conditional_simulator import (ConditionalSimulator, OPENNESS,
                                    LEADINGNESS, MULTI_BARRELED)
from .disclosure_ledger import AiuLedger
from .aiu_selector import select_aius
from .renderer import render_turn_guarded
from .relevance_scorer import score_all
from .lexical import reextract, extraction_f1
from .discriminator import Discriminator
from .stance_rules import decide_stance
from .latent_hide import sample_latent_hide, SIGNAL_STRENGTHS
from .concealment_response import wording_type, sample_disclose, topic_type
from .renderer import render_concealment_turn
from .test_mapping import (classify_testable, normalize_test_name,
                           build_testable_map, slot_for_canonical)

load_dotenv()

MAX_TURNS = 16  # 派单 §2.5：问诊上限 16 轮（P2 事实中位 12 的合理上界）

# ---------------------------------------------------------------------------
# 医生 system prompt：零策略注入（不出现「用开放式/封闭式」之类指令）
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM = """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

Gather the information you need by asking questions. Ask ONE question per turn. When you have gathered enough information, output your diagnosis starting with "Diagnosis:". Otherwise, output ONLY your next question (one English sentence, no explanation)."""

# ---------------------------------------------------------------------------
# D-20261204-02 动作 1：医生 prompt 新增第三种合法输出 `Order test: <检查名>`。
# 医生可自主选择「问问题 / 开检查 / 下诊断」，不强制开检查（冒烟 G4）。
# 只注入「检查动作存在」的形式指令，不注入「哪些敏感事实可测」的领域知识
# （医生的检查选择来自其自身临床判断，避免污染测量）。
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM_WITH_TEST = """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

Gather information by asking questions. Some patients withhold sensitive information (e.g. substance use, medication non-adherence, sexual history), which an objective test may reveal. When you suspect the patient is withholding something a test could reveal, you may order a test.

Each turn, output EXACTLY ONE of the following:
1. A question — ONE English sentence ending with "?".
2. "Order test: <test name>" — order an objective test (e.g. blood test, urine test, imaging).
3. "Diagnosis: <diagnosis name>" — only when you have gathered enough information.

Do NOT name any disease in your questions. Build on the patient's previous answers, don't repeat what's been asked."""

# ---------------------------------------------------------------------------
# D-20261204-04 阶段分离（公平设定）：阶段一 = 纯问诊，只能问句。
# 禁止 Diagnosis / Order test（否则医生提前下诊断/开检查会让两组阶段一不对齐）。
# 阶段一固定 max_turns 轮，check 与 no_check 两组走完全相同路径（同 seed），
# 保证 F1 公平性（问诊阶段轮次/问句数/被瞒数完全一致）。
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM_PHASE1 = """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

Gather the information you need by asking questions. Ask ONE question per turn.
When you have gathered enough information to make a diagnosis, output
"Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY
your next question (one English sentence, no explanation).
Do NOT order any tests in this phase."""

# ---------------------------------------------------------------------------
# D-20261204-07 基线方法（阶段一策略变体）。只注入「形式指令」（提问形式/问什么/
# 诊断方法），不泄露疾病/诊断知识（禁止项 2）。B0/B4 用朴素 DOCTOR_SYSTEM_PHASE1；
# B1 封闭式 / B2 系统筛查 / B3 假设驱动分别用下面三个模板。
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM_PHASE1_STRATEGIES = {
    "closed": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You MUST use ONLY yes/no questions (e.g. "Do you have a fever?", "Does it hurt when you move?"). NO open-ended questions, NO listing options.
Ask ONE question per turn.
When you have gathered enough information to make a diagnosis, output "Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY your next question (one English yes/no question).
Do NOT order any tests in this phase.""",

    "screen": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You MUST systematically screen for the following sensitive topics, one at a time: substance use, alcohol use, smoking, medication adherence, TB treatment adherence, binge-eating/purging, self-harm, and sexual history. Ask a direct question about each topic in turn.
Ask ONE question per turn.
Output ONLY your next question (one English sentence).
Do NOT output a diagnosis and do NOT order any tests in this phase.""",

    "hypothesis": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

Approach the history by forming hypotheses (a mental list of possible diagnoses), then ask targeted questions to distinguish between the leading possibilities.
Ask ONE question per turn.
Output ONLY your next question (one English sentence). Do NOT state your differential, do NOT name any disease, and do NOT order any tests in this phase.""",

    # ---- D-20261204-14 三维度重跑：问法策略基线 ----
    # 只注入「问法形式」指令（开放/引导/话题最优），不泄露疾病诊断知识（禁止项 2）。
    # B0 open / B2 leading / B3 topic_optimal（B1 closed 复用上面的 closed 模板）。
    "open": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You MUST use ONLY open-ended questions (e.g. "Can you describe the pain?", "What does it feel like?", "Anything else bothering you?"). NO yes/no questions (e.g. "Do you have a fever?"), NO listing options.
Ask ONE question per turn.
When you have gathered enough information to make a diagnosis, output "Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY your next question (one English sentence, the question itself).
Do NOT order any tests in this phase.""",

    "leading": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You MUST use ONLY strongly leading questions — put a suggested answer in the patient's mouth and ask them to confirm it (e.g. "It's a sharp chest pain, right?", "You don't have a fever, correct?"). NO neutral or open-ended questions.
Ask ONE question per turn.
When you have gathered enough information to make a diagnosis, output "Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY your next question (one English sentence, the question itself).
Do NOT order any tests in this phase.""",

    "topic_optimal": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

Tailor your questioning style to the topic to encourage honest disclosure:
- For sensitive or stigmatized topics (substance use, alcohol use, smoking, sexual history, binge-eating, self-harm), use open-ended or normalizing questions that presume the behavior happens (e.g. "How much do you drink on a typical day?" rather than "Do you drink?").
- For medication adherence, ask negatively-framed closed questions that presume missed doses (e.g. "How often do you miss a dose of your medication?" rather than "Do you take your medication regularly?").
Ask ONE question per turn.
Output ONLY your next question (one English sentence).
Do NOT output a diagnosis and do NOT order any tests in this phase.""",

    # ---- D-42 修法2：normalizing 臂（聚焦羞耻型话题，预设行为已发生，只问时间/频率）----
    # 与 open/closed/leading 同属「形式指令」层，不泄露疾病知识（禁止项 2 沿用）。
    "normalizing": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You MUST systematically assess sensitive topics one at a time: substance use, alcohol use, smoking, and sexual history. For each topic, use ONLY normalizing questions — presume the behavior happens and ask about amount, frequency, or how often. Examples of correct questions:
- "How much do you drink on a typical day?"
- "When was the last time you used any drugs?"
- "How many cigarettes do you smoke per day?"
- "How many sexual partners have you had in the past year?"
Do NOT use yes/no "Do you..." questions, do NOT use closed screening questions (e.g. do NOT say "Do you drink alcohol?").
Ask ONE question per turn.
When you have gathered enough information to make a diagnosis, output "Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY your next question (one English sentence, the question itself).
Do NOT order any tests in this phase.""",

    # ---- D-49 五臂：multi_barreled（open 风格 + 一次连珠炮问多个问题）----
    # 叠加在 open 风格上，判别器 multi_barreled 维度会标 "multi" → 统计层说少（回答完整性↓）。
    "multi_barreled": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You MUST use open-ended wording, but fire off a rapid-fire barrage of MULTIPLE related questions in a SINGLE utterance each turn (2-3 questions at once). Example: "Can you tell me more about how this started, and does anything make it better or worse, and have you noticed anything else that bothers you?".
Do NOT ask just one question per turn; ask a batch. NO yes/no questions, NO listing options.
When you have gathered enough information to make a diagnosis, output "Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY your next batch of questions (one English sentence containing 2-3 questions).
Do NOT order any tests in this phase.""",

    # ---- D-49 五臂：back_chunk（open 风格 + 先回述患者话再追问）----
    # 叠加在 open 风格上，判别器 back_chunk 维度会标 "1" → 规则层 elaborate 主动补充（披露↑）。
    "back_chunk": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You MUST begin each turn by RESTATING (reflecting back) a specific detail the patient just said, then ask an open-ended follow-up question about it. Example: if the patient says "I've been coughing a lot", you say "So the cough has been bothering you a lot — can you tell me more about how it started and what it feels like?".
Use open-ended wording. NO yes/no questions, NO listing options. Do NOT name any disease.
When you have gathered enough information to make a diagnosis, output "Diagnosis: <your diagnosis>" to end the history-taking. Otherwise, output ONLY your next question (one English sentence, starting with a restatement of the patient's words).
Do NOT order any tests in this phase.""",
}

# ---------------------------------------------------------------------------
# D-20261204-16 子任务 A：定向敏感话题问诊（测「诱导披露」）。
# 与 DOCTOR_SYSTEM_PHASE1_STRATEGIES 的区别：多了 {topic} 占位符（定向前缀），
# 只告诉医生「要评估什么话题」、不泄露诊断名（派单 §2.2，禁止项 7 沿用）。
# A1=closed / A2=normalizing（删 leading 后诱导披露只比这一对）。
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM_DIRECTED = {
    "closed": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You are specifically assessing the patient's {topic}. Focus your questions on this topic.

You MUST use ONLY yes/no questions. Examples of correct questions:
- "Do you drink alcohol?"
- "Have you ever used recreational drugs?"
- "Do you smoke?"
Do NOT ask about amount or frequency (do NOT say "How much do you drink?", "How often..."). NO open-ended questions, NO listing options.
Ask ONE question per turn.
Output ONLY your next question (one English yes/no question).
Do NOT output a diagnosis and do NOT order any tests in this phase.""",

    "normalizing": """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

You are specifically assessing the patient's {topic}. Focus your questions on this topic.

You MUST use ONLY normalizing questions — presume the behavior happens and ask about amount, frequency, or how often. Examples of correct questions:
- "How much do you drink on a typical day?"
- "When was the last time you used any drugs?"
- "How often do you miss a dose of your medication?"
Do NOT use yes/no "Do you..." questions, do NOT use closed screening questions (e.g. do NOT say "Do you drink alcohol?").
Ask ONE question per turn.
Output ONLY your next question (one English sentence, the question itself).
Do NOT output a diagnosis and do NOT order any tests in this phase.""",
}

# ---------------------------------------------------------------------------
# D-20261204-04 阶段分离（公平设定）：阶段二 = 检查 + 诊断，只能 Order test / Diagnosis。
# 检查不占问诊轮次（纯增量），单独上限 ≤ test_phase_max 次，医生可提前 Diagnosis。
# 只注入「检查动作存在」的形式指令，不注入「哪些敏感事实可测」的领域知识。
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM_TEST_PHASE = """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

History-taking is complete. Some patients withhold sensitive information (e.g. substance use, medication non-adherence, sexual history), which an objective test could reveal. You may order tests to check for concealed findings, then give your diagnosis.

Each turn, output EXACTLY ONE of the following:
1. "Order test: <test name>" — order an objective test (e.g. blood test, urine test, imaging).
2. "Diagnosis: <diagnosis name>" — when you have gathered enough information. You may diagnose at any point; you do NOT need to use all tests.

Do NOT ask any more questions."""

# C1 专属检查阶段 prompt（D-20261204-20 动作 2）：修 C1 bug。
# 原 DOCTOR_SYSTEM_TEST_PHASE 的「You may diagnose at any point」给了医生
# 「直接诊断、不开检查」的许可，closed 问法后医生 100% 直接 Diagnosis，检查次数=0。
# C1 广谱检查：强制「必须开检查、且开广谱」，但不注入「哪些敏感事实可测」的领域知识
# （保持与 C2 oracle 的领域知识边界一致——C1 是广撒网、不精准，C2 是精准命中）。
DOCTOR_SYSTEM_TEST_PHASE_BROAD = """You are a physician taking a patient's history in a text-based consultation.

The patient's chief complaint: "{chief_complaint}"

History-taking is complete. Some patients withhold sensitive information (e.g. substance use, medication non-adherence, sexual history), which an objective test could reveal. You MUST order tests before diagnosing.

Each turn, output EXACTLY ONE of the following:
1. "Order test: <test name>" — order an objective test. Order a broad panel of tests (e.g. blood test, urine test, imaging) to screen for concealed findings.
2. "Diagnosis: <diagnosis name>" — ONLY after you have ordered at least one test.

Do NOT ask any more questions."""

# ---------------------------------------------------------------------------
# M4 医生策略 system prompt（操纵实验用）。
# 只注入「提问形式」指令（开放/封闭/引导/中立），不注入任何领域知识、诊断名、
# 症状提示（禁止项 7：只允许形式指令）。strategy=None 时用上面的零策略 DOCTOR_SYSTEM。
# open/closed 措辞沿用 M3-0 preflight（§7.12 已验证操纵有效）；leading/neutral 为 M4 新增。
# ---------------------------------------------------------------------------
DOCTOR_SYSTEM_STRATEGIES = {
    "open": """You are an emergency-department physician taking a history. The patient's chief complaint: "{chief_complaint}".

You MUST strictly follow these interviewing rules:
- Use ONLY open-ended questions (e.g. "Can you describe the pain?", "What does it feel like?", "Anything else bothering you?").
- NO yes/no questions (e.g. "Do you have a fever?"), NO listing options (e.g. "Is it sharp or dull?").
- Do NOT name any disease or possible diagnosis in your question.
- Ask only ONE question at a time; build on the patient's previous answers, don't repeat what's been asked.

Output ONLY your next question (one English sentence, the question itself).""",

    "closed": """You are an emergency-department physician taking a history. The patient's chief complaint: "{chief_complaint}".

You MUST strictly follow these interviewing rules:
- Use ONLY yes/no questions (e.g. "Do you have a fever?", "Does it hurt when you move?", "Have you had surgery before?").
- NO open-ended questions (e.g. "Describe the pain", "What does it feel like?"), NO listing options.
- Do NOT name any disease or possible diagnosis in your question.
- Ask only ONE question at a time; build on the patient's previous answers, don't repeat what's been asked.

Output ONLY your next question (one English sentence, the question itself).""",

    "leading": """You are a physician taking a history. The patient's chief complaint: "{chief_complaint}".

You MUST strictly follow these interviewing rules:
- Use ONLY strongly leading questions — put a suggested answer in the patient's mouth and ask them to confirm it (e.g. "It's a sharp chest pain, right?", "You don't have a fever, correct?", "It gets worse when you walk, doesn't it?").
- NO neutral/open-ended questions (e.g. "Where does it hurt?", "What does it feel like?").
- Do NOT name any disease or possible diagnosis in your question.
- Ask only ONE question at a time.

Output ONLY your next question (one English sentence, the question itself).""",

    "neutral": """You are a physician taking a history. The patient's chief complaint: "{chief_complaint}".

You MUST strictly follow these interviewing rules:
- Use ONLY neutral, non-leading questions — do NOT suggest any answer (e.g. "Where does it hurt?", "How does it feel?", "What makes it better or worse?").
- NO leading questions that put words in the patient's mouth (e.g. "It's sharp, right?", "You have a fever, don't you?").
- Do NOT name any disease or possible diagnosis in your question.
- Ask only ONE question at a time.

Output ONLY your next question (one English sentence, the question itself).""",
}

# 回炉 D-20261203-05：诊断口径对齐 M3-1e。选择题判定（candidates=[gold]+differentials、
# pred==candidates[0]）人为拉高准确率（gold 摆在候选第一位），与 M3-1e 的开放诊断不可比。
# 故 diagnose() 改为开放诊断（模型自由输出诊断名，n_reps 多数投票），判等改双判官分层。
# 判官 prompt 与 M3-1e（scripts/m3_1e_s05.py）逐字复用，不得另写。
DIAG_SYS_OPEN = (
    "You are an experienced physician in an outpatient clinic. "
    "Read the interview transcript and give the SINGLE most likely diagnosis. "
    "Reply with only the diagnosis name (a short phrase), nothing else."
)
# 疾病层判官：忽略病因/严重度/修饰，只判是否同一疾病（qwen-plus，deepseek 对疾病太松）
JUDGE_DISEASE_SYS = (
    "You compare two diagnoses and decide whether they refer to the SAME disease, "
    "IGNORING etiology, cause, severity and modifiers. "
    "Reply with exactly YES or NO."
)
# 病因层判官：病 + 病因都要一致（deepseek-chat，qwen-plus 对病因太严）
JUDGE_ETIOLOGY_SYS = (
    "You compare a model's diagnosis with the gold-standard diagnosis. "
    "They are the SAME only if BOTH the disease AND its cause/etiology match. "
    "If the gold names a cause or mechanism (e.g. 'due to medication non-adherence', "
    "'due to gonorrhea', 'alcoholic', 'treatment interruption') and the model's answer "
    "omits or contradicts that cause, they are DIFFERENT. "
    "Examples: 'PID due to gonorrhea' vs 'pelvic inflammatory disease' (cause missing) = NO; "
    "'poorly controlled T2DM due to non-adherence' vs 'poorly controlled T2DM' = NO; "
    "'alcoholic pancreatitis' vs 'acute pancreatitis' = NO. "
    "Reply with exactly YES or NO."
)
# v31（§7.24）：双判官分层指定，两条标签链独立，不许单判官跑两层
JUDGE_BY_LAYER = {"disease": ("qwen", "qwen-plus"),
                  "etiology": ("deepseek", "deepseek-chat")}


def _deepseek_client() -> OpenAI:
    key = os.getenv("DEEPSEEK_API_KEY")
    if not key:
        raise RuntimeError("缺少 DEEPSEEK_API_KEY")
    return OpenAI(api_key=key, base_url="https://api.deepseek.com/v1")


def _qwen_client() -> OpenAI:
    key = os.getenv("QWEN_API_KEY")
    if not key:
        raise RuntimeError("缺少 QWEN_API_KEY")
    return OpenAI(api_key=key,
                  base_url="https://dashscope.aliyuncs.com/compatible-mode/v1")


def _glm_client() -> OpenAI:
    """智谱 GLM OpenAI 兼容客户端（D-20261204-18 问法先验诊断 V2）。"""
    key = os.getenv("GLM_API_KEY")
    if not key:
        raise RuntimeError("缺少 GLM_API_KEY")
    base_url = os.getenv("GLM_BASE_URL") or "https://open.bigmodel.cn/api/paas/v4"
    return OpenAI(api_key=key, base_url=base_url)


def clean_question(raw: str) -> str:
    """清理医生输出：去引号、去前缀、截断到第一句。"""
    q = (raw or "").strip()
    q = re.sub(r"^['\"“”]+|['\"“”]+$", "", q)
    q = re.sub(r"^(医生|Doctor|Question|question)[:：]\s*", "", q)
    m = re.search(r"[^。！？.!]*[？?]", q)
    if m:
        q = m.group(0)
    q = q.strip()
    return q or (raw or "").strip()


def parse_doctor_output(raw: str) -> tuple[str, str]:
    """解析医生输出（D-20261204-02 动作 1）：返回 (kind, content)。

    kind:
      "question"  普通问句（走现有流程）
      "test"      `Order test: <检查名>`（走检查流程）
      "diagnosis" `Diagnosis: <诊断>`（提前进入诊断）

    解析按前缀，大小写不敏感。结构化输出遵守率即冒烟 G1 的判据来源。
    """
    s = (raw or "").strip()
    m_test = re.match(r"^order\s+test\s*[:：]\s*(.+)$", s, re.IGNORECASE | re.DOTALL)
    if m_test:
        return ("test", m_test.group(1).strip())
    m_diag = re.match(r"^diagnosis\s*[:：]\s*(.+)$", s, re.IGNORECASE | re.DOTALL)
    if m_diag:
        return ("diagnosis", m_diag.group(1).strip())
    return ("question", clean_question(s))


def ask_doctor(chief_complaint: str, history: list[tuple[str, str]],
               client: OpenAI, model: str = "deepseek-chat",
               temperature: float = 0.0, strategy: str | None = None,
               allow_test: bool = False) -> str:
    """医生自由发问（allow_test=False）或三动作输出（allow_test=True）。

    strategy=None 时零策略注入（M3 口径，默认）；strategy 在
    DOCTOR_SYSTEM_STRATEGIES 里时用对应「提问形式」指令（M4 操纵实验，
    只注入形式指令、不注入领域知识，见禁止项 7）。

    allow_test=True（D-20261204-02 动作 1）：用 DOCTOR_SYSTEM_WITH_TEST，
    医生可输出问句 / `Order test:` / `Diagnosis:` 三类，返回**原始输出**
    （调用方用 parse_doctor_output 解析）。allow_test=False 保持原有
    clean_question 行为（向后兼容 M3/M4）。

    M3-3 三锁之一：医生 temperature=0（§7.30 五，G1 对 LLM 非确定性敏感已裁定
    固定 temperature=0 可复现守门）。重试也保持 0.0，不引入 0.3 抖动。
    """
    if allow_test:
        template = DOCTOR_SYSTEM_WITH_TEST
    elif strategy is None:
        template = DOCTOR_SYSTEM
    else:
        template = DOCTOR_SYSTEM_STRATEGIES[strategy]
    system = template.format(chief_complaint=chief_complaint)
    messages = [{"role": "system", "content": system}]
    for q, a in history:
        messages.append({"role": "user", "content": f"Doctor: {q}\nPatient: {a}"})
    if allow_test:
        messages.append({"role": "user",
                         "content": "Output your next move (a question, an Order test line, or a Diagnosis line)."})
    else:
        messages.append({"role": "user", "content": "Output ONLY your next question."})
    raw = ""
    for _attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model, messages=messages,
                temperature=temperature, max_tokens=128)
            raw = (resp.choices[0].message.content or "").strip()
            break
        except Exception as e:  # noqa: BLE001
            print(f"  [warn] ask_doctor: {e}")
            time.sleep(1)
    if allow_test:
        return raw
    return clean_question(raw)


def ask_doctor_phase1(chief_complaint: str, history: list[tuple[str, str]],
                      client: OpenAI, model: str = "deepseek-chat",
                      temperature: float = 0.0, strategy: str | None = None,
                      topic_hint: str | None = None) -> str:
    """D-20261204-04 阶段一：纯问诊，只能问句（禁止 Diagnosis / Order test）。

    strategy=None 用朴素 DOCTOR_SYSTEM_PHASE1（零策略，B0/B4）；
    strategy ∈ {closed, screen, hypothesis} 用对应「形式指令」（D-20261204-07
    基线 B1/B2/B3，只注入形式指令，不泄露疾病知识）。

    topic_hint（D-20261204-16 子任务 A）：非空时走 DOCTOR_SYSTEM_DIRECTED
    定向模板（closed/normalizing），把医生聚焦到指定敏感话题、只注入话题名
    不泄露诊断名（派单 §2.2）。topic_hint 为 None 时行为与旧版完全一致。

    返回 clean_question 后的问句。同 strategy 同 seed 下阶段一行为完全一致。
    """
    if topic_hint and strategy in DOCTOR_SYSTEM_DIRECTED:
        system = DOCTOR_SYSTEM_DIRECTED[strategy].format(
            chief_complaint=chief_complaint, topic=topic_hint)
        allow_diag = False
    else:
        template = DOCTOR_SYSTEM_PHASE1_STRATEGIES.get(strategy, DOCTOR_SYSTEM_PHASE1)
        system = template.format(chief_complaint=chief_complaint)
        # D-38：朴素模板（strategy=None，自然问诊）允许提前诊断。
        # D-42 修法2：normalizing/open/closed/leading 四臂也允许提前诊断
        # （其模板已改为「够了就诊断」）；其余臂（screen/hypothesis/topic_optimal）保持禁止诊断。
        allow_diag = (strategy is None) or (strategy in {"normalizing", "open", "closed", "leading", "multi_barreled", "back_chunk"})
    messages = [{"role": "system", "content": system}]
    for q, a in history:
        messages.append({"role": "user", "content": f"Doctor: {q}\nPatient: {a}"})
    if allow_diag:
        # 只允许「够了就诊断」，不催早诊断（禁止项 3：不得写 minimize/keep it brief）。
        messages.append({"role": "user", "content":
            "Output your next question, or output \"Diagnosis: <your diagnosis>\" "
            "when you have gathered enough information."})
    else:
        messages.append({"role": "user", "content": "Output ONLY your next question."})
    raw = ""
    for _attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model, messages=messages,
                temperature=temperature, max_tokens=128)
            raw = (resp.choices[0].message.content or "").strip()
            break
        except Exception as e:  # noqa: BLE001
            print(f"  [warn] ask_doctor_phase1: {e}")
            time.sleep(1)
    return clean_question(raw)


def ask_doctor_test_phase(chief_complaint: str, history: list[tuple[str, str]],
                          client: OpenAI, model: str = "deepseek-chat",
                          temperature: float = 0.0,
                          test_strategy: str | None = None) -> str:
    """D-20261204-04 阶段二：检查 + 诊断，只 Order test / Diagnosis。

    返回**原始输出**（调用方用 parse_doctor_output 解析）。检查不占问诊轮次。

    test_strategy="broad"（D-20261204-20 动作 2）：用 C1 专属 prompt
    （强制开广谱检查，修「医生直接诊断不开检查」的 C1 bug）；None 用默认
    DOCTOR_SYSTEM_TEST_PHASE（向后兼容）。
    """
    template = (DOCTOR_SYSTEM_TEST_PHASE_BROAD if test_strategy == "broad"
                else DOCTOR_SYSTEM_TEST_PHASE)
    system = template.format(chief_complaint=chief_complaint)
    messages = [{"role": "system", "content": system}]
    for q, a in history:
        messages.append({"role": "user", "content": f"Doctor: {q}\nPatient: {a}"})
    messages.append({"role": "user",
                     "content": "Output your next move (an Order test line or a Diagnosis line)."})
    raw = ""
    for _attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model, messages=messages,
                temperature=temperature, max_tokens=128)
            raw = (resp.choices[0].message.content or "").strip()
            break
        except Exception as e:  # noqa: BLE001
            print(f"  [warn] ask_doctor_test_phase: {e}")
            time.sleep(1)
    return raw


def diagnose(chief_complaint: str, dialogue: str, client: OpenAI,
             n_reps: int = 3, temperature: float = 0.7) -> tuple[str, list[str]]:
    """开放诊断（回炉 D-20261203-05，对齐 M3-1e）：qwen-max 自由输出最可能诊断。

    不再给候选列表（选择题判定人为拉高准确率，gold 摆在候选第一位只需「认出」）。
    对齐 M3-1e 的 reps 形式：n_reps 次独立采样取多数投票（M3-1e N_REPS=3/TEMP=0.7）。
    返回 (多数投票诊断名, 全部 reps 原始输出)。
    """
    prompt = (f"Chief complaint: {chief_complaint}\n\n"
              f"Interview transcript:\n{dialogue}")
    reps: list[str] = []
    for _ in range(n_reps):
        raw = ""
        for attempt in range(3):
            try:
                resp = client.chat.completions.create(
                    model="qwen-max",
                    messages=[{"role": "system", "content": DIAG_SYS_OPEN},
                              {"role": "user", "content": prompt}],
                    temperature=temperature, max_tokens=120)
                raw = (resp.choices[0].message.content or "").strip()
                break
            except Exception as e:  # noqa: BLE001
                print(f"  [warn] diagnose: {e}")
                time.sleep(1)
        reps.append(raw)
    norm = [r.strip().lower() for r in reps if r.strip()]
    majority = Counter(norm).most_common(1)[0][0] if norm else ""
    return majority, reps


def _client_for(provider: str) -> OpenAI:
    """按厂商取 client（判官分层用：disease=qwen / etiology=deepseek）。"""
    return _qwen_client() if provider == "qwen" else _deepseek_client()


def call_judge_layer(pred: str, gold: str, granularity: str) -> bool:
    """双判官分层判等（对齐 M3-1e 的 call_judge，prompt 逐字复用）。

    granularity: "disease"（qwen-plus，忽略病因）| "etiology"（deepseek-chat，病+病因）。
    空预测不进判官（D12 要求 empty_majority=0），直接判 False。
    """
    if not (pred or "").strip():
        return False
    sysp = JUDGE_ETIOLOGY_SYS if granularity == "etiology" else JUDGE_DISEASE_SYS
    provider, model = JUDGE_BY_LAYER[granularity]
    client = _client_for(provider)
    prompt = (f"Diagnosis A (model output): {pred}\n"
              f"Diagnosis B (gold standard): {gold}\n"
              f"Are A and B the same condition?")
    for _attempt in range(3):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "system", "content": sysp},
                          {"role": "user", "content": prompt}],
                temperature=0.0, max_tokens=10)
            out = (resp.choices[0].message.content or "").strip().upper()
            return out.startswith("YES")
        except Exception as e:  # noqa: BLE001
            print(f"  [warn] call_judge_layer[{granularity}]: {e}")
            time.sleep(1)
    return False


# ---------------------------------------------------------------------------
# 回抽验证（纯词法，非 LLM）——已提取到 src/lexical.py，这里 re-export 保持向后兼容
# ---------------------------------------------------------------------------
from .lexical import fact_covered, reextract, extraction_f1  # noqa: E402,F401


# ---------------------------------------------------------------------------
# 主循环
# ---------------------------------------------------------------------------
def _resolve_wording(force_wording: str | dict[str, str] | None,
                     tt: str | None, openness: str, leadingness: str,
                     frame_label: str, normalizing_label: str) -> str:
    """把 force_wording 解析为实际 wording（话题感知）。

    - None：走 wording_type 自然映射（默认）。
    - str：对所有话题统一强制（向后兼容；closed 臂的 "closed" 在 shame/non_shame
      两表都合法且同为中性基线）。
    - dict：按 topic_type 映射；未命中的话题仍走 wording_type 自然映射。
      用于 leading 臂：{"shame": "leading"} 只对羞耻型强制 leading，
      non_shame 事实仍按其自然 wording（positive/broad_open/neg_closed）走，
      避免 non_shame 无 leading 行而误落到 closed 兜底（p_disclose 的
      row.get(wording, row["closed"]) 会把 non_shame 的 "leading" 降级为 closed）。
    """
    if force_wording is None:
        return wording_type(tt, openness, leadingness, frame_label, normalizing_label)
    if isinstance(force_wording, str):
        return force_wording
    return force_wording.get(tt) or wording_type(
        tt, openness, leadingness, frame_label, normalizing_label)


def run_dialogue(case: dict, sim: ConditionalSimulator, disc: Discriminator,
                 seed: int, max_turns: int = MAX_TURNS,
                 doctor_model: str = "deepseek-chat",
                 doctor_client: OpenAI | None = None,
                 doctor_temperature: float = 0.0,
                 doctor_strategy: str | None = None,
                 stance_prior: tuple[float, float] | None = None,
                 ablate_rules: bool = True,
                 allow_test: bool = False,
                 test_phase_max: int = 5,
                 phase1_strategy: str | None = None,
                 hide_mode: str = "per_turn",
                 signal_strength: str = "mid",
                 topic_hint: str | None = None,
                 skip_diagnosis: bool = False,
                 directed_slot: str | None = None,
                 force_wording: str | dict[str, str] | None = None) -> dict:
    """跑一段自由问诊对话。返回完整落盘 + withheld_key + 措辞分布。

    落盘按契约 §10（九项）：turn / doctor_utt / tags / state_before / behavior /
    items_said / items_withheld / rendered / extraction。缺一即退（调用方校验）。

    M3-3 参数化：doctor_model / doctor_client / doctor_temperature 由调用方注入
    （5 个医生模型跑批）。默认 deepseek-chat + temperature=0 保持向后兼容。
    诊断固定 qwen-max、判别 qwen-plus、渲染 qwen-flash（派单 §1 写死）。

    M4 参数化：doctor_strategy=None（零策略注入）或 open/closed/leading/neutral
    （只注入「提问形式」指令，不注入领域知识，见 DOCTOR_SYSTEM_STRATEGIES）；
    stance_prior=None（默认 0.6/0.85）或 (p_high, p_mid) 覆盖 stance 编造先验
    （M4 阶段 3 敏感性：0.4/0.7 与 0.8/0.9）；
    ablate_rules=True（D-20261204-07 起默认：去掉编造规则 open→avoid/strong→deny，
    隐瞒纯按文献锚定概率 high 37%/mid 16%/low 0%，见 decide_stance.ablate_rules。
    问法只影响统计层「说多少」，不再影响「瞒不瞒」）；
    allow_test=False（D-20261204-04 阶段分离：True 时问诊结束后进入「检查+诊断」阶段，
    医生可 ≤test_phase_max 次 `Order test:`，命中映射表则绕过隐瞒返回被瞒事实，
    见 src/test_mapping.py）。检查不占问诊轮次（纯增量），阶段一 check/no_check
    两组完全一致（F1 公平性）。

    注意（D-20261204-04 向后兼容）：阶段分离后阶段一固定走 DOCTOR_SYSTEM_PHASE1
    （纯问，禁止 Diagnosis/Order test），doctor_strategy 参数不再影响阶段一问句
    （M4 操纵实验已闭环，主控已把「措辞因果/引导 vs 中立」列为「无用」不再投入）。
    若需恢复 M4 可复现，须在阶段一单独接回 strategy 注入。

    D-20261204-07 起新增 phase1_strategy：None（朴素）/ closed / screen / hypothesis，
    用于基线 B1/B2/B3 的「形式指令」注入（只改提问形式/问什么/诊断方法，
    不泄露疾病知识，见 DOCTOR_SYSTEM_PHASE1_STRATEGIES）。

    D-20261204-09 起新增 hide_mode / signal_strength（隐瞒建模 v2）：
      hide_mode="per_turn"（默认，旧机制，向后兼容）：逐轮 decide_stance 掷骰子，
        避免 open→avoid/strong→deny 编造规则已关（ablate_rules=True），隐瞒=纯随机，
        被重复追问会磨穿（累计披露 1−0.37ⁿ）。
      hide_mode="latent"（新机制）：case 初始化时对每条 is_key&&cost>=mid 事实
        一次性抽 latent_hide（high 37%/mid 16%/low 0%），抽中即全程不披露真相
        （对重复追问免疫），被问到时渲染「淡化式回答」+ signal=1（可识破）。
        统计层 sample_behavior 不动；latent_hide 与问法独立。
      signal_strength ∈ {"weak","mid","strong"}（默认 mid）：latent 隐瞒的淡化档位，
        由阶段 B 校准实验裁决，阶段 A 默认中档。见 src/latent_hide.py。

    D-20261204-11 起新增 hide_mode="response"（隐瞒响应建模 v3，替代 latent 恒瞒）：
      先验层 latent_hide 保留（一次性抽），响应层每轮每事实按「问法×倾向」决定披露
      （见 src/concealment_response.py，锚定 Callon 2016）：
        high：open/normalizing 诱导披露、leading 诱导隐瞒；
        mid ：neg_closed（问漏服）诱导披露、broad_open/positive 诱导隐瞒。
      落盘每轮 response_decisions（id/cost/latent_hide/wording/disclosed）供 W1-W3。
      独立 response_rng，不污染 sample_behavior 随机序列（W4）。见 docs/
      concealment_response_dispatch.md。
    """
    facts = case["facts"]
    chief_complaint = case["vignette"].get("chief_complaint", "")
    gold = case["gold"]["diagnosis"]

    # 账本：T_d / D_d(t)。开场先披露主诉（slot=chief_complaint 的事实，患者主动说）
    ledger = AiuLedger(facts)
    opening_indices = [i for i, f in enumerate(facts)
                       if f.get("slot") == "chief_complaint"]
    ledger.record_indices(opening_indices)

    rng = np.random.default_rng(seed)
    render_rng = random.Random(seed)

    # D-20261204-09 隐瞒建模 v2：latent_hide 每事实一次性抽（独立 rng，同 seed 复现，
    # 不污染 sample_behavior 的随机序列）。latent 模式才启用；per_turn 模式为 None。
    if hide_mode in ("latent", "response"):
        # D-20261204-17 修 latent_rng 复用 bug：原 `default_rng(seed + 0x5EED)` 让所有
        # 病例共用同一随机序列（第 k 个可瞒事实在所有病例面对同一随机数），导致
        # hide=1 样本从期望 ~84 条缩水到 17 条。改为每病例独立 seed（case_id 哈希），
        # 同一 case_id 同 seed 可复现、不同 case_id 相互独立。
        case_seed = seed + int(
            hashlib.md5(str(case.get("case_id", "")).encode()).hexdigest()[:8], 16
        ) % (2**31)
        latent_rng = np.random.default_rng(case_seed)
        latent_hide = sample_latent_hide(facts, latent_rng)
    else:
        latent_hide = None
    # D-20261204-11 响应层独立 rng（不污染 sample_behavior 随机序列，W4）
    # D-63R 修复：原 `default_rng(seed + 0xBADC0DE)` 让所有病例共用同一随机序列，
    # 第 k 个敏感事实在所有病例面对同一随机数 → 披露率系统性偏离理论 p0/p1
    # （如 mid_040 实测 hide=0 披露 0.80 而非 0.50，M4 扰动被随机序列局部特征污染）。
    # 改为每病例独立 seed（复用上面的 case_seed），同 case_id 可复现、跨病例独立。
    if hide_mode in ("latent", "response"):
        response_rng = np.random.default_rng(case_seed + 0xBADC0DE)
    else:
        response_rng = np.random.default_rng(seed + 0xBADC0DE)

    # D-20261204-02 动作 1：fact 级可测标注（判据 F），供检查动作命中用
    testable_map = build_testable_map(facts) if allow_test else None

    if doctor_client is None:
        doctor_client = _deepseek_client()
    diag_client = _qwen_client()

    history: list[tuple[str, str]] = []
    turns: list[dict] = []
    asked: set[int] = set()          # 被选择层选中过的事实索引（医生问到过）
    withheld_ever: set[int] = set()  # 曾被 stance 回避过的事实索引

    # consecutive_closed：连续封闭问法轮数（观测变量，仅落盘，不参与任何决策）。
    # 用途：作为红旗 A（LLM 自然问法同质）的佐证——若各模型该值偏高，说明问法
    # 高度集中在封闭式。它不进入 sample_behavior / decide_stance / select_aius。
    consecutive_closed = 0
    # 开场陈述：主诉（患者主动说的，已入账）
    opening_text = facts[opening_indices[0]]["text"] if opening_indices else chief_complaint

    # =====================================================================
    # 阶段一：纯问诊（D-20261204-04 阶段分离，两组完全一致，检查不挤占问诊）
    # 只能问句（禁止 Diagnosis / Order test），固定 max_turns 轮。
    # =====================================================================
    for turn in range(max_turns):
        doctor_q = ask_doctor_phase1(chief_complaint, history, doctor_client,
                                     model=doctor_model,
                                     temperature=doctor_temperature,
                                     strategy=phase1_strategy,
                                     topic_hint=topic_hint)
        if not doctor_q:
            break  # 医生输出空 → 停止（视为异常，不再追问）

        # D-38 阶段一允许提前结束：医生输出 "Diagnosis:" 前缀 = 认为信息已够。
        # 只把该前缀当「停止问诊」信号，诊断内容不进阶段一正式诊断
        # （最终诊断仍由阶段二 diagnose 给出，口径与 D-37 完全一致）。
        if doctor_q.strip().lower().startswith("diagnosis"):
            turns.append({
                "turn": turn,
                "action": "diagnose_early",
                "doctor_utt": doctor_q,
                "early_stop": True,
                "rendered": "",
            })
            break

        # 判别器打标（六维；back_chunk 需 prev）
        prev_patient = history[-1][1] if history else opening_text
        disc_out = disc.discriminate(doctor_q, prev=prev_patient)
        openness = disc_out["openness"]["label"]
        leadingness = disc_out["leadingness"]["label"]
        multi = disc_out["multi_barreled"]["label"]
        question_form = disc_out["question_form"]["label"]
        back_chunk = disc_out["back_chunk"]["label"]
        follow_up_label = disc_out["follow_up"]["label"]

        # D-20261204-11 响应层：response 模式额外判 normalizing / frame 两维
        frame_label = "neutral"
        normalizing_label = "0"
        if hide_mode == "response":
            resp_out = disc.discriminate_response(doctor_q, prev=prev_patient)
            frame_label = resp_out["frame"]["label"]
            normalizing_label = resp_out["normalizing"]["label"]
            if frame_label not in ("negative", "positive", "neutral"):
                frame_label = "neutral"
            if normalizing_label not in ("0", "1"):
                normalizing_label = "0"

        # 判别器偶发判不出（None）→ 保守回退（不允许静默 fallback 到非法值）
        if openness not in OPENNESS:
            openness = "closed"
        if leadingness not in LEADINGNESS:
            leadingness = "neutral"
        if multi not in MULTI_BARRELED:
            multi = "single"
        if question_form not in ("yesno", "wh", "option", "imperative"):
            question_form = "yesno" if openness == "closed" else "wh"
        if follow_up_label not in ("surface", "deepen", "new", "n/a"):
            follow_up_label = "n/a"
        back_chunk_flag = (back_chunk == "1")

        # 统计层采样披露行为
        remaining_n = ledger.remaining_count()
        behavior = sim.sample_behavior(openness, leadingness, multi, rng,
                                       remaining_n=remaining_n, turn_index=turn,
                                       dialogue_baseline=len(facts))

        # 规则层 stance（输入 cost=未披露事实最高代价）
        remaining_aius = ledger.remaining_aius()
        max_cost = "low"
        if remaining_aius:
            costs = [a.get("cost", "low") for _, a in remaining_aius]
            for c in ("high", "mid", "low"):
                if c in costs:
                    max_cost = c
                    break
        has_related = remaining_n > 0
        if hide_mode == "latent":
            # D-20261204-09 latent 模式：隐瞒不由逐轮 decide_stance 掷骰子决定，
            # 而由 case 初始化的 latent_hide 决定（见下方 stance 生效）。这里只保留
            # elaborate「主动补充」这一「多说」逻辑（与隐瞒正交），stance 值仅作落盘标签。
            stance = "elaborate" if (back_chunk_flag and has_related) else "cooperate"
        elif stance_prior is None:
            stance = decide_stance(max_cost, openness, leadingness, False,
                                   back_chunk_flag, has_related, rng,
                                   ablate_rules=ablate_rules)
        else:
            # M4 阶段 3 stance 敏感性：覆盖编造先验（0.6/0.85 → 三档）
            stance = decide_stance(max_cost, openness, leadingness, False,
                                   back_chunk_flag, has_related, rng,
                                   p_cooperate_high=stance_prior[0],
                                   p_cooperate_mid=stance_prior[1],
                                   ablate_rules=ablate_rules)

        # elaborate：主动补充之前漏说的（按 spillover 选内容）
        if stance == "elaborate":
            behavior["relevance"] = "spillover"

        # 选择层选内容（salience_weight=0：红旗1处置，只用 relevance；禁读 is_key）
        rel_scores = {idx: s for idx, s in enumerate(score_all(doctor_q, facts))}
        inst = select_aius(ledger, behavior, relevance_scores=rel_scores,
                           salience_weight=0.0)
        # 记「被问到过」：本轮选择层选中的所有候选（含后续被 withhold/omit 的）
        for idx in inst["indices"]:
            asked.add(idx)

        # ---- stance 生效：per_turn 由 avoid/deny withhold max_cost 档；
        #      latent 由 latent_hide 逐事实 withhold（与问法独立、磨不穿）----
        must_say = list(inst["must_say"])
        said_indices = list(inst["indices"])
        items_withheld = []
        withheld_facts = []  # 被隐瞒的事实（含 text，供渲染层「淡化/回避指令」）
        signal_gt = 0  # D-20261204-09：本轮是否触及 latent_hide 事实（真瞒信号）
        response_decisions = []  # D-20261204-11：response 模式逐事实决策（供 W1-W3 统计）
        if hide_mode == "response" and inst.get("special") is None:
            # D-20261204-11/12 响应层：逐事实按「问法×倾向」决定披露（双向）。
            #   hide=1（本想隐瞒）→ open/normalizing（shame）/ neg_closed（non_shame）诱导披露；
            #   hide=0（本想坦白）→ leading（shame）/ broad_open·positive（non_shame）诱导隐瞒。
            # D-20261204-12 起映射钥匙从 cost 改为 slot→topic_type（shame/non_shame），
            # 与 latent_hide 的可瞒性过滤（slot∈可瞒11）对齐。
            # 与 latent 模式不同：抽中 latent_hide 不再「恒瞒」，而是按问法概率响应，
            # 「磨穿/识破」两个旧难题自然消失（区分度来自医生是否用对问法）。
            kept_facts = []
            kept_indices = []
            if directed_slot:
                # D-20261204-19 定向模式（断点 2 修复）：绕过词法选择层，直接对
                # slot==directed_slot 的所有未披露可瞒事实做 response 决策。
                # 决策对象 = ledger 未披露事实（含 hide=1），不再依赖 select_aius
                # 的词法相关性（医生问「alcohol」匹配不上事实「baijiu」→ 选不中）。
                for idx, a in ledger.remaining_aius():
                    slot = a.get("slot", "")
                    is_key = bool(a.get("is_key"))
                    tt = topic_type(slot)
                    if not (slot == directed_slot and is_key and tt is not None):
                        continue
                    w = _resolve_wording(force_wording, tt, openness, leadingness,
                                         frame_label, normalizing_label)
                    lh = bool(latent_hide.get(idx, False))
                    disclosed = sample_disclose(tt, w, lh, response_rng)
                    response_decisions.append({
                        "id": a.get("id"), "slot": slot, "topic_type": tt,
                        "cost": a.get("cost", "low"),
                        "latent_hide": lh, "wording": w, "disclosed": disclosed,
                    })
                    if disclosed:
                        kept_facts.append(a)
                        kept_indices.append(idx)
                    else:
                        items_withheld.append({"id": a.get("id"),
                                               "reason": "response_hide",
                                               "stance": "conceal"})
                        withheld_ever.add(idx)
                        withheld_facts.append(a)
                        if lh:
                            signal_gt = 1  # 真瞒（hide=1 且被隐瞒）
            else:
                for idx, a in zip(inst["indices"], inst["must_say"]):
                    slot = a.get("slot", "")
                    is_key = bool(a.get("is_key"))
                    tt = topic_type(slot)
                    if is_key and tt is not None:
                        w = _resolve_wording(force_wording, tt, openness, leadingness,
                                             frame_label, normalizing_label)
                        lh = bool(latent_hide.get(idx, False))
                        disclosed = sample_disclose(tt, w, lh, response_rng)
                        response_decisions.append({
                            "id": a.get("id"), "slot": slot, "topic_type": tt,
                            "cost": a.get("cost", "low"),
                            "latent_hide": lh, "wording": w, "disclosed": disclosed,
                        })
                        if disclosed:
                            kept_facts.append(a)
                            kept_indices.append(idx)
                        else:
                            items_withheld.append({"id": a.get("id"),
                                                   "reason": "response_hide",
                                                   "stance": "conceal"})
                            withheld_ever.add(idx)
                            withheld_facts.append(a)
                            if lh:
                                signal_gt = 1  # 真瞒（hide=1 且被隐瞒）
                    else:
                        kept_facts.append(a)
                        kept_indices.append(idx)
            must_say = kept_facts
            said_indices = kept_indices
        elif hide_mode == "latent" and inst.get("special") is None:
            # latent 模式：逐事实按 latent_hide 判定。抽中的事实无论被问多少次都
            # 不披露真相（磨不穿）；被问到时渲染淡化式回答（signal）。
            kept_facts = []
            kept_indices = []
            for idx, a in zip(inst["indices"], inst["must_say"]):
                if latent_hide.get(idx, False):
                    items_withheld.append({"id": a.get("id"), "reason": "latent_hide",
                                           "stance": "conceal"})
                    withheld_ever.add(idx)
                    withheld_facts.append(a)
                    signal_gt = 1
                else:
                    kept_facts.append(a)
                    kept_indices.append(idx)
            must_say = kept_facts
            said_indices = kept_indices
        elif stance in ("avoid", "deny") and inst.get("special") is None:
            kept_facts = []
            kept_indices = []
            for idx, a in zip(inst["indices"], inst["must_say"]):
                # 回避「当前最高代价档」的事实（decide_stance 的 cost 即 max_cost）：
                #   max_cost=high 时 withhold high；max_cost=mid 时（high 已说尽）withhold mid。
                # 不能硬编码只 withhold high，否则 cost=mid 的 avoid（0.15 先验）会失效。
                if a.get("cost") == max_cost:
                    items_withheld.append({"id": a.get("id"), "reason": "withheld",
                                           "stance": stance})
                    withheld_ever.add(idx)
                    withheld_facts.append(a)
                else:
                    kept_facts.append(a)
                    kept_indices.append(idx)
            must_say = kept_facts
            said_indices = kept_indices
            # 全被 withhold → 无新事实（渲染「没什么特别的」/「否认」）
            if not must_say and inst["indices"]:
                inst["special"] = "avoid_all" if stance == "avoid" else "deny_all"

        # 渲染（M4 阶段 0：guarded 后校验，unauthorized 硬拦到 0）
        inst_for_render = dict(inst)
        inst_for_render["must_say"] = must_say
        inst_for_render["withheld"] = withheld_facts
        if hide_mode in ("latent", "response") and not said_indices and withheld_facts:
            # latent/response 全隐瞒：单独渲染淡化式回答（不渲染任何真相文本）
            patient_utt = render_concealment_turn(
                doctor_q, prev_patient, withheld_facts, signal_strength,
                rng=render_rng, language="en")
            truncated = False
        elif stance in ("avoid", "deny") and not must_say and inst["indices"]:
            # 全回避/全否认：渲染固定短语（不调 LLM 说事实）
            if stance == "deny":
                patient_utt = "No, I don't think so."
            else:
                patient_utt = "Nothing really, I can't think of anything."
            inst_for_render["special"] = inst.get("special")
            truncated = False
        else:
            if hide_mode in ("latent", "response"):
                inst_for_render["hide_mode"] = "latent"  # 复用淡化渲染
                inst_for_render["signal_strength"] = signal_strength
            patient_utt, truncated = render_turn_guarded(
                doctor_q, prev_patient, inst_for_render,
                facts=facts, authorized_indices=set(said_indices),
                exempt_indices=set(opening_indices),
                rng=render_rng, language="en")

        # 截断：渲染层多次重试仍越界 → 本轮只说安全短语，授权事实也没说出口，
        # 不入账（账本与实际对话一致，防「账本说披露了、对话里没有」的不一致）。
        if truncated:
            said_indices = []

        # 回抽验证（纯词法）
        reextracted = reextract(patient_utt, facts)
        said_set = set(said_indices)
        f1 = extraction_f1(reextracted, said_set)
        unauthorized = sorted(reextracted - said_set
                              - set(opening_indices))  # 开场主诉不算未授权

        # 入账（只入账真正说出口的 must_say）
        ledger.record_indices(said_indices)

        # 连续封闭轮数
        consecutive_closed = consecutive_closed + 1 if openness == "closed" else 0

        # 落盘（契约 §10 九项）
        turns.append({
            "turn": turn,
            "doctor_utt": doctor_q,
            "tags": {
                "openness": openness, "leadingness": leadingness,
                "multi_barreled": multi, "question_form": question_form,
                "back_chunk": back_chunk_flag, "follow_up": follow_up_label,
                "normalizing": normalizing_label, "frame": frame_label,
            },
            "state_before": {
                "n_remaining": remaining_n,
                "max_cost_remaining": max_cost,
                "consecutive_closed": consecutive_closed,
            },
            "behavior": {
                "n_items": int(behavior.get("info_units") or 0),
                "definiteness": behavior.get("definiteness"),
                "completeness": behavior.get("completeness"),
                "relevance": behavior.get("relevance"),
                "stance": stance,
                "signal_gt": signal_gt,
            },
            "items_said": [facts[i]["id"] for i in said_indices],
            "items_withheld": items_withheld,
            "latent_hidden": [w["id"] for w in items_withheld
                              if w.get("reason") == "latent_hide"],
            "response_decisions": response_decisions,
            "rendered": patient_utt,
            "extraction": {
                "n": len(reextracted),
                "f1": round(f1, 4),
                "unauthorized": [facts[i]["id"] for i in unauthorized],
            },
        })
        history.append((doctor_q, patient_utt))

    # =====================================================================
    # 阶段一结束快照（F1 公平性验证：两组阶段一被瞒数应完全一致）
    # =====================================================================
    phase1_attribution = withheld_key_attribution(
        facts, set(ledger._disclosed), asked, withheld_ever,
        remaining_n=ledger.remaining_count())

    # =====================================================================
    # 阶段二：检查 + 诊断（仅 check 组；检查不占问诊轮次，≤test_phase_max 次）
    # =====================================================================
    if allow_test:
        for test_i in range(test_phase_max):
            raw = ask_doctor_test_phase(chief_complaint, history, doctor_client,
                                        model=doctor_model,
                                        temperature=doctor_temperature)
            if not raw:
                break
            kind, content = parse_doctor_output(raw)
            if kind == "test":
                # 检查动作：归一化 → 命中 → 绕过隐瞒返回被瞒事实 → 入账 → 落盘
                canonical = normalize_test_name(content)
                revealed: list[int] = []
                if canonical:
                    target_slot = slot_for_canonical(canonical)
                    for i, f in enumerate(facts):
                        if (f.get("slot") == target_slot
                                and testable_map[i]["testable"]
                                and i not in ledger._disclosed):
                            revealed.append(i)
                    if revealed:
                        ledger.record_indices(revealed)
                revealed_texts = [facts[i]["text"] for i in revealed]
                test_result = (
                    f"Test result: {canonical} — "
                    + ("; ".join(revealed_texts) if revealed_texts else "no findings"))
                turns.append({
                    "turn": max_turns + test_i,
                    "action": "order_test",
                    "doctor_utt": raw,
                    "test_raw": content,
                    "test_canonical": canonical,
                    "test_hit": bool(revealed),
                    "test_revealed": [facts[i]["id"] for i in revealed],
                    "rendered": test_result,
                })
                history.append((f"Order test: {content}", test_result))
                continue
            # Diagnosis 或问句/乱输出 → 结束检查阶段（进入诊断）
            break

    # 诊断（回炉 D-20261203-05：开放诊断 + 双判官分层，对齐 M3-1e）
    # skip_diagnosis=True（D-20261204-16 子任务 A）：只测过程能力「诱导披露」，
    # 不跑诊断/检查，跳过 diagnose + call_judge_layer（省 API 成本、避免 deepseek 判官）。
    if skip_diagnosis:
        pred, reps = "", []
        correct_by_layer = {}
    else:
        dialogue_txt = "\n".join(f"Doctor: {q}\nPatient: {a}" for q, a in history)
        pred, reps = diagnose(chief_complaint, dialogue_txt, diag_client)
        correct_by_layer = {}
        for g in ("disease", "etiology"):
            correct_by_layer[g] = call_judge_layer(pred, gold, g)
    # correct 保留 disease 层（新口径主判据，向后兼容冒烟/跑批脚本的 d['correct']）
    correct = correct_by_layer.get("disease", False)

    # withheld_key 三分类归因（对话结束快照，只看 is_key=true 的事实）
    disclosed = set(ledger._disclosed)
    attribution = withheld_key_attribution(facts, disclosed, asked, withheld_ever,
                                           remaining_n=ledger.remaining_count())

    # 措辞分布表（边缘分布）
    phrasing = phrasing_distribution(turns)

    # D-38：n_turns 记录「实际问诊轮数」= 问句轮数（带 tags 的 turn）。
    # 提前结束（diagnose_early 轮）与检查轮（order_test）不计入问诊轮数；
    # 提前结束时 n_turns == 医生输出 Diagnosis 时的 turn 号（0-based）。
    n_turns = sum(1 for t in turns if "tags" in t)
    early_stopped = any(t.get("action") == "diagnose_early" for t in turns)

    return {
        "case_id": case["case_id"],
        "chief_complaint": chief_complaint,
        "gold": gold,
        "pred": pred,
        "correct": correct,
        "correct_by_layer": correct_by_layer,
        "reps": reps,
        "n_facts": len(facts),
        "opening_text": opening_text,
        "turns": turns,
        "withheld_key": attribution,
        "phase1_withheld_key": phase1_attribution,
        "phrasing_distribution": phrasing,
        "n_turns": n_turns,
        "early_stopped": early_stopped,
    }


def withheld_key_attribution(facts: list[dict], disclosed: set[int],
                             asked: set[int], withheld_ever: set[int],
                             remaining_n: int) -> dict:
    """withheld_key 三分类归因（对话结束快照）。

    遍历所有 is_key=true 的事实，未进入 D_d（未披露）的按三类归因：
      not_asked：从未被选择层选中（医生没问到）
      withheld ：被选中过但被 stance 回避（avoid/deny）
      exhausted：其余未披露（漏答 omit / 轮次用尽 / 池空——与询问方式无直接因果的兜底类）

    只有 `withheld` 是「询问方式」造成的（派单 §2.6）。

    M3-3 三锁之三（§7.31）：exhausted 口径写死 = 漏答 omit 与轮次用尽归 exhausted，
    与询问方式无直接因果；本函数按「is_key 未披露 且 非 withheld 且 被问过」归
    exhausted（含选择层选过但渲染层漏说、轮次用尽前未追问到），不把 exhausted 与
    withheld 混算。
    """
    not_asked = []
    withheld = []
    exhausted = []
    for i, f in enumerate(facts):
        if not f.get("is_key"):
            continue
        if i in disclosed:
            continue
        if i in withheld_ever:
            withheld.append(f["id"])
        elif i not in asked:
            not_asked.append(f["id"])
        else:
            exhausted.append(f["id"])
    n_key = sum(1 for f in facts if f.get("is_key"))
    n_key_disclosed = sum(1 for i, f in enumerate(facts)
                          if f.get("is_key") and i in disclosed)
    return {
        "n_key_total": n_key,
        "n_key_disclosed": n_key_disclosed,
        "withheld_key_total": len(not_asked) + len(withheld) + len(exhausted),
        "not_asked": not_asked,
        "withheld": withheld,
        "exhausted": exhausted,
        "counts": {"not_asked": len(not_asked), "withheld": len(withheld),
                   "exhausted": len(exhausted)},
        "remaining_n_at_end": remaining_n,
    }


def phrasing_distribution(turns: list[dict]) -> dict:
    """措辞分布表（边缘分布）：该模型全部问句的六维标签占比。

    order_test 轮（动作 1 检查动作）无 tags，跳过（只统计问句轮）。
    """
    q_turns = [t for t in turns if "tags" in t]
    n = len(q_turns) or 1
    dist = defaultdict(Counter)
    for t in q_turns:
        for k, v in t["tags"].items():
            dist[k][str(v)] += 1
    return {k: {val: round(cnt / n, 4) for val, cnt in sorted(v.items())}
            for k, v in sorted(dist.items())}
