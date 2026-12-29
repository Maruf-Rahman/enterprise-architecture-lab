# Enterprise Architecture Lab

**A practical, reproducible architecture review lab for resilient hybrid environments**

![Maturity](https://img.shields.io/badge/status-v0.1%20reference%20lab-334E68)
![Python](https://img.shields.io/badge/python-3.10%2B-376996)
![License](https://img.shields.io/badge/license-MIT-26867D)

This repository contains a working, offline architecture configuration reviewer,
a reference hybrid design, architecture decision records, and representative
recovery planning. It is intended for engineering education and early design
review, not a production deployment or compliance assessment.

## Quick start

Requires Python 3.10+; no third-party packages or credentials.

```bash
python3 architecture_review.py examples/hybrid-good.json
python3 architecture_review.py examples/hybrid-review-needed.json --format json
python3 -m unittest discover -s tests -v
```

Exit status: 0 = declared checks pass, 1 = declared checks fail, 2 = malformed input.
The second example deliberately returns 1. Review the fixture and accompanying
[sample report](examples/sample-report.txt) to understand the schema and output.

## Reference design

See the [hybrid architecture and trust boundaries](docs/reference-architecture.md)
for architecture diagrams, control objectives, design tradeoffs, and operational
responsibilities. The [decision records](docs/architecture-decisions.md) explain
why several default choices are made.

## Review controls

The CLI evaluates declared configuration: centrally governed identity, privileged
MFA, tested emergency access, segmented public/application/data/management
zones, default-deny policy, explicitly named flows, hybrid link encryption,
failure domains, health checks, protected/offsite recovery copies, restore tests,
RTO/RPO targets, reviewed changes, and rollback testing.

- **RTO estimate** = detection + decision + provisioning + restoration + validation.
- **RPO estimate** = recovery point interval + durability lag.

Both calculations are planning estimates under the assumptions that phases are
sequential and recovery points are successful and regularly spaced. Parallel
phases, upstream dependencies, missing backups, network contention, incident
containment or supervision can materially change actual outcomes. Set realistic
targets through business-impact analysis and test recovery through representative
exercises. The example meets a 120-minute RTO target with 95 minutes of estimated
recovery and a 15-minute RPO target with 13 minutes of estimated data-loss exposure.

## Input

Use the synthetic examples as a template. Numeric duration fields are finite
nonnegative minutes, port numbers are integers 1–65535, and Boolean fields must
be JSON true/false. Unknown keys have no effect. Zone identifiers must be unique
and all flow references must resolve to declared zones. Inputs are limited to
1 MiB. The CLI writes only to standard output/stderr and performs no network actions.

## Limitations and responsible use

This is a deterministic self-assessment of a declaration, not evidence that a
control is implemented. The reference design is not tailored to a specific
cloud account, hardware, workloads, jurisdiction or regulatory obligation; it
does not deploy infrastructure. Never commit credentials, actual network
inventories, customer identifiers or real incident data. Validate the design in
your own authorized environment and seek qualified review before production use.

## Maintenance

Maintainer: Maruf Rahman. Status: functional initial reference implementation v0.1.0.
See [CHANGELOG](CHANGELOG.md), [security reporting](SECURITY.md) and [MIT license](LICENSE).
