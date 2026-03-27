"""Tests for chart service SVG generation."""
import pytest

from app.services.chart_service import (
    render_sparkline_svg,
    render_gauge_svg,
    render_severity_bars_svg,
    render_score_trend_svg,
)


class TestRenderSparklineSvg:
    """Tests for sparkline SVG generation."""

    def test_returns_svg_string(self):
        data = [
            {"time": "2026-01-01", "ms": 120},
            {"time": "2026-01-02", "ms": 130},
            {"time": "2026-01-03", "ms": 115},
        ]
        result = render_sparkline_svg(data)
        assert "<svg" in result

    def test_no_xml_declaration(self):
        data = [{"time": "2026-01-01", "ms": 100}]
        result = render_sparkline_svg(data)
        assert "<?xml" not in result

    def test_empty_data_returns_svg(self):
        result = render_sparkline_svg([])
        assert "<svg" in result

    def test_custom_color(self):
        data = [{"time": "t1", "ms": 50}, {"time": "t2", "ms": 60}]
        result = render_sparkline_svg(data, color="#ff0000")
        assert "<svg" in result


class TestRenderGaugeSvg:
    """Tests for gauge SVG generation."""

    def test_returns_svg_string(self):
        result = render_gauge_svg(85, "#0066FF")
        assert "<svg" in result

    def test_no_xml_declaration(self):
        result = render_gauge_svg(85, "#0066FF")
        assert "<?xml" not in result

    def test_score_zero(self):
        result = render_gauge_svg(0, "#ef4444")
        assert "<svg" in result

    def test_score_100(self):
        result = render_gauge_svg(100, "#22c55e")
        assert "<svg" in result

    def test_custom_size(self):
        result = render_gauge_svg(75, "#0066FF", size=200)
        assert "<svg" in result


class TestRenderSeverityBarsSvg:
    """Tests for severity bars SVG generation."""

    def test_returns_svg_string(self):
        categories = [
            {"name": "CVE", "score": 80},
            {"name": "Logs", "score": 60},
            {"name": "Uptime", "score": 95},
        ]
        result = render_severity_bars_svg(categories)
        assert "<svg" in result

    def test_no_xml_declaration(self):
        categories = [{"name": "Test", "score": 50}]
        result = render_severity_bars_svg(categories)
        assert "<?xml" not in result

    def test_empty_categories(self):
        result = render_severity_bars_svg([])
        assert "<svg" in result

    def test_all_score_ranges(self):
        """Test that all color ranges work (green, blue, amber, red)."""
        categories = [
            {"name": "Excellent", "score": 95},
            {"name": "Good", "score": 75},
            {"name": "Attention", "score": 55},
            {"name": "Critical", "score": 30},
        ]
        result = render_severity_bars_svg(categories)
        assert "<svg" in result


class TestRenderScoreTrendSvg:
    """Tests for score trend SVG generation (RPT-03)."""

    def test_returns_svg_string(self):
        data = [
            {"date": "01/03", "score": 85},
            {"date": "02/03", "score": 88},
            {"date": "03/03", "score": 82},
        ]
        result = render_score_trend_svg(data)
        assert "<svg" in result

    def test_no_xml_declaration(self):
        data = [{"date": "01/03", "score": 90}]
        result = render_score_trend_svg(data)
        assert "<?xml" not in result

    def test_empty_data_returns_svg(self):
        result = render_score_trend_svg([])
        assert "<svg" in result

    def test_single_data_point(self):
        data = [{"date": "15/03", "score": 75}]
        result = render_score_trend_svg(data)
        assert "<svg" in result

    def test_custom_colors(self):
        data = [{"date": "01/03", "score": 50}, {"date": "02/03", "score": 60}]
        result = render_score_trend_svg(data, line_color="#ff0000")
        assert "<svg" in result
