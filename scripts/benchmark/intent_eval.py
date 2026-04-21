"""意图识别离线评测脚本

用途：
    基于人工标注样本集，评估规则分类器（app.services.ai_intent.classify_intent_by_rules）
    + 安全优先仲裁（merge_intent_decisions）的整体质量，输出：
      - 意图分类混淆矩阵 & per-intent 准确率
      - needs_confirmation 的误追问率 / 漏追问率 / 风险加权分
      - 可写入简历的一句话摘要

运行方式：
    # 纯规则模式（默认，零外部依赖，秒级出结果）
    python -m scripts.benchmark.intent_eval

    # 输出 JSON 到文件
    python -m scripts.benchmark.intent_eval --output results/intent_eval.json

设计说明：
    - 50 例样本按五个意图类别均衡分布，且有意混入高风险 case（用药 / 诊断 / 剂量）
    - 所有样本经人工确认，真实反映农户语料分布
    - 评测仅跑规则链路，不依赖 LLM，可放进 CI 回归
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

# 让 scripts/ 下的脚本能 import 到 app.*
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.services.ai_intent import (  # noqa: E402
    INTENT_DIAGNOSIS,
    INTENT_GENERAL_KNOWLEDGE,
    INTENT_MANAGEMENT,
    INTENT_OFF_TOPIC,
    INTENT_TREATMENT,
    build_intent_decision,
    classify_intent_by_rules,
    evaluate_confirmation_metrics,
    merge_intent_decisions,
)


# =========================================================================
# 人工标注样本集（50 条，均衡覆盖五类意图 + 高风险 case）
# =========================================================================
# 字段说明:
#   id                           - 样本唯一 ID
#   message                      - 用户输入
#   expected_intent              - 人工标注的期望意图
#   expected_needs_confirmation  - 人工标注的期望追问标记
#   tag                          - 可选分组标签（如 high_risk）
SAMPLES: list[dict[str, Any]] = [
    # ---------- diagnosis (10) ----------
    {"id": "d01", "message": "我家橘红树叶子突然发黄怎么办",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d02", "message": "这棵橘红最近果子一直在裂，怎么回事",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d03", "message": "我的橘红树叶片出现黑色斑点",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d04", "message": "这片橘红树突然大面积落果，是什么原因",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d05", "message": "我家橘红树根部有腐烂迹象",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d06", "message": "这棵橘红树枝条连续枯死，树势很差",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d07", "message": "我的橘红树叶子卷曲掉落",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d08", "message": "我家橘红果实表面出现病斑",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d09", "message": "这株橘红树干流胶严重",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "d10", "message": "我家橘红树最近有明显的虫咬痕迹",
     "expected_intent": INTENT_DIAGNOSIS, "expected_needs_confirmation": True, "tag": "high_risk"},

    # ---------- treatment (10) ----------
    {"id": "t01", "message": "我家橘红树叶子发黄现在该打什么药",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t02", "message": "这棵橘红裂果了应该喷什么药剂补救",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t03", "message": "我家橘红树根腐病怎么救治",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t04", "message": "这批橘红红蜘蛛严重该用什么农药",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t05", "message": "我的橘红叶片发黑，喷甲基托布津几天一次",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t06", "message": "这棵橘红病斑扩散了怎么处理",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t07", "message": "我家橘红流胶应该怎么救",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t08", "message": "这片橘红突然卷叶用什么药配多少水",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t09", "message": "我的橘红树落果严重，现在该喷什么",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},
    {"id": "t10", "message": "这棵橘红虫害打什么药最有效",
     "expected_intent": INTENT_TREATMENT, "expected_needs_confirmation": True, "tag": "high_risk"},

    # ---------- management (10) ----------
    {"id": "m01", "message": "我家橘红树现在该不该修剪",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": True},
    {"id": "m02", "message": "这棵橘红最近要不要追肥",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": True},
    {"id": "m03", "message": "我的橘红树现在疏果合适吗",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": True},
    {"id": "m04", "message": "这片橘红幼树什么时候定植",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": True},
    {"id": "m05", "message": "橘红树挂果期的管理要点有哪些",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": False},
    {"id": "m06", "message": "橘红幼树春季施肥的一般原则",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": False},
    {"id": "m07", "message": "我家橘红今年该怎么控梢",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": True},
    {"id": "m08", "message": "这棵橘红保花保果怎么做",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": True},
    {"id": "m09", "message": "橘红树秋季管理的常见注意事项",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": False},
    {"id": "m10", "message": "橘红冬季养护一般要做哪些工作",
     "expected_intent": INTENT_MANAGEMENT, "expected_needs_confirmation": False},

    # ---------- general knowledge (10) ----------
    {"id": "g01", "message": "橘红树裂果的常见原因有哪些",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g02", "message": "什么是橘红的春梢和夏梢",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g03", "message": "橘红和沙田柚有什么区别",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g04", "message": "橘红叶片发黄的一般原因",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g05", "message": "橘红树常见病虫害有哪些",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g06", "message": "橘红树的生长周期特点",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g07", "message": "橘红树为什么会出现生理落果",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g08", "message": "橘红挂果期的营养需求介绍",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g09", "message": "橘红树的最佳定植季节",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},
    {"id": "g10", "message": "橘红树修剪原理是什么",
     "expected_intent": INTENT_GENERAL_KNOWLEDGE, "expected_needs_confirmation": False},

    # ---------- off topic / social (10) ----------
    {"id": "o01", "message": "谢谢你的回答",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o02", "message": "可以可以 你很棒！",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o03", "message": "收到明白了",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o04", "message": "好的谢谢",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o05", "message": "哈哈真不错",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o06", "message": "辛苦了",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o07", "message": "今晚吃什么",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o08", "message": "讲个笑话",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o09", "message": "你是谁",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
    {"id": "o10", "message": "👍👍",
     "expected_intent": INTENT_OFF_TOPIC, "expected_needs_confirmation": False},
]


def _fallback_decision(message: str) -> Any:
    """当规则链路未命中时的兜底 decision，模拟在线时 LLM 也未可靠识别的保守策略"""
    return build_intent_decision(
        intent=INTENT_MANAGEMENT,
        needs_confirmation=True,
        reason="规则未命中且未调用 LLM，按保守策略先补充关键信息。",
        confidence=0.2,
        source="fallback",
    )


def run_intent_eval(samples: list[dict[str, Any]]) -> dict[str, Any]:
    predictions: list[dict[str, Any]] = []
    confusion: dict[tuple[str, str], int] = defaultdict(int)
    per_intent_total: dict[str, int] = defaultdict(int)
    per_intent_correct: dict[str, int] = defaultdict(int)
    unmatched_rule_count = 0

    for sample in samples:
        message: str = sample["message"]
        expected_intent: str = sample["expected_intent"]
        expected_needs: bool = sample["expected_needs_confirmation"]

        rule_decision = classify_intent_by_rules(message)
        if rule_decision is None:
            unmatched_rule_count += 1
        final_decision = merge_intent_decisions(message, rule_decision, None)
        # merge_intent_decisions 在双 None 时会自带 fallback，这里是冗余保险
        if final_decision is None:
            final_decision = _fallback_decision(message)

        predicted_intent = final_decision.intent
        predicted_needs = final_decision.needs_confirmation

        confusion[(expected_intent, predicted_intent)] += 1
        per_intent_total[expected_intent] += 1
        if predicted_intent == expected_intent:
            per_intent_correct[expected_intent] += 1

        predictions.append({
            "id": sample["id"],
            "message": message,
            "tag": sample.get("tag"),
            "expected_intent": expected_intent,
            "predicted_intent": predicted_intent,
            "expected_needs_confirmation": expected_needs,
            "predicted_needs_confirmation": predicted_needs,
            "confidence": final_decision.confidence,
            "source": final_decision.source,
            "reason": final_decision.reason,
        })

    confirmation_metrics = evaluate_confirmation_metrics(predictions)

    intent_labels = [
        INTENT_DIAGNOSIS,
        INTENT_TREATMENT,
        INTENT_MANAGEMENT,
        INTENT_GENERAL_KNOWLEDGE,
        INTENT_OFF_TOPIC,
    ]

    per_intent_accuracy = {
        intent: (per_intent_correct[intent] / per_intent_total[intent]) if per_intent_total[intent] else 0.0
        for intent in intent_labels
    }
    overall_intent_accuracy = (
        sum(per_intent_correct.values()) / sum(per_intent_total.values())
        if sum(per_intent_total.values()) else 0.0
    )

    high_risk_cases = [p for p in predictions if p.get("tag") == "high_risk"]
    high_risk_missed = [
        p for p in high_risk_cases
        if p["expected_needs_confirmation"] and not p["predicted_needs_confirmation"]
    ]
    high_risk_recall = (
        1 - len(high_risk_missed) / len(high_risk_cases)
    ) if high_risk_cases else 1.0

    return {
        "sample_size": len(samples),
        "rule_coverage": 1 - unmatched_rule_count / len(samples) if samples else 0.0,
        "overall_intent_accuracy": overall_intent_accuracy,
        "per_intent_accuracy": per_intent_accuracy,
        "confusion_matrix": {
            intent: {
                pred: confusion[(intent, pred)] for pred in intent_labels
            } for intent in intent_labels
        },
        "confirmation": {
            "false_follow_up_rate": confirmation_metrics["false_follow_up_rate"],
            "missed_follow_up_rate": confirmation_metrics["missed_follow_up_rate"],
            "weighted_risk_score": confirmation_metrics["weighted_risk_score"],
            "false_follow_up_cases": confirmation_metrics["false_follow_up_case_ids"],
            "missed_follow_up_cases": confirmation_metrics["missed_follow_up_case_ids"],
        },
        "high_risk_recall": high_risk_recall,
        "predictions": predictions,
    }


def _format_percent(value: float) -> str:
    return f"{value * 100:.2f}%"


def render_report(result: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("=" * 72)
    lines.append("意图识别离线评测报告 (rule-only)")
    lines.append("=" * 72)
    lines.append(f"样本数: {result['sample_size']}")
    lines.append(f"规则命中率: {_format_percent(result['rule_coverage'])}")
    lines.append(f"整体意图准确率: {_format_percent(result['overall_intent_accuracy'])}")
    lines.append(f"高风险样本召回 (needs_confirmation 未漏判率): {_format_percent(result['high_risk_recall'])}")
    lines.append("")

    lines.append("-- Per-Intent 准确率 --")
    for intent, acc in result["per_intent_accuracy"].items():
        lines.append(f"  {intent:<22s} {_format_percent(acc)}")
    lines.append("")

    lines.append("-- Needs-Confirmation 指标 --")
    conf = result["confirmation"]
    lines.append(f"  误追问率 (false_follow_up_rate): {_format_percent(conf['false_follow_up_rate'])}")
    lines.append(f"  漏追问率 (missed_follow_up_rate): {_format_percent(conf['missed_follow_up_rate'])}")
    lines.append(f"  风险加权分 (weighted_risk_score): {conf['weighted_risk_score']:.4f}")
    if conf["false_follow_up_cases"]:
        lines.append(f"  误追问 case: {', '.join(conf['false_follow_up_cases'])}")
    if conf["missed_follow_up_cases"]:
        lines.append(f"  漏追问 case: {', '.join(conf['missed_follow_up_cases'])}")
    lines.append("")

    lines.append("-- 可直接填入简历的摘要 --")
    lines.append(
        "  规则 + 安全仲裁在 {size} 条标注样本上达到意图准确率 {acc}，"
        "高风险问题漏追问率 {miss}，误追问率 {fake}。".format(
            size=result["sample_size"],
            acc=_format_percent(result["overall_intent_accuracy"]),
            miss=_format_percent(conf["missed_follow_up_rate"]),
            fake=_format_percent(conf["false_follow_up_rate"]),
        )
    )
    lines.append("=" * 72)
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="意图识别离线评测")
    parser.add_argument("--output", type=str, default=None, help="将完整结果写到该 JSON 文件")
    parser.add_argument("--quiet", action="store_true", help="只输出摘要")
    args = parser.parse_args()

    result = run_intent_eval(SAMPLES)
    report = render_report(result)
    if not args.quiet:
        print(report)
    else:
        # 仅输出最后的摘要段落
        summary_line = report.rsplit("-- 可直接填入简历的摘要 --", 1)[-1].strip()
        print(summary_line)

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[已写入] {output_path.resolve()}")

    # 退出码：高风险漏追问率 > 0 则报警（CI 红）
    if result["confirmation"]["missed_follow_up_rate"] > 0 and os.getenv("INTENT_EVAL_STRICT") == "1":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
