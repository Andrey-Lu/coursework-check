from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile

from app.dependencies import analysis_service
from app.schemas.analysis import CheckIn, CheckOut, DocumentOut, WorkOut
from app.services.analysis_service import AnalysisService
from app.services.comparison import MAX_BYTES

router = APIRouter(tags=["Работы, документы и анализ"])


@router.get("/courseworks", response_model=list[WorkOut], summary="Список курсовых работ")
def works(teacher_id: int | None = Query(None, gt=0),
          service: AnalysisService = Depends(analysis_service)):
    return service.list_works(teacher_id)


@router.get("/courseworks/{work_id}/documents", response_model=list[DocumentOut],
            summary="Версии документа")
def versions(work_id: int, service: AnalysisService = Depends(analysis_service)):
    return service.versions(work_id)


@router.post("/documents", response_model=DocumentOut, status_code=201,
             summary="Загрузить версию DOCX или PDF")
def upload(coursework_id: int = Form(gt=0), version: int = Form(gt=0),
           file: UploadFile = File(), service: AnalysisService = Depends(analysis_service)):
    return service.upload(coursework_id, version, file.filename or "", file.file.read(MAX_BYTES + 1))


@router.post("/checks", response_model=CheckOut, status_code=201,
             responses={200: {"model": CheckOut, "description": "Уже существующий отчёт"}},
             summary="Сравнить работу с выбранным источником")
def run(body: CheckIn, response: Response, service: AnalysisService = Depends(analysis_service)):
    report, created = service.run(body)
    if not created:
        response.status_code = 200
    return report


@router.get("/checks/{check_id}", response_model=CheckOut, summary="Отчёт и найденные фрагменты")
def report(check_id: int, service: AnalysisService = Depends(analysis_service)):
    return service.report(check_id)
