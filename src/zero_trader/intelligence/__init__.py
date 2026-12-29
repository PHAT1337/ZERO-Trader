"""Feature engineering, supervised models, and chronological evaluation."""

from zero_trader.intelligence.features import FeatureRow, FeatureSchema, build_feature_rows
from zero_trader.intelligence.model import ProbabilityModel, SklearnProbabilityModel
from zero_trader.intelligence.training import TrainingSample, build_training_samples
from zero_trader.intelligence.strategy import MLProbabilityStrategy
from zero_trader.intelligence.regime import MarketRegime, MarketRegimeDetector, RegimeSnapshot
from zero_trader.intelligence.walk_forward import FoldResult, WalkForwardEvaluator
from zero_trader.intelligence.experiment import (
    ChronologicalExperimentResult,
    run_chronological_experiment,
)

__all__ = [
    "ChronologicalExperimentResult",
    "FeatureRow",
    "FeatureSchema",
    "FoldResult",
    "MLProbabilityStrategy",
    "MarketRegime",
    "MarketRegimeDetector",
    "RegimeSnapshot",
    "ProbabilityModel",
    "SklearnProbabilityModel",
    "TrainingSample",
    "WalkForwardEvaluator",
    "build_feature_rows",
    "build_training_samples",
    "run_chronological_experiment",
]
