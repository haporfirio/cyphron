"""Unit tests for monitor_service: alert lifecycle, per-client intervals, and Telegram dispatch.

Uses in-memory SQLite with sync engine to test the sync-session-based monitor service
functions (create_or_escalate_alert, auto_resolve_alerts, should_check_client, etc.)
"""
import datetime
from unittest.mock import patch, MagicMock

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session

from app.models.base import Base
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.client import Client
from app.models.monitor_result import MonitorResult
from app.models.monitor_config import MonitorConfig
from app.models.operator_settings import OperatorSettings
from app.services.monitor_service import (
    create_or_escalate_alert,
    auto_resolve_alerts,
    find_active_alert,
    count_recent_failures,
    should_check_client,
    get_monitor_config,
    get_operators_for_notification,
    ESCALATION_MINUTES,
    FLAPPING_THRESHOLD,
    FLAPPING_WINDOW_MINUTES,
)


@pytest.fixture
def sync_engine():
    """Create an in-memory SQLite sync engine for tests."""
    engine = create_engine("sqlite://")

    # Enable foreign keys for SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db(sync_engine):
    """Create a sync session for tests."""
    session_factory = sessionmaker(bind=sync_engine, class_=Session, expire_on_commit=False)
    session = session_factory()
    yield session
    session.close()


@pytest.fixture
def test_client(db):
    """Create a test client."""
    client = Client(name="Test Client", contact_email="test@test.com")
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


@pytest.fixture
def test_operator(db):
    """Create a test user with operator settings for Telegram notifications."""
    from app.models.user import User

    user = User(
        email="op@cyphron.com",
        name="Test Op",
        password_hash="hashed",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    settings = OperatorSettings(
        user_id=user.id,
        telegram_chat_id="123456789",
        telegram_enabled=True,
    )
    db.add(settings)
    db.commit()
    db.refresh(settings)
    return settings


class TestCreateOrEscalateAlert:
    """Tests for create_or_escalate_alert: dedup, escalation (D-01), anti-flapping (D-03)."""

    def test_creates_high_alert_on_first_failure(self, db, test_client):
        """D-01: First failure creates a HIGH alert."""
        alert = create_or_escalate_alert(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            title="https://test.com fora do ar",
            description="Endpoint returned 503",
            recommended_action="Check server",
        )
        db.commit()

        assert alert.severity == AlertSeverity.HIGH
        assert alert.status == AlertStatus.UNREAD
        assert alert.alert_type == "uptime_down"
        assert alert.client_id == test_client.id

    def test_escalates_to_critical_after_threshold(self, db, test_client):
        """D-01: After ESCALATION_MINUTES, HIGH becomes CRITICAL."""
        # Create an alert that was created 15 minutes ago
        old_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(minutes=15)
        alert = Alert(
            client_id=test_client.id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.UNREAD,
            alert_type="uptime_down",
            title="https://test.com fora do ar",
            description="Endpoint down",
            recommended_action="Check server",
            created_at=old_time,
        )
        db.add(alert)
        db.commit()

        # Now call create_or_escalate for the same target
        escalated = create_or_escalate_alert(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            title="https://test.com fora do ar",
            description="Still down",
            recommended_action="Check server",
        )
        db.commit()

        assert escalated.id == alert.id
        assert escalated.severity == AlertSeverity.CRITICAL

    def test_deduplication_returns_existing_alert(self, db, test_client):
        """Duplicate alerts for same client/type/target return the existing alert."""
        alert1 = create_or_escalate_alert(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            title="https://test.com fora do ar",
            description="Down",
            recommended_action="Check",
        )
        db.commit()

        alert2 = create_or_escalate_alert(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            title="https://test.com fora do ar",
            description="Still down",
            recommended_action="Check",
        )
        db.commit()

        assert alert2.id == alert1.id  # Same alert reused

    @patch("app.services.monitor_service._dispatch_telegram")
    def test_dispatches_telegram_on_new_alert(self, mock_dispatch, db, test_client):
        """ALRT-01: New HIGH alert triggers Telegram dispatch."""
        create_or_escalate_alert(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            title="https://test.com fora do ar",
            description="Down",
            recommended_action="Check",
        )
        db.commit()

        mock_dispatch.assert_called_once()
        call_args = mock_dispatch.call_args
        assert call_args[0][1] == test_client.id  # client_id

    @patch("app.services.monitor_service._dispatch_telegram")
    def test_dispatches_telegram_on_escalation(self, mock_dispatch, db, test_client):
        """ALRT-01: Escalation to CRITICAL also triggers Telegram dispatch."""
        old_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(minutes=15)
        alert = Alert(
            client_id=test_client.id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.UNREAD,
            alert_type="uptime_down",
            title="https://test.com fora do ar",
            description="Down",
            recommended_action="Check",
            created_at=old_time,
        )
        db.add(alert)
        db.commit()

        create_or_escalate_alert(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            title="https://test.com fora do ar",
            description="Still down",
            recommended_action="Check",
        )
        db.commit()

        mock_dispatch.assert_called_once()


class TestAntiFlapping:
    """Tests for anti-flapping behavior (D-03)."""

    def test_anti_flapping_updates_title_when_threshold_met(self, db, test_client):
        """D-03: 3+ failures in window triggers flapping update."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        # Create existing unresolved alert
        alert = Alert(
            client_id=test_client.id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.UNREAD,
            alert_type="uptime_down",
            title="https://test.com fora do ar",
            description="Down",
            recommended_action="Check",
            created_at=now - datetime.timedelta(minutes=2),
        )
        db.add(alert)
        db.commit()

        # Create 3 failure results within the flapping window
        for i in range(FLAPPING_THRESHOLD):
            result = MonitorResult(
                client_id=test_client.id,
                monitor_type="uptime",
                target="https://test.com",
                status="down",
                checked_at=now - datetime.timedelta(minutes=i),
            )
            db.add(result)
        db.commit()

        # Trigger another failure -- should detect flapping
        updated = create_or_escalate_alert(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            title="https://test.com fora do ar",
            description="Down again",
            recommended_action="Check",
        )
        db.commit()

        assert "instavel" in updated.title
        assert updated.technical_data is not None
        assert updated.technical_data.get("flap_count") >= FLAPPING_THRESHOLD


class TestAutoResolveAlerts:
    """Tests for auto_resolve_alerts (D-02)."""

    def test_resolves_active_alerts_and_records_downtime(self, db, test_client):
        """D-02: Auto-resolve marks alerts RESOLVED with downtime_seconds."""
        created_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) - datetime.timedelta(minutes=5)
        alert = Alert(
            client_id=test_client.id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.UNREAD,
            alert_type="uptime_down",
            title="https://test.com fora do ar",
            description="Down",
            recommended_action="Check",
            created_at=created_time,
        )
        db.add(alert)
        db.commit()

        resolved = auto_resolve_alerts(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
            resolution_detail="Endpoint recovered with 200 OK",
        )
        db.commit()

        assert len(resolved) == 1
        assert resolved[0].status == AlertStatus.RESOLVED
        assert resolved[0].resolved_at is not None
        assert resolved[0].technical_data["downtime_seconds"] >= 300  # ~5 minutes
        assert "recovered" in resolved[0].technical_data["resolution"]

    def test_does_not_resolve_already_resolved_alerts(self, db, test_client):
        """Already-resolved alerts are not touched."""
        alert = Alert(
            client_id=test_client.id,
            severity=AlertSeverity.HIGH,
            status=AlertStatus.RESOLVED,
            alert_type="uptime_down",
            title="https://test.com fora do ar",
            description="Was down",
            recommended_action="Check",
            resolved_at=datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None),
        )
        db.add(alert)
        db.commit()

        resolved = auto_resolve_alerts(
            db=db,
            client_id=test_client.id,
            alert_type="uptime_down",
            target="https://test.com",
        )

        assert len(resolved) == 0


class TestCountRecentFailures:
    """Tests for count_recent_failures (anti-flapping support)."""

    def test_counts_failures_within_window(self, db, test_client):
        """Returns correct count of failures within the flapping window."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        # 2 failures within window
        for i in range(2):
            db.add(MonitorResult(
                client_id=test_client.id,
                monitor_type="uptime",
                target="https://test.com",
                status="down",
                checked_at=now - datetime.timedelta(minutes=i + 1),
            ))
        # 1 failure outside window
        db.add(MonitorResult(
            client_id=test_client.id,
            monitor_type="uptime",
            target="https://test.com",
            status="down",
            checked_at=now - datetime.timedelta(minutes=FLAPPING_WINDOW_MINUTES + 5),
        ))
        # 1 success within window (should not count)
        db.add(MonitorResult(
            client_id=test_client.id,
            monitor_type="uptime",
            target="https://test.com",
            status="up",
            checked_at=now - datetime.timedelta(minutes=3),
        ))
        db.commit()

        count = count_recent_failures(db, test_client.id, "uptime", "https://test.com")
        assert count == 2


class TestShouldCheckClient:
    """Tests for should_check_client (D-15 per-client interval guard)."""

    def test_returns_true_when_no_prior_result(self, db, test_client):
        """First check for a client should always be allowed."""
        assert should_check_client(db, test_client.id, "uptime") is True

    def test_returns_false_when_checked_recently(self, db, test_client):
        """Should skip check if last result is more recent than configured interval."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        # Add a result from 1 minute ago
        db.add(MonitorResult(
            client_id=test_client.id,
            monitor_type="uptime",
            target="https://test.com",
            status="up",
            checked_at=now - datetime.timedelta(minutes=1),
        ))
        db.commit()

        # Default uptime interval is 3 min, last check was 1 min ago
        assert should_check_client(db, test_client.id, "uptime") is False

    def test_returns_true_when_interval_elapsed(self, db, test_client):
        """Should allow check if enough time has passed since last result."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        # Add a result from 5 minutes ago
        db.add(MonitorResult(
            client_id=test_client.id,
            monitor_type="uptime",
            target="https://test.com",
            status="up",
            checked_at=now - datetime.timedelta(minutes=5),
        ))
        db.commit()

        # Default uptime interval is 3 min, last check was 5 min ago
        assert should_check_client(db, test_client.id, "uptime") is True

    def test_respects_custom_interval(self, db, test_client):
        """Per-client MonitorConfig overrides default interval."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        # Set custom uptime interval to 10 min
        config = MonitorConfig(
            client_id=test_client.id,
            uptime_interval_minutes=10,
            blacklist_interval_minutes=60,
            telegram_muted=False,
        )
        db.add(config)

        # Add a result from 5 minutes ago
        db.add(MonitorResult(
            client_id=test_client.id,
            monitor_type="uptime",
            target="https://test.com",
            status="up",
            checked_at=now - datetime.timedelta(minutes=5),
        ))
        db.commit()

        # Custom interval is 10 min, last check was 5 min ago -> skip
        assert should_check_client(db, test_client.id, "uptime") is False

    def test_always_returns_true_for_ssl(self, db, test_client):
        """SSL checks are daily via crontab, not subject to interval guard."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        db.add(MonitorResult(
            client_id=test_client.id,
            monitor_type="ssl",
            target="test.com",
            status="ok",
            checked_at=now - datetime.timedelta(seconds=10),  # checked 10s ago
        ))
        db.commit()

        assert should_check_client(db, test_client.id, "ssl") is True

    def test_always_returns_true_for_domain(self, db, test_client):
        """Domain checks are daily via crontab, not subject to interval guard."""
        now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

        db.add(MonitorResult(
            client_id=test_client.id,
            monitor_type="domain",
            target="test.com",
            status="ok",
            checked_at=now - datetime.timedelta(seconds=10),
        ))
        db.commit()

        assert should_check_client(db, test_client.id, "domain") is True


class TestGetOperatorsForNotification:
    """Tests for Telegram notification eligibility (D-13 muting)."""

    def test_returns_enabled_operators(self, db, test_client, test_operator):
        """Returns operators with telegram_enabled=True and chat_id set."""
        operators = get_operators_for_notification(db, test_client.id)
        assert len(operators) == 1
        assert operators[0].telegram_chat_id == "123456789"

    def test_respects_telegram_muting(self, db, test_client, test_operator):
        """D-13: Returns empty list when client has telegram_muted=True."""
        config = MonitorConfig(
            client_id=test_client.id,
            uptime_interval_minutes=3,
            blacklist_interval_minutes=60,
            telegram_muted=True,
        )
        db.add(config)
        db.commit()

        operators = get_operators_for_notification(db, test_client.id)
        assert len(operators) == 0

    def test_excludes_disabled_operators(self, db, test_client):
        """Operators with telegram_enabled=False are excluded."""
        from app.models.user import User

        user = User(
            email="disabled@cyphron.com",
            name="Disabled Op",
            password_hash="hashed",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

        settings = OperatorSettings(
            user_id=user.id,
            telegram_chat_id="987654321",
            telegram_enabled=False,
        )
        db.add(settings)
        db.commit()

        operators = get_operators_for_notification(db, test_client.id)
        assert len(operators) == 0
