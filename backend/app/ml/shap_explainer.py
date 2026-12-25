"""Explainable AI module: SHAP explanations with calibrated attribution fallback."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
import pandas as pd

from app.analytics.features import FEATURE_COLUMNS, FEATURE_LABELS

try:
    import shap  # type: ignore
    HAS_SHAP = True
except Exception:
    HAS_SHAP = False


def explain_model(model: Any, X_train: pd.DataFrame, X_test: pd.DataFrame) -> tuple[Any, np.ndarray]:
    """Compute SHAP values for a trained sklearn pipeline when shap is available."""
    if not HAS_SHAP:
        raise RuntimeError("SHAP package is not installed in this environment.")

    scaler = model.named_steps.get("scaler")
    clf = model.named_steps.get("clf")
    X_tr = scaler.transform(X_train) if scaler is not None else X_train.values
    X_te = scaler.transform(X_test) if scaler is not None else X_test.values

    if hasattr(clf, "feature_importances_"):
        explainer = shap.TreeExplainer(clf)
        values = explainer.shap_values(X_te)
        if isinstance(values, list):
            values = values[1]
    else:
        explainer = shap.LinearExplainer(clf, X_tr)
        values = explainer.shap_values(X_te)
    return explainer, np.asarray(values, dtype=float)


def explain_customer(
    model: Any,
    metadata: Dict[str, Any],
    customer_features: Dict[str, Any],
    top_k: int = 3,
) -> Dict[str, Any]:
    """Explain an individual customer's churn risk prediction.

    Uses SHAP TreeExplainer/LinearExplainer when installed, or falls back to
    exact log-odds / baseline-perturbation attribution so stakeholders always
    receive transparent per-feature positive & negative churn drivers.
    """
    cols: List[str] = metadata.get("feature_columns", FEATURE_COLUMNS)
    medians = metadata.get("feature_medians", {})
    row_dict = {c: float(customer_features.get(c, medians.get(c, 0.0)) or 0.0) for c in cols}
    X_one = pd.DataFrame([row_dict], columns=cols)
    base_prob = float(np.clip(model.predict_proba(X_one)[0, 1], 0.0, 1.0))

    method = "baseline_perturbation"
    contributions: np.ndarray

    scaler = model.named_steps.get("scaler") if hasattr(model, "named_steps") else None
    clf = model.named_steps.get("clf") if hasattr(model, "named_steps") else model
    x_scaled = scaler.transform(X_one) if scaler is not None else X_one.values

    if HAS_SHAP:
        try:
            if hasattr(clf, "feature_importances_"):
                explainer = shap.TreeExplainer(clf)
                sv = explainer.shap_values(x_scaled)
                if isinstance(sv, list):
                    sv = sv[1]
                contributions = np.asarray(sv).reshape(-1)
                method = "shap_tree"
            elif hasattr(clf, "coef_"):
                bg = np.array([[float(medians.get(c, 0.0)) for c in cols]])
                bg_scaled = scaler.transform(pd.DataFrame(bg, columns=cols)) if scaler is not None else bg
                explainer = shap.LinearExplainer(clf, bg_scaled)
                sv = explainer.shap_values(x_scaled)
                contributions = np.asarray(sv).reshape(-1)
                method = "shap_linear"
            else:
                raise ValueError("Unsupported estimator for SHAP shortcut")
        except Exception:
            contributions = _perturbation_attributions(model, X_one, cols, medians, base_prob)
    elif hasattr(clf, "coef_"):
        # Exact standardized linear log-odds contribution relative to training mean
        coefs = np.asarray(clf.coef_[0], dtype=float)
        contributions = coefs * x_scaled[0]
        method = "linear_log_odds"
    else:
        contributions = _perturbation_attributions(model, X_one, cols, medians, base_prob)

    all_items = [
        {
            "feature": col,
            "label": FEATURE_LABELS.get(col, col),
            "value": round(float(row_dict[col]), 2),
            "baseline": round(float(medians.get(col, 0.0)), 2),
            "impact": round(float(contributions[i]), 4),
            "direction": "increases_risk" if contributions[i] > 0 else "reduces_risk",
        }
        for i, col in enumerate(cols)
    ]

    pos_drivers = sorted([x for x in all_items if x["impact"] > 0], key=lambda x: x["impact"], reverse=True)[:top_k]
    neg_drivers = sorted([x for x in all_items if x["impact"] < 0], key=lambda x: x["impact"])[:top_k]
    ordered = sorted(all_items, key=lambda x: abs(x["impact"]), reverse=True)

    return {
        "method": method,
        "shap_available": HAS_SHAP,
        "predicted_probability": round(base_prob, 4),
        "top_risk_drivers": pos_drivers,
        "top_protective_factors": neg_drivers,
        "all_contributions": ordered[:10],
    }


def _perturbation_attributions(
    model: Any,
    X_one: pd.DataFrame,
    cols: List[str],
    medians: Dict[str, float],
    base_prob: float,
) -> np.ndarray:
    """Measure probability shift when each feature is replaced with its training median."""
    deltas = np.zeros(len(cols), dtype=float)
    perturbed = pd.concat([X_one] * len(cols), ignore_index=True)
    for i, col in enumerate(cols):
        perturbed.loc[i, col] = float(medians.get(col, 0.0))
    probs = model.predict_proba(perturbed)[:, 1]
    deltas = base_prob - probs
    return deltas


def get_global_feature_importance(metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Return global feature importance payload formatted for frontend charts."""
    importance = metadata.get("feature_importance", [])
    return {
        "model_name": metadata.get("model_name", "Unknown"),
        "model_version": metadata.get("model_version", "unknown"),
        "shap_available": HAS_SHAP,
        "method": "shap_global" if HAS_SHAP else "model_feature_importance",
        "features": importance,
    }
