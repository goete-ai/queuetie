#!/usr/bin/env python3
"""Review a captured addressed status report; never execute models or commands.

This example recognizes the five bundled description v1 identities. Its output is
an observation for a separate executor policy, not authorization or a live revision
receipt. Recheck your captured task definition before any actual execution.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

SCHEMAS = {name: f"queuetie.{name}.model.v1"
           for name in ("codex", "claude", "grok", "kimi", "deepseek")}
# An example-consumer input budget, not a global queuetie catalogue-output limit.
MAX_REPORT_BYTES = 4 * 1024 * 1024


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key in report")
        result[key] = value
    return result


def reject_constant(value):
    raise ValueError("Non-finite JSON number in report")


def review_report(raw: bytes) -> dict:
    """Fail closed on incomplete/unsupported reports; preserve requested values."""
    if len(raw) > MAX_REPORT_BYTES:
        raise ValueError("Report exceeds this example's 4 MiB input budget")
    document = json.loads(raw.decode("utf-8", "strict"),
                          object_pairs_hook=unique_object,
                          parse_constant=reject_constant)
    if (type(document) is not dict or type(document.get("schema_version")) is not int
            or document["schema_version"] != 1 or document.get("command") != "status"
            or document.get("ok") is not True or type(document.get("exit_code")) is not int
            or document["exit_code"] != 0 or "error" in document):
        raise ValueError("Expected a complete successful version-1 status envelope")
    data = document.get("data")
    if type(data) is not dict or type(data.get("task")) is not str:
        raise ValueError("Expected an addressed task status, not an inventory or unit")
    if "model_override" not in data:
        raise ValueError("Missing native request field")
    request = data["model_override"]
    resolution = data.get("model_resolution")
    if type(resolution) is not dict or resolution.get("validation_scope") != "local":
        raise ValueError("Explicit local resolution is required")
    observed = {"task": data["task"],
                "observation_sha256": hashlib.sha256(raw).hexdigest(),
                "model_override": request,
                "execution_authorized": False}
    if request is None:
        if (resolution.get("status") != "not_applicable"
                or resolution.get("reason") != "no_override"
                or resolution.get("description") is not None):
            raise ValueError("Inconsistent delegation report")
        return dict(observed, decision="delegate")
    if (type(request) is not dict or set(request) != {"provider", "spec"}
            or not all(type(value) is str for value in request.values())):
        raise ValueError("Malformed raw request pair")
    status = resolution.get("status")
    if type(status) is not str:
        raise ValueError("Missing or malformed resolution status")
    if status in {"unchecked", "unvalidated", "invalid", "plugin_error"}:
        if resolution.get("description") is not None:
            raise ValueError("Failed or unchecked resolution must not carry a description")
        return dict(observed, decision="refuse", status=status,
                    reason=resolution.get("reason"))
    if status != "valid" or resolution.get("reason") is not None:
        raise ValueError("Unsupported or inconsistent resolution status")
    provider = request["provider"]
    schema = SCHEMAS.get(provider)
    plugin = resolution.get("plugin")
    description = resolution.get("description")
    provenance = resolution.get("provenance")
    if (schema is None or resolution.get("description_schema") != schema
            or type(plugin) is not dict or plugin.get("provider") != provider
            or type(plugin.get("api_version")) is not int or plugin["api_version"] != 1
            or type(plugin.get("version")) is not str or not plugin["version"]
            or type(description) is not dict or description.get("schema") != schema
            or description.get("provider") != provider
            or description.get("raw_spec") != request["spec"]
            or type(description.get("requested")) is not dict
            or type(description["requested"].get("model")) is not str
            or type(provenance) is not dict
            or type(provenance.get("source")) is not str
            or provenance.get("source") not in {"bundled", "file", "entry_point"}):
        raise ValueError("Unrecognized schema or mismatched raw/provider/provenance identity")
    diagnostics = resolution.get("diagnostics")
    if (type(diagnostics) is not list or any(type(item) is not dict or
            type(item.get("severity")) is not str or item.get("severity") not in {"info", "warning"} for item in diagnostics)):
        raise ValueError("Inconsistent diagnostics on a valid result")
    # Do not merge documented_defaults, resolve aliases, or construct shell text.
    return dict(observed, decision="review_required", description_schema=schema,
                requested_controls=description["requested"], diagnostics=diagnostics,
                provenance=provenance)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("report", help="captured status --resolve-model --json file, or - for stdin")
    args = parser.parse_args(argv)
    try:
        if args.report == "-":
            raw = sys.stdin.buffer.read(MAX_REPORT_BYTES + 1)
        else:
            with Path(args.report).open("rb") as stream:
                raw = stream.read(MAX_REPORT_BYTES + 1)
        result = review_report(raw)
    except (ValueError, OSError, RecursionError):
        # No arbitrary input or exception text is reflected to a terminal.
        print(json.dumps({"error": "invalid_or_unsupported_report"}), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, allow_nan=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
