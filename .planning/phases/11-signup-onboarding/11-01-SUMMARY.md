---
phase: 11-signup-onboarding
plan: 01
subsystem: backend-invitations
tags: [invitation, onboarding, domain-validation, email, ssrf-protection]
dependency_graph:
  requires: [client-model, supabase-auth, email-utils]
  provides: [invitation-model, invitation-service, domain-validation, admin-invitations-api, client-activation-api]
  affects: [client-api-auth, main-router, email-utils]
tech_stack:
  added: []
  patterns: [sha256-token-hashing, ssrf-ip-validation, lazy-import-email, tdd-red-green]
key_files:
  created:
    - backend/app/models/invitation.py
    - backend/app/schemas/invitation.py
    - backend/app/services/invitation_service.py
    - backend/app/services/domain_validation_service.py
    - backend/app/api/admin_invitations.py
    - backend/app/templates/email/invitation.html
    - backend/alembic/versions/015_create_invitations_table.py
    - backend/tests/test_invitations.py
    - backend/tests/test_domain_validation.py
  modified:
    - backend/app/models/__init__.py
    - backend/app/api/client_api/auth.py
    - backend/app/utils/email.py
    - backend/app/main.py
decisions:
  - "SHA-256 token hash stored in DB, plaintext never persisted (T-11-06)"
  - "Supabase user created without password at invite time, password set on activation (T-11-08)"
  - "send_invitation_email imported lazily inside create_invitation to avoid circular deps"
  - "Domain validation uses socket.getaddrinfo + ipaddress for SSRF protection"
  - "Token logged with first 8 chars only for debugging without leaking secrets"
metrics:
  duration: 6min
  completed: "2026-04-08"
  tasks_completed: 2
  tasks_total: 2
  tests_passed: 9
  files_created: 9
  files_modified: 4
---

# Phase 11 Plan 01: Invite-Only Backend Summary

Invite-only backend flow with SHA-256 hashed tokens, Supabase Auth integration, SSRF-protected domain validation, and branded email template.

## Completed Tasks

| Task | Name | Commit | Key Files |
|------|------|--------|-----------|
| 1 | Invitation data layer + domain validation + test scaffolds | 75f2870 | invitation.py (model), invitation.py (schemas), domain_validation_service.py, 015 migration, test scaffolds |
| 2 | Invitation service, API endpoints, email template | 9bc057b | invitation_service.py, admin_invitations.py, auth.py (activate/validate), invitation.html, email.py |

## Implementation Details

### Invitation Model
- `token_hash`: SHA-256 hex digest (64 chars), unique indexed
- `expires_at`: 48h from creation (T-11-03)
- `used_at`: null until activation, prevents replay (T-11-02)
- Migration 015 creates table with FK to clients

### Invitation Service
- `create_invitation`: generates 256-bit token via `secrets.token_urlsafe(32)`, creates Supabase Auth user (no password, email_confirm=True), creates ClientUser (is_active=False), sends branded email
- `activate_account`: validates token hash, checks expiry + used_at, sets Supabase password BEFORE activating ClientUser (T-11-08), marks used_at
- `validate_token`: non-consuming check returning (valid, email, company_name, error_state)

### API Endpoints
- `POST /api/admin/invitations` - operator-only, rate limited 10/min (T-11-05, T-11-07)
- `POST /api/admin/invitations/domain-check` - SSRF-protected domain reachability
- `GET /api/client/auth/validate-token` - public, rate limited 20/15min
- `POST /api/client/auth/activate` - public, rate limited 5/15min (T-11-01)

### Domain Validation
- DNS resolution via `socket.getaddrinfo`
- SSRF protection: rejects 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 127.0.0.0/8, 169.254.0.0/16, ::1 (T-11-04)
- HTTPS check with HTTP fallback, 10s timeout

### Email Template
- Branded HTML: Orbit Navy (#0A1024) background, card #0f1729, CTA button Electric Blue (#0066FF)
- Portuguese copy: "Bem-vindo ao Cyphron", "Ativar Minha Conta"
- Graceful SMTP failure (logs activation URL, never raises)

## Threat Mitigations Applied

| Threat ID | Mitigation |
|-----------|------------|
| T-11-01 | 256-bit token + 5/15min rate limit on activate |
| T-11-02 | used_at timestamp checked before activation |
| T-11-03 | Server-side expiry on both validate-token AND activate |
| T-11-04 | ipaddress SSRF check on all resolved IPs |
| T-11-05 | 10/minute rate limit on invite creation |
| T-11-06 | Token logged first 8 chars only, DB stores SHA-256 hash |
| T-11-07 | Depends(get_current_user) on all admin endpoints |
| T-11-08 | Supabase password set BEFORE is_active=True |

## Test Results

```
tests/test_invitations.py: 4 passed
  - test_create_invitation_generates_secure_token
  - test_activate_account_valid_token
  - test_activate_account_expired_token
  - test_activate_account_used_token

tests/test_domain_validation.py: 5 passed
  - test_reachable_domain
  - test_unreachable_dns
  - test_ssrf_protection_private_ip
  - test_ssrf_protection_10_network
  - test_ssrf_protection_192_168_network

Total: 9 passed, 0 failed
```

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None - all data paths are fully wired.

## Self-Check: PASSED

- All 9 created files verified on disk
- Commit 75f2870 verified in git log
- Commit 9bc057b verified in git log
- 9/9 tests pass
