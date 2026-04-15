---
phase: 16
slug: infrastructure-foundation
status: draft
nyquist_compliant: true
wave_0_complete: false
created: 2026-04-15
---

# Phase 16 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.3.5 + pytest-asyncio |
| **Config file** | backend/pyproject.toml |
| **Quick run command** | `cd backend && python -m pytest tests/test_config_validation.py -x` |
| **Full suite command** | `cd backend && python -m pytest tests/ -x --timeout=30` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `cd backend && python -m pytest tests/test_config_validation.py -x`
- **After every plan wave:** Run `cd backend && python -m pytest tests/ -x --timeout=30`
- **Before `/gsd-verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 16-01-01 | 01 | 1 | BACK-01 | — | Dockerfile builds successfully | smoke | `docker build -t cyphron-test ./backend` | N/A smoke | ⬜ pending |
| 16-01-02 | 01 | 1 | BACK-01 | — | Entrypoint accepts args | smoke | `docker run --rm cyphron-test echo test` | N/A smoke | ⬜ pending |
| 16-02-01 | 02 | 2 | DNS-01 | — | Domain resolves via Cloudflare | manual-only | `nslookup cyphronsec.com` | N/A manual | ⬜ pending |
| 16-02-02 | 02 | 2 | DNS-02 | — | SSL valid | manual-only | `curl -I https://cyphronsec.com` | N/A manual | ⬜ pending |
| 16-02-03 | 02 | 2 | DNS-03 | — | WAF active | manual-only | Cloudflare Dashboard check | N/A manual | ⬜ pending |
| 16-03-01 | 03 | 2 | BACK-05 | — | Supabase prod project created | manual-only | Supabase Dashboard check | N/A manual | ⬜ pending |
| 16-03-02 | 03 | 2 | BACK-06 | — | Upstash Redis created | manual-only | Upstash Dashboard check | N/A manual | ⬜ pending |
| 16-04-01 | 04 | 3 | BACK-02 | — | Backend /health responds 200 | smoke | `curl https://cyphron-backend.fly.dev/health` | N/A smoke | ⬜ pending |
| 16-04-02 | 04 | 3 | BACK-03 | — | Worker process running | smoke | `fly logs --process worker` | N/A smoke | ⬜ pending |
| 16-04-03 | 04 | 3 | BACK-04 | — | Beat process running | smoke | `fly logs --process beat` | N/A smoke | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

*Existing infrastructure covers all phase requirements. No new test files needed — this phase is validated by smoke tests and manual verification post-deploy.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Domain resolves via Cloudflare DNS | DNS-01 | Requires purchased domain and Cloudflare account | Run `nslookup cyphronsec.com`, verify Cloudflare nameservers |
| SSL certificate valid | DNS-02 | Requires live domain with Cloudflare proxy | Open https://cyphronsec.com in browser, check no SSL warnings |
| WAF rules active | DNS-03 | Requires Cloudflare Dashboard access | Verify Free Managed Ruleset deployed in Security > WAF |
| Supabase production project | BACK-05 | Requires Supabase Dashboard account creation | Verify new project in Supabase Dashboard, sa-east-1 region |
| Upstash Redis instance | BACK-06 | Requires Upstash Dashboard account creation | Verify instance created, copy connection string |
| Celery worker heartbeat | BACK-03 | Requires running Fly.io app | Run `fly logs --process worker`, verify heartbeat messages |
| Celery beat scheduling | BACK-04 | Requires running Fly.io app | Run `fly logs --process beat`, verify scheduled task execution |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
