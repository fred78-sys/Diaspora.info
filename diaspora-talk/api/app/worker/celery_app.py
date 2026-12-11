from celery import Celery
from app.config import settings

celery_app = Celery("diaspora_talk", broker=settings.redis_url, backend=settings.redis_url,
                    include=["app.worker.tasks"])
celery_app.conf.update(
    task_serializer="json", result_serializer="json", accept_content=["json"],
    timezone="UTC", enable_utc=True, task_acks_late=True,
    task_reject_on_worker_lost=True, worker_prefetch_multiplier=1,
    task_soft_time_limit=60, task_time_limit=90,
    beat_schedule={"collect-enabled-rss-sources": {
        "task": "app.worker.tasks.collect_enabled_sources", "schedule": 300.0
    }},
)
