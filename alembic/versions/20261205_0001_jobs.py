"""Create normalized jobs table."""

import sqlalchemy as sa

from alembic import op

revision = "20261205_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "jobs",
        sa.Column("id", sa.String(255), primary_key=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("company", sa.String(200), nullable=False),
        sa.Column("location", sa.String(200), nullable=False),
        sa.Column("remote", sa.Boolean(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("employment_type", sa.String(100), nullable=False),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("salary_min", sa.Integer()),
        sa.Column("salary_max", sa.Integer()),
        sa.Column("apply_url", sa.Text()),
        sa.Column("posted_at", sa.DateTime(timezone=True)),
        sa.Column("source", sa.String(100), nullable=False),
        sa.Column("industry", sa.String(100)),
        sa.Column("experience_level", sa.String(50)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_jobs_title", "jobs", ["title"])
    op.create_index("ix_jobs_company", "jobs", ["company"])
    op.create_index("ix_jobs_location", "jobs", ["location"])
    op.create_index("ix_jobs_remote", "jobs", ["remote"])


def downgrade() -> None:
    op.drop_table("jobs")
