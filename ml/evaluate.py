"""
Evaluation script for FraudLens AI ML pipeline.

Evaluates the saved model artifact on:
1) Held-out UCI SMS Spam Collection test split (pure public data)
2) Held-out supplementary multi-domain scam test split (clearly separated)
3) Multilingual Hindi/Hinglish slice (with sample size disclosure)

Generates ml/evaluation/metrics.json, ml/evaluation/confusion_matrix.png,
and ml/MODEL_CARD.md with actual observed metrics.
"""

import json
import sys
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.datasets.prepare_datasets import PROCESSED_DIR  # noqa: E402

MODELS_DIR = Path(__file__).resolve().parent / "models"
EVAL_DIR = Path(__file__).resolve().parent / "evaluation"


def _evaluate_split(pipeline, df: pd.DataFrame) -> dict:
    if df.empty:
        return {"sample_count": 0}
    texts = df["text"].tolist()
    y_true = df["label"].to_numpy()
    y_pred = pipeline.predict(texts)
    y_prob = pipeline.predict_proba(texts)[:, 1]
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]
    fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    fnr = fn / (fn + tp) if (fn + tp) > 0 else 0.0
    roc_auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else None
    return {
        "sample_count": int(len(df)),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(roc_auc, 4) if roc_auc is not None else None,
        "false_positive_rate": round(float(fpr), 4),
        "false_negative_rate": round(float(fnr), 4),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }


def _plot_confusion_matrices(uci_res: dict, supp_res: dict, out_path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    fig.patch.set_facecolor("#080D18")

    panels = [
        ("UCI Held-Out Test (Real SMS)", uci_res.get("confusion_matrix")),
        ("Supplementary Fraud Test (Curated)", supp_res.get("confusion_matrix")),
    ]
    for ax, (title, cm_dict) in zip(axes, panels):
        ax.set_facecolor("#111827")
        if not cm_dict:
            ax.set_title(title, color="#F8FAFC")
            continue
        mat = np.array([[cm_dict["tn"], cm_dict["fp"]], [cm_dict["fn"], cm_dict["tp"]]])
        ax.imshow(mat, cmap="YlGnBu")
        ax.set_title(title, color="#F8FAFC", fontsize=11, pad=10)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred Legit", "Pred Scam/Spam"], color="#CBD5E1", fontsize=9)
        ax.set_yticklabels(["True Legit", "True Scam/Spam"], color="#CBD5E1", fontsize=9)
        for i in range(2):
            for j in range(2):
                val = mat[i, j]
                color = "#080D18" if val > mat.max() * 0.5 else "#F8FAFC"
                ax.text(j, i, str(val), ha="center", va="center", color=color, fontsize=13, fontweight="bold")

    plt.tight_layout()
    fig.savefig(out_path, dpi=150, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    model_path = MODELS_DIR / "scam_classifier.joblib"
    if not model_path.exists():
        raise FileNotFoundError(f"Trained model not found at {model_path}. Run ml/train.py first.")

    artifact = joblib.load(model_path)
    pipeline = artifact["pipeline"]

    uci_train = pd.read_csv(PROCESSED_DIR / "uci_train.csv") if (PROCESSED_DIR / "uci_train.csv").exists() else pd.DataFrame()
    uci_test = pd.read_csv(PROCESSED_DIR / "uci_test.csv")
    supp_test = pd.read_csv(PROCESSED_DIR / "supplementary_test.csv")
    multilingual_test = supp_test[supp_test["language"].isin(["hi", "hinglish"])]

    # Audit cross-split near-duplicate overlap (cosine >= 0.80) between uci_train and uci_test
    cross_split_near_dups = 0
    if not uci_train.empty and not uci_test.empty:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        vec = TfidfVectorizer(ngram_range=(1, 2), max_features=12000)
        X_tr = vec.fit_transform(uci_train["text"].tolist())
        X_te = vec.transform(uci_test["text"].tolist())
        max_sims = cosine_similarity(X_te, X_tr).max(axis=1)
        cross_split_near_dups = int((max_sims >= 0.80).sum())

    uci_metrics = _evaluate_split(pipeline, uci_test)
    uci_metrics["cross_split_near_duplicates_ge_0_80"] = cross_split_near_dups
    supp_metrics = _evaluate_split(pipeline, supp_test)
    multilingual_metrics = _evaluate_split(pipeline, multilingual_test)

    metrics_payload = {
        "model_version": artifact["model_version"],
        "selected_model": artifact["selected_model"],
        "trained_at": artifact["trained_at"],
        "validation_comparison": artifact["validation_comparison"],
        "uci_held_out_test": uci_metrics,
        "supplementary_fraud_test": supp_metrics,
        "multilingual_slice_test": {
            **multilingual_metrics,
            "disclosure": "Small curated sample size; not statistically validated across broad Hindi/Hinglish fraud distributions.",
        },
    }

    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    metrics_path = EVAL_DIR / "metrics.json"
    with metrics_path.open("w", encoding="utf-8") as f:
        json.dump(metrics_payload, f, indent=2)

    cm_path = EVAL_DIR / "confusion_matrix.png"
    _plot_confusion_matrices(uci_metrics, supp_metrics, cm_path)

    model_card = f"""# FraudLens AI — Model Card

**Model Version:** `{artifact['model_version']}`  
**Selected Estimator:** `{artifact['selected_model']}`  
**Trained At:** `{artifact['trained_at']}`

## Intended Use
FraudLens AI's text classifier provides a lexical & statistical scam/spam risk signal (`0.0–1.0` confidence score) as **one component** (initial heuristic weight 40%) inside the Hybrid Risk Scoring Engine alongside deterministic cybersecurity rules, URL reputation checks, and optional Google Gemini reasoning.

## Training Data & Provenance
- **UCI SMS Spam Collection (`uci_sms_spam`, CC BY 4.0):** {artifact['uci_train_size']} train / {artifact['uci_val_size']} validation / {artifact['uci_test_size']} held-out test samples.
- **Supplementary Curated Multi-Domain Corpus (`supplementary_curated`):** {artifact['supplementary_train_size']} train / {artifact['supplementary_test_size']} held-out test samples covering fake KYC, UPI PIN traps, fake job offers, phishing emails, and English/Hindi/Hinglish samples. Kept separate from the real UCI test split.

## Observed Evaluation Metrics

### 1. UCI Held-Out Test Split (Real Public SMS Data, n={uci_metrics['sample_count']})
| Metric | Value |
|---|---|
| Accuracy | {uci_metrics['accuracy']} |
| Precision | {uci_metrics['precision']} |
| Recall | {uci_metrics['recall']} |
| F1-Score | {uci_metrics['f1_score']} |
| ROC-AUC | {uci_metrics['roc_auc']} |
| False Positive Rate | {uci_metrics['false_positive_rate']} |
| False Negative Rate | {uci_metrics['false_negative_rate']} |

### 2. Supplementary Multi-Domain Test Split (Curated, n={supp_metrics['sample_count']})
| Metric | Value |
|---|---|
| Accuracy | {supp_metrics['accuracy']} |
| Precision | {supp_metrics['precision']} |
| Recall | {supp_metrics['recall']} |
| F1-Score | {supp_metrics['f1_score']} |
| ROC-AUC | {supp_metrics['roc_auc']} |

### 3. Multilingual Slice (Hindi / Hinglish, n={multilingual_metrics.get('sample_count', 0)})
- Evaluated on a small curated slice (`n={multilingual_metrics.get('sample_count', 0)}`); ML accuracy for non-English inputs is **not broadly validated** and falls back to Gemini contextual analysis when configured.

## Known Limitations
1. **Spam vs. Fraud Distinction:** A classifier trained heavily on SMS spam cannot independently verify sender identity, live domain ownership, or novel social-engineering pretexts.
2. **Unvalidated Scores:** Raw model probabilities are heuristic confidence indicators, not calibrated probabilities of real-world fraud.
3. **Adversarial Obfuscation:** Attackers using heavy homoglyphs, image-only payloads, or unseen slang can evade statistical n-grams, which is why FraudLens combines ML with rules, OCR, URL lexical checks, and Gemini.
"""
    (Path(__file__).resolve().parent / "MODEL_CARD.md").write_text(model_card, encoding="utf-8")
    print(f"Saved evaluation metrics to {metrics_path}, confusion matrix to {cm_path}, and MODEL_CARD.md")


if __name__ == "__main__":
    main()
