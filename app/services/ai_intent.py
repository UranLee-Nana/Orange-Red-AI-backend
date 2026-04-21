from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

INTENT_GENERAL_KNOWLEDGE = "general_knowledge"
INTENT_DIAGNOSIS = "diagnosis"
INTENT_MANAGEMENT = "management"
INTENT_TREATMENT = "treatment"
INTENT_OFF_TOPIC = "off_topic"
SUPPORTED_INTENTS = {
    INTENT_GENERAL_KNOWLEDGE,
    INTENT_DIAGNOSIS,
    INTENT_MANAGEMENT,
    INTENT_TREATMENT,
    INTENT_OFF_TOPIC,
}
FOLLOW_UP_INTENTS = {
    INTENT_DIAGNOSIS,
    INTENT_MANAGEMENT,
    INTENT_TREATMENT,
}
GENERAL_PATTERNS = (
    "什么是",
    "有哪些",
    "为什么",
    "原因",
    "介绍",
    "区别",
    "原理",
    "特点",
    "特性",
    "要点",
    "注意事项",
    "怎么理解",
    "是否会",
    "会不会",
    "一般",
    "常见",
)
SOCIAL_KEYWORDS = (
    "谢谢",
    "感谢",
    "辛苦了",
    "很棒",
    "真棒",
    "厉害",
    "牛",
    "赞",
    "不错",
    "可以可以",
    "收到",
    "明白了",
    "好的",
    "ok",
    "哈哈",
    "👌",
    "👍",
)
SPECIFIC_CONTEXT_MARKERS = (
    "我家",
    "我的",
    "我这",
    "这棵",
    "这株",
    "这片",
    "这批",
    "这园",
    "现在",
    "最近",
    "今年",
    "今天",
    "已经",
    "突然",
    "一直",
    "连续",
    "该不该",
    "要不要",
    "能不能",
    "怎么办",
    "该怎么办",
    "怎么处理",
    "怎么做",
    "如何补救",
)
DIAGNOSIS_KEYWORDS = (
    "发黄",
    "黄叶",
    "裂果",
    "果裂",
    "落果",
    "卷叶",
    "病斑",
    "烂根",
    "流胶",
    "萎蔫",
    "枯梢",
    "病虫害",
    "树势差",
    "不挂果",
    "掉叶",
    "发黑",
    "腐烂",
    "黑点",
    "斑点",
    "症状",
    "异常",
    "虫",
    "病",
)
MANAGEMENT_KEYWORDS = (
    "施肥",
    "追肥",
    "基肥",
    "修剪",
    "灌溉",
    "浇水",
    "控梢",
    "疏果",
    "保花",
    "保果",
    "采收",
    "育苗",
    "定植",
    "嫁接",
    "管理",
    "养护",
    "树势恢复",
    "春梢",
    "夏梢",
    "秋梢",
    "冬季",
    "幼树",
    "挂果期",
    "结果期",
)
TREATMENT_KEYWORDS = (
    "打药",
    "用药",
    "配药",
    "药剂",
    "农药",
    "喷药",
    "喷施",
    "防治",
    "怎么治",
    "怎么救",
    "补救",
    "处理",
    "救治",
    "打什么",
    "喷什么",
)
DOSAGE_KEYWORDS = (
    "多少",
    "几天",
    "间隔",
    "浓度",
    "兑水",
    "配比",
    "比例",
    "克",
    "毫升",
    "倍液",
    "喷几次",
    "用量",
)
AGRICULTURE_KEYWORDS = (
    "橘红",
    "橘红树",
    "果树",
    "叶片",
    "果实",
    "枝梢",
    "树龄",
    "黄叶",
    "裂果",
    "果裂",
    "落果",
    "地块",
    "种植",
    "施肥",
    "修剪",
    "打药",
    "病虫害",
)


@dataclass(slots=True)
class IntentDecision:
    intent: str
    needs_confirmation: bool
    required_fields: list[str]
    optional_fields: list[str]
    reason: str
    confidence: float
    source: str


def build_intent_decision(
    intent: str,
    needs_confirmation: bool,
    reason: str,
    confidence: float,
    source: str,
) -> IntentDecision:
    normalized_intent = intent if intent in SUPPORTED_INTENTS else INTENT_OFF_TOPIC
    required_fields, optional_fields = resolve_confirmation_fields(
        normalized_intent,
        needs_confirmation,
    )
    normalized_confidence = min(max(float(confidence), 0.0), 1.0)
    return IntentDecision(
        intent=normalized_intent,
        needs_confirmation=needs_confirmation,
        required_fields=required_fields,
        optional_fields=optional_fields,
        reason=reason.strip(),
        confidence=normalized_confidence,
        source=source,
    )


def resolve_confirmation_fields(intent: str, needs_confirmation: bool) -> tuple[list[str], list[str]]:
    if not needs_confirmation:
        return [], []
    if intent in FOLLOW_UP_INTENTS:
        return ["age", "ext"], ["image"]
    return ["age", "ext"], ["image"]


def parse_intent_response(raw_response: str) -> IntentDecision | None:
    content = raw_response.strip()
    if not content:
        return None

    fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", content, re.DOTALL)
    if fenced_match:
        json_text = fenced_match.group(1)
    else:
        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end == -1 or end < start:
            return None
        json_text = content[start:end + 1]

    try:
        data = json.loads(json_text)
    except json.JSONDecodeError:
        return None

    intent = data.get("intent")
    needs_confirmation = data.get("needs_confirmation")
    reason = str(data.get("reason") or "")
    confidence = data.get("confidence", 0.0)

    if intent not in SUPPORTED_INTENTS or not isinstance(needs_confirmation, bool):
        return None

    try:
        confidence_value = float(confidence)
    except (TypeError, ValueError):
        confidence_value = 0.0

    return build_intent_decision(
        intent=intent,
        needs_confirmation=needs_confirmation,
        reason=reason,
        confidence=confidence_value,
        source="llm",
    )


def classify_intent_by_rules(user_message: str) -> IntentDecision | None:
    text = normalize_text(user_message)
    if not text:
        return None

    has_social_signal = contains_any(text, SOCIAL_KEYWORDS)
    has_diagnosis = contains_any(text, DIAGNOSIS_KEYWORDS)
    has_management = contains_any(text, MANAGEMENT_KEYWORDS)
    has_treatment = contains_any(text, TREATMENT_KEYWORDS)
    has_dosage = contains_any(text, DOSAGE_KEYWORDS)
    has_specific_context = contains_any(text, SPECIFIC_CONTEXT_MARKERS)
    has_general_pattern = contains_any(text, GENERAL_PATTERNS)
    has_agriculture_context = contains_any(text, AGRICULTURE_KEYWORDS)

    if (
        has_social_signal
        and not has_agriculture_context
        and not has_diagnosis
        and not has_management
        and not has_treatment
        and not has_general_pattern
    ):
        return build_intent_decision(
            intent=INTENT_OFF_TOPIC,
            needs_confirmation=False,
            reason="当前消息属于夸奖、感谢或寒暄，不需要补充种植信息。",
            confidence=0.99,
            source="rule",
        )

    if has_treatment and (has_specific_context or has_dosage or has_diagnosis):
        return build_intent_decision(
            intent=INTENT_TREATMENT,
            needs_confirmation=True,
            reason="问题涉及具体处置或用药，且当前描述与现场条件强相关。",
            confidence=0.98,
            source="rule",
        )

    if has_diagnosis and has_specific_context:
        return build_intent_decision(
            intent=INTENT_DIAGNOSIS,
            needs_confirmation=True,
            reason="问题是在问当前异常症状，通常需要结合树龄、症状细节和近期管理情况判断。",
            confidence=0.96,
            source="rule",
        )

    if has_management and has_specific_context:
        return build_intent_decision(
            intent=INTENT_MANAGEMENT,
            needs_confirmation=True,
            reason="问题是在问当前管理方案，树龄、天气和近期管理动作会影响建议。",
            confidence=0.93,
            source="rule",
        )

    if has_management and has_general_pattern and not has_specific_context:
        return build_intent_decision(
            intent=INTENT_MANAGEMENT,
            needs_confirmation=False,
            reason="问题是在问通用管理要点，不依赖单棵树的现场条件也能先给原则性建议。",
            confidence=0.92,
            source="rule",
        )

    if has_agriculture_context and has_general_pattern and not has_specific_context and not has_dosage:
        return build_intent_decision(
            intent=INTENT_GENERAL_KNOWLEDGE,
            needs_confirmation=False,
            reason="问题更像通用知识或原理解释，可以先直接回答。",
            confidence=0.9,
            source="rule",
        )

    return None


def merge_intent_decisions(
    user_message: str,
    rule_decision: IntentDecision | None,
    llm_decision: IntentDecision | None,
) -> IntentDecision:
    if rule_decision is None and llm_decision is None:
        return build_intent_decision(
            intent=INTENT_MANAGEMENT,
            needs_confirmation=True,
            reason="当前问题无法被稳定识别为可直接完整回答的问题，按保守策略先补充关键信息。",
            confidence=0.2,
            source="fallback",
        )

    if rule_decision is None:
        return apply_risk_override(user_message, llm_decision)

    if llm_decision is None:
        return apply_risk_override(user_message, rule_decision)

    if rule_decision.needs_confirmation and not llm_decision.needs_confirmation and rule_decision.confidence >= 0.9:
        return build_intent_decision(
            intent=rule_decision.intent,
            needs_confirmation=True,
            reason=merge_reason(rule_decision.reason, llm_decision.reason),
            confidence=max(rule_decision.confidence, llm_decision.confidence),
            source="rule_safe_override",
        )

    if llm_decision.needs_confirmation and not rule_decision.needs_confirmation:
        if llm_decision.confidence >= 0.75 or is_high_risk_message(user_message):
            return apply_risk_override(user_message, llm_decision)

    preferred = llm_decision if llm_decision.confidence >= rule_decision.confidence else rule_decision
    return apply_risk_override(user_message, preferred)


def apply_risk_override(user_message: str, decision: IntentDecision) -> IntentDecision:
    if decision.needs_confirmation:
        return decision

    if not is_high_risk_message(user_message):
        return decision

    upgraded_intent = decision.intent
    text = normalize_text(user_message)
    if upgraded_intent not in FOLLOW_UP_INTENTS:
        if contains_any(text, TREATMENT_KEYWORDS):
            upgraded_intent = INTENT_TREATMENT
        elif contains_any(text, DIAGNOSIS_KEYWORDS):
            upgraded_intent = INTENT_DIAGNOSIS
        else:
            upgraded_intent = INTENT_MANAGEMENT

    return build_intent_decision(
        intent=upgraded_intent,
        needs_confirmation=True,
        reason=merge_reason(decision.reason, "该问题涉及具体诊断或处置，按农业安全优先策略先补充信息更稳妥。"),
        confidence=max(decision.confidence, 0.85),
        source=f"{decision.source}_risk",
    )


def is_high_risk_message(user_message: str) -> bool:
    text = normalize_text(user_message)
    return contains_any(text, DOSAGE_KEYWORDS) or (
        contains_any(text, SPECIFIC_CONTEXT_MARKERS)
        and (contains_any(text, DIAGNOSIS_KEYWORDS) or contains_any(text, TREATMENT_KEYWORDS))
    )


def evaluate_confirmation_metrics(cases: list[dict[str, Any]]) -> dict[str, Any]:
    total_cases = len(cases)
    expected_follow_up_cases = [case for case in cases if case["expected_needs_confirmation"]]
    expected_no_follow_up_cases = [case for case in cases if not case["expected_needs_confirmation"]]
    false_follow_up_cases = [
        case for case in cases
        if case["predicted_needs_confirmation"] and not case["expected_needs_confirmation"]
    ]
    missed_follow_up_cases = [
        case for case in cases
        if not case["predicted_needs_confirmation"] and case["expected_needs_confirmation"]
    ]

    false_follow_up_rate = (
        len(false_follow_up_cases) / len(expected_no_follow_up_cases)
        if expected_no_follow_up_cases else 0.0
    )
    missed_follow_up_rate = (
        len(missed_follow_up_cases) / len(expected_follow_up_cases)
        if expected_follow_up_cases else 0.0
    )

    return {
        "total_cases": total_cases,
        "expected_follow_up_count": len(expected_follow_up_cases),
        "expected_no_follow_up_count": len(expected_no_follow_up_cases),
        "false_follow_up_count": len(false_follow_up_cases),
        "false_follow_up_rate": false_follow_up_rate,
        "missed_follow_up_count": len(missed_follow_up_cases),
        "missed_follow_up_rate": missed_follow_up_rate,
        "weighted_risk_score": ((len(false_follow_up_cases) + len(missed_follow_up_cases) * 2) / total_cases) if total_cases else 0.0,
        "false_follow_up_case_ids": [case.get("id") for case in false_follow_up_cases],
        "missed_follow_up_case_ids": [case.get("id") for case in missed_follow_up_cases],
    }


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", "", text).lower()


def contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(keyword in text for keyword in keywords)


def merge_reason(left: str, right: str) -> str:
    left_text = left.strip()
    right_text = right.strip()
    if left_text and right_text and left_text != right_text:
        return f"{left_text}；{right_text}"
    return left_text or right_text
