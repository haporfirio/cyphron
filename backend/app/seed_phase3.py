"""Seed script for Phase 3 deep monitoring sample data.

Adds access logs, log detections, technologies, CVE findings,
AI summaries, and Cloudflare snapshots for existing seeded clients.

Usage:
    cd backend && python -m app.seed_phase3
"""

import asyncio
import secrets
import sys
import os
from datetime import datetime, timezone, timedelta

# Ensure backend/ is on the path when run as a module
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models.client import Client
from app.services.encryption_service import encrypt_value, hash_value
from app.models.access_log import AccessLog
from app.models.log_detection import LogDetection
from app.models.technology import Technology
from app.models.cve_finding import CveFinding
from app.models.ai_summary import AiSummary
from app.models.cloudflare_snapshot import CloudflareSnapshot


def _utcnow() -> datetime:
    """Timezone-naive UTC now (consistent with project convention)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# --- Access log generators ---

CLEAN_PATHS = [
    "/", "/about", "/contact", "/products", "/services",
    "/blog", "/blog/post-1", "/blog/post-2", "/assets/style.css",
    "/assets/main.js", "/images/logo.png", "/api/health",
    "/sitemap.xml", "/robots.txt", "/favicon.ico",
]

CLEAN_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_2_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Mobile/15E148 Safari/604.1",
    "Googlebot/2.1 (+http://www.google.com/bot.html)",
]

CLEAN_IPS = [
    "177.38.42.100", "177.38.42.101", "200.147.35.20", "201.17.132.5",
    "72.14.192.3", "34.102.136.180", "66.249.66.1",
]

MALICIOUS_IP_SQLI = "203.0.113.42"
MALICIOUS_IP_XSS = "198.51.100.15"
MALICIOUS_IP_TRAVERSAL = "192.0.2.88"
MALICIOUS_IP_SSRF = "10.255.0.1"
MALICIOUS_IP_BRUTE = "198.51.100.7"


def _generate_clean_logs(client_id: int, base_time: datetime) -> list[AccessLog]:
    """Generate 50 clean nginx log entries."""
    logs = []
    for i in range(50):
        t = base_time - timedelta(minutes=i * 3)
        ip = CLEAN_IPS[i % len(CLEAN_IPS)]
        path = CLEAN_PATHS[i % len(CLEAN_PATHS)]
        ua = CLEAN_USER_AGENTS[i % len(CLEAN_USER_AGENTS)]
        status = 200 if i % 7 != 0 else 301
        logs.append(AccessLog(
            client_id=client_id,
            source_ip=ip,
            method="GET",
            path=path,
            status_code=status,
            body_bytes_sent=2326 + i * 10,
            user_agent=ua,
            referer=None,
            country_code="BR" if ip.startswith(("177.", "200.", "201.")) else "US",
            log_format="nginx",
            raw_line=f'{ip} - - [{t.strftime("%d/%b/%Y:%H:%M:%S")} +0000] "GET {path} HTTP/1.1" {status} {2326 + i * 10} "-" "{ua}"',
            logged_at=t,
        ))
    return logs


def _generate_sqli_logs(client_id: int, base_time: datetime) -> list[AccessLog]:
    """Generate 5 SQLi attempt entries."""
    sqli_paths = [
        "/search?q=1' UNION SELECT username,password FROM users--",
        "/products?id=1 OR 1=1",
        "/api/users?filter=admin'--",
        "/login?user=admin' UNION SELECT * FROM information_schema.tables--",
        "/page?id=1; DROP TABLE users;--",
    ]
    logs = []
    for i, path in enumerate(sqli_paths):
        t = base_time - timedelta(minutes=30 + i * 5)
        logs.append(AccessLog(
            client_id=client_id,
            source_ip=MALICIOUS_IP_SQLI,
            method="GET",
            path=path,
            status_code=403,
            body_bytes_sent=0,
            user_agent="sqlmap/1.7.12",
            country_code="CN",
            log_format="nginx",
            raw_line=f'{MALICIOUS_IP_SQLI} - - [{t.strftime("%d/%b/%Y:%H:%M:%S")} +0000] "GET {path} HTTP/1.1" 403 0 "-" "sqlmap/1.7.12"',
            logged_at=t,
        ))
    return logs


def _generate_xss_logs(client_id: int, base_time: datetime) -> list[AccessLog]:
    """Generate 3 XSS attempt entries."""
    xss_paths = [
        '/comment?body=<script>alert("xss")</script>',
        "/search?q=<img src=x onerror=alert(1)>",
        '/profile?name="><script>document.cookie</script>',
    ]
    logs = []
    for i, path in enumerate(xss_paths):
        t = base_time - timedelta(minutes=60 + i * 10)
        logs.append(AccessLog(
            client_id=client_id,
            source_ip=MALICIOUS_IP_XSS,
            method="GET",
            path=path,
            status_code=403,
            body_bytes_sent=0,
            user_agent="Mozilla/5.0 (compatible; MSIE 6.0; Windows NT 5.1)",
            country_code="RU",
            log_format="nginx",
            raw_line=f'{MALICIOUS_IP_XSS} - - [{t.strftime("%d/%b/%Y:%H:%M:%S")} +0000] "GET {path} HTTP/1.1" 403 0 "-" "Mozilla/5.0"',
            logged_at=t,
        ))
    return logs


def _generate_traversal_logs(client_id: int, base_time: datetime) -> list[AccessLog]:
    """Generate 2 directory traversal entries."""
    traversal_paths = [
        "/../../../../etc/passwd",
        "/..%2f..%2f..%2fetc%2fshadow",
    ]
    logs = []
    for i, path in enumerate(traversal_paths):
        t = base_time - timedelta(minutes=90 + i * 15)
        logs.append(AccessLog(
            client_id=client_id,
            source_ip=MALICIOUS_IP_TRAVERSAL,
            method="GET",
            path=path,
            status_code=400,
            body_bytes_sent=0,
            user_agent="DirBuster-1.0-RC1",
            country_code="KR",
            log_format="nginx",
            raw_line=f'{MALICIOUS_IP_TRAVERSAL} - - [{t.strftime("%d/%b/%Y:%H:%M:%S")} +0000] "GET {path} HTTP/1.1" 400 0 "-" "DirBuster-1.0-RC1"',
            logged_at=t,
        ))
    return logs


def _generate_ssrf_logs(client_id: int, base_time: datetime) -> list[AccessLog]:
    """Generate 1 SSRF attempt entry."""
    t = base_time - timedelta(minutes=120)
    return [AccessLog(
        client_id=client_id,
        source_ip=MALICIOUS_IP_SSRF,
        method="GET",
        path="/proxy?url=http://169.254.169.254/latest/meta-data/iam/security-credentials/",
        status_code=403,
        body_bytes_sent=0,
        user_agent="python-requests/2.31.0",
        country_code=None,
        log_format="nginx",
        raw_line=f'{MALICIOUS_IP_SSRF} - - [{t.strftime("%d/%b/%Y:%H:%M:%S")} +0000] "GET /proxy?url=http://169.254.169.254/latest/meta-data/iam/security-credentials/ HTTP/1.1" 403 0 "-" "python-requests/2.31.0"',
        logged_at=t,
    )]


def _generate_brute_force_logs(client_id: int, base_time: datetime) -> list[AccessLog]:
    """Generate 10 brute force entries (401 status from same IP)."""
    logs = []
    for i in range(10):
        t = base_time - timedelta(minutes=45, seconds=i * 18)
        logs.append(AccessLog(
            client_id=client_id,
            source_ip=MALICIOUS_IP_BRUTE,
            method="POST",
            path="/login",
            status_code=401,
            body_bytes_sent=0,
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            country_code="RU",
            log_format="nginx",
            raw_line=f'{MALICIOUS_IP_BRUTE} - - [{t.strftime("%d/%b/%Y:%H:%M:%S")} +0000] "POST /login HTTP/1.1" 401 0 "-" "Mozilla/5.0"',
            logged_at=t,
        ))
    return logs


def _build_log_detections(client_id: int, base_time: datetime) -> list[LogDetection]:
    """Build sample log detection records matching malicious log entries."""
    return [
        LogDetection(
            client_id=client_id,
            detection_type="sqli",
            severity="high",
            source_ip=MALICIOUS_IP_SQLI,
            path="/search?q=1' UNION SELECT username,password FROM users--",
            description="SQL injection attempt detected: UNION SELECT pattern in query parameter",
            matched_pattern="UNION.*SELECT",
            count=3,
            details={"sample_paths": [
                "/search?q=1' UNION SELECT username,password FROM users--",
                "/api/users?filter=admin'--",
                "/login?user=admin' UNION SELECT * FROM information_schema.tables--",
            ]},
            detected_at=base_time - timedelta(minutes=30),
        ),
        LogDetection(
            client_id=client_id,
            detection_type="sqli",
            severity="high",
            source_ip=MALICIOUS_IP_SQLI,
            path="/page?id=1; DROP TABLE users;--",
            description="SQL injection attempt detected: DROP TABLE statement in query parameter",
            matched_pattern="DROP\\s+TABLE",
            count=2,
            details={"sample_paths": [
                "/products?id=1 OR 1=1",
                "/page?id=1; DROP TABLE users;--",
            ]},
            detected_at=base_time - timedelta(minutes=35),
        ),
        LogDetection(
            client_id=client_id,
            detection_type="xss",
            severity="high",
            source_ip=MALICIOUS_IP_XSS,
            path='/comment?body=<script>alert("xss")</script>',
            description="Cross-site scripting (XSS) attempt detected: script tag injection",
            matched_pattern="<script.*?>",
            count=3,
            details={"sample_paths": [
                '/comment?body=<script>alert("xss")</script>',
                "/search?q=<img src=x onerror=alert(1)>",
                '/profile?name="><script>document.cookie</script>',
            ]},
            detected_at=base_time - timedelta(minutes=60),
        ),
        LogDetection(
            client_id=client_id,
            detection_type="traversal",
            severity="high",
            source_ip=MALICIOUS_IP_TRAVERSAL,
            path="/../../../../etc/passwd",
            description="Directory traversal attempt detected: path traversal pattern",
            matched_pattern="\\.\\./",
            count=2,
            details={"sample_paths": [
                "/../../../../etc/passwd",
                "/..%2f..%2f..%2fetc%2fshadow",
            ]},
            detected_at=base_time - timedelta(minutes=90),
        ),
        LogDetection(
            client_id=client_id,
            detection_type="brute_force",
            severity="critical",
            source_ip=MALICIOUS_IP_BRUTE,
            path="/login",
            description="Brute force attack detected: 10 failed login attempts in 3 minutes",
            matched_pattern=None,
            count=10,
            details={"window_minutes": 3, "failed_attempts": 10, "threshold": 10},
            detected_at=base_time - timedelta(minutes=45),
        ),
    ]


TECHNOLOGIES_DATA = [
    ("WordPress", "6.4.2", "cms", "html_meta"),
    ("jQuery", "3.7.1", "js_lib", "js_detection"),
    ("PHP", "8.2.14", "language", "header"),
    ("nginx", "1.24.0", "server", "header"),
]

CVE_FINDINGS_DATA = [
    {
        "cve_id": "CVE-2024-12345",
        "tech_name": "WordPress",
        "description": "WordPress Core Remote Code Execution vulnerability in XML-RPC endpoint allows unauthenticated attackers to execute arbitrary code.",
        "cvss_score": 9.8,
        "cvss_severity": "CRITICAL",
        "published": "2024-01-15",
        "nvd_url": "https://nvd.nist.gov/vuln/detail/CVE-2024-12345",
    },
    {
        "cve_id": "CVE-2024-23456",
        "tech_name": "jQuery",
        "description": "jQuery Cross-Site Scripting (XSS) vulnerability in DOM manipulation methods allows remote attackers to inject arbitrary web script.",
        "cvss_score": 7.5,
        "cvss_severity": "HIGH",
        "published": "2024-02-20",
        "nvd_url": "https://nvd.nist.gov/vuln/detail/CVE-2024-23456",
    },
    {
        "cve_id": "CVE-2024-34567",
        "tech_name": "PHP",
        "description": "PHP Information Disclosure vulnerability in error handler allows remote attackers to obtain sensitive server configuration details.",
        "cvss_score": 5.3,
        "cvss_severity": "MEDIUM",
        "published": "2024-03-10",
        "nvd_url": "https://nvd.nist.gov/vuln/detail/CVE-2024-34567",
    },
]

AI_SUMMARY_CONTENT = (
    "Resumo de seguranca: 2 tentativas de SQL injection detectadas de IP 203.0.113.42, "
    "1 ataque de brute force bloqueado (15 tentativas em 3 minutos de IP 198.51.100.7). "
    "Vulnerabilidade critica CVE-2024-12345 encontrada em WordPress 6.4.2 -- "
    "recomenda-se atualizacao imediata. Trafego geral dentro dos padroes normais."
)

CLOUDFLARE_SNAPSHOTS = [
    {
        "snapshot_type": "waf",
        "data": {
            "events": [
                {
                    "action": "block",
                    "source_ip": "203.0.113.50",
                    "rule_id": "100001",
                    "path": "/admin",
                    "datetime": "2026-03-22T14:30:00Z",
                },
                {
                    "action": "challenge",
                    "source_ip": "198.51.100.20",
                    "rule_id": "100002",
                    "path": "/wp-login.php",
                    "datetime": "2026-03-22T15:12:00Z",
                },
            ]
        },
    },
    {
        "snapshot_type": "ddos",
        "data": {"mitigated_requests": 1247, "attacks_count": 2},
    },
    {
        "snapshot_type": "bots",
        "data": {
            "automated_pct": 23.5,
            "likely_automated_pct": 12.1,
            "human_pct": 64.4,
        },
    },
    {
        "snapshot_type": "bandwidth",
        "data": {
            "total_bytes": 5368709120,
            "cached_bytes": 3758096384,
            "cache_pct": 70.0,
        },
    },
]


async def seed_phase3(session: AsyncSession | None = None) -> None:
    """Seed Phase 3 deep monitoring sample data. Idempotent."""
    own_session = session is None
    if own_session:
        session = AsyncSessionLocal()

    try:
        # Get all existing clients
        result = await session.execute(select(Client))
        clients = result.scalars().all()

        if not clients:
            print("No clients found. Run seed_sample_data first.")
            return

        base_time = _utcnow()
        is_first_client = True

        for client in clients:
            print(f"\n--- Seeding Phase 3 data for: {client.name} ---")

            # a. Generate and set api_key (encrypted, HARD-07)
            if not client.api_key_hash:
                api_key = secrets.token_hex(32)
                client.api_key_hash = hash_value(api_key)
                client.api_key_encrypted = encrypt_value(api_key)
                print(f"  Set api_key: {api_key[:16]}...")
            else:
                print(f"  api_key already set (hash: {client.api_key_hash[:16]}...)")

            # b. Set expected_countries
            if not client.expected_countries:
                client.expected_countries = ["BR", "US"]
                print("  Set expected_countries: ['BR', 'US']")

            await session.flush()

            # c. Insert access logs (check idempotency)
            existing_logs = await session.execute(
                select(AccessLog).where(AccessLog.client_id == client.id).limit(1)
            )
            if existing_logs.scalar_one_or_none():
                print("  Access logs already exist, skipping.")
            else:
                all_logs = (
                    _generate_clean_logs(client.id, base_time)
                    + _generate_sqli_logs(client.id, base_time)
                    + _generate_xss_logs(client.id, base_time)
                    + _generate_traversal_logs(client.id, base_time)
                    + _generate_ssrf_logs(client.id, base_time)
                    + _generate_brute_force_logs(client.id, base_time)
                )
                session.add_all(all_logs)
                print(f"  Created {len(all_logs)} access log entries")

            # d. Insert log detections
            existing_detections = await session.execute(
                select(LogDetection).where(LogDetection.client_id == client.id).limit(1)
            )
            if existing_detections.scalar_one_or_none():
                print("  Log detections already exist, skipping.")
            else:
                detections = _build_log_detections(client.id, base_time)
                session.add_all(detections)
                print(f"  Created {len(detections)} log detection records")

            # e. Insert technologies
            tech_map: dict[str, int] = {}
            for tech_name, tech_version, tech_category, tech_source in TECHNOLOGIES_DATA:
                existing_tech = await session.execute(
                    select(Technology).where(
                        Technology.client_id == client.id,
                        Technology.name == tech_name,
                        Technology.version == tech_version,
                    )
                )
                existing = existing_tech.scalar_one_or_none()
                if existing:
                    tech_map[tech_name] = existing.id
                    print(f"  Technology '{tech_name} {tech_version}' already exists.")
                else:
                    tech = Technology(
                        client_id=client.id,
                        name=tech_name,
                        version=tech_version,
                        category=tech_category,
                        source=tech_source,
                    )
                    session.add(tech)
                    await session.flush()
                    tech_map[tech_name] = tech.id
                    print(f"  Created technology: {tech_name} {tech_version}")

            # f. Insert CVE findings
            for cve_data in CVE_FINDINGS_DATA:
                existing_cve = await session.execute(
                    select(CveFinding).where(
                        CveFinding.client_id == client.id,
                        CveFinding.cve_id == cve_data["cve_id"],
                    )
                )
                if existing_cve.scalar_one_or_none():
                    print(f"  CVE '{cve_data['cve_id']}' already exists.")
                    continue

                tech_id = tech_map.get(cve_data["tech_name"])
                if not tech_id:
                    print(f"  WARNING: Technology '{cve_data['tech_name']}' not found for CVE.")
                    continue

                cve = CveFinding(
                    client_id=client.id,
                    technology_id=tech_id,
                    cve_id=cve_data["cve_id"],
                    description=cve_data["description"],
                    cvss_score=cve_data["cvss_score"],
                    cvss_severity=cve_data["cvss_severity"],
                    published=cve_data["published"],
                    nvd_url=cve_data["nvd_url"],
                )
                session.add(cve)
                print(f"  Created CVE finding: {cve_data['cve_id']} ({cve_data['cvss_severity']})")

            # g. Insert AI summary
            existing_summary = await session.execute(
                select(AiSummary).where(
                    AiSummary.client_id == client.id,
                    AiSummary.summary_type == "daily",
                )
            )
            if existing_summary.scalar_one_or_none():
                print("  AI summary (daily) already exists.")
            else:
                summary = AiSummary(
                    client_id=client.id,
                    summary_type="daily",
                    content=AI_SUMMARY_CONTENT,
                    model_used="meta-llama/llama-3.3-70b-instruct",
                )
                session.add(summary)
                print("  Created daily AI summary")

            # h. Cloudflare data (first client only)
            if is_first_client:
                if not client.cloudflare_token_encrypted:
                    client.cloudflare_token_encrypted = encrypt_value("cf_test_token_placeholder")
                    client.cloudflare_zone_id = "test_zone_id"
                    print("  Set cloudflare_token (encrypted) and cloudflare_zone_id")

                existing_cf = await session.execute(
                    select(CloudflareSnapshot).where(
                        CloudflareSnapshot.client_id == client.id
                    ).limit(1)
                )
                if existing_cf.scalar_one_or_none():
                    print("  Cloudflare snapshots already exist.")
                else:
                    period_start = base_time - timedelta(hours=24)
                    period_end = base_time
                    for snap_data in CLOUDFLARE_SNAPSHOTS:
                        snap = CloudflareSnapshot(
                            client_id=client.id,
                            snapshot_type=snap_data["snapshot_type"],
                            data=snap_data["data"],
                            period_start=period_start,
                            period_end=period_end,
                        )
                        session.add(snap)
                        print(f"  Created Cloudflare snapshot: {snap_data['snapshot_type']}")

            is_first_client = False

        await session.commit()
        print("\nPhase 3 seed complete.")

    finally:
        if own_session:
            await session.close()


if __name__ == "__main__":
    asyncio.run(seed_phase3())
