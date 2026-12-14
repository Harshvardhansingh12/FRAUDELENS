# FraudLens AI — Model Card

**Model Version:** `fraudlens-tfidf-v1.1.0`  
**Selected Estimator:** `logistic_regression`  
**Trained At:** `2026-12-14T13:43:30.389701+00:00`

## Intended Use
FraudLens AI's text classifier provides a lexical & statistical scam/spam risk signal (`0.0–1.0` confidence score) as **one component** (initial heuristic weight 40%) inside the Hybrid Risk Scoring Engine alongside deterministic cybersecurity rules, URL reputation checks, and optional Google Gemini reasoning.

## Training Data & Provenance
- **UCI SMS Spam Collection (`uci_sms_spam`, CC BY 4.0):** 3077 train / 1037 validation / 1043 held-out test samples.
- **Supplementary Curated Multi-Domain Corpus (`supplementary_curated`):** 26 train / 12 held-out test samples covering fake KYC, UPI PIN traps, fake job offers, phishing emails, and English/Hindi/Hinglish samples. Kept separate from the real UCI test split.

## Observed Evaluation Metrics

### 1. UCI Held-Out Test Split (Real Public SMS Data, n=1043)
| Metric | Value |
|---|---|
| Accuracy | 0.9914 |
| Precision | 0.9932 |
| Recall | 0.9481 |
| F1-Score | 0.9701 |
| ROC-AUC | 0.9974 |
| False Positive Rate | 0.0011 |
| False Negative Rate | 0.0519 |

### 2. Supplementary Multi-Domain Test Split (Curated, n=12)
| Metric | Value |
|---|---|
| Accuracy | 0.9167 |
| Precision | 0.8889 |
| Recall | 1.0 |
| F1-Score | 0.9412 |
| ROC-AUC | 1.0 |

### 3. Multilingual Slice (Hindi / Hinglish, n=5)
- Evaluated on a small curated slice (`n=5`); ML accuracy for non-English inputs is **not broadly validated** and falls back to Gemini contextual analysis when configured.

## Known Limitations
1. **Spam vs. Fraud Distinction:** A classifier trained heavily on SMS spam cannot independently verify sender identity, live domain ownership, or novel social-engineering pretexts.
2. **Unvalidated Scores:** Raw model probabilities are heuristic confidence indicators, not calibrated probabilities of real-world fraud.
3. **Adversarial Obfuscation:** Attackers using heavy homoglyphs, image-only payloads, or unseen slang can evade statistical n-grams, which is why FraudLens combines ML with rules, OCR, URL lexical checks, and Gemini.
