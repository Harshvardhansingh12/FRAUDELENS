# FraudLens AI — Machine Learning Pipeline

## Reproducible Training & Evaluation Commands
```powershell
backend\.venv\Scripts\python.exe ml\datasets\prepare_datasets.py
backend\.venv\Scripts\python.exe ml\train.py
backend\.venv\Scripts\python.exe ml\evaluate.py
```

## Dataset Provenance & Leakage Prevention
1. **UCI SMS Spam Collection (`uci_sms_spam`, CC BY 4.0):** Public English SMS spam/ham dataset downloaded into `ml/datasets/raw/smsspamcollection.zip`.
2. **Supplementary Curated Multi-Domain Corpus (`supplementary_curated`):** Curated examples covering fake KYC, UPI PIN/collect scams, advance-fee job scams, phishing emails, and English/Hindi/Hinglish samples. Tagged separately and **never mixed into the held-out UCI test split**.
3. **Deduplication:** Exact normalized SHA-256 text hashing runs *before* train/validation/test splitting so duplicates cannot leak across splits (`5,207` unique combined samples).

## Feature Engineering (`ml/preprocessing/features.py`)
- Unicode NFKC normalization while preserving currency symbols (`₹`, `$`, `€`, `£`) and tokenizing URLs (`__URL__`), emails (`__EMAIL__`), and phone numbers (`__PHONE__`).
- `FeatureUnion` combining:
  - Word-level TF-IDF (1–2 n-grams, sublinear TF)
  - Character-level TF-IDF (`char_wb`, 3–5 n-grams, sublinear TF)
  - 9 scaled cybersecurity numeric signals (`url_count`, `suspicious_keyword_count`, `urgency_count`, `payment_indicator_count`, `credential_request_count`, `text_length`, `uppercase_ratio`, `digit_ratio`, `currency_symbol_count`) scaled with `MaxAbsScaler` to stay non-negative.

## Observed Model Comparison & Test Metrics (`ml/evaluation/metrics.json`)
| Model | 5-Fold CV F1 | Validation F1 | Validation ROC-AUC |
|---|---|---|---|
| **Logistic Regression (Selected)** | **0.9469** | **0.9588** | **0.9976** |
| Multinomial Naive Bayes | 0.9398 | 0.9543 | 0.9924 |
| Random Forest | 0.9090 | 0.9198 | 0.9959 |

**UCI Held-Out Test Split (`n=774`, real public SMS):**
- Accuracy: `0.9961` | Precision: `1.0000` | Recall: `0.9688` | F1-Score: `0.9841` | ROC-AUC: `1.0000`
- FPR: `0.0000` (`0/678` false positives) | FNR: `0.0312` (`3/96` false negatives)
- Confusion Matrix: `TN=678, FP=0, FN=3, TP=93`

**Supplementary Curated Test Split (`n=11`):**
- Accuracy: `0.7273` | Precision: `0.7000` | Recall: `1.0000` | F1-Score: `0.8235` | ROC-AUC: `0.9286`

See [MODEL_CARD.md](../ml/MODEL_CARD.md) for explicit scope and multilingual limitations.
