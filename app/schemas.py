from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class EntityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type: str
    name: str


class ExcerptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    text: str
    source_url: Optional[str] = None
    account_handle: Optional[str] = None
    posted_at: Optional[datetime] = None


class ArticleListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    headline: str
    tldr_line: str
    body: str
    published_at: datetime
    priority_score: float
    entities: list[EntityOut] = []


class ArticleDetail(ArticleListItem):
    excerpts: list[ExcerptOut] = []


class TldrItem(BaseModel):
    id: int
    slug: str
    line: str


class TldrResponse(BaseModel):
    items: list[TldrItem]


class TrendingResponse(BaseModel):
    topics: list[str]
    models: list[str]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    hf_id: str
    username: str
    avatar_url: Optional[str] = None
