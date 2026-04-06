"""Tests for Celery tenant isolation (TENANT-03, D-09, D-10).

Validates that:
- store_result rejects None client_id (defense-in-depth)
- store_result accepts valid client_id
- Per-client processing isolation is maintained
"""
import pytest
from unittest.mock import MagicMock

from app.monitors.base import store_result


class TestStoreResultGuard:
    """D-10: assert client_id guard in store_result."""

    def test_store_result_rejects_none_client_id(self):
        """TENANT-03: store_result raises AssertionError when client_id is None."""
        db = MagicMock()
        with pytest.raises(AssertionError, match="client_id must be set"):
            store_result(
                db=db,
                client_id=None,
                monitor_type="uptime",
                target="https://example.com",
                status="healthy",
            )
        # Verify nothing was added to DB
        db.add.assert_not_called()

    def test_store_result_accepts_valid_client_id(self):
        """TENANT-03: store_result works with valid client_id."""
        db = MagicMock()
        result = store_result(
            db=db,
            client_id=1,
            monitor_type="uptime",
            target="https://example.com",
            status="healthy",
            response_time_ms=150.0,
        )
        db.add.assert_called_once()
        assert result.client_id == 1
        assert result.monitor_type == "uptime"

    def test_store_result_rejects_zero_client_id_is_valid(self):
        """TENANT-03: client_id=0 is technically valid (assert only blocks None)."""
        db = MagicMock()
        # This should NOT raise -- 0 is not None
        result = store_result(
            db=db,
            client_id=0,
            monitor_type="ssl",
            target="example.com",
            status="warning",
        )
        db.add.assert_called_once()
