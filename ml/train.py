"""
Reproducible ML training script for FraudLens AI.

Compares Logistic Regression, Multinomial Naive Bayes, and Random Forest
using group-aware stratified splitting so neither exact duplicates nor
near-duplicate campaign templates (cosine similarity >= 0.80 or identical
skeletons) leak across train, validation, and held-out test splits.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.sparse.csgraph import connected_components
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml.datasets.prepare_datasets import PROCESSED_DIR, prepare_all  # noqa: E402
from ml.preprocessing.features import build_feature_union  # noqa: E402

MODELS_DIR = Path(__file__).resolve().parent / "models"
EVAL_DIR = Path(__file__).resolve().parent / "evaluation"
RANDOM_SEED = 42
NEAR_DUP_THRESHOLD = 0.80


def _compute_metrics(y_true, y_pred, y_prob) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4) if len(np.unique(y_true)) > 1 else None,
    }


def _assign_near_duplicate_groups(df: pd.DataFrame, threshold: float = NEAR_DUP_THRESHOLD) -> np.ndarray:
    """Cluster near-duplicate messages (cosine >= threshold or matching skeleton) into shared groups."""
    vec = TfidfVectorizer(ngram_range=(1, 2), max_features=12000)
    X = vec.fit_transform(df["text"].tolist())
    sim = cosine_similarity(X, dense_output=False)
    adj = (sim >= threshold).astype(int)
    _, labels = connected_components(adj, directed=False, return_labels=True)

    # Also merge any rows sharing an identical skeleton_group
    if "skeleton_group" in df.columns:
        skel_to_root: dict[str, int] = {}
        parent = list(range(len(df)))

        def find(i: int) -> int:
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        label_to_first: dict[int, int] = {}
        for idx, lbl in enumerate(labels):
            if lbl in label_to_first:
                union(label_to_first[lbl], idx)
            else:
                label_to_first[lbl] = idx

        for idx, skel in enumerate(df["skeleton_group"].tolist()):
            if skel in skel_to_root:
                union(skel_to_root[skel], idx)
            else:
                skel_to_root[skel] = idx

        return np.array([find(i) for i in range(len(df))])
    return labels


def _group_stratified_split(df: pd.DataFrame, groups: np.ndarray, n_splits: int = 5):
    sgkf = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=RANDOM_SEED)
    folds = list(sgkf.split(df["text"], df["label"], groups))
    # Use fold 0 (~20%) as held-out test, fold 1 (~20%) as validation, remaining (~60%) as train
    test_idx = folds[0][1]
    val_idx = folds[1][1]
    train_idx = np.setdiff1d(np.arange(len(df)), np.concatenate([test_idx, val_idx]))
    return train_idx, val_idx, test_idx


def main() -> None:
    dataset_path = prepare_all()
    df = pd.read_csv(dataset_path)
    uci_df = df[df["source"] == "uci_sms_spam"].reset_index(drop=True)
    supp_df = df[df["source"] == "supplementary_curated"].reset_index(drop=True)

    # Group-aware split on UCI dataset to prevent near-duplicate campaign leakage
    uci_groups = _assign_near_duplicate_groups(uci_df)
    uci_train_idx, uci_val_idx, uci_test_idx = _group_stratified_split(uci_df, uci_groups, n_splits=5)

    uci_train = uci_df.iloc[uci_train_idx].reset_index(drop=True)
    uci_val = uci_df.iloc[uci_val_idx].reset_index(drop=True)
    uci_test = uci_df.iloc[uci_test_idx].reset_index(drop=True)

    # Group-aware split on supplementary corpus
    supp_groups = _assign_near_duplicate_groups(supp_df, threshold=0.85)
    supp_train_idx, supp_val_idx, supp_test_idx = _group_stratified_split(supp_df, supp_groups, n_splits=4)
    supp_train = supp_df.iloc[supp_train_idx].reset_index(drop=True)
    supp_val = supp_df.iloc[supp_val_idx].reset_index(drop=True)
    supp_test = supp_df.iloc[supp_test_idx].reset_index(drop=True)

    # Verify zero group overlap across UCI train/val/test
    assert set(uci_groups[uci_train_idx]).isdisjoint(set(uci_groups[uci_test_idx]))
    assert set(uci_groups[uci_val_idx]).isdisjoint(set(uci_groups[uci_test_idx]))

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    uci_train.to_csv(PROCESSED_DIR / "uci_train.csv", index=False)
    uci_test.to_csv(PROCESSED_DIR / "uci_test.csv", index=False)
    supp_test.to_csv(PROCESSED_DIR / "supplementary_test.csv", index=False)

    train_df = pd.concat([uci_train, supp_train], ignore_index=True).sample(frac=1.0, random_state=RANDOM_SEED)
    val_df = pd.concat([uci_val, supp_val], ignore_index=True)

    X_train = train_df["text"].tolist()
    y_train = train_df["label"].to_numpy()
    train_groups = _assign_near_duplicate_groups(train_df)

    X_val = val_df["text"].tolist()
    y_val = val_df["label"].to_numpy()

    candidates = {
        "logistic_regression": LogisticRegression(
            C=2.0,
            max_iter=1500,
            class_weight="balanced",
            random_state=RANDOM_SEED,
        ),
        "multinomial_nb": MultinomialNB(alpha=0.5),
        "random_forest": RandomForestClassifier(
            n_estimators=160,
            max_depth=40,
            class_weight="balanced",
            random_state=RANDOM_SEED,
            n_jobs=-1,
        ),
    }

    sgkf_cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=RANDOM_SEED)
    comparison = {}
    fitted_pipelines = {}

    for name, estimator in candidates.items():
        cv_scores = []
        for tr_i, va_i in sgkf_cv.split(X_train, y_train, train_groups):
            fold_pipe = Pipeline([("features", build_feature_union()), ("classifier", estimator)])
            fold_pipe.fit([X_train[i] for i in tr_i], y_train[tr_i])
            preds = fold_pipe.predict([X_train[i] for i in va_i])
            cv_scores.append(f1_score(y_train[va_i], preds, zero_division=0))

        pipe = Pipeline([
            ("features", build_feature_union()),
            ("classifier", estimator),
        ])
        pipe.fit(X_train, y_train)
        val_pred = pipe.predict(X_val)
        val_prob = pipe.predict_proba(X_val)[:, 1]
        val_metrics = _compute_metrics(y_val, val_pred, val_prob)
        cv_mean = float(np.mean(cv_scores))
        cv_std = float(np.std(cv_scores))
        comparison[name] = {
            "cv_f1_mean": round(cv_mean, 4),
            "cv_f1_std": round(cv_std, 4),
            "validation": val_metrics,
        }
        fitted_pipelines[name] = pipe
        print(f"[{name}] Group-CV F1={cv_mean:.4f} (+/- {cv_std:.4f}) | Val F1={val_metrics['f1_score']:.4f} | Val AUC={val_metrics['roc_auc']}")

    best_name = max(
        comparison.keys(),
        key=lambda k: (
            comparison[k]["validation"]["f1_score"],
            comparison[k]["cv_f1_mean"],
            comparison[k]["validation"]["roc_auc"] or 0.0,
        ),
    )
    best_pipeline = fitted_pipelines[best_name]
    print(f"Selected final model: {best_name}")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)

    artifact = {
        "pipeline": best_pipeline,
        "model_version": "fraudlens-tfidf-v1.1.0",
        "selected_model": best_name,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "random_seed": RANDOM_SEED,
        "split_strategy": f"StratifiedGroupKFold with cosine>={NEAR_DUP_THRESHOLD} and skeleton clustering",
        "train_size": len(train_df),
        "uci_train_size": len(uci_train),
        "uci_val_size": len(uci_val),
        "uci_test_size": len(uci_test),
        "supplementary_train_size": len(supp_train),
        "supplementary_test_size": len(supp_test),
        "validation_comparison": comparison,
        "known_limitations": [
            "Primary benchmark comes from UCI SMS Spam Collection (English SMS); spam is not identical to every fraud type.",
            "Hindi and Hinglish samples have limited labeled test coverage and rely on Gemini contextual analysis when configured.",
        ],
    }

    model_path = MODELS_DIR / "scam_classifier.joblib"
    joblib.dump(artifact, model_path)
    print(f"Saved trained model artifact to {model_path}")

    with (EVAL_DIR / "validation_comparison.json").open("w", encoding="utf-8") as f:
        json.dump(comparison, f, indent=2)


if __name__ == "__main__":
    main()
