from celery import Celery
from celery.schedules import crontab
from datetime import timedelta
from app.config import settings

celery_app = Celery(
    "cyphron",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    worker_hijack_root_logger=False,
)

celery_app.conf.beat_schedule = {
    "check-uptime-every-3-minutes": {
        "task": "app.monitors.uptime.check_all_endpoints",
        "schedule": timedelta(minutes=3),
    },
    "check-blacklist-every-hour": {
        "task": "app.monitors.blacklist.check_all_ips",
        "schedule": timedelta(hours=1),
    },
    "check-ssl-daily": {
        "task": "app.monitors.ssl_monitor.check_all_certificates",
        "schedule": crontab(hour=3, minute=0),
    },
    "check-domains-daily": {
        "task": "app.monitors.domain_monitor.check_all_domains",
        "schedule": crontab(hour=3, minute=30),
    },
    "scan-cves-weekly": {
        "task": "app.monitors.cve_scanner.scan_all_cves",
        "schedule": crontab(day_of_week=1, hour=4, minute=0),  # Monday 4am UTC
    },
}

celery_app.autodiscover_tasks(["app.monitors"])
