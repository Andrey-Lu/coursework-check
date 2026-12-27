from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.controllers import analysis_controller, review_controller
from app.services.errors import Problem

app = FastAPI(title="Проверка курсовых работ", version="1.0",
              description="Учебный API для локальной работы с синтетическими документами.")
app.include_router(analysis_controller.router)
app.include_router(review_controller.router)


@app.exception_handler(Problem)
async def handle_problem(request, exc):
    return JSONResponse(status_code=exc.status, content={"detail": str(exc)})


@app.exception_handler(IntegrityError)
async def handle_conflict(request, exc):
    return JSONResponse(status_code=409, content={"detail": "Конфликт данных. Проверьте версию и связи."})
