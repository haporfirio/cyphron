"""Tests for migration 018_seed_stripe_price_id (Phase 14 D-17).

These tests do NOT touch the real database — they mock `op.execute` to
verify that the migration module is syntactically valid, no-ops cleanly
when the env var is empty, uses SQLAlchemy bindparams for SQL injection
safety (T-14-04-B), and that downgrade issues a NULL update.
"""
import importlib.util
import os
from pathlib import Path
from unittest.mock import patch


# Resolve the migration file path relative to this test file so the tests
# work regardless of the current working directory pytest is invoked from.
_MIGRATION_PATH = (
    Path(__file__).resolve().parent.parent
    / "alembic"
    / "versions"
    / "018_seed_stripe_price_id.py"
)


def _load_migration_module():
    spec = importlib.util.spec_from_file_location(
        "migration_018", str(_MIGRATION_PATH)
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_018_module_imports_without_error():
    """Sanity check: the migration file is syntactically valid and loads."""
    assert _MIGRATION_PATH.exists(), (
        f"Migration file not found at {_MIGRATION_PATH}"
    )
    mod = _load_migration_module()
    assert mod.revision == "018"
    assert mod.down_revision == "017"
    assert callable(mod.upgrade)
    assert callable(mod.downgrade)


def test_018_noop_when_env_empty(capsys, monkeypatch):
    """When STRIPE_PRICE_ID_COMPLETO is empty, upgrade() is a safe no-op."""
    monkeypatch.delenv("STRIPE_PRICE_ID_COMPLETO", raising=False)

    mod = _load_migration_module()

    with patch.object(mod.op, "execute") as mock_execute:
        mod.upgrade()
        mock_execute.assert_not_called()  # no-op when env empty

    captured = capsys.readouterr()
    assert "skipping seed" in captured.out


def test_018_noop_when_env_whitespace(capsys, monkeypatch):
    """Whitespace-only env var is treated as empty (uses .strip())."""
    monkeypatch.setenv("STRIPE_PRICE_ID_COMPLETO", "   ")

    mod = _load_migration_module()

    with patch.object(mod.op, "execute") as mock_execute:
        mod.upgrade()
        mock_execute.assert_not_called()

    captured = capsys.readouterr()
    assert "skipping seed" in captured.out


def test_018_executes_update_when_env_set(capsys, monkeypatch):
    """When env var is set, upgrade() calls op.execute with bindparams."""
    monkeypatch.setenv("STRIPE_PRICE_ID_COMPLETO", "price_TESTFAKE")

    mod = _load_migration_module()

    with patch.object(mod.op, "execute") as mock_execute:
        mod.upgrade()
        mock_execute.assert_called_once()

        # Verify the TextClause uses bindparams, not f-string interpolation.
        # Stringifying the TextClause should show :pid / :slug placeholders,
        # NOT the concrete value — proving SQL injection safety.
        args, _ = mock_execute.call_args
        text_clause = args[0]
        clause_str = str(text_clause)
        assert ":pid" in clause_str
        assert ":slug" in clause_str
        assert "price_TESTFAKE" not in clause_str  # value is bound, not inlined

    captured = capsys.readouterr()
    assert "Updated plans.stripe_price_id" in captured.out
    assert "price_TESTFAKE" in captured.out


def test_018_downgrade_executes_null_update():
    """Downgrade resets stripe_price_id to NULL for slug='completo'."""
    mod = _load_migration_module()

    with patch.object(mod.op, "execute") as mock_execute:
        mod.downgrade()
        mock_execute.assert_called_once()

        args, _ = mock_execute.call_args
        text_clause = args[0]
        clause_str = str(text_clause)
        assert "NULL" in clause_str
        assert ":slug" in clause_str
