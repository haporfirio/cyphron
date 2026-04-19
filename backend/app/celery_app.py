import ssl
from celery import Celery
from celery.schedules import crontab
from datetime import timedelta
from app.config import settings

broker_url = settings.REDIS_URL
backend_url = settings.REDIS_URL
broker_use_ssl = None

if broker_url.startswith("rediss://"):
    broker_use_ssl = {"ssl_cert_reqs": ssl.CERT_NONE}

celery_app = Celery(
    "cyphron",
    broker=broker_url,
    backend=backend_url,
)

celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_track_started=True,
    worker_hijack_root_logger=False,
    broker_use_ssl=broker_use_ssl,
    redis_backend_use_ssl=broker_use_ssl,
    # Phase 18-12 D-FU3: producer-side .delay() must fail-fast so request
    # handlers do not hang for minutes when Upstash Redis is briefly slow.
    # Default broker_connection_max_retries is None (effectively infinite);
    # cap it at 1 retry with a tight per-attempt timeout.
    broker_connection_retry_on_startup=True,
    broker_connection_max_retries=1,
    broker_transport_options={"socket_timeout": 5, "socket_connect_timeout": 5},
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
    "check-rate-spikes-every-5-min": {
        "task": "app.monitors.log_analyzer.check_rate_spikes",
        "schedule": timedelta(minutes=5),
    },
    "check-brute-force-every-5-min": {
        "task": "app.monitors.log_analyzer.check_brute_force",
        "schedule": timedelta(minutes=5),
    },
    "purge-old-logs-daily": {
        "task": "app.monitors.log_analyzer.purge_old_logs",
        "schedule": crontab(hour=3, minute=0),
    },
    "scan-cves-weekly": {
        "task": "app.monitors.cve_scanner.scan_all_cves",
        "schedule": crontab(day_of_week=1, hour=4, minute=0),  # Monday 4am UTC
    },
    "pull-cloudflare-every-hour": {
        "task": "app.monitors.cloudflare_monitor.pull_all_cloudflare_data",
        "schedule": timedelta(hours=1),
    },
    "generate-daily-summaries": {
        "task": "app.monitors.ai_summary.generate_daily_summaries",
        "schedule": crontab(hour=6, minute=0),
    },
    "calculate-scores-daily": {
        "task": "app.monitors.score_calculator.calculate_all_scores",
        "schedule": crontab(hour=6, minute=30),
    },
    "purge-old-monitor-results-daily": {
        "task": "app.monitors.maintenance.purge_old_monitor_results",
        "schedule": crontab(hour=2, minute=0),
    },
    "purge-old-audit-logs-daily": {
        "task": "app.monitors.maintenance.purge_old_audit_logs",
        "schedule": crontab(hour=2, minute=30),
    },
    "generate-monthly-advisors": {
        "task": "app.monitors.ai_summary.generate_monthly_advisors",
        "schedule": crontab(day_of_month=1, hour=7, minute=0),
    },
    "generate-monthly-reports": {
        "task": "app.monitors.report_generator.generate_monthly_reports",
        "schedule": crontab(day_of_month=1, hour=8, minute=0),
    },
    "purge-expired-sessions-daily": {
        "task": "app.monitors.maintenance.purge_expired_sessions",
        "schedule": crontab(hour=1, minute=30),
    },
}

celery_app.autodiscover_tasks(
    [
        "app.monitors.uptime",
        "app.monitors.blacklist",
        "app.monitors.ssl_monitor",
        "app.monitors.domain_monitor",
        "app.monitors.cve_scanner",
        "app.monitors.log_analyzer",
        "app.monitors.cloudflare_monitor",
        "app.monitors.ai_summary",
        "app.monitors.score_calculator",
        "app.monitors.maintenance",
        "app.monitors.report_generator",
        "app.services.alert_email_service",
    ],
    related_name="",
)
