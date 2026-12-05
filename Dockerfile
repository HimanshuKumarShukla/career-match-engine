FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    DATABASE_URL=sqlite+aiosqlite:////data/career_match.db
WORKDIR /app
RUN addgroup --system matcher && adduser --system --ingroup matcher matcher \
    && mkdir /data && chown matcher:matcher /data
COPY pyproject.toml README.md ./
COPY app ./app
COPY evaluation ./evaluation
RUN pip install .
USER matcher
EXPOSE 8001
HEALTHCHECK CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8001/health/live', timeout=2)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
