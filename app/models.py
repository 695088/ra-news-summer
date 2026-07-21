from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class SourceAccount(Base):
    __tablename__ = "source_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    handle: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    platform: Mapped[str] = mapped_column(String(32), default="x")
    tier: Mapped[str] = mapped_column(String(16), default="secondary")  # primary|secondary
    domain_tags: Mapped[list[Any]] = mapped_column(JSONB, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    posts: Mapped[list[RawPost]] = relationship(back_populates="account")


class RawPost(Base):
    __tablename__ = "raw_posts"
    __table_args__ = (UniqueConstraint("external_id", "account_id", name="uq_post_external_account"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    external_id: Mapped[str] = mapped_column(String(64), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("source_accounts.id"), index=True)
    text: Mapped[str] = mapped_column(Text)
    url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    account: Mapped[SourceAccount] = relationship(back_populates="posts")
    cluster_links: Mapped[list[ClusterPost]] = relationship(back_populates="post")


class StoryCluster(Base):
    __tablename__ = "story_clusters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    canonical_title: Mapped[str] = mapped_column(String(512))
    status: Mapped[str] = mapped_column(String(32), default="open")
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    source_count: Mapped[int] = mapped_column(Integer, default=0)
    context_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    keywords: Mapped[list[Any]] = mapped_column(JSONB, default=list)

    posts: Mapped[list[ClusterPost]] = relationship(back_populates="cluster")
    articles: Mapped[list[Article]] = relationship(back_populates="cluster")


class ClusterPost(Base):
    __tablename__ = "cluster_posts"
    __table_args__ = (UniqueConstraint("cluster_id", "post_id", name="uq_cluster_post"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cluster_id: Mapped[int] = mapped_column(ForeignKey("story_clusters.id"), index=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("raw_posts.id"), index=True)

    cluster: Mapped[StoryCluster] = relationship(back_populates="posts")
    post: Mapped[RawPost] = relationship(back_populates="cluster_links")


class Article(Base):
    __tablename__ = "articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(256), unique=True, index=True)
    headline: Mapped[str] = mapped_column(String(512))
    body: Mapped[str] = mapped_column(Text)
    tldr_line: Mapped[str] = mapped_column(String(512))
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    priority_score: Mapped[float] = mapped_column(Float, default=0.0)
    cluster_id: Mapped[Optional[int]] = mapped_column(ForeignKey("story_clusters.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    cluster: Mapped[Optional[StoryCluster]] = relationship(back_populates="articles")
    entities: Mapped[list[ArticleEntity]] = relationship(back_populates="article", cascade="all, delete-orphan")
    excerpts: Mapped[list[ArticleExcerpt]] = relationship(back_populates="article", cascade="all, delete-orphan")


class ArticleEntity(Base):
    __tablename__ = "article_entities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), index=True)
    type: Mapped[str] = mapped_column(String(32))  # topic|tag|company|product|person|model
    name: Mapped[str] = mapped_column(String(256), index=True)

    article: Mapped[Article] = relationship(back_populates="entities")


class ArticleExcerpt(Base):
    __tablename__ = "article_excerpts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    article_id: Mapped[int] = mapped_column(ForeignKey("articles.id"), index=True)
    text: Mapped[str] = mapped_column(Text)
    source_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    account_handle: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    article: Mapped[Article] = relationship(back_populates="excerpts")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    hf_id: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(128))
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
