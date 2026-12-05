from app.matching import MatchingEngine
from app.sample_data import SAMPLE_JOBS
from app.schemas.job import SearchRequest
from app.schemas.preferences import UserPreference
from evaluation.run import evaluate


def test_filtering_and_stable_tie_breaking() -> None:
    engine = MatchingEngine()
    results = engine.search(SAMPLE_JOBS, SearchRequest(query="Python", remote_only=True))
    assert all(job.remote for job in results)
    assert results == engine.search(SAMPLE_JOBS, SearchRequest(query="Python", remote_only=True))


def test_no_preference_recommendations_are_deterministic() -> None:
    results = MatchingEngine().recommend(SAMPLE_JOBS, UserPreference(), 10)
    assert [job.id for job in results] == sorted(job.id for job in SAMPLE_JOBS)


def test_evaluation_runner() -> None:
    result = evaluate()
    assert result["search_top1_accuracy"] == 1
    assert result["recommendation_deterministic"] == 1
