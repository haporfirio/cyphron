"""Tests for the Celery score calculator task."""

import pytest
from unittest.mock import patch, MagicMock


def test_calculate_all_scores_importable():
    """Verify the Celery task can be imported."""
    from app.monitors.score_calculator import calculate_all_scores
    assert calculate_all_scores is not None


def test_calculate_all_scores_is_celery_task():
    """Verify calculate_all_scores is registered as a Celery task."""
    from app.monitors.score_calculator import calculate_all_scores
    assert hasattr(calculate_all_scores, "delay")
    assert hasattr(calculate_all_scores, "apply_async")


def test_celery_beat_includes_score_schedule():
    """Verify the Celery beat schedule includes score calculation."""
    from app.celery_app import celery_app
    schedule = celery_app.conf.beat_schedule
    assert "calculate-scores-daily" in schedule
    entry = schedule["calculate-scores-daily"]
    assert entry["task"] == "app.monitors.score_calculator.calculate_all_scores"


def test_celery_beat_score_schedule_time():
    """Verify score calculation runs at 06:30 UTC."""
    from app.celery_app import celery_app
    entry = celery_app.conf.beat_schedule["calculate-scores-daily"]
    crontab = entry["schedule"]
    assert crontab.hour == {6}
    assert crontab.minute == {30}


@patch("app.monitors.score_calculator.get_sync_db")
def test_calculate_all_scores_iterates_clients(mock_db):
    """Verify task iterates all clients and attempts score calculation."""
    from app.monitors.score_calculator import calculate_all_scores

    # Mock client objects
    client1 = MagicMock()
    client1.id = 1
    client1.name = "Test Client 1"
    client2 = MagicMock()
    client2.id = 2
    client2.name = "Test Client 2"

    mock_session = MagicMock()
    mock_session.execute.return_value.scalars.return_value.all.return_value = [
        client1, client2
    ]
    mock_db.return_value.__enter__ = MagicMock(return_value=mock_session)
    mock_db.return_value.__exit__ = MagicMock(return_value=False)

    with patch("app.monitors.score_calculator._calculate_client_score") as mock_calc:
        calculate_all_scores()
        assert mock_calc.call_count == 2
        mock_calc.assert_any_call(mock_session, client1)
        mock_calc.assert_any_call(mock_session, client2)


def test_score_calculator_uses_sync_db():
    """Verify score calculator imports get_sync_db (not async)."""
    import inspect
    from app.monitors import score_calculator
    source = inspect.getsource(score_calculator)
    assert "get_sync_db" in source
    assert "AsyncSession" not in source


def test_score_calculator_creates_security_score():
    """Verify score calculator creates SecurityScore model."""
    import inspect
    from app.monitors import score_calculator
    source = inspect.getsource(score_calculator)
    assert "SecurityScore" in source
    assert "db.add(score)" in source
