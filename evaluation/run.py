import argparse
import json

from app.matching import MatchingEngine
from app.sample_data import SAMPLE_JOBS
from app.schemas.job import SearchRequest
from app.schemas.preferences import RemotePreference, UserPreference


def evaluate() -> dict[str, float | int]:
    engine = MatchingEngine()
    cases = [
        (SearchRequest(query="LangGraph LLM"), "sample-ai-002"),
        (SearchRequest(query="React TypeScript"), "sample-fullstack-004"),
        (SearchRequest(query="PostgreSQL Redis"), "sample-data-003"),
    ]
    top_one = sum(
        engine.search(SAMPLE_JOBS, request)[0].id == expected for request, expected in cases
    )
    preferences = UserPreference(
        target_roles=["AI Engineer"],
        skills=["Python", "LangGraph"],
        remote_preference=RemotePreference.REMOTE,
    )
    recommendations = engine.recommend(SAMPLE_JOBS, preferences, 4)
    stable = recommendations == engine.recommend(SAMPLE_JOBS, preferences, 4)
    scores_valid = all(job.score is not None and 0 <= job.score <= 1 for job in recommendations)
    return {
        "search_top1_accuracy": top_one / len(cases),
        "recommendation_deterministic": int(stable),
        "score_bounds_valid": int(scores_valid),
        "cases": len(cases),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = evaluate()
    print(json.dumps(result, indent=2) if args.json else result)


if __name__ == "__main__":
    main()
