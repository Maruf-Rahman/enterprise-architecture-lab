# Architecture decision records (reference)

## ADR-001 — Segmented trust boundaries

**Status:** accepted for lab design, subject to deployment review.

**Context:** a public application requires access to business data, but public,
workforce, application and data plane identities have different trust requirements.

**Decision:** use explicit network zones, identity-based authorization and a
default-deny inter-zone policy. Allow only purpose-documented flows.

**Consequences:** reduces implied trust and makes review easier, but requires
dependency discovery, change coordination and troubleshooting discipline.
Network segmentation does not replace application authorization.

**Verification:** validate declared flow intent with the CLI; independently
inspect actual approved security policy, authentication and application behavior.

## ADR-002 — Independent recovery path

**Status:** accepted for lab design.

**Context:** corruption or compromise can affect replication and primary storage.

**Decision:** separate the recovery fault domain, privileges and protected copies
from the primary workload. Exercise restoration to an isolated target.

**Consequences:** storage, restoration and operational complexity increase;
retention and recovery verification must be owned. Replication is not a backup.

**Verification:** representative restore exercises, documented evidence,
permission review, tested recovery keys, measured RTO and RPO.

## ADR-003 — Central identity and reviewed delivery

**Status:** accepted for lab design.

**Context:** infrastructure changes and operator access require accountability.

**Decision:** centralize workforce identity with privileged MFA, tested audited
emergency access, and reviewed version-controlled deployment changes. Keep
runtime credentials separate from deployment roles.

**Consequences:** centralized systems require resilience and carefully rehearsed
fallback procedures. Emergency access is exceptional, not routine bypass.

**Verification:** inspect actual identity policies, logs, approved deployment
records, access reviews and documented emergency exercises.
