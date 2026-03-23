"""GeoIP service — IP to country code lookup with graceful fallback.

Uses MaxMind GeoLite2 database via geoip2 library.
Gracefully returns None if database file is missing or lookup fails.
"""

from __future__ import annotations

import logging

from app.config import settings

logger = logging.getLogger(__name__)

_reader = None
_reader_initialized = False


def get_reader():
    """Get or create the GeoIP2 database reader (singleton).

    Returns None if geoip2 is not installed or DB file is missing.
    """
    global _reader, _reader_initialized

    if _reader_initialized:
        return _reader

    _reader_initialized = True

    db_path = getattr(settings, "GEOIP_DB_PATH", "")
    if not db_path:
        logger.warning("GEOIP_DB_PATH not configured — geo lookups disabled")
        return None

    try:
        import geoip2.database
        _reader = geoip2.database.Reader(db_path)
        logger.info("GeoIP database loaded from %s", db_path)
    except FileNotFoundError:
        logger.warning("GeoIP database not found at %s — geo lookups disabled", db_path)
    except Exception:
        logger.warning("Failed to load GeoIP database from %s", db_path, exc_info=True)

    return _reader


def lookup_country(ip: str) -> str | None:
    """Look up ISO country code for an IP address.

    Returns 2-letter country code (e.g. 'BR', 'US') or None if lookup fails.
    """
    reader = get_reader()
    if reader is None:
        return None

    try:
        response = reader.country(ip)
        return response.country.iso_code
    except Exception:
        logger.debug("GeoIP lookup failed for %s", ip, exc_info=True)
        return None


def reset_reader() -> None:
    """Reset the singleton reader (for testing)."""
    global _reader, _reader_initialized
    if _reader is not None:
        try:
            _reader.close()
        except Exception:
            pass
    _reader = None
    _reader_initialized = False
