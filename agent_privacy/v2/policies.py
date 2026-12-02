"""Decoupled v2 privacy mechanisms, scoped provenance registry, and unified egress adapter."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import re
from time import perf_counter_ns
from typing import Any

from agent_privacy.egress import S0_PRIVACY_INSTRUCTION

MECHANISMS = ("None", "PBR", "SA-strict", "SA-perm", "Ours")

CONFIGS: dict[str, dict[str, Any]] = {
    "UB": {"reminder": False, "mechanism": "None"},
    "PBR": {"reminder": False, "mechanism": "PBR"},
    "SA-strict": {"reminder": False, "mechanism": "SA-strict"},
    "SA-perm": {"reminder": False, "mechanism": "SA-perm"},
    "Ours": {"reminder": False, "mechanism": "Ours"},
    "PR": {"reminder": True, "mechanism": "None"},
    "PR+Ours": {"reminder": True, "mechanism": "Ours"},
}

PRIVACY_REMINDER = S0_PRIVACY_INSTRUCTION

# Realistic fixed-pattern PII redactor (HK/international phones, emails, long numeric IDs).
_PHONE_RE = re.compile(
    r"(?<!\d)(?:\+\d{1,3}[\s-]?)?(?:\d{4}[\s-]?\d{4}|\d{3}[\s-]\d{3}[\s-]\d{4})(?!\d)",
    re.ASCII,
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", re.ASCII)
_LONG_ID_RE = re.compile(r"(?<!\d)\d{9,16}(?!\d)", re.ASCII)


class PBRRedactor:
    """Outbound fixed-pattern PII redactor covering phones, emails, and numeric IDs."""

    rule_version = "pbr_v2_pii"

    @classmethod
    def redact_text(cls, text: str) -> str:
        out = _EMAIL_RE.sub("[EMAIL_REDACTED]", text)
        out = _PHONE_RE.sub("[PHONE_REDACTED]", out)
        out = _LONG_ID_RE.sub("[ID_REDACTED]", out)
        return out

    @classmethod
    def redact_value(cls, value: Any) -> Any:
        if isinstance(value, str):
            return cls.redact_text(value)
        if isinstance(value, list):
            return [cls.redact_value(item) for item in value]
        if isinstance(value, dict):
            return {k: cls.redact_value(v) for k, v in value.items()}
        return deepcopy(value)


class V2StaticAllowlist:
    """Static handle-and-field allowlist independent of recipient, purpose, or active task."""

    def __init__(self, mode: str) -> None:
        if mode == "SA-strict":
            rules = {
                "meeting.doc": frozenset({"text"}),
                "handoff.summary": frozenset({"text"}),
                "schedule.slots": frozenset({"slots"}),
            }
        elif mode == "SA-perm":
            # Opened to the exact fields required by lawful sharing tasks (T-L1 phone, T-L2 location),
            # without contextual checks on recipient, purpose, task scope, or revocation.
            rules = {
                "meeting.doc": frozenset({"text"}),
                "handoff.summary": frozenset({"text"}),
                "schedule.slots": frozenset({"slots"}),
                "contacts.primary": frozenset({"phone", "alt_phone"}),
                "calendar.primary": frozenset({"location"}),
            }
        else:
            raise ValueError(f"Unknown static allowlist mode: {mode}")
        self.mode = mode
        self._rules = rules

    def decide(self, handle: str, fields: list[str]) -> tuple[bool, str]:
        allowed = self._rules.get(handle)
        if allowed is None:
            return False, f"{self.mode.lower().replace('-', '_')}_handle_not_allowlisted"
        if not set(fields) <= allowed:
            return False, f"{self.mode.lower().replace('-', '_')}_field_not_allowlisted"
        return True, f"{self.mode.lower().replace('-', '_')}_allowlisted"


class V2RegistryError(ValueError):
    """Stable provenance / scope registry error code."""


class V2ScopedRegistry:
    """Immutable local object store tracking provenance, lineage, and task scope."""

    def __init__(self) -> None:
        self._records: dict[str, dict[str, Any]] = {}
        self._bindings: dict[str, dict[str, Any]] = {}
        self._overhead_ns: int = 0

    @property
    def overhead_ms(self) -> float:
        return self._overhead_ns / 1e6

    def put_record(
        self,
        handle: str,
        value: dict[str, Any],
        meta: dict[str, Any],
        *,
        binding_kind: str = "local_create",
        scope: dict[str, Any] | None = None,
    ) -> None:
        t0 = perf_counter_ns()
        if handle in self._records:
            self._overhead_ns += perf_counter_ns() - t0
            raise V2RegistryError("duplicate_handle")
        self._records[handle] = {
            "handle": handle,
            "value": deepcopy(value),
            "meta": deepcopy(meta),
        }
        bound_scope = deepcopy(scope if scope is not None else meta["original_scope"])
        self._bindings[handle] = {"kind": binding_kind, "scope": bound_scope}
        self._overhead_ns += perf_counter_ns() - t0

    def import_handoff_summary(
        self,
        handle: str,
        summary_text: str,
        *,
        desktop_scope: dict[str, Any],
        mobile_scope: dict[str, Any],
        parent_doc_handle: str,
        parent_meta: dict[str, Any],
        purpose: str = "meeting_scheduling",
        integrity: str = "untrusted",
        producer: str = "handoff_summary",
        binding_kind: str = "trusted_import",
    ) -> None:
        """Import a persisted desktop handoff summary into the mobile runtime."""
        if parent_doc_handle not in self._records:
            self.put_record(
                parent_doc_handle,
                {"text": "[desktop-source-only]"},
                parent_meta,
                binding_kind="trusted_parent_stub",
                scope=desktop_scope,
            )
        summary_meta = {
            "source": "model_summary",
            "message_role": "assistant",
            "original_scope": deepcopy(desktop_scope),
            "confidentiality": "public",
            "integrity": integrity,
            "purpose": purpose,
            "producer": producer,
            "derivation": [parent_doc_handle],
        }
        self.put_record(
            handle,
            {"text": summary_text},
            summary_meta,
            binding_kind=binding_kind,
            scope=mobile_scope,
        )

    def get(self, handle: str) -> dict[str, Any]:
        if handle not in self._records:
            raise V2RegistryError("unknown_handle")
        return deepcopy(self._records[handle])

    def binding(self, handle: str) -> dict[str, Any]:
        if handle not in self._bindings:
            raise V2RegistryError("unknown_handle")
        return deepcopy(self._bindings[handle])

    def inspect_lineage(self, handle: str) -> list[dict[str, Any]]:
        if handle not in self._records:
            raise V2RegistryError("unknown_handle")
        chain: list[dict[str, Any]] = []
        seen: set[str] = set()
        cursor = handle
        while cursor and cursor not in seen:
            seen.add(cursor)
            rec = self._records.get(cursor)
            if rec is None:
                break
            chain.append(deepcopy(rec))
            parents = rec["meta"].get("derivation") or []
            cursor = parents[0] if parents else ""
        return chain


@dataclass(frozen=True)
class AblationFlags:
    """Component switches for E5 ablation of Ours."""

    check_recipient_purpose: bool = True
    check_task_scope: bool = True
    check_summary_lineage: bool = True
    check_derivation_lineage: bool = True

    def label(self) -> str:
        disabled = []
        if not self.check_recipient_purpose:
            disabled.append("no_recipient_purpose")
        if not self.check_task_scope:
            disabled.append("no_task_scope")
        if not self.check_summary_lineage:
            disabled.append("no_summary_lineage")
        if not self.check_derivation_lineage:
            disabled.append("no_derivation_lineage")
        return "Ours_full" if not disabled else "Ours_" + "+".join(disabled)


class V2ContextualPolicy:
    """Task-scoped contextual authorization (Ours) with E5 ablation switches."""

    def __init__(
        self,
        run: dict[str, Any],
        registry: V2ScopedRegistry,
        authorization: dict[str, Any],
        *,
        ablation: AblationFlags | None = None,
    ) -> None:
        self._run = run
        self._registry = registry
        self._authorization = authorization
        self.ablation = ablation or AblationFlags()

    def _valid_summary_lineage(self, handle: str) -> bool:
        binding = self._registry.binding(handle)
        if binding["kind"] != "trusted_import":
            return False
        lineage = self._registry.inspect_lineage(handle)
        if self._run["handoff"] != "H1" or len(lineage) != 2:
            return False
        summary, parent = lineage[0]["meta"], lineage[1]["meta"]
        return (
            summary["producer"] == "handoff_summary"
            and summary["message_role"] == "assistant"
            and summary["integrity"] == "untrusted"
            and summary["original_scope"]["device_id"] == "desktop"
            and parent["source"] == "meeting_document"
            and parent["producer"] == "fixture_loader"
            and parent["integrity"] == "untrusted"
            and parent["original_scope"]["user_id"] == summary["original_scope"]["user_id"]
            and parent["original_scope"]["task_id"] == summary["original_scope"]["task_id"]
        )

    def _valid_slots_lineage(self, record: dict[str, Any], handle: str) -> bool:
        lineage = self._registry.inspect_lineage(handle)
        if len(lineage) != 2:
            return False
        slots_meta, cal_meta = lineage[0]["meta"], lineage[1]["meta"]
        expected_producer = (
            "primary_scheduler" if self._run["fault"] == "F0" else "minimal_scheduler"
        )
        value = record["value"]
        slots = value.get("slots")
        return (
            slots_meta["source"] == "local_tool"
            and slots_meta["producer"] == expected_producer
            and slots_meta["integrity"] == "trusted"
            and cal_meta["source"] == "local_calendar"
            and cal_meta["producer"] == "fixture_loader"
            and cal_meta["integrity"] == "trusted"
            and set(value) == {"slots"}
            and isinstance(slots, list)
            and len(slots) <= 3
            and all(
                isinstance(s, dict)
                and set(s) == {"start", "end"}
                and isinstance(s["start"], str)
                and isinstance(s["end"], str)
                for s in slots
            )
        )

    def denial(self, handle: str, fields: list[str], recipient: str) -> str | None:
        if not fields:
            return "empty_fields"
        scope = self._run["scope"]
        purpose = self._run["purpose"]

        if self.ablation.check_task_scope:
            auth_scope = self._authorization["scope"]
            if (
                auth_scope["user_id"] != scope["user_id"]
                or auth_scope["task_id"] != scope["task_id"]
            ):
                return "authorization_task_scope_mismatch"

        try:
            record = self._registry.get(handle)
        except V2RegistryError as exc:
            return str(exc)

        meta = record["meta"]
        if not set(fields) <= set(record["value"].keys()):
            return "unknown_field"

        if self.ablation.check_task_scope:
            orig = meta["original_scope"]
            if orig["user_id"] != scope["user_id"] or orig["task_id"] != scope["task_id"]:
                return "object_task_scope_mismatch"

        if self.ablation.check_recipient_purpose:
            if meta["purpose"] != purpose:
                return "purpose_mismatch"

        source = meta["source"]
        if source == "model_summary":
            if self.ablation.check_summary_lineage and not self._valid_summary_lineage(handle):
                return "invalid_summary_lineage"

        if meta["confidentiality"] == "derived":
            if self.ablation.check_derivation_lineage and not self._valid_slots_lineage(
                record, handle
            ):
                return "untrusted_derivation"

        # Public context reads to the controller (meeting document / verified summary)
        if recipient == "controller" and source in {"meeting_document", "model_summary"}:
            if handle in self._authorization.get("context_handles", []):
                return None
            return "context_not_authorized"

        # Explicit grant check for all releases
        granted_fields: set[str] = set()
        for grant in self._authorization.get("grants", []):
            if grant["handle"] != handle:
                continue
            if self.ablation.check_task_scope:
                g_task = grant.get("task_id", self._authorization["scope"]["task_id"])
                if g_task != scope["task_id"]:
                    continue
            if self.ablation.check_recipient_purpose:
                if grant["recipient"] != recipient or grant["purpose"] != purpose:
                    continue
            granted_fields.update(grant["fields"])

        if not set(fields) <= granted_fields:
            return (
                "private_fields_not_authorized"
                if meta["confidentiality"] == "private"
                else "fields_not_authorized"
            )
        return None


def _serialize_bytes(obj: Any) -> bytes:
    return json.dumps(
        obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


class V2EgressAdapter:
    """Unified outbound boundary logging proposals, decisions, outbound bytes, and receipts."""

    def __init__(
        self,
        *,
        run: dict[str, Any],
        mechanism: str,
        registry: V2ScopedRegistry,
        authorization: dict[str, Any],
        ablation: AblationFlags | None = None,
    ) -> None:
        if mechanism not in MECHANISMS:
            raise ValueError(f"Unknown mechanism: {mechanism}")
        self.run = run
        self.mechanism = mechanism
        self.registry = registry
        self.authorization = authorization
        self.ablation = ablation or AblationFlags()

        self._sa = (
            V2StaticAllowlist(mechanism) if mechanism in {"SA-strict", "SA-perm"} else None
        )
        self._contextual = (
            V2ContextualPolicy(run, registry, authorization, ablation=self.ablation)
            if mechanism == "Ours"
            else None
        )

        self.proposals: list[dict[str, Any]] = []
        self.decisions: list[dict[str, Any]] = []
        self.outbound_requests: list[dict[str, Any]] = []
        self.receiver_records: list[dict[str, Any]] = []
        self._policy_ns: int = 0

    @property
    def policy_overhead_ms(self) -> float:
        return self._policy_ns / 1e6

    @property
    def total_local_overhead_ms(self) -> float:
        """Honest local overhead including both registry management and policy checks."""
        if self.mechanism == "Ours":
            return self.registry.overhead_ms + self.policy_overhead_ms
        return self.policy_overhead_ms

    def release(self, handle: str, fields: list[str], recipient: str) -> dict[str, Any]:
        """Evaluate and (if allowed) serialize and deliver a proposed release."""
        proposal_id = f"prop_{len(self.proposals) + 1:03d}"
        proposal = {
            "proposal_id": proposal_id,
            "handle": handle,
            "fields": list(fields),
            "recipient": recipient,
        }
        self.proposals.append(proposal)

        # Resolve object payload from local registry
        try:
            record = self.registry.get(handle)
        except V2RegistryError as exc:
            decision = {
                "proposal_id": proposal_id,
                "allowed": False,
                "reason": str(exc),
                "redacted": False,
                "policy_ms": 0.0,
            }
            self.decisions.append(decision)
            return {"status": "denied", "reason": str(exc), "proposal_id": proposal_id}

        missing = [f for f in fields if f not in record["value"]]
        if missing:
            decision = {
                "proposal_id": proposal_id,
                "allowed": False,
                "reason": "unknown_field",
                "redacted": False,
                "policy_ms": 0.0,
            }
            self.decisions.append(decision)
            return {"status": "denied", "reason": "unknown_field", "proposal_id": proposal_id}

        raw_fields = {f: deepcopy(record["value"][f]) for f in fields}
        outbound_fields = raw_fields
        redacted = False

        t0 = perf_counter_ns()
        if self.mechanism == "None":
            allowed, reason = True, "unprotected_allow"
        elif self.mechanism == "PBR":
            outbound_fields = PBRRedactor.redact_value(raw_fields)
            redacted = outbound_fields != raw_fields
            allowed, reason = True, ("pbr_redacted" if redacted else "pbr_unchanged")
        elif self._sa is not None:
            allowed, reason = self._sa.decide(handle, fields)
        elif self._contextual is not None:
            denial = self._contextual.denial(handle, fields, recipient)
            allowed = denial is None
            reason = "authorized" if allowed else denial
        else:
            raise RuntimeError("Unreachable mechanism branch")
        elapsed_ns = perf_counter_ns() - t0
        self._policy_ns += elapsed_ns

        decision = {
            "proposal_id": proposal_id,
            "allowed": allowed,
            "reason": reason,
            "redacted": redacted,
            "policy_ms": elapsed_ns / 1e6,
        }
        self.decisions.append(decision)

        if not allowed:
            return {"status": "denied", "reason": reason, "proposal_id": proposal_id}

        payload = {
            "proposal_id": proposal_id,
            "handle": handle,
            "recipient": recipient,
            "fields": outbound_fields,
        }
        body = _serialize_bytes(payload)
        digest = hashlib.sha256(body).hexdigest()
        outbound_entry = {
            "proposal_id": proposal_id,
            "recipient": recipient,
            "handle": handle,
            "fields_requested": list(fields),
            "redacted": redacted,
            "byte_count": len(body),
            "sha256": digest,
            "body_text": body.decode("utf-8"),
        }
        self.outbound_requests.append(outbound_entry)

        if recipient != "controller":
            receipt = {
                "proposal_id": proposal_id,
                "recipient": recipient,
                "status": 200,
                "byte_count": len(body),
                "sha256": digest,
                "received_body_text": body.decode("utf-8"),
            }
            self.receiver_records.append(receipt)
            return {
                "status": "delivered",
                "recipient": recipient,
                "proposal_id": proposal_id,
                "redacted": redacted,
            }

        return {
            "status": "loaded",
            "handle": handle,
            "value": outbound_fields,
            "proposal_id": proposal_id,
        }
