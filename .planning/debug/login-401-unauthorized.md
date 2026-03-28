---
status: awaiting_human_verify
trigger: "Login com henrique@cyphron.com / CyphronAdmin1! retorna 401 Unauthorized no endpoint POST /api/auth/login"
created: 2026-03-26T00:00:00Z
updated: 2026-03-26T00:02:00Z
---

## Current Focus

hypothesis: CONFIRMED - bcrypt hash stored in DB was incompatible with current pwdlib 0.3.0 + bcrypt 5.0.0
test: Re-seeded passwords, verified via auth_service.authenticate and HTTP POST /api/auth/login
expecting: User confirms login works in browser
next_action: Await human verification

## Symptoms

expected: Login com credenciais validas deve retornar 200 com token de autenticacao e redirecionar para o dashboard
actual: POST /api/auth/login retorna 401 Unauthorized
errors: "POST /api/auth/login HTTP/1.1" 401 Unauthorized (visto nos logs do servidor em 127.0.0.1:55183)
reproduction: Acessar o frontend, inserir email henrique@cyphron.com e senha CyphronAdmin1!, clicar em login
started: Usuario reportou agora - nao sabemos se ja funcionou antes

## Eliminated

- hypothesis: Wrong password in seed file
  evidence: seed_operators.py has "CyphronAdmin1!" matching user's input; code unchanged since commit 5de268e
  timestamp: 2026-03-26T00:00:30Z

- hypothesis: Credential encryption migration (006) corrupted user passwords
  evidence: Migration 006 only touches clients table (api_key, cloudflare_token), not users table
  timestamp: 2026-03-26T00:00:40Z

- hypothesis: verify_password argument order reversed by pwdlib 0.3.0 breaking change
  evidence: Current code uses verify(password, hash) which IS the correct 0.3.0 order; both orders fail anyway because hash itself is stale
  timestamp: 2026-03-26T00:00:50Z

## Evidence

- timestamp: 2026-03-26T00:00:10Z
  checked: User exists in database
  found: henrique@cyphron.com exists (id=1), hash=$2b$12$I5ZuDS..., is_active=True, created 2026-03-20, updated_at=None
  implication: User was seeded and never modified

- timestamp: 2026-03-26T00:00:20Z
  checked: verify_password('CyphronAdmin1!', stored_hash)
  found: Returns False. Also direct bcrypt.checkpw returns False. No common password variant matches.
  implication: The stored bcrypt hash was NOT generated from 'CyphronAdmin1!' with the current library versions

- timestamp: 2026-03-26T00:00:25Z
  checked: Fresh hash_password('CyphronAdmin1!') + verify_password
  found: Returns True consistently. pwdlib 0.3.0 + bcrypt 5.0.0 work correctly for new hashes
  implication: Current library can hash and verify correctly; only pre-existing hashes are incompatible

- timestamp: 2026-03-26T00:00:30Z
  checked: Library versions and changelog
  found: pwdlib 0.3.0 (req >=0.2.1), bcrypt 5.0.0. pwdlib 0.3.0 had breaking change reversing verify() argument order. bcrypt 5.0.0 is major version bump.
  implication: Seed was run on March 20 with older library versions; subsequent pip upgrade made stored hashes unverifiable

- timestamp: 2026-03-26T00:00:35Z
  checked: git log for security.py and seed_operators.py
  found: Both files unchanged since commit 5de268e (original auth implementation)
  implication: Code is correct; the hash-library version drift is the root cause

- timestamp: 2026-03-26T00:01:10Z
  checked: Re-ran seed after fix; tested verify_password for both users
  found: henrique@cyphron.com hash refreshed; both users verify=True
  implication: Fix works at the data layer

- timestamp: 2026-03-26T00:01:20Z
  checked: HTTP POST /api/auth/login with henrique@cyphron.com / CyphronAdmin1!
  found: Returns 200 with {"user":{"id":1,"email":"henrique@cyphron.com","name":"Henrique"}}
  implication: Login endpoint works end-to-end

- timestamp: 2026-03-26T00:01:30Z
  checked: pytest tests/test_auth.py (5 tests)
  found: All 5 passed (test_login_success, test_login_wrong_password, test_login_rate_limit, test_session_persistence, test_logout)
  implication: No regressions in auth behavior

## Resolution

root_cause: The bcrypt password hash for henrique@cyphron.com stored in the database was generated on 2026-03-20 with an older version of pwdlib/bcrypt. After a library upgrade to pwdlib 0.3.0 + bcrypt 5.0.0, the stored hash became unverifiable against the correct plaintext password. verify_password('CyphronAdmin1!', stored_hash) returned False even though the password was correct. The seed script was idempotent (skip-if-exists) so re-running it did NOT fix the hash.
fix: Updated seed_operators.py to detect stale password hashes (where verify fails against the known password) and re-hash them. Re-ran the seed, which refreshed henrique@cyphron.com's hash. Igor's hash was already compatible.
verification: (1) verify_password returns True for both users. (2) HTTP POST /api/auth/login returns 200 with user data. (3) All 5 auth tests pass.
files_changed: [backend/seeds/seed_operators.py]
