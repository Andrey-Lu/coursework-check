from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool

Grade = Annotated[int, Field(strict=True, ge=3, le=5)]
Duration = Annotated[int, Field(strict=True, ge=1, le=1440)]
Decision = Literal["admit", "revise"]
Note = Annotated[str, Field(min_length=1, max_length=1000)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ReviewPut(Input):
    """Полная замена изменяемых полей. Для пустых значений обязателен null."""
    decision: Decision
    detailed_check: StrictBool
    grade: Grade | None
    due_date: date | None
    feedback: Note
    duration_minutes: Duration


class ReviewCreate(ReviewPut):
    check_id: int = Field(strict=True, gt=0)
    teacher_id: int = Field(strict=True, gt=0)


class ReviewPatch(Input):
    decision: Decision | None = None
    detailed_check: StrictBool | None = None
    grade: Grade | None = None
    due_date: date | None = None
    feedback: Note | None = None
    duration_minutes: Duration | None = None


class ReviewOut(ReviewCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    review_date: date
