"""Phase 13/14 Celery Beat QA: verify all 16 scheduled tasks are registered and importable.

Workstream 13-03: QA Funcional Celery/Monitores.
Phase 14-02: added generate-monthly-advisors (day 1, 07:00 UTC) so the expected
count is now 16 instead of 15 (amendment 2 — double edit below keeps CI green).

Verifies that:
1. beat_schedule contains exactly 16 entries
2. Each task string resolves to an importable function
3. Each task entry has required 'schedule' and 'task' keys
4. All monitor modules in autodiscover_tasks are importable
5. Each of the 16 expected tasks is present with correct task path
"""
import importlib

import pytest


def test_beat_schedule_has_15_tasks():
    """13-03 / 14-02: beat_schedule must contain exactly 16 scheduled tasks.

    Name kept for git history continuity; count bumped to 16 in Phase 14-02
    to cover generate-monthly-advisors (amendment 2 — double edit applied
    alongside EXPECTED_TASKS below to keep CI green).
    """
    from app.celery_app import celery_app

    schedule = celery_app.conf.beat_schedule
    assert len(schedule) == 16, (
        f"Expected 16 beat tasks, found {len(schedule)}: {list(schedule.keys())}"
    )


def test_all_beat_tasks_are_importable():
    """13-03: Every task in beat_schedule must resolve to an importable function."""
    from app.celery_app import celery_app

    schedule = celery_app.conf.beat_schedule

    for task_name, task_config in schedule.items():
        task_path = task_config["task"]
        # Split "app.monitors.uptime.check_all_endpoints" into module + function
        module_path, func_name = task_path.rsplit(".", 1)

        try:
            mod = importlib.import_module(module_path)
        except ImportError as e:
            pytest.fail(
                f"Beat task '{task_name}' module '{module_path}' cannot be imported: {e}"
            )

        assert hasattr(mod, func_name), (
            f"Beat task '{task_name}': module '{module_path}' has no attribute '{func_name}'"
        )


def test_all_beat_tasks_have_schedule():
    """13-03: Every task in beat_schedule must have 'schedule' and 'task' keys."""
    from app.celery_app import celery_app

    schedule = celery_app.conf.beat_schedule

    for task_name, task_config in schedule.items():
        assert "schedule" in task_config, (
            f"Beat task '{task_name}' missing 'schedule' key"
        )
        assert "task" in task_config, (
            f"Beat task '{task_name}' missing 'task' key"
        )


def test_all_autodiscover_modules_importable():
    """13-03: Every module in autodiscover_tasks must be importable."""
    autodiscover_modules = [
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
    ]
    for module_path in autodiscover_modules:
        try:
            importlib.import_module(module_path)
        except ImportError as e:
            pytest.fail(
                f"Autodiscover module '{module_path}' cannot be imported: {e}"
            )


EXPECTED_TASKS = [
    ("check-uptime-every-3-minutes", "app.monitors.uptime.check_all_endpoints"),
    ("check-blacklist-every-hour", "app.monitors.blacklist.check_all_ips"),
    ("check-ssl-daily", "app.monitors.ssl_monitor.check_all_certificates"),
    ("check-domains-daily", "app.monitors.domain_monitor.check_all_domains"),
    ("check-rate-spikes-every-5-min", "app.monitors.log_analyzer.check_rate_spikes"),
    ("check-brute-force-every-5-min", "app.monitors.log_analyzer.check_brute_force"),
    ("purge-old-logs-daily", "app.monitors.log_analyzer.purge_old_logs"),
    ("scan-cves-weekly", "app.monitors.cve_scanner.scan_all_cves"),
    ("pull-cloudflare-every-hour", "app.monitors.cloudflare_monitor.pull_all_cloudflare_data"),
    ("generate-daily-summaries", "app.monitors.ai_summary.generate_daily_summaries"),
    ("calculate-scores-daily", "app.monitors.score_calculator.calculate_all_scores"),
    ("purge-old-monitor-results-daily", "app.monitors.maintenance.purge_old_monitor_results"),
    ("purge-old-audit-logs-daily", "app.monitors.maintenance.purge_old_audit_logs"),
    ("generate-monthly-reports", "app.monitors.report_generator.generate_monthly_reports"),
    ("purge-expired-sessions-daily", "app.monitors.maintenance.purge_expired_sessions"),
    ("generate-monthly-advisors", "app.monitors.ai_summary.generate_monthly_advisors"),
]


@pytest.mark.parametrize("task_name,task_path", EXPECTED_TASKS)
def test_expected_task_registered(task_name, task_path):
    """13-03 / 14-02: Each of the 16 expected tasks must be present in beat_schedule."""
    from app.celery_app import celery_app

    schedule = celery_app.conf.beat_schedule
    assert task_name in schedule, (
        f"Expected task '{task_name}' not found in beat_schedule"
    )
    assert schedule[task_name]["task"] == task_path, (
        f"Task '{task_name}' has wrong path: expected '{task_path}', "
        f"got '{schedule[task_name]['task']}'"
    )
