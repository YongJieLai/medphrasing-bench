"""词法回抽（纯词法，非 LLM）：事实覆盖判定 + 集合回抽 + F1。

从 `src/m3_2_harness.py` 提取（M3-2/M3-3 验证过的稳定代码），供 harness 与
renderer 共用。renderer 的「unauthorized 硬拦」（M4 阶段 0）需要同一套词法
覆盖口径，故抽到公共模块，避免两处实现漂移。

口径要点（D-20261203-02 G2 修过的三个真实 bug）：
  - 单字符字母（缩写残留 's'/'m'/'t'）不算内容词；
  - 短事实（2–4 内容词）除 unigram 覆盖外，还要求一个相邻 bigram 按序出现，
    防 unigram 碰撞假阳性；
  - 长事实（>=5 内容词）unigram 覆盖 >=0.5 即算 covered（碰撞概率低）。
"""
from __future__ import annotations

import re

from .relevance_scorer import STOPWORDS, SYNONYM_MAP

# 英文数字词 → 数字，统一「half a pack」vs「half pack」这类写法差异
_NUM = {"zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
        "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
        "fourteen": "14", "fifteen": "15", "twenty": "20", "thirty": "30",
        "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70",
        "eighty": "80", "ninety": "90"}


def normalize(text: str) -> list[str]:
    """小写、去标点、去停用词、同义词归一、数字词映射，返回内容词序列。"""
    if not text:
        return []
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    toks = []
    for t in text.split():
        if t in STOPWORDS:
            continue
        t = SYNONYM_MAP.get(t, t)
        t = _NUM.get(t, t)
        # 缩写残留（"He's"/"I'm"/"don't" → 's'/'m'/'t'/'d'）是单字符字母噪声，
        # 会污染短事实的词法覆盖判定（如 "never had seizures" 只剩 's'+'seizures'，
        # 让 's' 占 50% 权重导致误判 covered）。单字符字母一律不算内容词。
        if len(t) == 1 and t.isalpha():
            continue
        if t:
            toks.append(t)
    return toks


def fact_covered(patient_utt: str, fact_text: str) -> bool:
    """词法覆盖：一句患者发言是否「说到了」某条事实。

    防 unigram 碰撞（英文短事实尤甚）：如事实 "blood count and chemistries normal"
    的 unigram 会被 "blood pressure" + "oxygen normal" 撞出 50% 覆盖率（假阳性），
    或 "I need more than I used to just to feel anything" 会被 "used to run" +
    "feel like" 撞中。故对短事实（2–4 个内容词）在 unigram 覆盖之外，再要求至少
    一个相邻内容词对（bigram）按序出现，作短语级确认。
    """
    ft = normalize(fact_text)
    if not ft:
        return False
    ut = normalize(patient_utt)
    if not ut:
        return False
    uset = set(ut)
    hits = sum(1 for t in ft if t in uset)
    cov = hits / len(ft)
    if len(ft) == 1:
        return cov >= 1.0
    if cov < 0.5:
        return False
    if len(ft) >= 5:
        # 长事实内容词多，unigram 碰撞概率低，保留原口径
        return True
    # 短事实（2–4 词）：unigram 覆盖 + 短语确认
    ft_bigrams = set(zip(ft, ft[1:]))
    ut_bigrams = set(zip(ut, ut[1:]))
    return bool(ft_bigrams & ut_bigrams)


def reextract(patient_utt: str, facts: list[dict]) -> set[int]:
    """回抽：患者发言覆盖了哪些事实索引。"""
    return {i for i, f in enumerate(facts) if fact_covered(patient_utt, f["text"])}


def extraction_f1(reextracted: set[int], said_indices: set[int]) -> float:
    """回抽集合 vs 计划说出集合的 F1。"""
    if not reextracted and not said_indices:
        return 1.0
    inter = len(reextracted & said_indices)
    if not reextracted or not said_indices:
        return 0.0
    p = inter / len(reextracted)
    r = inter / len(said_indices)
    return 2 * p * r / (p + r) if (p + r) else 0.0
