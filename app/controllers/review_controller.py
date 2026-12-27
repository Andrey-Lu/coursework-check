from fastapi import APIRouter, Depends, Query

from app.dependencies import review_service
from app.schemas.review import ReviewCreate, ReviewOut, ReviewPatch, ReviewPut
from app.services.review_service import ReviewService

router = APIRouter(prefix="/reviews", tags=["Решения преподавателя"])


@router.get("", response_model=list[ReviewOut], summary="Журнал решений")
def index(teacher_id: int | None = Query(None, gt=0), coursework_id: int | None = Query(None, gt=0),
          service: ReviewService = Depends(review_service)):
    return service.list_for(teacher_id, coursework_id)


@router.get("/{key}", response_model=ReviewOut, summary="Получить решение")
def get(key: int, service: ReviewService = Depends(review_service)):
    return service.get(key)


@router.post("", response_model=ReviewOut, status_code=201, summary="Создать решение")
def create(body: ReviewCreate, service: ReviewService = Depends(review_service)):
    return service.create(body)


@router.put("/{key}", response_model=ReviewOut, summary="Полностью заменить решение")
def replace(key: int, body: ReviewPut, service: ReviewService = Depends(review_service)):
    return service.replace(key, body)


@router.patch("/{key}", response_model=ReviewOut, summary="Изменить отдельные поля решения")
def patch(key: int, body: ReviewPatch, service: ReviewService = Depends(review_service)):
    return service.patch(key, body)


@router.delete("/{key}", status_code=204, summary="Удалить решение, сохранив отчёт")
def delete(key: int, service: ReviewService = Depends(review_service)):
    service.delete(key)
