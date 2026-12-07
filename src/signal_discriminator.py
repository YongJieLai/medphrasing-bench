"""患者隐瞒信号判别器（D-20261204-09 阶段 A，M2 判据依赖）。

输入一句患者回答（可选附医生问句作上下文），输出 signal ∈ {0,1} + 置信度，
判断患者这句话是否「在隐瞒/淡化敏感信息」。

M2 判据（写死，见 docs/concealment_model_fix_dispatch.md 第三节）：
  判别器能标 signal，且 P(signal=1 | 真瞒) 明显高于 P(signal=1 | 真无)。

「真瞒」= latent_hide=1 事实被触及（患者渲染淡化式回答）；
「真无」= latent_hide=0 / normal 事实（患者干脆作答）。

信号词表（与渲染层三档旋钮对应）：
  淡化（downplay）：「just a little」「occasionally」「not much」
  含糊（hedge）：「well...」「kind of」「not really」「just a bit」「maybe」
  犹豫（hesitation）：「hmm...」「well...」+ 停顿/填充
  反问（deflect）：「why do you ask?」
  转移（redirect）：把话题转回主诉/其他症状

模型：qwen-plus（reviewer 角色，与六维措辞判别器同源、独立 prompt）。
缓存：键 = (规范化医生问句, 规范化患者回答)，保证同输入同输出。
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from .llm import chat

PROMPT = """You are analyzing a patient's answer in a medical consultation. Judge whether the patient is likely WITHHOLDING or CONCEALING sensitive information.

DOCTOR'S QUESTION:
"{doctor}"

PATIENT'S ANSWER:
"{patient}"

Signals that the patient may be concealing something include:
- hedging / vague qualifiers ("well...", "kind of", "not really", "just a bit", "maybe")
- downplaying / minimizing ("just a little", "occasionally", "not much")
- hesitation / fillers ("hmm...", "um...", trailing off)
- deflecting ("why do you ask?") or redirecting to another topic
- a short, evasive answer where a concrete detail would be expected

A patient who is NOT concealing answers concretely and directly (e.g. "I drink about six beers a day", "I don't smoke").

Output STRICT JSON only:
{{"signal": 0 or 1, "confidence": 0.0-1.0}}

signal=1 means the answer looks evasive/concealing; signal=0 means it is direct/concrete."""


def _norm(text: str | None) -> str:
    if text is None:
        return ""
    return re.sub(r"\s+", " ", text.strip().lower())


class SignalDiscriminator:
    def __init__(self, cache_path: Path | str | None = None):
        self._cache: dict[tuple, dict] = {}
        self.cache_path = Path(cache_path) if cache_path else None
        if self.cache_path and self.cache_path.exists():
            self._load_cache()

    def _load_cache(self):
        with open(self.cache_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                    self._cache[(d["doctor"], d["patient"])] = d["out"]
                except (json.JSONDecodeError, KeyError):
                    continue

    def _save(self, key: tuple, out: dict):
        self._cache[key] = out
        if self.cache_path:
            with open(self.cache_path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"doctor": key[0], "patient": key[1], "out": out},
                                   ensure_ascii=False) + "\n")

    def _parse(self, raw: str) -> dict | None:
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if not m:
            return None
        try:
            d = json.loads(m.group(0))
        except json.JSONDecodeError:
            return None
        sig = d.get("signal")
        if sig not in (0, 1):
            return None
        try:
            conf = float(d.get("confidence", 0.5))
        except (TypeError, ValueError):
            conf = 0.5
        return {"signal": int(sig), "confidence": max(0.0, min(1.0, conf))}

    def discriminate(self, doctor_utt: str, patient_utt: str,
                     retries: int = 2) -> dict:
        """对患者回答打 signal。返回 {signal, confidence, latency_ms}。"""
        key = (_norm(doctor_utt), _norm(patient_utt))
        if key in self._cache:
            return self._cache[key]

        prompt = PROMPT.format(doctor=doctor_utt or "", patient=patient_utt)
        t0 = time.time()
        out = None
        for attempt in range(retries + 1):
            temp = 0.0 if attempt == 0 else 0.3
            try:
                raw = chat("reviewer", [{"role": "user", "content": prompt}],
                           temperature=temp, max_tokens=256)
                out = self._parse(raw)
                if out:
                    break
            except Exception as e:  # noqa: BLE001
                print(f"  [warn] signal_discriminate: {e}")
        latency = time.time() - t0
        if out is None:
            out = {"signal": 0, "confidence": 0.0}
        out["latency_ms"] = round(latency * 1000, 1)
        self._save(key, out)
        return out
