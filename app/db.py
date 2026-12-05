from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Integer, String, Text, select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.schemas.job import Job


class Base(DeclarativeBase):
    pass


class JobRecord(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String(255), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), index=True)
    company: Mapped[str] = mapped_column(String(200), index=True)
    location: Mapped[str] = mapped_column(String(200), index=True)
    remote: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    employment_type: Mapped[str] = mapped_column(String(100), default="full-time")
    skills: Mapped[list[str]] = mapped_column(JSON, default=list)
    salary_min: Mapped[int | None] = mapped_column(Integer)
    salary_max: Mapped[int | None] = mapped_column(Integer)
    apply_url: Mapped[str | None] = mapped_column(Text)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source: Mapped[str] = mapped_column(String(100), default="manual")
    industry: Mapped[str | None] = mapped_column(String(100))
    experience_level: Mapped[str | None] = mapped_column(String(50))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    def to_schema(self) -> Job:
        return Job(
            id=self.id,
            title=self.title,
            company=self.company,
            location=self.location,
            remote=self.remote,
            description=self.description,
            employment_type=self.employment_type,
            skills=self.skills or [],
            salary_min=self.salary_min,
            salary_max=self.salary_max,
            apply_url=self.apply_url,
            posted_at=self.posted_at,
            source=self.source,
            industry=self.industry,
            experience_level=self.experience_level,
        )


class Database:
    def __init__(self, url: str) -> None:
        args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.engine = create_async_engine(url, pool_pre_ping=True, connect_args=args)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)

    async def create_schema(self) -> None:
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    @asynccontextmanager
    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self.sessions() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def ping(self) -> bool:
        try:
            async with self.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    async def close(self) -> None:
        await self.engine.dispose()


class JobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert_many(self, jobs: list[Job]) -> tuple[int, int]:
        created = updated = 0
        for job in jobs:
            record = await self.session.get(JobRecord, job.id)
            data: dict[str, Any] = job.model_dump(mode="json", exclude={"score", "match_reasons"})
            data["apply_url"] = str(job.apply_url) if job.apply_url else None
            if record is None:
                self.session.add(JobRecord(**data))
                created += 1
            else:
                for field, value in data.items():
                    if field != "id":
                        setattr(record, field, value)
                updated += 1
        await self.session.flush()
        return created, updated

    async def list_jobs(self) -> list[Job]:
        result = await self.session.execute(select(JobRecord))
        return [record.to_schema() for record in result.scalars().all()]

    async def get(self, job_id: str) -> Job | None:
        record = await self.session.get(JobRecord, job_id)
        return record.to_schema() if record else None

    async def delete(self, job_id: str) -> bool:
        record = await self.session.get(JobRecord, job_id)
        if record is None:
            return False
        await self.session.delete(record)
        return True
