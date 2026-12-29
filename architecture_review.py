#!/usr/bin/env python3
"""Offline reference-architecture review. No cloud adapters or infrastructure changes."""
from __future__ import annotations
import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

VERSION = "0.1.0"
MAX_BYTES = 1 << 20


class InputError(ValueError):
    """Malformed configuration, distinct from an architecture finding."""


def require_map(value: Any, label: str) -> dict:
    if not isinstance(value, dict):
        raise InputError(f"{label} must be an object")
    return value


def require_list(value: Any, label: str) -> list:
    if not isinstance(value, list) or len(value) > 1000:
        raise InputError(f"{label} must be an array of at most 1000 entries")
    return value


def field(obj: dict, key: str, typ: type, label: str = "") -> Any:
    result = obj.get(key)
    if type(result) is not typ:
        raise InputError(f"{label}{key} must be {typ.__name__}")
    if typ is str and not result.strip():
        raise InputError(f"{label}{key} must not be empty")
    return result


def minutes(obj: dict, key: str, label: str = "") -> float:
    value = obj.get(key)
    if type(value) not in (int, float) or value < 0 or value > 525600:
        raise InputError(f"{label}{key} must be a finite nonnegative number <= 525600")
    if not math.isfinite(value):
        raise InputError(f"{label}{key} must be finite")
    return value


def strict_json(path: Path) -> dict:
    try:
        with path.open("rb") as source:
            data = source.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise InputError("configuration exceeds 1 MiB")
        def no_duplicate(pairs):
            result = {}
            for name, value in pairs:
                if name in result:
                    raise InputError(f"duplicate key: {name}")
                result[name] = value
            return result
        obj = json.loads(data.decode("utf-8"), object_pairs_hook=no_duplicate)
        return require_map(obj, "configuration")
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise InputError(f"cannot read configuration: {exc}") from exc


def review(config: dict) -> dict:
    name = field(config, "name", str)
    identity = require_map(config.get("identity"), "identity")
    network = require_map(config.get("network"), "network")
    resiliency = require_map(config.get("resiliency"), "resiliency")
    backups = require_map(config.get("backups"), "backups")
    recovery = require_map(config.get("recovery"), "recovery")
    deployment = require_map(config.get("deployment"), "deployment")
    findings = []
    def check(condition, code, description):
        findings.append({
            "status": "PASS" if condition else "FAIL",
            "control": code,
            "description": description,
        })
    mfa = field(identity, "privileged_mfa", bool, "identity.")
    sso = field(identity, "central_identity", bool, "identity.")
    emergency = field(identity, "break_glass_tested", bool, "identity.")
    check(mfa, "ID-01", "Require MFA for privileged access.")
    check(sso, "ID-02", "Use centrally governed workforce identity.")
    check(emergency, "ID-03", "Exercise emergency access under approved procedures.")
    zone_rows = require_list(network.get("zones"), "network.zones")
    zones = {}
    for entry in zone_rows:
        row = require_map(entry, "network.zones entry")
        zone = field(row, "name", str)
        trust = field(row, "trust", str)
        if trust not in {"public", "application", "data", "management", "on-prem"}:
            raise InputError(f"unknown trust category for zone {zone}")
        if zone in zones:
            raise InputError(f"duplicate network zone: {zone}")
        zones[zone] = trust
    check(set(zones.values()) >= {"public", "application", "data", "management"},
          "NET-01", "Separate public, application, data, and management trust zones.")
    check(field(network, "default_deny", bool, "network."), "NET-02",
          "Deny undeclared inter-zone traffic by default.")
    flow_rows = require_list(network.get("allowed_flows"), "network.allowed_flows")
    dangerous = False
    for entry in flow_rows:
        row = require_map(entry, "network.allowed_flows entry")
        a = field(row, "source", str)
        b = field(row, "destination", str)
        if a not in zones or b not in zones:
            raise InputError("every permitted flow must refer to declared zones")
        port = field(row, "port", int)
        if not 1 <= port <= 65535:
            raise InputError("flow port must lie between 1 and 65535")
        field(row, "purpose", str)
        if zones[a] == "public" and zones[b] in {"data", "management", "on-prem"}:
            dangerous = True
    check(not dangerous, "NET-03", "Do not permit direct public-zone flows to data, management, or on-premises zones.")
    check(field(network, "encrypted_hybrid_link", bool, "network."), "NET-04",
          "Use encrypted hybrid links with authenticated endpoints.")
    count = field(resiliency, "failure_domains", int, "resiliency.")
    if count < 1:
        raise InputError("resiliency.failure_domains must be positive")
    check(count >= 2, "RES-01", "Distribute critical services across independent failure domains.")
    check(field(resiliency, "health_checks", bool, "resiliency."), "RES-02",
          "Implement health checks and documented failover.")
    check(field(backups, "immutable_copy", bool, "backups."), "BKP-01",
          "Maintain an immutable or logically protected recovery copy.")
    check(field(backups, "offsite_copy", bool, "backups."), "BKP-02",
          "Maintain a recovery copy outside the primary fault domain.")
    check(field(backups, "restore_tested", bool, "backups."), "BKP-03",
          "Validate restores using documented exercises.")
    rto_target = minutes(recovery, "target_rto_minutes", "recovery.")
    rpo_target = minutes(recovery, "target_rpo_minutes", "recovery.")
    phases = ("detection_minutes", "decision_minutes", "provision_minutes", "restore_minutes", "validation_minutes")
    phases_values = {key: minutes(recovery, key, "recovery.") for key in phases}
    estimate_rto = sum(phases_values.values())
    interval = minutes(backups, "recovery_point_interval_minutes", "backups.")
    delay = minutes(backups, "durability_lag_minutes", "backups.")
    estimate_rpo = interval + delay
    check(estimate_rto <= rto_target, "DR-01",
          "Declared sequential recovery estimate meets stated RTO target.")
    check(estimate_rpo <= rpo_target, "DR-02",
          "Declared recovery point interval plus durability lag meets stated RPO target.")
    check(field(deployment, "reviewed_changes", bool, "deployment."), "DEP-01",
          "Require review of infrastructure changes and deployment artifacts.")
    check(field(deployment, "rollback_tested", bool, "deployment."), "DEP-02",
          "Verify rollback or forward-recovery procedures.")
    passed = all(item["status"] == "PASS" for item in findings)
    return {
        "architecture": name,
        "result": "PASS" if passed else "FAIL",
        "recovery_estimates_minutes": {
            "rto_target": rto_target,
            "rto_estimate": estimate_rto,
            "rpo_target": rpo_target,
            "rpo_estimate": estimate_rpo,
            "rto_phases": phases_values,
            "rpo_recovery_point_interval": interval,
            "rpo_durability_lag": delay,
        },
        "findings": findings,
        "limitations": [
            "Self-declared configuration only; no runtime verification or compliance certification.",
            "RTO assumes sequential phases; RPO assumes regular successful recovery points and stated durability lag.",
            "Validate both estimates through representative disaster recovery exercises and service/business impact analysis.",
        ],
    }


def render_text(report: dict) -> str:
    rec = report["recovery_estimates_minutes"]
    result = [
        f"Architecture review: {report['architecture']}",
        f"Result: {report['result']}", "",
        "Recovery estimates (minutes):",
        f"  RTO: {rec['rto_estimate']:g} estimated / {rec['rto_target']:g} target",
        f"  RPO: {rec['rpo_estimate']:g} estimated / {rec['rpo_target']:g} target", "",
    ]
    result.extend(f"[{f['status']}] {f['control']} {f['description']}" for f in report["findings"])
    result.append("\nLimitations:")
    result.extend(f"- {warning}" for warning in report["limitations"])
    return "\n".join(result)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="declarative JSON architecture file")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--version", action="version", version=VERSION)
    args = parser.parse_args(argv)
    try:
        report = review(strict_json(args.config))
    except InputError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False) if args.format == "json" else render_text(report))
    return 0 if report["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
