# Synthetic resilient hybrid architecture

The example represents a small business application with a public entry point,
multi-zone service deployment, segregated data, centralized identity, and a
separate on-premises network. It is a reference architecture, not a vendor-specific
implementation. All identities, zones and relationships are conceptual.

```mermaid
flowchart LR
  U["External users"] -->|TLS 443| E
  subgraph PUBLIC["Public trust boundary"]
    E["Managed ingress / WAF"]
  end
  subgraph APP["Application trust boundary"]
    A1["App in failure domain A"]
    A2["App in failure domain B"]
  end
  subgraph DATA["Data trust boundary"]
    DB["Database primary"]
    REP["Standby / replica"]
    DB --> REP
  end
  subgraph MGMT["Management trust boundary"]
    ID["Central identity + MFA"]
    OPS["Reviewed deployment & operations"]
    LOG["Central monitoring / audit"]
  end
  subgraph OFFICE["On-premises trust boundary"]
    O["Office services"]
  end
  subgraph DR["Separate recovery fault domain"]
    B["Protected offsite recovery copies"]
    S["Isolated restore environment"]
    B --> S
  end
  E --> A1
  E --> A2
  A1 --> DB
  A2 --> DB
  O -->|Authenticated encrypted link| A1
  ID --> OPS
  OPS -. approved changes .-> A1
  OPS -. approved changes .-> A2
  A1 -. telemetry .-> LOG
  DB -. audit .-> LOG
  DB -->|Protected backup pipeline| B
```

## Trust boundaries and flow intent

| Boundary | Allowed pattern | Control objective |
|---|---|---|
| Public | TLS to managed ingress; ingress to app | Rate limiting, authenticated upstream, no direct data access |
| Application | Approved API requests and service-to-database flow | Identity-based authorization, short-lived credentials, workload isolation |
| Data | Only necessary service/data-plane access | Encryption, separate backup identity, auditable reads/writes |
| Management | Admin access via approved identity path | MFA, least privilege, audited changes, no public administration ports |
| On-premises | Explicit service flows over encrypted authenticated links | No implicit trust inherited from network location |
| Recovery | Protected copy and isolated restore | Separate fault domain and privileges, tested restoration |

Default deny applies between all boundaries; the YAML/JSON declaration alone does
not enforce the policy. Model every operational dependency, including
observability, maintenance, DNS, backup and recovery; the sample only illustrates
representative business flows. Actual control changes need staged tests and approval.

## Resiliency and recovery

1. Identify service owner, externally observable service health, dependencies,
   and recovery priority. Start from business impact, not vendor uptime claims.
2. Distribute critical service instances across failure domains. Establish
   failure detection, traffic routing, capacity under failover, and database
   recovery behavior; multi-zone does not automatically imply regional resilience.
3. Define backup schedule and durability horizon. Isolate recovery copies with
   separate privileges and appropriate immutability. Test restore and integrity.
4. Define and rehearse incident declaration, recovery infrastructure provisioning,
   data restoration, application verification, and rollback/forward recovery.
5. Capture measured recovery times and failed drills, reconcile them against
   targets, and prioritize corrective actions. Protect all drill evidence.

## Deployment and operations

Use reviewed, version-controlled declarative infrastructure, separated CI and
runtime identities, artifact verification, minimal environment permissions,
non-production validation, and an approved promotion path. Avoid exposing management
interfaces as a shortcut. Monitor availability, security and data-plane health
through trusted centralized collection. Escalation ownership and an incident
communications plan are required in production.

## Recovery exercise template

| Item | Record at time of exercise |
|---|---|
| Scope and approver | Approved service and data sources, environment, participants |
| Preconditions | Known backup recovery point, isolated test target |
| Recovery phases | Observed start/end timestamps, dependencies, blocking tasks |
| Integrity | Verified backup metadata and application data checks |
| Service validation | Agreed business acceptance checks, limitations |
| Evidence | Approved repository or evidence store; no secret data here |
| Follow-up | Owners, due dates, expiration and remediation acceptance |

Measure actual elapsed RTO and most recent recoverable point RPO; compare to
business targets. Formalize data retention and classification separately.
