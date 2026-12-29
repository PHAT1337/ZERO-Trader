"""Expanding-window walk-forward evaluation without shuffled time splits."""

from dataclasses import dataclass
from collections.abc import Sequence

from zero_trader.intelligence.model import ProbabilityModel
from zero_trader.intelligence.training import TrainingSample


@dataclass(frozen=True, slots=True)
class FoldResult:
    train_size: int
    test_size: int
    accuracy: float
    precision: float
    recall: float
    positive_rate: float


class WalkForwardEvaluator:
    def __init__(self, initial_train_fraction: float = 0.6, folds: int = 3) -> None:
        if not 0.2 <= initial_train_fraction < 0.9:
            raise ValueError("initial_train_fraction must be in [0.2, 0.9)")
        if folds < 1:
            raise ValueError("folds must be at least 1")
        self.initial_train_fraction = initial_train_fraction
        self.folds = folds

    def evaluate(
        self, samples: Sequence[TrainingSample], model_factory
    ) -> tuple[FoldResult, ...]:
        """Fit on earlier observations and evaluate on each subsequent block."""
        if len(samples) < 10:
            raise ValueError("at least 10 chronological samples are required")
        initial = max(2, int(len(samples) * self.initial_train_fraction))
        remaining = len(samples) - initial
        if remaining < self.folds:
            raise ValueError("not enough test samples for requested folds")
        base, extra = divmod(remaining, self.folds)
        results: list[FoldResult] = []
        cursor = initial
        for fold_index in range(self.folds):
            test_size = base + (1 if fold_index < extra else 0)
            train = samples[:cursor]
            test = samples[cursor:cursor + test_size]
            model: ProbabilityModel = model_factory()
            model.fit([row.features for row in train], [row.label for row in train])
            predictions = [int(model.predict_probability(row.features) >= 0.5) for row in test]
            actual = [row.label for row in test]
            true_positive = sum(p == 1 and a == 1 for p, a in zip(predictions, actual, strict=True))
            false_positive = sum(p == 1 and a == 0 for p, a in zip(predictions, actual, strict=True))
            false_negative = sum(p == 0 and a == 1 for p, a in zip(predictions, actual, strict=True))
            accuracy = sum(p == a for p, a in zip(predictions, actual, strict=True)) / len(actual)
            precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
            recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
            results.append(FoldResult(
                len(train), len(test), accuracy, precision, recall,
                sum(actual) / len(actual),
            ))
            cursor += test_size
        return tuple(results)
