from dataclasses import dataclass
from typing import Dict, List, Optional

from app.schemas.scan import ComponentBreakdown, RedFlagItem, RiskLevel

DEFAULT_HEURISTIC_WEIGHTS: Dict[str, float] = {
    "ml": 0.40,
    "rule": 0.25,
    "ai": 0.25,
    "url": 0.10,
}

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3, "critical": 4}


@dataclass
class HybridRiskInput:
    ml_score: Optional[float] = None
    rule_score: Optional[float] = None
    ai_score: Optional[float] = None
    url_score: Optional[float] = None
    url_applicable: bool = False
    sufficient_input: bool = True
    critical_escalation: bool = False
    critical_reason: str = ""
    weights: Optional[Dict[str, float]] = None


@dataclass
class HybridRiskOutput:
    risk_score: int
    risk_level: RiskLevel
    components: ComponentBreakdown


def deduplicate_red_flags(flags: List[RedFlagItem]) -> List[RedFlagItem]:
    """Prevent double-counting the same indicator across rule, URL, and AI components."""
    by_type: Dict[str, RedFlagItem] = {}
    for flag in flags:
        key = flag.type.strip().lower()
        existing = by_type.get(key)
        if existing is None or SEVERITY_RANK.get(flag.severity, 0) > SEVERITY_RANK.get(existing.severity, 0):
            by_type[key] = flag
    return sorted(by_type.values(), key=lambda f: SEVERITY_RANK.get(f.severity, 0), reverse=True)


def compute_hybrid_risk(data: HybridRiskInput) -> HybridRiskOutput:
    base_weights = dict(data.weights or DEFAULT_HEURISTIC_WEIGHTS)

    applicable_keys = ["ml", "rule", "ai"]
    if data.url_applicable:
        applicable_keys.append("url")

    raw_scores: Dict[str, Optional[float]] = {
        "ml": data.ml_score,
        "rule": data.rule_score,
        "ai": data.ai_score,
        "url": data.url_score if data.url_applicable else None,
    }

    available_components = [k for k in applicable_keys if raw_scores[k] is not None]
    missing_components = [k for k in applicable_keys if raw_scores[k] is None]

    applicable_weight_sum = sum(base_weights[k] for k in applicable_keys)
    available_weight_sum = sum(base_weights[k] for k in available_components)
    analysis_coverage = round(
        (available_weight_sum / applicable_weight_sum) if applicable_weight_sum > 0 else 0.0,
        4,
    )

    if not data.sufficient_input or not available_components or available_weight_sum <= 0:
        return HybridRiskOutput(
            risk_score=0,
            risk_level="insufficient_evidence",
            components=ComponentBreakdown(
                ml_score=data.ml_score,
                rule_score=data.rule_score,
                ai_score=data.ai_score,
                url_score=data.url_score if data.url_applicable else None,
                effective_weights={},
                available_components=available_components,
                missing_components=missing_components,
                analysis_coverage=analysis_coverage,
                classification_reason=(
                    "Insufficient evidence to compute a reliable risk assessment. "
                    "Missing signals are never treated as proof of safety."
                ),
            ),
        )

    effective_weights: Dict[str, float] = {
        k: round(base_weights[k] / available_weight_sum, 4) for k in available_components
    }
    weighted_score = sum((raw_scores[k] or 0.0) * (base_weights[k] / available_weight_sum) for k in available_components)
    final_score = int(round(max(0.0, min(100.0, weighted_score))))

    reason_parts = [
        f"Heuristic weighted blend across {', '.join(available_components)} "
        f"(coverage {int(round(analysis_coverage * 100))}% of applicable checks)."
    ]

    if data.critical_escalation and final_score < 65:
        final_score = 65
        reason_parts.append(
            f"Escalated to High Risk due to critical indicator: {data.critical_reason or 'high-impact fraud pattern'}."
        )
    elif data.critical_escalation:
        reason_parts.append(f"Critical indicator confirmed: {data.critical_reason}.")

    if missing_components:
        reason_parts.append(
            f"Missing components ({', '.join(missing_components)}) were excluded and NOT treated as safety signals."
        )

    if final_score >= 60:
        risk_level: RiskLevel = "high"
    elif final_score >= 30:
        risk_level = "suspicious"
    else:
        risk_level = "low"

    return HybridRiskOutput(
        risk_score=final_score,
        risk_level=risk_level,
        components=ComponentBreakdown(
            ml_score=round(data.ml_score, 2) if data.ml_score is not None else None,
            rule_score=round(data.rule_score, 2) if data.rule_score is not None else None,
            ai_score=round(data.ai_score, 2) if data.ai_score is not None else None,
            url_score=round(data.url_score, 2) if (data.url_applicable and data.url_score is not None) else None,
            effective_weights=effective_weights,
            available_components=available_components,
            missing_components=missing_components,
            analysis_coverage=analysis_coverage,
            classification_reason=" ".join(reason_parts),
        ),
    )
