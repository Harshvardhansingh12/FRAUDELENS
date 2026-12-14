from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Scan, User
from app.schemas.scan import RedFlagItem, ScanResultResponse, ScanType
from app.services.gemini_service import analyze_with_gemini
from app.services.ml_service import ml_service
from app.services.risk_engine import HybridRiskInput, compute_hybrid_risk, deduplicate_red_flags
from app.services.rule_engine import analyze_email_rules, analyze_text_rules, analyze_upi_uri
from app.services.url_service import analyze_url_lexical, lookup_virustotal_reputation
from app.utils.sanitizer import sanitize_preview, sanitize_url_for_storage


def scan_model_to_response(scan: Scan) -> ScanResultResponse:
    meta = scan.analysis_metadata or {}
    comp = meta.get("components", {})
    return ScanResultResponse(
        id=scan.id,
        saved=True,
        scan_type=scan.scan_type,  # type: ignore[arg-type]
        sanitized_input=scan.sanitized_input,
        risk_score=scan.risk_score,
        risk_level=scan.risk_level,  # type: ignore[arg-type]
        scam_category=scan.scam_category,
        ml_prediction=meta.get("ml_prediction"),
        components={
            "ml_score": scan.ml_score,
            "rule_score": scan.rule_score,
            "ai_score": scan.ai_score,
            "url_score": scan.url_score,
            "effective_weights": comp.get("effective_weights", {}),
            "available_components": comp.get("available_components", []),
            "missing_components": comp.get("missing_components", []),
            "analysis_coverage": comp.get("analysis_coverage", 0.0),
            "classification_reason": comp.get("classification_reason", ""),
        },
        red_flags=[RedFlagItem(**rf) for rf in (scan.red_flags or [])],
        highlighted_phrases=meta.get("highlighted_phrases", []),
        explanation=scan.explanation,
        recommended_actions=scan.recommendations or [],
        available_evidence=meta.get("available_evidence", []),
        limitations=meta.get("limitations", []),
        url_reputation=meta.get("url_reputation"),
        ocr_metadata=meta.get("ocr_metadata"),
        qr_payload=meta.get("qr_payload"),
        degraded_modes=meta.get("degraded_modes", []),
        model_version=scan.model_version,
        created_at=scan.created_at,
    )


async def execute_analysis_pipeline(
    *,
    db: AsyncSession,
    user: User,
    scan_type: ScanType,
    raw_text: str,
    sanitized_display_input: str,
    rule_result_override=None,
    primary_url: Optional[str] = None,
    ocr_metadata: Optional[Dict[str, Any]] = None,
    qr_payload: Optional[Dict[str, Any]] = None,
    extra_red_flags: Optional[List[RedFlagItem]] = None,
    extra_limitations: Optional[List[str]] = None,
    extra_recommendations: Optional[List[str]] = None,
    save_history_override: Optional[bool] = None,
    use_external_ai_override: Optional[bool] = None,
    language_override: Optional[str] = None,
    sufficient_input: bool = True,
) -> ScanResultResponse:
    prefs = user.preferences
    language = language_override or (prefs.language if prefs else "en")
    allow_external = (
        use_external_ai_override
        if use_external_ai_override is not None
        else (prefs.allow_external_ai if prefs else False)
    )
    should_save = (
        save_history_override
        if save_history_override is not None
        else (prefs.save_scan_history if prefs else False)
    )

    degraded_modes: List[str] = []
    limitations: List[str] = list(extra_limitations or [])
    available_evidence: List[str] = []

    # 1. Rule engine
    rule_res = rule_result_override or analyze_text_rules(raw_text, scan_type=scan_type)
    red_flags: List[RedFlagItem] = list(rule_res.red_flags) + list(extra_red_flags or [])
    highlighted_phrases = list(rule_res.highlighted_phrases)
    available_evidence.extend(rule_res.evidence)
    limitations.extend(rule_res.limitations)
    recommendations = list(rule_res.recommendations) + list(extra_recommendations or [])

    # 2. ML inference (skip when insufficient text e.g. empty OCR / undecoded QR)
    ml_pred: Optional[Dict[str, Any]] = None
    ml_score: Optional[float] = None
    model_version = "unavailable"
    if sufficient_input and len(raw_text.strip()) >= 5:
        ml_pred = await ml_service.predict(raw_text, language=language)
        if ml_pred.get("available"):
            ml_score = float(ml_pred["score"])
            model_version = str(ml_pred.get("model_version", "unknown"))
            available_evidence.append(
                f"Local ML model ({ml_pred.get('selected_model')}) predicted {ml_pred.get('predicted_label')} ({ml_score:.1f}/100)."
            )
            limitations.extend(ml_pred.get("limitations", []))
        else:
            degraded_modes.append("ml_model_unavailable")
            limitations.extend(ml_pred.get("limitations", []))
    else:
        limitations.append("Insufficient text content for local ML classification.")

    # 3. URL lexical + VirusTotal reputation when URL is present
    urls_to_check: List[str] = []
    if primary_url:
        urls_to_check.append(primary_url)
    elif rule_res.extracted_urls:
        urls_to_check.extend(rule_res.extracted_urls[:1])

    url_applicable = len(urls_to_check) > 0
    url_score: Optional[float] = None
    url_reputation: Optional[Dict[str, Any]] = None
    if url_applicable:
        target_url = urls_to_check[0]
        lexical = analyze_url_lexical(target_url)
        vt_res = await lookup_virustotal_reputation(target_url, db, allow_external=allow_external)
        url_reputation = {
            "lexical": lexical["features"],
            "lexical_score": lexical["lexical_score"],
            "virustotal": vt_res,
        }
        red_flags.extend(lexical["red_flags"])
        available_evidence.extend(lexical["evidence"])

        if vt_res.get("checked") and vt_res.get("reputation_score") is not None:
            vt_score = float(vt_res["reputation_score"])
            url_score = round((lexical["lexical_score"] * 0.5) + (vt_score * 0.5), 2)
            available_evidence.append(
                f"VirusTotal reported {vt_res.get('malicious_votes', 0)} malicious and "
                f"{vt_res.get('suspicious_votes', 0)} suspicious engine detections."
            )
            if vt_res.get("malicious_votes", 0) >= 2:
                red_flags.append(
                    RedFlagItem(
                        type="virustotal_malicious_consensus",
                        evidence=f"{vt_res['malicious_votes']} engines flagged URL",
                        severity="critical",
                        source="virustotal",
                        description="Multiple security vendors flagged this URL as malicious.",
                    )
                )
        else:
            url_score = lexical["lexical_score"]
            if vt_res.get("status", "").startswith("degraded") or vt_res.get("status", "").startswith("vt_"):
                degraded_modes.append("virustotal_unavailable")
            if vt_res.get("reason"):
                limitations.append(str(vt_res["reason"]))
        limitations.append("URL analysis is lexical/reputation-based only; FraudLens AI never fetches or executes suspicious URLs.")

    # 4. Gemini contextual reasoning (with PII redaction & user consent)
    ai_score: Optional[float] = None
    ai_explanation = ""
    ai_category = None
    if sufficient_input and len(raw_text.strip()) >= 5:
        gemini_res = await analyze_with_gemini(
            raw_text,
            scan_type=scan_type,
            language=language,
            allow_external=allow_external,
            user_key=str(user.id),
        )
        if gemini_res.available and gemini_res.analysis:
            ga = gemini_res.analysis
            ai_score = float(ga.risk_score)
            ai_explanation = ga.explanation
            ai_category = ga.scam_category
            for ind in ga.risk_indicators:
                red_flags.append(
                    RedFlagItem(
                        type=ind.type,
                        evidence=ind.evidence or "AI contextual cue",
                        severity=ind.severity,
                        source="gemini_ai",
                        description="Identified by Gemini contextual reasoning.",
                    )
                )
            recommendations.extend(ga.recommended_actions)
            limitations.extend(ga.limitations)
            available_evidence.append(f"Gemini contextual analysis scored risk at {ai_score:.0f}/100 ({ga.scam_category}).")
        else:
            if gemini_res.status != "consent_not_granted":
                degraded_modes.append(f"gemini_{gemini_res.status}")
            if gemini_res.error:
                limitations.append(gemini_res.error)

    # 5. Deduplicate red flags & compute transparent hybrid risk score
    deduped_flags = deduplicate_red_flags(red_flags)
    critical_escalation = rule_res.critical_escalation or any(rf.severity == "critical" for rf in deduped_flags)
    critical_reason = rule_res.critical_reason or (
        "Critical indicator flagged by security components." if critical_escalation else ""
    )

    hybrid = compute_hybrid_risk(
        HybridRiskInput(
            ml_score=ml_score,
            rule_score=rule_res.score if sufficient_input else None,
            ai_score=ai_score,
            url_score=url_score,
            url_applicable=url_applicable,
            sufficient_input=sufficient_input,
            critical_escalation=critical_escalation,
            critical_reason=critical_reason,
        )
    )

    scam_category = rule_res.scam_category
    if scam_category == "legitimate" and ai_category and ai_category not in ("legitimate", "unknown") and hybrid.risk_score >= 30:
        scam_category = ai_category
    if hybrid.risk_level == "insufficient_evidence":
        scam_category = "insufficient_evidence"

    # Build explanation
    if hybrid.risk_level == "insufficient_evidence":
        explanation = (
            "Analysis could not be completed reliably because insufficient readable content or payload was extracted. "
            "Do not treat an incomplete scan as safe."
        )
    elif ai_explanation:
        explanation = ai_explanation
    elif deduped_flags:
        top_desc = "; ".join(rf.description for rf in deduped_flags[:3] if rf.description)
        explanation = f"Local cybersecurity analysis detected {len(deduped_flags)} indicator(s): {top_desc}"
    else:
        explanation = (
            "No common scam signatures or coercive indicators were matched by local rules and ML analysis. "
            "However, low-risk findings are not a guarantee of safety—always verify requests via official channels."
        )

    limitations.append(
        "Scores reflect heuristic signal fusion, not a calibrated probability of fraud or guarantee of safety."
    )

    now = datetime.now(timezone.utc)
    clean_limitations = list(dict.fromkeys(limitations))
    clean_recommendations = list(dict.fromkeys(recommendations))
    clean_evidence = list(dict.fromkeys(available_evidence))
    clean_degraded = list(dict.fromkeys(degraded_modes))

    saved_id = None
    if should_save:
        scan_row = Scan(
            user_id=user.id,
            scan_type=scan_type,
            sanitized_input=sanitized_display_input,
            risk_score=hybrid.risk_score,
            risk_level=hybrid.risk_level,
            scam_category=scam_category,
            ml_score=hybrid.components.ml_score,
            rule_score=hybrid.components.rule_score,
            ai_score=hybrid.components.ai_score,
            url_score=hybrid.components.url_score,
            explanation=explanation,
            red_flags=[rf.model_dump() for rf in deduped_flags],
            recommendations=clean_recommendations,
            analysis_metadata={
                "components": hybrid.components.model_dump(),
                "highlighted_phrases": highlighted_phrases,
                "available_evidence": clean_evidence,
                "limitations": clean_limitations,
                "url_reputation": url_reputation,
                "ocr_metadata": ocr_metadata,
                "qr_payload": qr_payload,
                "ml_prediction": ml_pred,
                "degraded_modes": clean_degraded,
            },
            model_version=model_version,
            created_at=now,
        )
        db.add(scan_row)
        await db.commit()
        await db.refresh(scan_row)
        saved_id = scan_row.id

    return ScanResultResponse(
        id=saved_id,
        saved=bool(saved_id),
        scan_type=scan_type,
        sanitized_input=sanitized_display_input,
        risk_score=hybrid.risk_score,
        risk_level=hybrid.risk_level,
        scam_category=scam_category,
        ml_prediction=ml_pred,
        components=hybrid.components,
        red_flags=deduped_flags,
        highlighted_phrases=highlighted_phrases,
        explanation=explanation,
        recommended_actions=clean_recommendations,
        available_evidence=clean_evidence,
        limitations=clean_limitations,
        url_reputation=url_reputation,
        ocr_metadata=ocr_metadata,
        qr_payload=qr_payload,
        degraded_modes=clean_degraded,
        model_version=model_version,
        created_at=now,
    )
