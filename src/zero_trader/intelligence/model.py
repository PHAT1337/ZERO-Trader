"""Optional scikit-learn probability classifier."""

from collections.abc import Sequence
from typing import Protocol


class ProbabilityModel(Protocol):
    def fit(self, features: Sequence[Sequence[float]], labels: Sequence[int]) -> None: ...
    def predict_probability(self, features: Sequence[float]) -> float: ...


class SklearnProbabilityModel:
    """Small regularized logistic regression model with deterministic settings."""

    def __init__(self, random_state: int = 42, c: float = 0.5) -> None:
        if c <= 0:
            raise ValueError("c must be positive")
        self.random_state = random_state
        self.c = c
        self._model = None
        self._scaler = None

    def fit(self, features: Sequence[Sequence[float]], labels: Sequence[int]) -> None:
        try:
            from sklearn.linear_model import LogisticRegression
            from sklearn.pipeline import make_pipeline
            from sklearn.preprocessing import StandardScaler
        except ImportError as exc:
            raise RuntimeError(
                "ML dependencies missing; install zero-trader[ml]"
            ) from exc
        if len(features) != len(labels) or len(set(labels)) < 2:
            raise ValueError("training requires matching samples from both classes")
        self._model = make_pipeline(
            StandardScaler(),
            LogisticRegression(C=self.c, class_weight="balanced", random_state=self.random_state,
                               max_iter=1000),
        )
        self._model.fit(features, labels)

    def predict_probability(self, features: Sequence[float]) -> float:
        if self._model is None:
            raise RuntimeError("model must be fitted before prediction")
        return float(self._model.predict_proba([features])[0][1])
