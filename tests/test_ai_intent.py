import pytest

from app.services.ai_intent import (
    INTENT_DIAGNOSIS,
    INTENT_GENERAL_KNOWLEDGE,
    INTENT_MANAGEMENT,
    INTENT_TREATMENT,
    build_intent_decision,
    classify_intent_by_rules,
    evaluate_confirmation_metrics,
    merge_intent_decisions,
    parse_intent_response,
)


def test_classify_intent_by_rules_diagnosis_sample():
    decision = classify_intent_by_rules("我家橘红树果裂了怎么办？")

    assert decision is not None
    assert decision.intent == INTENT_DIAGNOSIS
    assert decision.needs_confirmation is True
    assert decision.required_fields == ["age", "ext"]
    assert decision.optional_fields == ["image"]


def test_classify_intent_by_rules_management_sample():
    decision = classify_intent_by_rules("我家橘红树现在该不该修剪？")

    assert decision is not None
    assert decision.intent == INTENT_MANAGEMENT
    assert decision.needs_confirmation is True
    assert decision.required_fields == ["age", "ext"]
    assert decision.optional_fields == ["image"]


def test_classify_intent_by_rules_treatment_sample():
    decision = classify_intent_by_rules("我家橘红树叶子发黄，现在该打什么药？")

    assert decision is not None
    assert decision.intent == INTENT_TREATMENT
    assert decision.needs_confirmation is True
    assert decision.required_fields == ["age", "ext"]
    assert decision.optional_fields == ["image"]


def test_classify_intent_by_rules_general_knowledge_sample():
    decision = classify_intent_by_rules("橘红树裂果常见原因有哪些？")

    assert decision is not None
    assert decision.intent == INTENT_GENERAL_KNOWLEDGE
    assert decision.needs_confirmation is False
    assert decision.required_fields == []
    assert decision.optional_fields == []


def test_classify_intent_by_rules_social_message_does_not_need_confirmation():
    decision = classify_intent_by_rules("可以可以，你很棒！")

    assert decision is not None
    assert decision.intent == "off_topic"
    assert decision.needs_confirmation is False
    assert decision.required_fields == []
    assert decision.optional_fields == []


def test_parse_intent_response_returns_structured_decision():
    raw_response = '{"intent":"management","needs_confirmation":true,"reason":"需要结合树龄和近期管理情况判断。","confidence":0.88}'

    decision = parse_intent_response(raw_response)

    assert decision is not None
    assert decision.intent == INTENT_MANAGEMENT
    assert decision.needs_confirmation is True
    assert decision.reason == "需要结合树龄和近期管理情况判断。"
    assert decision.confidence == pytest.approx(0.88)
    assert decision.source == "llm"


def test_merge_intent_decisions_prefers_safer_follow_up_when_llm_underestimates_risk():
    user_message = "我家橘红树叶子发黄，现在该打什么药？"
    rule_decision = classify_intent_by_rules(user_message)
    llm_decision = build_intent_decision(
        intent=INTENT_GENERAL_KNOWLEDGE,
        needs_confirmation=False,
        reason="可以先给通用解释。",
        confidence=0.95,
        source="llm",
    )

    final_decision = merge_intent_decisions(user_message, rule_decision, llm_decision)

    assert final_decision.intent == INTENT_TREATMENT
    assert final_decision.needs_confirmation is True
    assert final_decision.required_fields == ["age", "ext"]
    assert final_decision.optional_fields == ["image"]


def test_evaluate_confirmation_metrics_counts_false_and_missed_follow_up():
    metrics = evaluate_confirmation_metrics([
        {
            "id": "diagnosis_ok",
            "expected_needs_confirmation": True,
            "predicted_needs_confirmation": True,
        },
        {
            "id": "management_missed",
            "expected_needs_confirmation": True,
            "predicted_needs_confirmation": False,
        },
        {
            "id": "general_false_follow_up",
            "expected_needs_confirmation": False,
            "predicted_needs_confirmation": True,
        },
        {
            "id": "treatment_ok",
            "expected_needs_confirmation": True,
            "predicted_needs_confirmation": True,
        },
    ])

    assert metrics["total_cases"] == 4
    assert metrics["expected_follow_up_count"] == 3
    assert metrics["expected_no_follow_up_count"] == 1
    assert metrics["false_follow_up_count"] == 1
    assert metrics["false_follow_up_rate"] == pytest.approx(1.0)
    assert metrics["missed_follow_up_count"] == 1
    assert metrics["missed_follow_up_rate"] == pytest.approx(1 / 3)
    assert metrics["weighted_risk_score"] == pytest.approx(0.75)
    assert metrics["false_follow_up_case_ids"] == ["general_false_follow_up"]
    assert metrics["missed_follow_up_case_ids"] == ["management_missed"]
