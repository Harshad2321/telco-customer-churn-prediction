"""Candidate model registry for parallel Metaflow training."""

from __future__ import annotations

from typing import Any, Callable, Dict, List

from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from metaflow_pipeline.data_utils import build_preprocessor


def get_model_builders(random_state: int = 42) -> Dict[str, Callable[[], Any]]:
    """Return factory callables for ChurnIQ's candidate classifiers.

    Using callables ensures each parallel Metaflow ``foreach`` branch
    instantiates a fresh, isolated estimator with no shared mutable state.
    """
    return {
        "logistic_regression_baseline": lambda: LogisticRegression(
            max_iter=1000,
            random_state=random_state,
        ),
        "logistic_regression_balanced": lambda: LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            random_state=random_state,
        ),
        "random_forest_balanced": lambda: RandomForestClassifier(
            n_estimators=200,
            min_samples_leaf=4,
            class_weight="balanced",
            random_state=random_state,
            n_jobs=1,
        ),
        "gradient_boosting": lambda: GradientBoostingClassifier(
            n_estimators=150,
            learning_rate=0.05,
            max_depth=3,
            random_state=random_state,
        ),
    }


def list_model_names() -> List[str]:
    """Return the ordered list of candidate model keys."""
    return list(get_model_builders().keys())


def build_model_pipeline(model_name: str, random_state: int = 42) -> Pipeline:
    """Build a fresh leakage-safe preprocessing + classifier Pipeline."""
    builders = get_model_builders(random_state=random_state)
    if model_name not in builders:
        raise ValueError(
            f"Unknown model_name '{model_name}'. Available models: {sorted(builders.keys())}"
        )
    return Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("classifier", builders[model_name]()),
        ]
    )
