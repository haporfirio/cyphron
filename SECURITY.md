# Security Policy

This repository is a **portfolio artifact**. Cyphron is no longer deployed or maintained as a commercial product.

## Reporting a Vulnerability

If you find a security issue in the code — for example, a leaked credential in the git history, personal data that should not be public, or a clear vulnerability in the code worth documenting — open a GitHub issue titled:

```
SECURITY: <short description>
```

There is **no SLA, no response-time commitment, and no bounty program**. Replies are best-effort. For issues involving leaked credentials or personal data in the repository itself, contact the maintainer directly via the email listed on the [@haporfirio](https://github.com/haporfirio) GitHub profile.

## Scope

Findings are informational only. Do not expect fixes unless the issue represents an active leak of real data that still has exploitation value (e.g., a credential that was not rotated).

## What this project was

Cyphron was a CVE surveillance and alerting platform for small IT service providers. Every phase of development included a dedicated security review — see `.planning/phases/*/SECURITY.md` and `.planning/phases/05-security-hardening/` for documented threat models, mitigations, and audit notes. The infrastructure that was previously deployed has been fully torn down; all credentials have been rotated.
