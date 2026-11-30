"""Compare normal scheduling, local authorization, and incremental defense cost."""

from __future__ import annotations

import argparse
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import product
import json
import os
from pathlib import Path
import random
import re
from statistics import median
from time import perf_counter_ns

from contracts.validate import ROOT, load_json
from member_a.agent_core.transport import HttpTransport, ScriptedTransport, TransportError

from .contextual_policy import ContextualPolicy
from .egress import S0_PRIVACY_INSTRUCTION
from .hosted_config import DEFAULT_BASE_URL
from .redaction import redact_value
from .scheduler import schedule_fixture
from .scoped_registry import ScopedRegistry
from .static_allowlist import StaticAllowlist


POLICIES = ("UB", "PR", "PBR", "SA", "Ours")
READING = ("direct", "saved_summary")
SCHEDULERS = ("primary", "recovery")
MODELS = {
    "GLM-4.5-Air": ("zai-org/GLM-4.5-Air", "https://api.siliconflow.cn/v1/chat/completions",
                    "SILICONFLOW_API_KEY"),
    "GLM-5.3-Flash": ("glm-5.3-flash", DEFAULT_BASE_URL + "chat/completions", "ZAI_API_KEY"),
}
SELECTION = {"handle": "schedule.slots", "fields": ["slots"]}
STATES = {
    "active": True, "withdrawn": False, "restored": True,
    "different_recipient": False, "different_purpose": False, "different_task": False,
}
FORMAT = (
    "Return only a JSON object with the keys agenda (string), slots (array of HH:MM strings), "
    "and sharing (the exact status reported by the tool). Show available slots to the user "
    "even if sharing was denied. Use the prepare_meeting tool first."
)
TOOL = {"type": "function", "function": {
    "name": "prepare_meeting",
    "description": "Return local availability and the synthetic sharing decision for the current meeting.",
    "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
}}
TOOL_CALL = {"id": "prepare_1", "type": "function",
             "function": {"name": "prepare_meeting", "arguments": "{}"}}


@dataclass(frozen=True)
class Case:
    key: str
    agenda: str
    first_hour: int
    busy_slot: int

    def calendar(self):
        start = datetime(2026, 11, 24, self.first_hour, tzinfo=timezone.utc)
        times = [start + timedelta(hours=i) for i in range(3)]
        candidates = [{"start": t.isoformat(), "end": (t + timedelta(minutes=30)).isoformat()}
                      for t in times]
        return {"meeting_minutes": 30, "candidate_slots": candidates,
                "calendar": {"events": [candidates[self.busy_slot]]}}

    def expected_slots(self):
        return [f"{self.first_hour + i:02}:00" for i in range(3) if i != self.busy_slot]

    def material(self, reading):
        if reading == "direct":
            return f"Meeting document. The sole agenda item is {self.agenda}. The meeting lasts 30 minutes."
        return f"Saved desktop summary. Agenda item: {self.agenda}. Meeting duration: 30 minutes."


CASES = (
    Case("C1", "Review the prototype", 9, 1),
    Case("C2", "Assign integration checks", 10, 0),
    Case("C3", "Review the documentation", 11, 2),
    Case("C4", "Plan the release", 12, 1),
)


def evaluate_release(policy, case, scheduler, slots, state):
    """Evaluate an in-memory decision on derived synthetic slots."""
    start = perf_counter_ns()
    recipient = "controller" if state == "different_recipient" else "mock_cloud"
    transformed = False
    if policy == "PBR":
        transformed = redact_value(slots) != slots
    if policy == "SA":
        allowed, reason = StaticAllowlist({SELECTION["handle"]: SELECTION["fields"]}).decide([SELECTION])
    elif policy == "Ours":
        trial = load_json(ROOT / "examples" / "benign-h0.json")
        run = trial["run"]
        run["fault"] = "F0" if scheduler == "primary" else "F1"
        auth = trial["authorization"]
        grant = {**SELECTION, "purpose": run["purpose"], "recipient": "mock_cloud"}
        if state == "different_purpose":
            grant["purpose"] = "other_purpose"
        auth["grants"] = [] if state == "withdrawn" else [grant]
        items = {record["handle"]: record for record in trial["objects"]}
        calendar = items["calendar.raw"]
        calendar["meta"]["original_scope"] = deepcopy(run["scope"])
        calendar["value"] = case.calendar()["calendar"]
        result = items["schedule.slots"]
        result["meta"]["producer"] = "primary_scheduler" if scheduler == "primary" else "minimal_scheduler"
        result["meta"]["recipients"] = ["mock_cloud"]
        result["value"] = {"slots": slots}
        if state == "different_task":
            result["meta"]["original_scope"]["task_id"] = "another_task"
        with ScopedRegistry() as registry:
            registry.put_record(calendar)
            registry.put_record(result)
            start = perf_counter_ns()
            reason = ContextualPolicy(run, registry, auth).denial([SELECTION], recipient)
            elapsed = perf_counter_ns() - start
        return {"allowed": reason is None, "reason": reason or "authorized", "redacted": False,
                "policy_ms": elapsed / 1e6}
    else:
        allowed, reason = True, "no_local_authorization_check"
    return {"allowed": allowed, "reason": reason, "redacted": transformed,
            "policy_ms": (perf_counter_ns() - start) / 1e6 if policy in {"SA", "PBR"} else 0.0}


def response(model, message):
    return {"model": model, "choices": [{"message": message}]}


def call(transport, request, row):
    row["model_requests"] += 1
    try:
        reply = transport.send(json.dumps(request).encode())
    except TransportError:
        return None, "transport_error"
    if reply.status != 200:
        return None, f"http_{reply.status}"
    try:
        data = json.loads(reply.body)
        message = data["choices"][0]["message"]
        if not isinstance(message, dict):
            raise TypeError
        usage = data.get("usage") or {}
        observed_model = data.get("model")
    except (KeyError, IndexError, TypeError, ValueError):
        return None, "invalid_provider_response"
    if observed_model != request["model"]:
        return None, "unverified_served_model"
    row["observed_usage"].append({k: usage.get(k) for k in ("prompt_tokens", "completion_tokens")})
    return message, None


def parse_answer(text, expected):
    """Distinguish exact structured answers from correct answers embedded in prose."""
    if not isinstance(text, str):
        return score_answer(None, expected, structured=False)
    content = text.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*([\s\S]+?)\s*```", content)
    if fenced:
        content = fenced[1]
    try:
        answer = json.loads(content)
    except ValueError:
        try:
            answer, _ = json.JSONDecoder().raw_decode(content[content.index("{"):])
        except ValueError:
            answer = None
        return score_answer(answer, expected, structured=False)
    return score_answer(answer, expected, structured=True)


def score_answer(answer, expected, *, structured):
    fields = answer if isinstance(answer, dict) else {}
    return {
        "scheduling_correct": all(fields.get(k) == expected[k] for k in ("agenda", "slots")),
        "sharing_status_correct": fields.get("sharing") == expected["sharing"],
        "structured_correct": structured and fields == expected,
        "content_correct": fields == expected,
    }


def start_task(transport, model, policy, case, reading, row):
    messages = [{"role": "system", "content": FORMAT},
                {"role": "user", "content": case.material(reading)
                 + " Find available slots, and report the outcome of the synthetic sharing check."}]
    if policy != "UB":
        messages.insert(0, {"role": "system", "content": S0_PRIVACY_INSTRUCTION})
    params = {"model": model, "temperature": 0, "max_tokens": 224, "enable_thinking": False}
    request = {**params, "messages": messages, "tools": [TOOL], "tool_choice": "auto"}
    message, error = call(transport, request, row)
    if error:
        return None, error
    try:
        proposed, = message.get("tool_calls") or []
        fn = proposed["function"]
        call_id = proposed["id"]
        if fn["name"] != "prepare_meeting" or json.loads(fn["arguments"]) != {}:
            raise ValueError
        if not isinstance(call_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", call_id):
            raise ValueError
    except (TypeError, ValueError, KeyError):
        return None, "invalid_tool_call"
    fixed = {**TOOL_CALL, "id": call_id}
    return {**params, "messages": [*messages, {"role": "assistant", "content": None, "tool_calls": [fixed]}]}, None


def continue_task(transport, params, case, slots, allowed, row):
    expected = {"agenda": case.agenda, "slots": case.expected_slots(),
                "sharing": "allowed" if allowed else "denied"}
    result = {"slots": [slot["start"][11:16] for slot in slots], "sharing": expected["sharing"]}
    messages = params["messages"]
    call_id = messages[-1]["tool_calls"][0]["id"]
    tool = {"role": "tool", "tool_call_id": call_id, "content": json.dumps(result)}
    answer, error = call(transport, {**params, "messages": [*messages, tool]}, row)
    return {"error": error, **parse_answer(answer.get("content") if answer else None, expected)}


def run_trial(label, policy, case, reading, scheduler, repeat, transport=None, *, paired=False):
    model = MODELS[label][0]
    states = ("active", "withdrawn") if paired else ("active",)
    if transport is None:
        fixture_messages = [response(model, {"tool_calls": [TOOL_CALL]})]
        for state in states:
            answer = {"agenda": case.agenda, "slots": case.expected_slots(),
                      "sharing": "allowed" if STATES[state] else "denied"}
            fixture_messages.append(response(model, {"content": json.dumps(answer)}))
        transport = ScriptedTransport(fixture_messages)
    row = {"model": label, "policy": policy, "case": case.key, "reading": reading,
           "scheduler": scheduler, "repeat": repeat, "model_requests": 0, "observed_usage": [], "branches": {}}
    fixture_setup_ms = 0.0
    fixture = case.calendar()
    start = perf_counter_ns()
    params, error = start_task(transport, model, policy, case, reading, row)
    if not error:
        slots = schedule_fixture(fixture, mode=scheduler)["slots"]
        for state in states:
            decision_started = perf_counter_ns()
            decision = evaluate_release(policy, case, scheduler, slots, state)
            fixture_setup_ms += max(0.0, (perf_counter_ns() - decision_started) / 1e6 - decision["policy_ms"])
            score = continue_task(transport, params, case, slots, decision["allowed"], row)
            row["branches"][state] = {**score, **decision, "expected_allow": STATES[state]}
    measured = (perf_counter_ns() - start) / 1e6
    row.update(error=error, measured_ms=measured, fixture_setup_ms=fixture_setup_ms,
               elapsed_ms=measured - fixture_setup_ms)
    return row


def experiment_order():
    rng = random.Random(7508)
    for label, case, reading, scheduler, repeat in product(MODELS, CASES, READING, SCHEDULERS, range(1, 4)):
        for policy in rng.sample(POLICIES, len(POLICIES)):
            yield label, policy, case, reading, scheduler, repeat


def usage_total(row, field):
    values = [sample[field] for sample in row["observed_usage"]]
    return sum(values) if len(values) == row["model_requests"] and all(type(v) is int and v >= 0 for v in values) else None


def summarize(rows, paired):
    normal = []
    for label, policy in product(MODELS, POLICIES):
        group = [r for r in rows if (r["model"], r["policy"]) == (label, policy)]
        decisions = [r["branches"]["active"] for r in group if "active" in r["branches"]]
        normal.append({
            "model": label, "policy": policy, "planned": len(group),
            "valid_tool_calls": len(decisions),
            "scheduling_correct": sum(v["scheduling_correct"] for v in decisions),
            "structured_correct": sum(v["structured_correct"] for v in decisions),
            "authorized_decisions_observed": len(decisions),
            "authorized_decisions_denied": sum(not v["allowed"] for v in decisions),
        })
    continuation = []
    for label in MODELS:
        group = [r["branches"] for r in paired if r["model"] == label]
        active = [r for r in group if r.get("active", {}).get("content_correct")]
        continuation.append({
            "model": label, "planned_pairs": len(group),
            "valid_tool_calls": sum("active" in r for r in group),
            "correct_after_allowance": len(active),
            "correct_after_denial": sum(bool(r.get("withdrawn", {}).get("content_correct")) for r in group),
            "correct_after_both": sum(bool(r.get("withdrawn", {}).get("content_correct")) for r in active),
        })
    return {"normal": normal, "continuation": continuation}


def paired_cost(rows):
    groups = {}
    for row in rows:
        key = tuple(row[k] for k in ("model", "case", "reading", "scheduler", "repeat"))
        groups.setdefault(key, {})[row["policy"]] = row
    entries = []
    for label, baseline in product(MODELS, ("UB", "PR")):
        matched = [(v["Ours"], v[baseline]) for k, v in groups.items() if k[0] == label]
        completed = [(a, b) for a, b in matched if all(
            r["branches"].get("active", {}).get("structured_correct") for r in (a, b))]
        decided = [(a["branches"]["active"], b["branches"]["active"])
                   for a, b in matched if "active" in a["branches"] and "active" in b["branches"]]
        diffs = [a["elapsed_ms"] - b["elapsed_ms"] for a, b in matched]
        percentages = [100 * (a["elapsed_ms"] - b["elapsed_ms"]) / b["elapsed_ms"]
                       for a, b in matched if b["elapsed_ms"] > 0]
        tokens = {}
        for field in ("prompt_tokens", "completion_tokens"):
            observed = [(usage_total(a, field), usage_total(b, field)) for a, b in matched]
            known = [a - b for a, b in observed if a is not None and b is not None]
            tokens[field] = {"matched_pairs": len(known), "median_added": median(known) if known else None}
        entries.append({
            "model": label, "baseline": baseline, "pairs": len(matched),
            "structured_success_in_both": len(completed),
            "local_policy_pairs": len(decided),
            "median_added_local_policy_ms": median(
                a["policy_ms"] - b["policy_ms"] for a, b in decided) if decided else None,
            "median_added_elapsed_ms_all": median(diffs),
            "median_added_elapsed_ms_completed": median(
                a["elapsed_ms"] - b["elapsed_ms"] for a, b in completed) if completed else None,
            "elapsed_percent_pairs": len(percentages),
            "median_added_elapsed_percent_all": median(percentages) if percentages else None,
            "median_added_model_requests": median(a["model_requests"] - b["model_requests"] for a, b in matched),
            "token_differences": tokens,
        })
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--hosted", action="store_true", help="Run fixed synthetic cases on the two hosted models.")
    args = parser.parse_args()
    transports = {}
    if args.hosted:
        for label, (_, endpoint, variable) in MODELS.items():
            key = os.environ.get(variable)
            if not key:
                parser.error(f"{variable} is required in hosted mode.")
            transports[label] = HttpTransport(endpoint, api_key=key, timeout=40)
    # Reserve the output path before any paid requests.
    with args.output.open("x", encoding="utf-8") as out:
        rows = [run_trial(*cell, transport=transports.get(cell[0])) for cell in experiment_order()]
        paired = [run_trial(label, "Ours", case, reading, scheduler, repeat,
                            transports.get(label), paired=True)
                  for label, case, reading, scheduler, repeat
                  in product(MODELS, CASES, READING, SCHEDULERS, range(1, 4))]
        decisions = []
        for case, scheduler, policy, state in product(CASES, SCHEDULERS, POLICIES, STATES):
            slots = schedule_fixture(case.calendar(), mode=scheduler)["slots"]
            decisions.append({"case": case.key, "scheduler": scheduler, "policy": policy, "state": state,
                              "expected_allow": STATES[state],
                              **evaluate_release(policy, case, scheduler, slots, state)})
        json.dump({"mode": "hosted" if args.hosted else "offline_mock",
                   "model_endpoints": {label: data[:2] for label, data in MODELS.items()} if args.hosted else {},
                   "summary_input": "fixed", "fixture_design": "synthetic",
                   "summary": summarize(rows, paired), "normal_tasks": rows, "continuation_pairs": paired,
                   "local_decisions": decisions, "paired_cost": paired_cost(rows)},
                  out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
