"""initial schema

Revision ID: 001_initial
Revises:
Create Date: 2026-07-14
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "source_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("handle", sa.String(64), nullable=False),
        sa.Column("platform", sa.String(32), nullable=False, server_default="x"),
        sa.Column("tier", sa.String(16), nullable=False, server_default="secondary"),
        sa.Column("domain_tags", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_source_accounts_handle", "source_accounts", ["handle"], unique=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("hf_id", sa.String(128), nullable=False),
        sa.Column("username", sa.String(128), nullable=False),
        sa.Column("avatar_url", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_users_hf_id", "users", ["hf_id"], unique=True)

    op.create_table(
        "story_clusters",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("canonical_title", sa.String(512), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="open"),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("source_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("context_notes", sa.Text(), nullable=True),
        sa.Column("keywords", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
    )

    op.create_table(
        "raw_posts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("external_id", sa.String(64), nullable=False),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("source_accounts.id"), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("url", sa.String(512), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("raw_json", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("external_id", "account_id", name="uq_post_external_account"),
    )
    op.create_index("ix_raw_posts_external_id", "raw_posts", ["external_id"])
    op.create_index("ix_raw_posts_account_id", "raw_posts", ["account_id"])
    op.create_index("ix_raw_posts_posted_at", "raw_posts", ["posted_at"])

    op.create_table(
        "cluster_posts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("cluster_id", sa.Integer(), sa.ForeignKey("story_clusters.id"), nullable=False),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("raw_posts.id"), nullable=False),
        sa.UniqueConstraint("cluster_id", "post_id", name="uq_cluster_post"),
    )
    op.create_index("ix_cluster_posts_cluster_id", "cluster_posts", ["cluster_id"])
    op.create_index("ix_cluster_posts_post_id", "cluster_posts", ["post_id"])

    op.create_table(
        "articles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", sa.String(256), nullable=False),
        sa.Column("headline", sa.String(512), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("tldr_line", sa.String(512), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("priority_score", sa.Float(), nullable=False, server_default="0"),
        sa.Column("cluster_id", sa.Integer(), sa.ForeignKey("story_clusters.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
    )
    op.create_index("ix_articles_slug", "articles", ["slug"], unique=True)
    op.create_index("ix_articles_published_at", "articles", ["published_at"])

    op.create_table(
        "article_entities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id"), nullable=False),
        sa.Column("type", sa.String(32), nullable=False),
        sa.Column("name", sa.String(256), nullable=False),
    )
    op.create_index("ix_article_entities_article_id", "article_entities", ["article_id"])
    op.create_index("ix_article_entities_name", "article_entities", ["name"])

    op.create_table(
        "article_excerpts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("article_id", sa.Integer(), sa.ForeignKey("articles.id"), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("source_url", sa.String(512), nullable=True),
        sa.Column("account_handle", sa.String(64), nullable=True),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_article_excerpts_article_id", "article_excerpts", ["article_id"])


def downgrade() -> None:
    op.drop_table("article_excerpts")
    op.drop_table("article_entities")
    op.drop_table("articles")
    op.drop_table("cluster_posts")
    op.drop_table("raw_posts")
    op.drop_table("story_clusters")
    op.drop_table("users")
    op.drop_index("ix_source_accounts_handle", table_name="source_accounts")
    op.drop_table("source_accounts")
