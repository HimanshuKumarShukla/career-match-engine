from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Header, HTTPException, Request, Response, status

from app.config import Settings, get_settings
from app.db import Database, JobRepository
from app.matching import MatchingEngine
from app.sample_data import SAMPLE_JOBS
from app.schemas.job import (
    ExplainRequest,
    IngestResponse,
    Job,
    JobIngestRequest,
    JobListResponse,
    MatchExplanation,
    RecommendationRequest,
    SearchRequest,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        database = Database(config.database_url)
        application.state.database = database
        application.state.matcher = MatchingEngine()
        if config.auto_create_schema:
            await database.create_schema()
        if config.seed_sample_jobs:
            async with database.session() as session:
                await JobRepository(session).upsert_many(SAMPLE_JOBS)
        yield
        await database.close()

    application = FastAPI(
        title="Career Match Engine",
        description="Explainable job retrieval and recommendation API for CareerPilot.",
        version="1.0.0",
        lifespan=lifespan,
    )

    @application.middleware("http")
    async def request_id(request: Request, call_next):
        value = request.headers.get("X-Request-ID", str(uuid4()))
        request.state.request_id = value
        response = await call_next(request)
        response.headers["X-Request-ID"] = value
        return response

    @application.get("/health", tags=["system"])
    @application.get("/health/live", tags=["system"])
    async def live() -> dict[str, str]:
        return {"status": "ok", "service": "career-match-engine"}

    @application.get("/health/ready", tags=["system"])
    async def ready(request: Request, response: Response) -> dict[str, object]:
        ok = await request.app.state.database.ping()
        if not ok:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "ok" if ok else "unavailable", "database": ok}

    @application.post("/v1/jobs", response_model=IngestResponse, tags=["ingestion"])
    async def ingest_jobs(
        payload: JobIngestRequest,
        request: Request,
        x_api_key: str | None = Header(default=None),
    ) -> IngestResponse:
        _authorize_ingest(config, x_api_key)
        async with request.app.state.database.session() as session:
            created, updated = await JobRepository(session).upsert_many(payload.jobs)
        return IngestResponse(created=created, updated=updated)

    @application.delete("/v1/jobs/{job_id}", status_code=204, tags=["ingestion"])
    async def delete_job(
        job_id: str,
        request: Request,
        x_api_key: str | None = Header(default=None),
    ) -> Response:
        _authorize_ingest(config, x_api_key)
        async with request.app.state.database.session() as session:
            deleted = await JobRepository(session).delete(job_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Job not found")
        return Response(status_code=204)

    @application.get("/v1/jobs/{job_id}", response_model=Job, tags=["retrieval"])
    async def get_job(job_id: str, request: Request) -> Job:
        async with request.app.state.database.session() as session:
            job = await JobRepository(session).get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return job

    @application.post("/v1/jobs/search", response_model=JobListResponse, tags=["retrieval"])
    async def search_jobs(payload: SearchRequest, request: Request) -> JobListResponse:
        async with request.app.state.database.session() as session:
            jobs = await JobRepository(session).list_jobs()
        matches = request.app.state.matcher.search(jobs, payload)
        return JobListResponse(jobs=matches, total_considered=len(jobs))

    @application.post(
        "/v1/recommendations", response_model=JobListResponse, tags=["recommendations"]
    )
    async def recommend(payload: RecommendationRequest, request: Request) -> JobListResponse:
        async with request.app.state.database.session() as session:
            jobs = await JobRepository(session).list_jobs()
        matches = request.app.state.matcher.recommend(jobs, payload.preferences, payload.limit)
        return JobListResponse(jobs=matches, total_considered=len(jobs))

    @application.post(
        "/v1/jobs/{job_id}/explain",
        response_model=MatchExplanation,
        tags=["recommendations"],
    )
    async def explain(job_id: str, payload: ExplainRequest, request: Request) -> MatchExplanation:
        async with request.app.state.database.session() as session:
            job = await JobRepository(session).get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return request.app.state.matcher.explain(job, payload.preferences)

    return application


def _authorize_ingest(settings: Settings, supplied_key: str | None) -> None:
    if settings.ingest_api_key is None:
        return
    if supplied_key != settings.ingest_api_key.get_secret_value():
        raise HTTPException(status_code=401, detail="Invalid ingestion API key")


app = create_app()
