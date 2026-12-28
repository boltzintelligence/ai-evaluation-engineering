"""Evaluation statistics and synthetic task generation.

Week 1 of the AI evaluation skills build: the statistics layer that
turns raw pass/fail results into decisions, and a synthetic data
pipeline that generates benchmark task variants and validates them
with the same hidden-test discipline used for hand-written tasks.
"""

from .stats import (
    PairedResult,
    bootstrap_ci,
    paired_comparison,
    pass_rate,
    sample_size_two_proportions,
)
from .synthetic import (
    GenerationReport,
    Rejection,
    SeedTask,
    Variant,
    generate_variants,
    validate_variant,
)

__all__ = [
    "PairedResult",
    "bootstrap_ci",
    "paired_comparison",
    "pass_rate",
    "sample_size_two_proportions",
    "GenerationReport",
    "Rejection",
    "SeedTask",
    "Variant",
    "generate_variants",
    "validate_variant",
]
