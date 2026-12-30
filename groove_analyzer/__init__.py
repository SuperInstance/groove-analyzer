"""Groove Analyzer — prove groove = deadband funnel."""

__version__ = "0.2.0"

from .deadband_groove import (
    DeadbandFit,
    EnsembleFunnel,
    PlayerState,
    build_funnel,
    fit_deadband,
    prove_groove_is_deadband,
)
from .exceptions import (
    GrooveAnalysisError,
    InvalidGrooveError,
)
from .genres import (
    GENRE_PROFILES,
    GenreProfile,
    generate_all_genre_examples,
    synthesize_groove,
)
from .microtiming import (
    GrooveTiming,
    OnsetEvent,
    TimingClass,
    TrackTiming,
    extract_microtiming,
)
from .visualize import (
    plot_deadband_funnel,
    plot_groove_comparison,
)

__all__ = [
    "GENRE_PROFILES",
    "DeadbandFit",
    "EnsembleFunnel",
    # Genres
    "GenreProfile",
    # Exceptions
    "GrooveAnalysisError",
    "GrooveTiming",
    "InvalidGrooveError",
    "OnsetEvent",
    "PlayerState",
    "TimingClass",
    "TrackTiming",
    "build_funnel",
    # Microtiming
    "extract_microtiming",
    # Deadband
    "fit_deadband",
    "generate_all_genre_examples",
    # Visualize
    "plot_deadband_funnel",
    "plot_groove_comparison",
    "prove_groove_is_deadband",
    "synthesize_groove",
]
