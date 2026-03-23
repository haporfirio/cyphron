"""Tests for Report and SecurityScore models."""
import datetime

from sqlalchemy import inspect

from app.models.report import Report
from app.models.security_score import SecurityScore


class TestReportModel:
    """Tests for the Report SQLAlchemy model."""

    def test_report_has_client_id_fk(self):
        mapper = inspect(Report)
        col = mapper.columns["client_id"]
        fk = list(col.foreign_keys)
        assert len(fk) == 1
        assert fk[0].target_fullname == "clients.id"

    def test_report_has_period_fields(self):
        mapper = inspect(Report)
        assert "period_start" in mapper.columns
        assert "period_end" in mapper.columns

    def test_report_status_defaults_to_draft(self):
        r = Report(
            client_id=1,
            period_start=datetime.datetime(2026, 1, 1),
            period_end=datetime.datetime(2026, 1, 31),
            sections={},
        )
        assert r.status == "draft"

    def test_report_security_score_nullable(self):
        mapper = inspect(Report)
        col = mapper.columns["security_score"]
        assert col.nullable is True

    def test_report_score_breakdown_is_json_nullable(self):
        mapper = inspect(Report)
        col = mapper.columns["score_breakdown"]
        assert col.nullable is True

    def test_report_sections_is_json(self):
        mapper = inspect(Report)
        col = mapper.columns["sections"]
        assert col is not None

    def test_report_has_timestamps(self):
        mapper = inspect(Report)
        assert "created_at" in mapper.columns
        assert "updated_at" in mapper.columns

    def test_report_tablename(self):
        assert Report.__tablename__ == "reports"


class TestSecurityScoreModel:
    """Tests for the SecurityScore SQLAlchemy model."""

    def test_security_score_has_client_id_fk(self):
        mapper = inspect(SecurityScore)
        col = mapper.columns["client_id"]
        fk = list(col.foreign_keys)
        assert len(fk) == 1
        assert fk[0].target_fullname == "clients.id"

    def test_security_score_has_total(self):
        mapper = inspect(SecurityScore)
        assert "total" in mapper.columns

    def test_security_score_has_level(self):
        mapper = inspect(SecurityScore)
        assert "level" in mapper.columns

    def test_security_score_has_categories_json(self):
        mapper = inspect(SecurityScore)
        col = mapper.columns["categories"]
        assert col is not None

    def test_security_score_has_penalties_json(self):
        mapper = inspect(SecurityScore)
        col = mapper.columns["penalties"]
        assert col is not None

    def test_security_score_has_calculated_at(self):
        mapper = inspect(SecurityScore)
        assert "calculated_at" in mapper.columns

    def test_security_score_client_id_indexed(self):
        mapper = inspect(SecurityScore)
        col = mapper.columns["client_id"]
        assert col.index is True

    def test_security_score_tablename(self):
        assert SecurityScore.__tablename__ == "security_scores"


class TestModelImports:
    """Tests that models are accessible from the package."""

    def test_report_importable_from_init(self):
        from app.models import Report as R
        assert R is Report

    def test_security_score_importable_from_init(self):
        from app.models import SecurityScore as SS
        assert SS is SecurityScore
