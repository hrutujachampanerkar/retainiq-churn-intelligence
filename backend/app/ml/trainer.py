"""Churn ML model trainer comparing LogisticRegression, RandomForest, and GradientBoosting."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.analytics.features import FEATURE_COLUMNS, FEATURE_LABELS
from app.core.config import settings


def _evaluate_binary(y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray) -> Dict[str, Any]:
    roc_auc = float(roc_auc_score(y_true, y_prob)) if len(np.unique(y_true)) > 1 else 0.5
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist()
    fpr, tpr, _ = roc_curve(y_true, y_prob) if len(np.unique(y_true)) > 1 else ([0, 1], [0, 1], [1, 0])
    # Downsample ROC curve for lightweight JSON response
    idx = np.linspace(0, len(fpr) - 1, min(25, len(fpr))).astype(int)
    roc_points = [{"fpr": round(float(fpr[i]), 3), "tpr": round(float(tpr[i]), 3)} for i in idx]

    return {
        "roc_auc": round(roc_auc, 4),
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
        "confusion_matrix": cm,
        "roc_curve": roc_points,
    }


def _extract_feature_importance(model: Pipeline, feature_names: List[str]) -> List[Dict[str, Any]]:
    estimator = model.named_steps["clf"]
    if hasattr(estimator, "feature_importances_"):
        raw = np.asarray(estimator.feature_importances_, dtype=float)
    elif hasattr(estimator, "coef_"):
        raw = np.abs(np.asarray(estimator.coef_[0], dtype=float))
    else:
        raw = np.ones(len(feature_names), dtype=float)

    total = raw.sum() if raw.sum() > 0 else 1.0
    norm = raw / total
    items = [
        {
            "feature": name,
            "label": FEATURE_LABELS.get(name, name),
            "importance": round(float(norm[i]), 4),
            "raw_weight": round(float(raw[i]), 4),
        }
        for i, name in enumerate(feature_names)
    ]
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items


def train_churn_model(
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_train: pd.Series,
    y_test: pd.Series,
    save_path: str | Path | None = None,
    observation_date: str | None = None,
    horizon_days: int = 90,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Train 3 candidate classifiers, select best by ROC-AUC, and persist artifact."""
    candidates = {
        "LogisticRegression": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]),
        "RandomForest": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", RandomForestClassifier(
                n_estimators=180,
                max_depth=10,
                min_samples_leaf=8,
                class_weight="balanced_subsample",
                random_state=42,
                n_jobs=-1,
            )),
        ]),
        "GradientBoosting": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", GradientBoostingClassifier(
                n_estimators=160,
                learning_rate=0.06,
                max_depth=3,
                subsample=0.85,
                random_state=42,
            )),
        ]),
    }

    results: Dict[str, Any] = {}
    best_name = None
    best_auc = -1.0
    best_model = None

    for name, pipe in candidates.items():
        pipe.fit(X_train, y_train)
        y_prob = pipe.predict_proba(X_test)[:, 1]
        y_pred = (y_prob >= 0.5).astype(int)
        metrics = _evaluate_binary(y_test.values, y_pred, y_prob)
        results[name] = metrics
        if metrics["roc_auc"] > best_auc:
            best_auc = metrics["roc_auc"]
            best_name = name
            best_model = pipe

    assert best_name is not None and best_model is not None

    # Save training baselines for explainability fallback & drift context
    feature_means = X_train.mean().to_dict()
    feature_stds = X_train.std().replace(0, 1.0).to_dict()
    feature_medians = X_train.median().to_dict()
    importance = _extract_feature_importance(best_model, list(X_train.columns))

    trained_at = datetime.now(timezone.utc).isoformat()
    version = f"v{datetime.now(timezone.utc).strftime('%Y%m%d.%H%M%S')}"

    metadata: Dict[str, Any] = {
        "model_name": best_name,
        "model_version": version,
        "trained_at": trained_at,
        "observation_date": observation_date,
        "horizon_days": horizon_days,
        "feature_columns": list(X_train.columns),
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "churn_rate_train": round(float(y_train.mean()), 4),
        "churn_rate_test": round(float(y_test.mean()), 4),
        "best_metrics": results[best_name],
        "model_comparison": results,
        "feature_importance": importance,
        "feature_means": {k: round(float(v), 4) for k, v in feature_means.items()},
        "feature_stds": {k: round(float(v), 4) for k, v in feature_stds.items()},
        "feature_medians": {k: round(float(v), 4) for k, v in feature_medians.items()},
    }

    target_path = Path(save_path) if save_path else settings.resolve_path(settings.MODEL_PATH)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": best_model, "metadata": metadata}, target_path)

    return results, metadata


def train_from_labeled_df(
    labeled_df: pd.DataFrame,
    observation_date: str | None = None,
    horizon_days: int = 90,
    save_path: str | Path | None = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Convenience helper performing stratified 80/20 split and training."""
    X = labeled_df[FEATURE_COLUMNS].copy().fillna(0.0)
    y = labeled_df["is_churned"].astype(int)

    stratify = y if y.nunique() > 1 and y.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=stratify
    )
    return train_churn_model(
        X_train, X_test, y_train, y_test,
        save_path=save_path,
        observation_date=observation_date,
        horizon_days=horizon_days,
    )
