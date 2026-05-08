from fastapi import Depends

from reports.dependencies.unit_of_work import get_sqlalchemy_uow
from reports.tasks.comparison import enqueue_comparison
from reports.usecase.reports.create_report import CreateReportUsecase
from reports.usecase.reports.get_report import GetReportUsecase
from reports.usecase.reports.list_reports import ListReportsUsecase
from reports.usecase.unit_of_work import AbstractUnitOfWork


def get_create_report_usecase(
    uow: AbstractUnitOfWork = Depends(get_sqlalchemy_uow),
) -> CreateReportUsecase:
    return CreateReportUsecase(uow=uow, enqueue_processing=enqueue_comparison)


def get_get_report_usecase(
    uow: AbstractUnitOfWork = Depends(get_sqlalchemy_uow),
) -> GetReportUsecase:
    return GetReportUsecase(uow=uow)


def get_list_reports_usecase(
    uow: AbstractUnitOfWork = Depends(get_sqlalchemy_uow),
) -> ListReportsUsecase:
    return ListReportsUsecase(uow=uow)
