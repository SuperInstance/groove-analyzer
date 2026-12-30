"""Regression tests for the genre-fit collapse (every genre matching "Funk").

Background
----------
`extract_microtiming` measures an onset's deviation from the nearest grid
line.  When the grid is finer than the groove's own timing spread, a
deviation larger than half the grid spacing is snapped to the neighbouring
grid line: the measured deviation folds back into a narrow band, the fitted
deadband epsilon shrinks, and every genre ends up inside the same epsilon
band -- so `_match_genre` answers "Funk" for all of them.

These tests pin the per-genre fits (distinct epsilon, correct genre match,
coverage) for the synthetic corpus and for the MIDI corpus shipped in
`examples/`, and they check that the published report in `report/` still
agrees with a fresh run of the code.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest

from groove_analyzer.deadband_groove import fit_deadband, prove_groove_is_deadband
from groove_analyzer.genres import GENRE_PROFILES, synthesize_groove
from groove_analyzer.microtiming import extract_microtiming

REPO_ROOT = Path(__file__).resolve().parents[1]

# Genres ordered by increasing nominal deadband width.
GENRE_ORDER = ["EDM", "Funk", "Hip-hop", "Latin", "Jazz"]

# The shipped corpus: examples/<genre>_groove.mid
CORPUS_FILES = {
    "EDM": "edm_groove.mid",
    "Funk": "funk_groove.mid",
    "Hip-hop": "hip_hop_groove.mid",
    "Jazz": "jazz_groove.mid",
    "Latin": "latin_groove.mid",
}


def _canonical_genres() -> list[str]:
    """Genre names as held in GENRE_PROFILES."""
    return list(GENRE_PROFILES.keys())


@pytest.fixture(scope="module")
def genre_fits(tmp_path_factory: pytest.TempPathFactory) -> dict:
    """Fit every genre once, on the library-default 16th-note grid."""
    tmp_path = tmp_path_factory.mktemp("genre_fits")
    fits: dict = {}
    for genre in GENRE_PROFILES:
        path = tmp_path / f"{genre}.mid"
        synthesize_groove(genre, bars=8, seed=42, output_path=path)
        timing = extract_microtiming(path)
        fits[genre] = (timing, fit_deadband(timing))
    return fits


def _load_compare_genres() -> ModuleType:
    """Import the shipped genre-comparison example as a module."""
    path = REPO_ROOT / "examples" / "compare_genres.py"
    spec = importlib.util.spec_from_file_location("compare_genres_example", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------------------
# Synthetic corpus
# ---------------------------------------------------------------------------

def test_every_genre_matches_itself(genre_fits: dict) -> None:
    """Each genre's fitted deadband must map back to that genre."""
    for genre, (_timing, fit) in genre_fits.items():
        assert fit.genre_match == genre, (
            f"{genre}: genre_match={fit.genre_match!r} "
            f"(epsilon={fit.epsilon_ms:.2f} ms)"
        )


def test_fitted_epsilons_are_distinct(genre_fits: dict) -> None:
    """The five genres must not collapse onto one epsilon / one genre."""
    epsilons = {genre: fit.epsilon_ms for genre, (_t, fit) in genre_fits.items()}
    assert len(set(epsilons.values())) == len(epsilons), (
        f"fitted epsilons collapsed: {epsilons}"
    )

    ordered = [genre_fits[g][1].epsilon_ms for g in GENRE_ORDER]
    assert ordered == sorted(ordered), (
        f"fitted epsilons are not ordered by genre width: "
        f"{dict(zip(GENRE_ORDER, ordered))}"
    )


def test_fitted_epsilons_land_in_genre_ranges(genre_fits: dict) -> None:
    """Each fitted epsilon must fall inside its declared genre range."""
    for genre, (_timing, fit) in genre_fits.items():
        lo, hi = GENRE_PROFILES[genre].epsilon_range
        assert lo * 0.5 <= fit.epsilon_ms <= hi * 2.0, (
            f"{genre}: epsilon={fit.epsilon_ms:.2f} outside [{lo}, {hi}]"
        )


def test_coverage_is_reported_per_genre(genre_fits: dict) -> None:
    """Every genre must report its own (high) coverage."""
    for genre, (_timing, fit) in genre_fits.items():
        assert fit.coverage >= 0.85, (
            f"{genre}: coverage={fit.coverage:.3f} below 0.85"
        )
        assert fit.anomaly_rate == 0.0, (
            f"{genre}: anomaly_rate={fit.anomaly_rate:.3f} (expected 0.0)"
        )

    # The published numbers, one per genre: none of them may be shared.
    coverages = {genre: round(fit.coverage, 3) for genre, (_t, fit) in genre_fits.items()}
    assert coverages["EDM"] == 1.0
    assert coverages["Jazz"] == 0.957
    assert coverages["Funk"] == 0.901
    assert coverages["Hip-hop"] == 0.901
    assert coverages["Latin"] == 0.924


def test_proof_is_consistent_with_fit(genre_fits: dict) -> None:
    """prove_groove_is_deadband() must report the same genre as fit_deadband()."""
    for genre, (timing, fit) in genre_fits.items():
        proof = prove_groove_is_deadband(timing)
        assert proof["genre_match"] == genre
        assert proof["epsilon_ms"] == fit.epsilon_ms
        assert proof["coverage"] == fit.coverage
        assert proof["genre_coherence"] > 0.5, (
            f"{genre}: genre_coherence={proof['genre_coherence']:.3f}"
        )


# ---------------------------------------------------------------------------
# Shipped MIDI corpus
# ---------------------------------------------------------------------------

def test_shipped_corpus_matches_its_genre() -> None:
    """The MIDI files in examples/ must still fit their own genre."""
    matches = {}
    for genre, filename in CORPUS_FILES.items():
        path = REPO_ROOT / "examples" / filename
        assert path.exists(), f"missing corpus file: {path}"
        fit = fit_deadband(extract_microtiming(path))
        matches[genre] = fit.genre_match
        assert fit.genre_match == genre, (
            f"{filename}: genre_match={fit.genre_match!r} "
            f"(epsilon={fit.epsilon_ms:.2f} ms)"
        )

    assert len(set(matches.values())) == len(matches), (
        f"corpus genre matches collapsed: {matches}"
    )


# ---------------------------------------------------------------------------
# Shipped example scripts
# ---------------------------------------------------------------------------

def test_compare_genres_example_distinguishes_genres() -> None:
    """examples/compare_genres.py must report one distinct genre per row."""
    module = _load_compare_genres()
    rows = module.compare_genres(bars=4, seed=42)

    assert len(rows) == len(GENRE_PROFILES)
    matches = [row["genre_match"] for row in rows]
    assert sorted(matches) == sorted(_canonical_genres()), (
        f"example reported wrong genre matches: {matches}"
    )
    assert len(set(matches)) == len(matches), (
        f"example collapsed every genre onto one match: {matches}"
    )

    epsilons = [row["epsilon_ms"] for row in rows]
    assert len(set(epsilons)) == len(epsilons), (
        f"example fitted equal epsilons for every genre: {epsilons}"
    )
    for row in rows:
        assert row["coverage"] >= 0.85, (
            f"{row['genre']}: coverage={row['coverage']:.3f} below 0.85"
        )


def test_no_shipped_script_uses_an_aliased_grid() -> None:
    """No shipped script may ask for a grid finer than the 16th-note grid.

    grid_division=16 is a 32nd-note grid: its half-spacing (15.6-20.8 ms
    across the genre tempo range) is smaller than the genre epsilons, so
    deviations alias and the fitted deadband collapses.
    """
    offenders = []
    for path in sorted((REPO_ROOT / "examples").glob("*.py")):
        if "grid_division=16" in path.read_text(encoding="utf-8"):
            offenders.append(path.name)
    assert not offenders, f"scripts using an aliasing grid_division: {offenders}"


# ---------------------------------------------------------------------------
# Published report
# ---------------------------------------------------------------------------

def test_published_report_distinguishes_genres() -> None:
    """report/report.json must not claim a single genre for all genres."""
    report_path = REPO_ROOT / "report" / "report.json"
    if not report_path.exists():  # pragma: no cover - report is committed
        pytest.skip("report/report.json is not present")

    report = json.loads(report_path.read_text(encoding="utf-8"))
    matches = [data["deadband_fit"]["genre_match"] for data in report.values()]
    assert sorted(matches) == sorted(_canonical_genres()), (
        f"published report collapses onto one genre: {matches}"
    )
    assert len(set(matches)) == len(matches)


def test_published_report_matches_a_fresh_run(genre_fits: dict) -> None:
    """The committed report must agree with a fresh run of the current code."""
    report_path = REPO_ROOT / "report" / "report.json"
    if not report_path.exists():  # pragma: no cover - report is committed
        pytest.skip("report/report.json is not present")

    report = json.loads(report_path.read_text(encoding="utf-8"))
    for genre, (_timing, fit) in genre_fits.items():
        published = report[genre]["deadband_fit"]
        assert published["genre_match"] == fit.genre_match
        assert published["epsilon_ms"] == pytest.approx(fit.epsilon_ms, abs=0.01)
        assert published["coverage"] == pytest.approx(fit.coverage, abs=1e-3)
