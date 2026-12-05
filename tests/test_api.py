import httpx


async def test_health(client: httpx.AsyncClient) -> None:
    assert (await client.get("/health/ready")).json() == {"status": "ok", "database": True}


async def test_search_contract(client: httpx.AsyncClient) -> None:
    response = await client.post("/v1/jobs/search", json={"query": "LangGraph LLM", "limit": 5})
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "career_match_engine"
    assert body["jobs"][0]["id"] == "sample-ai-002"
    assert body["jobs"][0]["score"] > 0


async def test_recommend_and_explain_contract(client: httpx.AsyncClient) -> None:
    preferences = {
        "target_roles": ["AI Engineer"],
        "skills": ["Python", "LangGraph"],
        "remote_preference": "remote",
    }
    response = await client.post(
        "/v1/recommendations", json={"preferences": preferences, "limit": 2}
    )
    assert response.json()["jobs"][0]["id"] == "sample-ai-002"
    explanation = await client.post(
        "/v1/jobs/sample-ai-002/explain", json={"preferences": preferences}
    )
    body = explanation.json()
    assert body["grounded_in_job_data"] is True
    assert set(body["matching_skills"]) == {"python", "langgraph"}
    assert round(sum(body["breakdown"].values()), 4) == body["score"]


async def test_ingestion_is_idempotent(client: httpx.AsyncClient) -> None:
    job = {"id": "custom-1", "title": "Python Engineer", "company": "Example", "skills": ["Python"]}
    first = await client.post("/v1/jobs", json={"jobs": [job]})
    second = await client.post("/v1/jobs", json={"jobs": [job]})
    assert first.json()["created"] == 1
    assert second.json()["updated"] == 1
    assert (await client.get("/v1/jobs/custom-1")).status_code == 200


async def test_missing_job_is_404(client: httpx.AsyncClient) -> None:
    assert (await client.get("/v1/jobs/missing")).status_code == 404
