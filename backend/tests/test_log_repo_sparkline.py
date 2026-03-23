"""Tests for LogRepository.get_volume_sparkline bucketing logic.

Verifies that:
1. Same time-of-day on different days produces distinct buckets (date dimension)
2. Pre-filled zero-count entries for all expected time slots
3. Correct total count of buckets (~288 for 24h with 5min intervals)
4. Bucket keys are in ISO format "YYYY-MM-DD HH:MM" and sorted chronologically
"""

import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.repositories.log_repo import LogRepository


def _mock_execute_result(rows):
    """Create a mock that mimics SQLAlchemy execute() result.

    result.scalars().all() is synchronous on the result object.
    """
    scalars_obj = MagicMock()
    scalars_obj.all.return_value = rows
    result = MagicMock()
    result.scalars.return_value = scalars_obj
    return result


@pytest.fixture
def mock_session():
    """Create a mock AsyncSession."""
    return AsyncMock()


@pytest.fixture
def repo(mock_session):
    """Create a LogRepository with mock session."""
    return LogRepository(mock_session)


class TestSparklineDateDimension:
    """Sparkline bucket keys must include the date to avoid cross-day collisions."""

    @pytest.mark.asyncio
    async def test_same_time_different_days_distinct_buckets(self, repo, mock_session):
        """Logs at 20:30 on day 1 and 20:30 on day 2 should produce 2 separate buckets."""
        # now = 2026-03-24 00:00 => since = 2026-03-23 00:00 (24h window)
        now = datetime.datetime(2026, 3, 24, 0, 0, 0)

        # Both timestamps at 20:30 but on consecutive days — both within the 24h window
        ts1 = datetime.datetime(2026, 3, 23, 2, 30, 0)  # 2:30 on day 1
        ts2 = datetime.datetime(2026, 3, 23, 20, 30, 0)  # 20:30 on day 1

        # Using same HH:MM on different days within the window:
        # since=2026-03-22 18:00, so let's use a wider window
        # Better: logs at identical HH:MM on two consecutive days
        ts1 = datetime.datetime(2026, 3, 23, 8, 30, 0)
        ts2 = datetime.datetime(2026, 3, 23, 20, 30, 0)

        # Actually, to test cross-day collision properly we need same HH:MM on different dates
        # Set now so that 24h window spans two days at the same time
        now = datetime.datetime(2026, 3, 24, 12, 0, 0)  # since = 2026-03-23 12:00
        ts1 = datetime.datetime(2026, 3, 23, 15, 30, 0)  # 15:30 on day 1
        ts2 = datetime.datetime(2026, 3, 24, 10, 30, 0)  # 10:30 on day 2 (different time, different day)

        # For the actual cross-day collision test: same HH:MM
        # We need logs at e.g. 15:30 on both days within the 24h window
        # But 24h window from 12:00 on Mar 24 goes back to 12:00 on Mar 23
        # So 15:30 on Mar 23 is within window, and we can't have 15:30 on Mar 24 yet (now is 12:00)
        # Use a 48h window instead or pick times carefully
        # Let's test with hours=48 to span two days cleanly

        now = datetime.datetime(2026, 3, 25, 0, 0, 0)
        ts1 = datetime.datetime(2026, 3, 23, 15, 30, 0)  # 15:30 on day 1
        ts2 = datetime.datetime(2026, 3, 24, 15, 30, 0)  # 15:30 on day 2

        mock_session.execute = AsyncMock(return_value=_mock_execute_result([ts1, ts2]))

        with patch("app.repositories.log_repo.datetime") as mock_dt:
            mock_dt.datetime.now.return_value = now
            mock_dt.timezone = datetime.timezone
            mock_dt.timedelta = datetime.timedelta
            result = await repo.get_volume_sparkline(client_id=1, hours=48, bucket_minutes=5)

        # Find the buckets that have non-zero counts
        non_zero = [r for r in result if r["count"] > 0]

        # Must have exactly 2 non-zero buckets (one per day)
        assert len(non_zero) == 2, f"Expected 2 non-zero buckets, got {len(non_zero)}: {non_zero}"

        # Keys should include date, proving cross-day distinction
        keys = [r["time"] for r in non_zero]
        assert "2026-03-23 15:30" in keys
        assert "2026-03-24 15:30" in keys


class TestSparklinePreFilling:
    """Sparkline should pre-fill all time slots with zero counts."""

    @pytest.mark.asyncio
    async def test_24h_returns_288_entries(self, repo, mock_session):
        """24 hours with 5-minute buckets = 288 slots."""
        now = datetime.datetime(2026, 3, 23, 18, 0, 0)

        mock_session.execute = AsyncMock(return_value=_mock_execute_result([]))

        with patch("app.repositories.log_repo.datetime") as mock_dt:
            mock_dt.datetime.now.return_value = now
            mock_dt.timezone = datetime.timezone
            mock_dt.timedelta = datetime.timedelta
            result = await repo.get_volume_sparkline(client_id=1, hours=24, bucket_minutes=5)

        # 24h / 5min = 288 slots (may be 288 or 289 depending on boundary)
        assert len(result) >= 288, f"Expected ~288 entries, got {len(result)}"

    @pytest.mark.asyncio
    async def test_empty_logs_returns_zero_counts(self, repo, mock_session):
        """When no logs exist, all entries should have count=0."""
        now = datetime.datetime(2026, 3, 23, 18, 0, 0)

        mock_session.execute = AsyncMock(return_value=_mock_execute_result([]))

        with patch("app.repositories.log_repo.datetime") as mock_dt:
            mock_dt.datetime.now.return_value = now
            mock_dt.timezone = datetime.timezone
            mock_dt.timedelta = datetime.timedelta
            result = await repo.get_volume_sparkline(client_id=1, hours=24, bucket_minutes=5)

        assert all(r["count"] == 0 for r in result), "All entries should have count=0 when no logs"
        assert len(result) >= 288


class TestSparklineKeyFormat:
    """Bucket keys must be ISO format and chronologically sorted."""

    @pytest.mark.asyncio
    async def test_keys_are_iso_format(self, repo, mock_session):
        """Keys should be in YYYY-MM-DD HH:MM format."""
        now = datetime.datetime(2026, 3, 23, 18, 0, 0)

        ts1 = datetime.datetime(2026, 3, 23, 10, 15, 30)
        mock_session.execute = AsyncMock(return_value=_mock_execute_result([ts1]))

        with patch("app.repositories.log_repo.datetime") as mock_dt:
            mock_dt.datetime.now.return_value = now
            mock_dt.timezone = datetime.timezone
            mock_dt.timedelta = datetime.timedelta
            result = await repo.get_volume_sparkline(client_id=1, hours=24, bucket_minutes=5)

        # All keys should match YYYY-MM-DD HH:MM pattern
        import re
        pattern = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
        for entry in result:
            assert pattern.match(entry["time"]), f"Key '{entry['time']}' doesn't match ISO format"

    @pytest.mark.asyncio
    async def test_keys_are_chronologically_sorted(self, repo, mock_session):
        """Result entries should be in chronological order."""
        now = datetime.datetime(2026, 3, 23, 18, 0, 0)

        mock_session.execute = AsyncMock(return_value=_mock_execute_result([]))

        with patch("app.repositories.log_repo.datetime") as mock_dt:
            mock_dt.datetime.now.return_value = now
            mock_dt.timezone = datetime.timezone
            mock_dt.timedelta = datetime.timedelta
            result = await repo.get_volume_sparkline(client_id=1, hours=24, bucket_minutes=5)

        keys = [r["time"] for r in result]
        assert keys == sorted(keys), "Keys should be in chronological order"
