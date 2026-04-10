"""Seed sample monitor data for dashboard visual testing.

Phase 14 D-21: the historical demo-fixture client has been removed from
this module. Seeding fake clients poisoned admin metrics (Recent Signups,
MRR, client count, plan distribution) and gave a false sense of product
usage. Real clients must be created via the admin onboarding flow only.

This module is retained as an intentionally empty placeholder. If future
plans need curated monitor-data fixtures, they should be keyed off an
already-existing real client (by id or slug), not off any hard-coded
sample-company name.

Usage:
    cd backend && python -m seeds.seed_monitor_data
        -> prints a "no-op" notice and exits cleanly.
"""


def seed_monitor_data() -> None:
    """No-op seed (Phase 14 D-21).

    The previous implementation inserted a hard-coded sample client with
    fabricated uptime/SSL/domain/blacklist results and alerts. Those
    fixtures polluted real admin metrics on dev/staging databases and
    had to be manually cleaned.

    Re-introducing a demo fixture here is guarded by
    backend/tests/test_seeds_no_demo_corp.py — do NOT bring back a
    module-level client dict or reference a sample-company name from
    this module.
    """
    print(
        "seed_monitor_data: no-op (Phase 14 D-21).\n"
        "  The historical demo-client fixture has been removed. Create real\n"
        "  clients via the admin onboarding flow in /admin/clientes or\n"
        "  programmatically with a specific, documented fixture keyed off an\n"
        "  existing client id."
    )


if __name__ == "__main__":
    seed_monitor_data()
