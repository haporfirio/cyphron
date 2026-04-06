---
status: partial
phase: 09-multi-tenant-foundation
source: [09-VERIFICATION.md]
started: 2026-04-06T18:30:00Z
updated: 2026-04-06T18:30:00Z
---

## Current Test

[awaiting human testing]

## Tests

### 1. Cadastro de cliente com email/senha via /signup
expected: HTTP 201, email de verificação enviado pelo Supabase, Client + ClientUser criados no banco
result: [pending]

### 2. Login de cliente e persistência de sessão
expected: supabase.auth.signInWithPassword retorna sessão, token armazenado em localStorage, sessão sobrevive ao F5
result: [pending]

### 3. Reset de senha via link de email
expected: Email chegando ao destinatário com link que redireciona para /update-password, token válido
result: [pending]

### 4. Isolamento cross-tenant via RLS no PostgreSQL
expected: Usuário autenticado como cliente A não consegue ver dados do cliente B mesmo com manipulação direta da API Supabase REST
result: [pending]

## Summary

total: 4
passed: 0
issues: 0
pending: 4
skipped: 0
blocked: 0

## Gaps
