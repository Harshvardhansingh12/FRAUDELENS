import asyncio
import logging
import sys
from pathlib import Path
from typing import Any, Dict, Optional

import joblib

from app.config import get_settings

logger = logging.getLogger(__name__)


class MLService:
    def __init__(self) -> None:
        self._artifact: Optional[Dict[str, Any]] = None
        self._load_error: Optional[str] = None
        self._loaded = False

    def load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        settings = get_settings()
        model_path = Path(settings.ML_MODEL_PATH).resolve()

        # Ensure repository root is importable so custom ml.preprocessing.features resolves cleanly
        repo_root = Path(__file__).resolve().parents[3]
        if str(repo_root) not in sys.path:
            sys.path.insert(0, str(repo_root))

        if not model_path.exists():
            self._load_error = f"ML model artifact not found at {model_path}"
            logger.warning(self._load_error)
            return

        try:
            # Only load trusted local artifact path configured by server settings
            artifact = joblib.load(model_path)
            if not isinstance(artifact, dict) or "pipeline" not in artifact:
                raise ValueError("Invalid model artifact structure.")
            self._artifact = artifact
            self._load_error = None
            logger.info(
                "Loaded ML artifact version=%s model=%s",
                artifact.get("model_version"),
                artifact.get("selected_model"),
            )
        except Exception as exc:
            self._load_error = f"Failed to load ML model: {exc}"
            logger.exception("Failed to load ML model artifact")

    @property
    def is_available(self) -> bool:
        if not self._loaded:
            self.load()
        return self._artifact is not None

    def info(self) -> Dict[str, Any]:
        if not self._loaded:
            self.load()
        if not self._artifact:
            return {
                "available": False,
                "model_version": "unavailable",
                "selected_model": None,
                "error": self._load_error,
            }
        return {
            "available": True,
            "model_version": self._artifact.get("model_version", "unknown"),
            "selected_model": self._artifact.get("selected_model", "unknown"),
            "trained_at": self._artifact.get("trained_at"),
            "train_size": self._artifact.get("train_size"),
            "known_limitations": self._artifact.get("known_limitations", []),
        }

    def _predict_sync(self, text: str, language: str = "en") -> Dict[str, Any]:
        if not self._loaded:
            self.load()
        if not self._artifact:
            return {
                "available": False,
                "probability": None,
                "score": None,
                "predicted_label": None,
                "model_version": "unavailable",
                "limitations": [self._load_error or "Local ML model unavailable."],
            }

        pipeline = self._artifact["pipeline"]
        proba = float(pipeline.predict_proba([text])[0][1])
        score = round(proba * 100.0, 2)
        predicted_label = "scam_or_spam" if proba >= 0.5 else "likely_benign"
        limitations = [
            "ML classifier scores lexical/n-gram patterns trained primarily on English SMS spam plus curated multi-domain scam examples; scores are uncalibrated heuristics."
        ]
        if language in ("hi", "hinglish"):
            limitations.append(
                f"ML performance on '{language}' inputs has only limited validation coverage; interpret alongside rule checks and AI analysis."
            )
        return {
            "available": True,
            "probability": round(proba, 4),
            "score": score,
            "predicted_label": predicted_label,
            "model_version": self._artifact.get("model_version", "unknown"),
            "selected_model": self._artifact.get("selected_model", "unknown"),
            "limitations": limitations,
        }

    async def predict(self, text: str, language: str = "en") -> Dict[str, Any]:
        return await asyncio.to_thread(self._predict_sync, text, language)


ml_service = MLService()
