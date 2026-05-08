from celery import Celery

from reports.config.config import get_settings

settings = get_settings()

celery_app = Celery(
    "reports",
    broker=settings.celery_broker_url,
    backend=settings.celery_backend_url,
    include=["reports.tasks.comparison", "reports.tasks.outbox"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    worker_send_task_events=True,
    task_send_sent_event=True,
    beat_schedule={
        "publish-outbox": {
            "task": "reports.tasks.outbox.publish_outbox",
            "schedule": settings.OUTBOX_POLL_INTERVAL_SECONDS,
        },
    },
)
