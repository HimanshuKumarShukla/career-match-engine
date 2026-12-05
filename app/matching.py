import re
from dataclasses import dataclass

from app.schemas.job import Job, MatchExplanation, ScoreBreakdown, SearchRequest
from app.schemas.preferences import RemotePreference, UserPreference


def tokens(value: str) -> set[str]:
    return set(re.findall(r"[a-z0-9+#.]+", value.casefold()))


def overlap(left: set[str], right: set[str]) -> float:
    return len(left & right) / len(left) if left else 0.0


@dataclass(slots=True)
class RankedJob:
    job: Job
    explanation: MatchExplanation


class MatchingEngine:
    """Deterministic scorer whose components always sum to the returned score."""

    def explain(self, job: Job, preferences: UserPreference, query: str = "") -> MatchExplanation:
        job_title = tokens(job.title)
        target_roles = tokens(" ".join(preferences.target_roles))
        wanted_skills = {item.casefold() for item in preferences.skills}
        offered_skills = {item.casefold() for item in job.skills}
        locations = [item.casefold() for item in preferences.preferred_locations]
        query_terms = tokens(query)
        document = tokens(" ".join([job.title, job.company, job.description, *job.skills]))

        breakdown = ScoreBreakdown(
            title=0.25 * overlap(target_roles, job_title),
            skills=0.30 * overlap(wanted_skills, offered_skills),
            location=0.10
            if locations and any(item in job.location.casefold() for item in locations)
            else 0,
            remote=0.10
            if preferences.remote_preference == RemotePreference.REMOTE and job.remote
            else 0,
            salary=0.10
            if preferences.minimum_salary is not None
            and job.salary_max is not None
            and job.salary_max >= preferences.minimum_salary
            else 0,
            query=0.45 * overlap(query_terms, document),
            employment_type=0.10
            if preferences.employment_types
            and job.employment_type.casefold()
            in {item.casefold() for item in preferences.employment_types}
            else 0,
        )
        total = min(1.0, sum(breakdown.model_dump().values()))
        matching = sorted(wanted_skills & offered_skills)
        missing = sorted(wanted_skills - offered_skills)
        reasons = []
        if breakdown.title:
            reasons.append("title overlaps a target role")
        if matching:
            reasons.append(f"matching skills: {', '.join(matching)}")
        if breakdown.location:
            reasons.append("preferred location")
        if breakdown.remote:
            reasons.append("remote preference satisfied")
        if breakdown.salary:
            reasons.append("salary range meets the stated minimum")
        if breakdown.query:
            reasons.append("listing text overlaps the search query")
        return MatchExplanation(
            job_id=job.id,
            score=round(total, 4),
            matching_skills=matching,
            missing_skills=missing,
            reasons=reasons or ["no positive preference signals"],
            breakdown=breakdown,
        )

    def recommend(self, jobs: list[Job], preferences: UserPreference, limit: int) -> list[Job]:
        ranked = [RankedJob(job, self.explain(job, preferences)) for job in jobs]
        ranked.sort(key=lambda item: (-item.explanation.score, item.job.id))
        return [self._decorate(item) for item in ranked[:limit]]

    def search(self, jobs: list[Job], request: SearchRequest) -> list[Job]:
        prefs = UserPreference(
            preferred_locations=request.locations,
            skills=request.skills,
            remote_preference=RemotePreference.REMOTE
            if request.remote_only
            else RemotePreference.ANY,
        )
        ranked: list[RankedJob] = []
        for job in jobs:
            if request.remote_only and not job.remote:
                continue
            if request.locations and not any(
                location.casefold() in job.location.casefold() for location in request.locations
            ):
                continue
            explanation = self.explain(job, prefs, request.query)
            if request.query and not explanation.breakdown.query:
                continue
            if request.skills and not explanation.matching_skills:
                continue
            ranked.append(RankedJob(job, explanation))
        ranked.sort(key=lambda item: (-item.explanation.score, item.job.id))
        return [self._decorate(item) for item in ranked[: request.limit]]

    @staticmethod
    def _decorate(item: RankedJob) -> Job:
        result = item.job.model_copy(deep=True)
        result.score = item.explanation.score
        result.match_reasons = item.explanation.reasons
        return result
