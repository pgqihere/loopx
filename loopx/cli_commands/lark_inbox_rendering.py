"""Markdown output for the lark-inbox CLI."""

from __future__ import annotations

import json


def _safe_error_text(value: object) -> str:
    cleaned = "".join(ch if ch.isprintable() else " " for ch in str(value or ""))
    return " ".join(cleaned.split()) or "unknown error"


def render_lark_inbox(payload: dict[str, object]) -> str:
    if payload.get("schema_version") == "lark_group_history_catch_up_v0" and not payload["ok"]:
        lines = ["# Lark Group History", "", f"- status: {payload['status']}"]
        if action := payload.get("recommended_action"):
            lines.append(f"- {action}")
        return "\n".join(lines) + "\n"
    if payload.get("schema_version") == "lark_event_inbox_error_v0":
        lines = [
            "# LoopX Lark Event Inbox Error",
            "",
            f"- ok: `{payload.get('ok')}`",
        ]
        for key in ("status", "error_code"):
            value = payload.get(key)
            if isinstance(value, str) and value:
                lines.append(f"- {key}: `{value}`")
        lines.append(f"- error: {_safe_error_text(payload.get('error'))}")
        return "\n".join(lines) + "\n"
    if payload.get("schema_version") == "lark_material_review_page_verification_v0":
        return f"Material events with a receipt and ACK: {payload['settled_count']}/{payload['item_count']}\n"
    if payload.get("schema_version") == "lark_material_review_readback_v0":
        lines = ["# Lark material review", "", str(payload["status"])]
        receipt = payload.get("receipt")
        if isinstance(receipt, dict):
            lines.extend(f"- {key}: {value}" for key, value in receipt.items())
        return "\n".join(lines) + "\n"
    if payload.get("schema_version") == "loopx_lark_card_template_v0":
        action = payload.get("action")
        if action == "list":
            lines = ["# LoopX Built-in Lark Card Templates", ""]
            for spec in payload.get("templates") or []:
                if isinstance(spec, dict):
                    lines.append(
                        f"- `{spec.get('template_id')}` ({spec.get('header_template')}): {spec.get('title')} — {spec.get('summary')}"
                    )
            return "\n".join(lines) + "\n"
        if action == "describe":
            spec = payload.get("template") or {}
            lines = [
                f"# {spec.get('title')} (`{spec.get('template_id')}`)",
                "",
                str(spec.get("summary") or ""),
                "",
                "## Fields",
            ]
            for field in spec.get("fields") or []:
                if isinstance(field, dict):
                    req = "required" if field.get("required") else "optional"
                    lines.append(f"- `{field.get('name')}` ({req}): {field.get('summary')}")
            return "\n".join(lines) + "\n"
        if action == "render":
            lines = [
                f"# Rendered Lark Card (`{payload.get('template_id')}`)",
                "",
                f"- ok: {payload.get('ok')}",
            ]
            if payload.get("output_path"):
                lines.append(f"- output_path: `{payload.get('output_path')}`")
            lines.extend(["", "```json", json.dumps(payload.get("card") or {}, ensure_ascii=False, indent=2), "```"])
            return "\n".join(lines) + "\n"
    lines = [
        "# Lark Event Inbox",
        "",
        f"- ok: {payload.get('ok')}",
        f"- enabled: {payload.get('enabled')}",
        f"- pending_count: {payload.get('pending_count')}",
        f"- write_performed: {payload.get('write_performed')}",
    ]
    for item in payload.get("items") or []:
        if isinstance(item, dict):
            lines.append(f"- {item.get('message_id')}: {item.get('content')}")
    guidance = payload.get("outbound_guidance")
    if isinstance(guidance, dict):
        lines.append(
            f"- agent_review_required: {guidance.get('agent_review_required')}"
        )
        for item in guidance.get("guidance") or []:
            lines.append(f"- guidance: {item.get('content_summary')}")
        if guidance.get("agent_review_required"):
            review_digest = guidance.get("review_digest")
            if isinstance(review_digest, str) and review_digest:
                lines.append(
                    "Agent: assess this guidance against current evidence and safe alternatives; "
                    "only if sending is still appropriate, rerun with --reviewed-guidance-digest "
                    + review_digest
                    + ". This is not a request for user approval."
                )
            else:
                # configuration_error blocks carry no digest (review cannot
                # waive them); surface the repair hint instead of a None
                # placeholder that would send the agent into a retry loop.
                action = guidance.get("recommended_action")
                lines.append(
                    "Agent: guidance review is required but no digest was produced"
                    + (f"; {action}" if isinstance(action, str) and action else ".")
                )
    feedback = payload.get("reward_memory_feedback_review")
    if isinstance(feedback, dict):
        lines.append(f"- Reward Memory (advisory): {feedback['instruction']}")
        lines.append(f"- preview: {feedback['preview_command']}")
        lines.append("- configured routes: " + json.dumps(feedback["routes"]))
    return "\n".join(lines).rstrip() + "\n"
