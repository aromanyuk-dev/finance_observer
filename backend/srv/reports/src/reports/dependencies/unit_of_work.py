from reports.adapters.unit_of_work import SQLAlchemyUnitOfWork
from reports.dependencies.session import async_session


def get_sqlalchemy_uow() -> SQLAlchemyUnitOfWork:
    return SQLAlchemyUnitOfWork(async_session)
