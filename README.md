# Career Match Engine

An explainable retrieval and recommendation backend for
[CareerPilot](https://github.com/HimanshuKumarShukla/career-agent). It ingests normalized job
records, applies deterministic filters and weighted preference scoring, and returns the evidence
behind every match.

This is a working reference implementation, not a live job board. The four records seeded by
default are fictional sample data.

## Implemented

- Idempotent bulk job ingestion and deletion, with optional API-key protection
- SQLite development mode and PostgreSQL production configuration through async SQLAlchemy
- Search by query text, skills, locations, and remote requirement
- Preference ranking across title, skills, location, remote, salary, and employment type
- Per-job score breakdowns, matching/missing skills, and evidence-based reasons
- Stable tie-breaking and scores constrained to `[0, 1]`
- The complete REST contract consumed by CareerPilot
- Alembic migration, Docker/Compose, health checks, tests, offline evaluation, and GitHub CI

## Ranking design

The model is deliberately transparent. Query and preference text is tokenized and compared with
stored job fields; each positive signal contributes a documented weight. The returned score is the
sum of its breakdown (capped at 1), so explanations can be checked without trusting a generated
narrative. No LLM invents listings, salaries, or match reasons.

This implementation loads the candidate set before scoring, which is appropriate for the included
development dataset. PostgreSQL full-text candidate generation or a vector index belongs in the
roadmap for large catalogs; it is not falsely claimed here.

## Local setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn app.main:app --reload --port 8001
```

Open `http://127.0.0.1:8001/docs`. SQLite and sample seeding are enabled by default, so no external
service is required.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health/live`, `/health/ready` | Service and database health |
| `POST` | `/v1/jobs` | Idempotently ingest up to 500 jobs |
| `DELETE` | `/v1/jobs/{id}` | Delete a job |
| `GET` | `/v1/jobs/{id}` | Fetch the canonical job record |
| `POST` | `/v1/jobs/search` | Filter and rank search results |
| `POST` | `/v1/recommendations` | Rank jobs from structured preferences |
| `POST` | `/v1/jobs/{id}/explain` | Return a grounded score breakdown |

Example:

```bash
curl -X POST http://127.0.0.1:8001/v1/recommendations \
  -H "Content-Type: application/json" \
  -d '{"preferences":{"target_roles":["AI Engineer"],"skills":["Python","LangGraph"],"remote_preference":"remote"},"limit":5}'
```

## CareerPilot integration

Run this service on port 8001 and configure CareerPilot:

```env
CAREER_MATCH_ENGINE_URL=http://127.0.0.1:8001
```

CareerPilot then reports `source="career_match_engine"`; its labelled sample fallback remains
available when this service is absent.

## Configuration

| Variable | Default | Meaning |
| --- | --- | --- |
| `DATABASE_URL` | local SQLite | Async SQLAlchemy URL |
| `AUTO_CREATE_SCHEMA` | `true` | Convenience schema creation for development |
| `SEED_SAMPLE_JOBS` | `true` | Insert/update four fictional sample jobs |
| `INGEST_API_KEY` | unset | If set, required as `X-API-Key` for writes |

For managed schemas set `AUTO_CREATE_SCHEMA=false` and run `alembic upgrade head`. Docker Compose
starts the API and PostgreSQL 16.

## Verification

```bash
ruff check .
ruff format --check .
pytest
python -m evaluation.run --json
```

The small offline evaluation checks three labelled top-one searches, deterministic recommendations,
and score bounds. These are development regression checks, not production relevance metrics.

## Roadmap (not implemented)

- PostgreSQL full-text/pgvector candidate generation for large catalogs
- Real job-source connectors, freshness SLAs, deduplication, and expired-listing cleanup
- Learned ranking trained on consented interaction labels, with bias/fairness audits
- OpenTelemetry, rate limiting, tenant isolation, and managed secrets
- Larger human-labelled relevance and counterfactual fairness evaluation sets
