"""
Retroactively enriches historical optimization study files in data/optimizer_results/
with Deflated Sharpe Ratio (DSR), candidate Probabilistic Sharpe Ratio (PSR),
Plateau Breadth, and Parameter Cliff Risk.
"""

import json
import logging
import os
import sys
from typing import Any

from filelock import FileLock

from src.backtest.metrics import PerformanceMetrics
from src.backtest.result_store import _DecimalEncoder, _sanitize_floats

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("enrich_history")


def enrich_study(file_path: str) -> dict[str, Any]:
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)

    all_results = data.get("all_results", [])
    best_score = float(data.get("best_score", 0.0) or 0.0)
    stability = data.get("stability_score")
    stability_score = float(stability) if stability is not None else None

    # 1. Global Plateau Breadth
    scores = [
        float(r.get("score", -999.0)) for r in all_results if r.get("score") is not None
    ]
    plateau_breadth = (
        PerformanceMetrics.plateau_breadth(scores, best_score, threshold_ratio=0.5)
        if scores
        else 0.0
    )

    # 2. Local Cliff Risk
    cliff_risk = (
        PerformanceMetrics.cliff_risk(stability_score)
        if stability_score is not None
        else None
    )

    # 3. Trial Sharpe Ratios & Study-level DSR
    trial_sharpes = [
        float(r["sharpe_ratio"])
        for r in all_results
        if r.get("sharpe_ratio") is not None and r["sharpe_ratio"] > -900.0
    ]

    top_candidates = data.get("top_candidates", [])
    best_sr = (
        float(top_candidates[0].get("sharpe_ratio", 0.0))
        if top_candidates
        else (trial_sharpes[0] if trial_sharpes else 0.0)
    )

    # Standard 3y observation count T=756 (3 * 252 days) if not explicitly tracked
    T = 756
    dsr, _, dsr_pval = PerformanceMetrics.deflated_sharpe_ratio(
        observed_sharpe=best_sr,
        all_trial_sharpes=trial_sharpes,
        n_observations=T,
        skewness=0.0,
        kurtosis=3.0,
    )

    # 4. Candidate-level PSR
    for cand in top_candidates:
        c_sr = float(cand.get("sharpe_ratio", 0.0) or 0.0)
        c_psr = PerformanceMetrics.probabilistic_sharpe_ratio(
            observed_sharpe=c_sr,
            benchmark_sharpe=0.0,
            n_observations=T,
            skewness=0.0,
            kurtosis=3.0,
        )
        cand["probabilistic_sharpe_ratio"] = round(c_psr, 4)

    data["deflated_sharpe_ratio"] = round(dsr, 4)
    data["dsr_p_value"] = round(dsr_pval, 4)
    data["plateau_breadth"] = plateau_breadth
    data["cliff_risk"] = cliff_risk
    data["top_candidates"] = top_candidates

    sanitized = _sanitize_floats(data)
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(sanitized, f, cls=_DecimalEncoder, indent=2, ensure_ascii=False)

    from typing import cast

    return cast(dict[str, Any], sanitized)


def enrich_all_studies(base_dir: str = "data/optimizer_results") -> int:
    if not os.path.exists(base_dir):
        logger.warning(f"Directory {base_dir} does not exist.")
        return 0

    index_path = os.path.join(base_dir, "_index.json")
    lock_path = os.path.join(base_dir, "_index.json.lock")

    count = 0
    with FileLock(lock_path):
        existing_index = []
        if os.path.exists(index_path):
            try:
                with open(index_path, encoding="utf-8") as f:
                    existing_index = json.load(f)
            except Exception:
                existing_index = []

        index_by_id = {item.get("id"): item for item in existing_index if "id" in item}

        for filename in sorted(os.listdir(base_dir)):
            if filename.startswith("opt_") and filename.endswith(".json"):
                full_path = os.path.join(base_dir, filename)
                logger.info(f"Enriching: {filename}")
                enriched = enrich_study(full_path)
                result_id = filename[:-5]

                meta = index_by_id.get(result_id, {})
                meta["id"] = result_id
                meta["saved_at"] = meta.get("saved_at") or enriched.get("saved_at", "")
                meta["label"] = enriched.get("label") or meta.get("label")
                meta["method"] = enriched.get("method", "opt")
                meta["objective"] = enriched.get("objective", "sharpe")
                meta["best_score"] = enriched.get("best_score", 0.0)
                meta["best_params"] = enriched.get("best_params", {})
                meta["total_combinations_tested"] = enriched.get(
                    "total_combinations_tested", 0
                )
                meta["execution_time_seconds"] = round(
                    float(enriched.get("execution_time_seconds", 0.0) or 0.0), 2
                )
                meta["p_value"] = enriched.get("p_value")
                meta["is_statistically_significant"] = enriched.get(
                    "is_statistically_significant"
                )
                meta["stability_score"] = enriched.get("stability_score")
                meta["deflated_sharpe_ratio"] = enriched.get("deflated_sharpe_ratio")
                meta["dsr_p_value"] = enriched.get("dsr_p_value")
                meta["plateau_breadth"] = enriched.get("plateau_breadth")
                meta["cliff_risk"] = enriched.get("cliff_risk")
                meta["top_candidates_count"] = len(enriched.get("top_candidates", []))
                meta["funds"] = (
                    enriched.get("request_params", {}).get("funds_to_trade", [])
                    if isinstance(enriched.get("request_params"), dict)
                    else []
                )
                meta["file_size_kb"] = round(os.path.getsize(full_path) / 1024, 1)

                index_by_id[result_id] = meta
                count += 1

        new_index = sorted(
            list(index_by_id.values()),
            key=lambda x: x.get("saved_at", ""),
            reverse=True,
        )
        with open(index_path, "w", encoding="utf-8") as f:
            json.dump(_sanitize_floats(new_index), f, indent=2, ensure_ascii=False)

    logger.info(f"Successfully enriched {count} optimizer study files.")
    return count


if __name__ == "__main__":
    dir_path = sys.argv[1] if len(sys.argv) > 1 else "data/optimizer_results"
    enrich_all_studies(dir_path)
