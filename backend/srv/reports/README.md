# reports

Reports service — async generation of financial comparison reports for public US
companies via SEC EDGAR.

## Layout

```
src/reports/
├── adapters/        SQLAlchemy mappings, repositories, external data clients
├── config/          Pydantic settings
├── dependencies/    FastAPI DI wiring
├── domain/          Entities, value objects, domain exceptions
├── routes/          HTTP routers
├── schemas/         Pydantic I/O schemas
├── tasks/           Celery tasks
├── usecase/         Application use cases (UoW pattern)
├── celery_app.py    Celery application instance
└── main.py          FastAPI application entry point
```

## Run

The service runs as part of the project `docker-compose` stack — see the project
root `Makefile`.
