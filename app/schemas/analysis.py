from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class WorkOut(BaseModel):
    id: int
    title: str
    student_id: int
    teacher_id: int
    discipline: str
    threshold: int


class DocumentOut(BaseModel):
    id: int
    coursework_id: int
    file_name: str
    file_format: str
    file_size: int
    version: int
    uploaded_at: datetime


class CheckIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: int = Field(strict=True, gt=0)
    source_document_id: int = Field(strict=True, gt=0)


class MatchOut(BaseModel):
    source_document_id: int
    match_type: str
    similarity: float
    fragment: str
    source_fragment: str
    location: str
    source_location: str


class CheckOut(BaseModel):
    id: int
    document_id: int
    source_document_id: int | None
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    text_similarity: float | None
    structural_similarity: float | None
    semantic_similarity: float | None
    error_message: str | None
    matches: list[MatchOut]
