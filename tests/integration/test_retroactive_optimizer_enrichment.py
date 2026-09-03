import json
import os

import pytest

from scripts.enrich_optimizer_history import enrich_all_studies


@pytest.mark.integration
def test_retroactive_optimizer_enrichment(tmp_path) -> None:
    """
    Verify that enrich_all_studies enriches optimizer studies
    and confirms Bayesian optimization achieves superior plateau_breadth vs Grid.
    """
    base_dir = str(tmp_path / "optimizer_results")
    os.makedirs(base_dir, exist_ok=True)

    # Create synthetic grid and bayesian study files
    grid_study = {
        "method": "grid",
        "objective": "sharpe",
        "label": "grid_alpha_study",
        "best_score": 2.0,
        "stability_score": 0.8,
        "all_results": [
            {"score": 2.0, "sharpe_ratio": 2.0},
            {"score": 1.0, "sharpe_ratio": 1.0},
            {"score": 0.5, "sharpe_ratio": 0.5},
            {"score": 0.1, "sharpe_ratio": 0.1},
        ],
        "top_candidates": [{"sharpe_ratio": 2.0}],
    }
    bayesian_study = {
        "method": "bayesian",
        "objective": "sharpe",
        "label": "bayesian_alpha_study",
        "best_score": 3.91,
        "stability_score": 0.95,
        "all_results": [
            {"score": 3.91, "sharpe_ratio": 3.91},
            {"score": 3.85, "sharpe_ratio": 3.85},
            {"score": 3.80, "sharpe_ratio": 3.80},
            {"score": 3.75, "sharpe_ratio": 3.75},
        ],
        "top_candidates": [{"sharpe_ratio": 3.91}],
    }
    third_study = {
        "method": "random",
        "objective": "sharpe",
        "label": "random_study",
        "best_score": 1.5,
        "stability_score": 0.5,
        "all_results": [{"score": 1.5, "sharpe_ratio": 1.5}],
        "top_candidates": [{"sharpe_ratio": 1.5}],
    }

    with open(
        os.path.join(base_dir, "opt_20260101_grid.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(grid_study, f)
    with open(
        os.path.join(base_dir, "opt_20260102_bayesian.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(bayesian_study, f)
    with open(
        os.path.join(base_dir, "opt_20260103_random.json"), "w", encoding="utf-8"
    ) as f:
        json.dump(third_study, f)

    count = enrich_all_studies(base_dir)
    assert count >= 3

    index_path = os.path.join(base_dir, "_index.json")
    with open(index_path, encoding="utf-8") as f:
        index_data = json.load(f)

    # Locate the 3 studies
    grid_meta = next(
        (
            m
            for m in index_data
            if m.get("method") == "grid" and "alpha" in (m.get("label") or "")
        ),
        None,
    )
    bayesian_meta = next(
        (
            m
            for m in index_data
            if m.get("method") == "bayesian" and "alpha" in (m.get("label") or "")
        ),
        None,
    )

    assert grid_meta is not None
    assert bayesian_meta is not None

    # Assert new statistical validation fields are populated in _index.json
    assert grid_meta.get("plateau_breadth") is not None
    assert bayesian_meta.get("plateau_breadth") is not None
    assert grid_meta.get("cliff_risk") is not None
    assert bayesian_meta.get("cliff_risk") is not None

    # Plateau breadth of Bayesian should exceed Grid
    assert bayesian_meta["plateau_breadth"] >= grid_meta["plateau_breadth"]
