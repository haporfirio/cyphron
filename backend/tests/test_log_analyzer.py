"""Tests for log analyzer Celery tasks."""

import datetime
from collections import defaultdict
from unittest.mock import patch, MagicMock

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker, Session

from app.models import Base, Client, AccessLog, LogDetection, Alert, MonitorConfig


def _make_sync_engine():
    """Create a sync in-memory SQLite engine for testing Celery tasks."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


def _make_session(engine) -> Session:
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    return factory()


def _seed_client(db: Session, api_key: str = "test-key", expected_countries=None) -> Client:
    """Create a test client."""
    client = Client(
        name="Test Client",
        contact_email="test@example.com",
        api_key=api_key,
        expected_countries=expected_countries,
    )
    db.add(client)
    db.flush()
    # Create a MonitorConfig with log_analysis_enabled
    config = MonitorConfig(
        client_id=client.id,
        log_analysis_enabled=True,
    )
    db.add(config)
    db.flush()
    return client


def _seed_log(db: Session, client_id: int, **overrides) -> AccessLog:
    """Create a test access log entry."""
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    defaults = {
        "client_id": client_id,
        "source_ip": "1.2.3.4",
        "method": "GET",
        "path": "/index.html",
        "status_code": 200,
        "body_bytes_sent": 100,
        "user_agent": "Mozilla/5.0",
        "log_format": "nginx",
        "logged_at": now,
        "ingested_at": now,
    }
    defaults.update(overrides)
    log = AccessLog(**defaults)
    db.add(log)
    db.flush()
    return log


@patch("app.monitors.log_analyzer.get_sync_db")
@patch("app.monitors.log_analyzer.lookup_country", return_value=None)
def test_process_client_logs_detects_sqli(mock_geo, mock_db):
    """process_client_logs detects SQL injection and creates LogDetection + Alert."""
    engine = _make_sync_engine()
    db = _make_session(engine)

    client = _seed_client(db)
    # Insert log with SQL injection in path
    _seed_log(db, client.id, path="/search?q=1' OR '1'='1", source_ip="10.0.0.1")
    db.commit()

    mock_db.return_value.__enter__ = MagicMock(return_value=db)
    mock_db.return_value.__exit__ = MagicMock(return_value=False)

    from app.monitors.log_analyzer import process_client_logs
    process_client_logs(client.id)

    # Check LogDetection was created
    detections = db.execute(
        select(LogDetection).where(LogDetection.client_id == client.id)
    ).scalars().all()
    assert len(detections) >= 1
    sqli_det = [d for d in detections if d.detection_type == "sqli"]
    assert len(sqli_det) >= 1
    assert sqli_det[0].severity == "high"

    # Check Alert was created
    alerts = db.execute(
        select(Alert).where(Alert.client_id == client.id)
    ).scalars().all()
    assert len(alerts) >= 1

    db.close()


@patch("app.monitors.log_analyzer.get_sync_db")
@patch("app.monitors.log_analyzer.lookup_country", return_value=None)
def test_process_client_logs_dispatches_ai_summary(mock_geo, mock_db):
    """process_client_logs dispatches generate_on_demand_summary.delay for HIGH/CRITICAL alerts."""
    engine = _make_sync_engine()
    db = _make_session(engine)

    client = _seed_client(db)
    _seed_log(db, client.id, path="/search?q=1' OR '1'='1", source_ip="10.0.0.1")
    db.commit()

    mock_db.return_value.__enter__ = MagicMock(return_value=db)
    mock_db.return_value.__exit__ = MagicMock(return_value=False)

    with patch("app.monitors.log_analyzer._dispatch_ai_summary") as mock_dispatch:
        from app.monitors.log_analyzer import process_client_logs
        process_client_logs(client.id)
        # Should have been called at least once for HIGH detection
        assert mock_dispatch.called

    db.close()


@patch("app.monitors.log_analyzer.get_sync_db")
def test_check_rate_spikes_creates_alert(mock_db):
    """check_rate_spikes creates alert when volume exceeds 3x baseline."""
    engine = _make_sync_engine()
    db = _make_session(engine)

    client = _seed_client(db)

    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    # Seed baseline data: ~10 logs per 5 min window over 8 days
    for day in range(8, 0, -1):
        for hour in range(0, 24, 1):
            t = now - datetime.timedelta(days=day, hours=hour)
            _seed_log(db, client.id, ingested_at=t, logged_at=t)

    # Seed current window with a spike: 100 logs in last 5 min
    for i in range(100):
        t = now - datetime.timedelta(seconds=i * 2)
        _seed_log(db, client.id, ingested_at=t, logged_at=t, source_ip=f"10.0.{i % 256}.{i // 256}")

    db.commit()

    mock_db.return_value.__enter__ = MagicMock(return_value=db)
    mock_db.return_value.__exit__ = MagicMock(return_value=False)

    from app.monitors.log_analyzer import check_rate_spikes
    check_rate_spikes()

    # Check that a rate spike detection was created
    detections = db.execute(
        select(LogDetection).where(
            LogDetection.client_id == client.id,
            LogDetection.detection_type == "rate_spike",
        )
    ).scalars().all()
    assert len(detections) >= 1

    # Check alert
    alerts = db.execute(
        select(Alert).where(
            Alert.client_id == client.id,
            Alert.alert_type == "rate_spike",
        )
    ).scalars().all()
    assert len(alerts) >= 1

    db.close()


@patch("app.monitors.log_analyzer.get_sync_db")
def test_check_brute_force_creates_critical_alert(mock_db):
    """check_brute_force creates CRITICAL alert when threshold exceeded."""
    engine = _make_sync_engine()
    db = _make_session(engine)

    client = _seed_client(db)
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    # Seed 15 failed auth attempts from same IP
    for i in range(15):
        _seed_log(
            db, client.id,
            status_code=401,
            source_ip="192.168.1.100",
            path="/api/login",
            ingested_at=now - datetime.timedelta(seconds=i * 10),
            logged_at=now - datetime.timedelta(seconds=i * 10),
        )
    db.commit()

    mock_db.return_value.__enter__ = MagicMock(return_value=db)
    mock_db.return_value.__exit__ = MagicMock(return_value=False)

    with patch("app.monitors.log_analyzer._dispatch_ai_summary") as mock_ai:
        from app.monitors.log_analyzer import check_brute_force
        check_brute_force()

        # AI summary should be dispatched for CRITICAL alert
        assert mock_ai.called

    detections = db.execute(
        select(LogDetection).where(
            LogDetection.client_id == client.id,
            LogDetection.detection_type == "brute_force",
        )
    ).scalars().all()
    assert len(detections) >= 1
    assert detections[0].severity == "critical"

    alerts = db.execute(
        select(Alert).where(
            Alert.client_id == client.id,
            Alert.alert_type == "brute_force",
        )
    ).scalars().all()
    assert len(alerts) >= 1

    db.close()


@patch("app.monitors.log_analyzer.get_sync_db")
@patch("app.monitors.log_analyzer.lookup_country", return_value="CN")
def test_geo_anomaly_creates_info_alert(mock_geo, mock_db):
    """Geo anomaly detection creates INFO alert for unexpected country."""
    engine = _make_sync_engine()
    db = _make_session(engine)

    client = _seed_client(db, expected_countries=["BR", "US"])
    _seed_log(db, client.id, source_ip="8.8.8.8", country_code=None)
    db.commit()

    mock_db.return_value.__enter__ = MagicMock(return_value=db)
    mock_db.return_value.__exit__ = MagicMock(return_value=False)

    from app.monitors.log_analyzer import process_client_logs
    process_client_logs(client.id)

    detections = db.execute(
        select(LogDetection).where(
            LogDetection.client_id == client.id,
            LogDetection.detection_type == "geo_anomaly",
        )
    ).scalars().all()
    assert len(detections) >= 1
    assert detections[0].severity == "info"

    db.close()


@patch("app.monitors.log_analyzer.get_sync_db")
def test_purge_old_logs_deletes_old_keeps_new(mock_db):
    """purge_old_logs deletes records older than LOG_RETENTION_DAYS and keeps newer ones."""
    engine = _make_sync_engine()
    db = _make_session(engine)

    client = _seed_client(db)
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    # Old log (100 days ago)
    old_log = _seed_log(
        db, client.id,
        ingested_at=now - datetime.timedelta(days=100),
        logged_at=now - datetime.timedelta(days=100),
    )
    # Recent log (1 day ago)
    new_log = _seed_log(
        db, client.id,
        ingested_at=now - datetime.timedelta(days=1),
        logged_at=now - datetime.timedelta(days=1),
    )
    db.commit()

    old_id = old_log.id
    new_id = new_log.id

    mock_db.return_value.__enter__ = MagicMock(return_value=db)
    mock_db.return_value.__exit__ = MagicMock(return_value=False)

    from app.monitors.log_analyzer import purge_old_logs
    purge_old_logs()

    # Old log should be deleted
    remaining = db.execute(select(AccessLog)).scalars().all()
    remaining_ids = [r.id for r in remaining]
    assert old_id not in remaining_ids
    assert new_id in remaining_ids

    db.close()
