# Dataset Provenance & Limitations

## 1. UCI SMS Spam Collection (`uci_sms_spam`)
- **Source:** UCI Machine Learning Repository (`smsspamcollection.zip`)
- **License:** CC BY 4.0 (Almeida, T. & Hidalgo, J.)
- **Raw Records:** 5574
- **Scope & Limitations:** English SMS spam and legitimate ham messages collected primarily from Singapore/UK mobile users. Does not natively cover modern Indian UPI collect scams, fake KYC phishing, or job advance-fee fraud, and reflects SMS spam rather than every fraud category.

## 2. Supplementary Curated Multi-Domain Corpus (`supplementary_curated`)
- **Purpose:** Clearly labeled domain coverage examples for fake KYC, UPI PIN/collect traps, job registration-fee scams, phishing emails, investment fraud, and English/Hindi/Hinglish samples.
- **Records:** 50
- **Important Note:** These curated examples are explicitly tagged as `supplementary_curated` and are **kept separate** from the held-out UCI test split during evaluation so synthetic/curated examples are never presented as real-world fraud prevalence.

## 3. Combined Deduplicated Corpus
- **Total Unique Records:** 5207
- **Deduplication:** Exact normalized SHA-256 text hashing performed *before* train/validation/test splitting to prevent data leakage.
