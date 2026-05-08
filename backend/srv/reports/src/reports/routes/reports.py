import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status

from reports.dependencies.usecases import (
    get_create_report_usecase,
    get_get_report_usecase,
    get_list_reports_usecase,
)
from reports.domain.exceptions import ReportNotFound
from reports.schemas.reports import ReportCreate, ReportResponse
from reports.usecase.reports.create_report import CreateReportUsecase
from reports.usecase.reports.get_report import GetReportUsecase
from reports.usecase.reports.list_reports import ListReportsUsecase

reports_v1_router = APIRouter(prefix="/reports/v1", tags=["reports"])


@reports_v1_router.post(
    "/reports",
    response_model=ReportResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_report(
    data: ReportCreate,
    usecase: CreateReportUsecase = Depends(get_create_report_usecase),
) -> ReportResponse:
    return await usecase.execute(data)


@reports_v1_router.get(
    "/reports",
    response_model=list[ReportResponse],
)
async def list_reports(
    user_id: uuid.UUID = Query(...),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    usecase: ListReportsUsecase = Depends(get_list_reports_usecase),
) -> list[ReportResponse]:
    return await usecase.execute(user_id=user_id, limit=limit, offset=offset)


@reports_v1_router.get(
    "/reports/{report_id}",
    response_model=ReportResponse,
)
async def get_report(
    report_id: int,
    usecase: GetReportUsecase = Depends(get_get_report_usecase),
) -> ReportResponse:
    try:
        return await usecase.execute(report_id)
    except ReportNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
