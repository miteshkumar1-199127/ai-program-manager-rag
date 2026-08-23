---
document_id: MIN-005
document_type: approved_minutes
title: Approved Minutes - Security Review
date: 2026-02-10
approved_date: 2026-02-11
status: approved
---

# Findings

- No severity-one issues were found.
- One severity-two issue requires export-link expiry to change from 24 hours to 15 minutes.
- Security approval remains conditional until retest.

# Changed commitments

| ID | Action | Owner | Due | Status |
|---|---|---|---:|---|
| C-020 | Patch signed export-link expiry | Omar Haddad | 12 Feb | Committed |
| C-021 | Retest signed export links | Marcus Lee | 13 Feb | Committed |
| C-018 | Complete pilot regression after patch | Ravinder Singh | 13 Feb | Modified |
| C-019 | Onboard pilot customers | Zoe Kim | 16 Feb | Modified from 12 Feb |

GA remains 27 February. Customer exports must not be enabled before the security retest passes.

