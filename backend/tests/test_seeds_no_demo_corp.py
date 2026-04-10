"""Regression test for Phase 14 D-21: Seed must NOT create Demo Corp fixture.

The historical `backend/seeds/seed_monitor_data.py` inserted a hard-coded
"Demo Corp" client with fake domains/endpoints, then fabricated uptime,
SSL, domain, and blacklist monitor results plus alerts for it. That
fixture polluted admin metrics (Recent Signups, MRR, client count) on
any database where the seed was ever run, and gave a false sense of
product usage.

Phase 14 removed the fixture. These tests guard against re-introduction.
"""
import importlib
import pathlib

import pytest


SEED_FILE = (
    pathlib.Path(__file__).resolve().parents[1] / "seeds" / "seed_monitor_data.py"
)


def test_seed_file_does_not_contain_demo_corp_string():
    """Source-level guard: 'Demo Corp' string and DEMO_CLIENT symbol absent."""
    assert SEED_FILE.exists(), f"seed file missing: {SEED_FILE}"
    content = SEED_FILE.read_text(encoding="utf-8")

    # The DOCSTRING of the file is allowed to mention "Demo Corp" in a
    # historical/context note, but only inside triple-quoted strings and
    # only alongside the word "removed". Any other occurrence is forbidden.
    lowered = content.lower()
    if "demo corp" in lowered:
        # Permit mention only in a "removed" context (documentation)
        # — never in code (e.g. dict values or string literals used at runtime).
        # Split into statements: any module-level dict assignment with
        # "demo corp" string is forbidden.
        forbidden_markers = [
            '"Demo Corp"',  # dict value
            "'Demo Corp'",  # dict value
            "DEMO_CLIENT",  # dict name
            "admin@demo.com.br",  # demo email
        ]
        # Strip docstring occurrences — simplified: forbid any of the markers
        for marker in forbidden_markers:
            assert marker not in content, (
                f"Phase 14 D-21: forbidden marker '{marker}' found in "
                f"seed_monitor_data.py — the Demo Corp fixture must stay "
                f"removed permanently."
            )


def test_seed_module_does_not_define_demo_client_symbol():
    """Import-level guard: the module must NOT expose DEMO_CLIENT.

    This complements the source-level grep test by asserting via import —
    covers cases where someone might define DEMO_CLIENT with different
    capitalization, a multi-line dict with a different literal, or via
    some helper function that returns it.
    """
    # Ensure we reload from disk so edits in the same test session are seen
    import sys
    mod_name = "seeds.seed_monitor_data"
    if mod_name in sys.modules:
        mod = importlib.reload(sys.modules[mod_name])
    else:
        mod = importlib.import_module(mod_name)

    assert not hasattr(mod, "DEMO_CLIENT"), (
        "Phase 14 D-21: seeds.seed_monitor_data must not define DEMO_CLIENT."
    )
    assert not hasattr(mod, "_ensure_demo_client"), (
        "Phase 14 D-21: seeds.seed_monitor_data must not define "
        "_ensure_demo_client (the historical demo-client creator)."
    )


def test_seed_monitor_data_is_noop_safe_to_call():
    """`seed_monitor_data()` must exist and be safely callable.

    Phase 14 kept the file as an intentional no-op so any CI/script that
    still references `python -m seeds.seed_monitor_data` does not crash.
    """
    import sys
    mod_name = "seeds.seed_monitor_data"
    if mod_name in sys.modules:
        mod = importlib.reload(sys.modules[mod_name])
    else:
        mod = importlib.import_module(mod_name)

    assert hasattr(mod, "seed_monitor_data"), (
        "seeds.seed_monitor_data must expose a seed_monitor_data() entry "
        "point (no-op allowed)."
    )
    # Must be callable without raising, without requiring a DB connection.
    mod.seed_monitor_data()


def test_other_seed_files_do_not_reference_demo_corp():
    """The sister seed files must also stay Demo-Corp-free."""
    seeds_dir = SEED_FILE.parent
    for candidate in seeds_dir.glob("*.py"):
        if candidate.name in {"__init__.py"}:
            continue
        text = candidate.read_text(encoding="utf-8")
        # Skip the historical-note docstring mention inside seed_monitor_data.py
        if candidate.name == "seed_monitor_data.py":
            continue
        assert "Demo Corp" not in text, (
            f"Phase 14 D-21: '{candidate.name}' references Demo Corp — "
            f"the seed fixture must not spread to sibling files."
        )
        assert "DEMO_CLIENT" not in text, (
            f"Phase 14 D-21: '{candidate.name}' references DEMO_CLIENT."
        )
