from app.services.ml_service import ml_service
from app.services.risk_engine import HybridRiskInput, compute_hybrid_risk
from app.services.rule_engine import analyze_email_rules, analyze_text_rules, analyze_upi_uri
from app.services.url_service import analyze_url_lexical


async def test_ml_inference_runs_and_differentiates():
    scam = await ml_service.predict("URGENT: Your bank KYC expired! Click link and share OTP to claim prize Rs 50000")
    legit = await ml_service.predict("Hi team, let us meet at 3 PM tomorrow in conference room B.")
    assert scam["available"] is True
    assert legit["available"] is True
    assert scam["score"] > legit["score"]


def test_hybrid_risk_engine_weight_redistribution_and_missing_components():
    # Only ML and Rule available, URL not applicable, AI missing
    out = compute_hybrid_risk(
        HybridRiskInput(ml_score=80.0, rule_score=60.0, ai_score=None, url_applicable=False)
    )
    # 0.40/(0.40+0.25)=0.6154, 0.25/(0.40+0.25)=0.3846 -> 80*0.6154 + 60*0.3846 = 72.31 -> 72
    assert out.risk_score == 72
    assert out.risk_level == "high"
    assert "ai" in out.components.missing_components
    assert out.components.analysis_coverage < 1.0


def test_hybrid_risk_insufficient_evidence_and_critical_escalation():
    insufficient = compute_hybrid_risk(HybridRiskInput(sufficient_input=False))
    assert insufficient.risk_level == "insufficient_evidence"

    escalated = compute_hybrid_risk(
        HybridRiskInput(
            ml_score=20.0,
            rule_score=40.0,
            critical_escalation=True,
            critical_reason="upi_pin_trap",
        )
    )
    assert escalated.risk_score >= 65
    assert escalated.risk_level == "high"


def test_rule_engine_modules():
    kyc = analyze_text_rules("URGENT: Your SBI KYC is expired, account will be suspended in 2 hours. Share OTP now.")
    assert kyc.score >= 50
    assert kyc.critical_escalation is True

    email = analyze_email_rules(
        subject="Verify your HDFC Netbanking immediately",
        sender="HDFC Support <support123@gmail.com>",
        reply_to="collector@evil-domain.xyz",
        body="Enter your password and OTP now.",
        headers=None,
    )
    flag_types = {f.type for f in email.red_flags}
    assert "display_name_impersonation" in flag_types
    assert "reply_to_mismatch" in flag_types
    assert any("SPF" in lim for lim in email.limitations)

    upi = analyze_upi_uri("upi://pay?pa=scammer@okaxis&pn=Cashback&am=1999&tn=Refund%20Cashback")
    assert upi["score"] >= 50


def test_url_lexical_analysis_and_https_not_proof_of_safety():
    phish_url = analyze_url_lexical("https://sbi-kyc.verify.login.top/auth?redirect=http://192.168.1.5&token=secret123")
    assert phish_url["lexical_score"] >= 60
    assert phish_url["sensitive_or_private"] is True  # token=secret123 must block VT submission
    assert any("does NOT verify site legitimacy" in ev for ev in phish_url["evidence"])
